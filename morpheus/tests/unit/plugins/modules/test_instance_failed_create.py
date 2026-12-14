# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Simulated tests of what the instance module does after a failed create.

A create that fails part-way leaves an instance behind: one whose
provisioning failed, one still provisioning or awaiting approval when the
wait ran out, or one Morpheus created although the create request got no
answer. The next run finds it by name. These situations come about only when
the appliance or the network misbehaves, which a live test cannot bring about
on demand, so the integration target cannot reach them. This file simulates
them instead -- the same exception to the policy against simulating normal
behaviour (CONTRIBUTING.md, "Testing") as test_instance_delete.py. So is a
name lookup Morpheus answers with something other than a list of instances,
which must fail rather than pass for "not found".

``FakeMorpheus`` stands in for MorpheusModule.request_json(): the instance
lookup by name, the instance read (answering with a scripted series of
statuses, to simulate provisioning), its environment variables, the instance
type the create reads, and the create itself, which can be made to fail in
the ways that matter here. Polling is made instant by patching the module's
sleep.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx
import pytest
from openapi import errors as sdk_errors

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, may_have_been_acted_on
from ansible_collections.hpe.morpheus.plugins.modules import instance as instance_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

INSTANCE_ID = 500
NAME = "web-01"

CREATE_ARGS: Dict[str, Any] = {
    "name": NAME,
    "cloud_id": 3,
    "group_id": 1,
    "instance_type_id": 42,
    "layout_id": 120,
    "plan_id": 210,
    "config_hvm": {"resource_pool_id": "pool-7"},
    "network_interfaces": [{"network_id": 15}],
    "wait_timeout": 60,
}


def api_error(method: str, path: str, status: int, body: Dict[str, Any]) -> sdk_errors.SDKError:
    """The SDKError request_json() raises for a 4XX/5XX answer."""
    request = httpx.Request(method, payloads.BASE_URL + path)
    response = httpx.Response(status, text=json.dumps(body), headers={"content-type": "application/json"}, request=request)

    return sdk_errors.SDKError(response.reason_phrase or "HTTP %d" % status, response)


def no_answer(method: str, path: str) -> httpx.ReadTimeout:
    """The transport error of a request that got no answer in time."""
    return httpx.ReadTimeout("timed out", request=httpx.Request(method, payloads.BASE_URL + path))


class FakeMorpheus:
    """The endpoints of a create and of a later run's lookup, with state.

    ``statuses`` is the series of statuses successive reads of the instance
    answer with, the last one repeating; ``exists`` is whether the name lookup
    finds it.
    """

    def __init__(self, statuses: List[str], exists: bool = True, status_message: Optional[str] = None) -> None:
        self.statuses = list(statuses)
        self.exists = exists
        self.status_message = status_message
        # When set, what the name lookup answers instead of a list of instances.
        self.lookup_answer: Optional[Dict[str, Any]] = None
        self.calls: List[Tuple[str, str]] = []
        self.create: Callable[[], Any] = self._unexpected_create

    def instance(self) -> Dict[str, Any]:
        status = self.statuses[0] if len(self.statuses) == 1 else self.statuses.pop(0)

        return payloads.instance(status=status, statusMessage=self.status_message)

    def __call__(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, query: Optional[Dict[str, Any]] = None) -> Any:
        self.calls.append((method, path))

        if method == "GET" and path == "/api/instances":
            if self.lookup_answer is not None:
                return self.lookup_answer

            found = [payloads.instance(status=self.statuses[0])] if self.exists else []
            return {"instances": found, "meta": {"total": len(found)}}

        if method == "GET" and path == "/api/instances/%d" % INSTANCE_ID:
            return {"instance": self.instance()}

        if method == "GET" and path == "/api/instances/%d/envs" % INSTANCE_ID:
            return {"envs": []}

        if method == "GET" and path == "/api/instance-types/42":
            return {"instanceType": {"id": 42, "code": "ubuntu"}}

        if method == "POST" and path == "/api/instances":
            return self.create()

        raise AssertionError("unexpected request %s %s" % (method, path))

    def _unexpected_create(self) -> Any:
        raise AssertionError("the module created an instance")

    def count(self, method: str, path: str) -> int:
        return sum(1 for call in self.calls if call == (method, path))

    def writes(self) -> List[Tuple[str, str]]:
        return [call for call in self.calls if call[0] != "GET"]


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(instance_module.time, "sleep", lambda seconds: None)


