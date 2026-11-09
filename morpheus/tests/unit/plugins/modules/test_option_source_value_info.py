# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the option_source_value_info lookup module.

The lookups themselves (select by name, by value, several matches, no match)
are deliberately not unit-tested against a simulated Morpheus; they are covered
by the integration target (tests/integration/targets/option_source_value_info/).

What is here: the module against its hand-written schema, the refusals made
before any API call, and the API edge cases the module codes around, ported
from the provider's utils/optionsource/optionsource_internal_test.go
(TestUnit*). The response bodies are the provider's, as a 9.0.1 appliance
returns them, abbreviated.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List
from unittest import mock
from urllib.parse import urlencode

import httpx
import pytest
from openapi import errors as sdk_errors

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import option_source_value_info as schema
from ansible_collections.hpe.morpheus.plugins.modules import option_source_value_info as osv

ZONE_POOLS_DATA = json.loads(
    """[
  {"name":"Resource Pools","isGroup":true,"group":"pool"},
  {"enabled":true,"externalId":null,"group":"pool","id":1,"isDefault":false,
   "name":"Duck","providerType":"mvm","type":"mvm-cluster","value":"pool-1"},
  {"enabled":true,"externalId":null,"group":"pool","id":1702,"isDefault":false,
   "name":"jasontest","providerType":"mvm","type":"mvm-cluster","value":"pool-1702"}
]"""
)

ZONE_NETWORK_OPTIONS_DATA = json.loads(
    """{
  "networks":[
    {"id":"network-1","name":"Management","dhcpServer":true,"allowStaticOverride":false,"pool":null},
    {"id":"network-91","name":"eoghan-demo-network","dhcpServer":true,"allowStaticOverride":false,
     "pool":{"id":3,"name":"p"}}],
  "networkGroups":[],
  "networkSubnets":[],
  "networkTypes":[{"id":4,"code":"kvmBridge","name":"Bridge"}],
  "hasNetworks":true,"maxNetworks":0,"enableNetworkTypeSelection":"on","supportsNetworkSelection":true
}"""
)


@pytest.fixture
def request_json(monkeypatch: pytest.MonkeyPatch, sdk: mock.MagicMock) -> mock.MagicMock:
    """MorpheusModule.request_json, the module's only API call."""
    stub = mock.MagicMock(name="request_json", return_value={"success": True, "data": []})
    monkeypatch.setattr(morpheus_utils.MorpheusModule, "request_json", lambda self, *args, **kwargs: stub(*args, **kwargs))

    return stub


# -- the module against its schema --------------------------------------------


