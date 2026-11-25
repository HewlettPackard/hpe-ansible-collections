# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the hand-written setting_appliance module.

The module's behaviour (idempotency, check/diff mode, error handling) is
deliberately not unit-tested against a simulated Morpheus: that only proves
the module against its own model of the appliance. It is covered by the
integration target (tests/integration/targets/setting_appliance/), which runs
only against a live appliance.

What is here: the module against its generated schema and the SDK's models,
the wire shape of the one request it builds, one pin per API quirk the module
codes around -- the digests the appliance reports instead of its passwords,
the roles that must travel with the registration flag, the exchange URL the
API resets and will not take back, the refusal it answers as HTTP 200 -- and the
SDK contract that sends the PUT through request_json() rather than the
generated request model.
"""

from __future__ import annotations

import hashlib
import hmac
from typing import Any, Dict, Iterator
from unittest import mock

import pydantic
import pytest
from openapi import models as sdk_models
from openapi.utils import marshal_json

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import setting_appliance_gen
from ansible_collections.hpe.morpheus.plugins.modules import setting_appliance as settings_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def digest(password: str) -> str:
    """The digest the appliance reports for a password (ConfigUtility.hashSecret)."""
    return hmac.new(b"morpheus-secret-hash-key", password.encode("utf-8"), hashlib.sha256).hexdigest()


def existing_settings(sdk: mock.MagicMock, **fields: Any) -> None:
    """Make the GET return the canned settings with ``fields`` overridden."""
    sdk.appliance_settings.list_appliance_settings.side_effect = None
    sdk.appliance_settings.list_appliance_settings.return_value = payloads.list_appliance_settings(**fields)


def updated_settings(sdk: mock.MagicMock, **fields: Any) -> None:
    """Make the read-back after the PUT return the settings with ``fields`` overridden; call after existing_settings()."""
    sdk.appliance_settings.list_appliance_settings.side_effect = [
        sdk.appliance_settings.list_appliance_settings.return_value,
        payloads.list_appliance_settings(**fields),
    ]


@pytest.fixture
def put(sdk: mock.MagicMock) -> Iterator[mock.MagicMock]:
    """The module's PUT, which goes through request_json(); answers with the success envelope unless told otherwise."""
    with mock.patch.object(MorpheusModule, "request_json", autospec=True) as request_json:
        request_json.return_value = {"success": True}
        yield request_json


def put_body(put: mock.MagicMock) -> Dict[str, Any]:
    """The applianceSettings object the module sent."""
    assert put.call_args.args[1:] == ("PUT", "/api/appliance-settings")

    return put.call_args.kwargs["body"]["applianceSettings"]


# -- the module against its generated schema and the SDK's models ------------


def test_return_doc_matches_generated_schema():
    assert settings_module.RETURN.strip() == setting_appliance_gen.RETURN_DOC.strip()


def test_every_argument_is_classified():
    """Every generated argument is compared one way -- as a string, an
    integer, a boolean or a password digest -- and has one API name.

    A regenerated schema with a new attribute fails here until a human decides
    how the module manages it.
    """
    # A singleton: the generator adds no state argument (the resource has no
    # id to select or delete by), so every argument is a setting.
    assert "state" not in setting_appliance_gen.ARGUMENT_SPEC
    options = set(setting_appliance_gen.ARGUMENT_SPEC)
    buckets = {
        "STRING_FIELDS": set(settings_module.STRING_FIELDS),
        "CLEARABLE_INTEGER_FIELDS": set(settings_module.CLEARABLE_INTEGER_FIELDS),
        "PLAIN_INTEGER_FIELDS": set(settings_module.PLAIN_INTEGER_FIELDS),
        "BOOLEAN_FIELDS": set(settings_module.BOOLEAN_FIELDS),
        "PASSWORD_FIELDS": set(settings_module.PASSWORD_FIELDS),
        "MASKED_FIELDS": set(settings_module.MASKED_FIELDS),
    }

    for name in sorted(options):
        holders = [bucket for bucket, names in buckets.items() if name in names]
        assert len(holders) == 1, "%s is classified by %s; classify it exactly once" % (name, holders or "nothing")

    for bucket, names in buckets.items():
        stale = names - options
        assert not stale, "%s entries not in the generated schema: %s" % (bucket, sorted(stale))

    assert set(settings_module.WIRE_KEYS) == options

    # The write-only arguments are the two passwords, compared by digest; the
    # Twilio token, masked with no digest so compared by presence; and the
    # currency key, a string the API does return (so it is compared by value)
    # but which is never reported either. The registration trio is compared
    # like any other setting.
    write_only = set(settings_module.PASSWORD_FIELDS) | set(settings_module.MASKED_FIELDS) | {"currency_provider_api_key"}
    assert set(setting_appliance_gen.WRITE_ONLY_FIELDS) == write_only
    assert "currency_provider_api_key" in settings_module.STRING_FIELDS
    assert set(settings_module.REGISTRATION_FIELDS) <= set(settings_module.UPDATABLE_FIELDS)
    assert set(settings_module.CLEARABLE_INTEGER_FIELDS) | set(settings_module.PLAIN_INTEGER_FIELDS) == set(settings_module.INTEGER_FIELDS)

    # A singleton: nothing is created, so nothing is required or defaulted on
    # create, and nothing is immutable.
    assert setting_appliance_gen.CREATE_REQUIRED == []
    assert setting_appliance_gen.CREATE_DEFAULTS == {}
    assert setting_appliance_gen.IMMUTABLE_FIELDS == []


