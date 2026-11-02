#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: license
short_description: Manage the Morpheus appliance licence
version_added: 0.1.0
description:
  - Install or uninstall a licence key on an HPE Morpheus appliance.
  - The licence is identified by its key. With O(key) the installed licences are
    compared with it by the SHA-256 digest Morpheus reports for each (the key
    itself is never returned by the API); with O(id) alone, by the key id, the
    first eight characters of the key. Surrounding whitespace in O(key) is
    ignored, as the appliance ignores it.
  - With O(state=present) the key is installed when it is not already; a key
    that is installed is left alone (re-posting it would make the appliance
    re-register with the Morpheus hub). Installing a key B(replaces) every other
    installed licence, which is how the appliance applies a key; the module
    warns when that happens and, in diff mode, shows the replaced licence as
    the C(before) state. O(id) alone cannot install anything, so the module
    fails when that licence is not installed.
  - With O(state=absent) the licence matching O(key) or O(id) is uninstalled;
    other installed licences are kept. The module warns when the appliance is
    left without a licence.
  - The licence's details are returned read-only. A detail the licence does not
    specify is null, and so is an unlimited limit, as the appliance reports them.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.license_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check mode), when in diff mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.license_gen) fragment and the
    RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode an install is predicted with the appliance's own decoder
    (C(POST /api/license/test)), which validates the key and reports the
    licence's details without installing anything, so a key the appliance
    would refuse fails in check mode as well.
  - O(key) is a secret and is never logged or returned. In an API trace
    (C(MORPHEUS_API_HTTPTRACE)) the posted key is redacted.
  - Uninstalling the only installed licence leaves the appliance unlicensed, which
    disables the features the licence enabled for every user of the appliance.
'''

EXAMPLES = r'''
- name: Ensure the appliance licence is installed
  hpe.morpheus.license:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    key: "{{ morpheus_license_key }}"

- name: Preview what installing a key would do
  hpe.morpheus.license:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    key: "{{ morpheus_license_key }}"
  check_mode: true
  diff: true

- name: Uninstall a licence by its key id
  hpe.morpheus.license:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 22324FEF
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.license_gen.RETURN_DOC (a unit test keeps them in step). ansible-doc
# only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
license:
  description:
    - The license object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    account_name:
      description:
        - The account the licence was issued to; null when the licence does not name one.
      returned: success
      type: str
    end_date:
      description:
        - When the licence expires (RFC 3339); null for a perpetual licence.
      returned: success
      type: str
    free_trial:
      description:
        - >-
          Whether the licence is a free trial. Current Morpheus releases do not report this detail,
          so it is null.
      returned: success
      type: bool
    hard_limit:
      description:
        - >-
          Whether Morpheus refuses to provision beyond the licence's limits rather than warning;
          null when the licence does not specify it.
      returned: success
      type: bool
    id:
      description:
        - >-
          The licence's key id: the first eight characters of the key, which is how Morpheus
          identifies an installed licence (keyId in GET /api/license, DELETE /api/license?keyId=).
          Stable for as long as the same key is used -- unlike Morpheus's internal record id, which
          changes each time the key is re-installed.
      returned: success
      type: str
    max_instances:
      description:
        - The maximum number of instances the licence allows; null when unlimited.
      returned: success
      type: int
    max_memory:
      description:
        - The maximum managed memory, in bytes, the licence allows; null when unlimited.
      returned: success
      type: int
    max_storage:
      description:
        - The maximum managed storage, in bytes, the licence allows; null when unlimited.
      returned: success
      type: int
    multi_tenant:
      description:
        - Whether the licence allows sub-tenants.
      returned: success
      type: bool
    product_tier:
      description:
        - The product tier the licence grants (for example enterprise, capacity).
      returned: success
      type: str
    start_date:
      description:
        - When the licence becomes valid (RFC 3339).
      returned: success
      type: str
    support_level:
      description:
        - The support level the licence carries; null when the licence does not specify one.
      returned: success
      type: str
