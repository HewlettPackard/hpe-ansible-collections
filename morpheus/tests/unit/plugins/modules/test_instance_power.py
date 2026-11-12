# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Pins of the instance module's power states (state=running|stopped|suspended).

The live round trip (running -> stopped -> running) is the integration
target's power phase. These pin what it cannot assert: the state -> action
table, the widened choices and their documentation, and the edges the module
codes around -- no call when the status is already the target, nothing fired
in check mode, the action acting on the server for a VM layout and not for a
container one, a refusal nested under ``results[<id>]`` reported rather than
waited out, a start or stop that settles elsewhere failing at once, a power
state disagreeing with the status warned about, and a held instance left
alone.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pytest
import yaml
from ansible.module_utils import basic

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_instance as mi
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import instance_gen
from ansible_collections.hpe.morpheus.plugins.modules import instance as instance_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

INSTANCE_ID = 500
PROVISION_TYPE_ID = 10

# The endpoints answer success at the top and the instance's own result nested.
ACCEPTED: Dict[str, Any] = {"success": True, "results": {str(INSTANCE_ID): {"success": True}}}


def refused(msg: str) -> Dict[str, Any]:
    """The shape api/InstancesController renders for a refusal: success at the top, the reason under results[<id>]."""
    return {"success": True, "results": {str(INSTANCE_ID): {"success": False, "msg": msg}}}


class FakeInstance:
    """GET /api/instances/{id} (and its envs, and the layout's provision type) answering a status; records every request.

    ``then`` is the sequence of statuses the instance moves through, one per
    GET, the last one holding (an instance found mid-transition that
    settles). ``after_action`` is the sequence it moves through once an action
    has been fired. ``power_state`` is reported on every server when given.
    """

    def __init__(
        self,
        status: str,
        action_answer: Optional[Dict[str, Any]] = None,
        then: Tuple[str, ...] = (),
        after_action: Tuple[str, ...] = (),
        host_type: Optional[str] = "vm",
        power_state: Optional[str] = None,
    ) -> None:
        self.instance = dict(payloads.instance(), status=status)
        self.instance["layout"] = dict(self.instance["layout"], provisionTypeId=PROVISION_TYPE_ID)
        if power_state is not None:
            for container in self.instance["containerDetails"]:
                container["server"] = dict(container["server"], powerState=power_state)
        self.statuses: List[str] = list(then)
        self.after_action = list(after_action)
        self.action_answer = ACCEPTED if action_answer is None else action_answer
        self.host_type = host_type
        self.calls: List[Tuple[str, str, Optional[Dict[str, Any]]]] = []

    def __call__(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, query: Optional[Dict[str, Any]] = None) -> Any:
        self.calls.append((method, path, query))

        if method == "GET" and path == "/api/instances/%d" % INSTANCE_ID:
            answer = {"instance": dict(self.instance)}
            if self.statuses:
                self.instance["status"] = self.statuses.pop(0)
            return answer

        if method == "GET" and path == "/api/instances/%d/envs" % INSTANCE_ID:
            return {"envs": []}

        if method == "GET" and path == "/api/provision-types/%d" % PROVISION_TYPE_ID:
            provision_type: Dict[str, Any] = {"id": PROVISION_TYPE_ID, "code": "kvm"}
            if self.host_type is not None:
                provision_type["hostType"] = self.host_type
            return {"provisionType": provision_type}

        if method == "PUT" and path.startswith("/api/instances/%d/" % INSTANCE_ID):
            self.statuses = list(self.after_action)
            if self.statuses:
                self.instance["status"] = self.statuses.pop(0)
            return self.action_answer

        raise AssertionError("unexpected request %s %s" % (method, path))

    def actions(self) -> List[Tuple[str, str]]:
        return [(method, path) for method, path, _query in self.calls if method == "PUT"]

    def action_queries(self) -> List[Optional[Dict[str, Any]]]:
        return [query for method, _path, query in self.calls if method == "PUT"]


