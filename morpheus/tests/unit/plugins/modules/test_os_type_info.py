# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the os_type_info lookup module.

The lookups themselves (by id, by name, not found) are deliberately not
unit-tested against a simulated Morpheus: they are covered by the integration
target (tests/integration/targets/os_type_info/), which runs only against a
live appliance.

What is here: the module against its generated schema, the provider's two
selector-validation tests (refused before any API call, so a live appliance
adds nothing), and one pin per lookup or mapping rule the module codes around.
"""

from __future__ import annotations

import dataclasses
from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import os_type_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import os_type_info as os_type_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

NAME = "debian 12 64-bit"


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.library.get_os_type.assert_not_called()
    sdk.library.list_os_types.assert_not_called()


def mapped(**overrides):
    os_type = payloads.get_os_type(**overrides).os_type
    assert os_type is not None
    return os_type_info_module.os_type_from_api(os_type).to_dict(omit_none=False)


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert os_type_info_module.RETURN.strip() == os_type_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    result = mapped()

    assert set(os_type_info_gen.COMPUTED_FIELDS) == set(result)
    # The canned payload sets every attribute, so each one is really mapped.
    assert [field for field, value in result.items() if value is None] == []
    assert result["images"] == [
        {
            "id": 12,
            "virtual_image_id": 340,
            "virtual_image_name": "debian-12",
            "tenant_id": 1,
            "provision_type_id": 3,
            "cloud_type_id": 4,
            "cloud_id": 5,
        }
    ]


def test_booleans_are_true_or_false_never_null():
    """The appliance omits a false boolean or writes null; the module reports false."""
    booleans = [field.name for field in dataclasses.fields(os_type_info_gen.OsTypeModel) if field.type == "Optional[bool]"]
    assert booleans == ["install_agent"]

    absent = dict(payloads.OS_TYPE)
    del absent["installAgent"]
    os_type = payloads.models.GetOsTypeResponse.model_validate({"osType": absent}).os_type
    assert os_type is not None

    for result in (os_type_info_module.os_type_from_api(os_type).to_dict(omit_none=False), mapped(installAgent=None)):
        for name in booleans:
            assert result[name] is False


# -- selectors -----------------------------------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindOsTypeNoSearchAttrs (datasources/ostype/datasource_test.go:168)."""
    result = run_module(os_type_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindOsTypeBothSearchAttrs (datasources/ostype/datasource_test.go:206)."""
    result = run_module(os_type_info_module.main, {"id": 1, "name": "______"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    result = run_module(os_type_info_module.main, {"name": ""})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk)


# -- lookup and mapping rules -------------------------------------------------


def test_name_search_is_a_substring_match_the_module_narrows(sdk, run_module):
    """The API turns ?name= into an ilike substring search, so longer names come back too."""
    sdk.library.list_os_types.return_value = payloads.list_os_types(
        payloads.os_type(id=8, name=NAME + " (custom)"),
        payloads.os_type(id=7, name=NAME.upper()),
    )
    sdk.library.get_os_type.return_value = payloads.get_os_type(id=7)

    result = run_module(os_type_info_module.main, {"name": NAME})

    assert not result.get("failed"), result
    assert result["os_type"]["id"] == 7
    sdk.library.list_os_types.assert_called_once_with(name=NAME, max=100)
    sdk.library.get_os_type.assert_called_once_with(id=7)


def test_more_matches_than_one_page_fail(sdk, run_module):
    listed = payloads.list_os_types(payloads.os_type(id=7, name=NAME))
    assert listed.meta is not None
    listed.meta.total = 101
    sdk.library.list_os_types.return_value = listed

    result = run_module(os_type_info_module.main, {"name": NAME})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    sdk.library.get_os_type.assert_not_called()


def test_owner_is_reported_by_name_in_either_form():
    """The spec types owner as a string or an {id, name} object; the provider reports the name."""
    assert mapped()["owner"] == "System"
    assert mapped(owner="System")["owner"] == "System"
    assert mapped(owner=None)["owner"] is None
