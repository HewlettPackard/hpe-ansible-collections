# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written cloud_affinity_group module.

The module shares its policy with cluster_affinity_group
(module_utils/affinity.py), whose tests pin it; what is here is the cloud
scope's own: the module against its generated schema, the pool a cloud's
group is created with and cannot change, and the raw JSON the scope reads
and writes -- the SDK's cloud models drop a resource permission site's id
(TestSDKContract). The module's
behaviour on a live appliance is covered by the cloud_affinity_group
integration target, which needs a VMware cloud.

"""

from __future__ import annotations

from typing import Any, Dict, List
from unittest import mock

import pytest
import yaml
from openapi import errors as sdk_errors
from openapi import models as sdk_models
from openapi.utils import marshal_json

from ansible_collections.hpe.morpheus.plugins.module_utils import affinity
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_affinity_group_gen
from ansible_collections.hpe.morpheus.plugins.modules import cloud_affinity_group as module
from ansible_collections.hpe.morpheus.tests.unit import payloads
from ansible_collections.hpe.morpheus.tests.unit.conftest import RequestJsonStub

CLOUD_ID = 2
GROUP_ID = 6045
POOL_ID = 15
GROUPS = "/api/zones/2/affinity-groups"
GROUP = "/api/zones/2/affinity-groups/6045"
BY_ID = {"cloud_id": CLOUD_ID, "id": GROUP_ID}
BY_NAME = {"cloud_id": CLOUD_ID, "name": "db-tier"}


def http_error(status: int, path: str) -> sdk_errors.SDKError:
    """The SDKError request_json() raises for an HTTP failure of a GET of ``path``."""
    return payloads.http_error(status, path)


def resource_pool(pool_type: str = "Cluster", **overrides: Any) -> sdk_models.GetCloudResourcePoolsResponse:
    """The response of GET /api/zones/{zoneId}/resource-pools/{id}: the pool a create is held to."""
    return sdk_models.GetCloudResourcePoolsResponse.model_validate({"resourcePool": {"id": POOL_ID, "name": "Cluster01", "type": pool_type, **overrides}})


@pytest.fixture(autouse=True)
def pool_is_a_cluster(sdk: mock.MagicMock) -> None:
    """Every create reads its pool first; here it is a Cluster of the cloud unless a test says otherwise."""
    sdk.clouds.get_cloud_resource_pools.return_value = resource_pool()


def get(group: Dict[str, Any]) -> Dict[str, Any]:
    """The JSON of GET .../affinity-groups/{id}."""
    return {"affinityGroup": group}


def found_by_name(stub: RequestJsonStub, group: Dict[str, Any]) -> None:
    """Answer a lookup by name: the listing, then the read of the match."""
    stub.responses += [payloads.cloud_affinity_group_listing(group), get(group)]


def writes(stub: RequestJsonStub) -> Any:
    return [(method, path, body, query) for method, path, body, query in stub.calls if method != "GET"]


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert module.RETURN.strip() == cloud_affinity_group_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """As the cluster module's, with the pool among the create-time
    attributes: the API takes a cloud group's pool at create and the module
    refuses a change, where a cluster group's pool is assigned and
    return-only."""
    options = (set(cloud_affinity_group_gen.ARGUMENT_SPEC) | set(module.MEMBER_FIELDS)) - {"id", "state"}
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

    assert set(module.ALWAYS_SENT) <= set(module.UPDATABLE_FIELDS)
    assert set(cloud_affinity_group_gen.IMMUTABLE_FIELDS) == set(module.CREATE_TIME_FIELDS) | set(module.NOT_UPDATABLE)
    assert "pool_id" in module.CREATE_TIME_FIELDS
    assert cloud_affinity_group_gen.CREATE_REQUIRED == ["cloud_id", "name"]
    assert cloud_affinity_group_gen.CREATE_DEFAULTS == {"visibility": "private"}
    # servers is generated (the group's exact membership), server_ids the
    # module's own: both are membership options, held exclusive.
    assert "servers" in cloud_affinity_group_gen.ARGUMENT_SPEC
    assert cloud_affinity_group_gen.ARGUMENT_SPEC["servers"] == {"type": "list", "elements": "int"}
    assert set(module.MEMBER_FIELDS) == {"server_ids", "servers"}


def test_the_minimum_version_is_the_documented_one():
    notes = yaml.safe_load(module.DOCUMENTATION)["notes"]

    assert any("Morpheus %s or later" % affinity.AFFINITY_GROUP_MIN_VERSION in note for note in notes)


# -- the cloud scope's own ------------------------------------------------------


def test_create_sends_the_pool_and_requires_it(request_json, run_module):
    """Morpheus requires a cloud group's pool ("No pool specified for
    affinity group") and takes it nested, as {id}; the module asks for it
    before sending anything -- and for nothing else beyond the schema's
    cloud_id and name -- and sends the active flag and the visibility the
    cluster module sends, as raw JSON, keyed as the API keys it."""
    request_json.responses = [payloads.cloud_affinity_group_listing()]

    result = run_module(module.main, BY_NAME)

    assert result["failed"] is True
    assert result["msg"] == "creating cloud affinity group 'db-tier': pool_id is required to create it"

    request_json.responses = [payloads.cloud_affinity_group_listing()]

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_SEPARATE"})

    assert result["msg"] == "creating cloud affinity group 'db-tier': pool_id is required to create it"
    assert writes(request_json) == []

    created = payloads.cloud_affinity_group(servers=[], affinityType="KEEP_SEPARATE")
    request_json.responses = [payloads.cloud_affinity_group_listing(), {"success": True, "affinityGroup": created}, get(created)]

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_SEPARATE", "pool_id": POOL_ID})

    assert result["changed"] is True
    body = {"affinityGroup": {"name": "db-tier", "active": True, "visibility": "private", "affinityType": "KEEP_SEPARATE", "pool": {"id": POOL_ID}}}
    assert writes(request_json) == [("POST", GROUPS, body, None)]
    assert result["cloud_affinity_group"]["pool_id"] == POOL_ID
    assert result["cloud_affinity_group"]["cloud_id"] == CLOUD_ID


def test_create_without_a_type_leaves_the_type_to_the_api(request_json, run_module):
    """The API gives a group created without an affinityType its own
    default, KEEP_SEPARATE, as the Terraform resource relies on: the module
    sends no type rather than ask for one, and the prediction shows the
    default the appliance will apply. The read-back is reported as it is."""
    created = payloads.cloud_affinity_group(servers=[], affinityType="KEEP_SEPARATE")
    request_json.responses = [payloads.cloud_affinity_group_listing()]

    result = run_module(module.main, {**BY_NAME, "pool_id": POOL_ID}, check_mode=True)

    assert result["changed"] is True
    assert result["cloud_affinity_group"]["affinity_type"] == "KEEP_SEPARATE"
    assert result["diff"]["after"]["affinity_type"] == "KEEP_SEPARATE"
    assert writes(request_json) == []

    request_json.responses = [payloads.cloud_affinity_group_listing(), {"success": True, "affinityGroup": created}, get(created)]

    result = run_module(module.main, {**BY_NAME, "pool_id": POOL_ID})

    assert result["changed"] is True
    body = {"affinityGroup": {"name": "db-tier", "active": True, "visibility": "private", "pool": {"id": POOL_ID}}}
    assert writes(request_json) == [("POST", GROUPS, body, None)]
    assert result["cloud_affinity_group"]["affinity_type"] == "KEEP_SEPARATE"


def test_a_create_the_api_put_under_another_pool_fails_the_task(request_json, run_module):
    """A group reported made must be the one the task described, the pool
    included: only the create sets it, read back as pool.id, and a later
    run could only refuse to change it. A create whose read-back reports
    another pool fails -- changed, since the group exists."""
    created = payloads.cloud_affinity_group(servers=[], affinityType="KEEP_SEPARATE", pool={"id": POOL_ID + 1})
    request_json.responses = [payloads.cloud_affinity_group_listing(), {"success": True, "affinityGroup": created}, get(created)]

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_SEPARATE", "pool_id": POOL_ID})

    assert result["failed"] is True
    assert result["changed"] is True
    assert "creating cloud affinity group 'db-tier': Morpheus accepted the request but afterwards its pool_id is not as the task sets" in result["msg"]
    assert result["cloud_affinity_group"]["pool_id"] == POOL_ID + 1


def test_a_group_read_without_its_membership_is_refused(request_json, run_module):
    """Every write sends the membership whole, so a read that does not carry
    the list -- taken for an empty one -- would have a rename empty the
    group. The raw read has no schema behind it: a group without a servers
    list fails the task before anything is sent."""
    for group in ({"id": GROUP_ID, "name": "db-tier", "active": True, "visibility": "private"}, {**payloads.cloud_affinity_group(), "servers": None}):
        request_json.responses = [{"affinityGroup": group}]

        result = run_module(module.main, {**BY_ID, "name": "db-tier-eu"})

        assert result["failed"] is True, group
        assert result["msg"] == "reading cloud affinity group 6045: the API reported the affinity group without its membership (servers); nothing was changed"

    assert writes(request_json) == []


def test_a_create_is_held_to_a_cluster_pool_of_the_cloud(sdk, request_json, run_module):
    """Morpheus checks neither that the pool is the cloud's nor that it is a
    cluster, and a wrong one fails at vCenter with a message that does not
    name it: the module reads the pool before the create (in check mode
    too) and refuses one the cloud does not have, or of another type."""
    sdk.clouds.get_cloud_resource_pools.side_effect = payloads.api_error("get_cloud_resource_pools", 404, "Resource pool not found")
    request_json.responses = [payloads.cloud_affinity_group_listing()]

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "pool_id": POOL_ID})

    assert result["failed"] is True
    assert result["msg"] == "creating cloud affinity group 'db-tier': cloud 2 has no resource pool 15; nothing was sent"

    sdk.clouds.get_cloud_resource_pools.side_effect = None
    sdk.clouds.get_cloud_resource_pools.return_value = resource_pool("Datacenter", name="DC01")
    request_json.responses = [payloads.cloud_affinity_group_listing()]

    result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "pool_id": POOL_ID}, check_mode=True)

    assert result["failed"] is True
    assert result["msg"] == (
        "creating cloud affinity group 'db-tier': resource pool 15 ('DC01') is of type 'Datacenter', not Cluster; a cloud affinity group "
        "is a DRS rule of a cluster. Nothing was sent"
    )
    assert writes(request_json) == []
    sdk.clouds.get_cloud_resource_pools.assert_called_with(zone_id=CLOUD_ID, id=POOL_ID)


def test_a_create_without_an_id_fails_with_the_response(request_json, run_module):
    """A POST the API accepted but answered without a group id leaves the
    module unable to read the group back; the failure carries what the API
    did answer, so there is something to diagnose."""
    for answer in ({"success": True}, {"success": True, "affinityGroup": {"name": "db-tier"}}, None):
        request_json.responses = [payloads.cloud_affinity_group_listing(), answer]

        result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "pool_id": POOL_ID})

        assert result["failed"] is True, answer
        assert result["msg"] == "creating cloud affinity group 'db-tier': the API returned no affinity group id"
        assert result["response"] == answer


def test_a_changed_pool_is_refused_with_nothing_sent(request_json, run_module):
    """The pool scopes the DRS rule and cannot move; refused as the type is,
    on an update and on a delete that names it."""
    found_by_name(request_json, payloads.cloud_affinity_group())

    result = run_module(module.main, {**BY_NAME, "pool_id": 99})

    assert result["failed"] is True
    assert "pool_id is 15, not 99" in result["msg"]
    assert "does not delete and recreate it" in result["msg"]

    found_by_name(request_json, payloads.cloud_affinity_group())

    result = run_module(module.main, {**BY_NAME, "pool_id": 99, "state": "absent"})

    assert result["failed"] is True
    assert "does not match the task (pool_id is 15, not 99); it was not deleted" in result["msg"]
    assert writes(request_json) == []


def test_the_scope_reads_and_writes_the_zones_endpoints(request_json, run_module):
    """The cloud scope's requests: the zone's endpoints, the listing paged
    and filtered by name, the PUT with the membership read again under the
    lock (572310 joined since) and the visibility the group has -- the name
    changes, the active flag does not and is not sent -- the DELETE; a 404
    is absence."""
    web_3 = {"id": 572310, "name": "web-3"}
    request_json.responses = [
        get(payloads.cloud_affinity_group(active=False)),
        get(payloads.cloud_affinity_group(active=False, servers=payloads.AFFINITY_GROUP["servers"] + [web_3])),
        {"success": True},
        get(payloads.cloud_affinity_group(name="db-tier-eu", active=False, servers=payloads.AFFINITY_GROUP["servers"] + [web_3])),
    ]

    result = run_module(module.main, {**BY_ID, "name": "db-tier-eu"})

    assert result["changed"] is True
    assert request_json.calls == [
        ("GET", GROUP, None, None),
        ("GET", GROUP, None, None),
        ("PUT", GROUP, {"affinityGroup": {"visibility": "private", "name": "db-tier-eu", "servers": [572308, 572309, 572310]}}, None),
        ("GET", GROUP, None, None),
    ]
    assert result["cloud_affinity_group"]["servers"] == [572308, 572309, 572310]
    assert result["cloud_affinity_group"]["resource_permissions"] == {"all": False, "groups": []}

    request_json.calls.clear()
    request_json.responses = [payloads.cloud_affinity_group_listing(payloads.cloud_affinity_group()), get(payloads.cloud_affinity_group()), {"success": True}]

    result = run_module(module.main, {**BY_NAME, "state": "absent"})

    assert result["changed"] is True
    assert request_json.calls[0] == ("GET", GROUPS, None, {"max": 100, "offset": 0, "name": "db-tier"})
    assert request_json.calls[-1] == ("DELETE", GROUP, None, None)

    # A delete Morpheus refused answers 200 with success false (MORPH-17987):
    # read from the raw body, it fails the task.
    request_json.responses = [get(payloads.cloud_affinity_group()), {"success": False, "msg": "Affinity group is in use"}]

    result = run_module(module.main, {**BY_ID, "state": "absent"})

    assert result["failed"] is True
    assert result["msg"] == (
        "deleting cloud affinity group 'db-tier': Morpheus accepted the request but refused the delete (success: false); the group was not deleted"
    )
    assert result["cloud_affinity_group"]["id"] == GROUP_ID

    request_json.responses = [http_error(404, GROUP)]

    result = run_module(module.main, {**BY_ID, "state": "absent"})

    assert result["changed"] is False
    assert result["cloud_affinity_group"] is None


def test_a_response_that_is_not_a_listing_fails_the_lookup(request_json, run_module):
    """Taken for an empty cloud, a malformed listing would have a lookup by
    name create a second group, or leave one it should have deleted; the
    SDK's models reject such a response for the cluster scope, so the raw
    read fails the same way."""
    for answer in ({"success": True}, {"affinityGroups": None}, None, []):
        request_json.responses = [answer]

        result = run_module(module.main, {**BY_NAME, "state": "absent"})

        assert result["failed"] is True, answer
        assert result["msg"] == "listing the affinity groups of cloud 2: the API returned no affinity group listing"

    # An entry that is not a group object with an id is no better: a lookup
    # by name would pass it over and create a second group.
    malformed: List[Any] = ["db-tier", {"name": "db-tier"}, {"id": None, "name": "db-tier"}]

    for entry in malformed:
        request_json.responses = [{"affinityGroups": [entry], "meta": {"size": 1, "total": 1, "offset": 0, "max": 100}}]

        result = run_module(module.main, {**BY_NAME, "affinity_type": "KEEP_TOGETHER", "pool_id": POOL_ID})

        assert result["failed"] is True, entry
        assert result["msg"] == "listing the affinity groups of cloud 2: the API returned an affinity group without an id"

    assert writes(request_json) == []


def test_servers_is_sent_whole_and_a_memberless_create_is_refused_on_9_1(sdk, request_json, run_module):
    """The cloud scope's raw bodies carry servers as the task gives it: the
    create's membership, and the PUT's exact list when the group's differs.
    On Morpheus 9.1 a create without a server is refused before the pool is
    read or anything is sent."""
    created = payloads.cloud_affinity_group(servers=[{"id": 572308, "name": "web-1"}])
    request_json.responses = [payloads.cloud_affinity_group_listing(), {"success": True, "affinityGroup": created}, get(created)]

    result = run_module(module.main, {**BY_NAME, "pool_id": POOL_ID, "servers": [572308]})

    assert result["changed"] is True
    body = {"affinityGroup": {"name": "db-tier", "active": True, "visibility": "private", "pool": {"id": POOL_ID}, "servers": [572308]}}
    assert writes(request_json) == [("POST", GROUPS, body, None)]

    request_json.calls.clear()
    request_json.responses = [get(payloads.cloud_affinity_group()), get(payloads.cloud_affinity_group()), {"success": True}, get(created)]

    result = run_module(module.main, {**BY_ID, "servers": [572308]})

    assert result["changed"] is True
    assert writes(request_json) == [("PUT", GROUP, {"affinityGroup": {"visibility": "private", "servers": [572308]}}, None)]
    assert result["cloud_affinity_group"]["servers"] == [572308]

    request_json.calls.clear()
    sdk.clouds.get_cloud_resource_pools.reset_mock()
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="9.1.0.2")
    request_json.responses = [payloads.cloud_affinity_group_listing()]

    result = run_module(module.main, {**BY_NAME, "pool_id": POOL_ID})

    assert result["failed"] is True
    assert result["msg"].startswith("creating cloud affinity group 'db-tier': Morpheus 9.1.0.2 refuses an affinity group with no servers")
    assert writes(request_json) == []
    sdk.clouds.get_cloud_resource_pools.assert_not_called()


class TestSDKContract:
    """Why the cloud scope bypasses the SDK's models, and what the cluster's take."""

    def test_the_cloud_models_drop_a_sites_id_on_both_sides(self):
        # The cloud specification leaves the resource permission sites
        # without properties, so the generated site models are empty: a
        # write would send sites: [{}] and a read report no group ids.
        payload = affinity.permissions_payload({"all": False, "groups": [{"id": 4, "default": True}]})

        request = sdk_models.UpdateCloudAffinityGroupResourcePermissionsRequest.model_validate(payload)
        response = sdk_models.GetCloudAffinityGroupResponse.model_validate({"affinityGroup": {"id": 1, "resourcePermissions": payload}})

        assert marshal_json(request, sdk_models.UpdateCloudAffinityGroupResourcePermissionsRequest) == '{"all":false,"sites":[{}]}'
        assert response.affinity_group is not None and response.affinity_group.resource_permissions is not None
        assert affinity.permissions_from_api(response.affinity_group.resource_permissions) == {"all": False, "groups": []}

    def test_the_cluster_models_take_the_permissions_payload(self):
        # The same dict goes into the cluster scope's typed requests whole.
        payload = affinity.permissions_payload({"all": False, "groups": [{"id": 4, "default": True}, {"id": 9}]})

        assert payload == {"all": False, "sites": [{"id": 4, "default": True}, {"id": 9, "default": False}]}

        for model in (sdk_models.SaveClusterAffinityGroupResourcePermissionsRequest, sdk_models.UpdateClusterAffinityGroupResourcePermissionsRequest):
            assert marshal_json(model.model_validate(payload), model) == '{"all":false,"sites":[{"id":4,"default":true},{"id":9,"default":false}]}'
