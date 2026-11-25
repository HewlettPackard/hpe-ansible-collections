# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written setting_backup module.

The module's behaviour (idempotency, check/diff mode) is covered by the
integration target (tests/integration/targets/setting_backup/) against a live
appliance. What is here: the module against its generated schema and the SDK's
models, and one pin per API quirk it codes around -- the refusal the PUT
answers as HTTP 200 with success:false, the empty update the API refuses, and
the clear commands that stand for a null on the two references, the refusal of
backup_appliance: true outside the master tenant (Morpheus applies it to the
master tenant's appliance backup) and the read-back check that catches a
setting the API accepted but did not apply.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Iterator
from unittest import mock

import pytest
from openapi import models as sdk_models
from openapi.utils import marshal_json

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import setting_backup_gen
from ansible_collections.hpe.morpheus.plugins.modules import setting_backup as backup_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


@pytest.fixture
def put(sdk: mock.MagicMock) -> Iterator[mock.MagicMock]:
    """The module's PUT through request_json(); the canned GET answers every read."""
    sdk.backup_settings.list_backup_settings.return_value = payloads.list_backup_settings()

    with mock.patch.object(MorpheusModule, "request_json", autospec=True) as request_json:
        request_json.return_value = {"success": True}
        yield request_json


def put_body(put: mock.MagicMock) -> Dict[str, Any]:
    assert put.call_args.args[1:] == ("PUT", "/api/backup-settings")

    return put.call_args.kwargs["body"]["backupSettings"]


def test_return_doc_matches_generated_schema():
    assert backup_module.RETURN == setting_backup_gen.RETURN_DOC


def test_every_argument_is_classified():
    """Every generated argument is either clearable or has a reason it is not, exactly once."""
    classified = backup_module.CLEARABLE_REFERENCES + list(backup_module.NOT_CLEARABLE)

    assert sorted(classified) == sorted(setting_backup_gen.ARGUMENT_SPEC)
    assert len(classified) == len(set(classified))
    assert sorted(backup_module.UPDATABLE_FIELDS) == sorted(setting_backup_gen.ARGUMENT_SPEC)


def test_wire_keys_are_the_api_attribute_names():
    """Every key the module reads or writes is one the SDK's models carry."""
    read_aliases = {field.alias for field in sdk_models.ListBackupSettingsBackupSettings.model_fields.values()}
    write_aliases = {field.alias for field in sdk_models.UpdateBackupSettingsBackupSettings.model_fields.values()}

    for key in backup_module.SCALAR_WIRE_KEYS.values():
        assert key in read_aliases and key in write_aliases
    for key in backup_module.REFERENCE_WIRE_KEYS.values():
        assert key in read_aliases and key in write_aliases
    for key in backup_module.CLEAR_COMMANDS.values():
        assert key in write_aliases


def test_null_clears_a_reference_with_the_clear_command(sdk, put, run_module):
    """The API clears a default schedule/bucket with a one-shot command, which a
    null in the task becomes; {id: 0} would be refused as unknown, so a 0 is
    refused before any call."""
    # The read-back after the PUT must show the change, or the module reports it as not applied.
    sdk.backup_settings.list_backup_settings.side_effect = [
        payloads.list_backup_settings(),
        payloads.list_backup_settings(defaultSchedule=None, defaultStorageBucket=None, retentionCount=5),
    ]

    result = run_module(backup_module.main, {"default_backup_schedule_id": None, "default_backup_storage_bucket_id": None, "retention_count": 5})

    assert result["changed"] is True
    assert put_body(put) == {"clearDefaultSchedule": True, "clearDefaultStorageBucket": True, "retentionCount": 5}

    put.reset_mock()
    sdk.backup_settings.list_backup_settings.reset_mock()
    result = run_module(backup_module.main, {"default_backup_schedule_id": 0})

    assert result["failed"] is True
    assert result["msg"] == "default_backup_schedule_id cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it"
    put.assert_not_called()
    sdk.backup_settings.list_backup_settings.assert_not_called()


def test_nothing_to_change_sends_no_request(sdk, put, run_module):
    """The API refuses an empty update ("No data provided"), so an unchanged run sends none."""
    result = run_module(backup_module.main, {"scheduled_backups": True, "default_backup_schedule_id": 3})

    assert result["changed"] is False
    put.assert_not_called()

    result = run_module(backup_module.main, {})

    assert result["changed"] is False
    put.assert_not_called()


def test_a_refusal_answered_as_http_200_is_a_failure(sdk, put, run_module):
    """An unknown schedule is refused as HTTP 200 with success:false; the envelope decides."""
    put.return_value = {"success": False, "errors": {"defaultSchedule": "Default schedule not found"}}

    result = run_module(backup_module.main, {"default_backup_schedule_id": 999999999})

    assert result["failed"] is True
    assert result["msg"] == "updating the backup settings: defaultSchedule: Default schedule not found"
    assert result["errors"] == {"defaultSchedule": "Default schedule not found"}
    assert result["api_request"]["body"] == {"backupSettings": {"defaultSchedule": {"id": 999999999}}}
    assert sdk.backup_settings.list_backup_settings.call_count == 1

    put.return_value = {"success": False, "msg": "No data provided"}
    result = run_module(backup_module.main, {"retention_count": 5})
    assert result["msg"] == "updating the backup settings: No data provided"

    # An answer without the success flag confirms nothing.
    put.return_value = {}
    result = run_module(backup_module.main, {"retention_count": 5})
    assert result["failed"] is True


def test_null_references_read_as_none():
    settings = payloads.list_backup_settings(defaultSchedule=None, defaultStorageBucket=None, retentionCount=None).backup_settings
    assert settings is not None

    model = backup_module.settings_from_api(settings)

    assert (model.default_backup_schedule_id, model.default_backup_storage_bucket_id, model.retention_count) == (None, None, None)


class TestSDKContract:
    """The wire shape the module relies on (it builds the same body by hand for request_json())."""

    def test_the_typed_request_model_marshals_the_same_body(self):
        request = sdk_models.UpdateBackupSettingsRequest(
            backup_settings=sdk_models.UpdateBackupSettingsBackupSettings(
                backups_enabled=False,
                retention_count=7,
                default_schedule=sdk_models.UpdateBackupSettingsDefaultSchedule(id=3),
                clear_default_storage_bucket=True,
            )
        )
        changes = {"scheduled_backups": False, "retention_count": 7, "default_backup_schedule_id": 3, "default_backup_storage_bucket_id": None}
        body = {"backupSettings": backup_module.payload(changes)}

        assert json.loads(marshal_json(request, sdk_models.UpdateBackupSettingsRequest)) == body

    def test_the_response_model_drops_the_refusal_errors(self):
        # Why the PUT goes through request_json(): the generated response model
        # keeps only `success`. Fails once the spec models the errors/msg.
        response = sdk_models.UpdateBackupSettingsResponse.model_validate({"success": False, "errors": {"defaultSchedule": "x"}, "msg": "m"})

        assert response.model_dump(by_alias=True) == {"success": False}


# -- backup_appliance and the master tenant ------------------------------------
#
# Morpheus keeps one appliance backup for the whole appliance and reports it to
# each tenant as that tenant's own: another tenant's backup_appliance: true is
# accepted (HTTP 200, success true) but applied to the master tenant's backup,
# which the tenant then reads as false; its false is ignored.


def test_backup_appliance_true_is_refused_outside_the_master_tenant(sdk, put, run_module):
    """A true that would be sent is refused before any PUT, in check mode too."""
    sdk.backup_settings.list_backup_settings.return_value = payloads.list_backup_settings(backupAppliance=False)
    sdk.authentication.whoami.return_value = payloads.whoami(is_master_account=False)

    for check_mode in (False, True):
        result = run_module(backup_module.main, {"backup_appliance": True, "retention_count": 5}, check_mode=check_mode)

        assert result["failed"] is True
        assert result["msg"].startswith("updating the backup settings: backup_appliance can only be set to true by the master tenant")
        put.assert_not_called()


def test_backup_appliance_false_and_other_settings_need_no_tenancy_check(sdk, put, run_module):
    """false is harmless (a tenant that does not own the appliance backup reads false), so no whoami."""
    sdk.backup_settings.list_backup_settings.side_effect = [
        payloads.list_backup_settings(backupAppliance=True),
        payloads.list_backup_settings(backupAppliance=False, retentionCount=5),
    ]

    result = run_module(backup_module.main, {"backup_appliance": False, "retention_count": 5})

    assert result["changed"] is True
    assert put_body(put) == {"backupAppliance": False, "retentionCount": 5}
    sdk.authentication.whoami.assert_not_called()


def test_backup_appliance_true_from_the_master_tenant_is_sent(sdk, put, run_module):
    sdk.backup_settings.list_backup_settings.side_effect = [
        payloads.list_backup_settings(backupAppliance=False),
        payloads.list_backup_settings(backupAppliance=True),
    ]
    sdk.authentication.whoami.return_value = payloads.whoami(is_master_account=True)

    result = run_module(backup_module.main, {"backup_appliance": True})

    assert result["changed"] is True
    assert put_body(put) == {"backupAppliance": True}
    assert result["setting_backup"]["backup_appliance"] is True


def test_tenancy_check_fails_open_and_the_read_back_decides(sdk, put, run_module):
    """whoami failing is a warning, not a refusal; a true the appliance then did not apply fails the task."""
    sdk.backup_settings.list_backup_settings.side_effect = [
        payloads.list_backup_settings(backupAppliance=False),
        payloads.list_backup_settings(backupAppliance=False),
    ]
    sdk.authentication.whoami.side_effect = payloads.api_error("whoami", 500, "Internal Server Error", method="GET", path="/api/whoami")

    result = run_module(backup_module.main, {"backup_appliance": True})

    assert result["failed"] is True
    assert put_body(put) == {"backupAppliance": True}
    assert result["msg"].startswith("updating the backup settings: the appliance accepted the update but did not apply backup_appliance")
    assert "master tenant" in result["msg"]
    assert result["not_applied"] == {"backup_appliance": {"requested": True, "reported": False}}


def test_a_setting_that_did_not_take_fails_with_both_values(sdk, put, run_module):
    """Any sent setting the read-back contradicts is reported, not just backup_appliance."""
    sdk.backup_settings.list_backup_settings.side_effect = [
        payloads.list_backup_settings(retentionCount=21),
        payloads.list_backup_settings(retentionCount=21),
    ]

    result = run_module(backup_module.main, {"retention_count": 7})

    assert result["failed"] is True
    assert result["msg"] == "updating the backup settings: the appliance accepted the update but did not apply retention_count"
    assert result["not_applied"] == {"retention_count": {"requested": 7, "reported": 21}}
    sdk.authentication.whoami.assert_not_called()


def test_retention_count_below_one_is_refused_before_any_request(sdk, put, run_module):
    """The schema's CONSTRAINTS: Morpheus stores a 0 but treats it as unset where it reads the retention."""
    for value in (0, -3):
        result = run_module(backup_module.main, {"retention_count": value})

        assert result["failed"] is True
        assert result["msg"] == "retention_count must be at least 1, got %d" % value

    put.assert_not_called()
    sdk.backup_settings.list_backup_settings.assert_not_called()


def test_check_mode_predicts_the_changes_without_a_request(sdk, put, run_module):
    """Check mode: the diff is the current settings with the changes applied -- a clear as None -- and no PUT."""
    result = run_module(backup_module.main, {"default_backup_schedule_id": None, "retention_count": 7, "create_backups": True}, check_mode=True)

    assert result["changed"] is True
    put.assert_not_called()
    assert sdk.backup_settings.list_backup_settings.call_count == 1

    before = payloads.BACKUP_SETTINGS
    assert result["diff"]["before"]["default_backup_schedule_id"] == before["defaultSchedule"]["id"]
    assert result["diff"]["before"]["retention_count"] == before["retentionCount"]
    assert result["diff"]["after"]["default_backup_schedule_id"] is None
    assert result["diff"]["after"]["retention_count"] == 7
    # create_backups is already true on the appliance: not a change, so not in the diff's "after" as one.
    assert result["diff"]["after"]["create_backups"] is True
    assert result["setting_backup"] == result["diff"]["after"]

    # Unchanged keys carry the current values through.
    for key in ("scheduled_backups", "backup_appliance", "default_backup_storage_bucket_id"):
        assert result["diff"]["after"][key] == result["diff"]["before"][key]
