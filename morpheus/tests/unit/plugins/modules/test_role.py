# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written role module.

The module's behaviour (lookups, idempotency, check/diff mode, the role-type
conflicts it refuses, error handling) is deliberately not unit-tested against
a simulated Morpheus: that only proves the module against its own model of
the appliance. It is covered by the integration target
(tests/integration/targets/role/), which runs only against a live appliance.
See the testing policy in CONTRIBUTING.md.

What is here: the module against its generated schema, the merge logic that
decides which permission entries are sent (pure functions), the wire shape of
the requests it builds, one pin per API quirk the module codes around, and
the serialisation contract of the SDK request models it bypasses.

The module sends its POST and PUT bodies through ``module.request_json()``
rather than the SDK's typed operations (see TestSDKContract for why), so the
tests that look at a request body stand that method in with
``RequestJsonStub``: it records the requests and answers them with canned
JSON, the transport-level equivalent of the mocked ``sdk.roles`` methods.

The provider's TestUnit* tests for hpe_morpheus_role:

  TestUnitClearableClassificationIsComplete -> test_every_argument_is_classified
  TestUnitClearableAttributesNeedNoRecord   -> no analogue: it pins a
      Terraform private-state detail (Optional-not-Computed attributes need
      no record of having been configured). Ansible keeps no state.
