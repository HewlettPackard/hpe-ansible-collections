# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency tests: the hand-written cloud module against its generated schema.

The module's behaviour (request payloads, idempotency, check/diff mode, error
handling) is deliberately not unit-tested against a simulated Morpheus: that
only proves the module against its own model of the appliance. It is covered
by the integration target (tests/integration/targets/cloud/), which runs only
against a live appliance. See the testing policy in CONTRIBUTING.md.
"""

from __future__ import annotations

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_gen
from ansible_collections.hpe.morpheus.plugins.modules import cloud as cloud_module


def test_return_doc_matches_generated_schema():
    assert cloud_module.RETURN.strip() == cloud_gen.RETURN_DOC.strip()


def test_every_typed_block_option_is_mapped():
    """The wire mapping covers every sub-option the generated schema declares (bar the deprecated one)."""
    for name, variant in cloud_module.VARIANTS.items():
        options = set(cloud_gen.ARGUMENT_SPEC[name]["options"]) - {"backup_provider"}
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