class FakeClock:
    """A clock the module's waits run against: sleeping advances it, so a deadline is reached deterministically and at once."""

    def __init__(self) -> None:
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    fake = FakeClock()
    monkeypatch.setattr(instance_module.time, "monotonic", fake.monotonic)
    monkeypatch.setattr(instance_module.time, "sleep", fake.sleep)

    return fake


@pytest.fixture
def warnings(monkeypatch: pytest.MonkeyPatch) -> List[str]:
    """The warnings the module issued (exit_json is stubbed, so they are collected here)."""
    issued: List[str] = []
    monkeypatch.setattr(basic.AnsibleModule, "warn", lambda self, warning: issued.append(warning))

    return issued


def run(monkeypatch: pytest.MonkeyPatch, run_module: Any, fake: FakeInstance, state: str, check_mode: bool = False, **extra: Any) -> Dict[str, Any]:
    monkeypatch.setattr(MorpheusModule, "request_json", fake)

    return run_module(instance_module.main, {"id": INSTANCE_ID, "state": state, "wait_timeout": 30, **extra}, check_mode=check_mode)


def test_state_action_table():
    """start, stop, suspend reach running, stopped, suspended; any other status fires the action."""
    assert mi.POWER_ACTIONS == {"running": "start", "stopped": "stop", "suspended": "suspend"}
    assert mi.POWER_STATES == {"running": "on", "stopped": "off", "suspended": "suspended"}
    assert mi.power_action("suspended", "running") == "start"
    assert mi.power_action("unknown", "stopped") == "stop"
    assert mi.power_action("running", "suspended") == "suspend"
    for target in mi.POWER_ACTIONS:
        assert mi.power_action(target, target) is None
    assert not set(mi.POWER_TRANSITIONAL_STATUSES) & set(mi.POWER_ACTIONS)
    assert not set(mi.POWER_HELD_STATUSES) & (set(mi.POWER_TRANSITIONAL_STATUSES) | set(mi.POWER_ACTIONS))


def test_power_status_fails_fast_for_a_start_or_stop_that_settles_elsewhere():
    """A start/stop marks starting/stopping before it answers, so a status that
    is neither that nor the target means the action failed; a suspend has no
    transitional status, so running is still 'in progress' for it."""
    assert mi.power_status("stopped", "stopped", "stop") == (True, False)
    assert mi.power_status("stopping", "stopped", "stop") == (False, False)
    assert mi.power_status("running", "stopped", "stop") == (True, True)
    assert mi.power_status("stopped", "running", "start") == (True, True)
    assert mi.power_status("starting", "running", "start") == (False, False)
    assert mi.power_status("running", "suspended", "suspend") == (False, False)
    assert mi.power_status("suspended", "suspended", "suspend") == (True, False)
    assert mi.power_status("failed", "suspended", "suspend") == (True, True)


def test_power_refusal_reads_the_nested_result():
    assert mi.power_refusal(ACCEPTED, INSTANCE_ID) is None
    assert mi.power_refusal(refused("Operation not allowed when instance is in its current state: suspended"), INSTANCE_ID) == (
        "Operation not allowed when instance is in its current state: suspended"
    )
    assert mi.power_refusal({"success": False, "msg": "no"}, INSTANCE_ID) == "no"
    assert mi.power_refusal(None, INSTANCE_ID) is None


def test_state_choices_are_widened_and_documented():
    spec = instance_module.state_spec()
    generated = instance_gen.ARGUMENT_SPEC["state"]

    assert spec["choices"] == ["present", "absent", "running", "stopped", "suspended"]
    assert {k: v for k, v in spec.items() if k != "choices"} == {k: v for k, v in generated.items() if k != "choices"}

    doc = yaml.safe_load(instance_module.DOCUMENTATION)["options"]
    assert doc["state"]["choices"] == spec["choices"]
    assert doc["state"]["default"] == spec["default"]
    assert doc["state"]["type"] == spec["type"]
    assert doc["power_timeout"]["default"] == mi.DEFAULT_POWER_TIMEOUT == 300
    assert doc["power_timeout"]["type"] == "int"


