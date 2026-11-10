# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the cluster_affinity_group_info lookup module.

The lookups themselves (by id, by name, not found, same-name groups) are
deliberately not unit-tested against a simulated Morpheus; they are covered
by the integration target
(tests/integration/targets/cluster_affinity_group_info/), which runs only
against a live appliance.

What is here: the module against its generated schema, the provider's
selector-validation test (refused before any API call, so a live appliance
adds nothing), and the version gate the module applies before any affinity
call.

Provider unit tests (datasources/clusteraffinitygroup/datasource_internal_test.go):
  TestUnitAffinityGroupAsStateResourcePermissionGroups -> test_every_computed_field_is_returned
      (the mapping, resource permission groups included)
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import cluster_affinity_group_info as module
from ansible_collections.hpe.morpheus.tests.unit import payloads

CLUSTER_ID = 12


def assert_no_affinity_call(sdk: mock.MagicMock) -> None:
    sdk.clusters.get_cluster_affinity_group.assert_not_called()
    sdk.clusters.list_cluster_affinity_groups.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert module.RETURN.strip() == cluster_affinity_group_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    # Site 2 carries no default: reported false, the canonical form the notes name.
    api_group = payloads.get_cluster_affinity_group(
        resourcePermissions={"all": False, "sites": [{"id": 3, "default": True}, {"id": 2}]},
        tenants=[{"id": 5}],
        hostGroup={"id": 8, "name": "hosts"},
        vmGroup={"id": 9, "name": "vms"},
    ).affinity_group
    assert api_group is not None
    mapped = module.cluster_affinity_group_from_api(api_group, CLUSTER_ID).to_dict(omit_none=False)

    assert set(cluster_affinity_group_info_gen.COMPUTED_FIELDS) <= {name for name, value in mapped.items() if value is not None}
    assert set(mapped) == set(cluster_affinity_group_info_gen.COMPUTED_FIELDS) | {"cluster_id"}
    assert mapped["resource_permissions"] == {"all": False, "groups": [{"id": 2, "default": False}, {"id": 3, "default": True}]}


def test_required_one_of_is_added_by_hand():
    """The generated schema carries no required_one_of (the provider's "at least one" is a Read-time error)."""
    assert cluster_affinity_group_info_gen.REQUIRED_ONE_OF == []

    with mock.patch.object(module, "MorpheusModule", side_effect=RuntimeError("stop")) as constructor:
        try:
            module.main()
        except RuntimeError:
            pass

    assert constructor.call_args.kwargs["required_one_of"] == [["id", "name"]]


# -- selectors (ported from the provider) ------------------------------------


def test_cluster_id_alone_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindClusterAffinityGroupNoSearchAttrs (datasources/clusteraffinitygroup/datasource_test.go:151)."""
    result = run_module(module.main, {"cluster_id": CLUSTER_ID})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_affinity_call(sdk)
    sdk.authentication.whoami.assert_not_called()


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    result = run_module(module.main, {"cluster_id": CLUSTER_ID, "id": 1, "name": "web-tier"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_affinity_call(sdk)


# -- the appliance version gate -----------------------------------------------


def test_an_older_appliance_is_refused_before_any_affinity_call(sdk, run_module):
    """As the provider's data source (versioncheck.Require): the gate runs before the lookup."""
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="8.0.9.4")

    result = run_module(module.main, {"cluster_id": CLUSTER_ID, "name": "web-tier"})

    assert result["failed"]
    assert "cluster affinity groups need Morpheus 8.0.10 or later; this appliance reports version 8.0.9.4" in result["msg"]
    assert_no_affinity_call(sdk)


# -- a group that cannot be read on its own (MORPH-15806) ---------------------


