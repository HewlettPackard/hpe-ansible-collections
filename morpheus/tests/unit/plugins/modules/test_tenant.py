# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written tenant module.

The module's behaviour (lookups, create/update/delete, idempotency, check and
diff mode, the hierarchy, the delete wait) is deliberately not unit-tested
against a simulated Morpheus: that is covered by the integration target
(tests/integration/targets/tenant/), which runs against a live appliance.

What is here: the module against its generated schema, one pin per API quirk
the module codes around, and the SDK serialisation contract it works around.
Among them: every argument is classified as clearable or not
(test_every_argument_is_classified_once), and the success: false envelope of
pre-8.1.0 appliances is a failure (test_api_failure; on later appliances a
rejection is an HTTP 400 which api_call() reports, so no live appliance can
reach it). The order in which leftover tenants are removed, deeper ones
first, lives in tests/integration/sweep.yml and has no unit test.
"""

from __future__ import annotations

from typing import List

import pytest

from openapi import models as sdk_models
from openapi.utils import marshal_json

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import tenant_gen
from ansible_collections.hpe.morpheus.plugins.modules import tenant as tenant_module
from ansible_collections.hpe.morpheus.tests.unit import payloads

# -- the module against its generated schema ---------------------------------


def test_return_doc_matches_generated_schema():
    assert tenant_module.RETURN.strip() == tenant_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped."""
    api_tenant = payloads.get_tenant().account
    assert api_tenant is not None
    mapped = tenant_module.tenant_from_api(api_tenant).to_dict(omit_none=True)

    assert set(tenant_gen.COMPUTED_FIELDS) <= set(mapped)


def test_every_argument_is_classified_once():
    """A new argument fails until a human classifies it."""
    clearable = set(tenant_module.CLEARABLE_STRINGS)
    not_clearable = set(tenant_module.NOT_CLEARABLE)
    controls = set(tenant_module.NOT_ATTRIBUTES)

    assert clearable.isdisjoint(not_clearable)
    assert (clearable | not_clearable).isdisjoint(controls)
    assert clearable | not_clearable | controls == set(tenant_gen.ARGUMENT_SPEC)
    assert all(reason.strip() for reason in tenant_module.NOT_CLEARABLE.values())


def test_updatable_fields_route_to_the_wire():
    """Every updatable attribute is an argument, and the immutable one is not updatable."""
    assert set(tenant_module.UPDATABLE_FIELDS) <= set(tenant_gen.ARGUMENT_SPEC)
    assert set(tenant_module.CLEARABLE_STRINGS) <= set(tenant_module.UPDATABLE_FIELDS)
    assert set(tenant_gen.IMMUTABLE_FIELDS).isdisjoint(tenant_module.UPDATABLE_FIELDS)


# -- subdomain rules the generator could not carry ------------------------------


@pytest.mark.parametrize(
    "subdomain, error",
    [
        ("acme", None),
        ("a", None),
        ("acme-2", None),
        ("", None),
        ("12345", "must not be entirely numeric"),
        ("-acme", "must not start or end with a hyphen"),
        ("acme-", "must not start or end with a hyphen"),
        ("acme_corp", "letters, numbers, and hyphens"),
        ("a" * 64, "1-63 characters"),
    ],
)
def test_subdomain_rules(subdomain, error):
    """The subdomain rule (\\D) is not in CONSTRAINTS; the module enforces it."""
    found = tenant_module.subdomain_error(subdomain)

    if error is None:
        assert found is None
    else:
        assert found is not None and error in found


def test_numeric_subdomain_is_refused_before_any_call(sdk, run_module):
    result = run_module(tenant_module.main, {"name": "acme", "subdomain": "12345"})

    assert result["failed"]
    assert "entirely numeric" in result["msg"]
    sdk.tenants.list_tenants.assert_not_called()
    sdk.tenants.add_tenant.assert_not_called()


# -- the master tenant -------------------------------------------------------


