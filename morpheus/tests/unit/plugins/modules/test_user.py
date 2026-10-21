# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from typing import Any, Dict
from unittest import mock

import httpx
from openapi import models as sdk_models
from openapi.utils import marshal_json

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import user_gen
from ansible_collections.hpe.morpheus.plugins.modules import user as user_module
from ansible_collections.hpe.morpheus.tests.unit import payloads
from ansible_collections.hpe.morpheus.tests.unit.conftest import AUTH_ARGS

BASE_ARGS = {
    "username": "jdoe",
    "email": "jdoe@example.com",
    "password": "Secret123!",
    "role_ids": [3],
}


def existing_user(sdk: mock.MagicMock, **fields: Any) -> None:
    """Make jdoe (with ``fields`` overridden) the user the lookup finds, by username or by id."""
    sdk.users.list_users.return_value = payloads.list_users(payloads.user(**fields))
    sdk.users.get_user.return_value = payloads.get_user(**fields)


def updated_user(sdk: mock.MagicMock, **fields: Any) -> None:
    """Make the read-back after the PUT return jdoe with ``fields`` overridden; call after existing_user()."""
    sdk.users.get_user.side_effect = [sdk.users.get_user.return_value, payloads.get_user(**fields)]


def post_body(sdk: mock.MagicMock) -> Dict[str, Any]:
    """The user payload the module handed to add_user."""
    return sdk.users.add_user.call_args.kwargs["body"]["user"]


def put_body(sdk: mock.MagicMock) -> Dict[str, Any]:
    """The user payload the module handed to update_user."""
    return sdk.users.update_user.call_args.kwargs["user"]


def test_return_doc_matches_generated_schema():
    assert user_module.RETURN.strip() == user_gen.RETURN_DOC.strip()


class TestCreate:
    def test_creates_when_missing(self, sdk, run_module):
        sdk.users.list_users.return_value = payloads.list_users()
        sdk.users.add_user.return_value = payloads.add_user(id=100, accountId=7)
        sdk.users.get_user.return_value = payloads.get_user(id=100, accountId=7, firstName="Jane", linuxUsername="jane")

        result = run_module(user_module.main, {**BASE_ARGS, "first_name": "Jane", "linux_username": "jane", "linux_password": "lx!", "tenant_id": 7})

        assert result["changed"] is True
        assert result["user"]["username"] == "jdoe"
        assert result["user"]["id"] == 100
        assert result["user"]["tenant_id"] == 7
        assert "password" not in result["user"]
        assert result["diff"]["before"] is None

        sdk.users.list_users.assert_called_once_with(username="jdoe", max=100, account_id=7)
        sdk.users.add_user.assert_called_once_with(
            body={
                "user": {
                    "username": "jdoe",
                    "email": "jdoe@example.com",
                    "password": "Secret123!",
                    "roles": [{"id": 3}],
                    "first_name": "Jane",
                    "linux_username": "jane",
                    "linux_password": "lx!",
                    "receive_notifications": True,
                }
            },
            account_id=7,
        )
        sdk.users.get_user.assert_called_once_with(id=100)

    def test_create_applies_spec_defaults(self, sdk, run_module):
        sdk.users.list_users.return_value = payloads.list_users()
        sdk.users.add_user.return_value = payloads.add_user()
        sdk.users.get_user.return_value = payloads.get_user()

        run_module(user_module.main, BASE_ARGS)

        assert post_body(sdk)["receive_notifications"] is True

    def test_create_check_mode(self, sdk, run_module):
        sdk.users.list_users.return_value = payloads.list_users()

        result = run_module(user_module.main, BASE_ARGS, check_mode=True)

        assert result["changed"] is True
        assert result["user"]["username"] == "jdoe"
        assert result["user"]["id"] is None
        sdk.users.add_user.assert_not_called()

    def test_create_requires_create_fields(self, sdk, run_module):
        sdk.users.list_users.return_value = payloads.list_users()

        result = run_module(user_module.main, {"username": "jdoe", "email": "jdoe@example.com"})

        assert result["failed"] is True
        assert result["msg"] == "creating user 'jdoe': the following arguments are required to create it: password, role_ids"
        sdk.users.add_user.assert_not_called()

    def test_id_not_found_does_not_create(self, sdk, run_module):
        sdk.users.get_user.side_effect = payloads.api_error("get_user", 404, "User not found")

        result = run_module(user_module.main, {**BASE_ARGS, "id": 999})

        assert result["failed"] is True
        assert "999 not found" in result["msg"]
        sdk.users.add_user.assert_not_called()


