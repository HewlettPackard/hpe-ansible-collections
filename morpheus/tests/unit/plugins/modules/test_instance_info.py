# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the instance_info lookup module.

The lookups themselves (by id, by name, not found) are deliberately not
unit-tested against a simulated Morpheus; the integration target
(tests/integration/targets/instance_info/) covers them against a live
appliance.

What is here: the module against its generated schema, the selector refusals
(refused before any API call, so a live appliance adds nothing), the boolean
rule, and the one quirk the module codes around: the instance is read as raw
JSON so that its config map comes back as the API sent it.
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import instance_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import instance_info as instance_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert instance_info_module.RETURN.strip() == instance_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    mapped = instance_info_module.instance_from_api(payloads.instance_detailed()).to_dict(omit_none=False)

    assert set(instance_info_gen.COMPUTED_FIELDS) == set(mapped)
    # The canned payload sets every attribute, so each one is really mapped.
    assert [field for field, value in mapped.items() if value is None] == []
    assert set(instance_info_module.SCALARS) | set(instance_info_module.FLAGS) <= set(instance_info_gen.COMPUTED_FIELDS)
    assert mapped["tenant_id"] == mapped["tenant"]["id"] == 1
    assert mapped["cluster"]["cluster_type"]["code"] == "mvm-cluster"
    assert mapped["container_details"][1]["server"]["child_volumes"][1]["storage_profile"] == "kvm-cache-none"
    assert mapped["volumes"][0]["datastore_id"] == "30"
    # An evar's value is a string or a number; the attribute is a string.
    assert [evar["value"] for evar in mapped["evars"]] == ["8080", "****"]


def test_booleans_are_never_null():
    """Every boolean is false when the payload leaves it out."""
    mapped = instance_info_module.instance_from_api({"id": 1, "volumes": [{"id": 2}], "containerDetails": [{"id": 3, "server": {"id": 4}}]}).to_dict(
        omit_none=False
    )

    assert {name: mapped[name] for name in instance_info_module.FLAGS} == dict.fromkeys(instance_info_module.FLAGS, False)
    assert mapped["volumes"][0]["root_volume"] is False
    assert mapped["container_details"][0]["volume_created"] is False
    assert mapped["container_details"][0]["server"]["agent_installed"] is False


# -- selectors -----------------------------------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """No selector: refused before any call."""
    with mock.patch.object(MorpheusModule, "request_json") as request_json:
        result = run_module(instance_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    request_json.assert_not_called()


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """Both selectors together: refused before any call."""
    with mock.patch.object(MorpheusModule, "request_json") as request_json:
        result = run_module(instance_info_module.main, {"id": 5, "name": "Example Instance"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    request_json.assert_not_called()


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    with mock.patch.object(MorpheusModule, "request_json") as request_json:
        result = run_module(instance_info_module.main, {"name": "  "})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    request_json.assert_not_called()


# -- the raw read ----------------------------------------------------------------


def test_config_is_returned_as_the_api_sent_it(sdk, run_module):
    """The read is a raw GET, and config keeps the API's camelCase keys and raw values."""
    body = {"instance": payloads.instance_detailed(id=42)}

    with mock.patch.object(MorpheusModule, "request_json", return_value=body) as request_json:
        result = run_module(instance_info_module.main, {"id": 42})

    assert not result.get("failed"), result
    assert result["changed"] is False
    request_json.assert_called_once_with("GET", "/api/instances/42")
    assert result["instance"]["config"] == payloads.instance()["config"]
    assert result["instance"]["config"]["noAgent"] == "on"
