# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Pins of the "Invalid network" explanation (module_utils/morpheus_provisionhint.py).

Ported from the Terraform provider's provisionhint_internal_test.go, pure
parts only: recognising the rejection, reading the request, and the message.
The clone and datastore cases have no module here and are not ported.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

import pytest

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_provisionhint as ph

REJECTION = json.dumps({"success": False, "msg": "Validation failed", "errors": {"networkInterfaces": "Invalid network"}})

NETWORKS: Dict[int, Dict[str, Any]] = {
    7: {"id": 7, "name": "lab-net", "zone": {"id": 1}, "active": True, "zonePool": {"id": 1702, "name": "cluster-a"}},
    8: {"id": 8, "name": "flat", "zone": {"id": 1}, "active": True},
}


def request(**overrides: Any) -> ph.HintRequest:
    base: Dict[str, Any] = {
        "cloud_id": 1,
        "group_id": 265,
        "layout_id": 1193,
        "config": {"resourcePoolId": "pool-1800"},
        "interfaces": [{"network": {"id": "7", "pool": {}}}],
        "pool_option": "config_hvm.resource_pool_id",
    }
    base.update(overrides)
    return ph.HintRequest(**base)


def get_network(network_id: int) -> Tuple[Optional[Dict[str, Any]], Optional[int]]:
    return (NETWORKS[network_id], None) if network_id in NETWORKS else (None, 404)


def options(*items: Dict[str, Any]) -> Any:
    def lister(query: Dict[str, str]) -> Any:
        return {"success": True, "data": {"networks": list(items)}}

    return lister


@pytest.mark.parametrize(
    "body, expected",
    [
        (REJECTION, True),
        (REJECTION.encode(), True),
        ({"errors": {"networkInterfaces": "Invalid network: 7"}}, True),
        ({"errors": {"name": "Invalid network"}}, False),
        ({"errors": {"networkInterfaces": ["Invalid network"]}}, False),
        ({"msg": "Invalid network"}, False),
        ("<html>Bad Gateway</html>", False),
        (None, False),
    ],
)
def test_is_invalid_network(body, expected):
    assert ph.is_invalid_network(body) is expected


@pytest.mark.parametrize(
    "config, expected",
    [({"resourcePoolId": "pool-7"}, 7), ({"resourcePoolId": "7"}, 7), ({"resourcePoolId": 7}, 7), ({"resourcePoolId": "poolGroup-7"}, 0), ({}, 0), (None, 0)],
)
def test_resource_pool_id(config, expected):
    assert ph.resource_pool_id(config) == expected


def test_network_ids_skip_groups_and_subnets_and_merge_duplicates():
    interfaces = [
        {"network": {"id": "7"}},
        {"network": {"id": "networkGroup-4"}},
        {"network": {"id": "subnet-9"}},
        {"network": {"id": "network-8"}},
        {"network": {"id": "7"}},
        {"network": {}},
    ]
    assert ph.network_ids(interfaces) == [(7, [0, 4]), (8, [3])]
    assert ph.network_ids(None) == []


def test_pool_mismatch_names_the_pools_the_option_and_the_accepted_networks():
    text = ph.invalid_network(REJECTION, request(), get_network, options({"value": "network-8", "name": "flat"}, {"name": "Group", "isGroup": True}))

    assert 'network 7 "lab-net" (network_interfaces[0].network_id) belongs to resource pool 1702 "cluster-a"; this instance targets resource pool 1800.' in text
    assert "set config_hvm.resource_pool_id to pool-<its id>), or choose one of the networks listed below." in text
    assert 'Networks Morpheus would accept for this instance (cloud 1, group 265, layout 1193, resource pool 1800): network 8 "flat".' in text
    assert "GET /api/options/zoneNetworkOptions?zoneId=1&layoutId=1193&siteId=265&poolId=1800" in text
    assert "hpe_morpheus" not in text and "data source" not in text.lower()


def test_nothing_selectable_in_the_pool_is_said_outright():
    text = ph.invalid_network(REJECTION, request(), get_network, options())

    assert "pool-<its id>)." in text
    assert "No network at all is selectable for this instance (cloud 1, group 265, layout 1193, resource pool 1800)" in text


def test_a_network_that_cannot_be_read():
    text = ph.invalid_network(REJECTION, request(interfaces=[{"network": {"id": "99"}}]), get_network, None)

    assert "network 99 (network_interfaces[0].network_id) does not exist, or is not visible to this user." in text
    assert "would accept" not in text  # the selectable list is unknown without a lister


def test_a_poolless_network_is_not_a_pool_mismatch():
    text = ph.invalid_network(REJECTION, request(interfaces=[{"network": {"id": "8"}}]), get_network, None)

    assert "belongs to no resource pool, which does not exclude it from resource pool 1800" in text
    assert "bound to that cluster's resource pool" not in text


def test_selectable_list_is_capped():
    many = [{"value": "network-%d" % i, "name": ""} for i in range(1, 21)]
    text = ph.invalid_network(REJECTION, request(), get_network, options(*many))
    assert "network 15, and 5 more." in text


def test_unknown_selectable_without_cloud_or_layout_or_on_failure():
    def failing(query: Dict[str, str]) -> Any:
        raise RuntimeError("HTTP 500")

    assert "or choose a network that belongs to resource pool 1800." in ph.invalid_network(REJECTION, request(), get_network, failing)
    assert "would accept" not in ph.invalid_network(REJECTION, request(layout_id=0), get_network, options())


def test_other_failures_and_lookup_errors_give_nothing():
    def broken(network_id: int) -> Tuple[Optional[Dict[str, Any]], Optional[int]]:
        raise RuntimeError("unexpected")

    assert ph.invalid_network(json.dumps({"errors": {"name": "taken"}}), request(), get_network, None) == ""
    assert ph.invalid_network(REJECTION, request(interfaces=[{"network": {"id": "networkGroup-4"}}]), get_network, None) == ""
    assert ph.invalid_network(REJECTION, request(), broken, None) == ""


def test_facts_from_network_lists_zone_pool_then_assigned_pools():
    network = {"name": "n", "zone": {"id": 1}, "zonePool": {"id": 5, "name": "a"}, "assignedZonePools": [{"id": 9}, {"id": 5}, {"id": 3, "name": "c"}]}
    facts = ph.facts_from_network(7, network)
    assert facts.pools == [(5, "a"), (3, "c"), (9, "")]


def test_scope_describe_and_query_skip_unknown_parts():
    scope = ph.Scope(cloud_id=1, layout_id=2)
    assert scope.describe() == "cloud 1, layout 2"
    assert scope.query() == {"zoneId": "1", "layoutId": "2"}


def test_selectable_from_options_requires_the_collection():
    with pytest.raises(ValueError):
        ph.selectable_from_options({"data": {"other": []}})
    assert ph.selectable_from_options({"data": {"networks": [{"id": "network-3", "name": "x"}, {"value": "bad"}]}}) == [(3, "x")]


def test_pool_option_is_named_for_every_typed_block():
    # The message names whichever block set the pool; nothing Terraform-only.
    names = ("config_vmware.resource_pool_id", "config.resourcePoolId")
    text: List[str] = [ph.invalid_network(REJECTION, request(pool_option=name), get_network, None) for name in names]
    assert "set config_vmware.resource_pool_id to pool-<its id>" in text[0]
    assert "set config.resourcePoolId to pool-<its id>" in text[1]