@pytest.mark.parametrize(
    "args, message",
    [
        ({"id": 1, "state": "absent"}, "master tenant cannot be deleted"),
        ({"id": 1, "enabled": False}, "master tenant cannot be disabled"),
        ({"id": 1, "base_role_id": 5}, "master tenant has no base role"),
    ],
)
def test_master_tenant_is_refused_before_any_change(sdk, run_module, request_json, args, message):
    """The guards on the master tenant: Morpheus rejects disabling or deleting the
    master account with an opaque 400 and silently ignores a role assigned to it.

    Pinned here, with a canned master tenant, rather than in the integration target: a
    live check would aim the mutating task at the appliance's real master tenant with
    only this guard between it and the call.
    """
    sdk.tenants.get_tenant.return_value = payloads.get_tenant(id=1, name="Master", master=True, parent=None, role=None)

    result = run_module(tenant_module.main, args)

    assert result["failed"]
    assert message in result["msg"]
    sdk.tenants.remove_tenant.assert_not_called()
    assert request_json.calls == []


# -- parent_id: refused before the create ---------------------------------------
# The version gate is live only on an appliance below 8.1.0, and a non-master
# caller needs sub-tenant credentials; neither is reachable from the
# integration target, so both are pinned here. The gate itself is
# version_check.require, tested with the library.


def test_parent_id_is_refused_on_an_appliance_below_8_1_0(sdk, run_module):
    sdk.tenants.list_tenants.return_value = payloads.list_tenants()
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="8.0.10")

    result = run_module(tenant_module.main, {"name": "acme", "parent_id": 7, "base_role_id": 3})

    assert result["failed"]
    assert result["msg"].startswith("nominated parent tenants (parent_id) need Morpheus 8.1.0 or later")
    assert result["appliance_version"] == "8.0.10"
    sdk.tenants.add_tenant.assert_not_called()


def test_parent_id_is_refused_for_a_non_master_caller(sdk, run_module):
    sdk.tenants.list_tenants.return_value = payloads.list_tenants()
    sdk.authentication.whoami.return_value = payloads.whoami(is_master_account=False, build_version="9.0.1")

    result = run_module(tenant_module.main, {"name": "acme", "parent_id": 7, "base_role_id": 3})

    assert result["failed"]
    assert "parent_id requires the master tenant" in result["msg"]
    sdk.tenants.add_tenant.assert_not_called()


# -- currency: checked against the list the appliance knows ----------------------
# The currency is checked before anything is sent. The list is a constant of each
# Morpheus build and the accounts API stores a code without checking it; the
# test appliance knows every code of the specification, so the refusal has
# no live analogue. The option-source read goes through request_json (the
# SDK model drops the values), which the stub answers.

CURRENCIES = {"data": [{"name": "US Dollar", "value": "USD"}, {"name": "Euro", "value": "EUR"}]}


def currency_reads(request_json):
    return [call[:2] for call in request_json.calls if call[0] == "GET"]


@pytest.mark.parametrize("check_mode", [False, True])
def test_an_unknown_currency_is_refused_before_the_create(sdk, run_module, request_json, check_mode):
    sdk.tenants.list_tenants.return_value = payloads.list_tenants()
    request_json.responses = [CURRENCIES]

    result = run_module(tenant_module.main, {"name": "acme", "currency": "GBP"}, check_mode=check_mode)

    assert result["failed"]
    assert result["msg"] == "creating tenant 'acme': currency 'GBP' is not known to this appliance; the currencies it knows are EUR, USD. Nothing was changed"
    assert result["known_currencies"] == ["EUR", "USD"]
    assert currency_reads(request_json) == [("GET", "/api/options/currencies")]
    sdk.tenants.add_tenant.assert_not_called()


def test_an_unknown_currency_is_refused_before_the_update(sdk, run_module, request_json):
    sdk.tenants.get_tenant.return_value = payloads.get_tenant(currency="USD")
    request_json.responses = [CURRENCIES]

    result = run_module(tenant_module.main, {"id": 2, "currency": "GBP", "description": "also changed"})

    assert result["failed"]
    assert "currency 'GBP' is not known to this appliance" in result["msg"]
    # The read, and no PUT.
    assert [call[:2] for call in request_json.calls] == [("GET", "/api/options/currencies")]


def test_the_default_currency_is_checked_on_create(sdk, run_module, request_json):
    """CREATE_DEFAULTS fills in USD, which is checked like a given code."""
    sdk.tenants.list_tenants.return_value = payloads.list_tenants()
    request_json.responses = [{"data": [{"name": "Euro", "value": "EUR"}]}]

    result = run_module(tenant_module.main, {"name": "acme"}, check_mode=True)

    assert result["failed"]
    assert "currency 'USD' is not known" in result["msg"]


