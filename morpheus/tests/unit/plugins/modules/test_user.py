# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written user module.

The module's behaviour (lookups, idempotency, check/diff mode, the password
handling, error handling, authentication) is deliberately not unit-tested
against a simulated Morpheus: that only proves the module against its own
model of the appliance. It is covered by the integration target
(tests/integration/targets/user/), which runs only against a live appliance.

What is here: the module against its generated schema, one pin per API quirk
the module codes around, and the serialisation contract of the SDK request
model it relies on.

Not here (yet): a completeness test over the module's classification tables
(UPDATABLE_FIELDS, CLEARABLE_STRINGS, CLEARED_AS_EMPTY_STRING,
PASSWORD_FIELDS).
"""

from __future__ import annotations

from typing import Any
from unittest import mock

import pytest

from openapi import models as sdk_models
from openapi.utils import marshal_json

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import user_gen
from ansible_collections.hpe.morpheus.plugins.modules import user as user_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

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


# -- schema consistency -------------------------------------------------------


def test_return_doc_matches_generated_schema():
    assert user_module.RETURN.strip() == user_gen.RETURN_DOC.strip()


# -- API quirks ---------------------------------------------------------------


def test_clears_os_usernames_with_empty_strings(sdk, run_module):
    """The API answers an explicit null for these two with HTTP 500; "" clears
    them -- whether the task clears with null or with the empty string."""
    existing_user(sdk, linuxUsername="lin", windowsUsername="win")
    updated_user(sdk)

    result = run_module(user_module.main, {**BASE_ARGS, "linux_username": None, "windows_username": ""})

    assert result["changed"] is True
    sdk.users.update_user.assert_called_once_with(id=100, user={"linux_username": "", "windows_username": ""})
    assert result["user"]["linux_username"] is None
    assert result["user"]["windows_username"] is None


def test_a_null_clears_the_names_and_the_key_pair_as_null(sdk, run_module):
    """first_name, last_name and linux_key_pair_id clear on an explicit JSON null (see TestSDKContract)."""
    existing_user(sdk, firstName="Jane", lastName="Doe", linuxKeyPairId=7)
    updated_user(sdk)

    result = run_module(user_module.main, {**BASE_ARGS, "first_name": None, "last_name": "", "linux_key_pair_id": None})

    assert result["changed"] is True
    sdk.users.update_user.assert_called_once_with(id=100, user={"first_name": None, "last_name": None, "linux_key_pair_id": None})
    assert result["user"]["linux_key_pair_id"] is None


def test_a_zero_key_pair_is_refused_before_any_call(sdk, run_module):
    """0 is not a key pair: Morpheus would store it rather than clear the reference, so it is refused with the null to use."""
    result = run_module(user_module.main, {**BASE_ARGS, "linux_key_pair_id": 0})

    assert result["failed"] is True
    assert result["msg"] == "linux_key_pair_id cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it"
    assert sdk.users.method_calls == []


def test_username_lookup_is_tenant_scoped(sdk, run_module):
    """jdoe exists only in tenant 2: the tenant-scoped listing finds nothing,
    so the module creates jdoe in tenant 1 rather than adopting the other
    tenant's user."""
    sdk.users.list_users.return_value = payloads.list_users()
    sdk.users.add_user.return_value = payloads.add_user(id=101, accountId=1)
    sdk.users.get_user.return_value = payloads.get_user(id=101, accountId=1)

    result = run_module(user_module.main, {**BASE_ARGS, "tenant_id": 1})

    assert result["changed"] is True
    assert result["user"]["id"] == 101
    assert result["user"]["tenant_id"] == 1
    sdk.users.list_users.assert_called_once_with(username="jdoe", max=100, account_id=1)
    assert sdk.users.add_user.call_args.kwargs["account_id"] == 1


