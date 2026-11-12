#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: setting_backup
short_description: Manage the Morpheus backup settings
version_added: 0.1.0
description:
  - Configure the backup settings of an HPE Morpheus appliance -
    whether backups are scheduled for provisioned instances, whether Morpheus
    configures instances for backups, whether the appliance database is backed
    up, the default backup schedule and storage bucket, and how many successful
    backups to retain.
  - The settings are a singleton. They always exist and cannot be deleted, so
    there is nothing to create or remove and the module has no C(state)
    argument; every run reads them, sends the attributes that differ and reads
    them back.
  - Arguments that are omitted leave the corresponding setting unchanged, and
    only the attributes that differ are sent to the API. When nothing differs
    no request is sent. A setting the API accepts but does not apply fails the
    task, naming the setting and the value the appliance reports.
  - Most of the settings are appliance-wide, one value shared by every tenant
    whose role grants the backup-settings permission; O(default_backup_storage_bucket_id)
    is per tenant; O(backup_appliance) is the master tenant's (see the notes).
  - Set O(default_backup_schedule_id) or O(default_backup_storage_bucket_id) to
    V(0) to clear it (the module sends the API's C(clearDefaultSchedule) or
    C(clearDefaultStorageBucket) command). O(retention_count) cannot be cleared
    - the API ignores a null retention - and must be 1 or more, because
    Morpheus would store a V(0) but treats it as unset where it reads the
    retention.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.setting_backup_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.setting_backup_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - Setting O(backup_appliance=true) makes Morpheus create a backup job for the
    appliance database. There is one appliance backup for the whole appliance
    and the master tenant manages it. Morpheus accepts the setting from any
    tenant but, for a tenant other than the master, applies V(true) to the
    master tenant's appliance backup (which that tenant then reads as V(false))
    and ignores V(false), so the module refuses O(backup_appliance=true) when
    the authenticated user is not in the master tenant. When it cannot determine
    the tenant it warns, sends the setting, and checks the result.
  - The Terraform resource's deprecated C(retention_days) is the same setting as
    O(retention_count) and has no counterpart here.
  - The appliance validates the default schedule and storage bucket - the
    schedule must exist and the bucket must be one of the tenant's - and a
    refusal fails the task with the appliance's message.
'''

EXAMPLES = r'''
- name: Schedule instance backups and keep the last 14
  hpe.morpheus.setting_backup:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    scheduled_backups: true
    create_backups: true
    retention_count: 14

- name: Point the backups at a schedule and a storage bucket
  hpe.morpheus.setting_backup:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    default_backup_schedule_id: 3
    default_backup_storage_bucket_id: 7

- name: Clear the default schedule and storage bucket
  hpe.morpheus.setting_backup:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    default_backup_schedule_id: 0
    default_backup_storage_bucket_id: 0
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.setting_backup_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
setting_backup:
  description:
    - The setting_backup object.
  returned: success
  type: dict
  contains:
    backup_appliance:
      description:
        - >-
          Whether a backup is created for the Morpheus appliance database. There is one appliance
          backup for the whole appliance and the master tenant manages it; only the master tenant
          can set this to true, and other tenants read it as false.
      returned: success
      type: bool
    create_backups:
      description:
        - >-
          Whether Morpheus automatically configures instances for manual or scheduled backups.
          Appliance-wide: one value shared by every tenant.
      returned: success
      type: bool
    default_backup_schedule_id:
      description:
        - >-
          The ID of the execute schedule used as the default backup schedule. Appliance-wide: one
          value shared by every tenant.
      returned: success
      type: int
    default_backup_storage_bucket_id:
      description:
        - >-
          The ID of the storage bucket used as the default backup target. Per tenant, chosen from
          the tenant's own storage buckets.
      returned: success
      type: int
    retention_count:
      description:
        - >-
          The number of successful backups to retain (1 or more). Appliance-wide: one value shared
          by every tenant.
      returned: success
      type: int
    scheduled_backups:
      description:
        - >-
          Whether automatic backups are scheduled for provisioned instances. Appliance-wide: one
          value shared by every tenant.
      returned: success
      type: bool
