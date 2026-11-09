# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written network_pool module.

The module's behaviour (lookups, idempotency, check/diff mode, clears) is
covered by the integration target (tests/integration/targets/network_pool/)
against a live appliance, not here.

What is here: the module against its generated schema, one pin per API quirk
the module codes around, and the serialisation contract of the SDK request
models its create and update go through.

Provider TestUnit* tests for hpe_morpheus_network_pool:

  TestUnitClearableClassificationIsComplete -> test_every_argument_is_classified
"""

from __future__ import annotations

from typing import Any, Dict
from unittest import mock

from openapi import models as sdk_models
from openapi.utils import marshal_json

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import network_pool_gen
from ansible_collections.hpe.morpheus.plugins.modules import network_pool as pool_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

FULL_POOL: Dict[str, Any] = {
    "name": "p",
    "type_code": "morpheus",
    "dns_domain": "example.com",
    "gateway": "10.0.1.1",
    "netmask": "255.255.255.0",
    "subnet_address": "10.0.1.0",
    "ip_ranges": {"starting_address": "10.0.1.10", "ending_address": "10.0.1.50"},
}


def existing_pool(sdk: mock.MagicMock, **fields: Any) -> None:
    sdk.networks.get_network_pools.return_value = payloads.list_network_pools(payloads.network_pool(**fields))
    sdk.networks.get_network_pool.return_value = payloads.get_network_pool(**fields)


def put_payload(sdk: mock.MagicMock) -> Dict[str, Any]:
    """The pool payload the module handed to update_network_pool (asserting the id)."""
    sdk.networks.update_network_pool.assert_called_once()
    assert sdk.networks.update_network_pool.call_args.kwargs["id"] == 400

    return sdk.networks.update_network_pool.call_args.kwargs["network_pool"]


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert pool_module.RETURN.strip() == network_pool_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated argument is updatable or not-updatable with a reason,
    and every updatable one clearable or not-clearable with a reason (the
    provider's TestUnitClearableClassificationIsComplete)."""
    options = set(network_pool_gen.ARGUMENT_SPEC) - {"id", "state"}
    buckets = {
        "UPDATABLE_FIELDS": set(pool_module.UPDATABLE_FIELDS),
        "NOT_UPDATABLE": set(pool_module.NOT_UPDATABLE),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    assert set(network_pool_gen.IMMUTABLE_FIELDS) == set(pool_module.NOT_UPDATABLE)

    clearable = set(pool_module.CLEARABLE_STRINGS)
    not_clearable = set(pool_module.NOT_CLEARABLE)
    assert clearable.isdisjoint(not_clearable)
    assert clearable | not_clearable == set(pool_module.UPDATABLE_FIELDS)
    assert all(reason.strip() for reason in list(pool_module.NOT_CLEARABLE.values()) + list(pool_module.NOT_UPDATABLE.values()))

    # The ip_ranges sub-options the module maps are the generated ones.
    assert set(network_pool_gen.ARGUMENT_SPEC["ip_ranges"]["options"]) == set(pool_module.IP_RANGE_OPTIONS)


def test_updatable_fields_are_request_fields_the_get_reports_back():
    """Every updatable attribute is a field of both request models (so the
    payload builders can carry it), under a wire name the GET reports back
    (so a write is compared against what the appliance stored)."""
    get_aliases = {field.alias or name for name, field in sdk_models.GetNetworkPoolNetworkPool.model_fields.items()}

    for model in (sdk_models.CreateNetworkPoolNetworkPoolRequest, sdk_models.UpdateNetworkPoolNetworkPoolRequest):
        fields = model.model_fields
        missing = set(pool_module.UPDATABLE_FIELDS) - set(fields)
        assert not missing, "%s lacks %s" % (model.__name__, sorted(missing))
        assert {fields[name].alias or name for name in pool_module.UPDATABLE_FIELDS} <= get_aliases


# -- API quirks the module codes around ---------------------------------------


def test_clears_go_out_as_null_with_the_name(sdk, run_module):
    """The provider clears the four nullables with an explicit null
    (clearable.Clear), and sends the name in every PUT; the payload holds
    nothing the task did not change."""
    existing_pool(sdk)

    run_module(pool_module.main, {"id": 400, "dns_domain": "", "gateway": "", "netmask": "255.255.255.0"})

    assert put_payload(sdk) == {"name": "lab-pool", "dns_domain": None, "gateway": None}


def test_a_partial_ip_range_keeps_the_other_address(sdk, run_module):
    """The range is sent as a whole one-element ip_ranges list; the address the task omitted is the current one."""
    existing_pool(sdk)

    run_module(pool_module.main, {"id": 400, "ip_ranges": {"ending_address": "10.0.1.100"}})

    assert put_payload(sdk) == {"name": "lab-pool", "ip_ranges": [{"start_address": "10.0.1.10", "end_address": "10.0.1.100"}]}


def test_name_lookup_is_exact_although_the_api_filter_is_not(sdk, run_module):
    """GET /api/networks/pools?name= is not an exact match (the provider's
    data source matches client-side), so a similarly named pool is not this one."""
    sdk.networks.get_network_pools.return_value = payloads.list_network_pools(payloads.network_pool(name="lab-pool-2"))

    result = run_module(pool_module.main, {"name": "lab-pool", "state": "absent"})

    assert result["changed"] is False
    assert result["network_pool"] is None
    sdk.networks.delete_network_pool.assert_not_called()


def test_a_different_type_code_fails_and_never_recreates(sdk, run_module):
    existing_pool(sdk)

    result = run_module(pool_module.main, {"id": 400, "type_code": "morpheusipv6", "gateway": "10.0.1.254"})

    assert result["failed"] is True
    assert "type_code cannot be changed" in result["msg"]
    sdk.networks.update_network_pool.assert_not_called()
    sdk.networks.create_network_pool.assert_not_called()
    sdk.networks.delete_network_pool.assert_not_called()


def test_an_ipv6_pool_type_is_refused_before_any_call(sdk, run_module):
    """ip_ranges is a start and end address and cannot carry the IPv6 CIDR the
    morpheusipv6 type needs, so the create is refused without reaching the API
    (which would reject it with a less helpful invalid-CIDR error)."""
    sdk.networks.get_network_pools.return_value = payloads.list_network_pools()

    result = run_module(
        pool_module.main,
        {
            "name": "v6-pool",
            "type_code": "morpheusipv6",
            "ip_ranges": {"starting_address": "fd00::10", "ending_address": "fd00::50"},
        },
    )

    assert result["failed"] is True
    assert "IPv6 pools are not supported" in result["msg"]
    sdk.networks.create_network_pool.assert_not_called()


class TestSDKContract:
    """The JSON the create and update request models put on the wire for the
    payload builders' output. A regeneration that loses a field (the spec gap
    these models once had) fails here."""

    def test_create_body(self):
        request = sdk_models.CreateNetworkPoolRequest.model_validate({"network_pool": pool_module.create_payload(FULL_POOL)})

        assert marshal_json(request, sdk_models.CreateNetworkPoolRequest) == (
            '{"networkPool":{"name":"p","type":{"code":"morpheus"},'
            '"ipRanges":[{"startAddress":"10.0.1.10","endAddress":"10.0.1.50"}],'
            '"dnsDomain":"example.com","gateway":"10.0.1.1","netmask":"255.255.255.0","subnetAddress":"10.0.1.0"}}'
        )

    def test_create_body_omits_what_the_task_did_not_set(self):
        minimal = {"name": "p", "type_code": "morpheus", "ip_ranges": FULL_POOL["ip_ranges"], "dhcp_server": True}
        request = sdk_models.CreateNetworkPoolRequest.model_validate({"network_pool": pool_module.create_payload(minimal)})

        assert marshal_json(request, sdk_models.CreateNetworkPoolRequest) == (
            '{"networkPool":{"name":"p","type":{"code":"morpheus"},'
            '"ipRanges":[{"startAddress":"10.0.1.10","endAddress":"10.0.1.50"}],"dhcpServer":true}}'
        )

    def test_update_body_clears_as_null_and_omits_the_rest(self):
        changes = {"dns_domain": None, "gateway": None, "netmask": None, "subnet_address": None, "dhcp_server": False}
        request = sdk_models.UpdateNetworkPoolRequestBody.model_validate({"network_pool": pool_module.update_payload("p", changes)})

        assert marshal_json(request, sdk_models.UpdateNetworkPoolRequestBody) == (
            '{"networkPool":{"name":"p","dnsDomain":null,"gateway":null,"netmask":null,"subnetAddress":null,"dhcpServer":false}}'
        )

    def test_update_body_with_values_and_range(self):
        changes = {"gateway": "10.0.1.254", "ip_ranges": {"starting_address": "10.0.1.20", "ending_address": "10.0.1.100"}}
        request = sdk_models.UpdateNetworkPoolRequestBody.model_validate({"network_pool": pool_module.update_payload("p", changes)})

        assert marshal_json(request, sdk_models.UpdateNetworkPoolRequestBody) == (
            '{"networkPool":{"name":"p","ipRanges":[{"startAddress":"10.0.1.20","endAddress":"10.0.1.100"}],"gateway":"10.0.1.254"}}'
        )
