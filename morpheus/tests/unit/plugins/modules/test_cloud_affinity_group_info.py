# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the cloud_affinity_group_info lookup module.

The lookups themselves (by id, by name, not found, a same-name collision)
are deliberately not unit-tested against a simulated Morpheus: they are
covered by the integration target
(tests/integration/targets/cloud_affinity_group_info/), which runs only
against a live appliance.

What is here: the module against its generated schema, the provider's
selector validation (refused before any API call, so a live appliance adds
nothing), and the version gate the module applies before any affinity call.
"""

from __future__ import annotations

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_affinity_group_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import cloud_affinity_group_info as module
from ansible_collections.hpe.morpheus.tests.unit import payloads

CLOUD_ID = 2


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert module.RETURN.strip() == cloud_affinity_group_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    group = payloads.cloud_affinity_group(
        hostGroup={"id": 7, "name": "hosts"},
        vmGroup={"id": 8, "name": "vms"},
        tenants=[{"id": 3, "name": "acme"}, {"id": 1, "name": "root"}],
        resourcePermissions={"all": False, "sites": [{"id": 5, "default": True}]},
    )
    mapped = module.cloud_affinity_group_from_api(group, CLOUD_ID).to_dict(omit_none=False)

    # cloud_id is the selector, echoed back; every other key is the API's.
    assert set(cloud_affinity_group_info_gen.COMPUTED_FIELDS) == set(mapped) - {"cloud_id"}
    assert [field for field, value in mapped.items() if value is None] == []
    assert mapped["cloud_id"] == CLOUD_ID
    assert mapped["pool"] == {"id": 15}
    assert (mapped["ref_type"], mapped["ref_id"]) == ("ComputeZone", 2)
    assert mapped["servers"] == [572308, 572309]
    assert mapped["tenant_ids"] == [1, 3]
    assert mapped["resource_permissions"] == {"all": False, "groups": [{"default": True, "id": 5}]}


# -- selectors -----------------------------------------------------------------


def test_the_selector_rule_is_added_by_hand():
    """The generated schema carries mutually_exclusive only; the "one of" is the module's."""
    assert cloud_affinity_group_info_gen.REQUIRED_ONE_OF == []
    assert cloud_affinity_group_info_gen.MUTUALLY_EXCLUSIVE == [["id", "name"]]
    assert cloud_affinity_group_info_gen.ARGUMENT_SPEC["cloud_id"]["required"] is True


def test_cloud_id_alone_is_refused_before_any_call(sdk, request_json, run_module):
    """TestAccMorpheusFindCloudAffinityGroupNoSearchAttrs (datasources/cloudaffinitygroup/datasource_test.go:159)."""
    result = run_module(module.main, {"cloud_id": CLOUD_ID})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert request_json.calls == []
    sdk.authentication.whoami.assert_not_called()


