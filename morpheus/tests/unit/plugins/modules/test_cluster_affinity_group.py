# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written cluster_affinity_group module.

The module's behaviour (lookups, idempotency, check/diff mode, the
create-time refusals) is deliberately not unit-tested against a simulated
Morpheus: that only proves the module against its own model of the
appliance. It is covered by the integration target
(tests/integration/targets/cluster_affinity_group/), which runs only against
a live appliance with an HVM cluster.

What is here: the module against its generated schema, one pin per API
quirk the module codes around -- most of them data-loss hazards (a PUT
without the membership empties the group) -- the appliance version gate,
and the serialisation contracts of the SDK models the module relies on.

tenant_ids is left out of the schema (the spec deprecates it). Version
parsing is pinned in module_utils/test_morpheus.py and the listing helpers in
module_utils/test_affinity.py.
"""

from __future__ import annotations

from typing import Any, Dict, List
from typing import get_args
from unittest import mock

import pytest
import yaml
from ansible.module_utils.common.warnings import get_warning_messages
from openapi import models as sdk_models
from openapi.utils import marshal_json

from ansible_collections.hpe.morpheus.plugins.module_utils import affinity
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_gen
from ansible_collections.hpe.morpheus.plugins.modules import cluster_affinity_group as module
from ansible_collections.hpe.morpheus.tests.unit import payloads
from ansible_collections.hpe.morpheus.tests.unit.conftest import RequestJsonStub

CLUSTER_ID = 15056
GROUP_ID = 6221
BY_ID = {"cluster_id": CLUSTER_ID, "id": GROUP_ID}
BY_NAME = {"cluster_id": CLUSTER_ID, "name": "web-tier"}
GROUP_PATH = "/api/clusters/%d/affinity-groups/%d" % (CLUSTER_ID, GROUP_ID)
SERVERS = [{"id": 572308, "name": "web-1"}, {"id": 572309, "name": "web-2"}]


def existing_group(sdk: mock.MagicMock, **fields: Any) -> None:
    """Make web-tier (with ``fields`` overridden) the group every read finds, by name or by id."""
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups(payloads.affinity_group(**fields))
    sdk.clusters.get_cluster_affinity_group.side_effect = None
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(**fields)


@pytest.fixture(autouse=True)
def servers_readable(request_json_stub: RequestJsonStub) -> RequestJsonStub:
    """Every write reads the servers it carries through request_json(): stubbed for every test here, every id known unless a test says otherwise."""
    return request_json_stub


def reads(sdk: mock.MagicMock, *groups: Dict[str, Any]) -> None:
    """Answer the successive single-item reads with ``groups`` (each built with ``payloads.affinity_group``)."""
    sdk.clusters.get_cluster_affinity_group.side_effect = [payloads.get_cluster_affinity_group(**group) for group in groups]


def put_answered_500() -> Exception:
    """The PUT's failure on a group with a permission row (Morpheus 9.0.x): applied, then 500 from the response."""
    return payloads.api_error("update_cluster_affinity_group", 500, "Internal Server Error", method="PUT", path=GROUP_PATH)


def put_body(sdk: mock.MagicMock) -> Dict[str, Any]:
    """The affinity group payload the module handed to update_cluster_affinity_group."""
    return sdk.clusters.update_cluster_affinity_group.call_args.kwargs["affinity_group"]


def post_body(sdk: mock.MagicMock) -> Dict[str, Any]:
    """The affinity group payload the module handed to save_cluster_affinity_group."""
    return sdk.clusters.save_cluster_affinity_group.call_args.kwargs["affinity_group"]


def nothing_written(sdk: mock.MagicMock) -> None:
    sdk.clusters.save_cluster_affinity_group.assert_not_called()
    sdk.clusters.update_cluster_affinity_group.assert_not_called()
    sdk.clusters.delete_cluster_affinity_group.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert module.RETURN.strip() == cluster_affinity_group_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every root option -- generated, plus the module's own server_ids -- is
    managed in exactly one way: compared and sent, refused when it differs,
    held as a must-have subset, or never sent.

    A regenerated schema with a new attribute fails here until a human decides
    how the module manages it.
    """
    # id selects the group and state what to do with it; neither is an attribute.
    options = (set(cluster_affinity_group_gen.ARGUMENT_SPEC) | set(module.MEMBER_FIELDS)) - {"id", "state"}
    buckets = {
        "UPDATABLE_FIELDS": set(module.UPDATABLE_FIELDS),
        "CREATE_TIME_FIELDS": set(module.CREATE_TIME_FIELDS),
        "NOT_UPDATABLE": set(module.NOT_UPDATABLE),
        "MEMBER_FIELDS": set(module.MEMBER_FIELDS),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    # What is always sent is something the module updates.
    assert set(module.ALWAYS_SENT) <= set(module.UPDATABLE_FIELDS)

    # The schema's immutable attributes are the create-time ones plus the
    # cluster, which is the API path rather than an attribute.
    assert set(cluster_affinity_group_gen.IMMUTABLE_FIELDS) == set(module.CREATE_TIME_FIELDS) | set(module.NOT_UPDATABLE)
    assert cluster_affinity_group_gen.CREATE_REQUIRED == ["cluster_id", "name"]
    assert cluster_affinity_group_gen.CREATE_DEFAULTS == {"visibility": "private"}

    # server_ids is the module's own: a regenerated schema that grows a
    # writable servers attribute would collide with it.
    assert "server_ids" not in cluster_affinity_group_gen.ARGUMENT_SPEC
    # servers is generated (the group's exact membership), server_ids the
    # module's own: both are membership options, held exclusive.
    assert "servers" in cluster_affinity_group_gen.ARGUMENT_SPEC
    assert cluster_affinity_group_gen.ARGUMENT_SPEC["servers"] == {"type": "list", "elements": "int"}
    assert set(module.MEMBER_FIELDS) == {"server_ids", "servers"}


def test_the_minimum_version_is_the_documented_one():
    """The version the gate enforces is the one the module's notes promise."""
    notes = yaml.safe_load(module.DOCUMENTATION)["notes"]

    assert affinity.AFFINITY_GROUP_MIN_VERSION == "8.0.10"
    assert any("Morpheus %s or later" % affinity.AFFINITY_GROUP_MIN_VERSION in note for note in notes)