class TestIdempotency:
    def test_no_change_when_in_sync(self, sdk, run_module):
        existing_user(sdk, firstName="Jane")

        result = run_module(user_module.main, {**BASE_ARGS, "first_name": "Jane"})

        assert result["changed"] is False
        assert result["user"]["id"] == 100
        assert "diff" not in result
        sdk.users.update_user.assert_not_called()

    def test_omitted_arguments_are_left_alone(self, sdk, run_module):
        existing_user(sdk, firstName="Jane", lastName="Doe", roles=[{"id": 3}, {"id": 5}], receiveNotifications=False)

        result = run_module(user_module.main, {"username": "jdoe", "email": "jdoe@example.com", "password": "x", "role_ids": [5, 3]})

        assert result["changed"] is False
        assert result["user"]["first_name"] == "Jane"
        assert result["user"]["role_ids"] == [3, 5]
        # receive_notifications has a spec default of true, but an omitted
        # argument must not change an existing user's false.
        assert result["user"]["receive_notifications"] is False
        sdk.users.update_user.assert_not_called()

    def test_read_by_id_only_is_not_a_change(self, sdk, run_module):
        existing_user(sdk, receiveNotifications=False)

        result = run_module(user_module.main, {"id": 100})

        assert result["changed"] is False
        sdk.users.list_users.assert_not_called()
        sdk.users.update_user.assert_not_called()

    def test_partial_update_by_id_needs_no_create_fields(self, sdk, run_module):
        existing_user(sdk, username="someone")
        updated_user(sdk, username="someone", email="someone@example.com")

        result = run_module(user_module.main, {"id": 100, "email": "someone@example.com"})

        assert result["changed"] is True
        # The API binds only the keys present: nothing but the change is sent.
        sdk.users.update_user.assert_called_once_with(id=100, user={"email": "someone@example.com"})

    def test_ambiguous_username_fails(self, sdk, run_module):
        sdk.users.list_users.return_value = payloads.list_users(payloads.user(id=100), payloads.user(id=101))

        result = run_module(user_module.main, BASE_ARGS)

        assert result["failed"] is True
        assert "2 users match" in result["msg"]
        assert result["ids"] == [100, 101]
        sdk.users.get_user.assert_not_called()