def test_an_unchanged_currency_is_not_checked(sdk, run_module, request_json):
    """Only a currency that would change is checked: an idempotent run makes no option-source read."""
    sdk.tenants.get_tenant.return_value = payloads.get_tenant(currency="EUR", description="old")

    result = run_module(tenant_module.main, {"id": 2, "currency": "EUR", "description": "new"}, check_mode=True)

    assert not result.get("failed"), result
    assert result["changed"] is True
    assert currency_reads(request_json) == []


@pytest.mark.parametrize(
    "answer, warns",
    [
        ({"data": []}, False),
        ({"success": True}, False),
        (payloads.http_error(403, "/api/options/currencies", msg="Forbidden"), True),
    ],
)
def test_an_unreadable_currency_list_fails_open(monkeypatch, sdk, run_module, request_json, answer, warns):
    """No list to check against -- empty, missing or unreadable -- lets the create through; a read failure also warns."""
    warnings: List[str] = []
    monkeypatch.setattr(MorpheusModule, "warn", lambda self, message: warnings.append(message))
    sdk.tenants.list_tenants.return_value = payloads.list_tenants()
    request_json.responses = [answer]

    result = run_module(tenant_module.main, {"name": "acme", "currency": "GBP"}, check_mode=True)

    assert not result.get("failed"), result
    assert result["changed"] is True
    assert result["tenant"]["currency"] == "GBP"
    assert [w for w in warnings if "could not read the currencies the appliance knows" in w and "Forbidden" in w] == warnings
    assert bool(warnings) is warns


# -- a tenant created under the wrong parent ------------------------------------
# The appliance ignored parentAccount (a caller that is not the master tenant,
# or a pre-8.1.0 appliance -- neither reachable from the integration target):
# the module deletes the tenant again and fails. A clean-up delete that fails
# must still say why the tenant was being deleted and that it may still exist.

MISPLACED = {"name": "acme", "parent_id": 7, "base_role_id": 3}


def misplaced_create(sdk):
    """A create whose GET reports parent 1, not the nominated 7, as the master tenant on 9.0.1.

    The currency check's option-source read goes to the request_json stub,
    unanswered: no list to check against, so the create goes ahead.
    """
    sdk.tenants.list_tenants.return_value = payloads.list_tenants()
    sdk.authentication.whoami.return_value = payloads.whoami(build_version="9.0.1")
    sdk.tenants.add_tenant.return_value = sdk_models.AddTenantResponse.model_validate({"success": True, "account": {"id": 99, "name": "acme"}})
    sdk.tenants.get_tenant.return_value = payloads.get_tenant(id=99, name="acme", parent={"id": 1, "name": "Master Tenant", "subdomain": None})


def test_a_misplaced_tenant_is_deleted_again(sdk, run_module, request_json):
    misplaced_create(sdk)
    # The read after the create, then the 404 that ends the delete's wait.
    sdk.tenants.get_tenant.side_effect = [
        sdk.tenants.get_tenant.return_value,
        payloads.api_error("get_tenant", 404, "Not found", method="GET", path="/api/accounts/99"),
    ]

    result = run_module(tenant_module.main, MISPLACED)

    assert result["failed"]
    assert result["msg"].startswith(
        "creating tenant 'acme': tenant 99 was created, but Morpheus did not place it under parent tenant 7 (the appliance reports parent 1)"
    )
    assert result["msg"].endswith("The tenant was deleted again")
    sdk.tenants.remove_tenant.assert_called_once_with(id=99, remove_resources=False)


def test_a_misplaced_tenant_whose_cleanup_fails_reports_both(sdk, run_module, request_json):
    """The delete's failure carries the wrong-parent explanation, not only the delete's own error."""
    misplaced_create(sdk)
    sdk.tenants.remove_tenant.side_effect = payloads.api_error("remove_tenant", 500, "Internal Server Error", method="DELETE", path="/api/accounts/99")

    result = run_module(tenant_module.main, MISPLACED)

    assert result["failed"]
    assert "tenant 99 was created, but Morpheus did not place it under parent tenant 7" in result["msg"]
    assert "The tenant may still exist: deleting tenant 99" in result["msg"]
    assert "Internal Server Error" in result["msg"]