# -- the appliance version gate -----------------------------------------------


def test_an_older_appliance_is_refused_before_anything_is_sent(sdk, run_module):
    """The affinity group API exists from 8.0.8 but its semantics moved until
    8.0.10 (the pool became required, names stopped being unique), so an
    older appliance is refused with a message that says so, before the
    module reads or writes a group."""
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="8.0.9.4")

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result["failed"] is True
    assert "cluster affinity groups need Morpheus 8.0.10 or later; this appliance reports version 8.0.9.4" in result["msg"]
    sdk.clusters.list_cluster_affinity_groups.assert_not_called()
    nothing_written(sdk)


@pytest.mark.parametrize("build_version", ["8.0.10", "8.0.10.1", "8.0.11", "8.1.0", "9.0.2.18", "8.0.10-rc1", " 8.0.10 ", "8.0.100"])
def test_a_new_enough_appliance_passes_the_gate(sdk, run_module, build_version):
    sdk.authentication.whoami.return_value = payloads.whoami(build_version=build_version)
    existing_group(sdk)

    result = run_module(module.main, BY_NAME)

    assert result.get("failed") is not True, result
    assert result["changed"] is False


@pytest.mark.parametrize("answer", [payloads.whoami(build_version=None), payloads.api_error("whoami", 403, "forbidden")])
def test_the_version_gate_fails_open(sdk, run_module, answer):
    """A version the module cannot read -- the whoami endpoint blocked by a
    proxy, a build string the appliance leaves empty -- does not stop it:
    the check is advisory, and failing closed would make a working appliance
    unusable over it. The group's own request then says what the appliance
    says."""
    if isinstance(answer, Exception):
        sdk.authentication.whoami.side_effect = answer
    else:
        sdk.authentication.whoami.return_value = answer

    existing_group(sdk)

    result = run_module(module.main, BY_NAME)

    assert result.get("failed") is not True, result
    assert result["changed"] is False


# -- API quirks the module codes around ---------------------------------------


def test_create_sends_an_active_group_unless_told_otherwise(sdk, run_module):
    """The API sets active from the request unconditionally -- a missing
    value is false -- against its own default of true, so a create that left
    it out would make an inactive group. The module always sends it, as it
    sends the visibility the spec defaults."""
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()
    sdk.clusters.save_cluster_affinity_group.return_value = payloads.save_cluster_affinity_group(servers=[])
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(servers=[])

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result["changed"] is True
    assert post_body(sdk) == {"name": "web-tier", "affinity_type": "KEEP_TOGETHER", "active": True, "visibility": "private"}

    sdk.clusters.save_cluster_affinity_group.reset_mock()
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(active=False)
    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "active": False, "server_ids": [572309, 572308]})

    assert result["changed"] is True
    assert post_body(sdk) == {"name": "web-tier", "affinity_type": "KEEP_TOGETHER", "active": False, "visibility": "private", "servers": [572308, 572309]}


def test_a_create_the_api_accepted_but_did_not_keep_fails_the_task(sdk, run_module):
    """A group reported made must be the one the task described: the
    read-back of a create is held to what the task set, as an update's is,
    rather than reported as a success beside a group that contradicts it.
    The affinity type as well, which only the create sets and a later run
    could only refuse to change."""
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()
    sdk.clusters.save_cluster_affinity_group.return_value = payloads.save_cluster_affinity_group()
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(visibility="public")

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "visibility": "private"})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "creating cluster affinity group 'web-tier': Morpheus accepted the request but afterwards its visibility is not as the task sets" in result["msg"]
    assert result["cluster_affinity_group"]["visibility"] == "public"

    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(affinityType="KEEP_SEPARATE")

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "afterwards its affinity_type is not as the task sets" in result["msg"]
    assert result["cluster_affinity_group"]["affinity_type"] == "KEEP_SEPARATE"


def test_a_group_read_without_its_membership_is_refused(sdk, run_module):
    """As the cloud scope's: the SDK's model leaves servers None when the
    response has no list, which the module must not take for an empty
    membership."""
    without = {key: value for key, value in payloads.affinity_group().items() if key != "servers"}
    sdk.clusters.get_cluster_affinity_group.return_value = sdk_models.GetClusterAffinityGroupResponse.model_validate({"affinityGroup": without})

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu"})

    assert result["failed"] is True
    assert result["msg"] == "reading cluster affinity group 6221: the API reported the affinity group without its membership (servers); nothing was changed"
    nothing_written(sdk)


def test_a_create_without_an_id_fails_with_the_response(sdk, run_module):
    """As the cloud scope's: the failure carries what the API answered."""
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()
    sdk.clusters.save_cluster_affinity_group.return_value = sdk_models.SaveClusterAffinityGroupResponse.model_validate({"success": True})

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result["failed"] is True
    assert result["msg"] == "creating cluster affinity group 'web-tier': the API returned no affinity group id"
    assert result["response"] == {"success": True}
    sdk.clusters.get_cluster_affinity_group.assert_not_called()


def test_create_without_a_type_leaves_the_type_to_the_api(sdk, run_module):
    """The spec leaves affinity_type optional, and the API gives a group
    created without one its own default, KEEP_SEPARATE, as the Terraform
    resource relies on: the module sends no type rather than ask for one,
    and the prediction shows the default the appliance will apply. The
    read-back is reported as it is."""
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()

    result = run_module(module.main, BY_NAME, check_mode=True)

    assert result["changed"] is True
    assert result["cluster_affinity_group"]["affinity_type"] == "KEEP_SEPARATE"
    assert result["diff"]["after"]["affinity_type"] == "KEEP_SEPARATE"
    nothing_written(sdk)

    sdk.clusters.save_cluster_affinity_group.return_value = payloads.save_cluster_affinity_group(servers=[], affinityType="KEEP_SEPARATE")
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(servers=[], affinityType="KEEP_SEPARATE")

    result = run_module(module.main, BY_NAME)

    assert result["changed"] is True
    assert post_body(sdk) == {"name": "web-tier", "active": True, "visibility": "private"}
    assert result["cluster_affinity_group"]["affinity_type"] == "KEEP_SEPARATE"


