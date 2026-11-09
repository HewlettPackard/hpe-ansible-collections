# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written cluster module.

The module's behaviour (lookups, create and delete waits, idempotency,
check/diff mode, the provision-time refusals) is deliberately not unit-tested
against a simulated Morpheus: that only proves the module against its own
model of the appliance. It is covered by the integration target
(tests/integration/targets/cluster/), which runs only against a live
appliance and a set of hosts to build a cluster on.

What is here: the module against its generated schema, the comparison that
decides what an existing cluster needs and the request bodies (pure
functions), one pin per API quirk the module codes around, the serialisation
contract of the SDK models it bypasses, and the clean-up after a failed
create, which a live run cannot bring about on demand.

The provider's unit tests for hpe_morpheus_cluster:

  gate_test.go
    TestDecideHvm2LayoutNoFieldsSet                    -> test_hvm2_given
    TestDecideHvm2LayoutAllows                         -> test_hvm2_layout_gate
    TestDecideHvm2LayoutRefuses                        -> test_hvm2_layout_gate
    TestDecideHvm2LayoutFailsOpenNilVersion            -> test_hvm2_layout_gate
    TestDecideHvm2LayoutFailsOpenUnparseable           -> test_hvm2_layout_gate
    TestHvm2FieldsSet                                  -> test_hvm2_given,
                                                          test_hvm2_settings_are_the_documented_ones
    TestClusterHvmVirtSwitchMinLayoutVersionIsDocumentedValue
                                                       -> test_hvm2_settings_are_the_documented_ones
  clearable_internal_test.go
    TestUnitClearableClassificationIsComplete          -> test_every_argument_is_classified
    TestUnitClearableAttributesNeedNoRecord            -> no analogue: a Terraform private-state
                                                          detail. Ansible keeps no state.
  write_only_internal_test.go, write_only_unit_test.go
    TestUnitClusterHostHashExtractor                   -> no analogue: the provider's digests of
    TestUnitClusterHostDriftWarnPath                      server.ssh_password_wo and its per-host
    TestUnitClusterHostSetChangeNotDrift                  sshPasswordHash drift detection exist because
                                                          Terraform stores state; the module sends the
                                                          password on create only and never compares it.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlsplit

import httpx
import openapi
import pydantic
import pytest
import yaml
from openapi import errors as sdk_errors
from openapi import models

from ansible_collections.hpe.morpheus.plugins.doc_fragments import cluster_gen as cluster_doc
from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusApiError, MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_gen
from ansible_collections.hpe.morpheus.plugins.modules import cluster as cluster_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

GENERATED_OPTIONS: Dict[str, Any] = yaml.safe_load(cluster_doc.ModuleDocFragment.DOCUMENTATION)["options"]

HVM_BLOCK = {"cpu_arch": "x86_64", "cpu_model": "host-model", "power_policy": "balanced", "create_user": False}


class RequestJsonStub:
    """Stands in for MorpheusModule.request_json(): records every request, answers from a queue.

    Installed on the class, so it is called without the module instance
    (only functions are bound as methods). A queued exception is raised
    instead of returned. Each call is recorded as (method, path, body, query).
    """

    def __init__(self) -> None:
        self.calls: List[Tuple[str, str, Optional[Dict[str, Any]], Optional[Dict[str, Any]]]] = []
        self.responses: List[Any] = []

    def __call__(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, query: Optional[Dict[str, Any]] = None) -> Any:
        self.calls.append((method, path, body, query))

        if not self.responses:
            return None

        answer = self.responses.pop(0)

        if isinstance(answer, Exception):
            raise answer

        return answer


@pytest.fixture
def request_json(monkeypatch: pytest.MonkeyPatch) -> RequestJsonStub:
    stub = RequestJsonStub()
    monkeypatch.setattr(MorpheusModule, "request_json", stub)

    return stub


def not_found(path: str) -> sdk_errors.SDKError:
    """The SDKError request_json() raises for a 404, as GET /api/clusters/{id} answers for a cluster that is gone."""
    response = httpx.Response(404, json={"success": False, "msg": "Cluster not found"}, request=httpx.Request("GET", payloads.BASE_URL + path))

    return sdk_errors.SDKError("Not Found", response)


def http_error(status: int, path: str) -> sdk_errors.SDKError:
    """The SDKError request_json() raises for an HTTP failure of a GET of ``path``."""
    response = httpx.Response(status, json={"success": False, "msg": "the appliance says %d" % status}, request=httpx.Request("GET", payloads.BASE_URL + path))

    return sdk_errors.SDKError(response.reason_phrase, response)


def current_of(api: Dict[str, Any]) -> Any:
    """An existing HVM cluster read back as the module reads it, for a task that gives nothing extra."""
    return cluster_module.cluster_from_api(api, cluster_module.HVM_TYPE_CODE, {}, manages_config=False)


# -- the module against its generated schema ------------------------------------