@pytest.mark.parametrize("state", sorted(mi.POWER_ACTIONS))
def test_already_in_the_target_state_makes_no_call(monkeypatch, run_module, state):
    fake = FakeInstance(state)

    result = run(monkeypatch, run_module, fake, state)

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is False
    assert fake.actions() == []


def test_a_transition_waited_out_is_reported_as_it_ended(monkeypatch, run_module):
    """Found 'starting', 'running' by the time the wait is over: nothing to fire,
    not changed, and the report is the instance as the wait left it, not the
    stale read ensure_present() made."""
    fake = FakeInstance("starting", then=("running",))

    result = run(monkeypatch, run_module, fake, "running")

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is False
    assert result["instance"]["status"] == "running"
    assert fake.actions() == []


def test_check_mode_waits_out_a_transition_before_predicting(monkeypatch, run_module):
    """Found 'starting' under state=running: the real run waits and finds nothing
    to do, so check mode predicts no change too (GETs only), reporting the
    instance as the wait left it."""
    fake = FakeInstance("starting", then=("running",))

    result = run(monkeypatch, run_module, fake, "running", check_mode=True)

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is False
    assert result["instance"]["status"] == "running"
    assert fake.actions() == []


def test_check_mode_predicts_from_where_a_transition_ends(monkeypatch, run_module):
    """Found 'stopping' under state=running: once stopped, a start is due, so
    check mode predicts the change from the settled status and fires nothing."""
    fake = FakeInstance("stopping", then=("stopped",))

    result = run(monkeypatch, run_module, fake, "running", check_mode=True)

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert result["instance"]["status"] == "running"
    assert result["diff"]["before"]["status"] == "stopping"
    assert fake.actions() == []


def test_check_mode_bounds_its_wait_for_a_stuck_transition(monkeypatch, run_module, warnings):
    """A transition that never ends (a stuck 'stopping') does not hold a --check
    run for the power timeout: past the bound the change is predicted from the
    requested state and the unresolved transition is reported."""
    fake = FakeInstance("stopping")

    result = run(monkeypatch, run_module, fake, "running", check_mode=True, power_timeout=1)

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert result["instance"]["status"] == "running"
    assert any("still 'stopping'" in w and "prediction assumes" in w for w in warnings), warnings
    assert fake.actions() == []


def test_check_mode_predicts_and_fires_nothing(monkeypatch, run_module):
    fake = FakeInstance("running")

    result = run(monkeypatch, run_module, fake, "stopped", check_mode=True)

    assert result["changed"] is True
    assert result["instance"]["status"] == "stopped"
    assert result["diff"]["before"]["status"] == "running"
    assert fake.actions() == []


def test_the_action_acts_on_the_server_for_a_vm_layout(monkeypatch, run_module, warnings):
    """server=true powers the VM off; without it the appliance only stops the
    service. The layout's provision type (hostType) says which the instance is."""
    fake = FakeInstance("running", after_action=("stopping", "stopped"), host_type="vm", power_state="off")

    result = run(monkeypatch, run_module, fake, "stopped")

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert result["instance"]["status"] == "stopped"
    assert fake.actions() == [("PUT", "/api/instances/%d/stop" % INSTANCE_ID)]
    assert fake.action_queries() == [{"server": "true"}]
    assert warnings == []


def test_the_action_acts_on_the_service_for_a_container_layout(monkeypatch, run_module, warnings):
    """A container layout's server is the shared Docker host: server=true is
    not sent, as the UI does, and the host staying on is the expected outcome
    of a service stop -- no power-state warning."""
    fake = FakeInstance("running", after_action=("stopping", "stopped"), host_type="container", power_state="on")

    result = run(monkeypatch, run_module, fake, "stopped")

    assert result.get("failed") is not True, result.get("msg")
    assert fake.action_queries() == [None]
    assert warnings == []