def test_a_blank_name_is_refused_before_anything_is_sent(sdk, run_module):
    """The API answers a blank name with a 403 that says nothing about the
    name (MORPH-16730); the module refuses it before any request."""
    result = run_module(module.main, {"cluster_id": CLUSTER_ID, "name": "  ", "affinity_type": "KEEP_TOGETHER"})

    assert result["failed"] is True
    assert result["msg"] == "name must not be empty"
    sdk.clusters.list_cluster_affinity_groups.assert_not_called()
    nothing_written(sdk)


def test_an_update_carries_the_live_membership(sdk, run_module):
    """The API replaces a group's membership with the list it is given and
    has no encoding for "leave it alone": a PUT without the list, or with an
    empty one, empties the group. A rename therefore sends the membership
    back -- read again under the group's lock, so a server another process
    added since the task looked (572310 here) is kept rather than evicted --
    with the visibility the group has, which the SDK's update model would
    otherwise fill in as private, and nothing else the task does not change:
    the API leaves alone what a PUT does not carry, and an active flag
    echoed from the read would revert a change another writer lands before
    the PUT."""
    reads(
        sdk,
        payloads.affinity_group(active=False, visibility="public"),
        payloads.affinity_group(active=False, visibility="public", servers=SERVERS + [{"id": 572310, "name": "web-3"}]),
        payloads.affinity_group(name="web-tier-eu", active=False, visibility="public", servers=SERVERS + [{"id": 572310, "name": "web-3"}]),
    )
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group(name="web-tier-eu")

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu"})

    assert result["changed"] is True
    assert put_body(sdk) == {"name": "web-tier-eu", "visibility": "public", "servers": [572308, 572309, 572310]}
    assert result["cluster_affinity_group"]["servers"] == [572308, 572309, 572310]
    # The diff is of the write: 572310, which joined between the task's first
    # read and the lock, is on both sides of it.
    assert result["diff"]["before"]["servers"] == [572308, 572309, 572310]
    assert result["diff"]["before"]["name"] == "web-tier"
    assert result["diff"]["after"] == result["cluster_affinity_group"]


def test_an_update_decides_what_to_send_under_the_lock(sdk, run_module):
    """The comparison is made again on the group as it is under the lock: an
    attribute the task sets, which the first read already matched, is not
    taken from the re-read when another writer changed it in between (active
    here) -- the task asked for it, and the group would otherwise end up
    with the other writer's value while the task reports success. And when
    the other writer did everything the task asks for, nothing is sent and
    no change reported."""
    web_3 = {"id": 572310, "name": "web-3"}
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(active=False, servers=SERVERS + [web_3]), payloads.affinity_group(servers=SERVERS + [web_3]))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "active": True, "server_ids": [572310]})

    assert result["changed"] is True
    assert put_body(sdk) == {"active": True, "visibility": "private", "servers": [572308, 572309, 572310]}
    assert result["cluster_affinity_group"]["active"] is True

    sdk.clusters.update_cluster_affinity_group.reset_mock()
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(servers=SERVERS + [web_3]), payloads.affinity_group(servers=SERVERS + [web_3]))

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]})

    assert result["changed"] is False
    assert "diff" not in result
    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_server_ids_add_the_missing_members_and_never_remove_one(sdk, run_module):
    """server_ids is what the group must hold, not all it holds: the servers
    it lacks are added to the membership it has, the others stay (an
    instance provisioned into the group, a member added elsewhere), and a
    group that already holds them is left alone."""
    reads(
        sdk,
        payloads.affinity_group(),
        payloads.affinity_group(),
        payloads.affinity_group(servers=SERVERS + [{"id": 572310, "name": "web-3"}]),
    )
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "server_ids": [572310, 572309]})

    assert result["changed"] is True
    assert put_body(sdk)["servers"] == [572308, 572309, 572310]
    assert result["diff"]["before"]["servers"] == [572308, 572309]
    assert result["diff"]["after"]["servers"] == [572308, 572309, 572310]

    sdk.clusters.update_cluster_affinity_group.reset_mock()
    existing_group(sdk)

    result = run_module(module.main, {**BY_ID, "server_ids": [572309]})

    assert result["changed"] is False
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
    assert "afterwards it does not hold server(s) 572310" in result["msg"]
    assert result["cluster_affinity_group"]["servers"] == [572308, 572309]


def test_a_changed_affinity_type_is_refused_with_nothing_sent(sdk, run_module):
    """Morpheus ignores affinityType on update; the module never recreates an
    object, so a different type
    is refused -- on an update, and on a delete that names it -- before
    anything is sent."""
    existing_group(sdk)

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_SEPARATE"})

    assert result["failed"] is True
    assert "affinity_type is 'KEEP_TOGETHER', not 'KEEP_SEPARATE'" in result["msg"]
    assert "does not delete and recreate it" in result["msg"]
    assert result["cluster_affinity_group"]["affinity_type"] == "KEEP_TOGETHER"

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_SEPARATE", "state": "absent"})

    assert result["failed"] is True
    assert "does not match the task (affinity_type is 'KEEP_TOGETHER', not 'KEEP_SEPARATE'); it was not deleted" in result["msg"]
    nothing_written(sdk)


def test_a_sync_discovered_group_is_read_but_never_written(sdk, run_module):
    """A group with source "sync" was discovered by cloud sync (a VMware DRS
    rule) and is rewritten by every sync cycle: the module reports it, and
    refuses to change or delete it."""
    existing_group(sdk, source="sync")

    result = run_module(module.main, BY_NAME)

    assert result["changed"] is False
    assert result["cluster_affinity_group"]["source"] == "sync"

    result = run_module(module.main, {**BY_NAME, "active": False})

    assert result["failed"] is True
    assert "was discovered by cloud sync and is managed by the cloud; it was not changed" in result["msg"]

    result = run_module(module.main, {**BY_NAME, "state": "absent"})

    assert result["failed"] is True
    assert "it was not deleted" in result["msg"]
    nothing_written(sdk)