def test_wire_keys_are_the_api_attribute_names():
    """Every API name the module uses is one the SDK's response and request
    models declare, so a renamed attribute in the specification fails here
    rather than being silently ignored by the appliance."""
    get_names = {field.alias or name for name, field in sdk_models.ListApplianceSettingsApplianceSettings.model_fields.items()}
    put_names = {field.alias or name for name, field in sdk_models.UpdateApplianceSettingsApplianceSettings.model_fields.items()}

    wire = set(settings_module.WIRE_KEYS.values())

    assert wire <= put_names
    assert wire <= get_names
    assert {"smtpPasswordHash", "proxyPasswordHash"} <= get_names


def test_desired_and_current_state_are_normalised_alike():
    """"" means "no value" for a string, like the ""/null the API reports (a
    null does on its own), the integers the API reports as strings are read
    as integers, and a 0 stays a 0 -- it is refused, never read as a clear
    -- so the comparison is between like and like."""
    desired = settings_module.normalize_desired(
        setting_appliance_gen.SettingApplianceModel.from_dict(
            {"proxy_host": "", "proxy_port": None, "smtp_port": 465, "default_role_id": 0, "smtp_password": ""}
        )
    )
    assert (desired.proxy_host, desired.proxy_port, desired.smtp_port, desired.default_role_id, desired.smtp_password) == (None, None, 465, 0, None)

    current = settings_module.settings_from_api(
        sdk_models.ListApplianceSettingsApplianceSettings.model_validate(
            payloads.appliance_settings(proxyHost="", proxyPort=None, smtpPort="465", defaultRoleId="5", defaultUserRoleId="", corsAllowed="demo")
        )
    )
    assert (current.proxy_host, current.proxy_port, current.smtp_port, current.default_role_id, current.default_user_role_id) == (None, None, 465, 5, None)
    assert current.api_allowed_origins == "demo"


def test_a_setting_the_api_reports_in_an_unreadable_form_is_a_failure(sdk, put, run_module):
    """The appliance validates the ports and role ids only in some paths (a
    role id, for one, only while registration is being enabled), so the
    stored value can be anything; one that is not an integer fails the
    module with the setting named rather than with a traceback."""
    existing_settings(sdk, smtpPort="four-sixty-five")

    result = run_module(settings_module.main, {"smtp_port": 465})

    assert result["failed"] is True
    assert result["msg"] == "reading the appliance settings: smtp_port: the API reported 'four-sixty-five', not an integer"
    put.assert_not_called()


# -- the wire shape of the request --------------------------------------------


