# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the cluster_layout_info lookup module.

The lookups themselves (by id, by name, not found) are deliberately not
unit-tested against a simulated Morpheus: that only proves the module against
its own model of the appliance. They are covered by the integration target
(tests/integration/targets/cluster_layout_info/), which runs only against a
live appliance.

What is here: the module against its generated schema, the provider's two
selector-validation tests (refused before any API call, so a live appliance
adds nothing), and one pin per lookup or mapping rule the module codes around.
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_layout_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import cluster_layout_info as cluster_layout_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

NAME = "HVM 1.3 Cluster on HVM/Ubuntu 24.04"


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.cluster_layouts.get_cluster_layout.assert_not_called()
    sdk.cluster_layouts.list_cluster_layouts.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert cluster_layout_info_module.RETURN.strip() == cluster_layout_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    layout = payloads.get_cluster_layout().layout
    assert layout is not None
    mapped = cluster_layout_info_module.cluster_layout_from_api(layout).to_dict(omit_none=False)

    assert set(cluster_layout_info_gen.COMPUTED_FIELDS) == set(mapped)
    # The canned payload sets every attribute, so each one is really mapped.
    assert [field for field, value in mapped.items() if value is None] == []
    assert mapped["labels"] == ["alpha", "zeta"]
    assert mapped["date_created"] == "2025-10-31T17:47:38Z"


# -- selectors -----------------------------------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindClusterLayoutNoSearchAttrs (datasources/clusterlayout/datasource_test.go:166-202)."""
    result = run_module(cluster_layout_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusFindClusterLayoutBothSearchAttrs (datasources/clusterlayout/datasource_test.go:204-238)."""
    result = run_module(cluster_layout_info_module.main, {"id": 449, "name": NAME})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    result = run_module(cluster_layout_info_module.main, {"name": ""})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk)


# -- lookup and mapping rules -------------------------------------------------


def test_search_uses_phrase_not_name(sdk, run_module):
    """The spec declares no name filter for this endpoint (the API has one), so the search goes
    through phrase and the case-insensitive match selects.

    Flip this to pin name= (and phrase not sent) once the spec gains name/code and the SDK is regenerated.
    """
    sdk.cluster_layouts.list_cluster_layouts.return_value = payloads.list_cluster_layouts(
        payloads.cluster_layout(id=449, name=NAME),
        payloads.cluster_layout(id=450, name=NAME + " (beta)"),
    )
    sdk.cluster_layouts.get_cluster_layout.return_value = payloads.get_cluster_layout(id=449, name=NAME)

    result = run_module(cluster_layout_info_module.main, {"name": NAME})

    assert not result.get("failed"), result
    assert result["cluster_layout"]["id"] == 449
    sdk.cluster_layouts.list_cluster_layouts.assert_called_once_with(phrase=NAME, max=100)
    sdk.cluster_layouts.get_cluster_layout.assert_called_once_with(id=449)


def test_name_is_matched_case_insensitively(sdk, run_module):
    """A phrase hit spelled with a different case is the match; every lookup module matches the same way."""
    sdk.cluster_layouts.list_cluster_layouts.return_value = payloads.list_cluster_layouts(
        payloads.cluster_layout(id=449, name=NAME.upper()),
    )
    sdk.cluster_layouts.get_cluster_layout.return_value = payloads.get_cluster_layout(id=449, name=NAME.upper())

    result = run_module(cluster_layout_info_module.main, {"name": NAME})

    assert not result.get("failed"), result
    assert result["cluster_layout"]["id"] == 449
    sdk.cluster_layouts.get_cluster_layout.assert_called_once_with(id=449)


def test_more_matches_than_one_page_fail(sdk, run_module):
    listed = payloads.list_cluster_layouts(payloads.cluster_layout(id=449, name=NAME))
    assert listed.meta is not None
    listed.meta.total = 101
    sdk.cluster_layouts.list_cluster_layouts.return_value = listed

    result = run_module(cluster_layout_info_module.main, {"name": NAME})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    sdk.cluster_layouts.get_cluster_layout.assert_not_called()


def test_duplicate_names_fail_with_their_ids(sdk, run_module):
    """Layout names are not unique (versions share one): two matches fail and list both ids."""
    sdk.cluster_layouts.list_cluster_layouts.return_value = payloads.list_cluster_layouts(
        payloads.cluster_layout(id=449, name=NAME),
        payloads.cluster_layout(id=512, name=NAME),
    )

    result = run_module(cluster_layout_info_module.main, {"name": NAME})

    assert result["failed"]
    assert "multiple cluster layouts were returned" in result["msg"]
    assert result["ids"] == [449, 512]
    sdk.cluster_layouts.get_cluster_layout.assert_not_called()