def test_a_delete_morpheus_refused_with_a_200_fails_the_task(sdk, run_module):
    """Morpheus answers a delete it accepted as a request but refused as an
    operation with 200 and success: false (MORPH-17987), so
    the status says nothing: the body is read, and a refusal fails the task
    with the group still there, while a delete it made is reported with the
    group as it was."""
    existing_group(sdk)
    sdk.clusters.delete_cluster_affinity_group.return_value = sdk_models.DeleteClusterAffinityGroupResponse(success=False)

    result = run_module(module.main, {**BY_NAME, "state": "absent"})

    assert result["failed"] is True
    assert result.get("changed") is not True
    assert result["msg"] == (
        "deleting cluster affinity group 'web-tier': Morpheus accepted the request but refused the delete (success: false); the group was not deleted"
    )
    assert result["cluster_affinity_group"]["id"] == GROUP_ID

    existing_group(sdk)
    sdk.clusters.delete_cluster_affinity_group.return_value = payloads.delete_cluster_affinity_group()

    result = run_module(module.main, {**BY_NAME, "state": "absent"})

    assert result["changed"] is True
    assert result["cluster_affinity_group"]["id"] == GROUP_ID
    assert result["diff"] == {"before": result["cluster_affinity_group"], "after": None}


def test_a_write_answered_500_is_decided_by_the_read_back(sdk, run_module):
    """On Morpheus 9.0.x a group with a permission row applies a write and
    then fails to render the response (MORPH-15806), so a 500 from the PUT
    says nothing about the write: the module reads the group back and
    reports what took -- the change, with a warning, when the read-back
    has it; a failure naming the 500, not another writer, when it does
    not. Any other failure of the PUT is the task's, as before."""
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(name="web-tier-eu"))
    sdk.clusters.update_cluster_affinity_group.side_effect = put_answered_500()

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu"})

    assert result.get("failed") is not True, result
    assert result["changed"] is True
    assert result["cluster_affinity_group"]["name"] == "web-tier-eu"
    assert any("MORPH-15806" in warning and "HTTP 500 from PUT" in warning for warning in get_warning_messages())

    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group())

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu"})

    assert result["failed"] is True
    assert result["changed"] is False
    assert result["msg"] == (
        "updating cluster affinity group 'web-tier': Morpheus answered Internal Server Error (HTTP 500 from PUT "
        "/api/clusters/15056/affinity-groups/6221) and afterwards its name is not as the task sets: the write did not take"
    )

    # A write that took in part -- the active flag, not the name -- changed
    # the group all the same, and the failure says so.
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(active=False))

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu", "active": False})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "afterwards its name is not as the task sets: the write did not all take" in result["msg"]

    reads(sdk, payloads.affinity_group(), payloads.affinity_group())
    sdk.clusters.update_cluster_affinity_group.side_effect = payloads.api_error(
        "update_cluster_affinity_group", 400, "Validation failed", method="PUT", path=GROUP_PATH
    )

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu"})

    assert result["failed"] is True
    assert result["msg"].startswith("updating cluster affinity group 'web-tier': Validation failed (HTTP 400 from PUT ")


def test_a_create_answered_500_is_looked_for_by_name(sdk, run_module):
    """The same failure after a create would leave the group behind with no
    id in the result: the module looks the name up -- the create only runs
    when it matched nothing -- and reads the group it made, with a warning;
    a 500 that made nothing is reported as the failure it is."""
    created = payloads.affinity_group()
    sdk.clusters.list_cluster_affinity_groups.side_effect = [payloads.list_cluster_affinity_groups(), payloads.list_cluster_affinity_groups(created)]
    sdk.clusters.save_cluster_affinity_group.side_effect = payloads.api_error(
        "save_cluster_affinity_group", 500, "Internal Server Error", method="POST", path="/api/clusters/15056/affinity-groups"
    )
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group()

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result.get("failed") is not True, result
    assert result["changed"] is True
    assert result["cluster_affinity_group"]["id"] == GROUP_ID
    assert any("after making the group" in warning for warning in get_warning_messages())

    # The group it made with resource permissions answers its own read with
    # 500 too: read from the listing, the permissions it was created with
    # are neither confirmed nor denied, and the task says so.
    # The lookup by name, the recovery by name, then the listing fallback of
    # the recovered group's read and of the read-back.
    sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error("get_cluster_affinity_group", 500, "Internal Server Error")
    sdk.clusters.list_cluster_affinity_groups.side_effect = [payloads.list_cluster_affinity_groups()] + [payloads.list_cluster_affinity_groups(created)] * 3

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "resource_permissions": {"all": True, "groups": []}})

    assert result.get("failed") is not True, result
    assert result["changed"] is True
    assert any("whether the resource_permissions the write carried took cannot be read back" in warning for warning in get_warning_messages())

    # And one the API made other than described -- the type -- is a failure
    # naming the 500, and a change, since the group exists.
    sdk.clusters.get_cluster_affinity_group.side_effect = None
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(affinityType="KEEP_SEPARATE")
    sdk.clusters.list_cluster_affinity_groups.side_effect = [payloads.list_cluster_affinity_groups(), payloads.list_cluster_affinity_groups(created)]

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "afterwards its affinity_type is not as the task sets: the write did not all take" in result["msg"]

    sdk.clusters.list_cluster_affinity_groups.side_effect = None
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result["failed"] is True
    assert result["msg"].startswith("creating cluster affinity group 'web-tier': Internal Server Error (HTTP 500 from POST ")

    # Several namesakes afterwards cannot be told apart: the 500 is the
    # failure, with the caveat that one of them may be this create's.
    sdk.clusters.list_cluster_affinity_groups.side_effect = [
        payloads.list_cluster_affinity_groups(),
        payloads.list_cluster_affinity_groups(created, payloads.affinity_group(id=6222)),
    ]

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result["failed"] is True
    assert result["msg"].startswith("creating cluster affinity group 'web-tier': Internal Server Error (HTTP 500 from POST ")
    assert result["msg"].endswith("A group of that name may have been created (2 are listed now); check the cluster")