class TestUpdate:
    def test_updates_changed_fields_only(self, sdk, run_module):
        existing_user(sdk, firstName="Jane")
        updated_user(sdk, firstName="Jane", email="new@example.com", roles=[{"id": 3}, {"id": 4}])

        result = run_module(user_module.main, {**BASE_ARGS, "email": "new@example.com", "role_ids": [3, 4], "first_name": "Jane"})

        assert result["changed"] is True
        assert result["user"]["email"] == "new@example.com"
        assert result["user"]["role_ids"] == [3, 4]
        assert result["diff"]["before"]["email"] == "jdoe@example.com"
        assert result["diff"]["after"]["email"] == "new@example.com"

        sdk.users.update_user.assert_called_once_with(id=100, user={"email": "new@example.com", "roles": [{"id": 3}, {"id": 4}]})
        sdk.roles.get_role.assert_not_called()

    def test_update_check_mode(self, sdk, run_module):
        existing_user(sdk)

        result = run_module(user_module.main, {**BASE_ARGS, "email": "new@example.com"}, check_mode=True)

        assert result["changed"] is True
        assert result["user"]["email"] == "new@example.com"
        sdk.users.update_user.assert_not_called()

    def test_clears_nullable_values(self, sdk, run_module):
        existing_user(sdk, lastName="Doe", linuxKeyPairId=12)
        updated_user(sdk)

        result = run_module(user_module.main, {**BASE_ARGS, "last_name": "", "linux_key_pair_id": 0})

        assert result["changed"] is True
        assert put_body(sdk)["last_name"] is None
        assert put_body(sdk)["linux_key_pair_id"] is None
        assert result["user"]["last_name"] is None
        assert result["user"]["linux_key_pair_id"] is None

    def test_password_not_sent_by_default(self, sdk, run_module):
        existing_user(sdk)
        updated_user(sdk, email="new@example.com")

        result = run_module(user_module.main, {**BASE_ARGS, "email": "new@example.com"})

        assert result["changed"] is True
        assert "password" not in put_body(sdk)

    def test_update_password_always(self, sdk, run_module):
        existing_user(sdk)
        updated_user(sdk)

        result = run_module(user_module.main, {**BASE_ARGS, "update_password": "always", "windows_password": "w!"})

        assert result["changed"] is True
        assert put_body(sdk)["password"] == "Secret123!"
        assert put_body(sdk)["windows_password"] == "w!"
        assert result["diff"]["after"]["password"] == "<updated>"
        assert "password" not in result["user"]

    def test_failed_put_is_reported(self, sdk, run_module):
        existing_user(sdk)
        sdk.users.update_user.side_effect = payloads.api_error("update_user", 500, "Internal Server Error", method="PUT", path="/api/users/100")

        result = run_module(user_module.main, {**BASE_ARGS, "email": "new@example.com"})

        assert result["failed"] is True
        assert result["status_code"] == 500
        assert result["msg"] == "updating user 'jdoe': Internal Server Error (HTTP 500 from PUT /api/users/100)"
        assert result["api_request"] == {"method": "PUT", "url": "https://morpheus.test/api/users/100"}
        # No second read to second-guess the API's answer.
        sdk.users.get_user.assert_called_once()

    def test_rejected_put_is_reported(self, sdk, run_module):
        existing_user(sdk)
        sdk.users.update_user.side_effect = payloads.api_error(
            "update_user", 400, "Validation failed", errors={"username": "must be unique"}, method="PUT", path="/api/users/100"
        )

        result = run_module(user_module.main, {"id": 100, "username": "taken"})

        assert result["failed"] is True
        assert result["status_code"] == 400
        assert result["msg"] == "updating user 'jdoe': Validation failed (HTTP 400 from PUT /api/users/100)"
        # The SDK's error models have no fields for the per-parameter errors;
        # they are recovered from the raw body.
        assert result["errors"] == {"username": "must be unique"}

    def test_rejected_put_without_a_message_reports_the_errors(self, sdk, run_module):
        # Some endpoints answer validation failures with errors only: the
        # message is built from them rather than echoing the raw body.
        existing_user(sdk)
        sdk.users.update_user.side_effect = payloads.api_error(
            "update_user",
            400,
            None,
            errors={"email": "is not a valid email address", "username": "must be unique"},
            method="PUT",
            path="/api/users/100",
        )

        result = run_module(user_module.main, {"id": 100, "username": "taken"})

        assert result["failed"] is True
        assert result["msg"] == (
            "updating user 'jdoe': email: is not a valid email address; username: must be unique (HTTP 400 from PUT /api/users/100)"
        )
        assert result["errors"] == {"email": "is not a valid email address", "username": "must be unique"}

    def test_failure_without_errors_omits_them(self, sdk, run_module):
        existing_user(sdk)
        sdk.users.update_user.side_effect = payloads.api_error("update_user", 500, "Internal Server Error")

        result = run_module(user_module.main, {"id": 100, "username": "taken"})

        assert result["failed"] is True
        assert "errors" not in result
        assert "body" in result

    def test_failure_with_an_unexpected_errors_shape_is_still_reported(self, sdk, run_module):
        # errors is documented as an object; the SDK's error model cannot
        # even parse anything else, so it only ever reaches the module through
        # the raw body, where it is left alone rather than tripping the error
        # handling itself.
        existing_user(sdk)
        sdk.users.update_user.side_effect = payloads.api_error(
            "update_user", 400, body={"success": False}, raw_body={"success": False, "errors": ["username must be unique"]}
        )

        result = run_module(user_module.main, {"id": 100, "username": "taken"})

        assert result["failed"] is True
        assert result["status_code"] == 400
        assert result["msg"].startswith("updating user 'jdoe': ")
        assert "username must be unique" in result["body"]
        assert "errors" not in result

    def test_clears_os_usernames_with_empty_strings(self, sdk, run_module):
        # The API answers an explicit null for these two with HTTP 500; "" clears them.
        existing_user(sdk, linuxUsername="lin", windowsUsername="win")
        updated_user(sdk)

        result = run_module(user_module.main, {**BASE_ARGS, "linux_username": "", "windows_username": ""})

        assert result["changed"] is True
        sdk.users.update_user.assert_called_once_with(id=100, user={"linux_username": "", "windows_username": ""})
        assert result["user"]["linux_username"] is None
        assert result["user"]["windows_username"] is None

    def test_os_username_values_are_sent_verbatim(self, sdk, run_module):
        existing_user(sdk)
        updated_user(sdk, linuxUsername="torvalds")

        run_module(user_module.main, {"id": 100, "linux_username": "torvalds"})

        sdk.users.update_user.assert_called_once_with(id=100, user={"linux_username": "torvalds"})

    def test_tenant_change_is_rejected(self, sdk, run_module):
        existing_user(sdk, accountId=2)

        result = run_module(user_module.main, {"id": 100, "tenant_id": 1, "email": "new@example.com"})

        assert result["failed"] is True
        assert "immutable" in result["msg"]
        sdk.users.update_user.assert_not_called()

    def test_username_lookup_is_tenant_scoped(self, sdk, run_module):
        # jdoe exists only in tenant 2: the tenant-scoped listing finds
        # nothing, so the module creates jdoe in tenant 1.
        sdk.users.list_users.return_value = payloads.list_users()
        sdk.users.add_user.return_value = payloads.add_user(id=101, accountId=1)
        sdk.users.get_user.return_value = payloads.get_user(id=101, accountId=1)

        result = run_module(user_module.main, {**BASE_ARGS, "tenant_id": 1})

        assert result["changed"] is True
        assert result["user"]["id"] == 101
        assert result["user"]["tenant_id"] == 1
        sdk.users.list_users.assert_called_once_with(username="jdoe", max=100, account_id=1)
        assert sdk.users.add_user.call_args.kwargs["account_id"] == 1