def run(monkeypatch: pytest.MonkeyPatch, run_module: Any, fake: FakeMorpheus, args: Dict[str, Any], check_mode: bool = False) -> Dict[str, Any]:
    monkeypatch.setattr(MorpheusModule, "request_json", fake)

    return run_module(instance_module.main, args, check_mode=check_mode)


# -- a later run finds what a failed create left -------------------------------


@pytest.mark.parametrize("status", ["failed", "denied", "cancelled"])
def test_a_rerun_refuses_an_instance_whose_create_did_not_succeed(monkeypatch, run_module, status):
    fake = FakeMorpheus([status], status_message="no capacity on the cluster")

    result = run(monkeypatch, run_module, fake, {"name": NAME, "wait_timeout": 60})

    assert result.get("failed") is True
    assert "instance %d (%s) is in status %r: no capacity on the cluster" % (INSTANCE_ID, NAME, status) in result["msg"]
    assert "does not adopt it" in result["msg"]
    assert result["instance"] == {"id": INSTANCE_ID}
    assert not fake.writes()


@pytest.mark.parametrize("status", ["removing", "pendingRemoval"])
def test_a_rerun_refuses_an_instance_being_removed(monkeypatch, run_module, status):
    fake = FakeMorpheus([status])

    result = run(monkeypatch, run_module, fake, {"name": NAME, "wait_timeout": 60})

    assert result.get("failed") is True
    assert "is being removed (status %r)" % status in result["msg"]
    assert not fake.writes()


@pytest.mark.parametrize("still_creating", ["pending", "provisioning", "finishing"])
def test_a_rerun_waits_for_an_instance_still_being_created(monkeypatch, run_module, still_creating):
    fake = FakeMorpheus([still_creating, still_creating, "running"])

    result = run(monkeypatch, run_module, fake, {"name": NAME, "wait_timeout": 60})

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is False
    # Read until it was running, not compared as it was found.
    assert fake.count("GET", "/api/instances/%d" % INSTANCE_ID) >= 3
    assert result["instance"]["status"] == "running"
    assert not fake.writes()


def test_a_rerun_reports_a_create_that_fails_while_it_waits(monkeypatch, run_module):
    fake = FakeMorpheus(["provisioning", "failed"], status_message="the image could not be found")

    result = run(monkeypatch, run_module, fake, {"name": NAME, "wait_timeout": 60})

    assert result.get("failed") is True
    assert "instance %d: provisioning failed with status 'failed': the image could not be found" % INSTANCE_ID in result["msg"]
    assert not fake.writes()


def test_check_mode_compares_an_instance_still_being_created_without_waiting(monkeypatch, run_module):
    fake = FakeMorpheus(["provisioning"])
    warnings: List[str] = []
    monkeypatch.setattr(instance_module.InstanceModule, "warn", lambda self, message: warnings.append(message))

    result = run(monkeypatch, run_module, fake, {"name": NAME, "wait_timeout": 60}, check_mode=True)

    assert result.get("failed") is not True, result.get("msg")
    assert any("still being created (status 'provisioning')" in warning for warning in warnings)
    assert fake.count("GET", "/api/instances/%d" % INSTANCE_ID) == 1


@pytest.mark.parametrize("status", ["running", "stopped", "warning", "suspended"])
def test_a_rerun_adopts_an_instance_in_any_other_status(monkeypatch, run_module, status):
    fake = FakeMorpheus([status])

    result = run(monkeypatch, run_module, fake, {"name": NAME, "wait_timeout": 60})

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is False