def test_a_server_the_api_would_not_load_is_refused_before_the_write(sdk, run_module, request_json_stub):
    """Morpheus loads the servers of a write as one list and, when any one
    id is unknown or not accessible to the caller, empties the group with
    success. Every id a write carries is read first -- the task's on a
    create (in check mode too), the whole list the PUT carries on an
    update, so a rename cannot lose an existing member the user cannot
    see -- and one the API does not know fails the task with nothing sent."""
    request_json_stub.servers = {572308, 572309}
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()

    for check_mode in (True, False):
        result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "server_ids": [572308, 572310]}, check_mode=check_mode)

        assert result["failed"] is True, check_mode
        assert result["msg"].startswith("creating cluster affinity group 'web-tier': server(s) 572310 do not exist, or this user cannot see them.")
        assert result["unreadable_server_ids"] == [572310]

    nothing_written(sdk)

    with_web_3 = payloads.affinity_group(servers=SERVERS + [{"id": 572310, "name": "web-3"}])
    reads(sdk, with_web_3, with_web_3)

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu"})

    assert result["failed"] is True
    assert "updating cluster affinity group 'web-tier': server(s) 572310 do not exist" in result["msg"]
    assert request_json_stub.server_reads[-3:] == [572308, 572309, 572310]
    nothing_written(sdk)

    # An update's check mode is held to the task's own ids at least.
    reads(sdk, payloads.affinity_group())

    result = run_module(module.main, {**BY_ID, "server_ids": [572310]}, check_mode=True)

    assert result["failed"] is True
    assert "server(s) 572310 do not exist" in result["msg"]


def test_a_server_of_another_cluster_is_refused_before_the_write(sdk, run_module, request_json_stub):
    """Morpheus does not check that a server belongs to the cluster, and a
    KEEP_TOGETHER rule with a foreign member pins placement to a host
    outside it. A server that reports a host not among the cluster's, or a
    cloud not the cluster's, is refused before anything is sent; one that
    reports neither is let through without the cluster being read, so a
    cluster type that reports neither is never blocked."""
    sdk.clusters.get_cluster.return_value = sdk_models.GetClusterResponse.model_validate(
        {"cluster": {"id": CLUSTER_ID, "name": "Duck", "zone": {"id": 1, "name": "hvm"}, "servers": [{"id": 1, "name": "hvm-host"}]}}
    )
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()
    request_json_stub.server_bodies = {
        572308: {"id": 572308, "parentServer": {"id": 1, "name": "hvm-host"}, "zone": {"id": 1, "name": "hvm"}},
        572309: {"id": 572309, "parentServer": {"id": 99, "name": "other-host"}, "zone": {"id": 1, "name": "hvm"}},
        572310: {"id": 572310, "zone": {"id": 2, "name": "esxi"}},
    }

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "server_ids": [572308, 572309, 572310]})

    assert result["failed"] is True
    assert result["msg"] == (
        "creating cluster affinity group 'web-tier': server(s) 572309 (host 99, cloud 1), 572310 (host None, cloud 2) are not on "
        "cluster 15056. Morpheus does not check that, and a KEEP_TOGETHER rule would pin placement to a host outside the cluster; "
        "nothing was sent"
    )
    nothing_written(sdk)

    sdk.clusters.get_cluster.reset_mock()
    request_json_stub.server_bodies = {572308: {"id": 572308, "parentServer": {"id": 1}, "zone": {"id": 1}}}
    sdk.clusters.save_cluster_affinity_group.return_value = payloads.save_cluster_affinity_group()
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group()

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "server_ids": [572308, 572309]})

    assert result["changed"] is True
    assert sdk.clusters.get_cluster.call_count == 1


def test_a_403_on_a_server_read_names_the_hosts_permission(sdk, run_module, request_json_stub):
    """A 403 from GET /api/servers/{id} is the endpoint's gate (admin-servers
    at read), not a server the user cannot see: every id would answer it,
    so it is the task's failure, naming the permission, not a bad id."""
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()
    request_json_stub.server_errors = {572308: payloads.http_error(403, "/api/servers/572308")}

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "server_ids": [572308]})

    assert result["failed"] is True
    assert "admin-servers" in result["msg"]
    nothing_written(sdk)


def test_a_combined_vm_to_host_rule_is_read_but_not_written(sdk, run_module):
    """A combined VM-to-Host rule (Morpheus 9.1: host_group and vm_group
    set) has no server list, and every PUT here carries one; it is read,
    and a task that would change it fails with nothing sent."""
    existing_group(sdk, hostGroup={"id": 7, "name": "hosts"}, vmGroup={"id": 8, "name": "vms"})

    result = run_module(module.main, BY_NAME)

    assert result["changed"] is False
    assert result["cluster_affinity_group"]["host_group"] == {"id": 7, "name": "hosts"}

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu"})

    assert result["failed"] is True
    assert "is a combined VM-to-Host rule (host_group and vm_group)" in result["msg"]
    assert result["msg"].endswith("it was not changed")
    nothing_written(sdk)


def test_a_group_made_unwritable_before_the_lock_is_refused_under_it(sdk, run_module):
    """The refusals of a sync-discovered group and of a combined VM-to-Host
    rule are made on the first read and again on the read under the lock:
    a group another writer turned into a combined rule in between would
    otherwise be sent this write's server list."""
    for fields in ({"source": "sync"}, {"hostGroup": {"id": 7, "name": "hosts"}, "vmGroup": {"id": 8, "name": "vms"}}):
        reads(sdk, payloads.affinity_group(), payloads.affinity_group(**fields))

        result = run_module(module.main, {**BY_ID, "name": "web-tier-eu"})

        assert result["failed"] is True, fields
        assert result["msg"].endswith("it was not changed")

    nothing_written(sdk)


def test_a_listed_group_the_read_refuses_is_named_for_what_it_is(sdk, run_module):
    """The listing renders other tenants' public groups too, which the read
    then refuses with a 404: a by-name hit on one is not "the cluster no
    longer has it", nor a name this tenant can create under."""
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups(payloads.affinity_group())
    sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error("get_cluster_affinity_group", 404, "Affinity group not found")

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result["failed"] is True
    assert result["msg"] == (
        "looking up cluster affinity group 'web-tier': the cluster's listing has affinity group 6221 of that name, but it cannot be read: "
        "another tenant's group made public, or one deleted meanwhile. Select the group by id, or use a name of this tenant's own"
    )
    nothing_written(sdk)


def test_a_403_names_the_permission_the_call_needs(sdk, run_module):
    """The API's 403 body does not say which permission it wants: the
    listing is gated on the clouds permission at read and the create on
    the clusters and storage permissions at full, so the failure says so."""
    sdk.clusters.list_cluster_affinity_groups.side_effect = payloads.api_error("list_cluster_affinity_groups", 403, "Forbidden")

    result = run_module(module.main, BY_NAME)

    assert result["failed"] is True
    assert "admin-zones" in result["msg"]

    sdk.clusters.list_cluster_affinity_groups.side_effect = None
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()
    sdk.clusters.save_cluster_affinity_group.side_effect = payloads.api_error("save_cluster_affinity_group", 403, "Forbidden")

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER"})

    assert result["failed"] is True
    assert "infrastructure-cluster" in result["msg"] and "infrastructure-storage" in result["msg"]


