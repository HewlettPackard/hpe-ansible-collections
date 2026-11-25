# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written instance module.

The module's behaviour (lookup, create, update, delete and their waits,
"already in sync", check/diff mode, error handling) is deliberately not
unit-tested against a simulated Morpheus: that only proves the module against
its own model of the appliance. That coverage belongs to the integration
target, tests/integration/targets/instance, run against a live appliance
(HVM only). See CONTRIBUTING.md, "Testing" > "Unit tests are limited" (its
"Prohibited" item rules out simulating normal module behaviour).

The server force-delete fallback of the delete, and the clean-up of a server
left behind after a normal delete, run only when Morpheus refuses or fails
an instance delete, which a live test cannot bring about. They are not
normal behaviour and integration cannot reach them, so
test_instance_delete.py simulates them: the order of the checks and the
deletes, a shared server stopping the fallback before any server is touched,
and a partial failure part-way. Their guards are also pinned below
(delete_refused, server_not_dedicated, the request flags).

What is here: the module against its generated schema (RETURN, the
classification of every argument, the wire mapping of every sub-option), and
one pin per API quirk or decision the module codes around, over the pure
functions in module_utils/morpheus_instance.py and a canned
GET /api/instances/{id} payload (``payloads.instance()``).

Not here, deliberately: the module keeps no state and has no plan, so there
is nothing to test about plan modifiers, recorded clears or a plan/state
gate -- an update makes a call only when plan_update() plans one. The
wait-for-IP backoff mechanics are not pinned either; the readiness rule itself
is (ip_ready).
"""

from __future__ import annotations

from typing import Any, Dict, List
from unittest import mock

import pytest
import yaml
from ansible.module_utils import basic
from ansible.module_utils.testing import patch_module_args

from ansible_collections.hpe.morpheus.plugins.doc_fragments import instance_gen as instance_doc_fragment
from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_instance as mi
from ansible_collections.hpe.morpheus.plugins.module_utils import version_check
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import instance_gen
from ansible_collections.hpe.morpheus.plugins.modules import instance as instance_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

SPEC: Dict[str, Any] = instance_gen.ARGUMENT_SPEC
NIC_OPTIONS = SPEC["network_interfaces"]["options"]


def nic(**kwargs: Any) -> Dict[str, Any]:
    base: Dict[str, Any] = {name: None for name in NIC_OPTIONS}
    base["ip_mode"] = ""
    base.update(kwargs)
    return base


# -- schema consistency -----------------------------------------------------------


def test_return_doc_matches_generated_schema():
    assert instance_module.RETURN.strip() == instance_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated root option is classified exactly once; a regenerated
    schema with a new attribute fails here until a human decides how the
    module manages it."""
    options = set(SPEC)
    buckets = {
        "PUT_FIELDS": set(mi.PUT_FIELDS),
        "RESIZE_FIELDS": set(mi.RESIZE_FIELDS),
        "EVAR_FIELDS": set(mi.EVAR_FIELDS),
        "NOT_UPDATABLE": set(mi.NOT_UPDATABLE),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    assert set(mi.PROVISION_TIME_FIELDS) <= set(mi.NOT_UPDATABLE)
    assert set(mi.PROVISION_TIME_BLOCKS) == set(mi.VARIANTS)
    assert set(mi.PROVISION_TIME_BLOCKS) <= set(mi.NOT_UPDATABLE)
    assert set(mi.UNREADABLE_CREATE_ONLY) <= set(mi.NOT_UPDATABLE)


def immutable_in_docs() -> List[str]:
    """Every option and sub-option (nested ones included) the generated fragment marks immutable."""
    doc = yaml.safe_load(instance_doc_fragment.ModuleDocFragment.DOCUMENTATION)
    found: List[str] = []

    def walk(options: Dict[str, Any], prefix: str) -> None:
        for name, spec in options.items():
            text = " ".join(spec.get("description") or [])
            if "Cannot be changed after the object is created" in text:
                found.append(prefix + name)
            if spec.get("suboptions"):
                walk(spec["suboptions"], prefix + name + ".")

    walk(doc["options"], "")

    return found


def test_every_immutable_option_is_refused():
    """What the docs mark immutable (config_hvm.image_id and friends are not in
    IMMUTABLE_FIELDS) and IMMUTABLE_FIELDS are all refused, never updated."""
    refused = set(mi.PROVISION_TIME_FIELDS) | set(mi.PROVISION_TIME_BLOCKS) | set(mi.UNREADABLE_CREATE_ONLY)
    paths = immutable_in_docs() + list(instance_gen.IMMUTABLE_FIELDS)

    assert "config_hvm.image_id" in paths
    for path in paths:
        assert path.split(".", maxsplit=1)[0] in refused, path


def test_masked_evar_values_never_reach_the_invocation_log():
    """AnsibleModule logs its arguments before any module code runs; the masked value must already be hidden."""
    args = {
        "api_url": payloads.BASE_URL,
        "api_token": payloads.TOKEN,
        "name": "web-01",
        "evars": [{"name": "SECRET", "value": "s3cr3t-value", "masked": True}, {"name": "PLAIN", "value": "plain-value"}],
    }
    logged: List[str] = []

    with patch_module_args(args), mock.patch.object(basic.AnsibleModule, "log", lambda self, msg, *a, **k: logged.append(msg)):
        instance_module.InstanceModule(instance_gen, supports_check_mode=True)

    text = "\n".join(logged)
    assert "plain-value" in text
    assert "s3cr3t-value" not in text


def test_every_typed_block_option_is_mapped():
    for name, variant in mi.VARIANTS.items():
        assert {f.name for f in variant.fields} == set(SPEC[name]["options"]), name
        assert len(variant.fields) == len({f.name for f in variant.fields}), name


@pytest.mark.parametrize(
    "keys, options",
    [
        (mi.VOLUME_KEYS, SPEC["volumes"]["options"]),
        (mi.NIC_KEYS, NIC_OPTIONS),
        (mi.CHILD_NIC_KEYS, NIC_OPTIONS["child_virtual_networks"]["options"]),
        (mi.PORT_KEYS, SPEC["ports"]["options"]),
        (mi.TAG_KEYS, SPEC["tags"]["options"]),
        (mi.EVAR_KEYS, SPEC["evars"]["options"]),
        (mi.SERVICE_PLAN_KEYS, SPEC["service_plan_options"]["options"]),
    ],
)
def test_every_list_element_option_is_mapped(keys, options):
    assert set(keys) == set(options)


def test_typed_blocks_match_the_provision_type_codes():
    assert {v.code for v in mi.VARIANTS.values()} == {"mvm-cluster", "vmware", "amazon", "azure", "hpe-baremetal-plugin.provision"}


# -- create request pins -------------------------------------------------------------


def test_nic_network_id_encoding_and_pool():
    assert mi.nic_payload(nic(network_id=15))["network"] == {"id": "15", "pool": {}}
    assert mi.nic_payload(nic(network_group_id=4))["network"]["id"] == "networkGroup-4"
    assert mi.nic_payload(nic(subnet_id=9))["network"]["id"] == "subnet-9"
    assert mi.nic_payload(nic(network_id=15, ip_pool=8))["network"]["pool"] == {"id": 8}


def test_nic_children_have_the_same_shape():
    sent = mi.nic_payload(nic(network_id=1, child_virtual_networks=[nic(subnet_id=2, network_type_id=3)]))
    assert sent["networkInterfaces"] == [{"network": {"id": "subnet-2", "pool": {}}, "ipMode": "", "networkInterfaceTypeId": 3}]


def base_params(**overrides: Any) -> Dict[str, Any]:
    params: Dict[str, Any] = {name: None for name in SPEC}
    params.update(name="web-01", group_id=1, layout_id=120, plan_id=210, layout_size=1, network_interfaces=[nic(network_id=15)])
    params.update(overrides)
    return params


def test_service_plan_max_memory_is_sent_in_bytes():
    body = mi.create_payload(base_params(service_plan_options={"max_memory": 4096, "max_cores": None, "cores_per_socket": 1}), {}, "ubuntu")
    assert body["servicePlanOptions"] == {"maxMemory": 4096 << 20, "coresPerSocket": 1}


def test_aws_is_ec2_is_a_string_and_security_groups_go_to_the_root():
    block = {
        "resource_pool_id": "pool-1",
        "no_agent": True,
        "is_ec2": True,
        "public_ip_type": "subnet",
        "security_groups": [{"id": "sg-1"}],
        "create_user": False,
    }
    body = mi.create_payload(base_params(config_aws=block), {"resource_pool_id": "pool-1"}, "ubuntu")

    assert body["config"]["isEC2"] == "true"
    assert body["config"]["kmsKeyId"] == ""  # always sent, "" when unset
    assert "securityGroups" not in body["config"]
    assert body["securityGroups"] == [{"id": "sg-1"}]


def test_bmaas_selected_hosts_are_value_objects():
    block = {"image_id": 5, "resource_pool_id": "pool-1", "selected_hosts": [7, 8], "create_user": False, "no_agent": True, "enforce_raid_boot_volume": True}
    config = mi.create_payload(base_params(config_bmaas=block), {}, "bm")["config"]
    assert config["selectedHosts"] == [{"value": 7}, {"value": 8}]


def test_hvm_affinity_group_sends_both_keys_vmware_one():
    hvm = mi.create_payload(base_params(config_hvm={"resource_pool_id": "pool-1", "affinity_group_id": 4}), {}, "x")["config"]
    vmware = mi.create_payload(base_params(config_vmware={"resource_pool_id": "pool-1", "affinity_group_id": 4}), {}, "x")["config"]

    assert hvm["affinityGroup"] == hvm["affinityGroupId"] == 4
    assert vmware["affinityGroup"] == 4 and "affinityGroupId" not in vmware
    assert vmware["vmwareFolderId"] == ""


def test_create_user_is_sent_only_when_the_task_gave_it():
    block = {"resource_pool_id": "pool-1", "create_user": False, "no_agent": True, "nested_virtualization": "off"}
    omitted = mi.create_payload(base_params(config_hvm=block), {"resource_pool_id": "pool-1"}, "x")["config"]
    given = mi.create_payload(base_params(config_hvm=block), {"resource_pool_id": "pool-1", "create_user": False}, "x")["config"]

    assert "createUser" not in omitted
    assert given["createUser"] is False


def test_volume_datastore_is_a_string_auto_selection_wins_and_size_id_is_sent():
    sent = mi.volume_payload({"name": "root", "datastore_id": 30, "datastore_auto_selection": "auto", "size_id": 3})
    assert sent == {"id": -1, "name": "root", "datastoreId": "auto", "sizeId": 3}
    assert mi.volume_payload({"datastore_id": 30})["datastoreId"] == "30"


def test_evars_create_carries_name_and_value_and_options_are_recreated():
    evars = [{"name": "B", "value": "2", "export": False, "masked": None}, {"name": "A", "value": "1", "export": None, "masked": None}]
    body = mi.create_payload(base_params(evars=evars, config={"x": 1}), {}, "x")

    assert body["evars"] == [{"name": "B", "value": "2"}, {"name": "A", "value": "1"}]
    assert mi.evars_to_recreate(evars) == [{"name": "B", "value": "2", "export": False, "masked": False}]


def test_status_sets_are_disjoint():
    assert not set(mi.CREATE_TARGET_STATUSES) & set(mi.CREATE_ERROR_STATUSES)
    assert mi.status_done("stopped") == (True, False)
    assert mi.status_done("pendingRemoval") == (True, True)
    assert mi.status_done("provisioning") == (False, False)


def test_server_uuid_in_use_elsewhere_is_reported_missing():
    instance = payloads.instance()
    assert mi.missing_server_uuids(["uuid-a"], instance) == []
    assert mi.missing_server_uuids(["uuid-a", "taken"], instance) == ["taken"]


def test_ip_ready_rejects_the_placeholder():
    assert not mi.ip_ready("0.0.0.0") and not mi.ip_ready(" ") and not mi.ip_ready(None)
    assert mi.ip_ready("fe80::1")


# -- read-back pins ------------------------------------------------------------------------


def test_read_uses_the_lowest_container_and_all_servers():
    read = mi.instance_from_api(payloads.instance(), None)

    assert read["container_id"] == 901
    assert read["server_uuid"] == "uuid-a"
    assert read["compute_servers"] == [801, 802]
    assert read["connection_info"] == ["10.0.0.5"]
    assert read["labels"] == ["a", "web"]
    assert read["service_plan_options"] == {"max_memory": 4096, "max_cores": 2, "cores_per_socket": 1}
    assert (read["network_domain_id"], read["user_group"], read["layout_size"]) == (11, 12, 1)


def test_hvm_is_kvm_on_an_mvm_cluster_and_its_config_is_normalised():
    read = mi.instance_from_api(payloads.instance(), None)

    assert read["config_hvm"] == {
        "affinity_group_id": 4,
        "create_user": False,
        "image_id": 77,  # template.value, the UI typeahead form
        "kvm_host_id": None,
        "nested_virtualization": "off",  # absent
        "no_agent": True,  # "on"
        "resource_pool_id": "pool-7",
        "user_data": "#cloud-config\n",
    }
    assert "config" not in read

    plain_kvm = mi.instance_from_api(payloads.instance(cluster=None), None)
    assert plain_kvm["config"]["resourcePoolId"] == "pool-7"


def test_instance_context_name_is_sent_as_the_code_morpheus_stores():
    # Found on a live appliance: instanceContext "test" (the name of the Test
    # environment) was stored as "qa", its code, so a re-run saw a change.
    envs = [
        {"name": "Dev", "code": "dev"},
        {"name": "Test", "code": "qa"},
        {"name": "Staging", "code": "staging"},
        {"name": "Production", "code": "production"},
    ]

    assert mi.environment_code("test", envs) == "qa"
    assert mi.environment_code("Test", envs) == "qa"
    assert mi.environment_code("qa", envs) == "qa"
    assert mi.environment_code("QA", envs) == "qa"
    assert mi.environment_code("dev", envs) == "dev"
    # Unknown, or no list of environments: as given, for Morpheus to judge.
    assert mi.environment_code("lab", envs) == "lab"
    assert mi.environment_code("test", None) == "test"
    assert mi.environment_code(None, envs) is None


def test_user_data_is_read_only_when_set_and_compared_trimmed():
    # A non-empty string is read back as it is; absent, empty or not a string
    # is unset.
    assert mi.read_hvm({"userData": "#cloud-config\npackages: [jq]"})["user_data"] == "#cloud-config\npackages: [jq]"
    for cfg in ({}, {"userData": ""}, {"userData": 42}):
        assert mi.read_hvm(cfg)["user_data"] is None

    # Morpheus trims the value it stores, so surrounding whitespace is not a
    # change, while a change to the content is.
    assert not mi.same_block("config_hvm", {"user_data": "#cloud-config\n"}, {"user_data": "#cloud-config"})
    assert mi.same_block("config_hvm", {"user_data": "#cloud-config\nbootcmd: [true]"}, {"user_data": "#cloud-config"}) == [
        ("config_hvm.user_data", "#cloud-config", "#cloud-config\nbootcmd: [true]")
    ]


@pytest.mark.parametrize(
    "value, default, expected",
    [(None, True, True), ("off", True, False), ("on", False, True), (True, False, True), ("garbage", True, True), ("0", True, False)],
)
def test_bool_from_config(value, default, expected):
    assert mi.bool_from_config(value, default) is expected


def test_create_user_defaults_true_on_azure_false_elsewhere():
    assert mi.read_azure({"resourcePoolId": 3})["create_user"] is True
    assert mi.read_vmware({"resourcePoolId": 3})["create_user"] is False
    assert mi.read_azure({"resourcePoolId": 3})["resource_pool_id"] == "3"


def test_aws_read_defaults():
    read = mi.read_aws({"resourcePoolId": "pool-1", "isEC2": "true", "kmsKeyId": "", "availabilityId": "", "instanceProfile": ""})
    assert read["is_ec2"] is True
    assert read["public_ip_type"] == "subnet"
    assert read["kms_key_id"] is None and read["availability_zone_id"] is None and read["instance_profile"] is None
    assert mi.read_aws({})["is_ec2"] is False


def test_vmware_folder_blank_is_unset_and_affinity_is_affinity_group():
    read = mi.read_vmware({"vmwareFolderId": "", "affinityGroup": 6, "affinityGroupId": 9})
    assert read["vmware_folder_id"] is None and read["affinity_group_id"] == 6


@pytest.mark.parametrize(
    "cfg, expected",
    [({"imageId": 5, "template": 6}, 5), ({"template": 6}, 6), ({"template": {"value": "7"}}, 7), ({}, None)],
)
def test_image_id_then_template(cfg, expected):
    assert mi.image_id_from_config(cfg) == expected


def test_bmaas_selected_hosts_and_raid_default():
    read = mi.read_bmaas({"selectedHosts": [{"value": "3"}, 4], "imageId": "9"})
    assert read["selected_hosts"] == [3, 4] and read["image_id"] == 9 and read["enforce_raid_boot_volume"] is True
    assert mi.read_bmaas({"selectedHosts": []})["selected_hosts"] is None


def test_resource_pool_forms():
    assert mi.same_pool("pool-7", "7") and mi.same_pool("7", 7) and mi.same_pool("pool-7", "pool-7")
    assert not mi.same_pool("poolGroup-7", "7") and not mi.same_pool("poolGroup-7", "pool-7")


def test_volumes_drop_cd_external_and_raid_and_put_root_first():
    read = mi.instance_from_api(payloads.instance(), None)["volumes"]

    assert [v["name"] for v in read] == ["root", "data"]
    assert read[0]["size"] == read[0]["actual_size"] == 21
    assert read[1]["controller_mount_point"] == "55:0:1:1"

    assert mi.is_cd_volume({"category": "CD", "name": "disk"})
    assert not mi.is_cd_volume({"category": "disk", "name": "CD ROM 1"})
    assert mi.is_cd_volume({"name": "CD ROM 1"})
    assert not mi.is_external_volume({"storageServer": {"id": 1}, "datastoreId": 3})
    assert not mi.is_external_volume({"storageServer": {"id": 1}, "rootVolume": True})

    raid = [
        {"id": 1, "deviceName": "md0", "diskMode": "raid1"},
        {"id": 2, "deviceName": "md0", "diskType": "ssd"},
        {"id": 3, "deviceName": "sda", "diskType": "ssd"},
    ]
    assert [v["id"] for v in mi.remove_raid_disks(raid)] == [1, 3]


def test_interfaces_merge_duplicate_names_and_fill_type_by_position():
    read = mi.instance_from_api(payloads.instance(), None)["network_interfaces"]

    assert [(n["id"], n["ip_address"], n["network_id"]) for n in read] == [(61, "10.0.0.5", 15), (63, "10.1.0.5", 16)]
    assert read[0]["ip_mode"] == "" and read[0]["network_type_id"] is None  # absent ipMode; type id 0 is unset
    assert read[1]["ip_pool"] == 8 and read[1]["network_type_id"] == 5


def test_bond_members_become_children():
    server = {
        "interfaces": [
            {"id": 1, "name": "bond0", "network": {"id": 15}, "interfaces": [{"id": 2}, {"id": 3}]},
            {"id": 2, "name": "eth0", "network": {"id": 15}},
            {"id": 3, "name": "eth1", "network": {"id": 15}},
        ]
    }
    read = mi.read_network_interfaces(server, {})

    assert read is not None and len(read) == 1
    assert [c["id"] for c in read[0]["child_virtual_networks"]] == [2, 3]


# -- comparison pins -------------------------------------------------------------------------


def test_requested_size_up_to_actual_is_satisfied():
    assert mi.size_satisfied(20, 21) and mi.size_satisfied(21, 21)
    assert not mi.size_satisfied(22, 21)


def test_new_controller_mount_point_matches_the_created_one():
    assert mi.same_mount_point("-1:0:1:1", "55:0:1:1")
    assert not mi.same_mount_point("-1:1:1:1", "55:0:1:1")
    assert not mi.same_mount_point("54:0:1:1", "55:0:1:1")


def test_name_lookup_keeps_exact_matches_only():
    listed = [{"id": 1, "name": "web_01"}, {"id": 2, "name": "webX01"}, {"id": 3, "name": "WEB_01"}]
    assert [i["id"] for i in mi.exact_name_matches(listed, "web_01")] == [1, 3]


def test_name_case_is_a_change_and_tags_compare_case_insensitively():
    current = mi.instance_from_api(payloads.instance(), None)

    # The read-back is named "web-01" and tagged Owner=platform.
    assert mi.plan_update({"name": "WEB-01"}, current).put_fields == ["name"]
    assert mi.plan_update({"tags": [{"name": "owner", "value": "platform"}]}, current).empty()


def test_server_uuid_is_satisfied_by_a_scaled_out_instance():
    # Nodes added later bring servers of their own; server_uuid is read from
    # the lowest container's server, which they never replace.
    servers = [{"id": 10, "server": {"uuid": "b"}}, {"id": 9, "server": {"uuid": "a"}}, {"id": 11, "server": {"uuid": "c"}}]
    current = mi.instance_from_api(payloads.instance(containerDetails=servers), None)

    assert mi.compare({"server_uuid": "a"}, current, {}, "config_hvm").refused == []
    assert [r[0] for r in mi.compare({"server_uuid": "b"}, current, {}, "config_hvm").refused] == ["server_uuid"]


def test_unreadable_evars_are_not_compared():
    unreadable = mi.instance_from_api(payloads.instance(), None)

    assert unreadable["evars"] is None
    assert mi.plan_update({"evars": [{"name": "A", "value": "1"}]}, unreadable).empty()

    # An instance that has no variables is not the same as one whose
    # variables could not be read: the requested one is added.
    readable = mi.instance_from_api(payloads.instance(), [])
    assert readable["evars"] == []
    assert [e["name"] for e in mi.plan_update({"evars": [{"name": "A", "value": "1"}]}, readable).evars.upsert] == ["A"]


def test_provision_time_mismatch_is_refused_and_config_only_warned():
    current = mi.instance_from_api(payloads.instance(), None)
    result = mi.compare({"layout_id": 121, "config": {"resourcePoolId": "pool-8"}}, current, {"resourcePoolId": "pool-7"}, "config_hvm")

    assert result.refused == [("layout_id", 120, 121)]
    assert result.config_keys == ["resourcePoolId"]


def test_typed_block_sub_options_are_refused_and_switches_compare_by_meaning():
    current = mi.instance_from_api(payloads.instance(), None)
    block = {"image_id": 78, "nested_virtualization": "false", "no_agent": "on", "resource_pool_id": "7"}
    result = mi.compare({"config_hvm": block}, current, {}, "config_hvm")

    assert result.refused == [("config_hvm.image_id", 77, 78)]
    assert mi.switch(None) is False and mi.switch("") is False and mi.switch("true") is True and mi.switch("odd") == "odd"


def test_prune_to_given_drops_filled_in_defaults():
    params = {"resource_pool_id": "pool-7", "no_agent": True, "nested_virtualization": "off"}
    assert mi.prune_to_given(params, {"resource_pool_id": "7"}) == {"resource_pool_id": "pool-7"}
    assert mi.prune_to_given([nic(network_id=15)], [{"network_id": 15}]) == [{"network_id": 15}]


def test_nested_constraints():
    params = {"service_plan_options": {"max_cores": 0}, "network_interfaces": [{"child_virtual_networks": []}], "config": "x", "config_hvm": {"user_data": ""}}
    problems = mi.check_constraints(params, instance_gen.CONSTRAINTS)

    assert any("service_plan_options.max_cores" in p for p in problems)
    assert any("network_interfaces[0].child_virtual_networks" in p for p in problems)
    assert any(p.startswith("config must be a mapping") for p in problems)
    assert any("config_hvm.user_data" in p for p in problems)


# -- update pins ---------------------------------------------------------------------------------


def current_instance(envs: Any = None) -> Dict[str, Any]:
    return mi.instance_from_api(payloads.instance(), envs)


def test_put_payload_sends_only_given_differences():
    current = current_instance()
    body, changed = mi.put_payload({"name": "web-02", "description": "", "group_id": 1, "tags": [], "labels": ["web", "a"]}, current)

    assert body == {"instance": {"name": "web-02", "displayName": "web-02", "description": None, "tags": []}}
    assert changed == ["name", "description", "tags"]
    assert mi.put_payload({"name": "web-01", "tags": [{"name": "owner", "value": "platform"}]}, current) == (None, [])


def test_put_payload_labels_and_group_are_the_complete_value():
    body = mi.put_payload({"labels": ["web"], "group_id": 2}, current_instance())[0]
    assert body == {"instance": {"labels": ["web"], "site": {"id": 2}}}


def test_a_null_option_is_given_in_its_cleared_form():
    """The manager reads the task's options as given: a null on the description
    is the empty string (put_payload sends it as null), on a complete-set list
    the empty list, and anywhere else -- volumes, which an instance always has,
    or a plan -- an omitted option. Omitted options are not given at all."""
    args = {
        "api_url": payloads.BASE_URL,
        "api_token": payloads.TOKEN,
        "id": 7,
        "description": None,
        "labels": None,
        "evars": None,
        "volumes": None,
        "plan_id": None,
    }

    with patch_module_args(args):
        module = instance_module.InstanceModule(instance_gen, supports_check_mode=True)
        given = instance_module.InstanceManager(module).given()

    assert given == {"id": 7, "description": "", "labels": [], "evars": []}

    body, changed = mi.put_payload(given, current_instance())
    assert body == {"instance": {"description": None, "labels": []}}
    assert changed == ["description", "labels"]


@pytest.mark.parametrize("evars, fails", [(None, True), ([{"name": "A", "value": "1"}], True)])
def test_an_unreadable_envs_list_fails_a_task_that_gives_evars_as_a_value_or_as_null(evars, fails):
    """A null evars asks for every variable to be removed, so an envs read the
    module cannot trust fails the task as a value does -- otherwise the clear
    would pass as "nothing to change" with a warning (the user's review)."""
    args = {"api_url": payloads.BASE_URL, "api_token": payloads.TOKEN, "id": 7, "evars": evars}

    with patch_module_args(args):
        module = instance_module.InstanceModule(instance_gen, supports_check_mode=True)
        manager = instance_module.InstanceManager(module)
        module.raw_params()  # read while the arguments are in place, as a module does

    refused = {"success": False, "msg": "Access denied"}

    with mock.patch.object(module, "request_json", return_value=refused), mock.patch.object(
        module, "fail_json", side_effect=AssertionError("fail_json")
    ) as fail_json, mock.patch.object(module, "warn") as warn:
        with pytest.raises(AssertionError, match="fail_json"):
            manager.get_envs(7)

    assert fail_json.call_args.kwargs["msg"] == "reading the environment variables of instance 7: Morpheus refused: Access denied"
    warn.assert_not_called()


def test_an_unreadable_envs_list_only_warns_when_evars_is_omitted():
    args = {"api_url": payloads.BASE_URL, "api_token": payloads.TOKEN, "id": 7}

    with patch_module_args(args):
        module = instance_module.InstanceModule(instance_gen, supports_check_mode=True)
        manager = instance_module.InstanceManager(module)
        module.raw_params()

    with mock.patch.object(module, "request_json", return_value={"success": False, "msg": "Access denied"}), mock.patch.object(
        module, "fail_json"
    ) as fail_json, mock.patch.object(module, "warn") as warn:
        assert manager.get_envs(7) is None

    fail_json.assert_not_called()
    warn.assert_called_once()


def test_resize_volumes_keep_ids_add_new_and_omit_removed():
    current = current_instance()["volumes"]  # root (id 1, 21 GB), data (id 2, 10 GB)

    grown, refused = mi.resize_volumes([{"name": "root", "size": 30}, {"name": "data"}], current)
    assert refused == []
    assert grown is not None
    assert [v["id"] for v in grown] == [1, 2] and grown[0]["size"] == 30 and grown[1]["size"] == 10
    assert grown[0]["datastoreId"] == "30"

    added = mi.resize_volumes([{"name": "root"}, {"name": "data"}, {"name": "logs", "size": 5, "size_id": 3}], current)[0]
    assert added is not None
    assert added[2] == {"id": -1, "name": "logs", "size": 5, "sizeId": 3}

    removed, refused = mi.resize_volumes([{"name": "root"}], current)
    assert refused == [] and removed is not None and [v["id"] for v in removed] == [1]


def test_resize_volumes_never_shrink_and_refuse_root_removal():
    current = current_instance()["volumes"]

    assert mi.resize_volumes([{"name": "root", "size": 20}, {"name": "data", "size": 10}], current) == (None, [])

    refused = mi.resize_volumes([{"name": "data"}], current)[1]
    assert refused == [("volumes", "root volume 'root'", "removed")]


@pytest.mark.parametrize(
    "change, expected",
    [
        ({"name": "boot"}, ("volumes[0].name", "root", "boot")),
        ({"root_volume": False}, ("volumes[0].root_volume", True, False)),
        ({"storage_type_id": 2}, ("volumes[0].storage_type_id", 1, 2)),
        ({"datastore_id": 31}, ("volumes[0].datastore_id", 30, 31)),
        ({"storage_profile": "kvm-cache-directsync"}, ("volumes[0].storage_profile", "kvm-cache-none", "kvm-cache-directsync")),
        ({"controller_mount_point": "-1:1:1:0"}, ("volumes[0].controller_mount_point", None, "-1:1:1:0")),
    ],
)
def test_every_refused_volume_change(change, expected):
    current = current_instance()["volumes"]
    refused = mi.resize_volumes([{"name": "root", **change}, {"name": "data"}], current)[1]
    assert refused == [expected]


def test_volume_request_hints_are_not_compared_on_existing_volumes():
    current = current_instance()["volumes"]
    assert mi.resize_volumes([{"name": "root", "datastore_auto_selection": "auto", "size_id": 4}, {"name": "data"}], current) == (None, [])


# The read-back has the root volume first whatever order the task lists its
# volumes in, so the task's order is not what pairs a requested volume with
# an existing one: its name is, then its root flag, then its position among
# what neither claimed.
def test_volumes_listed_in_another_order_are_the_same_volumes():
    current = current_instance()["volumes"]  # root (id 1, 21 GB), data (id 2, 10 GB)

    # Re-applying the task that provisioned the instance, with the data volume first.
    data_first = [
        {"root_volume": False, "name": "data", "size": 10, "storage_type_id": 1, "datastore_id": 30},
        {"root_volume": True, "name": "root", "size": 10, "storage_type_id": 1, "datastore_id": 30},
    ]
    assert mi.match_resize_volumes(data_first, current) == [1, 0]
    assert mi.resize_volumes(data_first, current) == (None, [])

    # Growing the data volume from that order: every id kept, nothing refused.
    grown, refused = mi.resize_volumes([{"name": "data", "size": 40}, {"name": "root", "root_volume": True}], current)
    assert refused == []
    assert grown is not None
    assert [(v["id"], v["size"]) for v in grown] == [(2, 40), (1, 21)]


def test_unnamed_volumes_pair_by_root_flag_then_position():
    current = current_instance()["volumes"]

    # The root flag alone finds the root volume, wherever the task lists it.
    assert mi.match_resize_volumes([{"size": 10}, {"root_volume": True, "size": 10}], current) == [1, 0]
    assert mi.resize_volumes([{"size": 10}, {"root_volume": True, "size": 10}], current) == (None, [])

    # Adding an unnamed volume to that order: the existing data volume is
    # still the task's first volume, the third one is new.
    assert mi.match_resize_volumes([{"size": 10}, {"root_volume": True}, {"size": 5}], current) == [1, 0, None]
    added, refused = mi.resize_volumes([{"size": 10}, {"root_volume": True}, {"size": 5}], current)
    assert refused == [] and added is not None
    assert [v.get("id") for v in added] == [2, 1, -1]

    # Without names or flags the pairing is positional, as the read-back is ordered.
    assert mi.match_resize_volumes([{"size": 10}, {"size": 10}], current) == [0, 1]


def test_renamed_volume_is_refused_not_replaced():
    current = current_instance()["volumes"]

    # Same count: the volume no name matches is the one left over, and the
    # rename is refused on it -- wherever the task lists it.
    assert mi.match_resize_volumes([{"name": "logs"}, {"name": "root", "root_volume": True}], current) == [1, 0]
    refused = mi.resize_volumes([{"name": "logs"}, {"name": "root", "root_volume": True}], current)[1]
    assert refused == [("volumes[0].name", "data", "logs")]

    # A root flag on a volume of another name claims the root volume; the
    # name change is what gets refused.
    refused = mi.resize_volumes([{"name": "data"}, {"name": "boot", "root_volume": True}], current)[1]
    assert refused == [("volumes[1].name", "root", "boot")]

    # Different count: a named volume nothing carries is new, and the volume
    # left out goes (data, here) -- wherever the root volume is listed.
    assert mi.match_resize_volumes([{"name": "root"}, {"name": "logs"}, {"name": "more"}], current) == [0, None, None]
    assert mi.match_resize_volumes([{"name": "logs"}, {"name": "root"}, {"name": "more"}], current) == [None, 0, None]


def test_unidentified_root_volume_is_never_given_to_another_request():
    current = current_instance()["volumes"]
    three = current + [{**current[1], "id": 3, "name": "data2"}]  # root (1), data (2), data2 (3)

    # A task of two volumes against three, naming data2 and leaving the other
    # unnamed and unflagged: the unnamed one is the volume at its position
    # (data), not the root volume nothing in the task identifies -- so it is
    # the root volume that is missing, and that is refused, rather than data
    # removed behind the task's back.
    assert mi.match_resize_volumes([{"name": "data2"}, {}], three) == [2, 1]
    sent, refused = mi.resize_volumes([{"name": "data2"}, {}], three)
    assert refused == [("volumes", "root volume 'root'", "removed")]
    assert sent is not None and [v["id"] for v in sent] == [3, 2]

    # Flagged, the root volume is identified wherever it is listed, and the
    # unnamed volume takes the first data volume left: data2 is what goes.
    assert mi.match_resize_volumes([{}, {"root_volume": True}], three) == [1, 0]
    sent, refused = mi.resize_volumes([{}, {"root_volume": True}], three)
    assert refused == [] and sent is not None and [v["id"] for v in sent] == [2, 1]

    # Unnamed and unflagged throughout, the pairing is the old positional one.
    assert mi.match_resize_volumes([{}, {}], three) == [0, 1]

    # Equal counts: an unnamed, unflagged request whose position a name
    # claimed is never given the root volume as what is left -- it carries
    # nothing a refusal could fire on, and would resize the root volume
    # unasked. The root volume goes unmatched instead, and the refusal says
    # which request to identify it with.
    root_unidentified = ("volumes", "root volume 'root'", "removed (volumes[2] identifies no volume: set the root volume's name or root_volume)")

    assert mi.match_resize_volumes([{"name": "data2"}, {}, {"size": 40}], three) == [2, 1, None]
    sent, refused = mi.resize_volumes([{"name": "data2"}, {}, {"size": 40}], three)
    assert refused == [root_unidentified]
    assert sent is not None and [v.get("id") for v in sent] == [3, 2, -1]

    assert mi.match_resize_volumes([{"name": "data"}, {"name": "data2"}, {"size": 40}], three) == [1, 2, None]
    assert mi.resize_volumes([{"name": "data"}, {"name": "data2"}, {"size": 40}], three)[1] == [root_unidentified]

    # A named request left over does take the root volume: its rename is refused.
    assert mi.match_resize_volumes([{"name": "data"}, {"name": "data2"}, {"name": "boot", "size": 40}], three) == [1, 2, 0]
    assert mi.resize_volumes([{"name": "data"}, {"name": "data2"}, {"name": "boot", "size": 40}], three)[1] == [("volumes[2].name", "root", "boot")]


def test_resize_interfaces_positional_ids_kept_and_children():
    current = current_instance()["network_interfaces"]  # 61 on network 15, 63 on network 16 (pool 8)

    assert mi.resize_nics([{"network_id": 15}, {"network_id": 16}], current) == (None, [])

    moved, refused = mi.resize_nics([{"network_id": 15}, {"subnet_id": 40}], current)
    assert refused == [] and moved is not None
    assert moved[0]["id"] == 61 and moved[0]["network"] == {"id": "15", "pool": {}}
    assert moved[1]["id"] == 63 and moved[1]["network"] == {"id": "subnet-40", "pool": {"id": 8}}

    added = mi.resize_nics([{"network_id": 15}, {"network_id": 16}, {"network_group_id": 4}], current)[0]
    assert added is not None and "id" not in added[2] and added[2]["network"]["id"] == "networkGroup-4"

    removed = mi.resize_nics([{"network_id": 15}], current)[0]
    assert removed is not None and [n["id"] for n in removed] == [61]

    with_child = mi.resize_nics([{"network_id": 15, "child_virtual_networks": [{"network_id": 17}]}, {"network_id": 16}], current)[0]
    assert with_child is not None
    assert with_child[0]["networkInterfaces"] == [{"network": {"id": "17", "pool": {}}}]


def test_interface_type_change_is_applied():
    current = current_instance()["network_interfaces"]
    changed, refused = mi.resize_nics([{"network_id": 15, "network_type_id": 7}, {"network_id": 16}], current)
    assert refused == [] and changed is not None and changed[0]["networkInterfaceTypeId"] == 7


@pytest.mark.parametrize(
    "change, expected",
    [
        ({"ip_mode": "static"}, ("network_interfaces[0].ip_mode", "", "static")),
        ({"ip_address": "10.0.0.6"}, ("network_interfaces[0].ip_address", "10.0.0.5", "10.0.0.6")),
        ({"ip_pool": 9}, ("network_interfaces[0].ip_pool", None, 9)),
    ],
)
def test_every_refused_interface_change(change, expected):
    current = current_instance()["network_interfaces"]
    refused = mi.resize_nics([{"network_id": 15, **change}, {"network_id": 16}], current)[1]
    assert refused == [expected]


def test_service_plan_options_send_only_given_in_bytes():
    current = {"max_memory": 4096, "max_cores": 2, "cores_per_socket": 1}
    assert mi.service_plan_payload({"max_memory": 4096}, current) is None
    assert mi.service_plan_payload({"max_memory": 8192}, current) == {"maxMemory": 8192 << 20}


def test_plan_update_resize_carries_instance_and_plan():
    plan = mi.plan_update({"service_plan_options": {"max_cores": 4}}, current_instance())
    assert plan.resize == {"instance": {"id": 500, "plan": {"id": 210}}, "servicePlanOptions": {"maxCores": 4}}
    assert plan.put is None and plan.resize_fields == ["service_plan_options"]

    assert mi.plan_update({"plan_id": 211}, current_instance()).resize == {"instance": {"id": 500, "plan": {"id": 211}}}


def test_an_unreported_interface_type_is_not_a_change():
    # Morpheus never reports a child (bond) interface's type, so an unknown
    # read-back must not plan a resize on every run; a known type that
    # differs still does.
    current = current_instance()
    current["network_interfaces"] = [
        {"id": 7, "network_id": 1, "network_type_id": 5, "child_virtual_networks": [{"id": 8, "network_id": 1, "network_type_id": None}]},
    ]
    child_type = {"network_id": 1, "network_type_id": 5, "child_virtual_networks": [{"network_id": 1, "network_type_id": 9}]}
    assert mi.plan_update({"network_interfaces": [child_type]}, current).resize is None

    other_type = {"network_id": 1, "network_type_id": 6}
    current["network_interfaces"] = [{"id": 7, "network_id": 1, "network_type_id": 5}]
    assert mi.plan_update({"network_interfaces": [other_type]}, current).resize_fields == ["network_interfaces"]


def test_a_plan_change_sends_the_given_options_even_when_unchanged():
    # A new plan brings its own sizes, which Morpheus applies unless the resize
    # carries the options: so they are sent, and (in check_existing) checked
    # against the new plan, where without a plan change they would be omitted.
    current = current_instance()
    same = {"max_memory": current["service_plan_options"]["max_memory"]}

    unchanged = mi.plan_update({"service_plan_options": same}, current)
    assert unchanged.resize is None and "service_plan_options" not in unchanged.resize_fields

    changing = mi.plan_update({"plan_id": 211, "service_plan_options": same}, current)
    assert changing.resize_fields == ["plan_id", "service_plan_options"]
    assert changing.resize == {
        "instance": {"id": 500, "plan": {"id": 211}},
        "servicePlanOptions": {"maxMemory": same["max_memory"] << 20},
    }


@pytest.mark.parametrize(
    "container_details, missing",
    [
        ([], ["volumes", "network interfaces"]),
        ([{"id": 901, "server": {"id": 801, "interfaces": [{"id": 61, "name": "eth0", "network": {"id": 15}}]}}], ["volumes"]),
        # Only a CD drive and an external LUN: every volume is filtered out.
        (
            [
                {
                    "id": 901,
                    "server": {
                        "id": 801,
                        "volumes": [{"id": 3, "name": "CD Drive"}, {"id": 4, "name": "lun", "storageServer": {"id": 1}}],
                        "interfaces": [{"id": 61, "name": "eth0", "network": {"id": 15}}],
                    },
                }
            ],
            ["volumes"],
        ),
        ([{"id": 901, "server": {"id": 801, "volumes": [{"id": 1, "name": "root", "rootVolume": True, "maxStorage": payloads.GB}]}}], ["network interfaces"]),
    ],
)
def test_a_readback_without_volumes_or_interfaces_cannot_be_resized_against(container_details, missing):
    # With nothing to match against, resize_volumes()/resize_nics() would send
    # every requested volume and interface as new -- a second root disk among
    # them. check_existing refuses before plan_update when the task gives them.
    current = mi.instance_from_api(payloads.instance(containerDetails=container_details), None)
    desired = {"volumes": [{"name": "root", "size": 20, "root_volume": True}], "network_interfaces": [{"network_id": 15}]}

    assert mi.unmatched_collections(desired, current) == [(label, 1) for label in missing]
    assert mi.unmatched_collections({"name": "web-01"}, current) == []
    assert mi.unmatched_collections(desired, current_instance()) == []


@pytest.mark.parametrize(
    "version, below",
    [((8, 1, 1), True), ((8, 0, 11), True), ((7, 9, 9), True), ((8, 1), True), ((8, 1, 2), False), ((8, 1, 2, 1), False), ((8, 2), False), ((9, 0, 1), False)],
)
def test_in_place_resize_needs_8_1_2(version, below):
    # Below 8.1.2 Morpheus cannot resize a network_interfaces or
    # service_plan_options change in place; the module refuses. The parsing
    # and comparison themselves are version_check's, pinned there.
    minimum = version_check.parse_minimum_version(mi.IN_PLACE_RESIZE_MIN_VERSION)
    assert minimum == (8, 1, 2)
    assert version_check.version_at_least(version, minimum) is not below
    assert mi.version_gated_fields(["plan_id", "volumes", "network_interfaces", "service_plan_options"]) == ["network_interfaces", "service_plan_options"]
    assert mi.version_gated_fields(["plan_id", "volumes"]) == []


def test_evars_diff():
    current = [
        {"name": "KEEP", "value": "1", "export": True, "masked": False},
        {"name": "CHANGE", "value": "1", "export": True, "masked": False},
        {"name": "OPTIONS", "value": "1", "export": True, "masked": False},
        {"name": "GONE", "value": "1", "export": True, "masked": False},
        {"name": "SECRET", "value": "old-secret", "export": True, "masked": True},
        {"name": "KEPT_SECRET", "value": "same-secret", "export": True, "masked": True},
    ]
    desired = [
        {"name": "KEEP", "value": "1"},
        {"name": "CHANGE", "value": "2"},
        {"name": "OPTIONS", "value": "1", "masked": True},
        {"name": "NEW", "value": "x", "export": False},
        # The envs endpoint returns a masked value unmasked, so a rotated
        # secret is compared, and written, like any other value.
        {"name": "SECRET", "value": "new-secret", "masked": True},
        {"name": "KEPT_SECRET", "value": "same-secret", "masked": True},
    ]
    diff = mi.diff_evars(desired, current)

    assert [e["name"] for e in diff.upsert] == ["CHANGE", "NEW", "SECRET"]
    assert diff.upsert[1] == {"name": "NEW", "value": "x", "export": False, "masked": False}
    assert diff.upsert[2] == {"name": "SECRET", "value": "new-secret", "export": True, "masked": True}
    assert diff.recreate == [{"name": "OPTIONS", "value": "1", "export": True, "masked": True}]
    assert diff.remove == ["GONE"]


@pytest.mark.parametrize("status_code, unavailable", [(403, True), (404, True), (401, False), (500, False), (502, False), (None, False)])
def test_only_a_refusal_makes_the_environment_variables_unavailable(status_code, unavailable):
    # 404: an edition without the licence feature (VM Essentials); 403: a role
    # without the permission. A 5xx or a transport failure (no status) is a
    # failure, which a task that gives evars must not pass as "no change".
    assert mi.envs_unavailable(status_code) is unavailable


@pytest.mark.parametrize(
    "key, response, reason",
    [
        ("envs", {"envs": [], "readOnlyEnvs": [], "importedEnvs": []}, None),
        ("envs", {"success": False, "msg": "Access denied"}, "Morpheus refused: Access denied"),
        ("envs", {"success": False, "envs": []}, "Morpheus refused: success: false"),
        ("envs", {}, "the API returned no envs list"),
        ("envs", {"envs": None}, "the API returned no envs list"),
        ("instances", {"instances": [], "meta": {"total": 0}}, None),
        ("instances", {"meta": {"total": 0}}, "the API returned no instances list"),
    ],
)
def test_a_2xx_answer_without_the_list_is_unreadable(key, response, reason):
    # Read as an empty list, these would pass for "none": a name lookup would
    # create a duplicate instance, an evars read plan to re-add every variable.
    assert mi.unreadable_list(response, key) == reason


def test_unreadable_evars_are_left_alone():
    assert mi.diff_evars([{"name": "A", "value": "1"}], None).empty()
    assert mi.plan_update({"evars": [{"name": "A", "value": "1"}]}, current_instance(None)).empty()
    assert mi.diff_evars([], [{"name": "A", "value": "1"}]).remove == ["A"]


@pytest.mark.parametrize(
    "echo, reason",
    [
        ({"success": False, "msg": "Plan not allowed"}, "Plan not allowed"),
        ({"success": False, "errors": {"name": "is taken", "plan": "is invalid"}}, "name: is taken; plan: is invalid"),
        ({"success": False}, "success: false"),
        ({"success": True, "instance": {"id": 500}}, None),
        ({"instance": {"id": 500}}, None),  # no success flag: not a refusal
        (None, None),  # a 2xx whose body did not decode
    ],
)
def test_a_200_with_success_false_is_a_refusal(echo, reason):
    # The instance update and resize answer some refusals with HTTP 200; the
    # module must fail rather than report the change (or wait out a resize
    # that never started).
    assert mi.refusal(echo) == reason


@pytest.mark.parametrize("before, target", [("running", "running"), ("stopped", "stopped"), ("suspended", "stopped"), ("warning", "running")])
def test_resize_wait_target(before, target):
    assert mi.resize_wait_target(before) == target


def test_resize_status():
    assert mi.resize_status("resizing", "stopped") == (False, False)
    assert mi.resize_status("running", "stopped") == (False, False)
    assert mi.resize_status("stopped", "stopped") == (True, False)
    assert mi.resize_status("unknown", "running") == (True, True)
    assert mi.resize_status("failed", "running") == (True, True)


# -- delete pins ---------------------------------------------------------------------------------


@pytest.mark.parametrize("status", ["removing", "stopped", "suspended", "pendingRemoval", "running"])
def test_transient_statuses_keep_polling_during_a_delete(status):
    """MORPH-4733: the status sync writes stopped/suspended onto a removing instance."""
    assert mi.delete_failure(status, "anything") is None


def test_delete_error_statuses_carry_the_status_message():
    assert mi.delete_failure("warning", "  Unable to remove instance: locked ") == "reached error status: warning (Unable to remove instance: locked)"
    assert mi.delete_failure("failed", None) == "reached error status: failed"
    assert set(mi.DELETE_ERROR_STATUSES) == {"denied", "cancelled", "failed", "warning", "restoring"}


def test_busy_statuses():
    assert set(mi.DELETE_BUSY_STATUSES) == {"provisioning", "restarting", "resizing", "cloning"}
    assert mi.DELETE_BUSY_WAIT == 600


@pytest.mark.parametrize(
    "status_code, body, refused",
    [
        (400, None, True),
        (401, None, False),  # not signed in: a hard error, never the fallback
        (403, None, False),  # not allowed to delete: a hard error, never the fallback
        (404, None, False),  # already gone: what a delete wants
        (409, None, True),
        (200, {"success": False, "msg": "locked"}, True),
        (200, {"success": True}, False),
        (200, None, False),
        (500, None, False),
        (None, None, False),  # a transport failure is a hard error
    ],
)
def test_when_the_server_fallback_is_taken(status_code, body, refused):
    assert mi.delete_refused(status_code, body) is refused


def test_server_status_classification():
    assert mi.server_stop_status("stopped") == (True, False)
    assert mi.server_stop_status("provisioned") == (True, False)
    assert mi.server_stop_status("stopping") == (False, False)
    assert mi.server_stop_status("failed") == (True, True)
    assert mi.server_gone_status("deprovisioning") == (False, False)
    assert mi.server_gone_status("stopped") == (False, False)
    assert mi.server_gone_status("restoring") == (True, True)
    assert set(mi.SERVER_REMOVING_STATUSES) == {"deprovisioning", "removing"}


def test_delete_request_flags():
    assert mi.INSTANCE_DELETE_QUERY == {"force": "on", "removeVolumes": "on", "releaseEIPs": "on", "releaseFloatingIps": "on"}
    assert mi.SERVER_DELETE_QUERY == {"force": "on", "removeResources": "on", "removeInstances": "on"}


def test_server_ids_of_every_container():
    assert mi.server_ids_of(payloads.instance()) == [802, 801]

    with pytest.raises(ValueError):
        mi.server_ids_of(payloads.instance(containerDetails=[{"id": 1, "server": {}}]))


def guest_vm(**overrides: Any) -> Dict[str, Any]:
    server: Dict[str, Any] = {"id": 801, "computeServerType": {"code": "mvmVm", "format": "guestVm"}, "containers": [901]}
    server.update(overrides)
    return server


def test_a_guest_vm_carrying_only_this_instances_containers_is_dedicated():
    assert mi.server_not_dedicated(guest_vm(), {901, 902}) is None
    assert mi.server_not_dedicated(guest_vm(containers=[]), {901}) is None
    assert mi.container_ids_of(payloads.instance()) == {901, 902}


@pytest.mark.parametrize("server_format", ["vmHypervisor", "containerHypervisor", "comboHypervisor", "clusterWorker", "bareMetal", "unknown", None])
def test_a_host_is_never_dedicated(server_format):
    reason = mi.server_not_dedicated(guest_vm(computeServerType={"code": "x", "format": server_format}), {901})
    assert reason is not None and "not a guest VM" in reason


def test_a_server_carrying_another_instances_container_is_not_dedicated():
    reason = mi.server_not_dedicated(guest_vm(containers=[901, 950]), {901})
    assert reason == "it also carries container(s) [950] of other instances"


def test_a_server_that_cannot_be_read_or_shown_is_not_dedicated():
    assert "could not be read" in str(mi.server_not_dedicated(None, {901}))
    assert mi.server_not_dedicated(guest_vm(containers=None), {901}) == "the API did not list the containers on it"
    assert mi.server_not_dedicated(guest_vm(containers=["x"]), {901}) == "the API listed containers on it without ids"


def test_absent_selector_mismatch_is_refused():
    """The same refusal as present keeps a mismatched selector from deleting another instance."""
    current = mi.instance_from_api(payloads.instance(), None)

    assert mi.compare({"name": "web-01", "cloud_id": 3, "layout_id": 120}, current, {}, "config_hvm").refused == []
    assert mi.compare({"name": "web-01", "cloud_id": 4}, current, {}, "config_hvm").refused == [("cloud_id", 3, 4)]


# -- service plan options the plan would ignore -----------------------------------------------------


FIXED_PLAN = {"id": 20, "name": "1 CPU, 1GB Memory", "maxMemory": 1 << 30, "maxCores": 1, "coresPerSocket": 1, "customMaxMemory": False, "customCores": False}


def test_max_memory_is_refused_unless_the_plan_allows_custom_memory():
    assert mi.plan_option_refusals({"max_memory": 2048}, FIXED_PLAN) == [("max_memory", 1024, 2048)]
    assert mi.plan_option_refusals({"max_memory": 2048}, {**FIXED_PLAN, "customMaxMemory": True}) == []
    assert mi.plan_option_refusals({"max_memory": 1024}, FIXED_PLAN) == []


def test_cores_are_refused_unless_the_plan_allows_custom_cores():
    assert mi.plan_option_refusals({"max_cores": 2, "cores_per_socket": 2}, FIXED_PLAN) == [("max_cores", 1, 2), ("cores_per_socket", 1, 2)]
    assert mi.plan_option_refusals({"max_cores": 2, "cores_per_socket": 2}, {**FIXED_PLAN, "customCores": True}) == []
    assert mi.plan_option_refusals({"max_cores": 1, "cores_per_socket": 1}, FIXED_PLAN) == []


def test_null_or_zero_plan_cores_mean_one():
    plan = {**FIXED_PLAN, "maxCores": 0, "coresPerSocket": None}
    assert mi.plan_option_refusals({"max_cores": 1, "cores_per_socket": 1}, plan) == []
    assert mi.plan_option_refusals({"max_cores": 2}, {**plan, "maxCores": None}) == [("max_cores", 1, 2)]


def test_plan_option_message():
    text = mi.plan_option_message("instance 500 (web-01)", FIXED_PLAN, 20, [("max_memory", 1024, 2048), ("max_cores", 1, 2)])
    assert text == (
        "instance 500 (web-01): plan '1 CPU, 1GB Memory' (id 20) does not allow a custom max_memory (its customMaxMemory is off), "
        "so Morpheus would keep the plan's 1024 MB; choose a plan with that size or one that allows a custom size; "
        "plan '1 CPU, 1GB Memory' (id 20) does not allow a custom max_cores (its customCores is off), "
        "so Morpheus would keep the plan's 1 core(s); choose a plan with that core count or one that allows a custom core count"
    )
