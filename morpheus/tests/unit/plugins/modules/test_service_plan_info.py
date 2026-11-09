# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the service_plan_info lookup module.

The lookups themselves (by id, by name, by name in a cloud, not found) are
deliberately not unit-tested against a simulated Morpheus; they are covered by
the integration target (tests/integration/targets/service_plan_info/), which
runs only against a live appliance.

What is here: the module against its generated schema, the provider's four
selector-validation tests (refused before any API call, so a live appliance
adds nothing), its TestServicePlanInCloud as a pure test of the cloud filter,
and one pin per lookup rule the module codes around: the listing 404 fallback
(the provider's servicePlanFromListEntry, TestServicePlanFromListEntry*) and
the more-than-one-page guard.
"""

from __future__ import annotations

from unittest import mock

from openapi import models

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import service_plan_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import service_plan_info as module_under_test
from ansible_collections.hpe.morpheus.tests.unit import payloads

# A plan with everything the module maps set, on top of the shared payload (which has
# empty ranges, zones and price sets): the fixtures of payloads.py are shared with
# the service_plan module's tests.
FULL_PLAN = dict(
    maxCpu=1,
    maxDisks=None,
    priceSets=[{"id": 9, "name": "b", "code": "b", "priceUnit": "month"}, {"id": 3, "name": "a", "code": "a", "priceUnit": "month"}],
    config={
        "storageSizeType": "gb",
        "memorySizeType": "mb",
        "ranges": {
            "minStorage": 1, "maxStorage": 2, "minPerDiskSize": 1, "maxPerDiskSize": 2, "minMemory": 1048576, "maxMemory": 2097152,
            "minCores": 1, "maxCores": 2, "minSockets": 1, "maxSockets": 2, "minCoresPerSocket": 1, "maxCoresPerSocket": 2,
        },
    },
    zones=[{"id": 1, "name": "hvm", "code": "hvm"}, {"id": 2, "name": "esxi", "code": "esxi"}],
)


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.service_plans.get_service_plans.assert_not_called()
    sdk.service_plans.list_service_plans.assert_not_called()
    sdk.provisioning.list_provision_types.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert module_under_test.RETURN.strip() == service_plan_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped.

    cloud_id is an argument echoed back (it is in RETURN_DOC but not in
    COMPUTED_FIELDS)."""
    plan = payloads.get_service_plan(**FULL_PLAN).service_plan
    assert plan is not None
    mapped = module_under_test.service_plan_from_api(plan, 1).to_dict(omit_none=False)

    assert set(mapped) == set(service_plan_info_gen.COMPUTED_FIELDS) | {"cloud_id"}
    assert all(value is not None for key, value in mapped.items() if key not in ("max_disks", "description")), mapped
    assert set(mapped["config_ranges"]) == set(module_under_test.RANGE_FIELDS)
    assert mapped["price_set_ids"] == [3, 9]


def test_config_ranges_is_null_without_ranges():
    plan = payloads.get_service_plan(config={}).service_plan
    assert plan is not None

    assert module_under_test.service_plan_from_api(plan, None).config_ranges is None


# -- selectors (ported from the provider) ------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindServicePlanNoSearchAttrs (datasources/serviceplan/datasource_test.go)."""
    result = run_module(module_under_test.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindServicePlanBothSearchAttrs (datasources/serviceplan/datasource_test.go)."""
    result = run_module(module_under_test.main, {"id": 1, "name": "_____", "provision_type_code": "______"})

    assert result["failed"]
    assert "mutually exclusive" in result["msg"]
    assert_no_call(sdk)


def test_provision_type_alone_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindServicePlanByProvisionOnly (datasources/serviceplan/datasource_test.go)."""
    result = run_module(module_under_test.main, {"provision_type_code": "arm"})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_name_without_provision_type_is_refused_before_any_call(sdk, run_module):
    result = run_module(module_under_test.main, {"name": "ansible-test-plan"})

    assert result["failed"]
    assert "missing parameter(s) required by 'name': provision_type_code" in result["msg"]
    assert_no_call(sdk)


def test_cloud_id_alone_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindServicePlanByCloudIdOnly (datasources/serviceplan/datasource_test.go)."""
    result = run_module(module_under_test.main, {"cloud_id": 1})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    result = run_module(module_under_test.main, {"name": "  ", "provision_type_code": "vmware"})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk)


# -- lookup rules --------------------------------------------------------------


def test_plan_in_cloud():
    """TestServicePlanInCloud (datasources/serviceplan/cloud_internal_test.go)."""

    def plan(*zone_ids: int) -> models.ListServicePlansServicePlan:
        return models.ListServicePlansServicePlan.model_validate({"id": 1, "zones": [{"id": z} for z in zone_ids]})

    assert module_under_test.in_cloud(plan(1, 2, 3), 2)
    assert not module_under_test.in_cloud(plan(1, 3), 2)
    assert not module_under_test.in_cloud(plan(), 2)
    assert not module_under_test.in_cloud(models.ListServicePlansServicePlan.model_validate({"id": 1}), 2)


def test_listed_plan_whose_read_404s_is_reported_from_the_listing(sdk, run_module):
    """Some appliances answer GET /api/service-plans/{id} with 404 for a plan
    the listing returned; the provider reads the listing entry instead
    (servicePlanFromListEntry, TestServicePlanFromListEntry). The entry is
    round-tripped into the GET shape with no field lost."""
    sdk.provisioning.list_provision_types.return_value = payloads.list_provision_types("arm")
    sdk.service_plans.list_service_plans.return_value = payloads.list_service_plans(payloads.service_plan(**FULL_PLAN))
    sdk.service_plans.get_service_plans.side_effect = payloads.api_error("get_service_plans", 404, msg="not found")

    result = run_module(module_under_test.main, {"name": "ansible-test-plan", "provision_type_code": "arm"})

    assert not result.get("failed"), result
    plan = result["service_plan"]
    assert plan["id"] == 300
    assert plan["code"] == "ansible-test-plan"
    assert plan["max_memory"] == 4294967296
    assert plan["provision_type_code"] == "arm"
    assert plan["config_ranges"]["max_memory"] == 2097152
    sdk.service_plans.list_service_plans.assert_called_once_with(name="ansible-test-plan", provision_type_id=100, include_zones=True, max=100)


def test_id_whose_read_404s_fails(sdk, run_module):
    sdk.service_plans.get_service_plans.side_effect = payloads.api_error("get_service_plans", 404, msg="not found")

    result = run_module(module_under_test.main, {"id": 300})

    assert result["failed"]
    assert result["msg"] == "no service plan found with id 300"


def test_more_than_one_page_fails(sdk, run_module):
    """The listing's total counts the server's matches before the module's
    provision type and cloud filters; when it exceeds the page, the lookup
    fails rather than choose among a partial list."""
    sdk.provisioning.list_provision_types.return_value = payloads.list_provision_types("arm")
    sdk.service_plans.list_service_plans.return_value = payloads.list_service_plans(payloads.service_plan(), total=101)

    result = run_module(module_under_test.main, {"name": "ansible-test-plan", "provision_type_code": "arm"})

    assert result["failed"]
    assert "more than one page" in result["msg"]
    sdk.service_plans.get_service_plans.assert_not_called()
