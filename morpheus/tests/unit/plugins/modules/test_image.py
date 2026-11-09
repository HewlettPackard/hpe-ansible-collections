# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written image module.

The module's behaviour (lookups, idempotency, check/diff mode, waiting for
the image to become Active, error handling) is deliberately not unit-tested
against a simulated Morpheus: that only proves the module against its own
model of the appliance. It is covered by the integration target
(tests/integration/targets/image/), which runs only against a live appliance.

What is here: the module against its generated schema, and one pin per API
quirk the module codes around, mostly as serialisation-contract tests of the
SDK request models (the provider's TestSDKContract style).

The provider's TestUnit* tests for hpe_morpheus_image:

  TestUnitClearableClassificationIsComplete -> test_every_argument_is_classified
  TestUnitSshPasswordHash                   -> no analogue: it pins the digest
      of the write-only SSH password kept in Terraform's private state to
      detect drift. Ansible persists no state to compare a digest against;
      the module re-sends the password only with update_password=always.
"""

from __future__ import annotations

import json

from openapi import models, utils

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import image_gen
from ansible_collections.hpe.morpheus.plugins.modules import image as image_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

GB = 1024 ** 3


def create_wire(**fields):
    """The JSON body the SDK sends for add_virtual_image with these create-model fields."""
    request = image_module.create_request(fields)
    return json.loads(utils.marshal_json(request, models.AddVirtualImageRequest))["virtualImage"]


# -- schema consistency -------------------------------------------------------


def test_return_doc_matches_generated_schema():
    assert image_module.RETURN.strip() == image_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated argument is classified exactly once: updatable, or
    deliberately not updatable with a reason.

    The analogue of the provider's TestUnitClearableClassificationIsComplete:
    a regenerated schema with a new attribute fails here until a human decides
    how the module manages it.
    """
    options = set(image_gen.ARGUMENT_SPEC)
    buckets = {
        "UPDATABLE_FIELDS": set(image_module.UPDATABLE_FIELDS),
        "NOT_UPDATABLE": set(image_module.NOT_UPDATABLE),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    assert all(reason.strip() for reason in image_module.NOT_UPDATABLE.values())

    # The schema's immutable attributes are never updated in place.
    assert set(image_gen.IMMUTABLE_FIELDS) <= set(image_module.NOT_UPDATABLE)
    # Clearable attributes are updatable ones.
    assert set(image_module.CLEAR_VALUES) <= set(image_module.UPDATABLE_FIELDS)


def test_updatable_fields_route_to_one_wire_key():
    """Every updatable attribute maps to one field of the SDK update model, every
    image attribute to one field of the create model, and no two attributes
    share a wire key."""
    update_fields = models.UpdateVirtualImageVirtualImageRequest.model_fields
    create_fields = models.AddVirtualImageVirtualImageRequest.model_fields

    assert set(image_module.UPDATE_KEYS) == set(image_module.UPDATABLE_FIELDS)
    assert all(key in update_fields for key in image_module.UPDATE_KEYS.values())
    assert len(set(image_module.UPDATE_KEYS.values())) == len(image_module.UPDATE_KEYS)

    sendable = set(image_gen.ARGUMENT_SPEC) - {"id", "state"}
    assert set(image_module.CREATE_KEYS) == sendable
    assert all(key in create_fields for key in image_module.CREATE_KEYS.values())
    assert len(set(image_module.CREATE_KEYS.values())) == len(image_module.CREATE_KEYS)


def test_every_generated_constraint_is_enforced():
    """The generic CONSTRAINTS check knows every bound kind the schema declares,
    and rejects a negative size as the provider does (MORPH-11809)."""
    for rules in image_gen.CONSTRAINTS.values():
        assert set(rules) <= set(image_module.CONSTRAINT_KINDS)

    assert image_module.check_constraints({"min_ram": -6, "min_disk": None}, image_gen.CONSTRAINTS) == ["min_ram must be at least 0, got -6"]
    assert image_module.check_constraints({"min_ram": 0, "min_disk": 0}, image_gen.CONSTRAINTS) == []


# -- API quirks ---------------------------------------------------------------


def test_create_sends_sizes_in_bytes_and_update_sends_min_ram_in_gb():
    """The appliance takes minRam/minDisk in bytes on create, but minRamGB (GB)
    and minDisk (bytes) on update; it ignores minRam on update."""
    created = create_wire(**{image_module.CREATE_KEYS[n]: image_module.create_value(n, v) for n, v in {"min_ram": 2, "min_disk": 20}.items()})
    assert created["minRam"] == 2 * GB
    assert created["minDisk"] == 20 * GB
    assert "minRamGB" not in created and "minDiskGB" not in created

    updated = image_module.update_body({"min_ram": 1, "min_disk": 25}, None)["virtualImage"]
    assert updated == {"minRamGB": 1, "minDisk": 25 * GB}


def test_create_sends_os_type_as_a_bare_id_and_tenants_as_plain_ids():
    created = create_wire(os_type=75, accounts=[1, 2], storage_provider={"id": 3})
    assert created["osType"] == 75
    assert created["accounts"] == [1, 2]
    assert created["storageProvider"] == {"id": 3}


def test_update_clears_nullable_fields_with_explicit_null():
    """A clear goes out as JSON null on the nullable fields; anything not
    changed is absent rather than null."""
    body = image_module.update_body({"os_type_id": None, "ssh_username": None, "user_data": None, "min_disk": None}, None)

    assert json.loads(json.dumps(body)) == {"virtualImage": {"osType": None, "sshUsername": None, "userData": None, "minDisk": None}}


def test_update_clears_lists_with_empty_arrays():
    body = image_module.update_body({"labels": None, "tenant_ids": None}, None)

    assert body == {"virtualImage": {"labels": [], "accounts": []}}


def test_update_model_serialiser_leaks_spec_defaults():
    """Why updates bypass update_virtual_image(): the SDK's update model
    serialises its spec defaults for every field a request leaves out, so a
    partial PUT would reset isCloudInit/installAgent to false and visibility
    to private. update_body() dumps only the fields that are set.

    If the SDK stops leaking defaults this test fails, and the module can go
    back to the typed operation.
    """
    model = models.UpdateVirtualImageVirtualImageRequest.model_validate({"name": "renamed"})
    leaked = json.loads(utils.marshal_json(models.UpdateVirtualImageRequestBody(virtual_image=model), models.UpdateVirtualImageRequestBody))

    assert leaked["virtualImage"]["isCloudInit"] is False
    assert leaked["virtualImage"]["visibility"] == "private"
    assert image_module.update_body({"name": "renamed"}, None) == {"virtualImage": {"name": "renamed"}}


def test_update_resends_the_password_only_when_asked():
    assert image_module.update_body({}, "secret") == {"virtualImage": {"sshPassword": "secret"}}
    assert image_module.update_body({"name": "x"}, None) == {"virtualImage": {"name": "x"}}


def test_labels_compare_case_insensitively():
    """The appliance re-cases labels; a case-only difference is not a change."""
    assert image_module.same_value("labels", ["Terraform-Image"], ["terraform-image"])
    assert not image_module.same_value("labels", ["a", "b"], ["a"])


def mapped(**overrides):
    api_image = payloads.get_virtual_image(**overrides).virtual_image
    assert api_image is not None
    return image_module.image_from_api(api_image)


def test_config_azure_follows_the_provider_rule():
    """The provider's image resource and data source agree, and so do image and image_info:
    the object for an azure-reference image (its keys null when the API's config is not the
    Azure variant), null for any other type."""
    assert mapped(imageType="qcow2").config_azure is None

    full = mapped(imageType="azure-reference", config={"publisher": "Canonical", "offer": "ubuntu", "sku": "22_04-lts", "version": "latest"})
    assert full.config_azure is not None
    assert full.config_azure.to_dict(omit_none=False) == {"publisher": "Canonical", "offer": "ubuntu", "sku": "22_04-lts", "version": "latest"}

    bare = mapped(imageType="azure-reference", config={})
    assert bare.config_azure is not None
    assert bare.config_azure.to_dict(omit_none=False) == {"publisher": None, "offer": None, "sku": None, "version": None}


def test_name_lookup_pins_filter_type_user(sdk, run_module):
    """The name lookup matches among the user-uploaded images the caller can see.

    The appliance falls back to exactly that (userUploaded == true) when
    filterType is omitted or unrecognised, and the generated SDK fills in the
    spec's default of "User" -- but the module pins the parameter itself so the
    documented contract cannot drift to the caller's synced or system images
    through an SDK regeneration after a spec-default change.
    """
    sdk.library.list_virtual_images.return_value = payloads.list_virtual_images()

    result = run_module(image_module.main, {"name": "alpine-3.22", "state": "absent"})

    assert result.get("failed") is not True
    assert result["changed"] is False
    assert result["image"] is None
    sdk.library.list_virtual_images.assert_called_once_with(name="alpine-3.22", filter_type="User", max=100, offset=0)


def test_min_ram_zero_is_refused(sdk, run_module):
    """min_ram cannot be cleared: the appliance ignores 0 and answers null with
    HTTP 500, so a zero would never converge. Refused before any API call."""
    result = run_module(image_module.main, {"name": "alpine", "image_type": "qcow2", "min_ram": 0})

    assert result["failed"] is True
    assert "min_ram cannot be 0" in result["msg"]
    assert sdk.library.method_calls == []
