# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the instance_type_layout_info lookup module.

The lookups themselves (by id, by name, by name and version, not found) are
deliberately not unit-tested against a simulated Morpheus; they are covered by
the integration target (tests/integration/targets/instance_type_layout_info/),
which runs only against a live appliance.

What is here: the module against its generated schema, the provider's three
selector-validation tests (refused before any API call, so a live appliance
adds nothing), and one pure test of the selection rule the module codes
instead of the shared find_one.
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import instance_type_layout_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import instance_type_layout_info as layout_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

NAME = "Single HVM VM"


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.library.get_layout.assert_not_called()
    sdk.library.list_layouts.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert layout_info_module.RETURN.strip() == instance_type_layout_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    layout = payloads.get_layout().instance_type_layout
    assert layout is not None
    mapped = layout_info_module.instance_type_layout_from_api(layout).to_dict(omit_none=False)

    assert set(instance_type_layout_info_gen.COMPUTED_FIELDS) == set(mapped)
    # The canned payload sets every attribute, so each one is really mapped.
    assert [field for field, value in mapped.items() if value is None] == []
    assert mapped["version"] == "1.0"
    assert mapped["sort_order"] == 10
    assert mapped["instance_type"] == {"id": 42, "name": "HVM", "code": "mvm"}


# -- selectors -----------------------------------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindInstanceTypeLayoutByNameAndVersionNoSearchAttrs (datasources/instancetypelayout/datasource_test.go:319-355).

    Also pins the hand-added required_one_of: the generated schema has none.
    """
    assert instance_type_layout_info_gen.REQUIRED_ONE_OF == []
    result = run_module(layout_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_version_alone_is_refused_before_any_call(sdk, run_module):
    """The hand-added required_one_of: version narrows a name and is no selector by itself."""
    result = run_module(layout_info_module.main, {"version": "1"})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindInstanceLayoutWithIdAndName (datasources/instancetypelayout/datasource_test.go:357-391)."""
    result = run_module(layout_info_module.main, {"id": 1257, "name": NAME})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_version_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindInstanceLayoutWithIdAndVersion (datasources/instancetypelayout/datasource_test.go:393-427)."""
    result = run_module(layout_info_module.main, {"id": 1257, "version": "1"})

    assert result["failed"]
    assert "mutually exclusive: id|version" in result["msg"]
    assert_no_call(sdk)


# -- the selection rule ---------------------------------------------------------


def test_selection_rule():
    """Shared names select rather than fail: over a list sorted by sortOrder descending, the first
    case-insensitive name match (with the version, when given) wins; nothing left is not found."""
    listed = payloads.list_layouts(
        payloads.instance_type_layout(id=3, name="Other", instanceVersion="2", sortOrder=9),
        payloads.instance_type_layout(id=2, name=NAME.upper(), instanceVersion="2", sortOrder=5),
        payloads.instance_type_layout(id=1, name=NAME, instanceVersion="1", sortOrder=0),
    ).instance_type_layouts
    assert listed is not None
    select = layout_info_module.select_layout

    def selected(name, version=None):
        entry = select(listed, name, version)
        return None if entry is None else entry.id

    assert selected(NAME) == 2
    assert selected(NAME.lower(), "1") == 1
    assert selected(NAME, "2") == 2
    assert selected(NAME, "3") is None
    assert selected("missing") is None


def test_more_matches_than_the_page_fail_asking_for_id(sdk, run_module):
    """The version is filtered here, not by the API, so a match past the page cannot be found: the
    lookup says so (as find_one's one-page guard does) rather than reporting the layout as missing.

    Also pins the listing query: the API sorts within the page it returns, so the selection rule is
    right only with sort="sortOrder", direction="desc" and the full page -- the SDK's defaults
    (sort="name", max=25) would hand back the wrong layout without any error."""
    listed = payloads.list_layouts(payloads.instance_type_layout(id=2, name=NAME, instanceVersion="2", sortOrder=5))
    assert listed.meta is not None
    listed.meta.total = layout_info_module.PAGE_SIZE + 1
    sdk.library.list_layouts.return_value = listed

    result = run_module(layout_info_module.main, {"name": NAME, "version": "1"})

    assert result["failed"]
    assert "more than one page; use id" in result["msg"]
    assert str(layout_info_module.PAGE_SIZE + 1) in result["msg"]
    sdk.library.get_layout.assert_not_called()
    sdk.library.list_layouts.assert_called_once_with(name=NAME, sort="sortOrder", direction="desc", max=layout_info_module.PAGE_SIZE)
