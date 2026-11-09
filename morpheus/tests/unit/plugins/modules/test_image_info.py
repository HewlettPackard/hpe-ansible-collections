# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the image_info lookup module.

The lookups themselves (by id, by name, by name and type, not found) are
deliberately not unit-tested against a simulated Morpheus; they are covered
by the integration target (tests/integration/targets/image_info/), which runs
only against a live appliance.

What is here: the module against its generated schema, the provider's two
selector-validation tests (refused before any API call, so a live appliance
adds nothing), and one pin per rule the module codes around.
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import image_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import image_info as image_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

GB = 1024 ** 3


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.library.get_virtual_image.assert_not_called()
    sdk.library.list_virtual_images.assert_not_called()


def mapped(**overrides):
    api_image = payloads.get_virtual_image(**overrides).virtual_image
    assert api_image is not None
    return image_info_module.image_from_api(api_image)


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert image_info_module.RETURN.strip() == image_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    assert set(image_info_gen.COMPUTED_FIELDS) == set(mapped().to_dict(omit_none=False))


# -- selectors (ported from the provider) ------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    result = run_module(image_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, name" in result["msg"]
    assert_no_call(sdk)


def test_image_type_alone_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusImageDatasourceByImageTypeOnly (datasources/image/image_test.go:122-148)."""
    result = run_module(image_info_module.main, {"image_type": "qcow2"})

    assert result["failed"]
    assert_no_call(sdk)


def test_id_and_name_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusImageDatasourceBothAttrs (datasources/image/image_test.go:149-)."""
    result = run_module(image_info_module.main, {"id": 1, "name": "alpine"})

    assert result["failed"]
    assert "mutually exclusive: id|name" in result["msg"]
    assert_no_call(sdk)


def test_blank_name_is_refused_before_any_call(sdk, run_module):
    result = run_module(image_info_module.main, {"name": "  "})

    assert result["failed"]
    assert result["msg"] == "name must not be empty"
    assert_no_call(sdk)


# -- lookup rules --------------------------------------------------------------


def test_name_is_matched_case_insensitively(sdk, run_module):
    sdk.library.list_virtual_images.return_value = payloads.list_virtual_images(payloads.virtual_image(id=7, name="ALPINE"))
    sdk.library.get_virtual_image.return_value = payloads.get_virtual_image(id=7, name="ALPINE")

    result = run_module(image_info_module.main, {"name": "alpine"})

    assert not result.get("failed"), result
    assert result["image"]["id"] == 7
    sdk.library.get_virtual_image.assert_called_once_with(virtual_image_id=7)


def test_more_matches_than_one_page_fail(sdk, run_module):
    listed = payloads.list_virtual_images(payloads.virtual_image(id=7))
    assert listed.meta is not None
    listed.meta.total = 101
    sdk.library.list_virtual_images.return_value = listed

    result = run_module(image_info_module.main, {"name": "alpine"})

    assert result["failed"]
    assert "more than one page; use id to select one" in result["msg"]
    sdk.library.get_virtual_image.assert_not_called()


def test_image_type_is_matched_exactly_over_an_aliased_result(sdk, run_module):
    """The server's vmware also matches ovf/vmdk; the data source keeps only the exact type."""
    sdk.library.list_virtual_images.return_value = payloads.list_virtual_images(
        payloads.virtual_image(id=7, imageType="vmware"),
        payloads.virtual_image(id=8, imageType="ovf"),
        payloads.virtual_image(id=9, imageType="vmdk"),
    )
    sdk.library.get_virtual_image.return_value = payloads.get_virtual_image(id=7, imageType="vmware")

    result = run_module(image_info_module.main, {"name": "alpine", "image_type": "vmware"})

    assert not result.get("failed"), result
    assert result["image"]["id"] == 7
    assert sdk.library.list_virtual_images.call_args.kwargs["image_type"] == ["vmware"]


def test_exact_type_narrowing_keeps_the_page_guard_exact():
    """Dropped aliases lower the total, so the guard fires only when the server had more than a page."""
    entries = payloads.list_virtual_images(
        payloads.virtual_image(id=7, imageType="vmware"),
        payloads.virtual_image(id=8, imageType="ovf"),
    ).virtual_images
    assert entries is not None

    kept, total = image_info_module.exact_type(entries, 2, "vmware")
    assert [e.id for e in kept] == [7] and total == 1

    kept, total = image_info_module.exact_type(entries, 150, "vmware")
    assert total is not None and total > len(kept)


# -- mapping rules ------------------------------------------------------------


def test_sizes_are_reported_in_gb_and_raw_size_in_bytes():
    image = mapped(minRam=2 * GB + 5, minDisk=20 * GB, rawSize=123456)

    assert (image.min_ram, image.min_disk, image.raw_size) == (2, 20, 123456)


BOOLEANS = [
    "auto_join_domain", "cloud_init", "fips_enabled", "force_customization", "install_agent", "sysprep", "system_image",
    "trial_version", "uefi", "user_defined", "user_uploaded", "virtio_supported", "vm_tools_installed",
]


def test_booleans_are_true_or_false_never_null():
    """An unset boolean is false, as the provider reports it (no nullable booleans)."""
    unset = mapped(
        isAutoJoinDomain=None, isCloudInit=None, fipsEnabled=None, isForceCustomization=None, installAgent=None, isSysprep=None,
        systemImage=None, trialVersion=None, uefi=None, userDefined=None, userUploaded=None, virtioSupported=None, vmToolsInstalled=None,
    ).to_dict(omit_none=False)

    assert {name: unset[name] for name in BOOLEANS} == {name: False for name in BOOLEANS}
    assert set(BOOLEANS) == {name for name in image_info_gen.COMPUTED_FIELDS if isinstance(unset[name], bool)}


def test_config_azure_is_null_for_a_non_azure_image():
    assert mapped(imageType="qcow2").config_azure is None


def test_config_azure_is_an_object_for_an_azure_image():
    """As the data source: the object for azure-reference, its keys null when the config lacks them."""
    full = mapped(imageType="azure-reference", config={"publisher": "Canonical", "offer": "ubuntu", "sku": "22_04-lts", "version": "latest"})
    assert full.config_azure is not None
    assert full.config_azure.to_dict(omit_none=False) == {"publisher": "Canonical", "offer": "ubuntu", "sku": "22_04-lts", "version": "latest"}

    bare = mapped(imageType="azure-reference", config={})
    assert bare.config_azure is not None
    assert bare.config_azure.to_dict(omit_none=False) == {"publisher": None, "offer": None, "sku": None, "version": None}