'''

import hashlib
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import to_rfc3339
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import license_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models

LicenseModel = schema.LicenseModel

LICENSE_PATH = "/api/license"
TEST_LICENSE_PATH = "/api/license/test"

# Morpheus identifies an installed licence by the first eight characters of
# its key (ApplianceLicenseService: content.substring(0, 8)).
KEY_ID_LENGTH = 8

# What DELETE /api/license answers, with HTTP 400, when no installed licence
# has the given key id (ApplianceLicenseService.uninstallLicense).
NO_ACTIVE_LICENSE_MSG = "No active license found"

# How the warnings name a licence the appliance reports without a key id.
NO_KEY_ID = "(no key id)"


def license_key_id(key: str) -> str:
    """The key id Morpheus derives from a key: the first eight characters of the trimmed key."""
    return key.strip()[:KEY_ID_LENGTH]


def key_digest(key: str) -> str:
    """The SHA-256 hex digest of the trimmed key.

    Identical to the ``hash`` Morpheus reports for an installed licence
    (ApplianceLicenseService.getLicenseKeyHash), which is what lets the module
    recognise its key among the installed licences without the API ever
    returning a key.
    """
    return hashlib.sha256(key.strip().encode("utf-8")).hexdigest()


def installed_licenses(report: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The licences a GET /api/license report says are installed.

    ``installedLicenses`` when the appliance reports it. An appliance from
    before licences could be stacked reports only the merged ``license``
    object, which is then the one installed licence. The merged object is
    never consulted when the list is present: it is derived from the list
    (the stacked result of the installed licences), and only the list says
    what is installed -- a match in it alone would not mean the licence
    could be uninstalled or needs no install.
    """
    if "installedLicenses" in report:
        entries = report["installedLicenses"]

        return [entry for entry in entries if isinstance(entry, dict)] if isinstance(entries, list) else []

    merged = report.get("license")

    return [merged] if isinstance(merged, dict) else []


def matches_license(entry: Dict[str, Any], digest: Optional[str], key_id: Optional[str]) -> bool:
    """Whether a reported licence is the one with ``digest`` (preferred) or else ``key_id``."""
    reported_hash = entry.get("hash")

    if digest is not None and isinstance(reported_hash, str) and reported_hash:
        return reported_hash.lower() == digest.lower()

    return key_id is not None and entry.get("keyId") == key_id


def find_license(report: Dict[str, Any], digest: Optional[str], key_id: Optional[str]) -> Optional[Dict[str, Any]]:
    """The installed licence matching ``digest`` or ``key_id``, or None."""
    for entry in installed_licenses(report):
        if matches_license(entry, digest, key_id):
            return entry

    return None


def current_license(report: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The licence the appliance runs on now, or None when it has none.

    The installed licence; with several installed (stacked through the API's
    ``installAction: add``), the report's merged ``license`` object.
    """
    entries = installed_licenses(report)

    if not entries:
        return None

    if len(entries) == 1:
        return entries[0]

    merged = report.get("license")

    return merged if isinstance(merged, dict) else entries[0]


def license_from_api(api_license: sdk_models.GetLicenseInstalledLicense) -> LicenseModel:
    """Map the SDK's installed-licence model to the generated LicenseModel.

    Values are carried through as the appliance reports them, as the
    provider does: a detail the licence does not specify is null, and so is
    an unlimited limit (the appliance normalises a legacy licence's 0 to null
    itself, in getLicenseConfig, before it serialises the licence).
    """
    return LicenseModel(
        id=api_license.key_id,
        product_tier=api_license.product_tier,
        account_name=api_license.account_name,
        start_date=to_rfc3339(api_license.start_date),
        end_date=to_rfc3339(api_license.end_date),
        max_instances=api_license.max_instances,
        max_memory=api_license.max_memory,
        max_storage=api_license.max_storage,
        hard_limit=api_license.hard_limit,
        free_trial=api_license.free_trial,
        multi_tenant=api_license.multi_tenant,
        support_level=api_license.support_level,
    )


def license_result(current: LicenseModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute the API reports, never the key."""
    data = current.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


def describe(current: LicenseModel) -> str:
    """A licence in a sentence, for the warnings: tier, account and expiry."""
    text = "%s licence" % (current.product_tier or "unknown tier")

    if current.account_name:
        text += " for %s" % current.account_name

    text += ", expires %s" % current.end_date if current.end_date else ", perpetual"

    return text


class LicenseManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params

        # The key as the appliance takes it: trimmed. The key id and the
        # digest the installed licences are matched by both derive from it.
        self.key: Optional[str] = None
        self.digest: Optional[str] = None
        key_id: Optional[str] = None

        if module.params.get("key") is not None:
            self.key = module.params["key"].strip()

            if not self.key:
                module.fail_json(msg="key must not be empty")

            self.digest = key_digest(self.key)
            key_id = license_key_id(self.key)

        given_id = module.params.get("id")

        if given_id is not None:
            given_id = given_id.strip()

            if len(given_id) < KEY_ID_LENGTH:
                module.fail_json(msg="id must be the licence's key id, the first %d characters of the key" % KEY_ID_LENGTH)

            # A whole key pasted as the id is accepted, as the provider's
            # import is -- but id is not no_log, so say where it ends up.
            if len(given_id) > KEY_ID_LENGTH:
                module.warn(
                    "id is longer than a key id and is logged with the task's arguments; "
                    "pass the key id (the first %d characters of the key) or use key, which is not logged" % KEY_ID_LENGTH
                )

            given_id = given_id[:KEY_ID_LENGTH]

            if key_id is not None and given_id != key_id:
                module.fail_json(msg="id %s does not match key, whose key id is %s" % (given_id, key_id))

            key_id = given_id

        # required_one_of guarantees one of them.
        self.key_id: str = key_id or ""

    # -- the report -----------------------------------------------------------

    def report(self, what: str = "reading the installed licences") -> Dict[str, Any]:
        """GET /api/license: the installed licences, the merged licence and the usage.

        Read as JSON rather than through the SDK's typed operation: the
        appliance reports fractional socket counts in ``currentUsage``
        (``"sockets": 10.6666666667``: a VM socket count is a ratio), which
        the specification types as integers, so the generated response model
        rejects every real report. install() and decode() bypass their typed
        operations for the same reason -- the install and test responses are
        the same report, with the same models. The licence objects
        themselves are validated with the SDK's model in parse_license().
        """
        with self.module.api_call(what):
            body = self.module.request_json("GET", LICENSE_PATH)

        if not isinstance(body, dict):
            self.module.fail_json(msg="%s: the API returned no licence report" % what)

        return body

    def parse_license(self, entry: Dict[str, Any]) -> LicenseModel:
        """A reported licence object as a LicenseModel, validated with the SDK's model."""
        # Imported here, after MorpheusModule has checked that the SDK is
        # installed (the module does not import the SDK at load time).
        from openapi import models as sdk_models  # pylint: disable=import-outside-toplevel

        try:
            api_license = sdk_models.GetLicenseInstalledLicense.model_validate(entry)
        except Exception as err:  # noqa: BLE001 - a response the SDK's model rejects is reported, anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.fail_json(msg="reading the installed licences: the API returned a licence the SDK's model rejects: %s" % err)

        return license_from_api(api_license)

    def find(self, report: Dict[str, Any]) -> Optional[LicenseModel]:
        """The targeted licence in a report, or None when it is not installed."""
        entry = find_license(report, self.digest, self.key_id)

        return self.parse_license(entry) if entry is not None else None

    def current(self, report: Dict[str, Any]) -> Optional[LicenseModel]:
        entry = current_license(report)

        return self.parse_license(entry) if entry is not None else None

    # -- API calls ------------------------------------------------------------

    def install(self) -> None:
        """POST /api/license: installs the key, deactivating every other installed licence."""
        with self.module.api_call("installing licence %s" % self.key_id):
            self.module.request_json("POST", LICENSE_PATH, body={"license": self.key})

    def decode(self) -> Dict[str, Any]:
        """POST /api/license/test: the report as it would be after installing the key, without installing it."""
        what = "decoding licence %s" % self.key_id

        with self.module.api_call(what):
            body = self.module.request_json("POST", TEST_LICENSE_PATH, body={"license": self.key})

        if not isinstance(body, dict):
            self.module.fail_json(msg="%s: the API returned no licence report" % what)

        return body

    def uninstall(self) -> None:
        """DELETE /api/license?keyId=: uninstalls this licence only.

        Never without the key id: the API then deactivates every installed
        licence.
        """
        if not self.key_id:
            self.module.fail_json(msg="refusing to uninstall without a key id: the API would deactivate every installed licence")

        try:
            self.module.sdk.license.uninstall_license(key_id=self.key_id)
        except Exception as err:  # noqa: BLE001 - anything but "already gone" is re-raised through api_call
            # An unknown key id is answered with HTTP 400 and this message:
            # the licence is already gone, which is what an uninstall wants.
            # Any other 400 ("Uninstall License error: ...") means it is
            # still installed and is reported.
            if self.module.sdk_status_is(err, 400) and NO_ACTIVE_LICENSE_MSG in self.module.describe_api_error(err).message:
                return

            with self.module.api_call("uninstalling licence %s" % self.key_id):
                raise

    # -- state handlers -------------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        report = self.report()
        found = self.find(report)

        if found is not None:
            return {"changed": False, "license": license_result(found)}

        if self.key is None:
            self.module.fail_json(msg="licence %s is not installed; set key to install it" % self.key_id)

        what = "installing licence %s" % self.key_id
        self.module.validate_create({"key": self.key}, what)

        # Installing deactivates every other installed licence: show what is
        # replaced as the before state and, once the appliance has accepted
        # the key, say so.
        replaced = self.current(report)
        replaced_ids = [str(entry.get("keyId") or NO_KEY_ID) for entry in installed_licenses(report)]
        before = license_result(replaced) if replaced is not None else None

        if self.module.check_mode:
            predicted = self.find(self.decode()) or LicenseModel(id=self.key_id)
            self.warn_replaced(what, replaced, replaced_ids)
            after = license_result(predicted)

            return {"changed": True, "license": after, "diff": {"before": before, "after": after}}

        self.install()
        self.warn_replaced(what, replaced, replaced_ids)

        installed = self.find(self.report())

        if installed is None:
            self.module.fail_json(msg="%s: the key was accepted by the appliance but the licence is not among the installed licences" % what)

        after = license_result(installed)

        return {"changed": True, "license": after, "diff": {"before": before, "after": after}}

    def warn_replaced(self, what: str, replaced: Optional[LicenseModel], replaced_ids: List[str]) -> None:
        """Say what the install deactivated: the one installed licence, or every stacked one."""
        if replaced is None:
            return

        if len(replaced_ids) > 1:
            self.module.warn(
                "%s replaces the %d installed licences %s (the appliance ran on their stacked result: %s)"
                % (what, len(replaced_ids), ", ".join(replaced_ids), describe(replaced))
            )
        elif replaced.id != self.key_id:
            self.module.warn("%s replaces the installed licence %s (%s)" % (what, replaced.id or NO_KEY_ID, describe(replaced)))

    def ensure_absent(self) -> Dict[str, Any]:
        report = self.report()
        found = self.find(report)

        if found is None:
            return {"changed": False, "license": None}

        # found is one of these, so one entry means it is the only licence.
        if len(installed_licenses(report)) == 1:
            self.module.warn("uninstalling licence %s leaves the appliance without a licence" % (found.id or NO_KEY_ID))

        before = license_result(found)
        diff = {"before": before, "after": None}

        if self.module.check_mode:
            return {"changed": True, "license": before, "diff": diff}

        self.uninstall()

        return {"changed": True, "license": before, "diff": diff}


def main() -> None:
    module = MorpheusModule(schema, required_one_of=[["id", "key"]], supports_check_mode=True)

    manager = LicenseManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
