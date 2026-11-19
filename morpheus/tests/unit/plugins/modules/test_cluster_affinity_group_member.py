# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written cluster_affinity_group_member module.

The module's behaviour (the lookups, check/diff mode, idempotency) is
deliberately not unit-tested against a simulated Morpheus: that only proves
the module against its own model of the appliance. It is covered by the
members phase of the cluster_affinity_group integration target, which runs
only against a live appliance with an HVM cluster and servers on it.

What is here: the module against its schema -- hand-written, so held to the
module's documentation -- and one
pin per API quirk: the read-modify-write of a membership the API only
writes as a whole, what a PUT of it must carry, and the read-back that
catches a concurrent writer.

Nothing is clearable: a membership has no attributes.
"""

from __future__ import annotations

from typing import Any, Dict
from unittest import mock

import pytest
import yaml
from ansible.module_utils.common.warnings import get_warning_messages

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_gen
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_member as member_schema
from ansible_collections.hpe.morpheus.plugins.modules import cluster_affinity_group_member as module
from ansible_collections.hpe.morpheus.tests.unit import payloads
from ansible_collections.hpe.morpheus.tests.unit.conftest import RequestJsonStub

CLUSTER_ID = 15056
GROUP_ID = 6221
BY_ID = {"cluster_id": CLUSTER_ID, "affinity_group_id": GROUP_ID}
SERVERS = [{"id": 572308, "name": "web-1"}, {"id": 572309, "name": "web-2"}]
WEB_3 = {"id": 572310, "name": "web-3"}


@pytest.fixture(autouse=True)
def servers_readable(request_json_stub: RequestJsonStub) -> RequestJsonStub:
    """Every write reads the servers it carries through request_json(): stubbed for every test here, every id known unless a test says otherwise."""
    return request_json_stub


def reads(sdk: mock.MagicMock, *groups: Dict[str, Any]) -> None:
    """Answer the successive single-item reads with ``groups`` (each built with ``payloads.affinity_group``)."""
    sdk.clusters.get_cluster_affinity_group.side_effect = [payloads.get_cluster_affinity_group(**group) for group in groups]


def put_body(sdk: mock.MagicMock) -> Dict[str, Any]:
    """The affinity group payload the module handed to update_cluster_affinity_group."""
    return sdk.clusters.update_cluster_affinity_group.call_args.kwargs["affinity_group"]


# -- the module against its schema ---------------------------------------------


def test_return_doc_matches_the_schema():
    """The module returns the group, so its RETURN is the group's generated
    one -- but for servers, which the group's document describes as the group
    module's option and this module's as read-only, pointing there."""
    assert module.RETURN.strip() == member_schema.RETURN_DOC.strip()

    ours = yaml.safe_load(member_schema.RETURN_DOC)
    groups = yaml.safe_load(cluster_affinity_group_gen.RETURN_DOC)
    servers = ours["cluster_affinity_group"]["contains"].pop("servers")
    groups_servers = groups["cluster_affinity_group"]["contains"].pop("servers")

    assert ours == groups
    assert {key: value for key, value in servers.items() if key != "description"} == {
        key: value for key, value in groups_servers.items() if key != "description"
    }
    assert servers["description"] != groups_servers["description"]
    assert "Read-only here" in servers["description"][0]
    assert "servers option of hpe.morpheus.cluster_affinity_group" in servers["description"][0]


def test_the_group_modules_server_ids_the_description_points_at_exists():
    """The description sends the reader to the group module's own option,
    O(hpe.morpheus.cluster_affinity_group#module:server_ids), which that
    module declares by hand outside its generated schema. validate-modules
    checks such a link only against a module's own options, so this holds
    it to the group module's documentation and argument classification."""
    from ansible_collections.hpe.morpheus.plugins.modules import cluster_affinity_group as group_module

    description = "\n".join(yaml.safe_load(module.DOCUMENTATION)["description"])
    assert "O(hpe.morpheus.cluster_affinity_group#module:server_ids)" in description

    options = yaml.safe_load(group_module.DOCUMENTATION)["options"]
    assert options["server_ids"]["type"] == "list"
    assert options["server_ids"]["elements"] == "int"
    assert "server_ids" in group_module.MEMBER_FIELDS


def test_the_schema_is_the_documented_one():
    """The hand-written schema and the module's option documentation agree
    on the arguments, their types and what is required: there is no
    generator to keep them in step."""
    documented: Dict[str, Any] = yaml.safe_load(module.DOCUMENTATION)["options"]

    assert set(documented) == set(member_schema.ARGUMENT_SPEC)

    for name, spec in member_schema.ARGUMENT_SPEC.items():
        assert documented[name]["type"] == spec["type"], name
        assert documented[name].get("required", False) == spec.get("required", False), name
        assert documented[name].get("elements") == spec.get("elements"), name
        assert documented[name].get("choices") == spec.get("choices"), name
        assert documented[name].get("default") == spec.get("default"), name

    # A membership has no attributes to create, clear or compute.
    assert member_schema.CREATE_REQUIRED == []
    assert member_schema.IMMUTABLE_FIELDS == []
    assert member_schema.REQUIRED_ONE_OF == [["affinity_group_id", "affinity_group_name"]]
    assert member_schema.MUTUALLY_EXCLUSIVE == [["affinity_group_id", "affinity_group_name"]]


# -- API quirks the module codes around ---------------------------------------


def test_a_member_is_added_to_the_membership_the_group_has(sdk, run_module):
    """There is no call to add one server: the module reads the membership
    -- again, under the group's lock, so a server another process added
    since (572310 here) is kept -- appends its own and writes the whole
    list back, with the visibility the group has (the SDK's update model
    would otherwise fill in private) and nothing else: the API leaves
    alone what a PUT does not carry, and a name or active flag echoed from
    the read would revert a change another writer lands before the PUT.
    The diff is of that write, so 572310 is on both sides of it."""
    reads(
        sdk,
        payloads.affinity_group(servers=SERVERS[:1], active=False, visibility="public"),
        payloads.affinity_group(servers=SERVERS[:1] + [WEB_3], active=False, visibility="public"),
        payloads.affinity_group(servers=SERVERS + [WEB_3], active=False, visibility="public"),
    )
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "server_ids": [572309]})

    assert result["changed"] is True
    assert put_body(sdk) == {"visibility": "public", "servers": [572308, 572309, 572310]}
    assert result["diff"]["before"]["servers"] == [572308, 572310]
    assert result["diff"]["after"]["servers"] == [572308, 572309, 572310]
    assert result["cluster_affinity_group"]["servers"] == [572308, 572309, 572310]


