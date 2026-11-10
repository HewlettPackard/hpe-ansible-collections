# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the user_info lookup module.

The lookups themselves (by id, by username, not found) are deliberately not
unit-tested against a simulated Morpheus: they are covered by the
integration target (tests/integration/targets/user_info/), which runs only
against a live appliance.

What is here: the module against its generated schema, the provider's two
selector-validation tests (refused before any API call, so a live appliance
adds nothing), and one pin per lookup rule the module codes around.
"""

from __future__ import annotations

from unittest import mock

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import user_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import user as user_module
from ansible_collections.hpe.morpheus.plugins.modules import user_info as user_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

# Every access list the GET reports with include_access, one entry each.
ACCESS = {
    "features": [{"code": "admin-users", "name": "Users", "access": "full", "subCategory": "admin"}],
    "zones": [{"id": 1, "name": "cloud", "access": "full"}],
    "sites": [{"id": 2, "name": "group", "access": "read"}],
    "instanceTypes": [{"id": 3, "code": "ubuntu", "name": "Ubuntu", "access": "full"}],
    "appTemplates": [{"id": 4, "name": "blueprint", "access": "full"}],
    "catalogItemTypes": [{"id": 5, "name": "item", "access": "none"}],
    "personas": [{"id": 6, "code": "standard", "name": "Standard", "access": "full"}],
    "vdiPools": [{"id": 7, "name": "pool", "access": "full"}],
    "reportTypes": [{"id": 8, "code": "report", "name": "Report", "access": "full"}],
    "tasks": [{"id": 9, "code": None, "name": "task", "access": "full"}],
    "taskSets": [{"id": 10, "code": "wf", "name": "workflow", "access": "full"}],
}

FULL_USER = {
    "account": {"id": 1, "name": "Root"},
    "displayName": "J Doe",
    "firstName": "J",
    "lastName": "Doe",
    "linuxUsername": "jdoe",
    "windowsUsername": "jdoe",
    "linuxKeyPairId": 5,
    "enabled": True,
    "defaultPersona": {"id": 6, "code": "standard", "name": "Standard"},
    "access": ACCESS,
}

BOOLEANS = [name for name, field in user_info_gen.UserModel.__dataclass_fields__.items() if field.type == "Optional[bool]"]


def assert_no_call(sdk: mock.MagicMock) -> None:
    sdk.users.get_user.assert_not_called()
    sdk.users.list_users.assert_not_called()


# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert user_info_module.RETURN.strip() == user_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    api_user = payloads.get_user(**FULL_USER).user
    assert api_user is not None
    mapped = user_info_module.user_from_api(api_user).to_dict(omit_none=True)

    assert set(user_info_gen.COMPUTED_FIELDS) == set(mapped)
    access = mapped["access"]
    assert {name: len(entries) for name, entries in access.items()} == {name: 1 for name in user_info_gen.UserAccessModel.__dataclass_fields__}
    assert access["workflows"][0]["code"] == "wf"
    assert access["features"][0]["sub_category"] == "admin"


def test_booleans_are_true_or_false_never_null():
    """The API leaves false booleans out of some responses; the module reports false."""
    assert BOOLEANS, "the schema carries booleans"
    bare = {key: value for key, value in payloads.user().items() if key not in ("passwordExpired", "receiveNotifications")}
    api_user = payloads.models.GetUserResponse.model_validate({"user": bare}).user
    assert api_user is not None
    mapped = user_info_module.user_from_api(api_user).to_dict(omit_none=False)

    assert {name: mapped[name] for name in BOOLEANS} == {name: False for name in BOOLEANS}


def test_reports_the_shared_attributes_as_the_user_module_does():
    """user and user_info map the attributes they share identically (morpheus_user)."""
    api_user = payloads.get_user(**FULL_USER).user
    assert api_user is not None
    info = user_info_module.user_from_api(api_user).to_dict(omit_none=False)
    resource = user_module.user_from_api(api_user).to_dict(omit_none=False)

    shared = set(info) & set(resource)
    assert {name: info[name] for name in shared} == {name: resource[name] for name in shared}


# -- selectors (ported from the provider) ------------------------------------


def test_no_selector_is_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusUserDataSourceNoSearchAttrs (datasources/user/datasource_test.go:199)."""
    result = run_module(user_info_module.main, {})

    assert result["failed"]
    assert "one of the following is required: id, username" in result["msg"]
    assert_no_call(sdk)


def test_id_and_username_are_refused_before_any_call(sdk, run_module):
    """TestAccMorpheusUserDataSourceBothSearchAttrs (datasources/user/datasource_test.go:237)."""
    result = run_module(user_info_module.main, {"id": 1, "username": "testuser"})

    assert result["failed"]
    assert "mutually exclusive: id|username" in result["msg"]
    assert_no_call(sdk)


def test_blank_username_is_refused_before_any_call(sdk, run_module):
    result = run_module(user_info_module.main, {"username": "  "})

    assert result["failed"]
    assert result["msg"] == "username must not be empty"
    assert_no_call(sdk)


# -- lookup rules --------------------------------------------------------------


def test_username_is_matched_case_insensitively_and_read_with_access(sdk, run_module):
    """The API filters by a case-insensitive collation; the re-read asks for the access block."""
    sdk.users.list_users.return_value = payloads.list_users(payloads.user(id=7, username="JDoe"))
    sdk.users.get_user.return_value = payloads.get_user(id=7, username="JDoe")

    result = run_module(user_info_module.main, {"username": "jdoe"})

    assert not result.get("failed"), result
    assert result["user"]["id"] == 7
    sdk.users.get_user.assert_called_once_with(id=7, include_access=True)


def test_same_username_in_two_tenants_fails_with_ids(sdk, run_module):
    """The lookup asks for every tenant the caller may see (global_=True), so a
    master-tenant caller can meet the same username in two tenants; the
    collision is not guessed at."""
    sdk.users.list_users.return_value = payloads.list_users(
        payloads.user(id=7, username="jdoe", accountId=1), payloads.user(id=8, username="jdoe", accountId=2)
    )

    result = run_module(user_info_module.main, {"username": "jdoe"})

    assert result["failed"]
    assert "multiple users were returned for username 'jdoe'" in result["msg"]
    assert result["ids"] == [7, 8]
    sdk.users.get_user.assert_not_called()


def test_the_username_lookup_spans_the_tenants_the_caller_may_see(sdk, run_module):
    """global_=True on the list: by username reaches the tenants a read by id
    already does (the controller turns it off for callers without
    admin-accounts, so it degrades to the caller's own tenant)."""
    sdk.users.list_users.return_value = payloads.list_users(payloads.user(id=7, username="jdoe"))
    sdk.users.get_user.return_value = payloads.get_user(id=7, username="jdoe")

    result = run_module(user_info_module.main, {"username": "jdoe"})

    assert not result.get("failed"), result
    sdk.users.list_users.assert_called_once_with(username="jdoe", max=100, global_=True)