class TestRoles:
    def test_roles_are_not_sent_when_omitted(self, sdk, run_module):
        existing_user(sdk, roles=[{"id": 3}, {"id": 5}])
        updated_user(sdk, email="new@example.com", roles=[{"id": 3}, {"id": 5}])

        result = run_module(user_module.main, {"id": 100, "email": "new@example.com"})

        assert result["changed"] is True
        assert "roles" not in put_body(sdk)
        sdk.roles.get_role.assert_not_called()

    def test_extra_roles_are_left_in_place(self, sdk, run_module):
        # role_ids lists the roles the user must hold; the module never removes one.
        existing_user(sdk, roles=[{"id": 3}, {"id": 5}])

        result = run_module(user_module.main, {**BASE_ARGS, "role_ids": [3]})

        assert result["changed"] is False
        assert result["user"]["role_ids"] == [3, 5]
        sdk.users.update_user.assert_not_called()
        sdk.roles.get_role.assert_not_called()

    def test_missing_role_is_added_to_the_held_ones(self, sdk, run_module):
        existing_user(sdk, roles=[{"id": 3}, {"id": 9}])
        updated_user(sdk, roles=[{"id": 3}, {"id": 4}, {"id": 9}])
        sdk.roles.get_role.side_effect = lambda id: payloads.get_role(role_id=id)

        result = run_module(user_module.main, {"id": 100, "role_ids": [4]})

        assert result["changed"] is True
        # The API replaces the roles with the list it is given, so the held ones are re-sent.
        sdk.users.update_user.assert_called_once_with(id=100, user={"roles": [{"id": 3}, {"id": 4}, {"id": 9}]})
        assert result["diff"]["after"]["role_ids"] == [3, 4, 9]
        assert result["user"]["role_ids"] == [3, 4, 9]
        # Only the held roles that are not in role_ids are checked for being a tenant copy.
        assert sorted(call.kwargs["id"] for call in sdk.roles.get_role.call_args_list) == [3, 9]

    def test_tenant_copy_of_a_master_role_counts_as_that_role(self, sdk, run_module):
        # A sub-tenant user given master role 5 holds the tenant's copy (57) of it.
        existing_user(sdk, accountId=7, roles=[{"id": 57}])
        sdk.roles.get_role.return_value = payloads.get_role(57, parent_role_id=5)

        result = run_module(user_module.main, {"id": 100, "role_ids": [5]})

        assert result["changed"] is False
        sdk.roles.get_role.assert_called_once_with(id=57)
        sdk.users.update_user.assert_not_called()

    def test_role_lookup_failure_is_reported(self, sdk, run_module):
        existing_user(sdk, roles=[{"id": 57}])
        sdk.roles.get_role.side_effect = payloads.api_error("get_role", 403, "Forbidden", path="/api/roles/57")

        result = run_module(user_module.main, {"id": 100, "role_ids": [5]})

        assert result["failed"] is True
        assert result["msg"] == "reading role 57: Forbidden (HTTP 403 from GET /api/roles/57)"
        sdk.users.update_user.assert_not_called()

    def test_unknown_held_role_is_not_a_copy(self, sdk, run_module):
        existing_user(sdk, roles=[{"id": 57}])
        updated_user(sdk, roles=[{"id": 5}, {"id": 57}])
        sdk.roles.get_role.side_effect = payloads.api_error("get_role", 404, "Role not found")

        result = run_module(user_module.main, {"id": 100, "role_ids": [5]})

        assert result["changed"] is True
        sdk.users.update_user.assert_called_once_with(id=100, user={"roles": [{"id": 5}, {"id": 57}]})

    def test_empty_role_ids_is_rejected(self, sdk, run_module):
        result = run_module(user_module.main, {"id": 100, "role_ids": []})

        assert result["failed"] is True
        assert result["msg"] == "role_ids must list at least one role"
        sdk.users.get_user.assert_not_called()


