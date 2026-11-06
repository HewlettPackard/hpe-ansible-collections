# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Shared fixtures: a mocked Morpheus SDK client and a runner that drives a
module's main().

These exist to write pinning tests: a test wires the responses the mocked
methods return (``payloads.py``) and asserts the one call that encodes the
API quirk it pins. They are the mechanism, not a licence to simulate the
appliance -- a module's ordinary behaviour is proven by its integration
target, against a live one.

The SDK is mocked at its Python surface -- ``openapi.SDK`` and the per-API
objects it exposes (``sdk.users``, ``sdk.roles``, ``sdk.groups``, ``sdk.clouds``,
``sdk.clusters``, ``sdk.library``, ``sdk.appliance_settings``, ``sdk.license``, ``sdk.plugins``, ``sdk.authentication``) --
with ``create_autospec``, so a call to a method the SDK does not have, or with
keywords it does not accept, fails the test. Nothing here talks HTTP; only
the integration tests talk to a Morpheus appliance.

Run from the collection root with the collection importable as
``ansible_collections.hpe.morpheus`` (``ansible-test units`` does this; for
plain pytest put a directory containing ``ansible_collections/hpe/morpheus``
on PYTHONPATH). Requires the SDK (``pip install plugins/module_utils/sdk``).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional
from unittest import mock

import pytest
from ansible.module_utils import basic
from ansible.module_utils.testing import patch_module_args
from openapi.appliance_settings_sdk import ApplianceSettingsSDK
from openapi.authentication import Authentication
from openapi.clouds import Clouds
from openapi.clusters import Clusters
from openapi.groups import Groups
from openapi.library import Library
from openapi.license_sdk import LicenseSDK
from openapi.plugins import Plugins
from openapi.roles import Roles
from openapi.users import Users

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.tests.unit.payloads import BASE_URL, TOKEN

AUTH_ARGS = {"api_url": BASE_URL, "api_token": TOKEN}


class AnsibleExitJson(Exception):
    """Raised in place of exit_json so the result can be inspected."""


class AnsibleFailJson(Exception):
    """Raised in place of fail_json so the result can be inspected."""


def _exit_json(*args: Any, **kwargs: Any) -> None:
    kwargs.setdefault("changed", False)
    raise AnsibleExitJson(kwargs)


def _fail_json(*args: Any, **kwargs: Any) -> None:
    kwargs["failed"] = True
    raise AnsibleFailJson(kwargs)


@pytest.fixture
def openapi_sdk(monkeypatch: pytest.MonkeyPatch) -> mock.MagicMock:
    """The patched ``openapi.SDK`` constructor; every call returns the one mocked client.

    The ``sdk`` fixture below is what a pin uses; this one is the constructor
    behind it, for a test that needs to see how the SDK was built
    (``openapi_sdk.call_args_list``).
    """
    client = mock.MagicMock(name="SDK")
    client.users = mock.create_autospec(Users, instance=True)
    client.roles = mock.create_autospec(Roles, instance=True)
    client.groups = mock.create_autospec(Groups, instance=True)
    client.clouds = mock.create_autospec(Clouds, instance=True)
    client.clusters = mock.create_autospec(Clusters, instance=True)
    client.library = mock.create_autospec(Library, instance=True)
    client.appliance_settings = mock.create_autospec(ApplianceSettingsSDK, instance=True)
    client.license = mock.create_autospec(LicenseSDK, instance=True)
    client.plugins = mock.create_autospec(Plugins, instance=True)
    client.authentication = mock.create_autospec(Authentication, instance=True)

    constructor = mock.MagicMock(name="openapi.SDK", return_value=client)
    monkeypatch.setattr(morpheus_utils.openapi, "SDK", constructor)

    # No HTTP client is ever built: the SDK is handed sentinels in place of
    # the httpx clients, which is the guarantee that nothing here talks HTTP.
    def build_http_clients(validate_certs: bool, timeout: int) -> Any:
        return mock.sentinel.client, mock.sentinel.async_client

    monkeypatch.setattr(morpheus_utils, "build_http_clients", build_http_clients)

    return constructor


@pytest.fixture
def sdk(openapi_sdk: mock.MagicMock) -> mock.MagicMock:
    """The mocked SDK client the module's calls go through."""
    return openapi_sdk.return_value


@pytest.fixture
def run_module() -> Callable[..., Dict[str, Any]]:
    """Run a module's main() with the given args; return the exit/fail result dict."""

    def _run(main: Callable[[], None], args: Dict[str, Any], check_mode: bool = False, auth: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        module_args: Dict[str, Any] = dict(AUTH_ARGS if auth is None else auth)
        module_args.update(args)
        module_args["_ansible_check_mode"] = check_mode
        module_args["_ansible_diff"] = True

        with patch_module_args(module_args), mock.patch.object(basic.AnsibleModule, "exit_json", _exit_json), mock.patch.object(
            basic.AnsibleModule, "fail_json", _fail_json
        ):
            try:
                main()
            except AnsibleExitJson as result:
                return result.args[0]
            except AnsibleFailJson as result:
                return result.args[0]

        raise AssertionError("module neither exited nor failed")

    return _run
