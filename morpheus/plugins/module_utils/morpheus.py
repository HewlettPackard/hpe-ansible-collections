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
import traceback
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Dict, Generator, Optional

from ansible.module_utils.basic import AnsibleModule, env_fallback, missing_required_lib

if TYPE_CHECKING:
    # For type checkers only: the SDK is optional at runtime (imported below
    # if installed) and every use is guarded by HAS_SDK.
    import httpx
    import openapi
    import pydantic
    from openapi import errors as sdk_errors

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


def describe_sdk_error(err: Exception) -> MorpheusApiError:
    """Turn any SDK exception into a MorpheusApiError with status, message and validation errors."""
    if HAS_SDK and isinstance(err, sdk_errors.SDKError):
        message = err.message
        errors: Any = None
        data = getattr(err, "data", None)

        if data is not None:
            msg = unset_to_none(getattr(data, "msg", None))
            if msg:
                message = str(msg)

            errors = unset_to_none(getattr(data, "errors", None))
            if errors is not None and hasattr(errors, "model_dump"):
                errors = errors.model_dump(mode="json", exclude_unset=True)

        return MorpheusApiError(message, status_code=err.status_code, body=err.body, errors=errors)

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
