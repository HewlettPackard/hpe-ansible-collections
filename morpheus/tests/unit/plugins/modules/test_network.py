# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written network module.

The module's behaviour (lookups, idempotency, check/diff mode, clears, error
handling) is deliberately not unit-tested against a simulated Morpheus: that
only proves the module against its own model of the appliance. It is covered
by the integration target (tests/integration/targets/network/), which runs
only against a live appliance. See the testing policy in CONTRIBUTING.md.

What is here: the module's classification and routing tables against the
generated schema, one pin per API quirk the module codes around, and the SDK
serialisation contracts that decide which calls go through request_json().

The module always reads the live network type rather than inferring it from
the configuration, and keeps no state to upgrade.
"""

from __future__ import annotations

import json
from typing import Any, Dict
from unittest import mock

import pytest
from openapi import models as sdk_models
from openapi import utils

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import network_gen
from ansible_collections.hpe.morpheus.plugins.modules import network as network_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

OVS = payloads.OVS_PORT_GROUP_TYPE


@pytest.fixture(autouse=True)
def no_pauses(monkeypatch: pytest.MonkeyPatch) -> None:
    """The lifecycle waits run without sleeping."""
    monkeypatch.setattr(network_module, "POLL_INTERVAL", 0)
    monkeypatch.setattr(network_module, "DELETE_RETRY_AFTER", 0)


@pytest.fixture
def request_json():
    with mock.patch.object(morpheus_utils.MorpheusModule, "request_json") as patched:
        yield patched


def existing(sdk: mock.MagicMock, network_type: Dict[str, Any], **overrides: Any) -> None:
    """GET /api/networks/500 returns this network and GET /api/network-types/{id} its type."""
    sdk.networks.get_network.return_value = payloads.get_network(**overrides)
    sdk.networks.get_network_type.return_value = payloads.get_network_type(**network_type)


# The NSX-T segment type reduced to what the DHCP-profile pin needs: the two
# config-context option types the task sets (editable, so an update is allowed).
NSXT: Dict[str, Any] = {
    "id": 70,
    "code": "nsxtLogicalSwitch",
    "name": "NSX Segment",
    "creatable": True,
    "nameEditable": True,
    "cidrEditable": True,
    "optionTypes": [
        {"fieldName": "subnetIpServerId", "fieldContext": "config", "type": "select", "editable": True},
        {"fieldName": "subnetIpManagementType", "fieldContext": "config", "type": "select", "editable": True},
    ],
}


def nsxt_network(**overrides: Any) -> Dict[str, Any]:
    return {
        "type": {"id": 70, "code": "nsxtLogicalSwitch"},
        "config": {"subnetIpManagementType": "dhcpLocal", "subnetIpServerId": "/infra/dhcp-server-configs/a"},
        **overrides,
    }


def ovs_network(**overrides: Any) -> Dict[str, Any]:
    return {
        "type": {"id": 63, "code": "ovsPortGroup"},
        "zonePool": {"id": 9},
        "switchId": "Compute",
        "vlanId": 2101,
        "config": {"hvmVlanTrunks": "100,200", "hvmTrunkOnly": False},
        **overrides,
    }


# -- schema consistency ---------------------------------------------------------


def test_return_doc_matches_generated_schema():
    assert network_module.RETURN.strip() == network_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated argument is classified exactly once: updatable, a typed
    block, create-only, or not updatable with a reason. A regenerated schema
    with a new attribute fails here until a human decides how the module
    manages it.
    """
    options = set(network_gen.ARGUMENT_SPEC)
    buckets = {
        "UPDATABLE_FIELDS": set(network_module.UPDATABLE_FIELDS),
        "VARIANTS": set(network_module.VARIANTS),
        "CREATE_ONLY": set(network_module.CREATE_ONLY),
        "NOT_UPDATABLE": set(network_module.NOT_UPDATABLE),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    assert all(reason.strip() for reason in network_module.NOT_UPDATABLE.values())
    assert all(reason.strip() for reason in network_module.CREATE_ONLY.values())

    # The model's return-only attributes are exactly the ones that are not arguments.
    model_fields = set(network_gen.NetworkModel.__dataclass_fields__)
    assert model_fields - options == set(network_module.RETURN_ONLY)

    # The schema's immutable attributes are never updated in place, and the
    # write-only ones are the typed blocks and the free-form config.
    assert set(network_gen.IMMUTABLE_FIELDS) <= set(network_module.NOT_UPDATABLE)
    assert set(network_gen.WRITE_ONLY_FIELDS) == set(network_module.VARIANTS) | {"config"}


def test_every_typed_block_option_is_mapped():
    """Each typed block maps exactly the sub-options the generated schema declares, with their types."""
    for name, variant in network_module.VARIANTS.items():
        options = network_gen.ARGUMENT_SPEC[name]["options"]
        assert {f.name for f in variant.fields} == set(options), name

        for f in variant.fields:
            assert f.kind == options[f.name]["type"], "%s.%s" % (name, f.name)

        # One key per attribute.
        keys = [f.key for f in variant.fields]
        assert len(keys) == len(set(keys)), "%s maps two attributes to one key" % name
        assert not set(keys) & set(variant.omit), name


def test_variant_type_codes_are_unique():
    """No network type is served by two blocks, and every block has fields and a type.

    VARIANTS is a copy of the API's type catalogue; this cannot re-check it
    against a live appliance.
    """
    seen: Dict[str, str] = {}

    for name, variant in network_module.VARIANTS.items():
        assert variant.name == name
        assert variant.fields, name
        assert variant.type_codes, name

        for code in variant.type_codes:
            assert code not in seen, "%s is served by %s and %s" % (code, seen.get(code), name)
            seen[code] = name

    assert set(network_module.VARIANT_BY_TYPE) == set(seen)


def test_updatable_fields_route_to_one_wire_key():
    """Every updatable attribute has exactly one request key, and the clear shapes name updatable keys."""
    assert set(network_module.NETWORK_KEYS) == set(network_module.UPDATABLE_FIELDS)

    keys = list(network_module.NETWORK_KEYS.values())
    assert len(keys) == len(set(keys))

    assert set(network_module.ASSOCIATIONS) <= set(network_module.UPDATABLE_FIELDS)
    assert set(network_module.CREATE_KEYS) == set(network_module.CREATE_ONLY)
    assert set(network_module.CREATE_ASSOCIATIONS) <= set(network_module.CREATE_ONLY)

    # A null-clearing key is the request key of a clearable attribute.
    clearables = network_module.CLEARABLE_STRINGS + network_module.CLEARABLE_INTS
    clearable_keys = {network_module.NETWORK_KEYS[n] for n in clearables if n in network_module.NETWORK_KEYS}
    assert set(network_module.NULLABLE_WIRE_KEYS) <= clearable_keys


def test_clearable_classification_is_complete():
    """Every attribute the module updates is clearable one way, or not clearable with a reason."""
    managed = set(network_module.UPDATABLE_FIELDS)
    buckets = {
        "CLEARABLE_STRINGS": set(network_module.CLEARABLE_STRINGS),
        "CLEARABLE_INTS": set(network_module.CLEARABLE_INTS),
        "CLEARABLE_LISTS": set(network_module.CLEARABLE_LISTS),
        "NOT_CLEARABLE": set(network_module.NOT_CLEARABLE),
    }

    for name in sorted(managed):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        assert names <= managed, "%s entries the module does not update: %s" % (bucket, sorted(names - managed))

    spec = network_gen.ARGUMENT_SPEC
    assert all(spec[n]["type"] == "str" for n in network_module.CLEARABLE_STRINGS)
    assert all(spec[n]["type"] == "int" for n in network_module.CLEARABLE_INTS)
    assert all(spec[n]["type"] == "list" for n in network_module.CLEARABLE_LISTS)

    # The references refuse a 0; vlan_id takes it as a value (untagged).
    assert set(network_module.ZERO_REFUSED) == set(network_module.CLEARABLE_INTS) - {"vlan_id"}
    assert set(network_module.CLEARABLE) == set(network_module.CLEARABLE_STRINGS) | set(network_module.CLEARABLE_INTS) | set(network_module.CLEARABLE_LISTS)


def test_binding_tables_name_existing_arguments():
    """The bind tables name real arguments and flags."""
    options = set(network_gen.ARGUMENT_SPEC)

    assert set(network_module.ATTRIBUTE_FOR.values()) <= options
    assert set(network_module.FLAG_BOUND) <= set(network_module.ATTRIBUTE_FOR)
    assert set(network_module.FLAG_BOUND.values()) <= set(network_module.TYPE_FLAGS)
    assert not set(network_module.FLAG_BOUND) & network_module.ALWAYS_BOUND


# -- API quirks the module codes around -------------------------------------------


def test_zone_pool_clear_is_refused_where_the_pool_is_the_cluster(sdk, run_module, request_json):
    """On the HVM/OVS types the pool is the cluster: without it the network could not be updated or deleted."""
    existing(sdk, OVS, **ovs_network())

    result = run_module(network_module.main, {"id": 500, "zone_pool_id": None})

    assert result["failed"]
    assert "zone_pool_id cannot be cleared" in result["msg"]
    request_json.assert_not_called()


def test_a_zero_reference_is_refused_before_any_call(sdk, run_module, request_json):
    """0 is not a pool, cluster, domain or proxy: Morpheus would store it rather
    than clear the reference, so it is refused with the null to use."""
    result = run_module(network_module.main, {"id": 500, "pool_id": 0, "network_domain_id": 0})

    assert result["failed"]
    assert result["msg"] == (
        "pool_id cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it; "
        "network_domain_id cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it"
    )
    sdk.networks.get_network.assert_not_called()
    request_json.assert_not_called()


def test_null_clears_go_out_in_each_attributes_cleared_form(sdk, run_module, request_json):
    """A null clears: a nullable key as JSON null, a plain string as "", an
    association as {"id": null}, a list as []; vlan_id 0 is a value (untagged)
    and goes out as 0; an omitted attribute (gateway) is not sent."""
    existing(
        sdk,
        payloads.HOST_NETWORK_TYPE,
        description="old",
        displayName="shown",
        gateway="10.0.0.1",
        vlanId=7,
        pool={"id": 3},
        networkDomain={"id": 4},
        labels=["a"],
    )

    result = run_module(
        network_module.main,
        {"id": 500, "description": None, "display_name": None, "pool_id": None, "network_domain_id": None, "vlan_id": 0, "labels": None},
    )

    assert result.get("msg") is None, result
    assert result["changed"]
    request_json.assert_called_once_with(
        "PUT",
        "/api/networks/500",
        body={"network": {"description": None, "displayName": "", "pool": None, "networkDomain": {"id": None}, "vlanId": 0, "labels": []}},
    )


def test_a_null_block_sub_option_clears_the_config_key(sdk, run_module, request_json):
    """A null on a string or integer sub-option of a typed block goes out as
    the empty string, the cleared form of a configuration key (and what an
    empty string given directly means); the other keys are left alone."""
    lease_time = {"fieldName": "subnetDhcpLeaseTime", "fieldContext": "config", "type": "number", "editable": True}
    stored = nsxt_network(config={**nsxt_network()["config"], "subnetDhcpLeaseTime": "86400"})
    existing(sdk, {**NSXT, "optionTypes": NSXT["optionTypes"] + [lease_time]}, **stored)

    result = run_module(network_module.main, {"id": 500, "config_nsxt": {"subnet_dhcp_lease_time": None}})

    assert result.get("msg") is None, result
    assert result["changed"]
    request_json.assert_called_once_with("PUT", "/api/networks/500", body={"network": {"config": {"subnetDhcpLeaseTime": ""}}})


def test_block_for_another_type_fails_with_a_suggestion(sdk, run_module, request_json):
    existing(sdk, OVS, **ovs_network())

    result = run_module(network_module.main, {"id": 500, "config_hvm_data": {"mtu": 1500}})

    assert result["failed"]
    assert "Use config_ovs_port_group instead" in result["msg"]

    existing(sdk, payloads.HOST_NETWORK_TYPE)

    result = run_module(network_module.main, {"id": 500, "config_azure": {"subnet_name": "s"}})

    assert result["failed"]
    assert "Use the free-form config map for this type" in result["msg"]
    request_json.assert_not_called()


def test_undeclared_block_attribute_fails(sdk, run_module, request_json):
    """A block attribute the appliance's type lacks would be accepted and ignored: an error."""
    older = dict(OVS, optionTypes=[o for o in OVS["optionTypes"] if o["fieldName"] != "hvmTrunkOnly"])
    existing(sdk, older, **ovs_network())

    result = run_module(network_module.main, {"id": 500, "config_ovs_port_group": {"trunk_only": True}})

    assert result["failed"]
    assert "does not declare hvmTrunkOnly, which config_ovs_port_group.trunk_only sets" in result["msg"]
    request_json.assert_not_called()


def test_deprecated_attributes_are_not_generated():
    """A deprecated attribute in the generator's source schema exists only for existing
    configurations; the collection has none, so the generator leaves it out: subnet_ip_server_id (an int, where Morpheus
    wants the DHCP profile's policy path) and the top-level connected_gateway are not arguments."""
    for block in ("config_nsxt", "config_nsx_cloud"):
        options = network_gen.ARGUMENT_SPEC[block]["options"]

        assert "subnet_ip_server_id" not in options
        assert options["subnet_ip_server_path"] == {"type": "str"}

    assert "connected_gateway" not in network_gen.ARGUMENT_SPEC
    assert "connected_gateway" not in network_gen.RETURN_DOC


def test_dhcp_profile_is_set_by_its_policy_path(sdk, run_module, request_json):
    """Morpheus identifies an NSX-T segment's DHCP profile by its policy path (its subnetIpServerId key
    holds one): subnet_ip_server_path goes out as given, and the dropped subnet_ip_server_id is an
    unknown argument."""
    existing(sdk, NSXT, **nsxt_network())

    result = run_module(network_module.main, {"id": 500, "config_nsxt": {"subnet_ip_server_id": 7}})

    assert result["failed"]
    assert "subnet_ip_server_id" in result["msg"] and "Unsupported parameters" in result["msg"]
    request_json.assert_not_called()

    result = run_module(network_module.main, {"id": 500, "config_nsxt": {"subnet_ip_server_path": "/infra/dhcp-server-configs/b"}})

    assert result["changed"]
    request_json.assert_called_once_with("PUT", "/api/networks/500", body={"network": {"config": {"subnetIpServerId": "/infra/dhcp-server-configs/b"}}})


def test_undeclared_config_key_warns(sdk, run_module, request_json):
    """A free-form key the type lacks is the escape hatch: only a warning."""
    existing(sdk, payloads.HOST_NETWORK_TYPE, config={"customKey": "x"})

    with mock.patch.object(morpheus_utils.MorpheusModule, "warn") as warn:
        result = run_module(network_module.main, {"id": 500, "config": {"customKey": "x"}})

    assert not result.get("failed")
    assert any("does not declare customKey" in call.args[0] for call in warn.call_args_list)


def test_change_the_type_would_ignore_fails(sdk, run_module, request_json):
    """Morpheus drops a new name on a type whose nameEditable flag is off (and a new switchId, an
    option type that is not editable) without error: the module fails rather than report a change
    that never converges."""
    existing(sdk, OVS, **ovs_network())

    result = run_module(network_module.main, {"id": 500, "name": "renamed"})

    assert result["failed"]
    assert "accepts and ignores a change to name on network type ovsPortGroup" in result["msg"]

    result = run_module(network_module.main, {"id": 500, "switch_id": ""})

    assert result["failed"]
    assert "a change to switch_id" in result["msg"]
    request_json.assert_not_called()


def test_name_is_sent_only_when_it_changes(sdk, run_module, request_json):
    """Morpheus sets an empty displayName to the name it is sent, so an unchanged name stays out of the PUT."""
    existing(sdk, payloads.HOST_NETWORK_TYPE, displayName="shown", description="old")

    result = run_module(network_module.main, {"id": 500, "name": "net-a", "display_name": "", "description": ""})

    assert result["changed"]
    request_json.assert_called_once_with("PUT", "/api/networks/500", body={"network": {"displayName": "", "description": None}})


def test_rename_onto_an_empty_display_name(sdk, run_module, request_json):
    """NetworksController.update fills displayName in from a new name when the request's and the stored
    display name are both blank -- a Groovy truth test, so a sent "" is blank too. A task that wants the
    display name empty gets it with a second update, which the now non-blank stored value lets through;
    a task that leaves display_name alone sees the refilled value, which check mode predicts; a task
    that gives it a value is not refilled at all, so neither is its prediction."""
    sdk.networks.get_network_type.return_value = payloads.get_network_type(**payloads.HOST_NETWORK_TYPE)
    blank = payloads.get_network(displayName=None)
    refilled = payloads.get_network(name="renamed", displayName="renamed")
    cleared = payloads.get_network(name="renamed", displayName=None)
    shown = payloads.get_network(name="renamed", displayName="shown")

    sdk.networks.get_network.side_effect = [blank, refilled, cleared]
    result = run_module(network_module.main, {"id": 500, "name": "renamed", "display_name": ""})

    assert result["changed"]
    assert request_json.call_args_list == [
        mock.call("PUT", "/api/networks/500", body={"network": {"name": "renamed"}}),
        mock.call("PUT", "/api/networks/500", body={"network": {"displayName": ""}}),
    ]
    assert result["network"]["display_name"] is None
    assert result["diff"]["after"]["display_name"] is None

    sdk.networks.get_network.side_effect = [blank]
    result = run_module(network_module.main, {"id": 500, "name": "renamed", "display_name": ""}, check_mode=True)

    assert result["changed"]
    assert result["diff"]["after"]["display_name"] is None

    request_json.reset_mock()
    sdk.networks.get_network.side_effect = [blank, refilled]
    result = run_module(network_module.main, {"id": 500, "name": "renamed"})

    assert result["changed"]
    request_json.assert_called_once_with("PUT", "/api/networks/500", body={"network": {"name": "renamed"}})
    assert result["network"]["display_name"] == "renamed"

    sdk.networks.get_network.side_effect = [blank]
    result = run_module(network_module.main, {"id": 500, "name": "renamed"}, check_mode=True)

    assert result["diff"]["after"]["display_name"] == "renamed"

    request_json.reset_mock()
    sdk.networks.get_network.side_effect = [blank, shown]
    result = run_module(network_module.main, {"id": 500, "name": "renamed", "display_name": "shown"})

    assert result["changed"]
    request_json.assert_called_once_with("PUT", "/api/networks/500", body={"network": {"name": "renamed", "displayName": "shown"}})
    assert result["network"]["display_name"] == "shown"

    sdk.networks.get_network.side_effect = [blank]
    result = run_module(network_module.main, {"id": 500, "name": "renamed", "display_name": "shown"}, check_mode=True)

    assert result["diff"]["after"]["display_name"] == "shown"


def test_empty_tenant_ids_converge_on_the_owner(sdk, run_module, request_json):
    """tenant_ids [] revokes every tenant but the owner, whom Morpheus keeps: reading back the owner alone is converged."""
    existing(sdk, payloads.HOST_NETWORK_TYPE, tenants=[{"id": 1}], owner={"id": 1})

    result = run_module(network_module.main, {"id": 500, "tenant_ids": []})

    assert not result["changed"]
    request_json.assert_not_called()


def test_refused_delete_is_retried_then_reported(sdk, run_module, request_json):
    """HTTP 200 with success=false is a refusal, not a delete."""
    existing(sdk, payloads.HOST_NETWORK_TYPE)
    request_json.return_value = {"success": False, "msg": "Network is in use", "errors": {"hosts": "still attached"}}

    result = run_module(network_module.main, {"id": 500, "state": "absent"})

    assert result["failed"]
    assert "refused the delete 3 times: Network is in use; hosts: still attached" in result["msg"]
    assert request_json.call_count == network_module.DELETE_ATTEMPTS


def test_refused_delete_then_accepted(sdk, run_module, request_json):
    existing(sdk, payloads.HOST_NETWORK_TYPE)
    request_json.side_effect = [{"success": False, "msg": "busy"}, {"success": True}]
    # Found, then gone once deleted.
    sdk.networks.get_network.side_effect = [payloads.get_network(), payloads.api_error("get_network", 404, msg="Network not found")]

    result = run_module(network_module.main, {"id": 500, "state": "absent"})

    assert result["changed"]
    assert request_json.call_count == 2


def created(sdk: mock.MagicMock, request_json: mock.MagicMock, *statuses: str) -> None:
    sdk.networks.list_networks.return_value = payloads.list_networks()
    sdk.networks.list_network_types.return_value = payloads.list_network_types(payloads.network_type())
    sdk.networks.get_network.side_effect = [payloads.get_network(status=status) for status in statuses]
    request_json.return_value = {"success": True, "network": {"id": 500}}


CREATE_ARGS = {"name": "net-a", "cloud_id": 17, "group_id": 1, "type_code": "host"}


def test_create_waits_while_provisioning(sdk, run_module, request_json):
    """Morpheus answers a create while the network is still provisioning; the module reads it once it settled."""
    created(sdk, request_json, "provisioning", "provisioning", "available")

    result = run_module(network_module.main, CREATE_ARGS)

    assert result["changed"]
    assert sdk.networks.get_network.call_count == 3


def test_failed_provisioning_reports_the_network(sdk, run_module, request_json):
    created(sdk, request_json, "provisioning", "error")

    result = run_module(network_module.main, CREATE_ARGS)

    assert result["failed"]
    assert "network 500 provisioning failed: status 'error'" in result["msg"]


def test_stored_config_compares_type_tolerantly():
    """A UI-created network stores form strings ("on", "1500"); the module sends JSON types."""
    text = network_module.config_text

    assert text("on") == text(True) == text("true") == "true"
    assert text("off") == text(False) == "false"
    assert text("1500") == text(1500) == text(1500.0) == "1500"
    assert text("") is None and text(None) is None


def test_predicted_config_masks_secrets_as_the_appliance_does():
    """Morpheus masks a configuration key whose name contains password or pwd on read-back
    (its ConfigUtility rule); a predicted diff.after must not reveal what the task sent. A value
    that is already the appliance's mask (an untouched secret) is kept as it is."""
    submitted = {"hvmVlanTrunks": "100", "proxyPassword": "s3cret", "apiPwd": "x", "emptyPassword": "", "keptPassword": "************"}
    masked = network_module.masked_config(submitted)

    expected = {"hvmVlanTrunks": "100", "proxyPassword": "*****", "apiPwd": "*****", "emptyPassword": "", "keptPassword": "************"}
    assert masked == expected
    assert network_module.masked_config(None) is None


def test_masked_config_secret_is_replaced_or_cleared_but_never_echoed(sdk, run_module, request_json):
    """Morpheus never returns a secret, so a masked read-back cannot be compared with the task's value.
    Its update takes any submitted value that is not a mask as the new secret (an empty string clears
    it) and drops a masked echo (NetworksController.serializeConfigProps): the module sends the former,
    reporting a change every run, and skips the latter."""
    existing(sdk, payloads.HOST_NETWORK_TYPE, config={"proxyPassword": "************", "proxyHost": "p"})

    result = run_module(network_module.main, {"id": 500, "config": {"proxyPassword": "new-secret", "proxyHost": "p"}}, check_mode=True)

    assert result["changed"]
    assert result["diff"]["after"]["config_from_api"] == {"proxyPassword": "*****", "proxyHost": "p"}
    assert "new-secret" not in str(result)
    request_json.assert_not_called()

    result = run_module(network_module.main, {"id": 500, "config": {"proxyPassword": "new-secret", "proxyHost": "p"}})

    assert result["changed"]
    request_json.assert_called_once_with("PUT", "/api/networks/500", body={"network": {"config": {"proxyPassword": "new-secret"}}})
    assert result["diff"]["before"]["config_from_api"]["proxyPassword"] == "************"
    assert "new-secret" not in str(result)

    request_json.reset_mock()
    result = run_module(network_module.main, {"id": 500, "config": {"proxyPassword": None}})

    assert result["changed"]
    request_json.assert_called_once_with("PUT", "/api/networks/500", body={"network": {"config": {"proxyPassword": ""}}})

    request_json.reset_mock()
    result = run_module(network_module.main, {"id": 500, "config": {"proxyPassword": "************", "proxyHost": "p"}})

    assert not result["changed"]
    request_json.assert_not_called()


def test_name_lookup_fails_when_the_matches_exceed_one_page(sdk, run_module, request_json):
    """GET /api/networks?name= is a search; when its total exceeds the page returned (the specification
    declares no paging parameters for it), an exact match may be unseen, so the module fails rather than
    guess (create a duplicate or report absent)."""
    listing = payloads.list_networks(payloads.network(name="net-a"))
    assert listing.meta is not None
    listing.meta.total = 150
    sdk.networks.list_networks.return_value = listing

    result = run_module(network_module.main, {"name": "net-a", "cloud_id": 17, "group_id": 1, "type_code": "host"})

    assert result["failed"]
    assert "more than one page" in result["msg"]
    sdk.networks.list_networks.assert_called_once_with(name="net-a", zone_id=17)
    request_json.assert_not_called()


# -- SDK contracts ------------------------------------------------------------------


class TestSDKContract:
    """The SDK behaviours the module relies on, and the ones that route its writes through request_json()."""

    def test_config_keeps_undeclared_keys(self):
        # The network's config is the stored map: every key the appliance
        # returns must survive, or the module could not compare a typed block.
        cfg = sdk_models.GetNetworkConfig.model_validate({"hvmVlanTrunks": "100,200", "hvmMtu": 1500, "connectedGateway": "/infra/tier-1s/x"})

        assert cfg.model_dump(by_alias=True) == {"hvmVlanTrunks": "100,200", "hvmMtu": 1500, "connectedGateway": "/infra/tier-1s/x"}

    def test_create_config_union_cannot_carry_a_typed_map(self):
        # The create model's config union matches a map it does not know as
        # its GCP variant: the key is dropped and GCP defaults are injected
        # (and so is a visibility default). Hence POST through request_json().
        request = sdk_models.CreateNetworksRequest.model_validate(
            {"network": {"name": "n", "site": {"id": 1}, "zone": {"id": 2}, "config": {"hvmVlanTrunks": "100,200"}}}
        )
        wire = json.loads(utils.marshal_json(request, sdk_models.CreateNetworksRequest))["network"]

        assert "hvmVlanTrunks" not in wire["config"]
        assert wire["config"] == {"mtu": "1460", "autoCreate": True}

    def test_update_model_injects_a_visibility_default(self):
        # A partial PUT through the update model would always send
        # visibility=private, turning a public network private. Hence PUT
        # through request_json().
        body = sdk_models.UpdateNetworkRequestBody.model_validate({"network": {"description": "d"}})
        wire = json.loads(utils.marshal_json(body, sdk_models.UpdateNetworkRequestBody))["network"]

        assert wire == {"description": "d", "visibility": "private"}

    def test_delete_response_drops_the_refusal_reason(self):
        # A refused delete explains itself in msg/errors, which the delete
        # response model drops. Hence DELETE through request_json().
        response = sdk_models.DeleteNetworkResponse.model_validate({"success": False, "msg": "Network is in use"})

        assert response.model_dump(by_alias=True) == {"success": False}
