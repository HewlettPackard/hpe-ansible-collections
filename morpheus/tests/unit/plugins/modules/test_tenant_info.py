# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the tenant_info lookup module.

The lookups themselves (by id, by name, not found) are deliberately not
unit-tested against a simulated Morpheus: that only proves the module against
its own model of the appliance. They are covered by the integration target
(tests/integration/targets/tenant_info/), which runs only against a live
appliance.

What is here: the module against its generated schema, the provider's two
selector-validation tests (refused before any API call, so a live appliance
adds nothing), and one pin per lookup or mapping rule the module codes around.
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import tenant_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import tenant_info as tenant_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.tenants.get_tenant.assert_not_called()
    sdk.tenants.list_tenants.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert tenant_info_module.RETURN.strip() == tenant_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    api_tenant = payloads.get_tenant().account
    assert api_tenant is not None
    mapped = tenant_info_module.tenant_from_api(api_tenant).to_dict(omit_none=False)

    assert set(tenant_info_gen.COMPUTED_FIELDS) == set(mapped)
    # The canned payload sets every attribute, so each one is really mapped.
    assert [field for field, value in mapped.items() if value is None] == []


# -- selectors -----------------------------------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindTenantNoSearchAttrs (datasources/tenant/datasource_test.go:154-176)."""
    result = run_module(tenant_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """Pins the generated MUTUALLY_EXCLUSIVE rule (the provider has no BothSearchAttrs test for tenant)."""
    result = run_module(tenant_info_module.main, {"id": 1, "name": "Zodiac"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindTenantEmptyName (datasources/tenant/datasource_test.go:181-204).

    The MORPH-16725 regression guard: an empty name is refused before any
    call rather than flowing into the lookup as "not found".
    """
    result = run_module(tenant_info_module.main, {"name": ""})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk)


# -- lookup and mapping rules -------------------------------------------------


def test_name_is_matched_case_insensitively(sdk, run_module):
    """The API filters names case-insensitively (unique under that collation); the module matches the same way."""
    sdk.tenants.list_tenants.return_value = payloads.list_tenants(payloads.tenant(id=7, name="ZODIAC"))
    sdk.tenants.get_tenant.return_value = payloads.get_tenant(id=7, name="ZODIAC")

    result = run_module(tenant_info_module.main, {"name": "zodiac"})

    assert not result.get("failed"), result
    assert result["tenant"]["id"] == 7
    sdk.tenants.get_tenant.assert_called_once_with(id=7)


def test_more_matches_than_one_page_fail(sdk, run_module):
    listed = payloads.list_tenants(payloads.tenant(id=7, name="Zodiac"))
    assert listed.meta is not None
    listed.meta.total = 101
    sdk.tenants.list_tenants.return_value = listed

    result = run_module(tenant_info_module.main, {"name": "Zodiac"})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    sdk.tenants.get_tenant.assert_not_called()


def test_master_tenant_has_no_parent():
    """The master tenant reports no parent; role, stats and RFC 3339 dates still map."""
    api_tenant = payloads.get_tenant(id=1, name="Master Tenant", master=True, parent=None).account
    assert api_tenant is not None

    mapped = tenant_info_module.tenant_from_api(api_tenant).to_dict(omit_none=False)

    assert mapped["parent_id"] is None
    assert mapped["parent_name"] is None
    assert mapped["parent_subdomain"] is None
    assert mapped["base_role_id"] == 3
    assert mapped["base_role_name"] == "Tenant Admin"
    assert mapped["instance_count"] == 4
    assert mapped["user_count"] == 2
    assert mapped["date_created"] == "2025-10-31T17:47:38Z"
    assert mapped["last_updated"] == "2025-11-01T08:00:00Z"