def test_an_unknown_host_type_is_refused_before_any_action(monkeypatch, run_module):
    """Not knowing whether the layout is a container one means not knowing
    whether server=true would power off a shared host: the task fails rather
    than guess, and nothing is fired."""
    fake = FakeInstance("running", host_type=None)

    result = run(monkeypatch, run_module, fake, "stopped")

    assert result.get("failed") is True
    assert "hostType" in result["msg"]
    assert fake.actions() == []


def test_a_refused_action_fails_with_the_api_message(monkeypatch, run_module):
    """The endpoints answer success at the top; the refusal is results[<id>]."""
    fake = FakeInstance("running", action_answer=refused("Operation not allowed when instance is in its current state: running"))

    result = run(monkeypatch, run_module, fake, "suspended")

    assert result.get("failed") is True
    assert "Morpheus refused: Operation not allowed when instance is in its current state: running" in result["msg"]
    assert fake.actions() == [("PUT", "/api/instances/%d/suspend" % INSTANCE_ID)]


def test_a_start_that_settles_elsewhere_fails_fast(monkeypatch, run_module):
    """The start marks the instance starting; the sync then puts it back to
    stopped: the module fails there instead of waiting out power_timeout."""
    fake = FakeInstance("stopped", after_action=("starting", "stopped", "stopped"))

    result = run(monkeypatch, run_module, fake, "running")

    assert result.get("failed") is True
    assert "the start did not take" in result["msg"] and "'stopped'" in result["msg"]
    assert fake.actions() == [("PUT", "/api/instances/%d/start" % INSTANCE_ID)]


def test_a_suspend_waits_through_running(monkeypatch, run_module):
    """No 'suspending' exists: the instance goes running -> suspended, so running
    is not a failure for a suspend while it is in progress."""
    fake = FakeInstance("running", after_action=("running", "running", "suspended"))

    result = run(monkeypatch, run_module, fake, "suspended")

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert result["instance"]["status"] == "suspended"


def test_an_unsupported_suspend_times_out(monkeypatch, run_module):
    """A cloud without suspend does not refuse: Morpheus accepts and leaves the
    instance running, so the only ending is power_timeout -- the failure names
    the status the instance stayed in."""
    fake = FakeInstance("running", after_action=("running",))

    result = run(monkeypatch, run_module, fake, "suspended", power_timeout=1)

    assert result.get("failed") is True
    assert "did not reach 'suspended' within 1 seconds" in result["msg"]
    assert result["status"] == "running"
    assert fake.actions() == [("PUT", "/api/instances/%d/suspend" % INSTANCE_ID)]


def test_a_power_state_disagreeing_with_the_status_warns(monkeypatch, run_module, warnings):
    """Morpheus marks the status once it has processed the action, whatever the
    hypervisor did; a server still powered off after a 'running' is reported."""
    fake = FakeInstance("stopped", after_action=("starting", "running"), power_state="off")

    result = run(monkeypatch, run_module, fake, "running")

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert any("'off'" in w and "expected 'on'" in w for w in warnings), warnings


def test_a_stop_makes_no_power_state_comparison(monkeypatch, run_module, warnings):
    """A stop sets the servers' power state with the status, so after a stop the
    two cannot disagree in any informative way: no comparison, no warning."""
    fake = FakeInstance("running", after_action=("stopping", "stopped"), power_state="on")

    result = run(monkeypatch, run_module, fake, "stopped")

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert not any("cloud sync may revert" in w for w in warnings), warnings


def test_check_mode_refuses_a_suspend_of_a_stuck_stopping_instance(monkeypatch, run_module, warnings):
    """Past the bounded wait the prediction is made from where the transition
    ends -- 'stopping' as 'stopped' -- so the guards see what the real run
    would: a suspend of a stopped instance is refused, not predicted."""
    fake = FakeInstance("stopping")

    result = run(monkeypatch, run_module, fake, "suspended", check_mode=True, power_timeout=1)

    assert result.get("failed") is True
    assert "only a running instance can be suspended" in result["msg"]
    assert any("still 'stopping'" in w and "(status 'stopped')" in w for w in warnings), warnings
    assert fake.actions() == []