'''

from typing import TYPE_CHECKING, Any, Dict

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_instance as mi
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import setting_backup_gen as schema

if TYPE_CHECKING:
    # Type checking only: lets pyright verify every SDK attribute used below
    # against the generated models.
    from openapi import models as sdk_models

SettingBackupModel = schema.SettingBackupModel

SETTINGS_PATH = "/api/backup-settings"

# Flags and the retention: each argument's key in the backupSettings object,
# the same in the GET and the PUT.
SCALAR_WIRE_KEYS: Dict[str, str] = {
    "backup_appliance": "backupAppliance",
    "create_backups": "createBackups",
    "retention_count": "retentionCount",
    "scheduled_backups": "backupsEnabled",
}

# References: read as <key>.id, written as <key>: {id}, cleared with the
# one-shot command (the API's clear; {id: 0} would be refused as unknown).
REFERENCE_WIRE_KEYS: Dict[str, str] = {
    "default_backup_schedule_id": "defaultSchedule",
    "default_backup_storage_bucket_id": "defaultStorageBucket",
}

CLEAR_COMMANDS: Dict[str, str] = {
    "default_backup_schedule_id": "clearDefaultSchedule",
    "default_backup_storage_bucket_id": "clearDefaultStorageBucket",
}

# Clearable with 0 (the collection's convention for integer references).
CLEARABLE_REFERENCES = list(REFERENCE_WIRE_KEYS)

# Every other argument, with the reason it cannot be cleared.
NOT_CLEARABLE: Dict[str, str] = {
    "backup_appliance": "a flag: false is its unset value",
    "create_backups": "a flag: false is its unset value",
    "scheduled_backups": "a flag: false is its unset value",
    "retention_count": "the API ignores a null retentionCount, and 0 is refused (CONSTRAINTS: at least 1)",
}

UPDATABLE_FIELDS = list(SCALAR_WIRE_KEYS) + CLEARABLE_REFERENCES

# Why backup_appliance: true is refused from a tenant other than the master,
# and why a true that was sent anyway (the tenancy could not be determined)
# reads back false.
BACKUP_APPLIANCE_TENANCY = (
    "backup_appliance can only be set to true by the master tenant. Morpheus keeps one appliance "
    "backup for the whole appliance and manages it for the master tenant only: another tenant's "
    "request to enable it is accepted but applied to the master tenant's appliance backup, which "
    "that tenant then reads as false, and its request to disable it is ignored. Set backup_appliance "
    "from the master tenant, or leave it unset."
)


def reference_id(value: Any) -> Any:
    """The id of a nested {id, ...} object the API reports, or None for null/absent."""
    value = unset_to_none(value)

    if value is None:
        return None

    return unset_to_none(value.id)


def settings_from_api(api: sdk_models.ListBackupSettingsBackupSettings) -> SettingBackupModel:
    """Map the SDK's backup-settings response model to the generated model."""
    return SettingBackupModel(
        backup_appliance=unset_to_none(api.backup_appliance),
        create_backups=unset_to_none(api.create_backups),
        default_backup_schedule_id=reference_id(api.default_schedule),
        default_backup_storage_bucket_id=reference_id(api.default_storage_bucket),
        retention_count=unset_to_none(api.retention_count),
        scheduled_backups=unset_to_none(api.backups_enabled),
    )


def normalize_desired(desired: SettingBackupModel) -> SettingBackupModel:
    """Apply the playbook's clear convention: 0 means "no reference"."""
    for name in CLEARABLE_REFERENCES:
        if getattr(desired, name) == 0:
            setattr(desired, name, None)

    return desired


def payload(changes: Dict[str, Any]) -> Dict[str, Any]:
    """The backupSettings object of the PUT body: just the keys that change.

    The appliance binds only the keys present. A reference goes as {id}; a
    cleared one as its clear command.
    """
    body: Dict[str, Any] = {}

    for name, value in changes.items():
        if name in SCALAR_WIRE_KEYS:
            body[SCALAR_WIRE_KEYS[name]] = value
        elif value is None:
            body[CLEAR_COMMANDS[name]] = True
        else:
            body[REFERENCE_WIRE_KEYS[name]] = {"id": value}

    return body


def refusal_message(response: Any) -> str:
    """Why the API refused an update it answered without success:true.

    The appliance's msg when it sends one, else its validation errors as
    "<field>: <text>" in field order, else a fixed text.
    """
    if not isinstance(response, dict):
        return "the API answered without a success envelope"

    msg = response.get("msg")
    if msg:
        return str(msg)

    errors = response.get("errors")
    if isinstance(errors, dict) and errors:
        return "; ".join("%s: %s" % (key, value) for key, value in sorted(errors.items()))

    return "the API refused the update without giving a reason"


class SettingBackupManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params

        # The schema's CONSTRAINTS (retention_count >= 1): Morpheus stores any
        # value and treats 0 as unset where it reads the retention (the
        # appliance backup job falls back to 10), so 0 and negatives are
        # refused rather than stored.
        problems = mi.check_constraints(module.params, schema.CONSTRAINTS)
        if problems:
            module.fail_json(msg="; ".join(problems))

        self.desired = normalize_desired(SettingBackupModel.from_dict(module.params))

    def read(self) -> SettingBackupModel:
        with self.module.api_call("reading the backup settings"):
            response = self.module.sdk.backup_settings.list_backup_settings()

        settings = unset_to_none(response.backup_settings)

        if settings is None:
            self.module.fail_json(msg="reading the backup settings: the API returned no backupSettings object")

        return settings_from_api(settings)

    def changes(self, current: SettingBackupModel) -> Dict[str, Any]:
        """Settings the playbook gives a value different from the appliance's."""
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if self.params.get(name) is None:
                continue

            if getattr(self.desired, name) != getattr(current, name):
                changed[name] = getattr(self.desired, name)

        return changed

    def refuse_backup_appliance_outside_master(self, changes: Dict[str, Any]) -> None:
        """Refuse backup_appliance: true from a tenant that is not the master tenant.

        Morpheus keeps one appliance backup for the whole appliance and reports
        it to each tenant as that tenant's own. Another tenant's true is
        accepted (HTTP 200, success true) but applied to the master tenant's
        appliance backup, which the tenant then reads as false; its false is
        ignored. Sending true would change the master tenant's backup and fail
        the read-back check, so it is refused first. Only a true that would be
        sent is checked (false is harmless: a tenant that does not own the
        appliance backup reads false and has nothing to change). When the
        tenancy cannot be determined the check fails open with a warning and
        check_applied reports what the appliance did.
        """
        if changes.get("backup_appliance") is not True:
            return

        what = "updating the backup settings"

        try:
            whoami = self.module.sdk.authentication.whoami()
        except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.warn(
                "%s: could not determine whether the tenant is the master tenant (%s); "
                "backup_appliance will be checked after the change" % (what, err)
            )
            return

        # isMasterAccount is only serialised when true.
        if not unset_to_none(whoami.is_master_account):
            self.module.fail_json(msg="%s: %s" % (what, BACKUP_APPLIANCE_TENANCY))

    def check_applied(self, changes: Dict[str, Any], after: SettingBackupModel) -> None:
        """Fail when a setting that was sent reads back with another value.

        Morpheus answers an update it accepts but does not act on with
        success: true -- backup_appliance from a tenant that is not the master
        tenant is the known case -- so the read-back decides.
        """
        not_applied = {
            name: value for name, value in changes.items() if getattr(after, name) != value
        }

        if not not_applied:
            return

        names = ", ".join(sorted(not_applied))
        msg = "updating the backup settings: the appliance accepted the update but did not apply %s" % names

        if "backup_appliance" in not_applied:
            msg += ". " + BACKUP_APPLIANCE_TENANCY

        self.module.fail_json(
            msg=msg,
            not_applied={name: {"requested": value, "reported": getattr(after, name)} for name, value in not_applied.items()},
            setting_backup=after.to_dict(omit_none=False),
        )

    def update(self, changes: Dict[str, Any]) -> SettingBackupModel:
        """PUT the changes and read the settings back.

        The PUT goes through request_json(): the generated response model
        keeps only `success` and drops the errors and msg of a refusal, which
        the appliance answers as HTTP 200 with success:false (an unknown
        schedule or bucket), so the envelope decides and the message comes
        from the raw body.
        """
        body = {"backupSettings": payload(changes)}

        with self.module.api_call("updating the backup settings"):
            response = self.module.request_json("PUT", SETTINGS_PATH, body=body)

        if not isinstance(response, dict) or response.get("success") is not True:
            result: Dict[str, Any] = {
                "msg": "updating the backup settings: %s" % refusal_message(response),
                "status_code": 200,
                "api_request": {"method": "PUT", "url": self.params["api_url"].rstrip("/") + SETTINGS_PATH, "body": body},
            }

            if isinstance(response, dict):
                errors = response.get("errors")
                if isinstance(errors, dict) and errors:
                    result["errors"] = errors
                result["body"] = response

            self.module.fail_json(**result)

        return self.read()

    def ensure_present(self) -> Dict[str, Any]:
        current = self.read()
        changes = self.changes(current)
        before = current.to_dict(omit_none=False)

        # Never an empty PUT: the API refuses one ("No data provided").
        if not changes:
            return {"changed": False, "setting_backup": before}

        # Read-only, so check mode refuses what the real run would refuse.
        self.refuse_backup_appliance_outside_master(changes)

        if self.module.check_mode:
            after = {**before, **changes}
        else:
            read_back = self.update(changes)
            self.check_applied(changes, read_back)
            after = read_back.to_dict(omit_none=False)

        return {"changed": True, "setting_backup": after, "diff": {"before": before, "after": after}}


def main() -> None:
    # A singleton: the generated schema has no state argument, so every run
    # is ensure_present().
    module = MorpheusModule(schema, supports_check_mode=True)

    module.exit_json(**SettingBackupManager(module).ensure_present())


if __name__ == "__main__":
    main()