def test_update_sends_only_what_changes_and_clears_with_null(sdk, put, run_module):
    """The API binds just the keys present, so unchanged settings are left
    out; a null clears a string or an integer -- sent as JSON null, which the
    appliance stores as null, where it would store "" or "0" as given (a port
    of 0 is a port) -- and so does an empty string on a string; an integer
    that is set goes as a string -- the type the appliance stores and the
    sdkv2 resource has always sent. The result and the diff's after are the
    read-back, not the prediction."""
    existing_settings(sdk, corsAllowed="old", smtpPort="25", proxyHost="proxy.old", proxyPort="8080", dockerPrivilegedMode=False)
    updated_settings(sdk, corsAllowed="new", smtpPort="465", smtpServer="smtp.test", proxyHost=None, proxyPort=None, smtpMailFrom="info@gomorpheus.com")

    result = run_module(
        settings_module.main,
        {
            "api_allowed_origins": "new",
            "smtp_port": 465,
            "smtp_server": "smtp.test",
            "smtp_from_address": "",
            "proxy_host": None,
            "proxy_port": None,
            "docker_privileged_mode": False,
        },
    )

    assert put_body(put) == {
        "corsAllowed": "new",
        "smtpPort": "465",
        "smtpServer": "smtp.test",
        "smtpMailFrom": None,
        "proxyHost": None,
        "proxyPort": None,
    }
    assert result["changed"] is True
    assert result["setting_appliance"]["smtp_port"] == 465
    assert result["setting_appliance"]["proxy_host"] is None
    assert "smtp_password" not in result["setting_appliance"]
    assert result["diff"]["before"]["proxy_port"] == 8080
    assert result["diff"]["after"]["proxy_port"] is None
    # The API reports its default sender for a cleared smtp_from_address;
    # the diff says what the appliance holds, not what was asked.
    assert result["diff"]["after"]["smtp_from_address"] == "info@gomorpheus.com"
    assert result["diff"]["after"] == result["setting_appliance"]


# -- API quirks the module codes around ---------------------------------------


def test_passwords_are_compared_by_the_digest_the_appliance_reports(sdk, put, run_module):
    """The API never returns a password, only its HMAC-SHA256 digest
    (smtpPasswordHash, proxyPasswordHash); the module hashes the password it
    is given the same way, so a password that is already set is not sent
    again, and a null (or "") clears one the appliance has."""
    existing_settings(sdk, smtpPasswordHash=digest("Password12").upper(), proxyPasswordHash=None)

    result = run_module(settings_module.main, {"smtp_password": "Password12", "proxy_password": None})

    assert result["changed"] is False
    put.assert_not_called()

    existing_settings(sdk, smtpPasswordHash=digest("Password12"), proxyPasswordHash=digest("secret"))
    updated_settings(sdk, smtpPasswordHash=digest("Password13"), proxyPasswordHash=None)

    result = run_module(settings_module.main, {"smtp_password": "Password13", "proxy_password": ""})

    assert put_body(put) == {"smtpPassword": "Password13", "proxyPassword": None}
    assert result["changed"] is True
    assert result["diff"]["before"]["smtp_password"] == "<set>"
    assert result["diff"]["after"]["smtp_password"] == "<updated>"
    assert result["diff"]["before"]["proxy_password"] == "<set>"
    assert result["diff"]["after"]["proxy_password"] is None
    assert "smtp_password" not in result["setting_appliance"]


def test_a_clear_goes_by_the_mask_when_the_appliance_reports_no_digest(sdk, put, run_module):
    """The API masks a password that is set (ConfigUtility.maskSecret) on
    every release; the digest is the newer addition. A null clears a password
    the appliance masks but reports no digest for, and is no change when
    the appliance reports neither."""
    existing_settings(sdk, smtpPassword="************", smtpPasswordHash=None, proxyPassword=None, proxyPasswordHash=None)
    updated_settings(sdk, smtpPassword=None, smtpPasswordHash=None)

    result = run_module(settings_module.main, {"smtp_password": None, "proxy_password": None})

    assert put_body(put) == {"smtpPassword": None}
    assert result["changed"] is True
    assert result["diff"]["before"]["smtp_password"] == "<set>"
    assert result["diff"]["after"]["smtp_password"] is None
    assert "proxy_password" not in result["diff"]["before"]