def test_check_mode_predicts_no_change_when_a_stuck_start_ends_running(monkeypatch, run_module, warnings):
    """A 'starting' instance that outlasts the bounded wait is predicted as
    'running', which is the requested state: no change, as the real run would
    report once the start completes."""
    fake = FakeInstance("starting")

    result = run(monkeypatch, run_module, fake, "running", check_mode=True, power_timeout=1)

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is False
    assert result["instance"]["status"] == "running"
    assert any("still 'starting'" in w and "(status 'running')" in w for w in warnings), warnings
    assert fake.actions() == []


def test_a_suspend_whose_power_state_disagrees_fails(monkeypatch, run_module):
    """Nothing corrects a suspend that did not take (the sync acts only on a
    power-state change), so a server still 'on' under a 'suspended' status is
    the failure, not a warning."""
    fake = FakeInstance("running", after_action=("suspended",), power_state="on")

    result = run(monkeypatch, run_module, fake, "suspended")

    assert result.get("failed") is True
    assert "the suspend did not take" in result["msg"] and "'on'" in result["msg"]
    assert fake.actions() == [("PUT", "/api/instances/%d/suspend" % INSTANCE_ID)]


@pytest.mark.parametrize("status", ["stopped", "unknown"])
@pytest.mark.parametrize("check_mode", [False, True])
def test_a_suspend_is_refused_unless_the_instance_is_running(monkeypatch, run_module, status, check_mode):
    """Morpheus would mark a stopped instance suspended with its VM off and the
    sync would put it back every run; the module refuses, before any action
    and in check mode alike."""
    fake = FakeInstance(status)

    result = run(monkeypatch, run_module, fake, "suspended", check_mode=check_mode)

    assert result.get("failed") is True
    assert "only a running instance can be suspended" in result["msg"] and status in result["msg"]
    assert fake.actions() == []


def test_a_transient_non_target_status_does_not_fail_the_start(monkeypatch, run_module):
    """One reading of a settled non-target status can be transient (a
    multi-container instance reads 'warning' while one container is still
    starting); the fail-fast needs two consecutive polls that agree."""
    fake = FakeInstance("stopped", after_action=("starting", "warning", "running"))

    result = run(monkeypatch, run_module, fake, "running")

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert result["instance"]["status"] == "running"


def test_check_mode_waits_out_a_create_before_predicting(monkeypatch, run_module):
    """The real run waits a create out in settle() and then finds the instance
    running; check mode compares the creating instance as it is, so without
    the bounded wait it would predict a start the real run never makes."""
    fake = FakeInstance("provisioning", then=("running",))

    result = run(monkeypatch, run_module, fake, "running", check_mode=True)

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is False
    assert result["instance"]["status"] == "running"
    assert fake.actions() == []


@pytest.mark.parametrize(
    "status, refusal",
    [
        ("pendingDeleteApproval", "not changed while that is pending"),
        ("pendingReconfigureApproval", "not changed while that is pending"),
        # Refused earlier still, by ensure_present's own guard.
        ("pendingRemoval", "is being removed"),
    ],
)
def test_a_held_instance_is_not_touched(monkeypatch, run_module, status, refusal):
    """An instance awaiting an approval or its removal: Morpheus would accept
    the action, but the pending decision is somebody else's. Each case names
    the guard that refuses it; none fires an action."""
    fake = FakeInstance(status)

    result = run(monkeypatch, run_module, fake, "stopped")

    assert result.get("failed") is True
    assert status in result["msg"]
    assert refusal in result["msg"]
    assert fake.actions() == []


def test_every_held_status_has_a_pin():
    assert set(mi.POWER_HELD_STATUSES) == {"pendingDeleteApproval", "pendingReconfigureApproval", "pendingRemoval"}