class TestRequirePasswordChange:
    def test_on_create(self, sdk, run_module):
        sdk.users.list_users.return_value = payloads.list_users()
        sdk.users.add_user.return_value = payloads.add_user(passwordExpired=True)
        sdk.users.get_user.return_value = payloads.get_user(passwordExpired=True)

        result = run_module(user_module.main, {**BASE_ARGS, "require_password_change": True})

        assert post_body(sdk)["password_expired"] is True
        assert result["user"]["password_expired"] is True
        # Never read back, so never returned.
        assert "require_password_change" not in result["user"]

    def test_create_check_mode_predicts_the_expiry(self, sdk, run_module):
        sdk.users.list_users.return_value = payloads.list_users()

        result = run_module(user_module.main, {**BASE_ARGS, "require_password_change": True}, check_mode=True)

        assert result["user"]["password_expired"] is True
        assert result["diff"]["after"]["password_expired"] is True

    def test_does_not_reexpire_a_changed_password(self, sdk, run_module):
        # The user chose a new password (the API reports false); nothing to do.
        existing_user(sdk, passwordExpired=False)

        result = run_module(user_module.main, {**BASE_ARGS, "require_password_change": True})

        assert result["changed"] is False
        sdk.users.update_user.assert_not_called()

    def test_sent_with_a_password_resend(self, sdk, run_module):
        existing_user(sdk)
        updated_user(sdk, passwordExpired=True)

        result = run_module(user_module.main, {**BASE_ARGS, "require_password_change": True, "update_password": "always"})

        assert result["changed"] is True
        sdk.users.update_user.assert_called_once_with(id=100, user={"password": "Secret123!", "password_expired": True})
        assert result["diff"]["after"]["password_expired"] is True
        assert result["user"]["password_expired"] is True

    def test_not_sent_with_an_os_password_only(self, sdk, run_module):
        existing_user(sdk)
        updated_user(sdk)

        run_module(user_module.main, {"id": 100, "linux_password": "l!", "require_password_change": True, "update_password": "always"})

        sdk.users.update_user.assert_called_once_with(id=100, user={"linux_password": "l!"})

    def test_false_sends_nothing(self, sdk, run_module):
        existing_user(sdk)
        updated_user(sdk)

        run_module(user_module.main, {**BASE_ARGS, "require_password_change": False, "update_password": "always"})

        assert "password_expired" not in put_body(sdk)

    def test_password_expired_is_not_an_argument(self, sdk, run_module):
        result = run_module(user_module.main, {**BASE_ARGS, "password_expired": True})

        assert result["failed"] is True
        assert "password_expired" in result["msg"]
        sdk.users.list_users.assert_not_called()


class TestLookup:
    def test_username_match_is_case_insensitive(self, sdk, run_module):
        # The API filters by database collation, which is case-insensitive.
        existing_user(sdk, username="jdoe")

        result = run_module(user_module.main, {"username": "JDoe", "state": "absent"})

        assert result["changed"] is True
        sdk.users.list_users.assert_called_once_with(username="JDoe", max=100)
        sdk.users.delete_user.assert_called_once_with(id=100)

    def test_different_case_is_a_rename_not_a_create(self, sdk, run_module):
        existing_user(sdk, username="jdoe")
        updated_user(sdk, username="JDoe")

        result = run_module(user_module.main, {**BASE_ARGS, "username": "JDoe"})

        assert result["changed"] is True
        sdk.users.add_user.assert_not_called()
        sdk.users.update_user.assert_called_once_with(id=100, user={"username": "JDoe"})


class TestAbsent:
    def test_deletes_existing(self, sdk, run_module):
        existing_user(sdk)
        sdk.users.delete_user.return_value = payloads.delete_user()

        result = run_module(user_module.main, {"username": "jdoe", "state": "absent"})

        assert result["changed"] is True
        assert result["user"]["id"] == 100
        assert result["diff"]["after"] is None
        sdk.users.delete_user.assert_called_once_with(id=100)

    def test_absent_is_idempotent(self, sdk, run_module):
        sdk.users.list_users.return_value = payloads.list_users()

        result = run_module(user_module.main, {"username": "jdoe", "state": "absent"})

        assert result["changed"] is False
        assert result["user"] is None
        sdk.users.delete_user.assert_not_called()

    def test_absent_by_id_check_mode(self, sdk, run_module):
        existing_user(sdk)

        result = run_module(user_module.main, {"id": 100, "state": "absent"}, check_mode=True)

        assert result["changed"] is True
        sdk.users.delete_user.assert_not_called()

    def test_absent_requires_a_selector(self, sdk, run_module):
        result = run_module(user_module.main, {"state": "absent"})

        assert result["failed"] is True
        assert "id" in result["msg"] and "username" in result["msg"]

    def test_absent_refuses_another_tenants_user(self, sdk, run_module):
        existing_user(sdk, accountId=3)

        result = run_module(user_module.main, {"id": 100, "tenant_id": 7, "state": "absent"})

        assert result["failed"] is True
        assert result["msg"] == "user 'jdoe' exists in tenant 3, not tenant 7; it was not deleted"
        assert result["user"]["tenant_id"] == 3
        sdk.users.delete_user.assert_not_called()

    def test_absent_in_the_matching_tenant_deletes(self, sdk, run_module):
        existing_user(sdk, accountId=7)
        sdk.users.delete_user.return_value = payloads.delete_user()

        result = run_module(user_module.main, {"id": 100, "tenant_id": 7, "state": "absent"})

        assert result["changed"] is True
        sdk.users.delete_user.assert_called_once_with(id=100)