def test_a_group_whose_own_endpoint_fails_is_read_from_the_listing(sdk, run_module):
    """A group that was ever sent tenant permissions answers its single-item
    GET with 500 from then on, although the listing still renders it
    (MORPH-15806). The module reads it from the listing, says so, and leaves
    the resource permissions -- which the listing lacks -- unknown."""
    sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error("get_cluster_affinity_group", 500, "Internal Server Error")
    # The listing carries 11 of the 13 fields: no tenants, no resource permissions.
    listed = {key: value for key, value in payloads.affinity_group().items() if key not in ("tenants", "resourcePermissions")}
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups(listed)

    result = run_module(module.main, BY_ID)

    assert result.get("failed") is not True, result
    assert result["changed"] is False
    assert result["cluster_affinity_group"]["id"] == GROUP_ID
    assert result["cluster_affinity_group"]["resource_permissions"] is None
    # module.warn() collects into ansible-core's global list, which exit_json
    # (patched out here) would have copied into the result.
    assert any("MORPH-15806" in warning for warning in get_warning_messages())
    # Any other 500 of the endpoint takes the same route, so the warning
    # says what the appliance answered, for the reader to tell them apart.
    assert any("Internal Server Error (HTTP 500 from GET " in warning for warning in get_warning_messages())

    sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error("get_cluster_affinity_group", 404, "Affinity group not found")

    result = run_module(module.main, {**BY_ID, "state": "absent"})

    assert result["changed"] is False
    assert result["cluster_affinity_group"] is None


def test_a_partial_read_takes_the_resource_permissions_whole_or_not_at_all(sdk, run_module):
    """A group read from the listing comes without its resource permissions,
    so there is nothing to merge the task's sub-options with: a block with
    all but not groups (or the reverse) would go to the API with a
    sub-option missing, and what it makes of that is undocumented. Such a
    task is refused before anything is sent -- whether the partial read is
    the first one or the re-read under the lock -- and a whole block goes
    as given."""
    listed = {key: value for key, value in payloads.affinity_group().items() if key not in ("tenants", "resourcePermissions")}
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups(listed)
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()
    unreadable = payloads.api_error("get_cluster_affinity_group", 500, "Internal Server Error")
    refused = (
        "updating cluster affinity group 'web-tier': its resource permissions could not be read, so the task's cannot be merged with "
        "them, and all without groups (or groups without all) would leave a sub-option to the API; give both, or leave "
        "resource_permissions out. Nothing was changed"
    )

    for reads_before_refusal in ([unreadable], [payloads.get_cluster_affinity_group(), unreadable]):
        sdk.clusters.get_cluster_affinity_group.side_effect = reads_before_refusal

        result = run_module(module.main, {**BY_ID, "resource_permissions": {"all": True}})

        assert result["failed"] is True, reads_before_refusal
        assert result["msg"] == refused
        nothing_written(sdk)

    # Such a group answers the PUT itself with 500 after applying it (its
    # response renders as its GET does); the read-back from the listing
    # decides what it can, and the write is reported as taken, with the
    # warning -- and the permissions, which the listing cannot show, as
    # neither confirmed nor denied.
    sdk.clusters.get_cluster_affinity_group.side_effect = [unreadable, unreadable, unreadable]
    sdk.clusters.update_cluster_affinity_group.side_effect = put_answered_500()

    result = run_module(module.main, {**BY_ID, "resource_permissions": {"all": True, "groups": [{"id": 9, "default": True}, {"id": 4}]}})

    assert result["changed"] is True
    assert put_body(sdk)["resource_permissions"] == {"all": True, "sites": [{"id": 4, "default": False}, {"id": 9, "default": True}]}
    assert any("Morpheus answered Internal Server Error (HTTP 500 from PUT " in warning for warning in get_warning_messages())
    assert any("whether the resource_permissions the write carried took cannot be read back" in warning for warning in get_warning_messages())


def test_a_partial_read_does_not_outlive_the_read_that_made_it(sdk, run_module):
    """The first read fell back to the listing (a passing 500) and the
    re-read under the lock did not: the whole re-read is compared, and
    already having what the task asks for, nothing is sent and no change
    reported -- rather than the block sent as given because an earlier
    read could not see it."""
    granted = {"all": True, "sites": [{"id": 4, "default": False}]}
    listed = {key: value for key, value in payloads.affinity_group().items() if key not in ("tenants", "resourcePermissions")}
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups(listed)
    sdk.clusters.get_cluster_affinity_group.side_effect = [
        payloads.api_error("get_cluster_affinity_group", 500, "Internal Server Error"),
        payloads.get_cluster_affinity_group(resourcePermissions=granted),
        payloads.get_cluster_affinity_group(resourcePermissions=granted),
    ]

    result = run_module(module.main, {**BY_ID, "resource_permissions": {"all": True, "groups": [{"id": 4}]}})

    assert result["changed"] is False
    assert result["cluster_affinity_group"]["resource_permissions"] == {"all": True, "groups": [{"id": 4, "default": False}]}
    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_an_attribute_the_api_accepted_but_the_group_lost_fails_the_task(sdk, run_module):
    """The read-back holds the group to everything the task sets, not only
    to the membership: a PUT the API accepted whose read-back shows the old
    name and active flag was overwritten the same way as a lost member, and
    the task fails -- changed, since the PUT went through -- rather than
    report a change beside a group that does not show it."""
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group())
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu", "active": False})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "afterwards its active, name are not as the task sets" in result["msg"]
    assert result["cluster_affinity_group"]["name"] == "web-tier"