def test_id_and_name_are_refused_before_any_call(sdk, request_json, run_module):
    result = run_module(module.main, {"cloud_id": CLOUD_ID, "id": 6045, "name": "db-tier"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert request_json.calls == []
    sdk.authentication.whoami.assert_not_called()


def test_blank_name_is_refused_before_any_call(sdk, request_json, run_module):
    """A blank name matches nothing, so it is refused before the version gate's whoami and before any
    affinity call (CONSTRAINTS["name"]["min_length"] is 1)."""
    result = run_module(module.main, {"cloud_id": CLOUD_ID, "name": "  "})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    sdk.authentication.whoami.assert_not_called()
    assert request_json.calls == []


# -- the version gate ------------------------------------------------------------


def test_an_older_appliance_is_refused_before_any_affinity_call(sdk, request_json, run_module):
    """As the provider's data source (MORPH-15506): the gate runs before the lookup."""
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="8.0.9.4")

    result = run_module(module.main, {"cloud_id": CLOUD_ID, "name": "db-tier"})

    assert result["failed"]
    assert "cloud affinity groups need Morpheus 8.0.10 or later; this appliance reports version 8.0.9.4" in result["msg"]
    assert request_json.calls == []


# -- the listing page, and a group that cannot be read on its own (MORPH-15806) --


def test_a_forbidden_listing_names_the_permission(sdk, request_json, run_module):
    """A name search goes through the resource's listing, whose api_call explains a 403: the API's own
    message does not say that listing affinity groups needs the Clouds permission (admin-zones) at Read."""
    request_json.responses = [payloads.http_error(403, "/api/zones/%d/affinity-groups" % CLOUD_ID, msg="Forbidden")]

    result = run_module(module.main, {"cloud_id": CLOUD_ID, "name": "db-tier"})

    assert result["failed"]
    assert "admin-zones" in result["msg"]
    assert "its message does not say so" in result["msg"]


def test_a_group_whose_own_read_answers_500_is_read_from_the_listing(sdk, request_json, run_module):
    """On Morpheus 9.0.x a group that was given tenant permissions answers its GET with 500 for good
    (MORPH-15806). The lookup reads it from the cloud's listing, as the cloud_affinity_group module does,
    says so, and reports the resource permissions and tenants -- which the listing lacks -- as unknown."""
    from ansible.module_utils.common.warnings import get_warning_messages

    group = payloads.cloud_affinity_group()
    listed = {key: value for key, value in group.items() if key not in ("tenants", "resourcePermissions")}
    request_json.responses = [
        payloads.http_error(500, "/api/zones/%d/affinity-groups/%d" % (CLOUD_ID, group["id"])),
        payloads.cloud_affinity_group_listing(listed),
    ]

    result = run_module(module.main, {"cloud_id": CLOUD_ID, "id": group["id"]})

    assert result.get("failed") is not True, result
    assert result["changed"] is False
    assert result["cloud_affinity_group"]["id"] == group["id"]
    assert result["cloud_affinity_group"]["name"] == group["name"]
    assert result["cloud_affinity_group"]["resource_permissions"] is None
    assert result["cloud_affinity_group"]["tenant_ids"] is None
    # The group's own GET, then the cloud's listing (first page, no name filter).
    assert [(method, path, query) for method, path, body, query in request_json.calls if body is None] == [
        ("GET", "/api/zones/%d/affinity-groups/%d" % (CLOUD_ID, group["id"]), None),
        ("GET", "/api/zones/%d/affinity-groups" % CLOUD_ID, {"max": 100, "offset": 0}),
    ]
    # module.warn() collects into ansible-core's global list, which exit_json
    # (patched out here) would have copied into the result.
    assert any("MORPH-15806" in warning for warning in get_warning_messages())


def test_a_500_on_a_group_the_listing_lacks_is_reported_as_the_500(sdk, request_json, run_module):
    """When the group's own GET answers 500 and the listing does not carry it either, the 500 is the
    answer: it is reported with its body, not as "the API returned no object"."""
    request_json.responses = [
        payloads.http_error(500, "/api/zones/%d/affinity-groups/6045" % CLOUD_ID),
        payloads.cloud_affinity_group_listing(),
    ]

    result = run_module(module.main, {"cloud_id": CLOUD_ID, "id": 6045})

    assert result["failed"]
    assert "reading cloud affinity group 6045" in result["msg"]
    assert "HTTP 500" in result["msg"]
    assert "no cloud affinity group object" not in result["msg"]


# -- the 404s of the group's GET that are not the group's -----------------------


def test_the_clouds_own_404_is_reported_as_the_clouds(sdk, request_json, run_module):
    """A mistyped cloud_id: the API answers the GET with 404 "Cloud not found" (loadZone), which is about
    the cloud, not the group, and is reported with the API's words rather than as a missing group."""
    request_json.responses = [payloads.http_error(404, "/api/zones/999/affinity-groups/6045", msg="Cloud not found")]

    result = run_module(module.main, {"cloud_id": 999, "id": 6045})

    assert result["failed"]
    assert result["msg"] == "cloud 999: Cloud not found"


def test_a_name_match_that_cannot_be_read_names_the_other_tenants_group(sdk, request_json, run_module):
    """The listing shows other tenants' public groups; their GET answers 404. A name that matched one
    fails saying so, not "no cloud affinity group found with id N" about an id the task never gave."""
    group = payloads.cloud_affinity_group()
    request_json.responses = [
        payloads.cloud_affinity_group_listing(group),
        payloads.http_error(404, "/api/zones/%d/affinity-groups/%d" % (CLOUD_ID, group["id"]), msg="Affinity Group not found"),
    ]

    result = run_module(module.main, {"cloud_id": CLOUD_ID, "name": group["name"]})

    assert result["failed"]
    assert "the cloud's listing has affinity group %d of that name, but it cannot be read" % group["id"] in result["msg"]
    assert "another tenant's group made public" in result["msg"]
