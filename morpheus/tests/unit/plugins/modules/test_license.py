# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written license module.

The module's behaviour (install, idempotency, check/diff mode, the replace
warning) is deliberately not unit-tested against a simulated Morpheus: that
only proves the module against its own model of the appliance. It is covered
by the integration target (tests/integration/targets/license/), which runs
only against a live appliance.

What is here: the module against its generated schema, the key derivations
the appliance's own identification of a licence rests on (the provider's
TestLicenseKeyID / TestKeyDigest), one pin per API quirk the module codes
around, and the SDK contract the module has to work around.
"""

from __future__ import annotations

from typing import Any, Dict, List
from unittest import mock

import pydantic
import pytest
from openapi import models as sdk_models

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import license_gen
from ansible_collections.hpe.morpheus.plugins.modules import license as license_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

# A fully specified licence: every detail the module maps set to a value.
SPECIFIED = {
    "endDate": "2030-01-01T00:00:00Z",
    "maxInstances": 500,
    "maxMemory": 1024,
    "maxStorage": 2048,
    "freeTrial": False,
    "supportLevel": "standard",
}


def reports(*bodies: Dict[str, Any]):
    """Patch request_json to answer the module's GET/POST calls with ``bodies`` in turn."""
    return mock.patch.object(morpheus_utils.MorpheusModule, "request_json", side_effect=list(bodies))


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert license_module.RETURN.strip() == license_gen.RETURN_DOC.strip()


def test_every_attribute_is_mapped():
    """Every generated attribute is the write-only key or is read back by
    license_from_api(), so a regenerated schema with a new detail fails here
    until a human maps it."""
    attributes = set(license_gen.LicenseModel.__dataclass_fields__)

    assert attributes == {"key"} | set(license_gen.COMPUTED_FIELDS)
    assert license_gen.WRITE_ONLY_FIELDS == ["key"]
    assert license_gen.CREATE_REQUIRED == ["key"]
    assert license_gen.IMMUTABLE_FIELDS == []
    assert set(license_gen.ARGUMENT_SPEC) == {"id", "key", "state"}

    entry = sdk_models.GetLicenseInstalledLicense.model_validate(payloads.license_entry(**SPECIFIED))
    mapped = license_module.license_from_api(entry).to_dict(omit_none=False)

    unmapped = [name for name in license_gen.COMPUTED_FIELDS if mapped.get(name) is None]
    assert not unmapped, "license_from_api() does not read back: %s" % unmapped

    # The result never carries the key, and reports every detail, null or not.
    result = license_module.license_result(license_module.license_from_api(entry))
    assert "key" not in result
    assert set(result) == set(license_gen.COMPUTED_FIELDS)


# -- how the appliance identifies a licence -----------------------------------


def test_key_id_and_digest_are_derived_from_the_trimmed_key():
    """The key id is the first eight characters and the hash the SHA-256 of
    the key as the appliance stores it: trimmed (LicenseController.save
    trims, ApplianceLicenseService.getLicenseKeyHash hashes the content)."""
    assert license_module.license_key_id(payloads.LICENSE_KEY) == payloads.LICENSE_KEY_ID
    assert license_module.key_digest(payloads.LICENSE_KEY) == payloads.LICENSE_KEY_HASH

    padded = "  %s\n" % payloads.LICENSE_KEY
    assert license_module.license_key_id(padded) == payloads.LICENSE_KEY_ID
    assert license_module.key_digest(padded) == payloads.LICENSE_KEY_HASH

    assert license_module.license_key_id("short") == "short"


def test_matches_by_hash_before_key_id_within_the_installed_list():
    other = payloads.license_entry(keyId="other567", hash="f" * 64)
    installed = payloads.license_entry()

    # The hash decides, case-insensitively, even when the key id points elsewhere.
    report = payloads.license_report(other, installed)
    assert license_module.find_license(report, payloads.LICENSE_KEY_HASH.upper(), "other567") is installed

    # Without a digest (id only) the key id does.
    assert license_module.find_license(report, None, "other567") is other
    assert license_module.find_license(report, None, "nowhere1") is None


def test_merged_licence_object_counts_only_when_the_list_is_absent():
    """An appliance from before licences could be stacked reports only the
    merged license object: it is then the installed licence. When the list is
    present it alone says what is installed -- the merged object is derived
    from it, and a match there alone must not make the module skip an install
    or uninstall by a key id that is not installed."""
    installed = payloads.license_entry()

    # The list is present and does not hold the licence: not installed,
    # whatever the merged object says.
    report = payloads.license_report(payloads.license_entry(keyId="other567", hash="f" * 64))
    report["license"] = installed
    assert license_module.find_license(report, payloads.LICENSE_KEY_HASH, None) is None
    assert license_module.installed_licenses(report) == report["installedLicenses"]

    # No list at all: the merged object is the one installed licence.
    del report["installedLicenses"]
    assert license_module.find_license(report, payloads.LICENSE_KEY_HASH, None) is installed
    assert license_module.installed_licenses(report) == [installed]
    assert license_module.current_license(report) is installed

    # The key present but null: the list is still what counts, so nothing is
    # installed (the appliance always sends a list; the integration target's
    # installed.yml applies the same rule).
    report["installedLicenses"] = None
    assert license_module.installed_licenses(report) == []
    assert license_module.find_license(report, payloads.LICENSE_KEY_HASH, None) is None

    # Neither: nothing is installed.
    assert license_module.installed_licenses({"license": None}) == []
    assert license_module.find_license({"license": None}, payloads.LICENSE_KEY_HASH, None) is None


