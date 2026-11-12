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
objects it exposes, one ``sdk.<api>`` attribute for each API the modules
use (the ``openapi_sdk`` fixture below is the list) -- with
``create_autospec``, so a call to a method the SDK does not have, or with
keywords it does not accept, fails the test. Nothing here talks HTTP; only
the integration tests talk to a Morpheus appliance.

Run from the collection root with the collection importable as
``ansible_collections.hpe.morpheus`` (``ansible-test units`` does this; for
plain pytest put a directory containing ``ansible_collections/hpe/morpheus``
on PYTHONPATH). Requires the SDK (``pip install plugins/module_utils/sdk``).
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from unittest import mock

import openapi
import pytest
from ansible.module_utils import basic
from ansible.module_utils.testing import patch_module_args
from openapi.appliance_settings_sdk import ApplianceSettingsSDK
from openapi.authentication import Authentication
from openapi.backup_settings_sdk import BackupSettingsSDK
from openapi.clouds import Clouds
from openapi.cluster_layouts import ClusterLayouts
from openapi.clusters import Clusters
from openapi.groups import Groups
from openapi.hosts import Hosts
from openapi.library import Library
from openapi.license_sdk import LicenseSDK
from openapi.networks import Networks
from openapi.plugins import Plugins
from openapi.provisioning import Provisioning
from openapi.roles import Roles
from openapi.service_plans import ServicePlans
from openapi.tenants import Tenants
from openapi.users import Users

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.tests.unit.payloads import BASE_URL, TOKEN, http_error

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


@pytest.fixture(autouse=True)
def private_temp_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The membership lock files (module_utils/affinity.py) go under pytest's own temp directory, not the system's."""
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))


def _mock_sdk_client() -> mock.NonCallableMagicMock:
    """The mocked client, one autospecced attribute per API the modules use.

    The client is specced on ``openapi.SDK`` so that an API outside this
    list fails loudly: the SDK serves its APIs lazily, none is a class
    attribute, so reading one that was not assigned here raises instead of
    returning a mock that accepts any call -- as a plain MagicMock would.
    A module reaching for a new API is added here, and gets the autospec.
    """
    client = mock.NonCallableMagicMock(name="SDK", spec=openapi.SDK)
    client.users = mock.create_autospec(Users, instance=True)
    client.roles = mock.create_autospec(Roles, instance=True)
    client.groups = mock.create_autospec(Groups, instance=True)
    client.clouds = mock.create_autospec(Clouds, instance=True)
    client.clusters = mock.create_autospec(Clusters, instance=True)
    client.library = mock.create_autospec(Library, instance=True)
    client.networks = mock.create_autospec(Networks, instance=True)
    client.appliance_settings = mock.create_autospec(ApplianceSettingsSDK, instance=True)
    client.backup_settings = mock.create_autospec(BackupSettingsSDK, instance=True)
    client.license = mock.create_autospec(LicenseSDK, instance=True)
    client.plugins = mock.create_autospec(Plugins, instance=True)
    client.tenants = mock.create_autospec(Tenants, instance=True)
    client.cluster_layouts = mock.create_autospec(ClusterLayouts, instance=True)
    client.hosts = mock.create_autospec(Hosts, instance=True)
    client.authentication = mock.create_autospec(Authentication, instance=True)
    client.service_plans = mock.create_autospec(ServicePlans, instance=True)
    client.provisioning = mock.create_autospec(Provisioning, instance=True)

    return client


# Built once per process, here at import, and reset for each test by the
# fixture below. Autospeccing the SDK is what the unit tests' time went on:
# the API classes carry an ``*_async`` twin of every operation (Networks
# alone has 259 methods, each introspected into a signature-checking mock),
# some 260 ms per build -- which, done per test, was 95% of the suite's
# runtime, with the test bodies under a second in total. A ``reset_mock``
# undoes a test's configuration in 3 ms and keeps the autospec checks.
#
# Not a session-scoped fixture: ansible-test runs each test in its own fork
# (its ansible_forked plugin), so a fixture of any scope is set up in the
# child and gone when it exits -- a session fixture would be built again for
# every test. Module state is built when the collecting process imports this
# file and inherited by each fork.
_SDK_CLIENT = _mock_sdk_client()


@pytest.fixture
def openapi_sdk(monkeypatch: pytest.MonkeyPatch) -> mock.MagicMock:
    """The patched ``openapi.SDK`` constructor; every call returns the one mocked client.

    The ``sdk`` fixture below is what a pin uses; this one is the constructor
    behind it, for a test that needs to see how the SDK was built
    (``openapi_sdk.call_args_list``).
    """
    # Clears the return values and side effects the previous test set and
    # the calls it recorded (up to the client's own ``mock_calls``). A test
    # that assigned over a method outright would survive the reset and leak
    # into the next test when not forked; none does -- they configure the
    # autospecced methods, which is what the autospec is for.
    client = _SDK_CLIENT
    client.reset_mock(return_value=True, side_effect=True)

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


class RequestJsonStub:
    """Stands in for MorpheusModule.request_json(): records every request, answers from a queue.

    For the modules that bypass the SDK's models with raw JSON (the cloud
    and cluster modules for their configuration, the affinity group scopes
    for the servers a write carries). Installed on the class, so it is
    called without the module instance (only functions are bound as
    methods). A queued exception is raised instead of returned. Each call
    is recorded as (method, path, body, query).

    A read of one server (GET /api/servers/{id}) is answered apart from the
    queue, since every affinity group write makes one per server it
    carries: a server object of that id for every id, or, when ``servers``
    is set, for those alone and a 404 for the rest; ``server_bodies`` gives
    an id's object in full (its host and cloud), ``server_errors`` the
    exception an id's read raises instead. Those reads are recorded in
    ``server_reads``, not ``calls``.
    """

    SERVER = re.compile(r"/api/servers/(\d+)")

    def __init__(self) -> None:
        self.calls: List[Tuple[str, str, Optional[Dict[str, Any]], Optional[Dict[str, Any]]]] = []
        self.responses: List[Any] = []
        self.servers: Optional[Set[int]] = None
        self.server_bodies: Dict[int, Dict[str, Any]] = {}
        self.server_errors: Dict[int, Exception] = {}
        self.server_reads: List[int] = []

    def __call__(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, query: Optional[Dict[str, Any]] = None) -> Any:
        server = self.SERVER.fullmatch(path)

        if method == "GET" and server is not None:
            server_id = int(server.group(1))
            self.server_reads.append(server_id)

            if server_id in self.server_errors:
                raise self.server_errors[server_id]

            if self.servers is not None and server_id not in self.servers:
                raise http_error(404, path)

            return {"server": self.server_bodies.get(server_id, {"id": server_id})}

        self.calls.append((method, path, body, query))

        if not self.responses:
            return None

        answer = self.responses.pop(0)

        if isinstance(answer, Exception):
            raise answer

        return answer


@pytest.fixture
def request_json_stub(monkeypatch: pytest.MonkeyPatch) -> RequestJsonStub:
    """request_json() stubbed on MorpheusModule; the affinity group tests install it for every test of theirs."""
    stub = RequestJsonStub()
    monkeypatch.setattr(MorpheusModule, "request_json", stub)

    return stub


@pytest.fixture
def request_json(request_json_stub: RequestJsonStub, openapi_sdk: mock.MagicMock) -> RequestJsonStub:
    """The stub, for a test that queues answers in ``responses`` and reads ``calls``.

    Depends on the mocked SDK: a module that reads raw JSON still connects
    the SDK client (the version check goes through it), and nothing here
    may build a real one.
    """
    return request_json_stub
