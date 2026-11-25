# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written cloud module.

The module's behaviour (request payloads, idempotency, check/diff mode, error
handling) is deliberately not unit-tested against a simulated Morpheus: that
only proves the module against its own model of the appliance. It is covered
by the integration target (tests/integration/targets/cloud/), which runs only
against a live appliance.

What is here: the module against its generated schema, and one pin per API
quirk the module codes around.
"""

from __future__ import annotations

from unittest import mock

import pytest

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_gen
from ansible_collections.hpe.morpheus.plugins.modules import cloud as cloud_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def test_return_doc_matches_generated_schema():
    assert cloud_module.RETURN.strip() == cloud_gen.RETURN_DOC.strip()


def test_every_typed_block_option_is_mapped():
    """The wire mapping covers every sub-option the generated schema declares."""
    for name, variant in cloud_module.VARIANTS.items():
        options = set(cloud_gen.ARGUMENT_SPEC[name]["options"])
        assert {f.name for f in variant.fields} == options, name


def test_every_argument_is_classified():
    """Every generated top-level option is classified exactly once: updatable,
    a configuration block, or deliberately not updatable with a reason.

    A regenerated schema with a new attribute fails here until a human decides
    how the module manages it.
    """
    options = set(cloud_gen.ARGUMENT_SPEC)
    buckets = {
        "UPDATABLE_FIELDS": set(cloud_module.UPDATABLE_FIELDS),
        "VARIANTS": set(cloud_module.VARIANTS),
        "NOT_UPDATABLE": set(cloud_module.NOT_UPDATABLE),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))


def test_updatable_fields_route_to_one_wire_key():
    """Every updatable attribute has exactly one wire route (a zone property
    or a configuration-map key), and the clear conventions are coherent."""
    zone = set(cloud_module.ZONE_KEYS)
    config = {f.name for f in cloud_module.COMMON_CONFIG_FIELDS}

    for name in cloud_module.UPDATABLE_FIELDS:
        assert (name in zone) + (name in config) == 1, name

    # A clearable attribute must be one the module updates ...
    assert set(cloud_module.CLEARABLE_STRINGS) <= set(cloud_module.UPDATABLE_FIELDS)
    # ... and a null-clearing zone key must be a clearable zone property.
    assert set(cloud_module.NULLABLE_ZONE_KEYS) <= zone
    assert set(cloud_module.NULLABLE_ZONE_KEYS) <= set(cloud_module.CLEARABLE_STRINGS)


def test_a_null_clears_a_zone_property_a_config_key_a_block_sub_option_and_the_labels(sdk, run_module, monkeypatch: pytest.MonkeyPatch):
    """null is the playbook's clear, and goes out in each attribute's cleared
    form: null for a zone property (code), the empty string for a
    configuration-map key (data_center_name, config_hvm.certificate_provider)
    and an empty list for the labels. A null on an on/off sub-option, and an
    argument the task omits (location), leave the attribute alone.
    """
    zone = {
        "code": "lab",
        "location": "Dublin",
        "labels": ["a"],
        "zoneType": {"code": "standard"},
        "config": {"datacenterName": "dc1", "certificateProvider": "internal", "enableNetworkTypeSelection": "on"},
    }
    cleared = {**zone, "code": None, "labels": [], "config": {"datacenterName": "", "certificateProvider": "", "enableNetworkTypeSelection": "on"}}
    sdk.clouds.get_clouds.side_effect = [payloads.get_cloud(42, visibility="private", **zone), payloads.get_cloud(42, visibility="private", **cleared)]
    request_json = mock.MagicMock(name="request_json", return_value={"success": True})
    monkeypatch.setattr(MorpheusModule, "request_json", request_json)

    result = run_module(
        cloud_module.main,
        {"id": 42, "code": None, "data_center_name": None, "labels": None, "config_hvm": {"certificate_provider": None, "enable_network_type_selection": None}},
    )

    assert result.get("msg") is None, result
    assert result["changed"] is True
    request_json.assert_called_once()
    body = request_json.call_args.kwargs["body"]
    assert body == {"zone": {"name": "cloud-42", "code": None, "labels": [], "config": {"certificateProvider": "", "datacenterName": ""}}}
    assert result["cloud"]["code"] is None
    assert result["cloud"]["location"] == "Dublin"
    assert result["cloud"]["labels"] == []
    assert result["cloud"]["data_center_name"] is None


def test_without_the_raw_arguments_a_partial_block_update_clears_nothing(sdk, run_module, monkeypatch: pytest.MonkeyPatch):
    """The fallback when the raw task arguments cannot be read: the block is
    judged on params less the sub-options Ansible left at None, so the
    strings the task omitted (username, config_management_id) are not read
    as nulls and cleared; only the sub-option it set goes out, beside the
    defaults params fills in (which match the appliance here).
    """
    config = {
        "apiUrl": "https://vc.example.com/sdk",
        "apiVersion": "7.0",
        "datacenter": "dc1",
        "cluster": "all",
        "certificateProvider": "internal",
        "resourcePool": "pool-a",
        "username": "svc",
    }
    sdk.clouds.get_clouds.side_effect = [
        payloads.get_cloud(42, visibility="private", zoneType={"code": "vmware"}, config=config),
        payloads.get_cloud(42, visibility="private", zoneType={"code": "vmware"}, config={**config, "resourcePool": "pool-b"}),
    ]
    request_json = mock.MagicMock(name="request_json", return_value={"success": True})
    monkeypatch.setattr(MorpheusModule, "request_json", request_json)
    monkeypatch.setattr(MorpheusModule, "raw_params", lambda self: None)

    result = run_module(
        cloud_module.main,
        {"id": 42, "config_vmware": {"api_url": "https://vc.example.com/sdk", "api_version": "7.0", "datacenter": "dc1", "resource_pool": "pool-b"}},
    )

    assert result.get("msg") is None, result
    assert result["changed"] is True
    request_json.assert_called_once()
    assert request_json.call_args.kwargs["body"] == {"zone": {"name": "cloud-42", "config": {"resourcePool": "pool-b"}}}
    assert result["cloud"]["config_vmware"]["username"] == "svc"


# -- API quirks ---------------------------------------------------------------


def test_a_block_key_the_api_omits_reads_as_its_documented_default(sdk, run_module, monkeypatch: pytest.MonkeyPatch):
    """Morpheus leaves a configuration key that was never set out of the
    response (MORPH-16192): a standard cloud created in the UI, or through the
    API without certificateProvider, reads back without it and runs with the
    default. Reported as the documented default, a task stating it makes no
    request. The integration target creates such a cloud through the API
    (create.yml).
    """
    sdk.clouds.get_clouds.return_value = payloads.get_cloud(
        42, visibility="private", zoneType={"code": "standard"}, config={"enableNetworkTypeSelection": "off"}
    )
    request_json = mock.MagicMock(name="request_json")
    monkeypatch.setattr(MorpheusModule, "request_json", request_json)

    result = run_module(cloud_module.main, {"id": 42, "config_hvm": {"certificate_provider": "internal"}})

    assert result["changed"] is False, result
    assert result["cloud"]["config_hvm"]["certificate_provider"] == "internal"
    request_json.assert_not_called()