def test_a_group_whose_own_read_answers_500_is_read_from_the_listing(sdk, run_module):
    """On Morpheus 9.0.x a group with a permission row answers its GET with 500 for good
    (MORPH-15806). The lookup reads it from the cluster's listing, as the cluster_affinity_group module
    does, says so, and reports the resource permissions and tenants -- which the listing lacks -- as unknown."""
    from ansible.module_utils.common.warnings import get_warning_messages

    group = payloads.affinity_group()
    sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error("get_cluster_affinity_group", 500, "Internal Server Error")
    listed = {key: value for key, value in group.items() if key not in ("tenants", "resourcePermissions")}
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups(listed)

    result = run_module(module.main, {"cluster_id": CLUSTER_ID, "id": group["id"]})

    assert result.get("failed") is not True, result
    assert result["changed"] is False
    assert result["cluster_affinity_group"]["id"] == group["id"]
    assert result["cluster_affinity_group"]["name"] == group["name"]
    assert result["cluster_affinity_group"]["resource_permissions"] is None
    assert result["cluster_affinity_group"]["tenant_ids"] is None
    # module.warn() collects into ansible-core's global list, which exit_json
    # (patched out here) would have copied into the result.
    assert any("MORPH-15806" in warning for warning in get_warning_messages())


def test_a_500_for_a_group_the_listing_lacks_is_reported_as_the_500(sdk, run_module):
    """A 500 that is not MORPH-15806 -- the listing has no such group -- fails with the API's answer, not a
    "no object" one."""
    group = payloads.affinity_group()
    sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error(
        "get_cluster_affinity_group", 500, "Internal Server Error", path="/api/clusters/%s/affinity-groups/%s" % (CLUSTER_ID, group["id"])
    )
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups(payloads.affinity_group(id=group["id"] + 1))

    result = run_module(module.main, {"cluster_id": CLUSTER_ID, "id": group["id"]})

    assert result["failed"]
    assert result["status_code"] == 500
    assert "reading cluster affinity group %s of cluster %s: Internal Server Error (HTTP 500" % (group["id"], CLUSTER_ID) in result["msg"]
    assert "listing has no affinity group %s either" % group["id"] in result["msg"]
    assert result["api_request"]["method"] == "GET"


# -- which 404 (AffinityGroupsController.loadServerGroup answers an unknown cluster like an unknown group) --


def test_an_unknown_cluster_fails_with_the_appliance_message_by_id_too(sdk, run_module):
    """The GET's 404 for the cluster is the appliance's message, as on the name path -- not a missing group."""
    sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error("get_cluster_affinity_group", 404, "Cluster not found")

    result = run_module(module.main, {"cluster_id": CLUSTER_ID, "id": 4})

    assert result["failed"]
    assert result["status_code"] == 404
    assert "Cluster not found (HTTP 404" in result["msg"]
    sdk.clusters.list_cluster_affinity_groups.assert_not_called()


def test_an_unknown_group_is_still_not_found(sdk, run_module):
    """TestAccMorpheusFindClusterAffinityGroupNotFound's phrase survives the 404 check for a group the cluster lacks."""
    sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error("get_cluster_affinity_group", 404, "Affinity Group not found")

    result = run_module(module.main, {"cluster_id": CLUSTER_ID, "id": 4})

    assert result["failed"]
    assert result["msg"] == "no cluster affinity group found with id 4"


def test_a_name_match_the_read_refuses_is_reported_by_name(sdk, run_module):
    """The listing renders other tenants' public groups, which the group's own GET answers 404 for
    (AffinityGroupService.loadAffinityGroups vs AffinityGroupsController.show): the failure names the
    matched name and id, as the cluster_affinity_group module does -- not "not found with id N", an id
    the task never gave."""
    group = payloads.affinity_group()
    sdk.clusters.list_cluster_affinity_groups.return_value = payloads.list_cluster_affinity_groups(group)
    sdk.clusters.get_cluster_affinity_group.side_effect = payloads.api_error("get_cluster_affinity_group", 404, "Affinity Group not found")

    result = run_module(module.main, {"cluster_id": CLUSTER_ID, "name": group["name"]})

    assert result["failed"]
    assert result["msg"].startswith(
        "looking up cluster affinity group %r: the cluster's listing has affinity group %s of that name, but it cannot be read"
        % (group["name"], group["id"])
    )
    assert "no cluster affinity group found" not in result["msg"]