def test_return_doc_matches_generated_schema():
    assert cluster_module.RETURN.strip() == cluster_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated root option is classified exactly once: updatable,
    provision-time, or deliberately not compared with a reason. A regenerated
    schema with a new attribute fails here until a human decides how the
    module manages it (the provider's TestUnitClearableClassificationIsComplete).
    """
    options = set(cluster_gen.ARGUMENT_SPEC)
    buckets = {
        "UPDATABLE_FIELDS": set(cluster_module.UPDATABLE_FIELDS),
        "PROVISION_TIME_FIELDS": set(cluster_module.PROVISION_TIME_FIELDS),
        "NOT_UPDATABLE": set(cluster_module.NOT_UPDATABLE),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    assert all(reason.strip() for reason in cluster_module.NOT_UPDATABLE.values())

    # The schema's immutable attributes are never updated in place.
    assert set(cluster_gen.IMMUTABLE_FIELDS).isdisjoint(cluster_module.UPDATABLE_FIELDS)


def test_every_typed_block_option_is_mapped():
    """Every config_hvm sub-option has one wire key and a mode, and every
    sub-option the schema says cannot change after creation is one the
    module never updates."""
    options = cluster_gen.ARGUMENT_SPEC["config_hvm"]["options"]
    names = [f.name for f in cluster_module.HVM_FIELDS]
    keys = [f.key for f in cluster_module.HVM_FIELDS]

    assert sorted(names) == sorted(options)
    assert len(set(keys)) == len(keys)
    assert {f.mode for f in cluster_module.HVM_FIELDS} == {cluster_module.UPDATE, cluster_module.PROVISION, cluster_module.CREATE}

    documented = GENERATED_OPTIONS["config_hvm"]["suboptions"]
    immutable = {name for name, option in documented.items() if "Cannot be changed after the object is created." in option["description"]}
    never_updated = {f.name for f in cluster_module.HVM_FIELDS if f.mode != cluster_module.UPDATE}

    assert immutable <= never_updated

    # The on/off sub-options are the boolean ones.
    booleans = {name for name, spec in options.items() if spec["type"] == "bool"}
    assert {f.name for f in cluster_module.HVM_FIELDS if f.onoff} | {"create_user"} == booleans


def test_every_server_option_is_mapped():
    """Every server sub-option the schema declares reaches the create request
    exactly one way."""
    routes = [set(cluster_module.SERVER_KEYS), set(cluster_module.SERVER_REFERENCES), set(cluster_module.SERVER_SHAPED)]

    assert set.union(*routes) == set(cluster_gen.ARGUMENT_SPEC["server"]["options"])
    assert sum(len(route) for route in routes) == len(set.union(*routes))


def test_hvm2_settings_are_the_documented_ones():
    """The sub-options the layout gate covers are exactly those the schema
    documents as needing clusterVersion 2.0 (the provider's TestHvm2FieldsSet
    and TestClusterHvmVirtSwitchMinLayoutVersionIsDocumentedValue)."""
    documented = GENERATED_OPTIONS["config_hvm"]["suboptions"]
    needs_2_0 = {name for name, option in documented.items() if "clusterVersion 2.0 or greater" in " ".join(option["description"])}

    assert {f.name for f in cluster_module.HVM_FIELDS if f.hvm2} == needs_2_0
    assert cluster_module.HVM2_MIN_LAYOUT_VERSION == (2, 0)


# -- the HVM 2.0 layout gate (the provider's gate_test.go) ------------------------


def test_hvm2_given():
    assert cluster_module.hvm2_given(HVM_BLOCK) == []
    assert cluster_module.hvm2_given(dict(HVM_BLOCK, dns1="8.8.8.8", virt_switch_name="vs0")) == ["config_hvm.dns1", "config_hvm.virt_switch_name"]
    # An empty string is a value, as the provider's IsNull check has it.
    assert cluster_module.hvm2_given(dict(HVM_BLOCK, no_proxy="")) == ["config_hvm.no_proxy"]


def test_hvm2_keys_given():
    """The same settings by their keys in a free-form config, given as hvm2_given() has them."""
    assert cluster_module.hvm2_keys_given({"cpuModel": "host-model"}) == []
    assert cluster_module.hvm2_keys_given({"dns1": "8.8.8.8", "virtSwitchName": "vs0", "noProxy": "", "ntp1": None}) == [
        "config.dns1",
        "config.virtSwitchName",
        "config.noProxy",
    ]


@pytest.mark.parametrize(
    "args, answers, sent",
    [
        pytest.param(
            {
                "name": "c1",
                "cloud_id": 1,
                "group_id": 2,
                "layout_id": 449,
                "cluster_type_code": "mvm-cluster",
                "config": {"cpuArch": "x86_64", "dns1": "8.8.8.8"},
                "server": {"ssh_hosts": [{"name": "h1", "ip": "10.0.0.1"}]},
            },
            [],
            [("GET", "/api/library/cluster-layouts/449")],
            id="create",
        ),
        pytest.param(
            {"id": 5, "cluster_type_code": "mvm-cluster", "config": {"dns1": "8.8.8.8"}},
            [{"cluster": payloads.cluster()}],
            [("GET", "/api/clusters/5"), ("GET", "/api/library/cluster-layouts/449")],
            id="update",
        ),
    ],
)
def test_hvm2_settings_in_an_hvm_free_form_config_meet_the_layout_gate(sdk, run_module, request_json, args, answers, sent):
    """An HVM cluster's free-form config takes the HVM 2.0 network settings
    by their keys: for a layout older than clusterVersion 2.0 they are
    refused before anything is sent, as config_hvm's are, rather than sent
    for Morpheus to drop."""
    sdk.clusters.list_clusters.return_value = payloads.list_clusters()
    sdk.clusters.list_cluster_types.return_value = payloads.models.ListClusterTypesResponse.model_validate(
        {"clusterTypes": [{"id": 4, "code": "mvm-cluster", "name": "HVM"}]}
    )
    request_json.responses = answers + [{"layout": {"id": 449, "clusterVersion": "1.3"}}]

    result = run_module(cluster_module.main, args)

    assert result.get("failed") is True
    assert "clusterVersion is 2.0 or greater" in result["msg"]
    assert "(config.dns1; layout 449)" in result["msg"]
    assert [call[:2] for call in request_json.calls] == sent
    sdk.clusters.delete_cluster.assert_not_called()


@pytest.mark.parametrize(
    "version, refused",
    [
        ("2.0", False),
        ("2.1", False),
        ("10", False),
        (2.0, False),
        ("1.3", True),
        ("1.99", True),
        # Fails open, as decideHvm2Layout: a missing or unreadable version
        # never blocks the operation.
        (None, False),
        ("", False),
        ("not-a-version", False),
    ],
)
def test_hvm2_layout_gate(version: Any, refused: bool):
    refusal = cluster_module.hvm2_refusal(version)

    assert (refusal is not None) is refused

    if refused:
        assert "clusterVersion is 2.0 or greater" in str(refusal)
        assert repr(str(version)) in str(refusal)


# -- comparison: the API quirks the module codes around ---------------------------


def test_provision_time_sub_options_are_refused_only_when_reported():
    """A provision-time sub-option Morpheus does not report cannot be compared:
    it is not refused (and never sent on update); one it reports differently is."""
    params = {"config_hvm": dict(HVM_BLOCK, compute_vlans="100")}

    unreported = payloads.cluster()
    plan = cluster_module.plan_update(params, unreported, current_of(unreported))
    assert plan.refusals == [] and plan.empty

    reported = payloads.cluster(config=dict(payloads.CLUSTER["config"], computeVlans="200"))
    plan = cluster_module.plan_update(params, reported, current_of(reported))
    assert plan.refusals == [("config_hvm.compute_vlans", "200", "100")]
    assert plan.empty


def test_provision_time_keys_of_the_free_form_config_are_refused_as_the_sub_options():
    """In an HVM cluster's free-form config the provision-time keys are
    refused, and left unchecked when unreported, as config_hvm's
    sub-options are, rather than sent for Morpheus only to store them.
    Another cluster type's keys of the same name are sent as before."""
    params = {"config": {"computeVlans": "100"}}

    unreported = payloads.cluster()
    plan = cluster_module.plan_update(params, unreported, current_of(unreported))
    assert plan.refusals == [] and plan.empty

    reported = payloads.cluster(config=dict(payloads.CLUSTER["config"], computeVlans="200"))
    plan = cluster_module.plan_update(params, reported, current_of(reported))
    assert plan.refusals == [("config.computeVlans", "200", "100")]
    assert plan.empty

    same = cluster_module.plan_update({"config": {"computeVlans": "200"}}, reported, current_of(reported))
    assert same.refusals == [] and same.empty

    other_type = cluster_module.cluster_from_api(reported, "kubernetes-cluster", {}, manages_config=True)
    plan = cluster_module.plan_update(params, reported, other_type)
    assert plan.refusals == [] and plan.raw == {"computeVlans": "100"}


def test_updatable_sub_options_compare_as_the_appliance_stores_them():
    """dynamic_placement is stored as on/off; an updatable sub-option Morpheus
    does not report is sent; create_user is never compared."""
    api = payloads.cluster()
    current = current_of(api)

    same = cluster_module.plan_update({"config_hvm": dict(HVM_BLOCK, dynamic_placement=False, create_user=True)}, api, current)
    assert same.empty

    plan = cluster_module.plan_update({"config_hvm": dict(HVM_BLOCK, dynamic_placement=True, dns1="8.8.8.8")}, api, current)
    assert plan.hvm == {"dynamic_placement": True, "dns1": "8.8.8.8"}
    assert cluster_module.update_payload(plan) == {"cluster": {"config": {"dynamicPlacementMode": "on", "dns1": "8.8.8.8"}}}


def test_vcpu_placement_is_the_clusters_cpu_placement_mode():
    """The layouts' vcpuPlacementMode option is the cluster's own
    cpuPlacementMode (MorpheusComputeTypeSeed: fieldContext domain): read from
    there, and updated there as well as under the configuration key the
    provider sends -- through config_hvm and the free-form config alike. The
    GET always has the key (_cluster.gson), so null is a cleared setting."""
    api = payloads.cluster(cpuPlacementMode="auto", config=dict(payloads.CLUSTER["config"], vcpuPlacementMode="unmanaged"))
    current = current_of(api)

    assert current.config_hvm is not None and current.config_hvm.vcpu_placement_mode == "auto"
    assert cluster_module.plan_update({"config_hvm": dict(HVM_BLOCK, vcpu_placement_mode="auto")}, api, current).empty
    assert cluster_module.plan_update({"config": {"vcpuPlacementMode": "auto"}}, api, current).empty

    for params in ({"config_hvm": dict(HVM_BLOCK, vcpu_placement_mode="unmanaged")}, {"config": {"vcpuPlacementMode": "unmanaged"}}):
        plan = cluster_module.plan_update(params, api, current)
        assert cluster_module.update_payload(plan) == {"cluster": {"cpuPlacementMode": "unmanaged", "config": {"vcpuPlacementMode": "unmanaged"}}}

    cleared = payloads.cluster(cpuPlacementMode=None)
    assert cluster_module.plan_update({"config_hvm": dict(HVM_BLOCK, vcpu_placement_mode="")}, cleared, current_of(cleared)).empty
    assert cluster_module.plan_update({"config": {"vcpuPlacementMode": None}}, cleared, current_of(cleared)).empty


def test_vcpu_placement_morpheus_does_not_report_is_not_checked():
    """Morpheus 9.0.1 neither reports the cluster's cpuPlacementMode
    (_cluster.gson has no such key) nor updates it: there the placement is
    set only by the create, and an existing cluster's is not compared or
    sent -- through config_hvm and the free-form config alike -- as a
    provision-time value Morpheus does not report."""
    api = {key: value for key, value in payloads.cluster().items() if key != "cpuPlacementMode"}
    current = current_of(api)

    assert current.cpu_placement_mode is None
    assert current.config_hvm is not None and current.config_hvm.vcpu_placement_mode is None

    for params in ({"config_hvm": dict(HVM_BLOCK, vcpu_placement_mode="auto")}, {"config": {"vcpuPlacementMode": "auto"}}):
        assert cluster_module.plan_update(params, api, current).empty

    renamed = cluster_module.plan_update({"name": "renamed", "config_hvm": dict(HVM_BLOCK, vcpu_placement_mode="auto")}, api, current)
    assert cluster_module.update_payload(renamed) == {"cluster": {"name": "renamed"}}


def test_labels_compare_ignoring_case_and_order():
    """The provider adapts the labels' case to the configuration because the
    appliance may change it; the module compares them as a set, ignoring case."""
    api = payloads.cluster(labels=["Terraform", "test"])
    current = current_of(api)

    assert cluster_module.plan_update({"labels": ["test", "terraform"]}, api, current).empty
    assert cluster_module.plan_update({"labels": ["test"]}, api, current).fields == {"labels": ["test"]}


def test_free_form_config_compares_stored_text():
    """The configuration map comes back as the appliance stores it: text where
    the task may give a boolean or a number, and a set secret masked, at any
    depth (ConfigUtility.deepCleanValues), beside its digest. That cannot be
    compared, so it is sent only with update_secrets=always; a clear always
    is, and converges, because an empty secret reads back null
    (ConfigUtility.maskSecret). createUser is never reported (the provider's
    read.go), so it is a create-time key in the free-form config too."""
    storage = {"target": "iqn-1", "chapPassword": "secret"}
    api = payloads.cluster(
        config={
            "createUser": "false",
            "sshPort": "22",
            "dynamicPlacementMode": "on",
            "apiPassword": cluster_module.MASKED,
            "storage": {"target": "iqn-1", "chapPassword": cluster_module.MASKED, "chapPasswordHash": "60303a"},
        }
    )
    current = current_of(api)
    params = {"config": {"createUser": False, "sshPort": 22, "dynamicPlacementMode": True, "apiPassword": "secret", "storage": storage}}

    assert cluster_module.plan_update(params, api, current).empty
    assert cluster_module.plan_update(params, api, current, resend_secrets=True).raw == {"apiPassword": "secret", "storage": storage}
    assert cluster_module.plan_update({"config": {"apiPassword": None}}, api, current).raw == {"apiPassword": ""}

    cleared_storage = dict(storage, chapPassword="")
    assert cluster_module.plan_update({"config": {"storage": cleared_storage}}, api, current).raw == {"storage": cleared_storage}

    cleared = payloads.cluster(
        config={"apiPassword": None, "apiPasswordHash": None, "storage": {"target": "iqn-1", "chapPassword": None, "chapPasswordHash": None}}
    )
    assert cluster_module.plan_update({"config": {"apiPassword": "", "storage": cleared_storage}}, cleared, current_of(cleared)).empty

    unreported = payloads.cluster(config={})
    assert cluster_module.plan_update({"config": {"createUser": True}}, unreported, current_of(unreported)).empty

    plan = cluster_module.plan_update({"config": {"cpuModel": "host-passthrough", "proxy": None}}, api, current)
    assert plan.raw == {"cpuModel": "host-passthrough", "proxy": ""}


def test_custom_options_and_template_parameters_are_merged_key_by_key():
    """An update merges the maps under customOptions and templateParameter
    key by key and replaces any other value whole
    (ComputeClusterService.bindServerGroup): in those two, as at the top of
    the configuration, only the keys the task gives are compared, and the
    prediction keeps the others."""
    reported = {"a": "1", "b": "2"}
    api = payloads.cluster(config={"customOptions": reported, "templateParameter": reported, "other": reported})
    current = cluster_module.cluster_from_api(api, "kubernetes-cluster", {}, manages_config=True)

    assert cluster_module.plan_update({"config": {"customOptions": {"a": 1}, "templateParameter": {"b": "2"}}}, api, current).empty
    assert cluster_module.plan_update({"config": {"other": {"a": "1"}}}, api, current).raw == {"other": {"a": "1"}}

    plan = cluster_module.plan_update({"config": {"customOptions": {"a": "3", "c": "4"}}}, api, current)
    predicted = cluster_module.cluster_result(cluster_module.predicted_update(current, plan, manages_config=True))

    assert plan.raw == {"customOptions": {"a": "3", "c": "4"}}
    assert predicted["config"]["customOptions"] == {"a": "3", "b": "2", "c": "4"}

    secret = cluster_module.plan_update({"config": {"customOptions": {"apiPassword": "s"}}}, api, current)
    before = cluster_module.cluster_result(current)
    after = cluster_module.cluster_result(cluster_module.predicted_update(current, secret, manages_config=True))
    diff = cluster_module.update_diff(before, after, secret, api["config"])

    assert after["config"]["customOptions"] == reported
    assert diff["after"]["config"]["customOptions"] == dict(reported, apiPassword="<updated>")


def test_the_configuration_of_a_cluster_other_than_hvm_is_reported():
    """The provider's import reports an HVM cluster's configuration through
    config_hvm and any other's as the free-form config: so does every read
    here, where the task does not manage it."""
    api = payloads.cluster(config={"cpuModel": "host-model", "apiPassword": cluster_module.MASKED, "apiPasswordHash": "9f86d0"})

    assert cluster_module.cluster_from_api(api, "kubernetes-cluster", {}, manages_config=False).config == {"cpuModel": "host-model"}
    assert cluster_module.cluster_from_api(api, None, {}, manages_config=False).config == {"cpuModel": "host-model"}
    assert cluster_module.cluster_from_api(api, cluster_module.HVM_TYPE_CODE, {}, manages_config=False).config is None


def test_a_secret_is_never_shown():
    """What Morpheus reports for a secret, at any depth -- masked when set,
    null when cleared, beside a digest -- is what check mode predicts, so the
    result never echoes one; the diff marks the secret an update sends
    instead. Every text in config under a secret-looking key, at any depth,
    is kept out of the logs (config is a raw argument, which no_log never
    reaches)."""
    api = payloads.cluster(
        config={
            "apiPassword": cluster_module.MASKED,
            "apiPasswordHash": "9f86d0",
            "storage": {"target": "iqn-1", "chapPassword": cluster_module.MASKED, "chapPasswordHash": "60303a"},
        }
    )
    current = cluster_module.cluster_from_api(api, cluster_module.HVM_TYPE_CODE, {}, manages_config=True)
    before = cluster_module.cluster_result(current)
    shown = {"storage": {"target": "iqn-1"}}

    assert before["config"] == shown

    cases = (
        # (sent, predicted config, diff before, diff after)
        (
            {"apiPassword": "new-secret"},
            shown,
            dict(shown, apiPassword="<unknown>"),
            dict(shown, apiPassword="<updated>"),
        ),
        (
            {"apiPassword": ""},
            dict(shown, apiPassword=None),
            dict(shown, apiPassword="<unknown>"),
            dict(shown, apiPassword=None),
        ),
        (
            {"storage": {"target": "iqn-2", "chapPassword": "new-chap"}},
            {"storage": {"target": "iqn-2"}},
            {"storage": {"target": "iqn-1", "chapPassword": "<unknown>"}},
            {"storage": {"target": "iqn-2", "chapPassword": "<updated>"}},
        ),
    )

    for sent, predicted_config, diff_before, diff_after in cases:
        plan = cluster_module.plan_update({"config": sent}, api, current, resend_secrets=True)
        predicted = cluster_module.cluster_result(cluster_module.predicted_update(current, plan, manages_config=True))
        diff = cluster_module.update_diff(before, predicted, plan, api["config"])

        assert predicted["config"] == predicted_config
        assert diff["before"]["config"] == diff_before
        assert diff["after"]["config"] == diff_after
        assert before["config"] == shown

    config = {
        "cpuModel": "host-model",
        "apiPassword": "a",
        "storage": {"chapPassword": "b", "target": "iqn-1"},
        "nodes": [{"sshKey": "c", "name": "node-1"}],
        "passwords": ["d"],
        "kubeToken": {"value": "e"},
    }
    assert cluster_module.secret_texts(config) == ["a", "b", "c", "d", "e"]


# -- request bodies -------------------------------------------------------------------


def test_create_body_follows_the_provider():
    """The provider's Create/buildCreateClusterServer and mappings.go: the type
    from the block, references as {"id": ...}, the management interface as
    the server network's name, a volume id of -1 with the datastore id as
    text (an automatic selection in its place), on/off for dynamic placement.
    Labels go out only when there are some. Beyond the provider: the vcpu
    placement, as the server's cpuPlacementMode too."""
    params = {
        "name": "c1",
        "cloud_id": 1,
        "group_id": 2,
        "layout_id": 449,
        "workflow_id": 7,
        "labels": [],
        "config_hvm": dict(HVM_BLOCK, dynamic_placement=False, vcpu_placement_mode="auto", dns1="8.8.8.8"),
        "server": {
            "service_plan_id": 3,
            "ssh_key_pair_id": 4,
            "ssh_username": "hvm",
            "management_net_interface": "eth0",
            "visibility": "private",
            "ssh_hosts": [{"name": "h1", "ip": "10.0.0.1"}],
            "network_interfaces": [{"network_id": 9, "ip_mode": ""}],
            "volumes": [
                {"name": "root", "root_volume": True, "size": 20, "datastore_id": 12, "datastore_auto_selection": None},
                {"name": "data", "root_volume": False, "datastore_id": None, "datastore_auto_selection": "autoCluster", "size_id": "s1"},
            ],
        },
    }
    type_code, config = cluster_module.HVM_TYPE_CODE, cluster_module.hvm_create_config(params["config_hvm"])

    assert cluster_module.create_payload(params, type_code, config) == {
        "cluster": {
            "name": "c1",
            "type": "mvm-cluster",
            "cloud": {"id": 1},
            "group": {"id": 2},
            "layout": {"id": 449},
            "taskSetId": 7,
            "server": {
                "sshUsername": "hvm",
                "visibility": "private",
                "plan": {"id": 3},
                "sshKeyPair": {"id": 4},
                "network": {"name": "eth0"},
                "networkInterfaces": [{"network": {"id": 9}, "ipMode": ""}],
                "sshHosts": [{"ip": "10.0.0.1", "name": "h1"}],
                "volumes": [
                    {"id": -1, "datastoreId": "12", "name": "root", "rootVolume": True, "size": 20},
                    {"id": -1, "datastoreId": "autoCluster", "name": "data", "rootVolume": False, "sizeId": "s1"},
                ],
                "cpuPlacementMode": "auto",
                "config": {
                    "cpuArch": "x86_64",
                    "cpuModel": "host-model",
                    "powerPolicy": "balanced",
                    "dynamicPlacementMode": "off",
                    "vcpuPlacementMode": "auto",
                    "dns1": "8.8.8.8",
                    "createUser": False,
                },
            },
        }
    }


def test_create_sends_the_interfaces_the_host_build_needs():
    """The compute and overlay interfaces go out in the server's configuration,
    from which Morpheus builds the hosts' network (build-ovs.py -c and -o).
    Morpheus 9.0.1 passes an unset compute interface as one named "null",
    which fails every host's build (the module's notes): the interfaces a
    task names must reach it as named, the management interface included."""
    block = dict(HVM_BLOCK, compute_interface_name="eth0", overlay_interface_name="eth0")

    config = cluster_module.hvm_create_config(block)

    assert config["computeInterfaceName"] == "eth0"
    assert config["overlayInterfaceName"] == "eth0"


def test_create_sends_the_vcpu_placement_where_morpheus_applies_it():
    """Morpheus applies the layouts' "vCPU Placement" option from the create
    request's server map (fieldContext domain) and only stores the
    configuration key: a placement goes out as both, from config_hvm and the
    free-form config alike, and an empty one as neither."""
    for config in (
        cluster_module.hvm_create_config(dict(HVM_BLOCK, vcpu_placement_mode="auto")),
        cluster_module.raw_config({"vcpuPlacementMode": "auto"}),
    ):
        server = cluster_module.server_payload({}, config)

        assert server["cpuPlacementMode"] == "auto"
        assert server["config"]["vcpuPlacementMode"] == "auto"

    for config in (cluster_module.hvm_create_config(HVM_BLOCK), cluster_module.raw_config({"vcpuPlacementMode": None})):
        assert "cpuPlacementMode" not in cluster_module.server_payload({}, config)


REFUSED_PLACEMENT = {"cpuPlacementMode": "Update for field not allowed or unrecognized"}


def test_placement_refusal_is_a_400_naming_cpu_placement_mode():
    """ClustersController.update refuses a key it does not update with a 400
    naming it; Morpheus 9.0.1 does not update cpuPlacementMode. The option is
    named as the task gave it, the free-form key winning as update_payload()
    sends it. Any other failure, or a plan without a placement, is no such
    refusal."""
    refused = MorpheusApiError("Failed to update cluster", status_code=400, errors=REFUSED_PLACEMENT)
    typed = cluster_module.UpdatePlan(fields={}, hvm={"vcpu_placement_mode": "auto"}, raw={}, refusals=[])
    both = cluster_module.UpdatePlan(fields={}, hvm={"vcpu_placement_mode": "auto"}, raw={"vcpuPlacementMode": "unmanaged"}, refusals=[])

    assert "to change config_hvm.vcpu_placement_mode from 'unmanaged' to 'auto' (" in str(cluster_module.placement_refusal(typed, refused, "unmanaged"))
    assert "to change the vcpuPlacementMode key of config from 'auto' to 'unmanaged' (" in str(cluster_module.placement_refusal(both, refused, "auto"))

    unset = str(cluster_module.placement_refusal(typed, refused, None))
    assert "from no placement to 'auto' (" in unset
    assert unset.endswith("Nothing was changed; leave config_hvm.vcpu_placement_mode out to apply the rest")

    unique = MorpheusApiError("Failed to update cluster", status_code=400, errors={"name": "Cluster name must be unique"})
    denied = MorpheusApiError("Forbidden", status_code=403, errors=REFUSED_PLACEMENT)
    renamed = cluster_module.UpdatePlan(fields={"name": "n"}, hvm={}, raw={}, refusals=[])

    assert cluster_module.placement_refusal(typed, unique, "unmanaged") is None
    assert cluster_module.placement_refusal(typed, denied, "unmanaged") is None
    assert cluster_module.placement_refusal(renamed, refused, "unmanaged") is None


def test_a_refused_vcpu_placement_change_fails_with_nothing_changed(sdk, run_module, request_json):
    """An appliance that reports the cluster's cpuPlacementMode but refuses
    to update it -- as 9.0.1 refuses it, and with it the whole update, before
    it changes anything -- fails the module saying so, with the cluster's
    placement and the cluster as it is, rather than as a bare API failure,
    and nothing more is sent."""
    sdk.clusters.list_cluster_types.return_value = payloads.models.ListClusterTypesResponse.model_validate(
        {"clusterTypes": [{"id": 4, "code": "mvm-cluster", "name": "HVM"}]}
    )
    response = httpx.Response(
        400,
        json={"success": False, "msg": "Failed to update cluster", "errors": REFUSED_PLACEMENT},
        request=httpx.Request("PUT", payloads.BASE_URL + "/api/clusters/5"),
    )
    request_json.responses = [{"cluster": payloads.cluster()}, sdk_errors.SDKError("Bad Request", response)]

    result = run_module(cluster_module.main, {"id": 5, "name": "renamed", "config_hvm": dict(HVM_BLOCK, vcpu_placement_mode="auto")})

    assert result.get("failed") is True
    assert result["msg"] == (
        "updating cluster 'hvm-cluster': Morpheus refused to change config_hvm.vcpu_placement_mode from 'unmanaged' "
        "to 'auto' (cpuPlacementMode: Update for field not allowed or unrecognized): this appliance sets a cluster's "
        "vCPU placement only when it creates the cluster. Nothing was changed; leave config_hvm.vcpu_placement_mode "
        "at 'unmanaged' to apply the rest"
    )
    assert result["status_code"] == 400
    assert result["errors"] == REFUSED_PLACEMENT
    assert result["cluster"]["name"] == "hvm-cluster"
    assert [call[:2] for call in request_json.calls] == [("GET", "/api/clusters/5"), ("PUT", "/api/clusters/5")]
    assert request_json.calls[1][2] == {
        "cluster": {"name": "renamed", "cpuPlacementMode": "auto", "config": {"vcpuPlacementMode": "auto"}}
    }


def test_labels_are_cleared_through_label_array():
    """ClustersController.update renames a non-empty labels list to
    labelArray, the key it binds, and refuses an empty one as an unrecognised
    field: the clear is an empty labelArray, as the provider sends it."""
    clear = cluster_module.UpdatePlan(fields={"labels": [], "description": None}, hvm={}, raw={}, refusals=[])
    assert cluster_module.update_payload(clear) == {"cluster": {"description": "", "labelArray": []}}

    replace = cluster_module.UpdatePlan(fields={"labels": ["a"]}, hvm={}, raw={}, refusals=[])
    assert cluster_module.update_payload(replace) == {"cluster": {"labels": ["a"]}}


# -- the clean-up after a failed create ------------------------------------------------


# A host build that failed, as GET /api/clusters/{id}/history reports it: the
# reason is the failed step's error alone (the cluster's status message is
# empty), and a step that completed carries its script's stderr as an error too.
FAILED_BUILD_HISTORY = {
    "processes": [
        {
            "status": "failed",
            "displayName": "h1",
            "events": [
                {
                    "status": "complete",
                    "displayName": "h1",
                    "description": "HVM Host Packages",
                    "error": "Running kernel seems to be up-to-date.\nRestarting services...",
                },
                {
                    "status": "failed",
                    "displayName": "h1",
                    "description": "HVM Host Check",
                    "error": "Checking...\nVirtualization is not enabled on this host\n",
                },
                {"status": "pending", "displayName": "h1", "description": "Cluster Finalize", "error": ""},
            ],
        }
    ]
}


@pytest.mark.parametrize(
    "cluster, history, reason, steps",
    [
        pytest.param(
            {"status": "failed", "servers": [{"id": 9, "name": "h1"}]},
            FAILED_BUILD_HISTORY,
            "failed to provision: status 'failed' (no status message); its history: h1: HVM Host Check: Virtualization is not enabled on this host",
            ["h1: HVM Host Check: Virtualization is not enabled on this host"],
            id="failed",
        ),
        pytest.param(
            {"status": "ok", "servers": []},
            {"processes": []},
            "was provisioned with 0 of the 1 hosts in server.ssh_hosts: Morpheus leaves out a host it cannot add, "
            "such as one whose IP address another server in the cloud already has",
            None,
            id="no-hosts",
        ),
    ],
)
def test_a_cluster_that_fails_to_provision_is_deleted(sdk, run_module, request_json, cluster, history, reason, steps):
    """Provisioning that fails deletes the cluster (forcibly, as it may still
    be provisioning) and waits for it to go, so that a retry starts from
    scratch -- the provider taints it for the next apply to replace. So does
    a cluster Morpheus reports ok without the hosts it was given: it leaves
    out a host it cannot add, such as one whose IP another server in the
    cloud has, and marks a cluster left with none ok. The failure names the
    failed steps of the cluster's history -- the only place Morpheus says
    why -- read before the delete removes it. A live run cannot make
    provisioning fail on demand."""
    sdk.clusters.list_clusters.return_value = payloads.list_clusters()
    sdk.clusters.delete_cluster.return_value = payloads.delete_cluster()
    request_json.responses = [
        {"success": True, "cluster": {"id": 5}},
        {"cluster": payloads.cluster(**cluster)},
        history,
        not_found("/api/clusters/5"),
    ]

    result = run_module(
        cluster_module.main,
        {
            "name": "c1",
            "cloud_id": 1,
            "group_id": 2,
            "layout_id": 449,
            "config_hvm": HVM_BLOCK,
            "server": {"ssh_hosts": [{"name": "h1", "ip": "10.0.0.1"}]},
        },
    )

    assert result.get("failed") is True
    assert result["msg"] == "creating cluster 'c1': cluster 5 %s; the cluster was deleted" % reason
    assert result["cluster"] == {"id": 5}
    assert result.get("failed_steps") == steps
    assert [call[:2] for call in request_json.calls] == [
        ("POST", "/api/clusters"),
        ("GET", "/api/clusters/5"),
        ("GET", "/api/clusters/5/history"),
        ("GET", "/api/clusters/5"),
    ]
    # The page size goes as a query, which request_json() keeps; written into
    # the path, httpx 0.28 would drop it.
    assert request_json.calls[2][3] == {"max": cluster_module.HISTORY_PAGE}
    sdk.clusters.delete_cluster.assert_called_once_with(cluster_id=5, force="on", release_floating_ips="off", release_ei_ps="off")


@pytest.mark.parametrize(
    "cluster, history, reason",
    [
        pytest.param(
            {"status": "failed", "servers": [{"id": 9, "name": "h1"}]},
            FAILED_BUILD_HISTORY,
            "failed to provision: status 'failed' (no status message); its history: h1: HVM Host Check: Virtualization is not enabled on this host",
            id="failed",
        ),
        pytest.param(
            {"status": "ok", "servers": []},
            {"processes": []},
            "was provisioned with 0 of the 1 hosts in server.ssh_hosts: Morpheus leaves out a host it cannot add, "
            "such as one whose IP address another server in the cloud already has",
            id="no-hosts",
        ),
    ],
)
def test_an_existing_cluster_that_fails_to_provision_is_left_as_it_is(sdk, run_module, request_json, cluster, history, reason):
    """An existing cluster Morpheus is still provisioning -- one an
    interrupted run left behind -- is waited for as a create is and judged
    the same way: provisioning that fails, or ends without a host for each
    of server.ssh_hosts, fails the task, explained from the history. The
    cluster is left as it is, though: this run did not create it. A live run
    cannot bring this about on demand."""
    provisioning = payloads.cluster(name="c1", status="provisioning")
    sdk.clusters.list_clusters.return_value = payloads.list_clusters(provisioning)
    request_json.responses = [{"cluster": provisioning}, {"cluster": payloads.cluster(name="c1", **cluster)}, history]

    result = run_module(cluster_module.main, {"name": "c1", "server": {"ssh_hosts": [{"name": "h1", "ip": "10.0.0.1"}]}})

    assert result.get("failed") is True
    assert result["msg"] == "cluster 'c1' %s" % reason
    assert [call[:2] for call in request_json.calls] == [("GET", "/api/clusters/5"), ("GET", "/api/clusters/5"), ("GET", "/api/clusters/5/history")]
    sdk.clusters.delete_cluster.assert_not_called()


# A create of the HVM example on one host.
CREATE_ARGS = {
    "name": "c1",
    "cloud_id": 1,
    "group_id": 2,
    "layout_id": 449,
    "config_hvm": HVM_BLOCK,
    "server": {"ssh_hosts": [{"name": "h1", "ip": "10.0.0.1"}]},
}


def test_a_create_still_provisioning_at_the_deadline_is_left_to_finish(sdk, run_module, request_json, monkeypatch: pytest.MonkeyPatch):
    """A create that runs out of wait_timeout may yet finish: the cluster is
    left, and the task fails saying that a run again keeps waiting -- as it
    does for any cluster still provisioning. Only a failed build, or one
    without its hosts, is deleted."""
    clock = {"now": 0.0}
    monkeypatch.setattr(morpheus_utils.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(morpheus_utils.time, "sleep", lambda seconds: clock.update(now=clock["now"] + seconds))
    sdk.clusters.list_clusters.return_value = payloads.list_clusters()
    provisioning = {"cluster": payloads.cluster(name="c1", status="provisioning")}
    request_json.responses = [{"success": True, "cluster": {"id": 5}}, provisioning, provisioning, provisioning]

    result = run_module(cluster_module.main, dict(CREATE_ARGS, wait_timeout=10))

    assert result.get("failed") is True
    assert result["msg"] == (
        "creating cluster 'c1': cluster 5 did not finish provisioning within 10 seconds (status 'provisioning'); "
        "it is left to finish: run the task again to keep waiting for it"
    )
    assert result["cluster"] == {"id": 5}
    assert [call[:2] for call in request_json.calls] == [("POST", "/api/clusters")] + [("GET", "/api/clusters/5")] * 3
    sdk.clusters.delete_cluster.assert_not_called()


def test_an_existing_cluster_still_provisioning_at_the_deadline_is_left_to_finish(
    sdk, run_module, request_json, monkeypatch: pytest.MonkeyPatch
):
    """The run after a create that ran out of time finds the cluster still
    provisioning and waits again; should that wait run out too, the task
    fails saying the same, that a run again keeps waiting. Nothing is
    deleted: the module never deletes a cluster it did not create."""
    clock = {"now": 0.0}
    monkeypatch.setattr(morpheus_utils.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(morpheus_utils.time, "sleep", lambda seconds: clock.update(now=clock["now"] + seconds))
    provisioning = payloads.cluster(name="c1", status="provisioning")
    sdk.clusters.list_clusters.return_value = payloads.list_clusters(provisioning)
    sdk.clusters.list_cluster_types.return_value = HVM_TYPES
    request_json.responses = [{"cluster": provisioning}] * 4 + [{"processes": []}]

    result = run_module(cluster_module.main, dict(CREATE_ARGS, wait_timeout=10))

    assert result.get("failed") is True
    assert result["msg"] == (
        "cluster 'c1' did not finish provisioning within 10 seconds (status 'provisioning'); "
        "it is left to finish: run the task again to keep waiting for it"
    )
    assert result["cluster"] == {"id": 5}
    assert [call[:2] for call in request_json.calls] == [("GET", "/api/clusters/5")] * 4 + [("GET", "/api/clusters/5/history")]
    sdk.clusters.delete_cluster.assert_not_called()


REMOVING = payloads.cluster(name="c1", status="deprovisioning")

HVM_TYPES = payloads.models.ListClusterTypesResponse.model_validate({"clusterTypes": [{"id": 4, "code": "mvm-cluster", "name": "HVM"}]})


def test_a_cluster_being_removed_is_waited_for_and_created_again(sdk, run_module, request_json):
    """state=present that finds the cluster of its name being removed waits
    for it to go, as state=absent does, then creates the cluster the task
    describes -- rather than fail and leave the create to a later run, which
    would race the removal."""
    sdk.clusters.list_clusters.return_value = payloads.list_clusters(REMOVING)
    sdk.clusters.list_cluster_types.return_value = HVM_TYPES
    request_json.responses = [
        {"cluster": REMOVING},
        not_found("/api/clusters/5"),
        {"success": True, "cluster": {"id": 6}},
        {"cluster": payloads.cluster(id=6, name="c1", servers=[{"id": 9, "name": "h1"}])},
    ]

    result = run_module(cluster_module.main, CREATE_ARGS)

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert result["cluster"]["id"] == 6
    assert [call[:2] for call in request_json.calls] == [
        ("GET", "/api/clusters/5"),
        ("GET", "/api/clusters/5"),
        ("POST", "/api/clusters"),
        ("GET", "/api/clusters/6"),
    ]
    sdk.clusters.delete_cluster.assert_not_called()


@pytest.mark.parametrize(
    "args, said",
    [
        pytest.param(dict(CREATE_ARGS, id=5), "; a cluster cannot be created again by id: omit id to create a new one once it is gone", id="by-id"),
        pytest.param({"name": "c1"}, "; run the task again once it is gone", id="a-lookup"),
    ],
)
def test_a_cluster_being_removed_that_the_task_cannot_create_again_fails_at_once(sdk, run_module, request_json, args, said):
    """By id there is no cluster to create again, and a task without a
    configuration describes none: the task fails at once, waiting for
    nothing."""
    sdk.clusters.list_clusters.return_value = payloads.list_clusters(REMOVING)
    sdk.clusters.list_cluster_types.return_value = HVM_TYPES
    request_json.responses = [{"cluster": REMOVING}]

    result = run_module(cluster_module.main, args)

    assert result.get("failed") is True
    assert result["msg"] == "cluster 'c1' is being removed (status 'deprovisioning')" + said
    assert [call[:2] for call in request_json.calls] == [("GET", "/api/clusters/5")]


def test_check_mode_predicts_the_create_after_a_removal_without_waiting(sdk, run_module, request_json):
    sdk.clusters.list_clusters.return_value = payloads.list_clusters(REMOVING)
    sdk.clusters.list_cluster_types.return_value = HVM_TYPES
    request_json.responses = [{"cluster": REMOVING}]

    result = run_module(cluster_module.main, CREATE_ARGS, check_mode=True)

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert result["cluster"]["name"] == "c1" and result["cluster"]["id"] is None
    assert result["diff"]["before"] is None
    assert [call[:2] for call in request_json.calls] == [("GET", "/api/clusters/5")]


def test_a_transient_failure_does_not_end_the_wait(sdk, run_module, request_json, monkeypatch: pytest.MonkeyPatch):
    """The wait for a new cluster can run for most of an hour: a read the
    appliance answers with a 5xx, or not at all, is tried again rather than
    ending the module -- which would leave the cluster behind, not cleaned
    up. A live run cannot bring this about on demand."""
    monkeypatch.setattr(morpheus_utils.time, "sleep", lambda seconds: None)
    sdk.clusters.list_clusters.return_value = payloads.list_clusters()
    request_json.responses = [
        {"success": True, "cluster": {"id": 5}},
        http_error(503, "/api/clusters/5"),
        httpx.ConnectError("connection refused", request=httpx.Request("GET", payloads.BASE_URL + "/api/clusters/5")),
        {"cluster": payloads.cluster(name="c1", servers=[{"id": 9, "name": "h1"}])},
    ]

    result = run_module(cluster_module.main, CREATE_ARGS)

    assert result.get("failed") is not True, result.get("msg")
    assert result["changed"] is True
    assert result["cluster"]["id"] == 5
    assert [call[:2] for call in request_json.calls] == [("POST", "/api/clusters")] + [("GET", "/api/clusters/5")] * 3
    sdk.clusters.delete_cluster.assert_not_called()


@pytest.mark.parametrize(
    "answer, said",
    [
        pytest.param(http_error(403, "/api/clusters/5"), "the appliance says 403", id="403"),
        pytest.param({"success": True}, "the API returned no cluster object", id="no-cluster-object"),
    ],
)
def test_a_lasting_read_failure_while_provisioning_is_a_failed_create(sdk, run_module, request_json, answer, said):
    """Any other failed read while waiting -- an API failure that would only
    repeat, or an answer without the cluster -- fails the create as a
    provisioning failure does: the cluster is deleted (one that cannot be
    read is not taken for gone) rather than left behind with the module
    ended."""
    sdk.clusters.list_clusters.return_value = payloads.list_clusters()
    sdk.clusters.delete_cluster.return_value = payloads.delete_cluster()
    request_json.responses = [
        {"success": True, "cluster": {"id": 5}},
        answer,
        answer,
        http_error(403, "/api/clusters/5/history"),
        not_found("/api/clusters/5"),
    ]

    result = run_module(cluster_module.main, CREATE_ARGS)

    assert result.get("failed") is True
    assert result["msg"].startswith("creating cluster 'c1': cluster 5 could not be read while it was provisioning (")
    assert said in result["msg"]
    assert result["msg"].endswith("; the cluster was deleted")
    sdk.clusters.delete_cluster.assert_called_once_with(cluster_id=5, force="on", release_floating_ips="off", release_ei_ps="off")


class TestSDKContract:
    """The SDK behaviour the module codes around: the cluster models it
    bypasses drop what the module needs, and the delete operation sends its
    specification's defaults."""

    def test_typed_get_model_keeps_the_configuration_map(self):
        """The cluster is still read as JSON (request_json) from when
        GetClusterConfig declared no keys and the typed GET lost the whole
        configuration map. The specification now declares the configuration a
        free-form map and the regenerated model keeps every key, so the typed
        read is available to the module; this pins that it stays so."""
        response = models.GetClusterResponse.model_validate({"cluster": payloads.cluster()})

        assert response.cluster is not None and response.cluster.config is not None
        assert dict(response.cluster.config) == payloads.cluster()["config"]

    def test_typed_create_model_rejects_and_drops_what_the_api_takes(self):
        """Why the create body is sent through request_json(): the request
        model requires a server name and plan the API does not (the
        provider's write-only test creates a cluster without a name), and
        decodes the server configuration as one of its typed variants,
        dropping the keys that variant does not declare."""
        cluster = {"name": "c1", "type": "mvm-cluster", "cloud": {"id": 1}, "group": {"id": 2}, "layout": {"id": 449}}

        with pytest.raises(pydantic.ValidationError):
            models.AddClusterRequest.model_validate({"cluster": dict(cluster, server={"config": {"cpuArch": "x86_64"}})})

        server = {"name": "h", "plan": {"id": 3}, "config": {"cpuArch": "x86_64", "someFutureKey": "value"}}
        request = models.AddClusterRequest.model_validate({"cluster": dict(cluster, server=server)})
        sent = json.loads(request.model_dump_json(by_alias=True, exclude_none=True))

        assert sent["cluster"]["server"]["config"] == {"cpuArch": "x86_64"}

    def test_typed_update_model_drops_label_array(self):
        """Why the update body is sent through request_json(): the request
        model has no labelArray, the only key that clears the labels, and
        drops it without a word."""
        request = models.UpdateClusterClusterRequest.model_validate({"labelArray": []})

        assert json.loads(request.model_dump_json(by_alias=True, exclude_none=True)) == {}

    def test_delete_sends_force_and_keeps_floating_ips(self):
        """The delete goes out with force on and the floating-IP release off,
        as the provider's (force alone; the appliance defaults the others),
        whatever defaults the specification gives the options the module
        does not set."""
        sent: List[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json={"success": True})

        # Both clients over the mock transport, as test_httptrace.py builds its
        # SDK: one left to build its own async client sets up TLS, which
        # aborts the forked process ansible-test runs each test in on macOS.
        transport = httpx.MockTransport(handler)
        client = openapi.SDK(
            server_url=payloads.BASE_URL,
            bearer_auth=payloads.TOKEN,
            client=httpx.Client(transport=transport),
            async_client=httpx.AsyncClient(transport=transport),
        )
        options = cluster_module.DELETE_OPTIONS
        client.clusters.delete_cluster(
            cluster_id=5,
            force=options["force"],
            release_floating_ips=options["release_floating_ips"],
            release_ei_ps=options["release_ei_ps"],
        )

        query = {key: values[0] for key, values in parse_qs(urlsplit(str(sent[0].url)).query).items()}

        assert sent[0].method == "DELETE"
        assert query["force"] == "on"
        assert query["releaseFloatingIps"] == "off"
        assert query["releaseEIPs"] == "off"
        # The rest equal what the appliance assumes when they are absent.
        assert (query["removeInstances"], query["removeResources"], query["preserveVolumes"]) == ("off", "on", "off")