def test_a_digest_the_module_cannot_reproduce_is_warned_about(sdk, put, run_module):
    """The idempotency of the passwords rests on the appliance hashing them
    the way the module does. When the read-back after a send reports no
    digest, or one the module does not compute, the password would be
    re-sent on every run; the module says so once, when it can be seen."""
    existing_settings(sdk, smtpPasswordHash=None, proxyPasswordHash=None)
    updated_settings(sdk, smtpPasswordHash="not-the-hmac-the-module-computes", proxyPasswordHash=None)

    with mock.patch.object(MorpheusModule, "warn") as warn:
        result = run_module(settings_module.main, {"smtp_password": "Password12", "proxy_password": "Secret34"})

    assert result["changed"] is True
    messages = [call.args[0] for call in warn.call_args_list]
    assert len(messages) == 2
    assert messages[0].startswith("smtp_password: the appliance's digest of the password just sent is not the one the module computes")
    assert messages[1].startswith("proxy_password: the appliance reports no digest for it")

    # A matching read-back warns about nothing, and a clear has no digest to check.
    existing_settings(sdk, smtpPasswordHash=digest("old"), proxyPasswordHash=digest("secret"))
    updated_settings(sdk, smtpPasswordHash=digest("Password12").upper(), proxyPasswordHash=None)

    with mock.patch.object(MorpheusModule, "warn") as warn:
        run_module(settings_module.main, {"smtp_password": "Password12", "proxy_password": ""})

    warn.assert_not_called()


def test_null_clears_a_reference_or_port_and_zero_is_refused_there_but_a_value_elsewhere(sdk, put, run_module):
    """A null clears an integer reference or port (sent as JSON null). 0 is
    refused for them before any call -- the appliance would store "0", a
    port of 0 -- but is a value for the policy and retention settings (a
    disabled expiry, say), which the API would also refuse to blank, and
    which a null therefore leaves alone."""
    existing_settings(sdk, smtpPort="465", expirePwdDays="90", disableAfterAttempts="5", defaultVdiGateway="3")
    updated_settings(sdk, smtpPort=None, expirePwdDays="0", disableAfterAttempts="5", defaultVdiGateway=None)

    result = run_module(
        settings_module.main,
        {"smtp_port": None, "expire_password_after_days": 0, "disable_user_after_attempts": None, "default_vdi_gateway_id": None},
    )

    assert put_body(put) == {"smtpPort": None, "expirePwdDays": "0", "defaultVdiGateway": None}
    assert result["setting_appliance"]["expire_password_after_days"] == 0
    assert result["setting_appliance"]["smtp_port"] is None

    put.reset_mock()
    sdk.appliance_settings.list_appliance_settings.reset_mock()
    result = run_module(settings_module.main, {"smtp_port": 0, "proxy_port": 0})

    assert result["failed"] is True
    assert result["msg"] == (
        "proxy_port cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it; "
        "smtp_port cannot be 0: Morpheus would store 0, not clear it; set it to null to clear it"
    )
    put.assert_not_called()
    sdk.appliance_settings.list_appliance_settings.assert_not_called()


def test_a_masked_token_is_compared_by_presence(sdk, put, run_module):
    """The API masks the Twilio token and reports no digest, so a value it
    holds cannot be compared: the token is sent when the appliance has none,
    cleared with null, left alone when one is held, and sent again only with
    update_secrets=always -- shown in the diff by presence, never by value."""
    existing_settings(sdk, twilioAuthToken=None)
    updated_settings(sdk, twilioAuthToken="************")

    result = run_module(settings_module.main, {"twilio_auth_token": "tok-1"})

    assert put_body(put) == {"twilioAuthToken": "tok-1"}
    assert result["diff"]["before"]["twilio_auth_token"] is None
    assert result["diff"]["after"]["twilio_auth_token"] == "<updated>"
    assert "twilio_auth_token" not in result["setting_appliance"]
    assert "tok-1" not in repr(result["setting_appliance"]) and "tok-1" not in repr(result["diff"])

    put.reset_mock()
    existing_settings(sdk, twilioAuthToken="************")

    result = run_module(settings_module.main, {"twilio_auth_token": "tok-2"})

    assert result["changed"] is False
    put.assert_not_called()

    updated_settings(sdk, twilioAuthToken="************")

    run_module(settings_module.main, {"twilio_auth_token": "tok-2", "update_secrets": "always"})

    assert put_body(put) == {"twilioAuthToken": "tok-2"}

    existing_settings(sdk, twilioAuthToken="************")
    updated_settings(sdk, twilioAuthToken=None)

    result = run_module(settings_module.main, {"twilio_auth_token": None})

    assert put_body(put) == {"twilioAuthToken": None}
    assert result["diff"]["before"]["twilio_auth_token"] == "<set>"
    assert result["diff"]["after"]["twilio_auth_token"] is None


