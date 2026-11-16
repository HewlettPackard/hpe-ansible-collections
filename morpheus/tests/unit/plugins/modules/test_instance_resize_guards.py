# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Simulated tests of the two checks that stop a resize before it is planned or sent.

A settled instance whose read-back carries no volumes or no interfaces -- an
empty containerDetails, a server without them, or every volume filtered out
-- gives the resize nothing to match the task's against, and it would send
each as new, the root disk among them. And below Morpheus 8.1.2 a
network_interfaces or service_plan_options change cannot be applied in place,
so the module refuses it (the provider recreates the instance there). Neither
can be brought about on a live appliance -- the first needs an odd API
answer, the second an old appliance -- so the integration target cannot
reach them. This file simulates them instead, the same exception to the
policy against simulating normal behaviour (CONTRIBUTING.md, "Testing") as
test_instance_delete.py and test_instance_failed_create.py.

``FakeMorpheus`` stands in for MorpheusModule.request_json(): the instance
read (``payloads.instance()`` with the containerDetails the test chooses) and
its environment variables; any write fails the test, since both checks must
refuse before one. The appliance version comes from the SDK's whoami, which
the ``sdk`` fixture mocks.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pytest

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.modules import instance as instance_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

INSTANCE_ID = 500

ROOT_ONLY_SERVER: Dict[str, Any] = {
    "id": 801,
    "volumes": [{"id": 1, "name": "root", "rootVolume": True, "maxStorage": 21 * payloads.GB, "typeId": 1, "datastoreId": 30}],
    "interfaces": [{"id": 61, "name": "eth0", "network": {"id": 15}, "primaryInterface": True}],
}


class FakeMorpheus:
    """The reads of an update, with the containerDetails (and status) the test chooses; every write is unexpected."""

    def __init__(self, container_details: List[Dict[str, Any]], status: str = "running") -> None:
        self.container_details = container_details
        self.status = status
        self.calls: List[Tuple[str, str]] = []

    def __call__(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, query: Optional[Dict[str, Any]] = None) -> Any:
        self.calls.append((method, path))

        if method == "GET" and path == "/api/instances/%d" % INSTANCE_ID:
            return {"instance": payloads.instance(containerDetails=self.container_details, status=self.status)}

        if method == "GET" and path == "/api/instances/%d/envs" % INSTANCE_ID:
            return {"envs": []}

        raise AssertionError("unexpected request %s %s" % (method, path))

    def writes(self) -> List[Tuple[str, str]]:
        return [call for call in self.calls if call[0] != "GET"]


def run(monkeypatch: pytest.MonkeyPatch, run_module: Any, fake: FakeMorpheus, args: Dict[str, Any], check_mode: bool = False) -> Dict[str, Any]:
    monkeypatch.setattr(MorpheusModule, "request_json", fake)

    return run_module(instance_module.main, {"id": INSTANCE_ID, "wait_timeout": 60, **args}, check_mode=check_mode)


# -- a read-back with nothing to match the task's volumes or interfaces against -------


@pytest.mark.parametrize(
    "container_details, args, reason",
    [
        ([], {"volumes": [{"name": "root", "size": 20, "root_volume": True}]}, "no volumes for the instance, while the task gives 1"),
        (
            [{"id": 901, "server": {"id": 801, "interfaces": ROOT_ONLY_SERVER["interfaces"]}}],
            {"volumes": [{"name": "root", "size": 20, "root_volume": True}, {"name": "data", "size": 10}]},
            "no volumes for the instance, while the task gives 2",
        ),
        (
            # A CD drive and an external LUN are filtered out: nothing is left.
            [
                {
                    "id": 901,
                    "server": {
                        "id": 801,
                        "volumes": [
                            {"id": 3, "name": "CD Drive", "maxStorage": 0},
                            {"id": 4, "name": "lun", "storageServer": {"id": 1}, "maxStorage": payloads.GB},
                        ],
                        "interfaces": ROOT_ONLY_SERVER["interfaces"],
                    },
                }
            ],
            {"volumes": [{"name": "root", "size": 20, "root_volume": True}]},
            "no volumes for the instance, while the task gives 1",
        ),
        (
            [{"id": 901, "server": {"id": 801, "volumes": ROOT_ONLY_SERVER["volumes"]}}],
            {"network_interfaces": [{"network_id": 15}]},
            "no network interfaces for the instance, while the task gives 1",
        ),
        (
            [],
            {"volumes": [{"name": "root", "size": 20, "root_volume": True}], "network_interfaces": [{"network_id": 15}]},
            "no volumes for the instance, while the task gives 1; the API returned no network interfaces for the instance, while the task gives 1",
        ),
    ],
)
@pytest.mark.parametrize("check_mode", [False, True])
def test_a_readback_without_the_collections_the_task_gives_refuses_the_resize(monkeypatch, run_module, container_details, args, reason, check_mode):
    fake = FakeMorpheus(container_details)

    result = run(monkeypatch, run_module, fake, args, check_mode=check_mode)

    assert result["failed"]
    assert result["msg"] == "instance 500 (web-01): the API returned %s; refusing to plan a resize that would add them as new" % reason
    assert result["instance"]["id"] == INSTANCE_ID
    assert fake.writes() == []


