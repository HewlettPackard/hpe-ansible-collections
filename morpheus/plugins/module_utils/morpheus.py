# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Shared plumbing for hpe.morpheus modules.

Connection/authentication arguments, the Morpheus SDK client and the
translation of SDK errors into module failures. Resource-specific argument
specs and models come from the generated ``schemas`` package.
"""

from __future__ import annotations

import copy
import json
import traceback
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Dict, Generator, Optional, cast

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


class MorpheusApiError(Exception):
    """A failed API call, with the details the module reports."""

    def __init__(self, message: str, status_code: Optional[int] = None, body: Any = None, errors: Any = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.body = body
        self.errors = errors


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


def raw_error_fields(body: Any) -> Dict[str, Any]:
    """The JSON object of an error response body, or {} when it is not one.

    describe_sdk_error() reads the appliance's ``msg``/``errors`` from here
    whenever the generated models do not carry them:

    - errors raised by request_json() have no ``data`` at all, only the raw
      body;
    - the API reports validation failures as ``errors``, an object with a key
      per invalid parameter, which the specification leaves open; the
      generated error models therefore have no fields for it and drop every
      key (they do keep ``msg``).
    """
    if isinstance(body, (bytes, bytearray)):
        body = body.decode("utf-8", errors="replace")

    if not isinstance(body, str):
        return {}

    try:
        parsed = json.loads(body)
    except ValueError:
        return {}

    return parsed if isinstance(parsed, dict) else {}


def describe_sdk_error(err: Exception) -> MorpheusApiError:
    """Turn any SDK exception into a MorpheusApiError with status, message and validation errors."""
    if HAS_SDK and isinstance(err, sdk_errors.SDKError):
        message = err.message
        msg: Any = None
        errors: Any = None
        data = getattr(err, "data", None)

        if data is not None:
            msg = unset_to_none(getattr(data, "msg", None))
            errors = unset_to_none(getattr(data, "errors", None))
            if errors is not None and hasattr(errors, "model_dump"):
                errors = errors.model_dump(mode="json", exclude_unset=True)

        # Whatever the models did not carry (request_json() errors have no
        # data at all) comes from the raw body.
        raw = raw_error_fields(err.body)

        if not msg and isinstance(raw.get("msg"), str):
            msg = raw["msg"]

        if not errors and isinstance(raw.get("errors"), dict):
            errors = raw["errors"]

        if msg:
            message = str(msg)
        elif isinstance(errors, dict) and errors:
            # Validation errors without a message: say what they are rather
            # than echoing the raw body.
            message = "; ".join("%s: %s" % (key, value) for key, value in sorted(errors.items()))

        return MorpheusApiError(message, status_code=err.status_code, body=err.body, errors=errors or None)

    return MorpheusApiError(str(err))


class MorpheusModule(AnsibleModule):
    """AnsibleModule wired to a generated schema and the Morpheus SDK.

    ``schema`` is one of the generated ``schemas.*_gen`` modules; its
    argument spec and relationship rules are merged with the connection
    arguments and with any extra spec/rules the module passes in.
    """

    def __init__(self, schema: Any, extra_argument_spec: Optional[Dict[str, Any]] = None, **kwargs: Any) -> None:
        self.schema = schema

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

    @property
    def sdk(self) -> "openapi.SDK":
        """The authenticated SDK client, created on first use."""
        if self._sdk is None:
            self._sdk = self._connect()

        return self._sdk

    def _connect(self) -> "openapi.SDK":
        url = self.params["api_url"].rstrip("/")
        client, async_client = build_http_clients(self.params["validate_certs"], self.params["timeout"])

        token = self.params.get("api_token")

        if not token:
            token = self._password_grant(url, client, async_client)

        return openapi.SDK(server_url=url, bearer_auth=token, client=client, async_client=async_client)

    def _password_grant(self, url: str, client: "httpx.Client", async_client: "httpx.AsyncClient") -> str:
        """Exchange api_username/api_password for an access token (OAuth password grant)."""
        username = self.params["api_username"]
        subdomain = self.params.get("api_tenant_subdomain")

        if subdomain:
            # Sub-tenant users authenticate as `subdomain\username`.
            username = "%s\\%s" % (subdomain, username)

        # Shares the HTTP clients with the authenticated SDK built afterwards:
        # the SDK never closes clients it was given (only ones it created).
        anonymous = openapi.SDK(server_url=url, client=client, async_client=async_client)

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

    @contextmanager
    def api_call(self, what: str) -> Generator[None, None, None]:
        """Run an SDK call, failing the module with API details if it raises.

        Only SDK and transport errors are translated into an API failure. A
        request the SDK's own models reject is a bug in the module and is
        reported with its traceback; anything else, including a nested
        fail_json, propagates unchanged.
        """
        try:
            yield
        except pydantic.ValidationError as err:
            self.fail_json(msg="%s: the request is invalid: %s" % (what, err), exception=traceback.format_exc())
        except (sdk_errors.SDKError, httpx.HTTPError) as err:
            details = describe_sdk_error(err)
            result: Dict[str, Any] = {"msg": "%s: %s" % (what, details.message)}

            if details.status_code is not None:
                result["status_code"] = details.status_code

            if details.errors:
                result["errors"] = details.errors

            if details.body and details.status_code is not None:
                result["body"] = details.body

            self.fail_json(**result)

    def request_json(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Any:
        """Send a JSON request through the SDK's transport; return the decoded response body.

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
            from openapi.utils import SerializedRequestBody
        except ImportError:
            self.fail_json(
                msg="the installed SDK no longer exposes the internals request_json() uses "
                "(a regenerated SDK?); the generated operations are unaffected",
                exception=traceback.format_exc(),
            )

        config = self.sdk.sdk_configuration
        base = BaseSDK(config, parent_ref=self.sdk)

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
        )

        hook_ctx = HookContext(
            config=config,
            base_url=base._get_url(None, None),  # pylint: disable=protected-access
            operation_id="%s %s" % (method, path),
            oauth2_scopes=None,
            security_source=config.security,
            tags=None,
            extensions=None,
        )

        # With no error hooks registered do_request() hands a 4XX/5XX back
        # rather than raising; raise here so api_call() reports it.
        response = base.do_request(hook_ctx=hook_ctx, request=request, is_error_status_code=lambda code: code >= 400)

        if response.status_code >= 400:
            raise sdk_errors.SDKError("HTTP %d" % response.status_code, response)

        if not response.content:
            return None

        try:
            return response.json()
        except ValueError as decode_error:
            # A non-JSON 2xx (a proxy page, an HTML error): report it like
            # any other API failure rather than a traceback.
            raise sdk_errors.SDKError("HTTP %d: the response is not JSON" % response.status_code, response) from decode_error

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
        return describe_sdk_error(err).status_code == status_code

    def is_not_found(self, err: Exception) -> bool:
        """True when an SDK exception is an HTTP 404."""
        return self.sdk_status_is(err, 404)

    def is_api_error(self, err: Exception) -> bool:
        """True for the exceptions api_call() translates: SDK, transport and (de)serialisation errors.

        For code that handles an API failure itself (a 404 meaning "absent",
        a lookup that may fail open). Deliberately narrower than ValueError:
        pydantic validation and JSON decode failures subclass it, but a plain
        ValueError is a programming error and should propagate.
        """
        return isinstance(err, (sdk_errors.SDKError, httpx.HTTPError, pydantic.ValidationError, json.JSONDecodeError))

    def given(self, name: str) -> Any:
        """The value of a root argument as the task supplied it, or None when it was omitted.

        ``params`` cannot tell an omitted argument from one Ansible filled in
        with its ``default``. For a nested block that matters: the generated
        schemas keep spec defaults on sub-options (``config_vmware.cluster``
        defaults to ``all``), so ``params`` reports every sub-option as set
        whenever the block is given, and a partial update would reset the
        ones the task omitted. The raw arguments (``_load_params()``, which
        ansible-core offers to modules for exactly this, without promising
        its stability) show what was really given. Falls back to ``params``
        if they cannot be read.
        """
        try:
            # A private ansible-core internal: imported lazily so its removal
            # breaks this fallback, not the module import.
            from ansible.module_utils.basic import _load_params

            raw = _load_params()
        except Exception:  # noqa: BLE001 - a changed ansible-core internal must not break the module
            if not self._warned_raw_params:
                self._warned_raw_params = True
                self.warn(
                    "the raw task arguments are unavailable (ansible-core internal changed); "
                    "sub-options omitted from a given block are treated as set to their documented defaults"
                )
            raw = self.params

        if not isinstance(raw, dict):
            return self.params.get(name)

        return cast(Dict[str, Any], raw).get(name)