def test_the_currency_key_is_compared_by_value_but_never_reported(sdk, put, run_module):
    """The API returns currencyKey in clear (unlike the passwords, which it
    masks), so the module compares it like any other string; but it is a
    credential, so it is kept out of the result and shown in the diff only as
    <set>/<updated> -- whether or not the task set it (no_log masks only a
    value the task passed in)."""
    existing_settings(sdk, currencyKey="5a4b220e")

    result = run_module(settings_module.main, {"currency_provider_api_key": "5a4b220e"})

    assert result["changed"] is False
    assert "currency_provider_api_key" not in result["setting_appliance"]
    put.assert_not_called()

    updated_settings(sdk, currencyKey="5a4b220e", corsAllowed="demo")

    result = run_module(settings_module.main, {"api_allowed_origins": "demo"})

    assert "currency_provider_api_key" not in result["setting_appliance"]
    assert "currency_provider_api_key" not in result["diff"]["before"]
    assert "5a4b220e" not in repr(result)

    existing_settings(sdk, currencyKey="5a4b220e")
    updated_settings(sdk, currencyKey=None)

    result = run_module(settings_module.main, {"currency_provider_api_key": ""})

    assert put_body(put) == {"currencyKey": None}
    assert result["diff"]["before"]["currency_provider_api_key"] == "<set>"
    assert result["diff"]["after"]["currency_provider_api_key"] is None
    assert "5a4b220e" not in repr(result)


def test_the_registration_flag_and_the_default_roles_travel_together(sdk, put, run_module):
    """The API validates the roles of the request it receives, and only when
    the flag it receives is true, so whichever of the three changes, the
    other two go with it;
    a run that would leave registration on without a role fails before the
    PUT, as the API would refuse it."""
    existing_settings(sdk, registrationEnabled=False, defaultRoleId="5", defaultUserRoleId="10")
    updated_settings(sdk, registrationEnabled=True, defaultRoleId="5", defaultUserRoleId="10")

    run_module(settings_module.main, {"registration_enabled": True})

    assert put_body(put) == {"registrationEnabled": True, "defaultRoleId": "5", "defaultUserRoleId": "10"}

    existing_settings(sdk, registrationEnabled=True, defaultRoleId="5", defaultUserRoleId="10")
    updated_settings(sdk, registrationEnabled=True, defaultRoleId="7", defaultUserRoleId="10")

    run_module(settings_module.main, {"default_role_id": 7})

    assert put_body(put) == {"registrationEnabled": True, "defaultRoleId": "7", "defaultUserRoleId": "10"}

    put.reset_mock()
    existing_settings(sdk, registrationEnabled=False, defaultRoleId=None, defaultUserRoleId="10")

    result = run_module(settings_module.main, {"registration_enabled": True})

    assert result["failed"] is True
    assert result["msg"] == (
        "enabling tenant registration requires default_role_id and default_user_role_id; the appliance has no default_role_id and the task does not give one"
    )
    put.assert_not_called()

    existing_settings(sdk, registrationEnabled=True, defaultRoleId="5", defaultUserRoleId="10")

    result = run_module(settings_module.main, {"default_user_role_id": None})

    assert result["failed"] is True
    assert result["msg"] == "default_user_role_id cannot be cleared while tenant registration is enabled"
    put.assert_not_called()

    # Turning registration off is how the roles are dropped.
    updated_settings(sdk, registrationEnabled=False, defaultRoleId=None, defaultUserRoleId="10")

    run_module(settings_module.main, {"registration_enabled": False, "default_role_id": None})

    assert put_body(put) == {"registrationEnabled": False, "defaultRoleId": None, "defaultUserRoleId": "10"}


def test_the_exchange_url_is_never_sent(sdk, put, run_module):
    """The API resets exchangeUrl to its default on every update that does
    not carry it -- and refuses one that does: ApplianceSettingsController
    .update() validates every key against applianceUrl, internalApplianceUrl
    and the seeded 'appliance' setting types (lines 145-152 on dev-9.0)
    before the branch that would consume exchangeUrl (line 158), and no such
    setting type is seeded. Echoing the appliance's value back, the obvious
    fix, would therefore fail every update; the module leaves the key out
    and documents the reset. Should Morpheus accept the key one day, this
    is the pin to revisit."""
    existing_settings(sdk, exchangeUrl="https://exchange.test")
    updated_settings(sdk, exchangeUrl="https://share.morpheusdata.com", corsAllowed="demo")

    run_module(settings_module.main, {"api_allowed_origins": "demo"})

    assert put_body(put) == {"corsAllowed": "demo"}