def test_a_member_is_removed_from_the_membership_the_group_has(sdk, run_module):
    """The mirror of an add: the whole list, less the servers the task
    names, the others untouched; a server the group does not hold is
    nothing to remove."""
    three = payloads.affinity_group(servers=SERVERS + [WEB_3])
    reads(sdk, three, three, payloads.affinity_group(servers=SERVERS[1:2]))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "server_ids": [572310, 572308, 999], "state": "absent"})

    assert result["changed"] is True
    assert put_body(sdk)["servers"] == [572309]
    assert result["cluster_affinity_group"]["servers"] == [572309]


def test_a_member_the_group_holds_is_not_written_again(sdk, run_module):
    """A server already in the group (or, for state=absent, already out of
    it) is nothing to send: rewriting the list would touch the other
    members for no reason; a re-apply must leave a member added elsewhere
    alone."""
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "server_ids": [572308, 572309]})

    assert result["changed"] is False
    assert result["cluster_affinity_group"]["servers"] == [572308, 572309]

    result = run_module(module.main, {**BY_ID, "server_ids": [572310], "state": "absent"})

    assert result["changed"] is False
    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_a_member_another_writer_added_meanwhile_is_not_a_change(sdk, run_module):
    """The task reads the group before taking the lock and again under it.
    When another writer -- a parallel fork adding the same server -- has
    brought the membership to what the task asks for in between, there is
    nothing to send and nothing to report: the diff predicted from the first
    read did not happen."""
    reads(sdk, payloads.affinity_group(servers=SERVERS[:1]), payloads.affinity_group(servers=SERVERS), payloads.affinity_group(servers=SERVERS))

    result = run_module(module.main, {**BY_ID, "server_ids": [572309]})

    assert result["changed"] is False
    assert "diff" not in result
    assert result["cluster_affinity_group"]["servers"] == [572308, 572309]
    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_a_member_the_api_accepted_but_does_not_hold_fails_the_task(sdk, run_module):
    """The PUT succeeding is not proof the membership took: a writer that
    read before it and wrote after it has silently dropped the server again.
    The module reads the group back and fails -- changed, since the PUT went
    through -- rather than report a membership that is not there."""
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group())
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "does not hold server(s) 572310 afterwards" in result["msg"]

    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group())

    result = run_module(module.main, {**BY_ID, "server_ids": [572308], "state": "absent"})

    assert result["failed"] is True
    assert "still holds server(s) 572308 afterwards" in result["msg"]


