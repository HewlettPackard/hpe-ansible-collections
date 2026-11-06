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

    Modelled on the Terraform provider's clearable-classification test: a
    regenerated schema with a new attribute fails here until a human decides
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


# -- API quirks ---------------------------------------------------------------


def test_a_block_key_the_api_omits_reads_as_its_documented_default(sdk, run_module, monkeypatch: pytest.MonkeyPatch):
    """Morpheus leaves a configuration key that was never set out of the
    response (MORPH-16192): a standard cloud created in the UI, or through the
    API without certificateProvider, reads back without it and runs with the
    default. Reported as the documented default, a task stating it makes no
    request. The integration target creates such a cloud through the API
    (create.yml, TestAccMorpheusCloudResourceImportOutOfBandFillsDefaults).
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