def test_a_refusal_answered_as_http_200_is_a_failure(sdk, put, run_module):
    """The appliance-settings PUT renders a validation failure as HTTP 200
    with success:false and the errors, which the SDK's transport does not
    raise on; the module reads the envelope and fails with the errors, built
    into the message the way api_call() builds it for a 4XX."""
    existing_settings(sdk, registrationEnabled=False, defaultRoleId="5", defaultUserRoleId="10")
    put.return_value = {"success": False, "errors": {"defaultRoleId": "Default Tenant Role not found for '99'"}}

    result = run_module(settings_module.main, {"registration_enabled": True, "default_role_id": 99})

    assert result["failed"] is True
    assert result["msg"] == "updating the appliance settings: defaultRoleId: Default Tenant Role not found for '99'"
    assert result["errors"] == {"defaultRoleId": "Default Tenant Role not found for '99'"}
    # What api_call() reports for a 4XX: the status and the request, credentials redacted.
    assert result["status_code"] == 200
    assert result["api_request"] == {
        "method": "PUT",
        "url": "https://morpheus.test/api/appliance-settings",
        "body": {"applianceSettings": {"registrationEnabled": True, "defaultRoleId": "99", "defaultUserRoleId": "10"}},
    }
    # The settings are not re-read after a refusal.
    assert sdk.appliance_settings.list_appliance_settings.call_count == 1

    put.return_value = {"success": False, "errors": {"smtpPassword": "too short"}}

    result = run_module(settings_module.main, {"smtp_password": "x", "currency_provider_api_key": "k"})

    assert result["api_request"]["body"] == {"applianceSettings": {"smtpPassword": "[REDACTED]", "currencyKey": "[REDACTED]"}}
    assert "\"x\"" not in repr(result) and "'x'" not in repr(result["api_request"])

    put.return_value = {"success": False, "msg": "No data provided"}

    result = run_module(settings_module.main, {"registration_enabled": True, "default_role_id": 99})

    assert result["msg"] == "updating the appliance settings: No data provided"
    assert "errors" not in result


def test_there_is_no_state_argument(sdk, put, run_module):
    """A singleton: there is nothing to create or delete, so the generated
    schema has no state argument, and AnsibleModule rejects one before any
    API call."""
    result = run_module(settings_module.main, {"state": "absent"})

    assert result["failed"] is True
    assert "Unsupported parameters" in result["msg"] and "state" in result["msg"]
    sdk.appliance_settings.list_appliance_settings.assert_not_called()
    put.assert_not_called()


class TestSDKContract:
    """The SDK behaviours the module relies on and codes around."""

    def test_the_response_model_reports_the_integers_as_strings(self):
        # The appliance stores every setting as a string and the response
        # model types them so; settings_from_api() converts (see to_int).
        settings = sdk_models.ListApplianceSettingsApplianceSettings.model_validate({"smtpPort": "465", "proxyPort": "3128", "defaultRoleId": "5"})

        assert (settings.smtp_port, settings.proxy_port, settings.default_role_id) == ("465", "3128", "5")

    def test_the_typed_request_model_cannot_clear_an_integer_setting(self):
        # Why the PUT goes through request_json(): the request model types
        # smtpPort and the role ids as integers (and proxyPort as a string),
        # so it can neither carry the "" that clears one nor a None (dropped
        # on serialisation, or sent as null for the nullable proxyPort). The
        # defect is the specification's -- morpheus-openapi,
        # components/schemas/applianceSettingsUpdate.yaml types them so,
        # while the appliance stores every setting as a string and takes ""
        # as the clear. Fails once the specification lets them be cleared
        # through the model -- the cue to reconsider the escape hatch.
        with pytest.raises(pydantic.ValidationError):
            sdk_models.UpdateApplianceSettingsApplianceSettings.model_validate({"smtpPort": ""})

        with pytest.raises(pydantic.ValidationError):
            sdk_models.UpdateApplianceSettingsApplianceSettings.model_validate({"proxyPort": 3128})

        request = sdk_models.UpdateApplianceSettingsRequest(
            appliance_settings=sdk_models.UpdateApplianceSettingsApplianceSettings.model_validate({"smtpPort": None, "defaultRoleId": None, "proxyPort": None})
        )

        assert marshal_json(request, sdk_models.UpdateApplianceSettingsRequest) == '{"applianceSettings":{"proxyPort":null}}'