def test_a_member_the_request_carried_but_the_group_lost_fails_the_task(sdk, run_module):
    """Every PUT carries the whole membership, so the read-back holds the
    group to every server the write carried, not only to the ones the task
    named: an add or a removal whose read-back shows another member gone was
    overwritten the same way. A removal reports both kinds at once."""
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(servers=[SERVERS[1], WEB_3]))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "the group does not hold server(s) 572308 afterwards" in result["msg"]

    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(servers=SERVERS[:1]))

    result = run_module(module.main, {**BY_ID, "server_ids": [572308], "state": "absent"})

    assert result["failed"] is True
    assert "the group does not hold server(s) 572309 and still holds server(s) 572308 afterwards" in result["msg"]


def test_a_missing_group_fails_an_add_and_satisfies_a_removal(sdk, run_module):
    """A cluster or group that does not exist is a failure for an add --
    not a membership that is silently not there (MORPH-16734) -- and nothing
    to remove from for state=absent. The API
    answers 404 for a missing cluster as for a missing group, and the
    module tells the two apart by nothing but the status: both are the
    cluster having no such group (the errors phase of the integration
    target relies on that for a cluster id that does not exist)."""
    for missing in ("Affinity group not found", "Cluster not found"):
        sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error("get_cluster_affinity_group", 404, missing)

        result = run_module(module.main, {**BY_ID, "server_ids": [572308]})

        assert result["failed"] is True, missing
        assert result["msg"] == "cluster 15056 has no affinity group 6221; the servers cannot be put into it"

    result = run_module(module.main, {**BY_ID, "server_ids": [572308], "state": "absent"})

    assert result.get("failed") is not True, result
    assert result["changed"] is False
    assert result["cluster_affinity_group"] is None
    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_a_sync_discovered_groups_members_are_not_changed(sdk, run_module):
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(source="sync")

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

    assert result["failed"] is True
    assert "was discovered by cloud sync and is managed by the cloud; its members were not changed" in result["msg"]
    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_a_combined_vm_to_host_rules_members_are_not_changed(sdk, run_module):
    """A combined VM-to-Host rule (Morpheus 9.1: host_group and vm_group
    set) holds no servers of its own; a task that would change its members
    fails as for a sync group, with nothing sent. A removal of a server it
    does not hold is nothing to do, as before."""
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(
        servers=[], hostGroup={"id": 7, "name": "hosts"}, vmGroup={"id": 8, "name": "vms"}
    )

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

    assert result["failed"] is True
    assert "is a combined VM-to-Host rule (host_group and vm_group), which holds no servers of its own; its members were not changed" in result["msg"]

    result = run_module(module.main, {**BY_ID, "server_ids": [572310], "state": "absent"})

    assert result["changed"] is False
    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_a_group_made_unwritable_before_the_lock_is_refused_under_it(sdk, run_module):
    """The refusals of a sync-discovered group and of a combined VM-to-Host
    rule are made on the first read and again on the read under the lock:
    a group another writer turned into one in between would otherwise be
    sent this write's list."""
    for fields in ({"source": "sync"}, {"hostGroup": {"id": 7, "name": "hosts"}, "vmGroup": {"id": 8, "name": "vms"}}):
        reads(sdk, payloads.affinity_group(), payloads.affinity_group(**fields))

        result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

        assert result["failed"] is True, fields
        assert result["msg"].endswith("its members were not changed")

    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_a_server_the_api_would_not_load_is_refused_before_the_write(sdk, run_module, request_json_stub):
    """Morpheus loads the servers of a write as one list and, when any one
    id is unknown or not accessible to the caller, empties the group with
    success. Every server the PUT carries is read first under the lock --
    the members that stay included, so a removal cannot lose one the user
    cannot see -- and the task's own in check mode; one the API does not
    know fails the task with nothing sent."""
    request_json_stub.servers = {572308, 572309}
    reads(sdk, payloads.affinity_group(), payloads.affinity_group())

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

    assert result["failed"] is True
    assert result["msg"].startswith("updating the members of affinity group 6221: server(s) 572310 do not exist, or this user cannot see them.")
    assert result["unreadable_server_ids"] == [572310]
    sdk.clusters.update_cluster_affinity_group.assert_not_called()

    with_web_3 = payloads.affinity_group(servers=SERVERS + [WEB_3])
    reads(sdk, with_web_3, with_web_3)

    result = run_module(module.main, {**BY_ID, "server_ids": [572308], "state": "absent"})

    assert result["failed"] is True
    assert "server(s) 572310 do not exist" in result["msg"]
    assert request_json_stub.server_reads[-2:] == [572309, 572310]
    sdk.clusters.update_cluster_affinity_group.assert_not_called()

    reads(sdk, payloads.affinity_group())

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]}, check_mode=True)

    assert result["failed"] is True
    assert "server(s) 572310 do not exist" in result["msg"]


