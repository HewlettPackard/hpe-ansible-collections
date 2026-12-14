# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the compute_server_info lookup module.

The lookups' behaviour against the appliance (found, not found, several
found) is the integration target's (tests/integration/targets/compute_server_info/),
which runs only against a live appliance; what is pinned here about the name
path is a shape contract -- that the GET's object, not the listing entry, is
what gets mapped -- not the lookup itself.

What is here: the module against its generated schema, the selector refusal
(refused before any API call, so a live appliance adds nothing), and the one
quirk the module codes around: the by-id read is a raw GET, since the Python
SDK has no getHost.
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import compute_server_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import compute_server_info as compute_server_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def assert_no_call(sdk: mock.MagicMock, request_json: mock.MagicMock) -> None:
    sdk.hosts.list_hosts.assert_not_called()
    request_json.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert compute_server_info_module.RETURN.strip() == compute_server_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    mapped = compute_server_info_module.compute_server_from_api(payloads.compute_server()).to_dict(omit_none=False)

    assert set(compute_server_info_gen.COMPUTED_FIELDS) == set(mapped)
    # The canned payload sets every attribute, so each one is really mapped.
    assert [field for field, value in mapped.items() if value is None] == []
    assert mapped["labels"] == ["alpha", "zeta"]
    assert mapped["cloud_id"] == 3
    assert mapped["group_id"] == 2
    assert mapped["parent_host_name"] == "hvm-host-01"


# -- selectors -----------------------------------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """No selector: refused before any call."""
    with mock.patch.object(MorpheusModule, "request_json") as request_json:
        result = run_module(compute_server_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk, request_json)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    with mock.patch.object(MorpheusModule, "request_json") as request_json:
        result = run_module(compute_server_info_module.main, {"id": 42, "name": "web-01"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk, request_json)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    """CONSTRAINTS["name"]["min_length"] is 1: a blank name matches nothing, so find_one refuses it first."""
    with mock.patch.object(MorpheusModule, "request_json") as request_json:
        result = run_module(compute_server_info_module.main, {"name": "  "})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk, request_json)


# -- the raw by-id read ---------------------------------------------------------


def test_read_by_id_is_a_raw_get(sdk, run_module):
    """The Python SDK has no getHost (its id parameter is a oneOf int64/uuid), so the read is a raw GET."""
    with mock.patch.object(MorpheusModule, "request_json", return_value={"server": payloads.compute_server()}) as request_json:
        result = run_module(compute_server_info_module.main, {"id": 42})

    assert not result.get("failed"), result
    assert result["compute_server"]["id"] == 42
    request_json.assert_called_once_with("GET", "/api/servers/42")


def test_read_by_id_404_is_not_found(sdk, run_module):
    with mock.patch.object(MorpheusModule, "request_json", side_effect=payloads.raw_error(404, path="/api/servers/42")):
        result = run_module(compute_server_info_module.main, {"id": 42})

    assert result["failed"]
    assert result["msg"] == "no compute server found with id 42"


# -- the name path: the listing finds, the raw read is what is mapped ---------


def test_a_name_lookup_maps_the_read_by_id_not_the_listing_entry(sdk, run_module):
    """search() hands find_one SDK models (ListHostsServer) and get() a raw dict: find_one always re-reads a
    name match by id, so the mapper only ever sees the GET's camelCase object. Pinned because the two
    shapes differ -- the listing entry has no get()."""
    sdk.hosts.list_hosts.return_value = payloads.list_hosts(payloads.compute_server(id=42, name="web-01", hostname="stale.example.com"))

    with mock.patch.object(MorpheusModule, "request_json", return_value={"server": payloads.compute_server(id=42, name="web-01")}) as request_json:
        result = run_module(compute_server_info_module.main, {"name": "WEB-01"})

    assert not result.get("failed"), result
    sdk.hosts.list_hosts.assert_called_once_with(name="WEB-01", max=100, stats="false")
    request_json.assert_called_once_with("GET", "/api/servers/42")
    assert result["compute_server"]["id"] == 42
    assert result["compute_server"]["hostname"] == "web-01.example.com"  # the GET's, not the listing's


def test_group_id_mirrors_the_apis_site_id():
    """group_id is the API's siteId. The server view derives siteId at read
    time when the server has no provision site (the zone's owning group), so
    the integration target cannot assert equality across live reads; the
    mapping is pinned here instead."""
    assert compute_server_info_module.compute_server_from_api({"id": 1, "siteId": 7}).group_id == 7
    assert compute_server_info_module.compute_server_from_api({"id": 1}).group_id is None