"""

from __future__ import annotations

import json
from dataclasses import fields
from typing import Any, Dict, List, Optional, Tuple
from unittest import mock

import httpx
import pydantic
import pytest
from openapi import errors as sdk_errors
from openapi import models

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import role_gen
from ansible_collections.hpe.morpheus.plugins.modules import role as role_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

PERMISSION_OPTIONS: Dict[str, Any] = role_gen.ARGUMENT_SPEC["permissions"]["options"]

BY_NAME = {"name": "operators"}

GROUP_9 = {"id": 9, "name": "group-9", "access": "full"}
GROUP_10 = {"id": 10, "name": "group-10", "access": "read"}

GROUPS = next(p for p in role_module.PERMISSION_LISTS if p.name == "group_permissions")
FEATURES = next(p for p in role_module.PERMISSION_LISTS if p.features)


class RequestJsonStub:
    """Stands in for MorpheusModule.request_json(): records every request, answers from a queue.

    Installed on the class, so it is called without the module instance
    (only functions are bound as methods); ``responses`` are handed out in
    order, ``error`` is raised instead when set.
    """

    def __init__(self) -> None:
        self.calls: List[Tuple[str, str, Optional[Dict[str, Any]]]] = []
        self.responses: List[Any] = []
        self.error: Optional[Exception] = None

    def __call__(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Any:
        self.calls.append((method, path, body))

        if self.error is not None:
            raise self.error

        return self.responses.pop(0) if self.responses else None

    @property
    def bodies(self) -> List[Optional[Dict[str, Any]]]:
        return [call[2] for call in self.calls]


@pytest.fixture
def request_json(monkeypatch: pytest.MonkeyPatch) -> RequestJsonStub:
    stub = RequestJsonStub()
    monkeypatch.setattr(MorpheusModule, "request_json", stub)

    return stub


def request_json_error(status: int, body: Dict[str, Any], method: str = "PUT", path: str = "/api/roles/300") -> sdk_errors.SDKError:
    """An SDKError built the way request_json() builds one for a 4XX/5XX: the
    response carries its request, which the failure message names."""
    request = httpx.Request(method, payloads.BASE_URL + path)
    response = httpx.Response(status, text=json.dumps(body), headers={"content-type": "application/json"}, request=request)

    return sdk_errors.SDKError(response.reason_phrase or "HTTP %d" % status, response)


def existing_role(sdk: mock.MagicMock, role_overrides: Optional[Dict[str, Any]] = None, **permission_overrides: Any) -> None:
    """Make "operators" (id 300, with the overrides applied) the role the lookup finds, by name or by id."""
    sdk.roles.list_roles.return_value = payloads.list_roles(payloads.role(**(role_overrides or {})))
    sdk.roles.get_role.return_value = payloads.get_role_full(role_overrides, **permission_overrides)


def updated_role(sdk: mock.MagicMock, role_overrides: Optional[Dict[str, Any]] = None, **permission_overrides: Any) -> None:
    """Make the read-back after the PUT return the role with the overrides applied; call after existing_role()."""
    sdk.roles.get_role.side_effect = [sdk.roles.get_role.return_value, payloads.get_role_full(role_overrides, **permission_overrides)]


def no_role(sdk: mock.MagicMock, request_json: RequestJsonStub, role_overrides: Optional[Dict[str, Any]] = None, **permission_overrides: Any) -> None:
    """Make the name lookup find nothing, the POST answer with id 300 and the read-back return the role (overrides applied)."""
    sdk.roles.list_roles.return_value = payloads.list_roles()
    request_json.responses = [{"success": True, "role": {"id": 300}}]
    sdk.roles.get_role.return_value = payloads.get_role_full(role_overrides, **permission_overrides)


def feature(code: str, access: str) -> Dict[str, Any]:
    """A feature permission entry as the GET reports it."""
    return {"id": 10 + len(code), "code": code, "name": code.title(), "access": access, "subCategory": "operations"}


def entries(plist: role_module.PermissionList, *items: Dict[str, Any]) -> List[Any]:
    """Permission entries as the generated entry models."""
    return [plist.model.from_dict(item) for item in items]


# -- schema consistency -------------------------------------------------------


def test_return_doc_matches_generated_schema():
    assert role_module.RETURN.strip() == role_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated top-level argument is classified exactly once: updatable,
    or deliberately not updatable with a reason. A regenerated schema with a
    new attribute fails here until a human decides how the module manages it.
    """
    options = set(role_gen.ARGUMENT_SPEC)
    buckets = {
        "UPDATABLE_FIELDS": set(role_module.UPDATABLE_FIELDS),
        "NOT_UPDATABLE": set(role_module.NOT_UPDATABLE),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    assert all(reason.strip() for reason in role_module.NOT_UPDATABLE.values())

    # The schema's immutable attributes are never updated in place, every
    # updatable attribute has one wire key, and only updatable ones clear.
    assert set(role_gen.IMMUTABLE_FIELDS) <= set(role_module.NOT_UPDATABLE)
    assert set(role_module.ROLE_KEYS) == set(role_module.UPDATABLE_FIELDS)
    assert set(role_module.MASTER_ONLY_FIELDS) <= set(role_module.UPDATABLE_FIELDS)

    # Every updatable attribute is clearable or records why it is not (the
    # provider's clearable.Check): clearability is declared here, after the
    # schema is generated, never derived from the generated choices.
    clearable = set(role_module.CLEARABLE_STRINGS)
    not_clearable = set(role_module.NOT_CLEARABLE)
    assert clearable.isdisjoint(not_clearable)
    assert clearable | not_clearable == set(role_module.UPDATABLE_FIELDS)
    assert all(reason.strip() for reason in role_module.NOT_CLEARABLE.values())


def test_clearable_choice_override_tracks_the_generated_schema():
    """A clearable attribute whose generated choices leave no room for the
    empty string is overridden in main(): the override is the generated spec
    plus the sentinel, so a regenerated schema flows through unchanged."""
    generated = role_gen.ARGUMENT_SPEC["default_persona_code"]
    override = role_module.clearable_choice_spec("default_persona_code")

    assert override["choices"] == [""] + generated["choices"]
    assert {k: v for k, v in override.items() if k != "choices"} == {k: v for k, v in generated.items() if k != "choices"}
    assert "default_persona_code" in role_module.CLEARABLE_STRINGS
    # The generated option itself is left alone.
    assert "" not in generated["choices"]


def test_every_permissions_sub_option_is_mapped():
    """Every permissions sub-option the schema declares is a default access
    level or a permission list, with the entry shape the module expects."""
    defaults = {d.name for d in role_module.DEFAULT_ACCESS_FIELDS}
    lists = {p.name for p in role_module.PERMISSION_LISTS}

    assert defaults.isdisjoint(lists)
    assert defaults | lists == set(PERMISSION_OPTIONS)

    for name in defaults:
        assert PERMISSION_OPTIONS[name]["type"] == "str", name

    for plist in role_module.PERMISSION_LISTS:
        option = PERMISSION_OPTIONS[plist.name]
        entry_options = option["options"]

        assert option["type"] == "list" and option["elements"] == "dict", plist.name
        # The playbook identifies an entry by the selector and gives its access level; both are required.
        assert set(entry_options) == {plist.selector, "access"}, plist.name
        assert all(spec.get("required") for spec in entry_options.values()), plist.name
        # The entry model carries those plus whatever the API computes (name, ...).
        assert set(entry_options) <= {f.name for f in fields(plist.model)}, plist.name
        # "default" is a resource-entry access level, never a feature one.
        assert ("default" in entry_options["access"]["choices"]) is not plist.features, plist.name


def test_wire_keys_match_the_sdk_models():
    """Every permission wire key is read from the GET response and written to
    the PUT body under the same name, and every top-level key exists on the
    update model: the camelCase/snake_case mapping is pinned against the SDK."""
    response_fields = set(models.GetRoleResponse.model_fields)
    update_keys = {f.alias or n for n, f in models.UpdateRoleRoleRequest.model_fields.items()}
    create_keys = {f.alias or n for n, f in models.AddRolesRoleRequest.model_fields.items()}

    for item in [*role_module.DEFAULT_ACCESS_FIELDS, *role_module.PERMISSION_LISTS]:
        assert role_module.response_attr(item.key) in response_fields, item.key
        assert item.key in update_keys, item.key
        assert item.key in create_keys, item.key

    assert set(role_module.ROLE_KEYS.values()) <= update_keys
    assert set(role_module.ROLE_KEYS.values()) <= create_keys


def test_role_type_scoping_matches_the_appliance():
    """Groups (sites) belong to user roles, clouds (zones) to tenant roles; nothing else is scoped."""
    scoped = {item.name: item.role_type for item in [*role_module.DEFAULT_ACCESS_FIELDS, *role_module.PERMISSION_LISTS] if item.role_type}

    assert scoped == {
        "default_group_access": "user",
        "group_permissions": "user",
        "default_cloud_access": "tenant",
        "cloud_permissions": "tenant",
    }

    # The public-cloud check keys the tenant-scoped list by cloud id.
    clouds = next(p for p in role_module.PERMISSION_LISTS if p.name == role_module.CLOUD_PERMISSIONS)
    assert clouds.selector == "id" and clouds.role_type == "tenant"


# -- merge logic --------------------------------------------------------------
#
# A permission list names only the entries it manages. The API reports a
# resource entry only when its access differs from the role's default level
# (so an unlisted one has the default), but reports every feature permission
# (so one it does not list cannot be compared). These are the pure functions
# that turn that into what is sent and what is predicted.


class TestListChanges:
    def test_unlisted_resource_entries_have_the_default_access_level(self):
        desired = entries(GROUPS, {"id": 9, "access": "full"}, {"id": 10, "access": "default"}, {"id": 11, "access": "read"})
        current = entries(GROUPS, {"id": 9, "access": "full", "name": "g"}, {"id": 11, "access": "full", "name": "h"})

        assert role_module.list_changes(GROUPS, desired, current) == [(11, "read")]

    def test_returning_a_listed_entry_to_default_is_a_change(self):
        desired = entries(GROUPS, {"id": 9, "access": "default"})
        current = entries(GROUPS, {"id": 9, "access": "full", "name": "g"})

        assert role_module.list_changes(GROUPS, desired, current) == [(9, "default")]

    def test_unlisted_feature_permissions_are_sent(self):
        """One the GET does not list (a plugin's, or one the licence or the
        tenant's base role hides) is sent for the appliance to decide."""
        desired = entries(FEATURES, {"code": "apps", "access": "full"}, {"code": "my-plugin", "access": "full"}, {"code": "terminal-access", "access": "no"})
        current = entries(FEATURES, {"code": "apps", "access": "full"}, {"code": "terminal-access", "access": "none"})

        assert role_module.list_changes(FEATURES, desired, current) == [("my-plugin", "full")]

    def test_prediction_drops_entries_returned_to_default_and_adds_new_ones(self):
        current = [{"id": 9, "access": "full", "name": "g"}, {"id": 10, "access": "read", "name": "h"}]

        predicted = role_module.apply_list_changes(GROUPS, current, [(9, "default"), (10, "full"), (11, "read")])

        # The API drops a default-level entry; a new entry's computed name is unknown until it reports it.
        assert predicted == [
            {"id": 10, "access": "full", "name": "h"},
            {"id": 11, "access": "read", "name": None},
        ]

    def test_prediction_keeps_feature_permissions(self):
        current = [{"id": 1, "code": "apps", "access": "full", "name": "Apps", "sub_category": "provisioning"}]

        predicted = role_module.apply_list_changes(FEATURES, current, [("apps", "none")])

        assert predicted == [{"id": 1, "code": "apps", "access": "none", "name": "Apps", "sub_category": "provisioning"}]


# -- wire shape ---------------------------------------------------------------


def test_create_sends_the_role_as_the_api_takes_it(sdk, run_module, request_json):
    """The POST body: the name as authority, the persona as its code, the
    multitenant flags (a user role), and only the permission keys given."""
    no_role(sdk, request_json, {"defaultPersona": {"id": 1, "code": "standard", "name": "Standard"}}, globalSiteAccess="read", sites=[GROUP_9])

    result = run_module(
        role_module.main,
        {
            **BY_NAME,
            "description": "Day-to-day operations",
            "default_persona_code": "standard",
            "permissions": {
                "default_group_access": "read",
                "group_permissions": [{"id": 9, "access": "full"}],
                "feature_permissions": [{"code": "apps", "access": "full"}],
            },
        },
    )

    assert result["changed"] is True
    assert request_json.calls == [
        (
            "POST",
            "/api/roles",
            {
                "role": {
                    "authority": "operators",
                    "roleType": "user",
                    "description": "Day-to-day operations",
                    "defaultPersona": "standard",
                    "multitenant": False,
                    "multitenantLocked": False,
                    "globalSiteAccess": "read",
                    "featurePermissions": [{"code": "apps", "access": "full"}],
                    "sites": [{"id": 9, "access": "full"}],
                }
            },
        )
    ]
    # The read-back, not the POST's echo, is what is reported.
    sdk.roles.get_role.assert_called_once_with(id=300)
    assert result["role"]["permissions"]["group_permissions"] == [{"id": 9, "name": "group-9", "access": "full"}]


def test_tenant_role_is_an_account_role_on_the_wire(sdk, run_module, request_json):
    """The API's name for a tenant role is "account" (the module uses the
    newer name, as the provider does); it carries no multitenant flags, and
    a cloud entry at the default access level is what a new role has anyway."""
    no_role(sdk, request_json, {"roleType": "account"}, globalZoneAccess="read", zones=[{"id": 1, "name": "hvm", "access": "full"}])
    sdk.clouds.get_clouds.return_value = payloads.get_cloud(1)

    result = run_module(
        role_module.main,
        {
            **BY_NAME,
            "role_type": "tenant",
            "permissions": {"default_cloud_access": "read", "cloud_permissions": [{"id": 1, "access": "full"}, {"id": 4, "access": "default"}]},
        },
    )

    assert result["role"]["role_type"] == "tenant"
    assert request_json.bodies == [
        {"role": {"authority": "operators", "roleType": "account", "globalZoneAccess": "read", "zones": [{"id": 1, "access": "full"}]}}
    ]


def test_update_sends_only_what_changes(sdk, run_module, request_json):
    """The PUT body: the changed attributes and, per permission list, only the
    entries whose level differs -- a "default" entry included, an unlisted or
    unchanged one absent. Nothing resets what the task did not name."""
    existing_role(sdk, {"description": "ops"}, sites=[GROUP_9, GROUP_10], featurePermissions=[feature("apps", "full"), feature("activity", "none")])
    updated_role(
        sdk,
        {"description": "ops"},
        sites=[{**GROUP_10, "access": "full"}, {"id": 11, "name": "group-11", "access": "read"}],
        featurePermissions=[feature("apps", "read")],
    )

    result = run_module(
        role_module.main,
        {
            **BY_NAME,
            "description": "ops",
            "landing_url": "https://example.test",
            "permissions": {
                "group_permissions": [{"id": 9, "access": "default"}, {"id": 10, "access": "full"}, {"id": 11, "access": "read"}],
                "feature_permissions": [{"code": "apps", "access": "read"}, {"code": "activity", "access": "none"}],
            },
        },
    )

    assert result["changed"] is True
    assert request_json.calls == [
        (
            "PUT",
            "/api/roles/300",
            {
                "role": {
                    "landingUrl": "https://example.test",
                    "featurePermissions": [{"code": "apps", "access": "read"}],
                    "sites": [{"id": 9, "access": "default"}, {"id": 10, "access": "full"}, {"id": 11, "access": "read"}],
                }
            },
        )
    ]
    assert "resetAllAccess" not in request_json.bodies[0]["role"] and "resetPermissions" not in request_json.bodies[0]["role"]


# -- API quirks ---------------------------------------------------------------


def test_clears_go_out_as_null_through_the_argument_spec(sdk, run_module, request_json):
    """An empty string clears description, landing_url and default_persona_code:
    the API clears all three on JSON null. default_persona_code is a choice,
    which Ansible validates before the module runs, so its generated choices
    are extended with "" in main(); this is the pin that the override lets the
    clear through."""
    existing_role(sdk, {"description": "ops", "landingUrl": "https://example.test", "defaultPersona": {"id": 1, "code": "standard", "name": "Standard"}})
    updated_role(sdk)

    result = run_module(role_module.main, {**BY_NAME, "description": "", "landing_url": "", "default_persona_code": ""})

    assert result["changed"] is True
    assert request_json.bodies == [{"role": {"description": None, "landingUrl": None, "defaultPersona": None}}]
    assert result["role"]["default_persona_code"] is None
    assert result["diff"]["before"]["default_persona_code"] == "standard"


def test_terminal_access_aliases_are_normalised():
    """The appliance rewrites terminal-access yes/no to full/none before
    storing them (and offers only the stored forms), so a task using the
    aliases would otherwise never converge."""
    assert role_module.normalize_access(FEATURES, "terminal-access", "yes") == "full"
    assert role_module.normalize_access(FEATURES, "terminal-access", "no") == "none"
    assert role_module.normalize_access(FEATURES, "apps", "yes") == "yes"
    assert role_module.normalize_access(GROUPS, 1, "read") == "read"


def test_legacy_custom_default_access_reads_as_none():
    """Older roles may carry the legacy "custom" default access level, which
    the API treats as "none" under the current permissions model (as the
    provider does on import)."""
    response = payloads.get_role_full({"roleType": "account"}, globalAppTemplateAccess="custom")
    assert response.role is not None

    current = role_module.role_from_api(response, response.role)

    assert current.role_type == "tenant"
    assert current.permissions is not None
    assert current.permissions.default_blueprint_access == "none"
    assert current.permissions.default_group_access == "none"


def test_plugin_permission_codes_are_sent_as_given(sdk, run_module, request_json):
    """A code the GET does not list (a plugin's, or one the licence hides) is
    sent for the appliance to validate, not rejected client-side -- which is
    why the bodies bypass the SDK's typed operations (see TestSDKContract)."""
    existing_role(sdk)
    updated_role(sdk)

    result = run_module(role_module.main, {**BY_NAME, "permissions": {"feature_permissions": [{"code": "my-plugin-permission", "access": "full"}]}})

    assert result["changed"] is True
    assert request_json.bodies == [{"role": {"featurePermissions": [{"code": "my-plugin-permission", "access": "full"}]}}]


def test_name_lookup_is_case_insensitive_as_the_api_matches(sdk, run_module):
    """The API filters the authority exactly but case-insensitively, so the
    module compares the listing the same way rather than creating a second
    role over its case."""
    existing_role(sdk)
    sdk.roles.delete_role.return_value = payloads.delete_role()

    result = run_module(role_module.main, {"name": "Operators", "state": "absent"})

    assert result["changed"] is True
    sdk.roles.list_roles.assert_called_once_with(authority="Operators", max=100)
    sdk.roles.delete_role.assert_called_once_with(id=300)


# multitenant / multitenant_locked are master-tenant-only: Morpheus silently
# ignores them for other tenants (MORPH-17516). The module asks whoami before
# the change and checks the stored value after it.


def test_multitenant_as_a_sub_tenant_is_refused_before_the_change(sdk, run_module, request_json):
    existing_role(sdk)
    sdk.authentication.whoami.return_value = payloads.whoami(is_master_account=False)

    result = run_module(role_module.main, {**BY_NAME, "multitenant": True})

    assert result["failed"] is True
    assert result["msg"] == "updating role 'operators': multitenant requires the master tenant; Morpheus ignores it for other tenants"
    assert request_json.calls == []


def test_multitenant_the_appliance_did_not_store_is_reported(sdk, run_module, request_json):
    """When the tenancy cannot be determined the guard fails open (the PUT is
    sent) and the read-back is checked instead."""
    existing_role(sdk)
    updated_role(sdk, {"multitenant": False})
    sdk.authentication.whoami.side_effect = payloads.api_error("whoami", 500, "Internal Server Error", method="GET", path="/api/whoami")

    result = run_module(role_module.main, {**BY_NAME, "multitenant": True})

    assert result["failed"] is True
    assert result["msg"] == "updating role 'operators': multitenant requires the master tenant; Morpheus did not store it"
    assert request_json.bodies == [{"role": {"multitenant": True}}]
    assert result["role"]["multitenant"] is False


# A tenant role's cloud permissions govern public clouds only: Morpheus
# consults the per-cloud role permissions only for public clouds (a tenant
# always sees its own clouds, and only the master tenant can make a cloud
# public), yet the API accepts an entry for a private cloud the caller owns
# and never reports it back. The module looks up the clouds it is about to
# write and refuses a private one; the read-back is the backstop.

PRIVATE_CLOUD = "a tenant role's cloud permissions apply to public clouds only"


def test_a_private_cloud_is_refused_before_the_change(sdk, run_module, request_json):
    """Only the entries about to be written are looked up: an entry the role
    already reports at the level asked for costs nothing."""
    existing_role(sdk, {"roleType": "account"}, zones=[{"id": 1, "name": "hvm", "access": "read"}])
    sdk.clouds.get_clouds.return_value = payloads.get_cloud(2, "private", name="esxi")

    result = run_module(role_module.main, {**BY_NAME, "permissions": {"cloud_permissions": [{"id": 1, "access": "read"}, {"id": 2, "access": "read"}]}})

    assert result["failed"] is True
    assert result["msg"] == (
        "updating role 'operators': cloud 2 ('esxi') is private; %s, so Morpheus never consults the permission. "
        "Make the cloud public from the master tenant, or drop the entry." % PRIVATE_CLOUD
    )
    assert request_json.calls == []
    sdk.clouds.get_clouds.assert_called_once_with(id=2)


def test_a_cloud_the_caller_cannot_read_is_left_to_the_api(sdk, run_module, request_json):
    """The API refuses a cloud it will not show the caller itself (HTTP 400,
    "Cloud not found by id"), so a 404 from the lookup fails open and the
    API's answer is what is reported."""
    existing_role(sdk, {"roleType": "account"})
    sdk.clouds.get_clouds.side_effect = payloads.api_error("get_clouds", 404, "Cloud not found", method="GET", path="/api/zones/99")
    request_json.error = request_json_error(400, {"success": False, "msg": "Invalid role permissions", "errors": {"zones.0.id": "Cloud not found by id: '99'"}})

    result = run_module(role_module.main, {**BY_NAME, "permissions": {"cloud_permissions": [{"id": 99, "access": "read"}]}})

    assert result["failed"] is True
    assert result["status_code"] == 400
    # The failing request is named, as for every API failure (and it is the PUT, not the lookup).
    assert result["msg"] == "updating role 'operators': Invalid role permissions (HTTP 400 from PUT /api/roles/300)"
    assert result["errors"] == {"zones.0.id": "Cloud not found by id: '99'"}
    assert result["api_request"] == {"method": "PUT", "url": payloads.BASE_URL + "/api/roles/300"}
    assert request_json.bodies == [{"role": {"zones": [{"id": 99, "access": "read"}]}}]


def test_a_cloud_permission_the_api_accepted_but_does_not_report_is_a_failure(sdk, run_module, request_json):
    """The read-back is exact: the API reports every permission on a public
    cloud, so one that is missing was stored on a private cloud, where it has
    no effect."""
    existing_role(sdk, {"roleType": "account"})
    updated_role(sdk, {"roleType": "account"}, zones=[])
    sdk.clouds.get_clouds.return_value = payloads.get_cloud(2)

    result = run_module(role_module.main, {**BY_NAME, "permissions": {"cloud_permissions": [{"id": 2, "access": "read"}]}})

    assert result["failed"] is True
    assert result["msg"] == (
        "updating role 'operators': cloud 2 is private; %s, so Morpheus stored the permission but never consults it. "
        "Make the cloud public from the master tenant, or drop the entry." % PRIVATE_CLOUD
    )
    assert request_json.bodies == [{"role": {"zones": [{"id": 2, "access": "read"}]}}]


class TestSDKContract:
    """The SDK behaviour the module codes around: its request models close the
    feature-permission code enum."""

    def test_typed_request_models_reject_plugin_permission_codes(self):
        """Why the module sends its bodies through request_json(): the SDK's
        request models restrict featurePermissions[].code to the codes the
        specification enumerates, so a permission a plugin adds to the
        appliance would be rejected before it is sent, although the appliance
        validates the code itself. If the SDK stops closing the enum this test
        fails, and the module can go back to the typed operations.
        """
        entry = {"featurePermissions": [{"code": "my-plugin-permission", "access": "full"}]}

        with pytest.raises(pydantic.ValidationError):
            models.UpdateRoleRoleRequest.model_validate(entry)

        with pytest.raises(pydantic.ValidationError):
            models.AddRolesRoleRequest.model_validate({"authority": "x", **entry})
