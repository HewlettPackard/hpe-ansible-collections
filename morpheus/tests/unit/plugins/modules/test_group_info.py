# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the group_info lookup module.

The lookups themselves (by id, by name, not found) are deliberately not
unit-tested against a simulated Morpheus: that only proves the module against
its own model of the appliance. They are covered by the integration target
(tests/integration/targets/group_info/), which runs only against a live
appliance.

What is here: the module against its generated schema, the provider's two
selector-validation tests (refused before any API call, so a live appliance
adds nothing), and one pin per lookup rule the module codes around.
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import group_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import group_info as group_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.groups.get_groups.assert_not_called()
    sdk.groups.list_groups.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert group_info_module.RETURN.strip() == group_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    api_group = payloads.get_group().group
    assert api_group is not None
    mapped = group_info_module.group_from_api(api_group)

    assert set(group_info_gen.COMPUTED_FIELDS) == set(mapped.to_dict(omit_none=False))


# -- selectors (ported from the provider) ------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindGroupNoSearchAttrs (datasources/group/datasource_test.go:179-214)."""
    result = run_module(group_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindGroupBothSearchAttrs (datasources/group/datasource_test.go:215-247)."""
    result = run_module(group_info_module.main, {"id": 1, "name": "Production"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    result = run_module(group_info_module.main, {"name": "  "})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk)


# -- lookup rules --------------------------------------------------------------


def test_name_is_matched_case_insensitively(sdk, run_module):
    """The API filters names by a case-insensitive collation; the module matches the same way."""
    sdk.groups.list_groups.return_value = payloads.list_groups(payloads.group(id=7, name="PRODUCTION"))
    sdk.groups.get_groups.return_value = payloads.get_group(id=7, name="PRODUCTION")

    result = run_module(group_info_module.main, {"name": "production"})

    assert not result.get("failed"), result
    assert result["group"]["id"] == 7
    sdk.groups.get_groups.assert_called_once_with(id=7)


def test_more_matches_than_one_page_fail(sdk, run_module):
    listed = payloads.list_groups(payloads.group(id=7, name="Production"))
    assert listed.meta is not None
    listed.meta.total = 101
    sdk.groups.list_groups.return_value = listed

    result = run_module(group_info_module.main, {"name": "Production"})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    sdk.groups.get_groups.assert_not_called()