# -- the create request itself gets no clear answer ----------------------------


def test_a_create_without_an_answer_reports_the_instance_morpheus_created_anyway(monkeypatch, run_module):
    fake = FakeMorpheus(["provisioning"], exists=False)

    def created_then_no_answer() -> Any:
        fake.exists = True
        raise no_answer("POST", "/api/instances")

    fake.create = created_then_no_answer

    result = run(monkeypatch, run_module, fake, CREATE_ARGS)

    assert result.get("failed") is True
    assert "Morpheus created it anyway: instance %d named %r exists now" % (INSTANCE_ID, NAME) in result["msg"]
    assert fake.count("GET", "/api/instances") == 2  # the run's lookup, then the check after the create


def test_a_create_without_an_answer_says_when_no_instance_exists(monkeypatch, run_module):
    fake = FakeMorpheus(["provisioning"], exists=False)

    def no_answer_at_all() -> Any:
        raise no_answer("POST", "/api/instances")

    fake.create = no_answer_at_all

    result = run(monkeypatch, run_module, fake, CREATE_ARGS)

    assert result.get("failed") is True
    assert "No instance named %r exists after it" % NAME in result["msg"]


def test_a_refused_create_is_not_looked_up_again(monkeypatch, run_module):
    fake = FakeMorpheus(["provisioning"], exists=False)

    def refuse() -> Any:
        raise api_error("POST", "/api/instances", 400, {"success": False, "msg": "The plan is not available"})

    fake.create = refuse

    result = run(monkeypatch, run_module, fake, CREATE_ARGS)

    assert result.get("failed") is True
    assert "anyway" not in result["msg"]
    assert "No instance named" not in result["msg"]
    assert fake.count("GET", "/api/instances") == 1


@pytest.mark.parametrize(
    "err, acted_on",
    [
        (api_error("POST", "/api/instances", 400, {"success": False}), False),
        (api_error("POST", "/api/instances", 404, {"success": False}), False),
        (api_error("POST", "/api/instances", 500, {"success": False}), True),
        (api_error("POST", "/api/instances", 504, {"success": False}), True),
        (no_answer("POST", "/api/instances"), True),
        (httpx.RemoteProtocolError("Server disconnected without sending a response."), True),
        (httpx.ConnectError("Connection refused"), False),
        (httpx.ConnectTimeout("timed out"), False),
        (httpx.PoolTimeout("timed out"), False),
    ],
)
def test_which_failed_requests_may_have_been_acted_on(err, acted_on):
    assert may_have_been_acted_on(err) is acted_on


# -- the name lookup gets an answer that is not a list of instances -------------


@pytest.mark.parametrize("answer", [{"success": False, "msg": "Access denied"}, {"meta": {"total": 0}}])
@pytest.mark.parametrize("state", ["present", "absent"])
def test_a_lookup_answer_without_a_list_fails_rather_than_finding_nothing(monkeypatch, run_module, state, answer):
    # Read as an empty page, the answer would pass for "not found": a duplicate
    # instance created, or the existing one reported absent.
    fake = FakeMorpheus(["running"])
    fake.lookup_answer = answer

    result = run(monkeypatch, run_module, fake, dict(CREATE_ARGS, state=state))

    assert result.get("failed") is True
    assert result["msg"].startswith("looking up instance %r: " % NAME), result["msg"]
    assert not fake.writes()


def test_a_create_without_an_answer_says_when_the_lookup_after_it_fails(monkeypatch, run_module):
    fake = FakeMorpheus(["provisioning"], exists=False)

    def no_answer_then_refused_lookup() -> Any:
        fake.lookup_answer = {"success": False, "msg": "Access denied"}
        raise no_answer("POST", "/api/instances")

    fake.create = no_answer_then_refused_lookup

    result = run(monkeypatch, run_module, fake, CREATE_ARGS)

    assert result.get("failed") is True
    assert "looking it up failed too; check for an instance named %r" % NAME in result["msg"]