def test_a_readback_without_the_collections_still_compares_what_the_task_gives(monkeypatch, run_module):
    # Nothing to resize: the empty read-back refuses nothing, and the task's
    # other options compare as usual (the description is the instance's own).
    fake = FakeMorpheus([])

    result = run(monkeypatch, run_module, fake, {"description": "a web server", "labels": ["web", "a"]})

    assert not result.get("failed")
    assert result["changed"] is False
    assert result["instance"]["volumes"] is None and result["instance"]["network_interfaces"] is None
    assert fake.writes() == []


@pytest.mark.parametrize("status", ["pending", "provisioning", "finishing"])
def test_check_mode_on_an_instance_still_being_created_says_so_when_it_has_no_disks_yet(monkeypatch, run_module, status):
    # settle() lets check mode compare an instance still being created as it
    # is; one without its container yet has nothing to compare the task's
    # volumes against, and the failure must name the real reason.
    monkeypatch.setattr(instance_module.InstanceModule, "warn", lambda self, message: None)
    fake = FakeMorpheus([], status=status)

    result = run(monkeypatch, run_module, fake, {"volumes": [{"name": "root", "size": 20, "root_volume": True}]}, check_mode=True)

    assert result["failed"]
    assert result["msg"] == (
        "instance 500 (web-01) is still being created (status %r), so its volumes cannot be compared yet; re-run without check mode to wait for it" % status
    )
    assert result["status"] == status
    assert fake.writes() == []


def test_a_healthy_readback_plans_the_resize(monkeypatch, run_module, sdk):
    # The same task against the full payload (root and data volumes, two
    # interfaces) is a resize, predicted in check mode: the guard is specific
    # to a read-back with nothing to match against.
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="9.0.1")
    fake = FakeMorpheus(payloads.instance()["containerDetails"])

    result = run(monkeypatch, run_module, fake, {"network_interfaces": [{"network_id": 15}, {"network_id": 16}, {"network_id": 17}]}, check_mode=True)

    assert not result.get("failed"), result
    assert result["changed"] is True
    assert [n["network_id"] for n in result["instance"]["network_interfaces"]] == [15, 16, 17]
    assert fake.writes() == []


# -- the appliance version gate of in-place interface and plan-option changes -----------

ADD_INTERFACE = {"network_interfaces": [{"network_id": 15}, {"network_id": 16}, {"network_id": 17}]}


@pytest.mark.parametrize("build_version", ["8.1.1", "8.0.11", "7.0.8-1"])
def test_an_appliance_below_8_1_2_refuses_an_in_place_interface_change(monkeypatch, run_module, sdk, build_version):
    sdk.authentication.whoami.return_value = payloads.whoami(build_version=build_version)
    fake = FakeMorpheus(payloads.instance()["containerDetails"])

    result = run(monkeypatch, run_module, fake, ADD_INTERFACE)

    assert result["failed"]
    assert result["msg"] == (
        "instance 500 (web-01): changing network_interfaces in place needs Morpheus 8.1.2 or later; this appliance is %s; "
        "the module does not recreate instances" % build_version
    )
    assert result["appliance_version"] == build_version
    assert result["instance"]["id"] == INSTANCE_ID
    assert fake.writes() == []
    sdk.authentication.whoami.assert_called_once_with()


@pytest.mark.parametrize("build_version", ["8.1.2", "8.1.2-1", "9.0.1"])
def test_an_appliance_at_or_above_8_1_2_changes_interfaces_in_place(monkeypatch, run_module, sdk, build_version):
    sdk.authentication.whoami.return_value = payloads.whoami(build_version=build_version)
    fake = FakeMorpheus(payloads.instance()["containerDetails"])

    result = run(monkeypatch, run_module, fake, ADD_INTERFACE, check_mode=True)

    assert not result.get("failed"), result
    assert result["changed"] is True
    sdk.authentication.whoami.assert_called_once_with()


@pytest.mark.parametrize(
    "answer, reason",
    [
        ("missing", "the appliance reports no version (None)"),
        ("error", "the appliance version could not be read ("),
    ],
)
def test_an_unreadable_appliance_version_warns_and_proceeds(monkeypatch, run_module, sdk, answer, reason):
    # As the provider, which skips the check when the version cannot be read.
    # The warning says why (with the API's error when whoami failed) and
    # what it means for this change.
    if answer == "missing":
        sdk.authentication.whoami.return_value = payloads.whoami()
    else:
        sdk.authentication.whoami.side_effect = payloads.api_error("whoami", 500, "Internal Server Error", method="GET", path="/api/whoami")
    warnings: List[str] = []
    monkeypatch.setattr(instance_module.InstanceModule, "warn", lambda self, message: warnings.append(message))
    fake = FakeMorpheus(payloads.instance()["containerDetails"])

    result = run(monkeypatch, run_module, fake, ADD_INTERFACE, check_mode=True)

    assert not result.get("failed"), result
    assert result["changed"] is True
    assert len(warnings) == 1
    assert warnings[0].startswith("instance 500 (web-01): %s" % reason)
    assert warnings[0].endswith("network_interfaces is changed in place regardless, which needs Morpheus 8.1.2 or later")
    if answer == "error":
        assert "HTTP 500 from GET /api/whoami" in warnings[0]


def test_the_version_is_not_read_for_other_changes(monkeypatch, run_module, sdk):
    # Only network_interfaces and service_plan_options are gated: a rename
    # (and a plan or volume change) never asks whoami.
    fake = FakeMorpheus(payloads.instance()["containerDetails"])

    result = run(monkeypatch, run_module, fake, {"name": "web-02"}, check_mode=True)

    assert not result.get("failed"), result
    assert result["changed"] is True
    sdk.authentication.whoami.assert_not_called()