def test_a_read_back_from_the_listing_cannot_check_the_resource_permissions(sdk, run_module):
    """The listing does not carry the resource permissions, so a read-back
    that had to come from it does not hold the group to them -- as given,
    they would always read as lost -- while the rest of the task is held."""
    listed = {key: value for key, value in payloads.affinity_group(name="web-tier-eu").items() if key not in ("tenants", "resourcePermissions")}
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups(listed)
    sdk.clusters.get_cluster_affinity_group.side_effect = [
        payloads.get_cluster_affinity_group(),
        payloads.get_cluster_affinity_group(),
        payloads.api_error("get_cluster_affinity_group", 500, "Internal Server Error"),
    ]
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu", "resource_permissions": {"all": True}})

    assert result["changed"] is True
    assert put_body(sdk)["resource_permissions"] == {"all": True, "sites": []}
    assert result["cluster_affinity_group"]["name"] == "web-tier-eu"
    assert result["cluster_affinity_group"]["resource_permissions"] is None


def test_a_member_the_request_carried_but_the_group_lost_fails_the_task(sdk, run_module):
    """Every PUT carries the whole membership, so the read-back holds the
    group to every server the write carried, not only to the ones the task
    listed: a rename whose read-back shows a member gone was overwritten
    the same way."""
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(name="web-tier-eu", servers=SERVERS[:1]))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "name": "web-tier-eu"})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "afterwards it does not hold server(s) 572309" in result["msg"]


def test_resource_permissions_compare_as_the_appliance_stores_them(sdk, run_module):
    """The API reports the permission groups as "sites" in its own order,
    with a default flag it may leave out; the task's groups are compared in
    the same form, so a list that differs only in order or an omitted
    default is not a change, and are sent as sites when they do differ."""
    existing_group(sdk, resourcePermissions={"all": False, "sites": [{"id": 9, "default": True}, {"id": 4}]})

    result = run_module(module.main, {**BY_ID, "resource_permissions": {"all": False, "groups": [{"id": 4, "default": False}, {"id": 9, "default": True}]}})

    assert result["changed"] is False
    sdk.clusters.update_cluster_affinity_group.assert_not_called()


def test_a_resource_permission_sub_option_left_out_is_neither_compared_nor_cleared(sdk, run_module):
    """A task that sets resource_permissions.all alone leaves groups out:
    it is not compared, and the PUT carries the group's own sites beside
    the new flag -- taken for an empty list, it would have been sent as
    sites: [] and cleared the group's access."""
    granted = {"all": False, "sites": [{"id": 9, "default": True}, {"id": 4}]}
    existing_group(sdk, resourcePermissions=granted)

    result = run_module(module.main, {**BY_ID, "resource_permissions": {"all": False}})

    assert result["changed"] is False
    sdk.clusters.update_cluster_affinity_group.assert_not_called()

    before = payloads.affinity_group(resourcePermissions=granted)
    reads(sdk, before, before, payloads.affinity_group(resourcePermissions={**granted, "all": True}))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "resource_permissions": {"all": True}})

    assert result["changed"] is True
    assert put_body(sdk)["resource_permissions"] == {"all": True, "sites": [{"id": 4, "default": False}, {"id": 9, "default": True}]}
    assert result["diff"]["after"]["resource_permissions"] == {"all": True, "groups": [{"id": 4, "default": False}, {"id": 9, "default": True}]}

    granted = {"all": True, "sites": [{"id": 4, "default": False}]}
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(resourcePermissions=granted))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "resource_permissions": {"all": True, "groups": [{"id": 4}]}})

    assert result["changed"] is True
    assert put_body(sdk)["resource_permissions"] == {"all": True, "sites": [{"id": 4, "default": False}]}


# -- servers: the exact membership, and the Morpheus 9.1 member requirement ----


RULE_SHAPE_REFUSAL = (
    "Morpheus 9.1.0.2 refuses an affinity group with no servers (an affinity rule needs either a servers list or a VM group "
    "and a host group), so a group on this version needs at least one server"
)


def test_servers_is_the_exact_membership_sent_whole(sdk, run_module):
    """servers is the whole membership: the create sends it, and an update
    whose membership differs as a set sends exactly the task's list -- a
    member it does not name is evicted -- and predicts it in check mode. The
    same set in another order is no change."""
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()
    sdk.clusters.save_cluster_affinity_group.return_value = payloads.save_cluster_affinity_group()
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group()

    result = run_module(module.main, {**BY_NAME, "servers": [572309, 572308]})

    assert result["changed"] is True
    assert post_body(sdk) == {"name": "web-tier", "active": True, "visibility": "private", "servers": [572308, 572309]}

    web_3 = [SERVERS[0], {"id": 572310, "name": "web-3"}]
    sdk.clusters.save_cluster_affinity_group.reset_mock()
    existing_group(sdk)

    result = run_module(module.main, {**BY_ID, "servers": [572310, 572308]}, check_mode=True)

    assert result["changed"] is True
    assert result["cluster_affinity_group"]["servers"] == [572308, 572310]
    assert result["diff"]["before"]["servers"] == [572308, 572309]
    assert result["diff"]["after"]["servers"] == [572308, 572310]
    nothing_written(sdk)

    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(servers=web_3))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group(servers=web_3)

    result = run_module(module.main, {**BY_ID, "servers": [572310, 572308]})

    assert result["changed"] is True
    assert put_body(sdk) == {"visibility": "private", "servers": [572308, 572310]}
    assert result["cluster_affinity_group"]["servers"] == [572308, 572310]

    sdk.clusters.update_cluster_affinity_group.reset_mock()
    existing_group(sdk)

    result = run_module(module.main, {**BY_ID, "servers": [572309, 572308]})

    assert result["changed"] is False
    nothing_written(sdk)


def test_a_member_servers_does_not_list_left_after_the_write_fails_the_task(sdk, run_module):
    """The read-back is held to servers exactly: a member the PUT evicted
    and the group still holds -- another writer re-added it -- fails the
    task rather than report a membership that is not the task's."""
    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group())
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group()

    result = run_module(module.main, {**BY_ID, "servers": [572308]})

    assert result["failed"] is True
    assert result["changed"] is True
    assert put_body(sdk)["servers"] == [572308]
    assert "afterwards it holds server(s) 572309, which servers does not list" in result["msg"]


def test_servers_and_server_ids_are_mutually_exclusive(sdk, run_module):
    """One owns the whole membership, the other only adds to it."""
    result = run_module(module.main, {**BY_NAME, "servers": [572308], "server_ids": [572309]})

    assert result["failed"] is True
    assert "mutually exclusive: servers|server_ids" in result["msg"]
    sdk.clusters.list_cluster_affinity_groups.assert_not_called()