def test_return_doc_matches_schema():
    assert osv.RETURN.strip() == schema.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A schema with a new attribute fails here until the module maps it."""
    mapped = schema.OptionSourceValueModel.from_dict(osv.value_from_object(ZONE_POOLS_DATA[1]))

    assert set(schema.COMPUTED_FIELDS) == set(mapped.to_dict(omit_none=False))


def test_every_typed_argument_is_in_the_schema():
    """TestUnitTypedKeysCoverEveryTypedField: each typed argument exists and reaches the request."""
    typed = [entry[0] for entry in osv.TYPED_KEYS]

    assert set(typed) <= set(schema.ARGUMENT_SPEC)
    assert set(schema.ARGUMENT_SPEC) - set(typed) == {"source", "service_type", "parameters", "parameter_style", "collection", "name", "value"}


def test_parameter_style_choices():
    assert schema.ARGUMENT_SPEC["parameter_style"]["choices"] == ["auto", "top_level", "config"]


# -- refusals before any call ---------------------------------------------------


@pytest.mark.parametrize(
    "args, message",
    [
        ({}, "missing required arguments: source"),
        ({"source": "  "}, "source must not be empty"),
        ({"source": "zonePools", "cloud_id": 1, "parameters": {"zoneId": 2}}, 'parameter "zoneId" is set both by cloud_id and in parameters ("2")'),
        ({"source": "groups", "parameter_style": "both"}, "parameter_style must be one of: auto, top_level, config"),
    ],
)
def test_refused_before_any_call(run_module, request_json, args, message):
    result = run_module(osv.main, args)

    assert result["failed"]
    assert message in result["msg"]
    request_json.assert_not_called()


# -- the request (TestUnitRequestPathAndQuery, TestUnitMergeParameters) ------------


def test_path():
    assert osv.request_path("networks", None) == "/api/options/networks"
    assert osv.request_path("scvmmLibraryShares", "scvmm") == "/api/options/scvmm/scvmmLibraryShares"
    assert osv.request_path("a/b", None) == "/api/options/a%2Fb"
    # Go's url.PathEscape: / ; , ? and the RFC 2396 marks are escaped, $&+:=@ are not.
    assert osv.request_path("a;b,c?d!e(f)g*h'i", None) == "/api/options/a%3Bb%2Cc%3Fd%21e%28f%29g%2Ah%27i"
    assert osv.request_path("a$b&c+d:e=f@g-h_i.j~k", None) == "/api/options/a$b&c+d:e=f@g-h_i.j~k"


@pytest.mark.parametrize(
    "style, expected",
    [
        (None, "config%5Bphrase%5D=a+b&config%5BzoneId%5D=1&phrase=a+b&zoneId=1"),
        ("auto", "config%5Bphrase%5D=a+b&config%5BzoneId%5D=1&phrase=a+b&zoneId=1"),
        ("top_level", "phrase=a+b&zoneId=1"),
        ("config", "config%5Bphrase%5D=a+b&config%5BzoneId%5D=1"),
    ],
)
def test_query_per_style(style, expected):
    assert urlencode(osv.request_query({"zoneId": "1", "phrase": "a b"}, style)) == expected


def test_typed_arguments_fan_out_to_their_keys():
    got = osv.merge_parameters(
        {"phrase": "web"},
        {
            "cloud_id": 1,
            "group_id": 265,
            "layout_id": 1193,
            "provision_type_code": "kvm",
            "provision_type_id": 3,
            "pool_id": "pool-1",
            "credential_id": 12,
            "parent_id": 7,
            "plan_id": 19,
            "server_group_id": 1,
            "provider_id": 4,
        },
    )

    assert got == {
        "phrase": "web",
        "zoneId": "1",
        "cloudId": "1",
        "groupId": "265",
        "siteId": "265",
        "layoutId": "1193",
        "provisionTypeCode": "kvm",
        "provisionType": "kvm",
        "provisionTypeId": "3",
        "poolId": "pool-1",
        "credential.type": "12",
        "parentId": "7",
        "parentid": "7",
        "planId": "19",
        "serverGroupId": "1",
        "providerId": "4",
    }


def test_parameters_values_are_sent_as_strings():
    assert osv.merge_parameters({"max": 5, "enabled": True}, {}) == {"max": "5", "enabled": "true"}


def test_describe_parameters_sorts_keys():
    assert osv.describe_parameters({"zoneId": "1", "layoutId": "5"}) == "layoutId=5, zoneId=1"
    assert osv.describe_parameters({}) == "(none)"


def test_the_request_sent(run_module, request_json):
    """The fan-out and the config[...] form reach request_json as query pairs."""
    request_json.return_value = {"success": True, "data": [{"name": "a", "value": "1"}]}

    result = run_module(osv.main, {"source": "groups", "cloud_id": 1, "parameter_style": "config"})

    assert not result.get("failed"), result
    request_json.assert_called_once_with("GET", "/api/options/groups", query=[("config[cloudId]", "1"), ("config[zoneId]", "1")])


# -- TestUnitServerSetParameters --------------------------------------------------


def test_server_set_parameters():
    assert osv.server_set_parameters({"zoneId": "1", "accountId": "451", "namespace": "x"}) == ["accountId", "namespace"]
    assert osv.server_set_parameters({"zoneId": "1"}) == []
    assert "authenticate as a user of that tenant" in osv.server_set_advice("accountId")
    assert "namespace" in osv.server_set_advice("namespace")


def test_a_server_set_parameter_is_a_warning_not_an_error(run_module, request_json):
    request_json.return_value = {"success": True, "data": [{"name": "a", "value": "1"}]}

    with mock.patch.object(morpheus_utils.MorpheusModule, "warn") as warn:
        result = run_module(osv.main, {"source": "groups", "parameters": {"accountId": "451"}})

    assert not result.get("failed"), result
    assert "parameter accountId is set by the server" in warn.call_args[0][0]


# -- the server's generic failure (optionsource.ServerError.Gasket) ----------------


def gasket_error() -> sdk_errors.SDKError:
    """The 500 Morpheus answers an unknown source (or bad parameters) with, as request_json raises it."""
    response = httpx.Response(
        500,
        json={"success": False, "msg": "Morpheus threw a gasket: No signature of method optionSourceService.noSuchSource()"},
        request=httpx.Request("GET", "https://morpheus.test/api/options/noSuchSource?zoneId=1"),
    )

    return sdk_errors.SDKError("Internal Server Error", response)


def test_a_gasket_failure_names_the_likely_causes(run_module, request_json):
    request_json.side_effect = gasket_error()

    result = run_module(osv.main, {"source": "noSuchSource", "cloud_id": 1})

    assert result["failed"]
    assert result["status_code"] == 500
    assert "reading option source 'noSuchSource' (GET /api/options/noSuchSource?" in result["msg"]
    assert "unknown source name" in result["msg"]
    assert "parameters sent: cloudId=1, zoneId=1" in result["msg"]
    assert "threw a gasket" in result["msg"]


def test_another_server_failure_is_reported_plainly(run_module, request_json):
    response = httpx.Response(403, json={"success": False, "msg": "Forbidden"}, request=httpx.Request("GET", "https://morpheus.test/api/options/groups"))
    request_json.side_effect = sdk_errors.SDKError("Forbidden", response)

    result = run_module(osv.main, {"source": "groups"})

    assert result["failed"]
    assert result["status_code"] == 403
    assert "unknown source name" not in result["msg"]


# -- the response (TestUnitParseData*) ------------------------------------------------


def test_header_rows_are_dropped_and_attributes_stringified():
    values = osv.parse_data("zonePools", ZONE_POOLS_DATA, None)

    assert [(v["name"], v["value"]) for v in values] == [("Duck", "pool-1"), ("jasontest", "pool-1702")]
    assert values[1]["attributes"] == {
        "id": "1702",
        "providerType": "mvm",
        "type": "mvm-cluster",
        "enabled": "true",
        "isDefault": "false",
        "group": "pool",
    }


def test_an_object_needs_a_collection():
    with pytest.raises(osv.OptionSourceError, match="set collection to one of: networkGroups, networkSubnets, networkTypes, networks"):
        osv.parse_data("zoneNetworkOptions", ZONE_NETWORK_OPTIONS_DATA, None)

    with pytest.raises(osv.OptionSourceError, match='has no list named "hasNetworks"'):
        osv.parse_data("zoneNetworkOptions", ZONE_NETWORK_OPTIONS_DATA, "hasNetworks")


def test_id_stands_in_for_a_missing_value():
    values = osv.parse_data("zoneNetworkOptions", ZONE_NETWORK_OPTIONS_DATA, "networks")

    assert (values[0]["name"], values[0]["value"]) == ("Management", "network-1")
    assert values[0]["attributes"]["id"] == "network-1"
    assert "pool" not in values[0]["attributes"]
    assert values[1]["attributes"]["pool"] == '{"id":3,"name":"p"}'
    assert osv.parse_data("zoneNetworkOptions", ZONE_NETWORK_OPTIONS_DATA, "networkGroups") == []


def test_other_shapes():
    with pytest.raises(osv.OptionSourceError, match='returns a list, so collection "networks" does not apply'):
        osv.parse_data("groups", [{"name": "a", "value": "1"}], "networks")

    assert osv.parse_data("x", None, None) == []
    assert [(v["name"], v["value"]) for v in osv.parse_data("x", ["a", "b"], None)] == [("a", "a"), ("b", "b")]
    assert osv.parse_data("x", [{"name": "n", "value": 1702}], None)[0]["value"] == "1702"
    assert len(osv.parse_data("x", [{"name": "h", "isGroup": "true"}, {"name": "n", "value": "v"}], None)) == 1


# -- the result (TestUnitMissingContextHint, datasource.go's cardinality) -------------


def test_missing_context_hint():
    assert "set layout_id or provision_type_code" in osv.missing_context_hint("zonePools", {"zoneId": "1"})
    assert osv.missing_context_hint("zonePools", {"zoneId": "1", "layoutId": "5"}) == ""
    assert osv.missing_context_hint("zoneNetworkOptions", {"zoneId": "1", "provisionType": "kvm"}) == ""
    assert osv.missing_context_hint("groups", {}) == ""


def test_no_values_with_a_hint_or_the_parameters_sent():
    with pytest.raises(osv.OptionSourceError) as caught:
        osv.select("zonePools", {"zoneId": "1"}, [], "Duck", None)

    assert 'no match for option source "zonePools"' in str(caught.value)
    assert "The source returned no values. zonePools requires a provisioning context: set layout_id or provision_type_code" in str(caught.value)

    with pytest.raises(osv.OptionSourceError, match=r"The source returned no values\. Parameters sent: zoneId=1\."):
        osv.select("groups", {"zoneId": "1"}, [], None, None)


def test_no_match_lists_the_values():
    values: List[Dict[str, Any]] = osv.parse_data("zonePools", ZONE_POOLS_DATA, None)

    with pytest.raises(osv.OptionSourceError) as caught:
        osv.select("zonePools", {}, values, "no-such-cluster", "pool-9")

    assert 'None of the 2 values the source returned has name "no-such-cluster" and value "pool-9". The values are:\n    Duck (pool-1)' in str(
        caught.value
    )


def test_multiple_matches_list_the_candidates_at_most_ten():
    values = [{"name": "n%02d" % i, "value": str(i), "attributes": {}} for i in range(12)]

    with pytest.raises(osv.OptionSourceError) as caught:
        osv.select("groups", {}, values, None, None)

    message = str(caught.value)
    assert 'multiple matches for option source "groups": Expected exactly one value, found 12:' in message
    assert "n09 (9)" in message and "n10 (10)" not in message
    assert "… and 2 more" in message
    assert "Narrow the result with name or value" in message


def test_a_name_equal_to_its_value_is_listed_once():
    assert osv.describe_candidates([{"name": "x", "value": "x"}, {"name": "", "value": "y"}]) == "x\n    y"