class TestDiff:
    def test_every_resent_password_is_masked(self, sdk, run_module):
        existing_user(sdk)
        updated_user(sdk)

        result = run_module(user_module.main, {"id": 100, "linux_password": "l!", "windows_password": "w!", "update_password": "always"})

        assert result["changed"] is True
        sdk.users.update_user.assert_called_once_with(id=100, user={"linux_password": "l!", "windows_password": "w!"})
        for name in ("linux_password", "windows_password"):
            assert result["diff"]["before"][name] == "<unknown>"
            assert result["diff"]["after"][name] == "<updated>"
            assert name not in result["user"]
        assert "password" not in result["diff"]["after"]


class TestSDKContract:
    """The one SDK behaviour the module relies on: how it serialises nullable request fields."""

    def test_nullable_fields_on_the_wire(self):
        request = sdk_models.UpdateUserRequestBody(
            user=sdk_models.UpdateUserUserRequest.model_validate({"first_name": None, "linux_username": "", "linux_key_pair_id": None})
        )

        assert marshal_json(request, sdk_models.UpdateUserRequestBody) == '{"user":{"firstName":null,"linuxUsername":"","linuxKeyPairId":null}}'


class TestAuth:
    def test_password_grant(self, sdk, openapi_sdk, run_module):
        sdk.authentication.get_access_token.return_value = payloads.access_token()
        sdk.users.list_users.return_value = payloads.list_users()

        result = run_module(
            user_module.main,
            {"username": "jdoe", "state": "absent"},
            auth={"api_url": "https://morpheus.test/", "api_username": "admin", "api_password": "pw", "api_tenant_subdomain": "sub"},
        )

        assert result["changed"] is False
        sdk.authentication.get_access_token.assert_called_once_with(
            request={"grant_type": "password", "scope": "write", "client_id": "morph-api", "username": "sub\\admin", "password": "pw"}
        )
        # An anonymous SDK obtains the token; the authenticated one makes the
        # calls. Both share the HTTP clients, and the trailing slash is dropped.
        anonymous, authenticated = openapi_sdk.call_args_list
        assert anonymous == mock.call(server_url="https://morpheus.test", client=mock.sentinel.client, async_client=mock.sentinel.async_client)
        assert authenticated == mock.call(
            server_url="https://morpheus.test", bearer_auth=payloads.TOKEN, client=mock.sentinel.client, async_client=mock.sentinel.async_client
        )

    def test_bad_credentials(self, sdk, run_module):
        sdk.authentication.get_access_token.side_effect = payloads.api_error(
            "get_access_token", 400, body={"error": "invalid_grant", "error_description": "Bad credentials"}
        )

        result = run_module(
            user_module.main,
            {"username": "jdoe", "state": "absent"},
            auth={"api_url": "https://morpheus.test", "api_username": "admin", "api_password": "wrong"},
        )

        assert result["failed"] is True
        assert result["msg"].startswith("authenticating to https://morpheus.test as admin: ")
        assert "invalid_grant" in result["msg"]
        assert result["status_code"] == 400
        sdk.users.list_users.assert_not_called()

    def test_token_and_username_are_exclusive(self, sdk, run_module):
        result = run_module(
            user_module.main,
            {"username": "jdoe", "state": "absent"},
            auth={"api_url": "https://morpheus.test", "api_token": "t", "api_username": "u", "api_password": "p"},
        )

        assert result["failed"] is True
        assert "mutually exclusive" in result["msg"]

    def test_subdomain_requires_username(self, sdk, run_module):
        result = run_module(
            user_module.main,
            {"username": "jdoe", "state": "absent"},
            auth={"api_url": "https://morpheus.test", "api_token": "t", "api_tenant_subdomain": "sub"},
        )

        assert result["failed"] is True
        assert "api_tenant_subdomain" in result["msg"]

    def test_validate_certs_falls_back_to_the_environment(self, sdk, run_module, monkeypatch):
        monkeypatch.setenv("MORPHEUS_API_VALIDATE_CERTS", "false")
        build = mock.MagicMock(return_value=(mock.sentinel.client, mock.sentinel.async_client))
        monkeypatch.setattr(morpheus_utils, "build_http_clients", build)
        sdk.users.list_users.return_value = payloads.list_users()

        run_module(user_module.main, {"username": "jdoe", "state": "absent"})

        build.assert_called_once_with(False, 30)

    def test_unauthorized_is_reported(self, sdk, openapi_sdk, run_module):
        sdk.users.list_users.side_effect = payloads.api_error("list_users", 401, "Unauthorized", path="/api/users")

        result = run_module(user_module.main, {"username": "jdoe", "state": "absent"}, auth={"api_url": "https://morpheus.test", "api_token": "bad"})

        assert result["failed"] is True
        assert result["status_code"] == 401
        assert result["msg"] == "looking up user 'jdoe': Unauthorized (HTTP 401 from GET /api/users)"
        assert result["api_request"] == {"method": "GET", "url": "https://morpheus.test/api/users"}
        assert result["body"] == '{"success":false,"msg":"Unauthorized"}'
        assert openapi_sdk.call_args.kwargs["bearer_auth"] == "bad"

    def test_a_transport_failure_is_explained(self, sdk, run_module):
        """httpx raises a read timeout with no text; the failure names the type, the request, the timeout and what to do."""
        sdk.users.list_users.side_effect = payloads.transport_error(httpx.ReadTimeout(""), path="/api/users")

        result = run_module(user_module.main, {"username": "jdoe", "state": "absent"}, auth={**AUTH_ARGS, "timeout": 5})

        assert result["failed"] is True
        assert "status_code" not in result and "body" not in result
        assert result["msg"] == (
            "looking up user 'jdoe': ReadTimeout (GET https://morpheus.test/api/users); "
            "no response within the 5 second timeout; raise timeout if the appliance is slow"
        )
        assert result["api_request"] == {"method": "GET", "url": "https://morpheus.test/api/users"}

    def test_a_refused_connection_during_login(self, sdk, run_module):
        sdk.authentication.get_access_token.side_effect = payloads.transport_error(
            httpx.ConnectError("[Errno 61] Connection refused"), method="POST", path="/oauth/token"
        )

        result = run_module(
            user_module.main,
            {"username": "jdoe", "state": "absent"},
            auth={"api_url": "https://morpheus.test", "api_username": "admin", "api_password": "pw"},
        )

        assert result["failed"] is True
        assert result["msg"] == (
            "authenticating to https://morpheus.test as admin: ConnectError: [Errno 61] Connection refused "
            "(POST https://morpheus.test/oauth/token); check api_url and that the appliance is reachable from this host"
        )
        sdk.users.list_users.assert_not_called()

    def test_the_failing_request_body_is_reported_redacted(self, sdk, run_module):
        sdk.users.list_users.return_value = payloads.list_users()
        sdk.users.add_user.side_effect = payloads.api_error(
            "add_user",
            400,
            "Validation failed",
            errors={"email": "is not a valid email"},
            method="POST",
            path="/api/users",
            request_body=b'{"user":{"username":"jdoe","email":"nope","password":"Secret123!"}}',
        )

        result = run_module(user_module.main, {**BASE_ARGS, "email": "nope"})

        assert result["failed"] is True
        assert result["msg"] == "creating user 'jdoe': Validation failed (HTTP 400 from POST /api/users)"
        assert result["errors"] == {"email": "is not a valid email"}
        assert result["api_request"] == {
            "method": "POST",
            "url": "https://morpheus.test/api/users",
            "body": '{"user":{"username":"jdoe","email":"nope","password":"[REDACTED]"}}',
        }