@pytest.mark.parametrize("check_mode", [False, True])
@pytest.mark.parametrize("args", [{}, {"servers": []}, {"server_ids": []}])
def test_a_memberless_create_is_refused_on_morpheus_9_1(sdk, run_module, check_mode, args):
    """Morpheus 9.1 refuses a group with no servers (400, ruleShape.invalid):
    the module refuses the create before sending it, naming the version, in
    check mode too."""
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="9.1.0.2")
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()

    result = run_module(module.main, {**BY_NAME, **args}, check_mode=check_mode)

    assert result["failed"] is True
    assert result["msg"].startswith("creating cluster affinity group 'web-tier': " + RULE_SHAPE_REFUSAL)
    assert result["msg"].endswith("Nothing was sent")
    assert result["appliance_version"] == "9.1.0.2"
    nothing_written(sdk)


def test_an_update_that_would_empty_the_group_is_refused_on_morpheus_9_1(sdk, run_module):
    """servers: [] would empty the group, which 9.1 refuses; a group with
    members passes, and so does a rename that leaves its servers alone."""
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="9.1.0.2")
    existing_group(sdk)

    for check_mode in (True, False):
        result = run_module(module.main, {**BY_ID, "servers": []}, check_mode=check_mode)

        assert result["failed"] is True
        assert result["msg"].startswith("updating cluster affinity group 'web-tier': " + RULE_SHAPE_REFUSAL)
        nothing_written(sdk)

    result = run_module(module.main, {**BY_ID, "servers": [572308]}, check_mode=True)

    assert result["changed"] is True


@pytest.mark.parametrize(
    "answer", [payloads.whoami(build_version="9.0.3.1"), payloads.whoami(build_version=None), payloads.api_error("whoami", 403, "forbidden")]
)
def test_nothing_is_pre_empted_below_9_1_or_on_an_unknown_version(sdk, run_module, answer):
    """Morpheus 9.0 accepts an empty group, and an unread version fails
    open: the memberless create and the emptying update are sent, and the
    API's answer stands."""
    if isinstance(answer, Exception):
        sdk.authentication.whoami.side_effect = answer
    else:
        sdk.authentication.whoami.return_value = answer

    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups()
    sdk.clusters.save_cluster_affinity_group.return_value = payloads.save_cluster_affinity_group(servers=[])
    sdk.clusters.get_cluster_affinity_group.return_value = payloads.get_cluster_affinity_group(servers=[])

    result = run_module(module.main, BY_NAME)

    assert result.get("failed") is not True, result
    sdk.clusters.save_cluster_affinity_group.assert_called_once()

    reads(sdk, payloads.affinity_group(), payloads.affinity_group(), payloads.affinity_group(servers=[]))
    sdk.clusters.update_cluster_affinity_group.return_value = payloads.update_cluster_affinity_group(servers=[])

    result = run_module(module.main, {**BY_ID, "servers": []})

    assert result.get("failed") is not True, result
    assert put_body(sdk)["servers"] == []


class TestSDKContract:
    """The SDK behaviours the module relies on: how the request models go on the wire."""

    @staticmethod
    def update_request(**fields: Any) -> sdk_models.UpdateClusterAffinityGroupRequestBody:
        return sdk_models.UpdateClusterAffinityGroupRequestBody(affinity_group=sdk_models.UpdateClusterAffinityGroupAffinityGroupRequest.model_validate(fields))

    def test_the_update_model_fills_in_a_private_visibility(self):
        # Left out, visibility is serialised as the spec default -- a partial
        # PUT would make a public group private -- so the module always sends
        # the group's own value.
        request = self.update_request(name="g")

        assert marshal_json(request, sdk_models.UpdateClusterAffinityGroupRequestBody) == '{"affinityGroup":{"name":"g","visibility":"private"}}'

    def test_a_missing_server_list_and_an_empty_one_differ_on_the_wire(self):
        # None drops the key and [] is sent; the API empties the group for
        # either, which is why the module always sends the whole membership.
        omitted = self.update_request(name="g", active=True, visibility="public", servers=None)
        empty = self.update_request(name="g", active=True, visibility="public", servers=[])

        assert marshal_json(omitted, sdk_models.UpdateClusterAffinityGroupRequestBody) == '{"affinityGroup":{"name":"g","active":true,"visibility":"public"}}'
        assert marshal_json(empty, sdk_models.UpdateClusterAffinityGroupRequestBody) == (
            '{"affinityGroup":{"name":"g","active":true,"servers":[],"visibility":"public"}}'
        )

    def test_the_membership_is_ids_on_the_way_in_and_objects_on_the_way_out(self):
        # The request takes server ids; the response reports {id, name}
        # objects, which server_ids() reduces back to ids for the comparison.
        request = sdk_models.SaveClusterAffinityGroupRequestBody(
            affinity_group=sdk_models.SaveClusterAffinityGroupAffinityGroupRequest.model_validate(
                {"name": "g", "affinity_type": "KEEP_SEPARATE", "active": True, "visibility": "private", "servers": [3, 1]}
            )
        )
        response = payloads.get_cluster_affinity_group(servers=[{"id": 3, "name": "c"}, {"id": 1, "name": "a"}])

        assert marshal_json(request, sdk_models.SaveClusterAffinityGroupRequestBody) == (
            '{"affinityGroup":{"name":"g","affinityType":"KEEP_SEPARATE","active":true,"servers":[3,1],"visibility":"private"}}'
        )
        assert response.affinity_group is not None
        assert affinity.server_ids(response.affinity_group.servers) == [1, 3]

    def test_the_schemas_affinity_types_are_the_sdks(self):
        # The SDK (a newer spec) also knows the unreleased KEEP_*_MUST types,
        # which the generated schema holds back; the generated choices must
        # stay within
        # what the SDK's literal accepts, or a create would be rejected by
        # the SDK's own validation before it is sent.
        choices: List[str] = cluster_affinity_group_gen.ARGUMENT_SPEC["affinity_type"]["choices"]

        assert set(choices) == {"KEEP_TOGETHER", "KEEP_SEPARATE"}
        assert set(choices) <= set(get_args(sdk_models.SaveClusterAffinityGroupAffinityTypeRequest))
