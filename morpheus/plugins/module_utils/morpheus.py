# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Shared plumbing for hpe.morpheus modules.

Connection/authentication arguments, the Morpheus SDK client, the
translation of SDK errors into module failures and API request/response
tracing. Resource-specific argument specs and models come from the generated
``schemas`` package.
"""

from __future__ import annotations

import ast
import copy
import json
import os
import re
import sys
import time
import traceback
from contextlib import contextmanager
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, Callable, Dict, Generator, List, Mapping, NoReturn, Optional, Sequence, Tuple, TypeVar, Union, cast
from urllib.parse import urlencode, urlsplit

from ansible.module_utils.basic import AnsibleModule, env_fallback, missing_required_lib

if TYPE_CHECKING:
    # For type checkers only: the SDK is optional at runtime (imported below
    # if installed) and every use is guarded by HAS_SDK.
    import httpx
    import openapi
    import pydantic
    from openapi import errors as sdk_errors
    from openapi._hooks import HookContext
    from openapi.basesdk import BaseSDK
    from openapi.utils import SerializedRequestBody

try:
    import httpx
    import openapi
    import pydantic
    from openapi import errors as sdk_errors
    from openapi.types import UNSET
except ImportError:
    _sdk_import_error: Optional[str] = traceback.format_exc()

    class _Unset:
        """Stand-in so unset_to_none() stays importable without the SDK."""

    UNSET = _Unset()  # type: ignore[assignment]
else:
    _sdk_import_error = None

HAS_SDK = _sdk_import_error is None
SDK_IMPORT_ERROR = _sdk_import_error

# What a poll() check reports alongside "done".
T = TypeVar("T")

# The SDK marks fields absent from a response with an Unset marker. pydantic
# may rebuild the marker during validation, so it is recognised by type
# rather than by identity with the UNSET singleton.
UnsetType = type(UNSET)

SDK_REQUIREMENT = (
    "openapi (the HPE Morpheus Python SDK shipped in this collection under "
    "plugins/module_utils/sdk; install it with "
    "`pip install <collection root>/plugins/module_utils/sdk`)"
)

# Mirrors the Terraform provider's connection block: url, access_token or
# username+password (+ tenant_subdomain for sub-tenant logins), insecure.
# Prefixed with api_ so they cannot collide with resource attributes such as
# the user module's own username/password.
AUTH_ARGUMENT_SPEC: Dict[str, Any] = {
    "api_url": {
        "type": "str",
        "required": True,
        "fallback": (env_fallback, ["MORPHEUS_API_URL"]),
    },
    "api_token": {
        "type": "str",
        "no_log": True,
        "fallback": (env_fallback, ["MORPHEUS_API_TOKEN"]),
    },
    "api_username": {
        "type": "str",
        "fallback": (env_fallback, ["MORPHEUS_API_USERNAME"]),
    },
    "api_password": {
        "type": "str",
        "no_log": True,
        "fallback": (env_fallback, ["MORPHEUS_API_PASSWORD"]),
    },
    "api_tenant_subdomain": {
        "type": "str",
        "fallback": (env_fallback, ["MORPHEUS_API_TENANT_SUBDOMAIN"]),
    },
    "validate_certs": {
        "type": "bool",
        "default": True,
        "fallback": (env_fallback, ["MORPHEUS_API_VALIDATE_CERTS"]),
    },
    "timeout": {"type": "int", "default": 30},
}

# Relationship rules for the connection arguments, in the shape of the
# generated schemas' module_kwargs() so they compose with them.
AUTH_RULES: Dict[str, Any] = {
    "mutually_exclusive": [["api_token", "api_username"], ["api_token", "api_password"], ["api_token", "api_tenant_subdomain"]],
    "required_together": [["api_username", "api_password"]],
    "required_one_of": [["api_token", "api_username"]],
    "required_by": {"api_tenant_subdomain": ["api_username"]},
}

# OAuth client the Morpheus API issues password-grant tokens for.
OAUTH_CLIENT_ID = "morph-api"

# MorpheusModule.raw_params() has not read the raw task arguments yet (they
# may read as None, so None cannot be the marker).
_RAW_PARAMS_UNREAD = object()


def _without_nones(value: Any) -> Any:
    """``value`` with the None entries of every mapping in it dropped (lists kept whole).

    The shape given_params() falls back to when the raw arguments cannot be
    read: ``params`` with the sub-options Ansible left at None removed, so
    that none of them reads as a null the task gave.
    """
    if isinstance(value, dict):
        return {key: _without_nones(item) for key, item in cast(Dict[str, Any], value).items() if item is not None}

    if isinstance(value, list):
        return [_without_nones(item) for item in cast(List[Any], value)]

    return value


# -- API request/response tracing ---------------------------------------------
#
# As the Terraform provider's MORPHEUS_API_HTTPTRACE: set it (to anything)
# where the module runs and every request and response the SDK makes is
# recorded and returned in the result under ``api_trace``. The SDK's one hook
# for this is its ``debug_logger``, which it tells about each exchange; the
# recording goes into the result because nothing a module writes to stdout
# or stderr reaches the play output, whereas Ansible shows the result with
# -v and whenever the module fails.
#
# MORPHEUS_API_HTTPTRACE_PRETTY_PRINT (again, set to anything) indents the
# JSON bodies in the trace and in a failure's api_request/body like jq does,
# and lists headers one per line, instead of the compact one-line forms.

HTTPTRACE_ENV = "MORPHEUS_API_HTTPTRACE"
HTTPTRACE_SHOW_SECRETS_ENV = "MORPHEUS_API_HTTPTRACE_SHOW_SECRETS"
HTTPTRACE_PRETTY_ENV = "MORPHEUS_API_HTTPTRACE_PRETTY_PRINT"

# Replaces any credential found in a traced request or response.
REDACTED = "[REDACTED]"

# Credential-bearing headers, matched by name.
SECRET_HEADERS = frozenset(["authorization", "proxy-authorization", "cookie", "set-cookie"])

# Secrets in form-encoded bodies: the OAuth password grant sent to
# /oauth/token ("grant_type=password&username=u&password=p"). Form values are
# URL-encoded, so one runs to the next "&" (or the end).
SECRET_FORM_RE = re.compile(r"\b(password|client_secret|access_token|refresh_token)=[^&\s'\"]*", re.IGNORECASE)

# Secrets in JSON bodies: the token response ({"access_token": ...}) and any
# password/secret/key-material key a request carries (the appliance masks
# them in its own responses). Matched as key-name fragments so that
# linuxPassword, passwordConfirmation, clientSecret and costingSecretKey are
# covered; "token" on its own is not a fragment, so token_type stays
# readable. The licence key is posted under the bare key "license"
# ({"license": "<key>"} to POST /api/license), so that exact name is covered
# too -- exact, not as a fragment, so a provisioning licence's licenseType
# stays readable (in responses "license" is an object, which is left alone).
# Only string values are redacted, escaped quotes included; so is a
# validation message keyed by the field it concerns ({"errors": {"password":
# "Enter your password"}}), which the module still reports in full under
# ``errors``.
SECRET_JSON_RE = re.compile(
    r'"(license|[^"]*(?:password|passwd|pwd|secret|access_?token|refresh_?token|api_?key|private_?key|ssh_?key)[^"]*)"(\s*:\s*)"(?:\\.|[^"\\])*"',
    re.IGNORECASE,
)


def httptrace_enabled() -> bool:
    """True when API tracing is on: MORPHEUS_API_HTTPTRACE is set, to any value (as the provider)."""
    return HTTPTRACE_ENV in os.environ


def httptrace_show_secrets() -> bool:
    """True when credential redaction is switched off.

    Unlike httptrace_enabled() this needs an affirmative value: an empty or
    false-ish one keeps redaction on. It is a security control, so a blank
    export -- easily produced when a value is threaded through CI tooling --
    must not silently expose credentials.
    """
    value = os.environ.get(HTTPTRACE_SHOW_SECRETS_ENV)

    if value is None:
        return False

    return value.strip().lower() not in ("", "0", "false", "no", "off")


def httptrace_pretty() -> bool:
    """True when JSON bodies are to be indented: MORPHEUS_API_HTTPTRACE_PRETTY_PRINT is set, to any value."""
    return HTTPTRACE_PRETTY_ENV in os.environ


def redact(text: str) -> str:
    """Remove credentials from a traced URL or body."""
    text = SECRET_FORM_RE.sub(r"\1=" + REDACTED, text)

    return SECRET_JSON_RE.sub(r'"\1"\2"' + REDACTED + '"', text)


def pretty_json(text: str) -> str:
    """A JSON body indented as jq prints it (two spaces, keys in order, non-ASCII literal); any other text unchanged."""
    stripped = text.strip()

    if not stripped or stripped[0] not in "{[":
        return text

    try:
        value = json.loads(stripped)
    except ValueError:
        return text

    return json.dumps(value, indent=2, ensure_ascii=False)


def decode_bytes_repr(text: str) -> str:
    """The text of a ``repr(bytes)`` (``b'...'``); any other text unchanged.

    The SDK describes a request body to its debug logger as ``str(content)``,
    the repr of the bytes; decoding it lets the body read -- and be redacted
    -- like the response body, which arrives as text.
    """
    if len(text) < 3 or text[0] != "b" or text[1] not in "'\"" or text[-1] != text[1]:
        return text

    try:
        value = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return text

    return value.decode("utf-8", "replace") if isinstance(value, bytes) else text


class HttpTraceRecorder:
    """The SDK's ``debug_logger``, keeping what it is told for the module result.

    The SDK describes each request (method, URL, headers, body), response
    (status, URL, headers, body) and transport failure to its debug logger
    as a message and arguments; each becomes one entry. Credentials are
    redacted unless ``show_secrets`` is set: headers by name, URLs and bodies
    by pattern. Ansible's own ``no_log`` masking of argument values (the
    token or password the task was given) applies on top, when the result is
    returned. With ``pretty``, a JSON body is indented on the lines below
    ``Body:`` and the headers are listed one per line.
    """

    def __init__(self, show_secrets: bool = False, pretty: bool = False) -> None:
        self.show_secrets = show_secrets
        self.pretty = pretty
        self.entries: List[str] = []

    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        if args:
            msg = msg % tuple(self._format(arg) for arg in args)

        if kwargs.get("exc_info"):
            exc = sys.exc_info()[1]
            if exc is not None:
                msg += "\n" + "".join(traceback.format_exception_only(type(exc), exc)).rstrip()

        if self.pretty:
            # "Headers: " and "Body: " are left with a trailing space when
            # their value moved to the lines below.
            msg = "\n".join(line.rstrip() for line in msg.split("\n"))

        self.entries.append(msg)

    def _format(self, arg: Any) -> str:
        if isinstance(arg, httpx.Headers):
            return self._headers(arg)

        if isinstance(arg, httpx.URL):
            return self._text(str(arg))

        if isinstance(arg, str):
            # The method, or a body: the SDK describes a request body as the
            # repr of its bytes and a response body as text.
            text = decode_bytes_repr(arg)

            if self.pretty:
                text = pretty_json(text)
                if "\n" in text:
                    text = "\n" + text

            return self._text(text)

        return str(arg)

    def _text(self, text: str) -> str:
        return text if self.show_secrets else redact(text)

    def _headers(self, headers: "httpx.Headers") -> str:
        # items() joins repeated headers (Set-Cookie) into one value.
        shown = {name: REDACTED if not self.show_secrets and name.lower() in SECRET_HEADERS else value for name, value in headers.items()}

        if self.pretty:
            return "".join("\n  %s: %s" % item for item in shown.items())

        return repr(shown)


class MorpheusApiError(Exception):
    """A failed API call, with the details the module reports.

    ``message`` is the reason on its own: the appliance's ``msg``, the
    response's status reason phrase, or the text of a transport exception.
    ``str()`` composes the one-line description api_call() reports after the
    operation it was attempting -- the reason, which request failed and, for
    a transport failure, the exception type and a hint::

        Unauthorized (HTTP 401 from GET /api/users)
        ConnectError: [Errno 61] Connection refused (POST https://m.test/oauth/token); check api_url and that the appliance is reachable from this host

    ``url``, ``request_body`` and ``body`` are redacted unless
    describe_sdk_error() was told to show secrets.
    """

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        body: Any = None,
        errors: Any = None,
        method: Optional[str] = None,
        url: Optional[str] = None,
        request_body: Optional[str] = None,
        exception: Optional[str] = None,
        hint: Optional[str] = None,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.body = body
        self.errors = errors
        self.method = method
        self.url = url
        self.request_body = request_body
        self.exception = exception
        self.hint = hint

    @property
    def path(self) -> Optional[str]:
        """The path of the failing request, for the one-line description (the full URL is in ``url``)."""
        if self.url is None:
            return None

        return urlsplit(self.url).path or "/"

    def __str__(self) -> str:
        if self.status_code is not None:
            where = " from %s %s" % (self.method, self.path) if self.method else ""

            return "%s (HTTP %d%s)" % (self.message, self.status_code, where)

        text = self.exception or ""

        if self.message:
            text = "%s: %s" % (text, self.message) if text else self.message

        if self.method:
            text += " (%s %s)" % (self.method, self.url)

        if self.hint:
            text += "; " + self.hint

        return text


# Hints for the transport failures a user can usually do something about.
TLS_HINT = (
    "the appliance certificate is not trusted by this host: add its CA to the trust store, "
    "or set validate_certs=false (MORPHEUS_API_VALIDATE_CERTS=false) if you accept the risk"
)
REACHABILITY_HINT = "check api_url and that the appliance is reachable from this host"
PROXY_HINT = "the proxy failed the connection; check HTTPS_PROXY, HTTP_PROXY and NO_PROXY"
PROTOCOL_HINT = "the appliance closed the connection without a complete response"


def transport_hint(err: Exception, timeout: Optional[int]) -> Optional[str]:
    """What to check after a transport failure, by exception type."""
    if isinstance(err, httpx.ConnectError) and "CERTIFICATE_VERIFY_FAILED" in str(err):
        return TLS_HINT

    if isinstance(err, (httpx.ConnectError, httpx.ConnectTimeout, httpx.UnsupportedProtocol, httpx.InvalidURL)):
        return REACHABILITY_HINT

    if isinstance(err, httpx.TimeoutException):
        within = "the %s second timeout" % timeout if timeout is not None else "the timeout"

        return "no response within %s; raise timeout if the appliance is slow" % within

    if isinstance(err, httpx.ProxyError):
        return PROXY_HINT

    if isinstance(err, httpx.RemoteProtocolError):
        return PROTOCOL_HINT

    return None


def may_have_been_acted_on(err: Exception) -> bool:
    """Whether the appliance may have acted on a request that failed with ``err``.

    False when the failure shows the request was refused (an HTTP 4XX answer)
    or never reached the appliance (no connection, no free connection in the
    pool, a URL httpx cannot use, a proxy that failed the connection). True
    for everything else -- no answer in time, a dropped connection, a 5XX from
    the appliance or a proxy in front of it -- where only a fresh read can
    tell what happened.
    """
    status = getattr(err, "status_code", None)

    if isinstance(status, int):
        return status >= 500

    never_sent = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout, httpx.UnsupportedProtocol, httpx.InvalidURL, httpx.ProxyError)

    return not isinstance(err, never_sent)


def build_http_clients(validate_certs: bool, timeout: int) -> "tuple[httpx.Client, httpx.AsyncClient]":
    """Create the sync and async HTTP clients the SDK is constructed with.

    Both are supplied explicitly: the SDK otherwise creates default clients
    (and their TLS contexts) itself. Tests replace this function to inject a
    mock transport.
    """
    return (
        httpx.Client(verify=validate_certs, timeout=timeout, follow_redirects=True),
        httpx.AsyncClient(verify=validate_certs, timeout=timeout, follow_redirects=True),
    )


def unset_to_none(value: Any) -> Any:
    """Map the SDK's Unset marker (field absent from the response) to None.

    pydantic may rebuild the marker during validation, so compare by type
    rather than identity with the UNSET singleton.
    """
    return None if isinstance(value, UnsetType) else value


def error_data_from_body(body: Any) -> Optional[SimpleNamespace]:
    """The message and ``errors`` of an error body, read from the body itself.

    describe_sdk_error() reads the appliance's ``msg``/``errors`` from here
    whenever the generated models do not carry them:

    - errors raised by request_json() have no ``data`` at all, only the raw
      body;
    - the API reports validation failures as ``errors``, an object with a key
      per invalid parameter, which the specification leaves open; the
      generated error models therefore have no fields for it and drop every
      key (they do keep ``msg``);
    - the OAuth token endpoint answers a bad login with ``{"error":
      "invalid_grant", "error_description": "Bad credentials"}``, not the
      Morpheus envelope.

    Shaping the body like the models' ``data`` lets describe_sdk_error()
    treat them all the same way. ``errors`` is kept only when it is the
    documented object: anything else is left to the raw ``body`` the module
    reports rather than tripping the error handling itself.
    """
    if isinstance(body, (bytes, bytearray)):
        body = body.decode("utf-8", errors="replace")

    if not isinstance(body, str) or not body.strip():
        return None

    try:
        payload = json.loads(body)
    except ValueError:
        return None

    if not isinstance(payload, dict):
        return None

    msg = payload.get("msg") or payload.get("message")

    if not msg and payload.get("error_description"):
        msg = str(payload["error_description"])
        if payload.get("error"):
            msg = "%s (%s)" % (msg, payload["error"])

    if not msg and payload.get("error"):
        msg = payload["error"]

    errors = payload.get("errors")

    return SimpleNamespace(msg=msg, errors=errors if isinstance(errors, dict) else None)


def error_request(err: Exception) -> Optional["httpx.Request"]:
    """The request an SDK or httpx exception carries, if it carries one.

    An SDKError holds the response, which holds its request; an httpx error
    holds the request directly. Either raises RuntimeError when none was
    attached (a response built by hand).
    """
    response = getattr(err, "raw_response", None)
    source: Any = response if response is not None else err

    try:
        request = source.request
    except (AttributeError, RuntimeError):
        return None

    return request if isinstance(request, httpx.Request) else None


def request_body_text(request: "httpx.Request") -> Optional[str]:
    """A request's body as text, or None when it has none (or streams it)."""
    try:
        content = request.content
    except httpx.RequestNotRead:
        return None

    if not content:
        return None

    return content.decode("utf-8", "replace")


def api_exceptions() -> "tuple[type[Exception], ...]":
    """The exceptions an API call can end with, which api_call() translates.

    An HTTP failure or a response the SDK could not parse (SDKError), a
    transport failure (httpx), an api_url httpx cannot even parse, or the SDK
    getting no response at all. A function rather than a constant: the SDK
    (and httpx) may be missing, which the module reports on its own.
    """
    return (sdk_errors.SDKError, sdk_errors.NoResponseError, httpx.HTTPError, httpx.InvalidURL)


def describe_sdk_error(
    err: Exception, timeout: Optional[int] = None, show_secrets: Optional[bool] = None, pretty: Optional[bool] = None
) -> MorpheusApiError:
    """Turn any SDK, transport or URL exception into a MorpheusApiError.

    For an HTTP failure the message is the appliance's own (``msg``, or the
    OAuth ``error_description``), else the SDK's for a response its models
    rejected, else the status reason phrase -- never the raw body, which is
    kept apart in ``body`` with the parsed validation ``errors``. For a
    transport failure it is the exception's text, with the exception type and
    a hint for the failures a user can act on; httpx leaves some of them
    (a read timeout) with no text at all. Both name the failing request.

    ``timeout`` is the module's HTTP timeout, quoted in the timeout hint;
    ``show_secrets`` (default: MORPHEUS_API_HTTPTRACE_SHOW_SECRETS) leaves
    the request URL and the bodies unredacted; ``pretty`` (default:
    MORPHEUS_API_HTTPTRACE_PRETTY_PRINT) indents JSON bodies.
    """
    if show_secrets is None:
        show_secrets = httptrace_show_secrets()

    if pretty is None:
        pretty = httptrace_pretty()

    def guarded(text: Optional[str]) -> Optional[str]:
        if text is None:
            return None

        if pretty:
            text = pretty_json(text)

        return text if show_secrets else redact(text)

    if not HAS_SDK:
        return MorpheusApiError(str(err))

    request = error_request(err)
    method = request.method if request is not None else None
    url = guarded(str(request.url)) if request is not None else None
    request_body = guarded(request_body_text(request)) if request is not None else None

    if isinstance(err, sdk_errors.SDKError):
        errors: Any = None
        message: Optional[str] = None

        # The raw body first: the generated errors' typed ``data`` is parsed
        # from it, but its ``errors`` model declares no keys (the spec leaves
        # the object free-form), so the validation errors only survive in
        # the body. ``data`` is the fallback for a body that is not JSON.
        for source in (error_data_from_body(err.body), getattr(err, "data", None)):
            if source is None:
                continue

            msg = unset_to_none(getattr(source, "msg", None))
            if msg and message is None:
                message = str(msg)

            found = unset_to_none(getattr(source, "errors", None))
            if hasattr(found, "model_dump"):
                found = found.model_dump(mode="json", exclude_unset=True)
            if found and errors is None:
                errors = found

        if message is None and isinstance(err, sdk_errors.ResponseValidationError):
            # The SDK's own description names the model and field it rejected.
            message = err.message

        if message is None and isinstance(errors, dict) and errors:
            # Validation errors without a message (the group update-zones
            # endpoint answers an unknown cloud that way): say what they are
            # rather than falling back to the status text.
            message = "; ".join("%s: %s" % (key, value) for key, value in sorted(errors.items()))

        if message is None:
            message = err.raw_response.reason_phrase or "HTTP %d" % err.status_code

        return MorpheusApiError(
            message,
            status_code=err.status_code,
            body=guarded(err.body),
            errors=errors or None,
            method=method,
            url=url,
            request_body=request_body,
        )

    if isinstance(err, (sdk_errors.NoResponseError, httpx.HTTPError, httpx.InvalidURL)):
        return MorpheusApiError(
            str(err),
            method=method,
            url=url,
            request_body=request_body,
            exception=type(err).__name__,
            hint=transport_hint(err, timeout),
        )

    return MorpheusApiError(str(err))


class MorpheusModule(AnsibleModule):
    """AnsibleModule wired to a generated schema and the Morpheus SDK.

    ``schema`` is one of the generated ``schemas.*_gen`` modules; its
    argument spec and relationship rules are merged with the connection
    arguments and with any extra spec/rules the module passes in.
    """

    def __init__(self, schema: Any, extra_argument_spec: Optional[Dict[str, Any]] = None, **kwargs: Any) -> None:
        self.schema = schema

        # Before AnsibleModule.__init__: it fails the module itself on an
        # invalid argument set, and fail_json() attaches the trace.
        self.httptrace: Optional[HttpTraceRecorder] = (
            HttpTraceRecorder(show_secrets=httptrace_show_secrets(), pretty=httptrace_pretty()) if httptrace_enabled() else None
        )
        self._warned_show_secrets = False

        # The connection arguments (and the module's own extras) are composed
        # into the generated schema the way another generated schema would be.
        extra = copy.deepcopy(AUTH_ARGUMENT_SPEC)
        extra.update(copy.deepcopy(extra_argument_spec or {}))

        module_kwargs = schema.module_kwargs({"argument_spec": extra, **copy.deepcopy(AUTH_RULES)})

        for rule in ("required_if", "mutually_exclusive", "required_one_of", "required_together"):
            if rule in kwargs:
                module_kwargs[rule] = module_kwargs.get(rule, []) + list(kwargs.pop(rule))

        if "required_by" in kwargs:
            module_kwargs["required_by"].update(kwargs.pop("required_by"))

        module_kwargs.update(kwargs)

        super().__init__(**module_kwargs)

        if not HAS_SDK:
            self.fail_json(msg=missing_required_lib(SDK_REQUIREMENT), exception=SDK_IMPORT_ERROR)

        self._sdk: Optional["openapi.SDK"] = None
        self._warned_raw_params = False
        self._raw_params: Any = _RAW_PARAMS_UNREAD

    def exit_json(self, **kwargs: Any) -> NoReturn:
        self._attach_httptrace(kwargs)
        self._warn_show_secrets(kwargs)
        super().exit_json(**kwargs)

    def fail_json(self, msg: str, **kwargs: Any) -> NoReturn:
        self._attach_httptrace(kwargs)
        self._warn_show_secrets(kwargs)
        super().fail_json(msg=msg, **kwargs)

    def _attach_httptrace(self, result: Dict[str, Any]) -> None:
        """Add the recorded API exchanges to a result as ``api_trace`` when tracing is on."""
        recorder = getattr(self, "httptrace", None)

        if recorder is None:
            return

        result["api_trace"] = list(recorder.entries)

    def _warn_show_secrets(self, result: Dict[str, Any]) -> None:
        """Warn once when a result carries unredacted exchanges (MORPHEUS_API_HTTPTRACE_SHOW_SECRETS)."""
        if self._warned_show_secrets or not httptrace_show_secrets():
            return

        if not result.get("api_trace") and "api_request" not in result:
            return

        self._warned_show_secrets = True
        self.warn(
            "%s is set: api_trace and api_request contain credentials in clear text; do not publish this output" % HTTPTRACE_SHOW_SECRETS_ENV
        )

    @property
    def sdk(self) -> "openapi.SDK":
        """The authenticated SDK client, created on first use."""
        if self._sdk is None:
            self._sdk = self._connect()

        return self._sdk

    def _sdk_options(self, client: "httpx.Client", async_client: "httpx.AsyncClient") -> Dict[str, Any]:
        """The keyword arguments shared by the anonymous and the authenticated SDK instance.

        The HTTP clients, and the trace recorder when tracing is on -- it is
        the SDK's debug logger, so both instances report to the same one and
        the token request is traced along with everything after it.
        """
        options: Dict[str, Any] = {"client": client, "async_client": async_client}

        if self.httptrace is not None:
            options["debug_logger"] = self.httptrace

        return options

    def _connect(self) -> "openapi.SDK":
        url = self.params["api_url"].rstrip("/")
        client, async_client = build_http_clients(self.params["validate_certs"], self.params["timeout"])
        options = self._sdk_options(client, async_client)

        token = self.params.get("api_token")

        if not token:
            token = self._password_grant(url, options)

        return openapi.SDK(server_url=url, bearer_auth=token, **options)

    def _password_grant(self, url: str, options: Dict[str, Any]) -> str:
        """Exchange api_username/api_password for an access token (OAuth password grant)."""
        username = self.params["api_username"]
        subdomain = self.params.get("api_tenant_subdomain")

        if subdomain:
            # Sub-tenant users authenticate as `subdomain\username`.
            username = "%s\\%s" % (subdomain, username)

        # Shares the HTTP clients with the authenticated SDK built afterwards:
        # the SDK never closes clients it was given (only ones it created).
        anonymous = openapi.SDK(server_url=url, **options)

        with self.api_call("authenticating to %s as %s" % (url, username)):
            response = anonymous.authentication.get_access_token(
                request={
                    "grant_type": "password",
                    "scope": "write",
                    "client_id": OAUTH_CLIENT_ID,
                    "username": username,
                    "password": self.params["api_password"],
                }
            )

        token = unset_to_none(getattr(response, "access_token", None))

        if not token:
            self.fail_json(msg="authenticating to %s as %s: no access token in the response" % (url, username))

        return token

    def describe_api_error(self, err: Exception) -> MorpheusApiError:
        """describe_sdk_error() with the module's HTTP timeout, for its timeout hint."""
        return describe_sdk_error(err, timeout=self.params.get("timeout"))

    @contextmanager
    def api_call(self, what: str, explain: Optional[Callable[[Exception], str]] = None) -> Generator[None, None, None]:
        """Run an SDK call, failing the module with API details if it raises.

        ``explain``, when given, is called with the exception of an API
        failure; a non-empty answer is appended to the message after a blank
        line (the instance module's "Invalid network" explanation).

        Only SDK and transport errors are translated into an API failure,
        reported as ``<what>: <reason> (HTTP <status> from <METHOD> <path>)``
        or, for a transport failure, ``<what>: <Exception>: <text> (<METHOD>
        <url>); <hint>``, with ``status_code``, the appliance's validation
        ``errors`` and response ``body``, and the failing request as
        ``api_request`` (method, url, body -- credentials redacted). A request
        the SDK's own models reject is a bug in the module and is reported
        with its traceback; anything else, including a nested fail_json,
        propagates unchanged.
        """
        try:
            yield
        except pydantic.ValidationError as err:
            self.fail_json(msg="%s: the request is invalid: %s" % (what, err), exception=traceback.format_exc())
        except api_exceptions() as err:
            details = self.describe_api_error(err)
            result: Dict[str, Any] = {"msg": "%s: %s" % (what, details)}

            # ``explain`` (a callable taking the exception) may add an
            # explanation of a terse failure; it never replaces the message,
            # and an explanation that fails is simply left out.
            if explain is not None:
                try:
                    hint = explain(err)
                except Exception:  # noqa: BLE001 - the API's error must still be reported
                    hint = ""
                if hint:
                    result["msg"] += "\n\n" + hint

            if details.status_code is not None:
                result["status_code"] = details.status_code

            if details.errors:
                result["errors"] = details.errors

            if details.body and details.status_code is not None:
                result["body"] = details.body

            if details.method is not None:
                request: Dict[str, Any] = {"method": details.method, "url": details.url}
                if details.request_body is not None:
                    request["body"] = details.request_body
                result["api_request"] = request

            self.fail_json(**result)

    def request_json(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        query: Optional[Union[Mapping[str, Any], Sequence[Tuple[str, Any]]]] = None,
    ) -> Any:
        """Send a JSON request through the SDK's transport; return the decoded response body.

        ``query`` is the query string as a mapping (a list value repeats the
        parameter) or, where the order matters, as a sequence of ``(key,
        value)`` pairs sent in the order given; either is percent-encoded with
        ``urlencode``, so ``config[zoneId]`` goes out as ``config%5BzoneId%5D``
        (Morpheus rejects raw brackets). It must not be written into ``path``:
        the SDK builds the request with an explicit (empty) ``params``, and
        httpx 0.28 then replaces the URL's own query with it, silently dropping
        ``?name=x``. The query therefore goes into a full URL passed as the
        builder's ``url_override``, the one route on which the SDK re-parses
        the query and keeps it.

        For the operations whose generated request models cannot carry the
        payload. The cloud zone body is the case in point: its typed config
        union silently serialises any map it does not recognise as ``{}``, the
        create model drops the keys it does not declare (``costingMode``,
        ``guidanceMode``), and the update model requires fields the API does
        not and always emits spec defaults into a partial PUT.

        The request still goes through the SDK's own plumbing -- base URL,
        bearer token, user agent, hooks, timeout -- so it looks like any other
        SDK call on the wire, and a 4XX/5XX answer raises an SDKError that
        api_call() reports like the generated operations' errors.
        """
        try:
            # SDK-internal surfaces, imported lazily (like _load_params in
            # given()) so a regenerated SDK that moves them breaks only this
            # escape hatch, not every module's import of the SDK.
            from openapi._hooks import HookContext
            from openapi.basesdk import BaseSDK
            from openapi.utils import SerializedRequestBody, template_url
        except ImportError:
            self.fail_json(
                msg="the installed SDK no longer exposes the internals request_json() uses "
                "(a regenerated SDK?); the generated operations are unaffected",
                exception=traceback.format_exc(),
            )

        config = self.sdk.sdk_configuration
        base = BaseSDK(config, parent_ref=self.sdk)
        # The server URL exactly as BaseSDK._get_url(None, None) builds it, but
        # from the SDK's public configuration API rather than that private method.
        server_url, server_variables = config.get_server_details()
        base_url = template_url(server_url, server_variables)

        url_override: Optional[str] = None

        if query:
            url_override = base_url.rstrip("/") + path + "?" + urlencode(query, doseq=True)

        def serialized_body() -> Optional[SerializedRequestBody]:
            if body is None:
                return None

            return SerializedRequestBody(media_type="application/json", content=json.dumps(body))

        request = base._build_request(  # pylint: disable=protected-access  # the generated operations use this builder
            method=method,
            path=path,
            base_url=None,
            url_variables=None,
            request=None,
            request_body_required=body is not None,
            request_has_path_params=False,
            request_has_query_params=False,
            user_agent_header="user-agent",
            accept_header_value="application/json",
            security=config.security,
            timeout_ms=config.timeout_ms,
            get_serialized_body=serialized_body,
            url_override=url_override,
        )

        hook_ctx = HookContext(
            config=config,
            base_url=base_url,
            operation_id="%s %s" % (method, path),
            oauth2_scopes=None,
            security_source=config.security,
            tags=None,
            extensions=None,
        )

        # With no error hooks registered do_request() hands a 4XX/5XX back
        # rather than raising; raise here so api_call() reports it. The
        # message is the fallback reason; describe_sdk_error() prefers the
        # appliance's own from the body.
        response = base.do_request(hook_ctx=hook_ctx, request=request, is_error_status_code=lambda code: code >= 400)

        if response.status_code >= 400:
            raise sdk_errors.SDKError(response.reason_phrase or "HTTP %d" % response.status_code, response)

        if not response.content:
            return None

        try:
            return response.json()
        except ValueError as decode_error:
            # A non-JSON 2xx (a proxy page, an HTML error): the SDK's own
            # error for a response its models cannot read, which
            # describe_sdk_error() reports like any other API failure.
            raise sdk_errors.ResponseValidationError("the response is not JSON", response, decode_error) from decode_error

    def apply_create_defaults(self, desired: Any) -> None:
        """Fill the schema's CREATE_DEFAULTS into a model's unset fields.

        Resource defaults are create-time metadata rather than argument_spec
        defaults so that omitting an argument on an existing object leaves
        the attribute unchanged.
        """
        for name, value in getattr(self.schema, "CREATE_DEFAULTS", {}).items():
            if getattr(desired, name, None) is None:
                setattr(desired, name, value)

    def validate_create(self, desired: Dict[str, Any], what: str) -> None:
        """Fail unless the create-time requirements from the schema are met.

        Create requirements are metadata (CREATE_REQUIRED and
        CREATE_REQUIRED_ONE_OF) rather than argument_spec rules so that
        updates and deletes only need a selector; the module calls this
        right before it creates an object.
        """
        missing = [name for name in getattr(self.schema, "CREATE_REQUIRED", []) if desired.get(name) is None]

        if missing:
            self.fail_json(msg="%s: the following arguments are required to create it: %s" % (what, ", ".join(missing)))

        for group in getattr(self.schema, "CREATE_REQUIRED_ONE_OF", []):
            if not any(desired.get(name) is not None for name in group):
                self.fail_json(msg="%s: one of the following arguments is required to create it: %s" % (what, ", ".join(group)))

    def sdk_status_is(self, err: Exception, status_code: int) -> bool:
        """True when an SDK exception carries the given HTTP status."""
        return isinstance(err, sdk_errors.SDKError) and err.status_code == status_code

    def is_not_found(self, err: Exception) -> bool:
        """True when an SDK exception is an HTTP 404."""
        return self.sdk_status_is(err, 404)

    @staticmethod
    def is_api_error(err: Exception) -> bool:
        """True for the exceptions api_call() translates: SDK, transport and (de)serialisation errors.

        For code that handles an API failure itself (a 404 meaning "absent",
        a lookup that may fail open). Deliberately narrower than ValueError:
        pydantic validation and JSON decode failures subclass it, but a plain
        ValueError is a programming error and should propagate.
        """
        return isinstance(err, api_exceptions() + (pydantic.ValidationError, json.JSONDecodeError))

    @staticmethod
    def is_transient(err: Exception) -> bool:
        """True for an API failure a later attempt may not meet: no answer, or a 429 or 5xx.

        For the waits that poll the appliance for most of an hour, which one
        dropped connection or a busy, restarting or proxied appliance should
        not end. No answer is a network failure, a timeout, or the appliance
        breaking off a response. Any other failure would only repeat: a 4xx,
        an unparseable response, a bad URL or scheme (InvalidURL,
        UnsupportedProtocol), a request httpx itself rejects
        (LocalProtocolError), or a proxy refusing the tunnel (ProxyError).
        """
        if isinstance(err, (sdk_errors.NoResponseError, httpx.NetworkError, httpx.TimeoutException, httpx.RemoteProtocolError)):
            return True

        return isinstance(err, sdk_errors.SDKError) and (err.status_code == 429 or err.status_code >= 500)

    @staticmethod
    def poll(deadline: float, interval: float, check: Callable[[], Tuple[bool, T]]) -> Tuple[bool, T]:
        """Call ``check`` until it reports done or ``deadline`` passes.

        For what the appliance completes in the background: an object being
        provisioned or deleted. ``check`` returns ``(done, value)`` and is
        called at least once, then every ``interval`` seconds, the last wait
        cut short at ``deadline`` (a time.monotonic() instant) so that the
        final check falls on it. The last ``(done, value)`` is returned:
        ``done`` False means the deadline passed first. ``check`` may also end
        the module itself (fail_json) when what it reads is a failure.
        """
        while True:
            done, value = check()

            if done or time.monotonic() >= deadline:
                return done, value

            time.sleep(min(interval, max(0.0, deadline - time.monotonic())))

    # -- what the task gave: omitted, null, or a value ------------------------
    #
    # ``params`` reports an omitted argument and one the task set to null the
    # same way (None), and fills a sub-option's documented default in whenever
    # its block is given. The raw task arguments -- ``_load_params()``, which
    # ansible-core offers to modules for exactly this without promising its
    # stability -- tell the three apart: an omitted argument is absent, a null
    # is a present key with the value None, a value is itself. The helpers
    # below read them once and fall back to ``params`` if they cannot be read,
    # in which case a null reads as omitted (never as something else) and the
    # module says so once.

    RAW_PARAMS_UNAVAILABLE = (
        "the raw task arguments are unavailable (ansible-core internal changed); "
        "an argument set to null leaves its attribute unchanged, and sub-options "
        "omitted from a given block are treated as set to their documented defaults"
    )

    def raw_params(self) -> Optional[Dict[str, Any]]:
        """The task's root arguments exactly as given, or None when they cannot be read.

        Read once per module run. A null argument is a key whose value is
        None; an omitted argument is absent. The connection arguments
        ``fallback`` fills from the environment are absent too (they were
        not given) -- read those from ``params``.
        """
        if self._raw_params is _RAW_PARAMS_UNREAD:
            try:
                # A private ansible-core internal: imported lazily so its
                # removal breaks this fallback, not the module import.
                from ansible.module_utils.basic import _load_params

                raw = _load_params()
            except Exception:  # noqa: BLE001 - a changed ansible-core internal must not break the module
                raw = None

            if isinstance(raw, dict):
                self._raw_params = cast(Dict[str, Any], raw)
            else:
                self._raw_params = None
                if not self._warned_raw_params:
                    self._warned_raw_params = True
                    self.warn(self.RAW_PARAMS_UNAVAILABLE)

        return self._raw_params

    def given(self, name: str) -> Any:
        """The value of a root argument as the task supplied it, or None when it was omitted.

        For a nested block: the generated schemas keep spec defaults on
        sub-options (``config_vmware.cluster`` defaults to ``all``), so
        ``params`` reports every sub-option as set whenever the block is
        given, and a partial update would reset the ones the task omitted;
        the raw block shows which were really given. Falls back to ``params``
        when the raw arguments cannot be read, less the sub-options Ansible
        left at None: a block's keys are read as what the task gave, and
        those were not given (as with given_params()).
        """
        raw = self.raw_params()

        if raw is None:
            return _without_nones(self.params.get(name))

        return raw.get(name)

    def is_given(self, name: str) -> bool:
        """True when the task gave the root argument, with any value -- a null included.

        Falls back to "has a value" when the raw arguments cannot be read.
        """
        raw = self.raw_params()

        if raw is None:
            return self.params.get(name) is not None

        return name in raw

    def given_params(self) -> Dict[str, Any]:
        """The root arguments the task gave, by name, with their raw values -- a null included.

        For code that compares a whole argument set at once rather than
        asking is_given() per name. When the raw arguments cannot be read,
        the arguments that have a value, so that a null never counts as given
        by mistake.
        """
        raw = self.raw_params()

        if raw is None:
            return {name: _without_nones(value) for name, value in self.params.items() if value is not None}

        return dict(raw)

    def clears(self, name: str) -> bool:
        """True when the task set the root argument to null: the form that clears a clearable attribute.

        Only the task's own null counts: an omitted argument is not a clear,
        and neither is one Ansible left at None. False when the raw arguments
        cannot be read (the null is then left unapplied, with the warning
        raw_params() gives).
        """
        return self.is_given(name) and self.params.get(name) is None

    def supplied(self, name: str, clearable: bool = False) -> bool:
        """True when the task's value for a root argument is to be applied.

        A value is always applied. A null is applied -- as a clear -- only
        when the attribute is ``clearable``; on any other attribute it leaves
        the attribute alone, as an omitted argument does. The modules'
        "attributes that changed" loops use this in place of a bare
        ``params[name] is not None``.
        """
        if self.params.get(name) is not None:
            return True

        return clearable and self.clears(name)

    def clear_lists(self, desired: Any, names: Sequence[str]) -> None:
        """Set each named list attribute of ``desired`` to [] when the task gave it as null.

        A null and an empty list both clear a list the object owns outright:
        the module compares and sends the empty list either way.
        """
        for name in names:
            if self.clears(name):
                setattr(desired, name, [])

    def refuse_zero(self, names: Sequence[str]) -> None:
        """Fail when any of the named integer arguments is 0.

        For references, ports and limits, where 0 is never a value: Morpheus
        would store the 0 -- a port of 0, a role id no role has, a disk limit
        that rejects every instance (MORPH-18341) -- rather than clear the
        attribute, so the module refuses it before any API call and points at
        the null that clears. An integer that can legitimately be 0 is not
        listed, and is sent as given.
        """
        zeros = [name for name in names if self.params.get(name) == 0 and not isinstance(self.params.get(name), bool)]

        if zeros:
            self.fail_json(
                msg="; ".join("%s cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it" % name for name in zeros)
            )
