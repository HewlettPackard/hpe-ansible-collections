# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Simulated tests of the instance delete's server force-delete paths.

The fallback (stop and force-delete the servers when Morpheus refuses or
fails the instance delete) and the clean-up of a server left behind after a
normal delete run only when Morpheus misbehaves, which a live test cannot
bring about on demand, so the integration target cannot reach them. This file
simulates them instead -- an exception to the policy against simulating
normal behaviour (CONTRIBUTING.md, "Testing"), because these are not normal
behaviour and nothing else can cover them.

``FakeMorpheus`` stands in for MorpheusModule.request_json(): a small
stateful model of the instance and server endpoints the delete uses, keyed on
(method, path), raising the SDK's own SDKError for 4xx answers as
request_json() does, and recording every request so the tests can assert on
their order. Polling is made instant by patching the module's sleep.

The instance is ``payloads.instance()`` (id 500): container 902 on server
802, listed first, and container 901 on server 801.
"""

from __future__ import annotations

import json
import re
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

import httpx
import pytest
from openapi import errors as sdk_errors

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_instance as mi
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.modules import instance as instance_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

INSTANCE_ID = 500
S1 = 802  # checked and removed first: its container 902 belongs to the instance
S2 = 801  # its container 901 belongs to the instance


def api_error(method: str, path: str, status: int, body: Dict[str, Any]) -> sdk_errors.SDKError:
    """The SDKError request_json() raises for a 4XX/5XX answer."""
    request = httpx.Request(method, payloads.BASE_URL + path)
    response = httpx.Response(status, text=json.dumps(body), headers={"content-type": "application/json"}, request=request)

    return sdk_errors.SDKError(response.reason_phrase or "HTTP %d" % status, response)


def server(server_id: int, containers: List[int], status: str = "stopped") -> Dict[str, Any]:
    return {"id": server_id, "status": status, "computeServerType": {"code": "mvmVm", "format": "guestVm"}, "containers": containers}


class FakeMorpheus:
    """The instance and server endpoints of the delete, with state."""

    def __init__(self, servers: Dict[int, Dict[str, Any]]) -> None:
        self.instance: Optional[Dict[str, Any]] = payloads.instance()
        self.servers = servers
        self.calls: List[Tuple[str, str, Optional[Dict[str, Any]]]] = []
        # Overridable answers.
        self.instance_delete: Callable[[], Any] = self._delete_instance
        self.server_delete_answers: Dict[int, Dict[str, Any]] = {}

    def __call__(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, query: Optional[Dict[str, Any]] = None) -> Any:
        self.calls.append((method, path, query))

        if path == "/api/instances/%d" % INSTANCE_ID:
            if method == "GET":
                if self.instance is None:
                    raise api_error(method, path, 404, {"success": False, "msg": "Instance not found"})
                return {"instance": self.instance}
            if method == "DELETE":
                return self.instance_delete()

        match = re.fullmatch(r"/api/servers/(\d+)(/stop)?", path)
        if match:
            server_id = int(match.group(1))
            current = self.servers.get(server_id)

            if current is None:
                raise api_error(method, path, 404, {"success": False, "msg": "Server not found"})

            if method == "GET" and not match.group(2):
                return {"server": current}

            if method == "PUT" and match.group(2):
                if current["status"] == "stopped":
                    raise api_error(method, path, 409, {"success": False, "msg": "Server is already stopped"})
                current["status"] = "stopped"
                return {"success": True}

            if method == "DELETE" and not match.group(2):
                if server_id in self.server_delete_answers:
                    return self.server_delete_answers[server_id]
                del self.servers[server_id]
                return {"success": True}

        raise AssertionError("unexpected request %s %s" % (method, path))

    def _delete_instance(self) -> Any:
        self.instance = None
        return {"success": True}

    def refuse_instance_delete(self) -> None:
        def refuse() -> Any:
            raise api_error("DELETE", "/api/instances/%d" % INSTANCE_ID, 409, {"success": False, "msg": "Instance is locked"})

        self.instance_delete = refuse

    def requests(self, method: str, prefix: str) -> List[Tuple[str, str, Optional[Dict[str, Any]]]]:
        return [call for call in self.calls if call[0] == method and call[1].startswith(prefix)]

    def index(self, method: str, path: str) -> int:
        return next(i for i, call in enumerate(self.calls) if call[0] == method and call[1] == path)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(instance_module.time, "sleep", lambda seconds: None)


def run_delete(monkeypatch: pytest.MonkeyPatch, run_module: Any, fake: FakeMorpheus) -> Dict[str, Any]:
    monkeypatch.setattr(MorpheusModule, "request_json", fake)

    return run_module(instance_module.main, {"id": INSTANCE_ID, "state": "absent", "wait_timeout": 60})


def assert_untouched(fake: FakeMorpheus, server_id: int) -> None:
    assert not fake.requests("PUT", "/api/servers/%d/stop" % server_id)
    assert not [c for c in fake.requests("DELETE", "/api/servers/%d" % server_id) if c[1] == "/api/servers/%d" % server_id]


def test_refused_delete_with_a_shared_server_stops_the_fallback_before_any_server_is_touched(monkeypatch, run_module):
    fake = FakeMorpheus({S1: server(S1, [902]), S2: server(S2, [901, 777])})
    fake.refuse_instance_delete()

    result = run_delete(monkeypatch, run_module, fake)

    assert result.get("failed") is True
    assert "server %d was left alone and not force-deleted" % S2 in result["msg"]
    assert "it also carries container(s) [777] of other instances" in result["msg"]
    assert "Morpheus refused the instance delete" in result["msg"]  # why the fallback was needed

    # Every server was checked; none was stopped or deleted.
    assert [c[1] for c in fake.requests("GET", "/api/servers/")] == ["/api/servers/%d" % S1, "/api/servers/%d" % S2]
    assert not fake.requests("PUT", "/api/servers/")
    assert not fake.requests("DELETE", "/api/servers/")
    assert fake.instance is not None


def test_servers_left_behind_after_a_normal_delete(monkeypatch, run_module):
    fake = FakeMorpheus({S1: server(S1, [902]), S2: server(S2, [901, 777])})

    result = run_delete(monkeypatch, run_module, fake)

    # The instance itself went the normal way.
    assert fake.requests("DELETE", "/api/instances/%d" % INSTANCE_ID)[0][2] == mi.INSTANCE_DELETE_QUERY
    assert fake.instance is None

    # S1 (dedicated) was force-deleted: stop answered 409 (already stopped),
    # then the delete went out with the fixed flags, and S1 then read 404.
    assert fake.requests("PUT", "/api/servers/%d/stop" % S1)
    server_delete = fake.requests("DELETE", "/api/servers/%d" % S1)
    assert len(server_delete) == 1 and server_delete[0][2] == mi.SERVER_DELETE_QUERY
    assert S1 not in fake.servers
    assert fake.index("GET", "/api/servers/%d" % S1) < fake.index("DELETE", "/api/servers/%d" % S1)

    # S2 (shared) was left alone, and named in the failure.
    assert_untouched(fake, S2)
    assert S2 in fake.servers
    assert result.get("failed") is True
    assert "server %d was left alone and not force-deleted: it also carries container(s) [777] of other instances" % S2 in result["msg"]

    # Each server is checked just before it is removed: S1's delete precedes S2's check.
    s2_reads = [i for i, call in enumerate(fake.calls) if call[:2] == ("GET", "/api/servers/%d" % S2)]
    assert fake.index("DELETE", "/api/servers/%d" % S1) < s2_reads[0]


def test_a_partial_failure_in_the_fallback_names_the_instance_and_its_servers(monkeypatch, run_module):
    fake = FakeMorpheus({S1: server(S1, [902]), S2: server(S2, [901])})
    fake.refuse_instance_delete()
    fake.server_delete_answers[S2] = {"success": False, "msg": "Server has attached volumes"}

    result = run_delete(monkeypatch, run_module, fake)

    assert result.get("failed") is True
    assert "deleting server %d: Morpheus refused: Server has attached volumes" % S2 in result["msg"]
    assert result["instance"] == {"id": INSTANCE_ID}
    assert result["server_ids"] == [S1, S2]

    # S1 was already gone; both deletes carried the fixed flags.
    assert S1 not in fake.servers
    deletes = fake.requests("DELETE", "/api/servers/")
    assert [c[1] for c in deletes] == ["/api/servers/%d" % S1, "/api/servers/%d" % S2]
    assert all(c[2] == mi.SERVER_DELETE_QUERY for c in deletes)

    # Both servers were checked before either was deleted.
    checks: Set[int] = {i for i, call in enumerate(fake.calls) if call[0] == "GET" and call[1].startswith("/api/servers/")}
    assert sorted(checks)[1] < fake.index("DELETE", "/api/servers/%d" % S1)
