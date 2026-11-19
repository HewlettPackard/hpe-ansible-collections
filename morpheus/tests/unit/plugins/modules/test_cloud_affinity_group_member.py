# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency tests for the hand-written cloud_affinity_group_member module.

The module shares its policy with cluster_affinity_group_member
(module_utils/affinity.py), whose tests pin it; here the module against its
hand-written schema, and that a membership change reaches the cloud's
endpoint. The live behaviour is the cloud_affinity_group integration
target's members phase.
"""

from __future__ import annotations

from typing import Any, Dict

import yaml

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_affinity_group_gen
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_affinity_group_member as member_schema
from ansible_collections.hpe.morpheus.plugins.modules import cloud_affinity_group_member as module
from ansible_collections.hpe.morpheus.tests.unit import payloads

CLOUD_ID = 2
GROUP_ID = 6045
GROUP = "/api/zones/2/affinity-groups/6045"


def test_return_doc_matches_the_schema():
    """The module returns the group, so its RETURN is the group's generated
    one -- but for servers, which the group's document describes as the group
    module's option and this module's as read-only, pointing there."""
    assert module.RETURN.strip() == member_schema.RETURN_DOC.strip()

    ours = yaml.safe_load(member_schema.RETURN_DOC)
    groups = yaml.safe_load(cloud_affinity_group_gen.RETURN_DOC)
    servers = ours["cloud_affinity_group"]["contains"].pop("servers")
    groups_servers = groups["cloud_affinity_group"]["contains"].pop("servers")

    assert ours == groups
    assert {key: value for key, value in servers.items() if key != "description"} == {
        key: value for key, value in groups_servers.items() if key != "description"
    }
    assert servers["description"] != groups_servers["description"]
    assert "Read-only here" in servers["description"][0]
    assert "servers option of hpe.morpheus.cloud_affinity_group" in servers["description"][0]


def test_the_schema_is_the_documented_one():
    documented: Dict[str, Any] = yaml.safe_load(module.DOCUMENTATION)["options"]

    assert set(documented) == set(member_schema.ARGUMENT_SPEC)

    for name, spec in member_schema.ARGUMENT_SPEC.items():
        assert documented[name]["type"] == spec["type"], name
        assert documented[name].get("required", False) == spec.get("required", False), name
        assert documented[name].get("elements") == spec.get("elements"), name
        assert documented[name].get("choices") == spec.get("choices"), name
        assert documented[name].get("default") == spec.get("default"), name

    assert member_schema.REQUIRED_ONE_OF == [["affinity_group_id", "affinity_group_name"]]
    assert member_schema.MUTUALLY_EXCLUSIVE == [["affinity_group_id", "affinity_group_name"]]


def test_a_member_is_added_through_the_zones_endpoint(request_json, run_module):
    web_3 = {"id": 572310, "name": "web-3"}
    request_json.responses = [
        {"affinityGroup": payloads.cloud_affinity_group()},
        {"affinityGroup": payloads.cloud_affinity_group()},
        {"success": True},
        {"affinityGroup": payloads.cloud_affinity_group(servers=payloads.AFFINITY_GROUP["servers"] + [web_3])},
    ]

    result = run_module(module.main, {"cloud_id": CLOUD_ID, "affinity_group_id": GROUP_ID, "server_ids": [572310]})

    assert result["changed"] is True
    body = {"affinityGroup": {"visibility": "private", "servers": [572308, 572309, 572310]}}
    assert request_json.calls[2] == ("PUT", GROUP, body, None)
    assert result["cloud_affinity_group"]["servers"] == [572308, 572309, 572310]
    assert result["cloud_affinity_group"]["cloud_id"] == CLOUD_ID


def test_taking_out_the_last_member_is_refused_on_morpheus_9_1(sdk, request_json, run_module):
    """As the cluster scope's: Morpheus 9.1 refuses a group with no servers,
    so the removal of its only member fails before anything is sent, the
    group returned as it is; below 9.1 it is sent."""
    last = payloads.cloud_affinity_group(servers=[{"id": 572308, "name": "web-1"}])
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="9.1.0.2")
    request_json.responses = [{"affinityGroup": last}]

    result = run_module(module.main, {"cloud_id": CLOUD_ID, "affinity_group_id": GROUP_ID, "server_ids": [572308], "state": "absent"})

    assert result["failed"] is True
    assert result["msg"].startswith(
        "removing the members of cloud affinity group 'db-tier' (id 6045): Morpheus 9.1.0.2 refuses to leave an affinity group with "
        "no servers, and server 572308 is the group's only member; nothing was sent."
    )
    assert result["cloud_affinity_group"]["servers"] == [572308]
    assert [call for call in request_json.calls if call[0] != "GET"] == []

    sdk.authentication.whoami.return_value = payloads.whoami(build_version="9.0.3.1")
    request_json.responses = [{"affinityGroup": last}, {"affinityGroup": last}, {"success": True}, {"affinityGroup": payloads.cloud_affinity_group(servers=[])}]

    result = run_module(module.main, {"cloud_id": CLOUD_ID, "affinity_group_id": GROUP_ID, "server_ids": [572308], "state": "absent"})

    assert result["changed"] is True
    assert ("PUT", GROUP, {"affinityGroup": {"visibility": "private", "servers": []}}, None) in request_json.calls
