# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency tests for the hand-written cloud_affinity_group_member module.

The module shares its policy with cluster_affinity_group_member
(module_utils/affinity.py), whose tests pin it; here the module against its
hand-written schema, and that a membership change reaches the cloud's
endpoint. The provider's hpe_morpheus_cloud_affinity_group_member tests
(TestAccMorpheusCloudAffinityGroupMember, ...Coexists) are the
cloud_affinity_group integration target's members phase.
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
    assert module.RETURN.strip() == member_schema.RETURN_DOC.strip()
    assert member_schema.RETURN_DOC == cloud_affinity_group_gen.RETURN_DOC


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
