# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the role_info lookup module.

The lookups themselves (by id, by name, not found) are deliberately not
unit-tested against a simulated Morpheus: that only proves the module against
its own model of the appliance. They are covered by the integration target
(tests/integration/targets/role_info/), which runs only against a live
appliance.

What is here: the module against its generated schema and the read-side
mapping it shares with the role module, the provider's two selector-validation
tests (refused before any API call, so a live appliance adds nothing), and
one pin per lookup rule the module codes around.

The provider's data source has no TestUnit* tests.
"""

from __future__ import annotations

from dataclasses import fields
from unittest import mock

from openapi import models

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_role
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import role_gen, role_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import role as role_module
from ansible_collections.hpe.morpheus.plugins.modules import role_info as role_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.roles.get_role.assert_not_called()
    sdk.roles.list_roles.assert_not_called()


def found(response: models.GetRoleResponse) -> role_info_gen.RoleModel:
    """The response mapped as the module maps a role the lookup found."""
    assert response.role is not None

    return role_info_module.role_from_api(response, response.role)


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert role_info_module.RETURN.strip() == role_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    mapped = found(payloads.get_role_full())

    assert set(role_info_gen.COMPUTED_FIELDS) == set(mapped.to_dict(omit_none=False))


def test_shared_tables_cover_both_schemas():
    """The read-side tables shared with the role module classify every
    permissions sub-option of role_gen and role_info_gen alike, and every
    list's entry model exists in both schemas with its selector; a regenerated
    schema with a new sub-option fails here until it is classified."""
    classified = [item.name for item in [*morpheus_role.DEFAULT_ACCESS_FIELDS, *morpheus_role.PERMISSION_LIST_SPECS]]
    assert len(classified) == len(set(classified))

    for schema in (role_gen, role_info_gen):
        assert set(classified) == {f.name for f in fields(schema.RolePermissionsModel)}, schema.__name__

        for plist in morpheus_role.permission_lists(schema):
            assert plist.selector in {f.name for f in fields(plist.model)}, plist.name

    # Both modules bind the same table (the wire keys are pinned against the
    # SDK's response model in test_role.py).
    assert [(p.name, p.key, p.selector) for p in role_module.PERMISSION_LISTS] == [(p.name, p.key, p.selector) for p in role_info_module.PERMISSION_LISTS]


# -- selectors (ported from the provider) ------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindRoleNoSearchAttrs (datasources/role/datasource_test.go)."""
    result = run_module(role_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindRoleBothSearchAttrs (datasources/role/datasource_test.go)."""
    result = run_module(role_info_module.main, {"id": 1, "name": "operators"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    result = run_module(role_info_module.main, {"name": "  "})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk)


# -- lookup rules --------------------------------------------------------------


def test_name_is_matched_case_insensitively(sdk, run_module):
    """The API filters the authority exactly but case-insensitively; the module
    matches the same way (as the role module does), and reads the match back
    by id for the permissions the listing does not carry."""
    sdk.roles.list_roles.return_value = payloads.list_roles(payloads.role(id=300, authority="OPERATORS", name="OPERATORS"))
    sdk.roles.get_role.return_value = payloads.get_role_full({"authority": "OPERATORS", "name": "OPERATORS"})

    result = run_module(role_info_module.main, {"name": "operators"})

    assert not result.get("failed"), result
    assert result["changed"] is False
    assert result["role"]["id"] == 300
    sdk.roles.list_roles.assert_called_once_with(authority="operators", max=100)
    sdk.roles.get_role.assert_called_once_with(id=300, max=morpheus_role.TENANT_COPIES_PAGE)


def test_more_matches_than_one_page_fail(sdk, run_module):
    listed = payloads.list_roles(payloads.role())
    assert listed.meta is not None
    listed.meta.total = 101
    sdk.roles.list_roles.return_value = listed

    result = run_module(role_info_module.main, {"name": "operators"})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    sdk.roles.get_role.assert_not_called()


# -- the role object -----------------------------------------------------------


def test_role_object_is_mapped_as_the_data_source_maps_it():
    """account -> tenant; default_persona a null object when absent and
    {code, id, name} when present; a blank description null; the legacy
    "custom" default access level none; tenant_copies always a list."""
    tenant = found(payloads.get_role_full({"roleType": "account", "description": ""}, globalAppTemplateAccess="custom")).to_dict(omit_none=False)

    assert tenant["role_type"] == "tenant"
    assert tenant["default_persona"] == {"code": None, "id": None, "name": None}
    assert tenant["description"] is None
    assert tenant["permissions"]["default_blueprint_access"] == "none"
    assert tenant["tenant_copies"] == []

    user = found(payloads.get_role_full({"defaultPersona": {"id": 1, "code": "standard", "name": "Standard"}})).to_dict(omit_none=False)

    assert user["role_type"] == "user"
    assert user["default_persona"] == {"code": "standard", "id": 1, "name": "Standard"}


def test_permissions_match_the_role_module():
    """Both modules map the same response to the same permissions and tenant
    copies: the shared read side is what keeps hpe.morpheus.role and
    hpe.morpheus.role_info in step."""
    response = payloads.get_role_full(
        {"roleType": "account"},
        zones=[{"id": 2, "name": "b", "access": "read"}, {"id": 1, "name": "a", "access": "full"}],
        featurePermissions=[{"id": 11, "code": "activity", "name": "Activity", "access": "read", "subCategory": "operations"}],
    )
    assert response.role is not None

    by_role = role_module.role_from_api(response, response.role).to_dict(omit_none=False)
    by_info = found(response).to_dict(omit_none=False)

    assert by_info["permissions"] == by_role["permissions"]
    assert by_info["tenant_copies"] == by_role["tenant_copies"]
    assert by_info["role_type"] == by_role["role_type"]
    # Sorted by id, so a lookup never churns on the API's order.
    assert [z["id"] for z in by_info["permissions"]["cloud_permissions"]] == [1, 2]
