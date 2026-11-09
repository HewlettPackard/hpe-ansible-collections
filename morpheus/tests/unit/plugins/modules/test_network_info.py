# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the network_info lookup module.

The lookups themselves (by id, by name, cloud and cluster scoping, not found)
are covered by the integration target (tests/integration/targets/network_info/),
which runs only against a live appliance. What is here: the module against its
generated schema, the selector validation (refused before any API call), and
one pin per lookup rule the module codes around.
"""

from __future__ import annotations

from typing import Any, Dict
from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import network_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import network_info as network_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.networks.get_network.assert_not_called()
    sdk.networks.list_networks.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert network_info_module.RETURN.strip() == network_info_gen.RETURN_DOC.strip()


# A network with every attribute the module maps set, on top of the shared
# payload's id, name and zone (cloud 1); the wire keys of GET /api/networks/{id}.
FULL_NETWORK: Dict[str, Any] = dict(
    displayName="Production VLAN",
    description="the production segment",
    cidr="10.20.0.0/24",
    labels=["web", "db"],
    visibility="private",
    active=True,
)


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped.

    The payload sets every attribute, so an unmapped one would come back None:
    each mapped value is asserted present, not just its key.
    """
    network = payloads.get_network(7, cloud_id=1, **FULL_NETWORK).network
    assert network is not None
    mapped = network_info_module.network_from_api(network, 3).to_dict(omit_none=False)

    # cluster_id is the task's filter, carried through; every other attribute is computed.
    assert set(network_info_gen.COMPUTED_FIELDS) | {"cluster_id"} == set(mapped)
    assert all(value is not None for value in mapped.values()), mapped
    assert mapped["cloud_id"] == 1
    assert mapped["cluster_id"] == 3
    assert mapped["labels"] == ["db", "web"]  # sorted: the data source's labels is a set, the module's list has a fixed order


# -- selectors (the provider's ValidateConfig analogues) ---------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    result = run_module(network_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    result = run_module(network_info_module.main, {"id": 1, "name": "Management"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    result = run_module(network_info_module.main, {"name": ""})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk)


# -- lookup rules --------------------------------------------------------------


def test_name_filter_matching_display_name_is_no_match(sdk, run_module):
    """The API's name= filter also matches displayName; only the name counts."""
    sdk.networks.list_networks.return_value = payloads.list_networks({"id": 7, "name": "other", "displayName": "prod"})

    result = run_module(network_info_module.main, {"name": "prod"})

    assert result["failed"]
    assert result["msg"] == "no network found with name 'prod'"
    sdk.networks.get_network.assert_not_called()


def test_more_than_one_page_fails(sdk, run_module):
    """GET /api/networks pages at 25 and takes no max (morpheus-openapi PR #414)."""
    sdk.networks.list_networks.return_value = payloads.list_networks(*[{"id": n, "name": "dup"} for n in range(25)], total=26)

    result = run_module(network_info_module.main, {"name": "dup"})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    sdk.networks.get_network.assert_not_called()
    assert "max" not in sdk.networks.list_networks.call_args.kwargs


def test_scope_is_named_in_the_failure(sdk, run_module):
    """The filters appear in the message, as the provider's `not found in cluster N (cloud M)`."""
    sdk.networks.list_networks.return_value = payloads.list_networks()

    result = run_module(network_info_module.main, {"name": "Management", "cloud_id": 1, "cluster_id": 3})

    assert result["failed"]
    assert result["msg"] == "no network found with name 'Management' in cluster 3 (cloud 1)"
    sdk.networks.list_networks.assert_called_once_with(name="Management", zone_id=1, cluster_id=3)


def test_cluster_check_with_more_than_one_page_fails_rather_than_guess(sdk, run_module):
    """An id lookup with cluster_id lists the cluster's networks narrowed to the network's
    own name; when the API reports more of them than the page holds, the module cannot
    tell whether the network is among them and fails (the provider has no such guard)."""
    sdk.networks.get_network.return_value = payloads.get_network(7, name="dup")
    sdk.networks.list_networks.return_value = payloads.list_networks(*[{"id": n, "name": "dup"} for n in range(100, 125)], total=26)

    result = run_module(network_info_module.main, {"id": 7, "cluster_id": 3})

    assert result["failed"]
    assert result["msg"] == "checking network 7 against cluster 3: 26 networks match, more than one page; cannot tell"
    sdk.networks.list_networks.assert_called_once_with(name="dup", cluster_id=3)


def test_ambiguous_name_lists_each_candidate_with_its_cloud(sdk, run_module):
    """Twin networks: the failure carries `candidates` naming each match's cloud, the hint
    the provider gives (`id (cloud N)`), so cloud_id can select one."""
    sdk.networks.list_networks.return_value = payloads.list_networks(
        {"id": 7, "name": "vnet", "zone": {"id": 1}}, {"id": 9, "name": "vnet", "zone": {"id": 2}}
    )

    result = run_module(network_info_module.main, {"name": "vnet"})

    assert result["failed"]
    assert "multiple networks were returned for name 'vnet'; use id to select one" in result["msg"]
    assert result["ids"] == [7, 9]
    assert result["candidates"] == ["7 (cloud 1)", "9 (cloud 2)"]
    sdk.networks.get_network.assert_not_called()