def test_a_misplaced_tenant_whose_cleanup_times_out_reports_both(monkeypatch, sdk, run_module, request_json):
    misplaced_create(sdk)
    monkeypatch.setattr(tenant_module, "DELETE_TIMEOUT", 0)
    monkeypatch.setattr(tenant_module, "DELETE_POLL_INTERVAL", 0)

    result = run_module(tenant_module.main, MISPLACED)

    assert result["failed"]
    assert "tenant 99 was created, but Morpheus did not place it under parent tenant 7" in result["msg"]
    assert "The tenant may still exist: waiting (up to 0 s) for tenant 99 to be deleted: it still exists" in result["msg"]


# -- the predicted update ---------------------------------------------------------


def test_a_role_change_does_not_predict_the_old_role_name(sdk, run_module, request_json):
    """The new role's name is the appliance's to report: check mode and the diff show it as unknown, not as the old name."""
    sdk.tenants.get_tenant.return_value = payloads.get_tenant()  # role 3, "Tenant Admin"

    result = run_module(tenant_module.main, {"id": 2, "base_role_id": 9}, check_mode=True)

    assert result["changed"] is True
    assert result["tenant"]["base_role_id"] == 9
    assert result["tenant"]["base_role_name"] is None
    assert result["diff"]["before"]["base_role_name"] == "Tenant Admin"
    assert result["diff"]["after"]["base_role_name"] is None
    assert request_json.calls == []


# -- the update body ---------------------------------------------------------


def test_update_sends_only_changes_with_null_clears(sdk, run_module, request_json):
    """The PUT carries only the changed keys -- never currency (see TestSDKContract) -- and clears as null.

    A null in the task and the empty string clear alike; an argument the task
    omits (subdomain, customer_number here) is not sent.
    """
    sdk.tenants.get_tenant.return_value = payloads.get_tenant(currency="EUR")

    result = run_module(tenant_module.main, {"id": 2, "description": None, "account_number": "", "account_name": "New", "base_role_id": 9})

    assert result["changed"] is True
    assert [call[:3] for call in request_json.calls] == [
        ("PUT", "/api/accounts/2", {"account": {"description": None, "accountNumber": None, "accountName": "New", "role": {"id": 9}}})
    ]
    assert result["diff"]["after"]["description"] is None
    assert result["diff"]["after"]["subdomain"] == "zodiac"


def test_a_null_on_an_attribute_that_cannot_be_cleared_is_left_alone(sdk, run_module, request_json):
    """null on enabled or base_role_id is not a clear: nothing changes and no PUT goes out.

    (null on currency, a choice, is refused by Ansible's own argument
    validation: a non-clearable choice does not list the null.)
    """
    sdk.tenants.get_tenant.return_value = payloads.get_tenant()

    result = run_module(tenant_module.main, {"id": 2, "enabled": None, "base_role_id": None})

    assert result.get("msg") is None, result
    assert result["changed"] is False
    assert request_json.calls == []

    refused = run_module(tenant_module.main, {"id": 2, "currency": None})

    assert refused["failed"] is True
    assert "value of currency must be one of" in refused["msg"]


@pytest.mark.parametrize(
    "body, failure",
    [
        ({"success": True, "msg": "ignored"}, None),
        ({"msg": "ignored"}, None),
        (None, None),
        ({"success": False, "msg": "Error saving account", "errors": {"role": "Invalid role id 99"}}, "Error saving account; role: Invalid role id 99"),
        ({"success": False, "errors": {"subdomain": "must be unique", "name": "must be unique"}}, "name: must be unique; subdomain: must be unique"),
        ({"success": False}, "the API reported success=false without a message"),
    ],
)
def test_api_failure(body, failure):
    """A 200 with success: false is a failure, described by msg and the sorted errors."""
    assert tenant_module.api_failure(body) == failure


class TestSDKContract:
    """The SDK behaviour the module works around by sending the PUT itself."""

    def test_update_model_forces_currency(self):
        """The generated update model emits currency=USD although it was never set.

        A partial PUT through the SDK would reset a non-USD tenant's currency;
        the module therefore sends the update with request_json(). When a
        regenerated SDK fails this (the CurrencyCode default dropped from the
        spec), the workaround can be retired.
        """
        request = sdk_models.UpdateTenantAccountRequest(name="x")

        assert marshal_json(request, sdk_models.UpdateTenantAccountRequest) == '{"name":"x","currency":"USD"}'