def test_different_case_is_a_rename_not_a_create(sdk, run_module):
    """The API filters usernames by database collation, which is
    case-insensitive, so a different-case username matches the existing
    user and is a rename -- not a second user."""
    existing_user(sdk, username="jdoe")
    updated_user(sdk, username="JDoe")

    result = run_module(user_module.main, {**BASE_ARGS, "username": "JDoe"})

    assert result["changed"] is True
    sdk.users.add_user.assert_not_called()
    sdk.users.update_user.assert_called_once_with(id=100, user={"username": "JDoe"})


def test_does_not_reexpire_a_changed_password(sdk, run_module):
    """require_password_change is acted on, never read back: once the user
    chose a new password the API reports passwordExpired false, and the
    module must not expire it again on the next run."""
    existing_user(sdk, passwordExpired=False)

    result = run_module(user_module.main, {**BASE_ARGS, "require_password_change": True})

    assert result["changed"] is False
    sdk.users.update_user.assert_not_called()


@pytest.mark.parametrize("absent_as", ["omitted", "null"])
def test_an_absent_receive_notifications_is_false_not_a_change(sdk, run_module, absent_as):
    """The appliance leaves a false boolean out of some responses and writes null
    in others; both mean false. A task saying receive_notifications: false must
    then be no change (the old null read compared False != None and updated on
    every run), and true must still be one."""
    api_user = payloads.user()
    if absent_as == "omitted":
        api_user.pop("receiveNotifications")
    else:
        api_user["receiveNotifications"] = None
    sdk.users.list_users.return_value = payloads.list_users(api_user)
    sdk.users.get_user.return_value = sdk_models.GetUserResponse.model_validate({"user": api_user})

    result = run_module(user_module.main, {**BASE_ARGS, "receive_notifications": False})

    assert result["changed"] is False, result
    assert result["user"]["receive_notifications"] is False
    sdk.users.update_user.assert_not_called()

    updated_user(sdk, receiveNotifications=True)
    result = run_module(user_module.main, {**BASE_ARGS, "receive_notifications": True})

    assert result["changed"] is True, result
    sdk.users.update_user.assert_called_once()


# role_ids lists the roles the user must hold. The API replaces the user's
# roles with the list it is given, so the held ones are re-sent -- and a
# sub-tenant user given a master role holds the tenant's copy of it.


def test_missing_role_is_added_to_the_held_ones(sdk, run_module):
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


def test_tenant_copy_of_a_master_role_counts_as_that_role(sdk, run_module):
    """A sub-tenant user given master role 5 holds the tenant's copy (57) of
    it, which the API reports with parentRoleId 5."""
    existing_user(sdk, accountId=7, roles=[{"id": 57}])
    sdk.roles.get_role.return_value = payloads.get_role(57, parent_role_id=5)

    result = run_module(user_module.main, {"id": 100, "role_ids": [5]})

    assert result["changed"] is False
    sdk.roles.get_role.assert_called_once_with(id=57)
    sdk.users.update_user.assert_not_called()


def test_unknown_held_role_is_not_a_copy(sdk, run_module):
    """A held role the API will not show (404) cannot be a copy of the one
    asked for: the lookup fails open and the role is added."""
    existing_user(sdk, roles=[{"id": 57}])
    updated_user(sdk, roles=[{"id": 5}, {"id": 57}])
    sdk.roles.get_role.side_effect = payloads.api_error("get_role", 404, "Role not found")

    result = run_module(user_module.main, {"id": 100, "role_ids": [5]})

    assert result["changed"] is True
    sdk.users.update_user.assert_called_once_with(id=100, user={"roles": [{"id": 5}, {"id": 57}]})


class TestSDKContract:
    """The one SDK behaviour the module relies on: how it serialises nullable request fields."""

    def test_nullable_fields_on_the_wire(self):
        request = sdk_models.UpdateUserRequestBody(
            user=sdk_models.UpdateUserUserRequest.model_validate({"first_name": None, "linux_username": "", "linux_key_pair_id": None})
        )

        assert marshal_json(request, sdk_models.UpdateUserRequestBody) == '{"user":{"firstName":null,"linuxUsername":"","linuxKeyPairId":null}}'