def test_a_write_answered_500_is_decided_by_the_read_back(sdk, run_module):
    """A group with a permission row applies a write and then fails to
    render the response on Morpheus 9.0.x (MORPH-15806): the 500 says
    nothing about the write, so the read-back decides -- the change with a
    warning when it has it, a failure naming the 500 when it does not."""
    answered_500 = payloads.api_error(
        "update_cluster_affinity_group", 500, "Internal Server Error", method="PUT", path="/api/clusters/15056/affinity-groups/6221"
    )
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(servers=SERVERS + [WEB_3]))
    sdk.clusters.update_cluster_affinity_group.side_effect = answered_500

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

    assert result.get("failed") is not True, result
    assert result["changed"] is True
    assert result["cluster_affinity_group"]["servers"] == [572308, 572309, 572310]
    assert any("MORPH-15806" in warning for warning in get_warning_messages())

    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group())

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

    assert result["failed"] is True
    assert result["changed"] is False
    assert result["msg"] == (
        "updating the members of affinity group 6221: Morpheus answered Internal Server Error (HTTP 500 from PUT "
        "/api/clusters/15056/affinity-groups/6221) and the group does not hold server(s) 572310 afterwards: the write did not take"
    )

    # A membership Morpheus emptied instead -- a server it could not load --
    # is a change, and the failure says so.
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(servers=[]))

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "does not hold server(s) 572308, 572309, 572310 afterwards: the write did not all take" in result["msg"]


def test_an_empty_server_list_is_refused(sdk, run_module):
    result = run_module(module.main, {**BY_ID, "server_ids": []})

    assert result["failed"] is True
    assert result["msg"] == "server_ids must list at least one server"
    sdk.clusters.get_cluster_affinity_group.assert_not_called()


# -- the last members on Morpheus 9.1 -------------------------------------------


@pytest.mark.parametrize("check_mode", [False, True])
def test_taking_out_the_last_member_is_refused_on_morpheus_9_1(sdk, run_module, check_mode):
    """Morpheus 9.1 refuses an affinity group with no servers (400,
    ruleShape.invalid), so taking out the group's only member cannot be
    done while the group stands: the task fails before anything is sent --
    in check mode too, so that a later task cannot take the removal as done
    -- names the member and the version, and returns the group as it is."""
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="9.1.0.2")
    last = payloads.affinity_group(servers=SERVERS[:1])
    reads(sdk, last, last, last)

    result = run_module(module.main, {**BY_ID, "server_ids": [572308], "state": "absent"}, check_mode=check_mode)

    assert result["failed"] is True
    assert result["msg"] == (
        "removing the members of cluster affinity group 'web-tier' (id 6221): Morpheus 9.1.0.2 refuses to leave an affinity group with "
        "no servers, and server 572308 is the group's only member; nothing was sent. Add another member first, or remove the group, "
        "which takes its membership with it"
    )
    assert result["appliance_version"] == "9.1.0.2"
    assert result["cluster_affinity_group"]["servers"] == [572308]
    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_a_member_that_is_not_the_last_is_removed_on_morpheus_9_1(sdk, run_module):
    """Only a removal that would empty the group is kept back."""
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="9.1.0.2")
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(servers=SERVERS[1:]))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "server_ids": [572308], "state": "absent"})

    assert result["changed"] is True
    assert put_body(sdk)["servers"] == [572309]


@pytest.mark.parametrize(
    "answer", [payloads.whoami(build_version="9.0.3.1"), payloads.whoami(build_version=None), payloads.api_error("whoami", 403, "forbidden")]
)
def test_the_last_member_is_removed_below_9_1_or_on_an_unknown_version(sdk, run_module, answer):
    """Morpheus 9.0 accepts an empty group, and an unread version fails
    open: the removal is sent, and the API's answer stands."""
    if isinstance(answer, Exception):
        sdk.authentication.whoami.side_effect = answer
    else:
        sdk.authentication.whoami.return_value = answer

    last = payloads.affinity_group(servers=SERVERS[:1])
    reads(sdk, last, last, payloads.affinity_group(servers=[]))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group(servers=[])

    result = run_module(module.main, {**BY_ID, "server_ids": [572308], "state": "absent"})

    assert result["changed"] is True
    assert put_body(sdk)["servers"] == []