class TestHttpTrace:
    """MORPHEUS_API_HTTPTRACE: the SDK gets the trace recorder as its debug logger and the result carries api_trace."""

    def test_off_by_default(self, sdk, openapi_sdk, run_module, monkeypatch):
        monkeypatch.delenv(morpheus_utils.HTTPTRACE_ENV, raising=False)
        sdk.users.list_users.return_value = payloads.list_users()

        result = run_module(user_module.main, {"username": "jdoe", "state": "absent"})

        assert "api_trace" not in result
        assert "debug_logger" not in openapi_sdk.call_args.kwargs

    def test_recorder_is_the_sdk_debug_logger(self, sdk, openapi_sdk, run_module, monkeypatch):
        monkeypatch.setenv(morpheus_utils.HTTPTRACE_ENV, "1")
        sdk.authentication.get_access_token.return_value = payloads.access_token()
        sdk.users.list_users.return_value = payloads.list_users()

        result = run_module(
            user_module.main,
            {"username": "jdoe", "state": "absent"},
            auth={"api_url": "https://morpheus.test", "api_username": "admin", "api_password": "pw"},
        )

        # Both the anonymous (token request) and the authenticated SDK report
        # to the same recorder, which is what the result carries.
        anonymous, authenticated = openapi_sdk.call_args_list
        recorder = anonymous.kwargs["debug_logger"]
        assert isinstance(recorder, morpheus_utils.HttpTraceRecorder)
        assert authenticated.kwargs["debug_logger"] is recorder
        assert recorder.show_secrets is False
        assert result["api_trace"] == []

    def test_entries_are_returned_on_success_and_on_failure(self, sdk, openapi_sdk, run_module, monkeypatch):
        monkeypatch.setenv(morpheus_utils.HTTPTRACE_ENV, "")  # presence is enough

        def traced_lookup(**kwargs: Any) -> Any:
            # What the SDK does on a call: describe the exchange to its debug logger.
            openapi_sdk.call_args.kwargs["debug_logger"].debug("Request:\nMethod: %s\nURL: %s", "GET", "https://morpheus.test/api/users")
            return payloads.list_users()

        sdk.users.list_users.side_effect = traced_lookup
        result = run_module(user_module.main, {"username": "jdoe", "state": "absent"})

        assert result["changed"] is False
        assert result["api_trace"] == ["Request:\nMethod: GET\nURL: https://morpheus.test/api/users"]

        def traced_failure(**kwargs: Any) -> Any:
            openapi_sdk.call_args.kwargs["debug_logger"].debug("Response:\nStatus Code: %s", 401)
            raise payloads.api_error("list_users", 401, "Unauthorized", path="/api/users")

        sdk.users.list_users.side_effect = traced_failure
        result = run_module(user_module.main, {"username": "jdoe", "state": "absent"})

        assert result["failed"] is True
        assert result["msg"] == "looking up user 'jdoe': Unauthorized (HTTP 401 from GET /api/users)"
        assert result["api_trace"] == ["Response:\nStatus Code: 401"]

    def test_show_secrets_warns(self, sdk, openapi_sdk, run_module, monkeypatch):
        monkeypatch.setenv(morpheus_utils.HTTPTRACE_ENV, "1")
        monkeypatch.setenv(morpheus_utils.HTTPTRACE_SHOW_SECRETS_ENV, "true")

        def traced_lookup(**kwargs: Any) -> Any:
            openapi_sdk.call_args.kwargs["debug_logger"].debug("Request:\nMethod: GET")
            return payloads.list_users()

        sdk.users.list_users.side_effect = traced_lookup

        with mock.patch.object(morpheus_utils.MorpheusModule, "warn") as warn:
            result = run_module(user_module.main, {"username": "jdoe", "state": "absent"})

        assert openapi_sdk.call_args.kwargs["debug_logger"].show_secrets is True
        assert result["api_trace"] == ["Request:\nMethod: GET"]
        warn.assert_called_once()
        assert "MORPHEUS_API_HTTPTRACE_SHOW_SECRETS is set" in warn.call_args.args[0]

    def test_argument_errors_carry_an_empty_trace(self, sdk, run_module, monkeypatch):
        """AnsibleModule fails the module itself on a bad argument set; the trace is attached there too."""
        monkeypatch.setenv(morpheus_utils.HTTPTRACE_ENV, "1")

        result = run_module(
            user_module.main,
            {"username": "jdoe", "state": "absent"},
            auth={"api_url": "https://morpheus.test", "api_token": "t", "api_username": "u", "api_password": "p"},
        )

        assert result["failed"] is True
        assert "mutually exclusive" in result["msg"]
        assert result["api_trace"] == []

    def test_pretty_print_reaches_the_recorder(self, sdk, openapi_sdk, run_module, monkeypatch):
        monkeypatch.setenv(morpheus_utils.HTTPTRACE_ENV, "1")
        monkeypatch.setenv(morpheus_utils.HTTPTRACE_PRETTY_ENV, "")
        sdk.users.list_users.return_value = payloads.list_users()

        run_module(user_module.main, {"username": "jdoe", "state": "absent"})

        recorder = openapi_sdk.call_args.kwargs["debug_logger"]
        assert recorder.pretty is True

    def test_pretty_print_indents_the_failing_request(self, sdk, run_module, monkeypatch):
        """The flag applies to a failure's api_request and body even with tracing off."""
        monkeypatch.delenv(morpheus_utils.HTTPTRACE_ENV, raising=False)
        monkeypatch.setenv(morpheus_utils.HTTPTRACE_PRETTY_ENV, "1")
        sdk.users.list_users.return_value = payloads.list_users()
        sdk.users.add_user.side_effect = payloads.api_error(
            "add_user", 400, "Validation failed", method="POST", path="/api/users", request_body=b'{"user":{"username":"jdoe","password":"Secret123!"}}'
        )

        result = run_module(user_module.main, BASE_ARGS)

        assert "api_trace" not in result
        assert result["api_request"]["body"] == '{\n  "user": {\n    "username": "jdoe",\n    "password": "[REDACTED]"\n  }\n}'
        assert result["body"] == '{\n  "success": false,\n  "msg": "Validation failed"\n}'