# -- API quirks the module codes around ---------------------------------------


def test_values_are_carried_through_as_reported():
    """Nothing is normalised on the way out: a detail the licence does not
    specify is null, and so is an unlimited limit, because the appliance
    normalises a legacy licence's 0 to null itself (getLicenseConfig) before
    it serialises the licence -- as the provider carries values through."""
    entry = sdk_models.GetLicenseInstalledLicense.model_validate(payloads.license_entry(maxInstances=5000, maxMemory=None, supportLevel=None))
    current = license_module.license_from_api(entry)

    assert (current.max_instances, current.max_memory, current.max_storage, current.support_level) == (5000, None, None, None)


@pytest.mark.parametrize("model", [sdk_models.GetLicenseResponse, sdk_models.InstallLicenseResponse, sdk_models.TestLicenseResponse])
def test_typed_report_models_reject_the_appliance_usage_counters(model):
    """Why the report is read as JSON, for GET, the install and the test
    alike: the appliance's currentUsage carries fractional socket counts (a
    VM socket count is a ratio), which the SDK's response models type as
    integers. The licence objects themselves validate. When one of these
    fails the specification was fixed and the SDK regenerated, and the
    module can use that typed operation again."""
    report = payloads.license_report(payloads.license_entry())

    with pytest.raises(pydantic.ValidationError) as rejected:
        model.model_validate(report)

    assert "currentUsage.sockets" in str(rejected.value)

    for entry in report["installedLicenses"]:
        sdk_models.GetLicenseInstalledLicense.model_validate(entry)


def test_an_unknown_key_id_on_uninstall_counts_as_uninstalled(sdk, run_module):
    """DELETE /api/license answers an unknown key id with HTTP 400 "No active
    license found matching the specified keyId": the licence is gone, which
    is what the uninstall wanted. Only that message counts."""
    sdk.license.uninstall_license.side_effect = payloads.api_error(
        "uninstall_license", 400, "No active license found matching the specified keyId", method="DELETE", path="/api/license"
    )

    with reports(payloads.license_report(payloads.license_entry())):
        result = run_module(license_module.main, {"key": payloads.LICENSE_KEY, "state": "absent"})

    assert not result.get("failed"), result
    assert result["changed"] is True
    assert result["license"]["id"] == payloads.LICENSE_KEY_ID
    sdk.license.uninstall_license.assert_called_once_with(key_id=payloads.LICENSE_KEY_ID)

    sdk.license.uninstall_license.reset_mock()
    sdk.license.uninstall_license.side_effect = payloads.api_error(
        "uninstall_license", 400, "Uninstall License error: database is locked", method="DELETE", path="/api/license"
    )

    with reports(payloads.license_report(payloads.license_entry())):
        result = run_module(license_module.main, {"key": payloads.LICENSE_KEY, "state": "absent"})

    assert result.get("failed") is True
    assert result["msg"] == "uninstalling licence %s: Uninstall License error: database is locked (HTTP 400 from DELETE /api/license)" % payloads.LICENSE_KEY_ID


def test_never_uninstalls_without_a_whole_key_id(sdk, run_module):
    """DELETE /api/license without a key id deactivates every installed
    licence, so an id that cannot be a key id is refused before any call."""
    with reports() as request_json:
        result = run_module(license_module.main, {"id": "abc", "state": "absent"})

    assert result.get("failed") is True
    assert "key id" in result["msg"]
    request_json.assert_not_called()
    sdk.license.uninstall_license.assert_not_called()


def test_install_posts_only_the_trimmed_key(sdk, run_module):
    """The install body is {"license": <trimmed key>} and nothing else, as the
    provider sends it: no installAction, so the appliance's default (replace)
    applies -- stacking is deliberately not offered."""
    calls: List[Dict[str, Any]] = []

    def request_json(method: str, path: str, body: Any = None) -> Any:
        calls.append({"method": method, "path": path, "body": body})
        if method == "GET":
            return payloads.license_report() if len(calls) == 1 else payloads.license_report(payloads.license_entry())
        return {"success": True}

    with mock.patch.object(morpheus_utils.MorpheusModule, "request_json", side_effect=request_json):
        result = run_module(license_module.main, {"key": "  %s\n" % payloads.LICENSE_KEY})

    assert not result.get("failed"), result
    assert [call["method"] for call in calls] == ["GET", "POST", "GET"]
    assert calls[1] == {"method": "POST", "path": "/api/license", "body": {"license": payloads.LICENSE_KEY}}
    sdk.license.uninstall_license.assert_not_called()
