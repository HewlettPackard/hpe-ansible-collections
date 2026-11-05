#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: setting_appliance
short_description: Manage the Morpheus appliance settings
version_added: 0.1.0
description:
  - Configure the appliance-wide settings of an HPE Morpheus appliance - the
    appliance URLs, the API's allowed origins, tenant registration, Docker
    privileged mode, the SMTP server, the proxy, the currency provider, the
    password policy, user sessions and deactivation, data retention, cloud and
    cluster sync intervals, the Agent and SSH flags, the default locale and VDI
    gateway, dashboards, Murph and Twilio.
  - The settings are a singleton. They always exist and cannot be deleted, so
    there is nothing to create or remove and the module has no C(state)
    argument; every run reads them, sends the attributes that differ and reads
    them back.
  - Arguments that are omitted leave the corresponding setting unchanged, and
    only the attributes that differ are sent to the API.
  - Set a string argument to an empty string, or a reference or port
    (O(default_role_id), O(default_user_role_id), O(default_vdi_gateway_id),
    O(smtp_port), O(proxy_port)) to V(0), to clear it. The other integer
    settings cannot be cleared - V(0) is a value to them (a disabled policy),
    and the API refuses a blank for the rest - so set the appliance's default
    instead.
  - The API never returns O(smtp_password) or O(proxy_password), only a digest
    of each. The module compares the digest of the password it is given with
    the appliance's, so a password that is already set is not sent again and the
    task reports no change. An empty string clears a password.
  - O(currency_provider_api_key) is compared with the key the appliance holds
    (the API does return it), so a key that is already set is no change either.
    O(twilio_auth_token) the API masks with no digest, so it can only be
    compared by presence - it is sent when the appliance has none, cleared with
    an empty string, and sent again only with O(update_secrets=always), which
    always reports a change. None of the four credentials is ever returned; the
    diff shows them only as C(<set>), C(<updated>) or null.
  - Enabling O(registration_enabled) requires a default tenant role and a
    default user role, which the API validates in the request it receives. The
    module therefore sends O(default_role_id) and O(default_user_role_id) along
    with the flag, taking the appliance's current values when the task does not
    give them, and fails when neither has one. A change to either role is sent
    with the registration flag for the same reason, so the API validates the new
    role whenever registration is enabled.
author:
  - Hewlett Packard Enterprise (@HPE)
options:
  update_secrets:
    description:
      - V(when_unset) sends O(twilio_auth_token) only when the appliance holds
        none (the API masks it with no digest, so a value it holds cannot be
        compared).
      - V(always) sends it on every run it is given, which always reports a
        change. The passwords and the currency key are compared by digest and
        by value respectively and are not affected.
    type: str
    choices: [when_unset, always]
    default: when_unset
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.setting_appliance_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.setting_appliance_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - These settings apply to the whole appliance, every tenant and every user.
    Changing O(appliance_url) changes the URL the agents are installed from, and
    O(proxy_host) routes the appliance's outbound traffic through the proxy as
    soon as it is set.
  - Every update through the API resets the plugin exchange URL (C(exchangeUrl)
    under Administration > Settings > Appliance, not a setting of this module)
    to its default, C(https://share.morpheusdata.com). The endpoint resets it
    when the request does not carry it and refuses a request that does (it is
    not one of the settings it accepts), so the module cannot preserve another
    value. An appliance using another exchange needs it set again in the UI
    after a change made with this module.
  - The appliance reports the password digests as C(smtpPasswordHash) and
    C(proxyPasswordHash), HMAC-SHA256 with a key fixed in the appliance's own
    code, which the module mirrors. On an appliance that does not report them,
    or should a release change the key, the module cannot tell that the
    password the task gives is the one already set, so it is sent on every run
    and the task always reports a change; the module warns when it sends a
    password and the digest the appliance then reports is missing or is not
    the one it computes. Whether a password is set at all the API reports
    apart from the digest (it masks one that is), so an empty string clears a
    password on any appliance. Nothing else is affected.
  - The API reports C(info@gomorpheus.com) as the sender address when none is
    set, so clearing O(smtp_from_address) reads back as that address and the
    task reports a change on every run; set it to an address instead.
'''

EXAMPLES = r'''
- name: Configure the SMTP server
  hpe.morpheus.setting_appliance:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    smtp_from_address: morpheus@example.com
    smtp_server: smtp.example.com
    smtp_port: 587
    smtp_use_tls: true
    smtp_username: morpheus
    smtp_password: "{{ smtp_password }}"

- name: Route the appliance through a proxy, except for the local networks
  hpe.morpheus.setting_appliance:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    proxy_host: proxy.example.com
    proxy_port: 3128
    no_proxy: 10.0.0.0/8,localhost,127.0.0.1

- name: Enable tenant registration with its default roles
  hpe.morpheus.setting_appliance:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    registration_enabled: true
    default_role_id: 5
    default_user_role_id: 10

- name: Clear the proxy and the currency provider's key
  hpe.morpheus.setting_appliance:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    proxy_host: ""
    proxy_port: 0
    proxy_user: ""
    proxy_password: ""
    currency_provider_api_key: ""
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.setting_appliance_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
setting_appliance:
  description:
    - The setting_appliance object.
  returned: success
  type: dict
  contains:
    agent_ssl_verify:
      description:
        - Whether the Agent verifies the appliance's TLS certificate.
      returned: success
      type: bool
    api_allowed_origins:
      description:
        - >-
          A CORS-related field which specifies the origins that are allowed to access the Morpheus
          API.
      returned: success
      type: str
    appliance_url:
      description:
        - The default URL used for Agent install and Agent functionality.
      returned: success
      type: str
    cloud_sync_interval_seconds:
      description:
        - Seconds between two syncs of a cloud (at least 300).
      returned: success
      type: int
    cluster_sync_interval_seconds:
      description:
        - Seconds between two syncs of a cluster (at least 60).
      returned: success
      type: int
    currency_provider:
      description:
        - The currency provider (openexchange or fixer).
      returned: success
      type: str
    dashboards_to_display:
      description:
        - Comma-separated IDs of the dashboards to display.
      returned: success
      type: str
    default_locale:
      description:
        - The appliance's default locale, which overrides the users' browser preferences.
      returned: success
      type: str
    default_role_id:
      description:
        - The ID of the default tenant role assigned on registration.
      returned: success
      type: int
    default_user_role_id:
      description:
        - The ID of the default user role assigned on registration.
      returned: success
      type: int
    default_vdi_gateway_id:
      description:
        - The ID of the default VDI gateway.
      returned: success
      type: int
    disable_ssh_password_auth:
      description:
        - Whether SSH password authentication to the appliance is disabled.
      returned: success
      type: bool
    disable_user_after_attempts:
      description:
        - Failed sign-in attempts after which a user is disabled; 0 disables the feature.
      returned: success
      type: int
    disable_user_after_days_inactive:
      description:
        - Days of inactivity after which a user is disabled; 0 disables the feature.
      returned: success
      type: int
    docker_privileged_mode:
      description:
        - Whether Docker privileged mode is enabled.
      returned: success
      type: bool
    enable_murph:
      description:
        - Whether the Murph AI services are enabled.
      returned: success
      type: bool
    expire_password_after_days:
      description:
        - Days after which a user's password expires; 0 disables expiry.
      returned: success
      type: int
    http_approvelist_hosts:
      description:
        - >-
          Comma-separated IPs or hostnames that HTTP tasks and REST option lists may reach; when
          unset, only the deny list applies.
      returned: success
      type: str
    http_blacklist_hosts:
      description:
        - Comma-separated IPs or hostnames that HTTP tasks and REST option lists may not reach.
      returned: success
      type: str
    incident_retainment_period:
      description:
        - Days incidents are retained.
      returned: success
      type: int
    internal_appliance_url:
      description:
        - An override for the default appliance URL when PXE boot is utilized.
      returned: success
      type: str
    invoice_retainment_period:
      description:
        - Days invoices are retained (at least 1).
      returned: success
      type: int
    max_option_list_size:
      description:
        - >-
          The maximum size of an option list, in thousands of entries (1 to 10000); raising it can
          slow the appliance.
      returned: success
      type: int
    no_agent:
      description:
        - Whether Agent installation is disabled appliance-wide.
      returned: success
      type: bool
    no_proxy:
      description:
        - >-
          Comma-separated hosts, domains or CIDR ranges the appliance reaches directly rather than
          through the proxy (for example `10.0.0.0/8,localhost,127.0.0.1`).
      returned: success
      type: str
    password_min_length:
      description:
        - The minimum length of a user's password.
      returned: success
      type: int
    password_min_numbers:
      description:
        - The minimum number of digits in a user's password.
      returned: success
      type: int
    password_min_symbols:
      description:
        - The minimum number of symbols in a user's password.
      returned: success
      type: int
    password_min_upper_case:
      description:
        - The minimum number of upper-case letters in a user's password.
      returned: success
      type: int
    proxy_domain:
      description:
        - The proxy domain name.
      returned: success
      type: str
    proxy_host:
      description:
        - The hostname or IP address of the proxy host.
      returned: success
      type: str
    proxy_port:
      description:
        - The proxy host port.
      returned: success
      type: int
    proxy_user:
      description:
        - The username for authenticating to the proxy.
      returned: success
      type: str
    proxy_workstation:
      description:
        - The proxy workstation.
      returned: success
      type: str
    registration_enabled:
      description:
        - >-
          Whether tenant registration is enabled. Enabling it requires a default tenant role and a
          default user role to be set.
      returned: success
      type: bool
    reports_retainment_period:
      description:
        - Days reports are retained (0 or more).
      returned: success
      type: int
    smtp_from_address:
      description:
        - The email address to send system emails from.
      returned: success
      type: str
    smtp_port:
      description:
        - The SMTP server port.
      returned: success
      type: int
    smtp_server:
      description:
        - The hostname or IP address of the SMTP server.
      returned: success
      type: str
    smtp_use_ssl:
      description:
        - Whether to use SSL when connecting to the SMTP server.
      returned: success
      type: bool
    smtp_use_tls:
      description:
        - Whether to use TLS when connecting to the SMTP server.
      returned: success
      type: bool
    smtp_username:
      description:
        - The username for the user account used to authenticate to the SMTP server.
      returned: success
      type: str
    stats_retainment_period:
      description:
        - "Days stats are retained: 30, 60 or 90."
      returned: success
      type: int
    twilio_account_sid:
      description:
        - The Twilio account SID for SMS notifications.
      returned: success
      type: str
    twilio_sms_from:
      description:
        - The Twilio phone number SMS notifications are sent from.
      returned: success
      type: str
    usage_retainment_period:
      description:
        - Days usage data is retained (1 to 365).
      returned: success
      type: int
    user_browser_session_timeout:
      description:
        - Minutes of inactivity after which a browser session ends.
      returned: success
      type: int
    user_browser_session_warning:
      description:
        - Minutes before the session timeout at which the user is warned.
      returned: success
      type: int
    warn_user_days_before_disable:
      description:
        - >-
          Days before deactivation at which an inactive user is warned by email; 0 disables the
          warning.
      returned: success
      type: int
'''

import hashlib
import hmac
from typing import TYPE_CHECKING, Any, Dict, Optional

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import REDACTED, MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import setting_appliance_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models

SettingApplianceModel = schema.SettingApplianceModel

SETTINGS_PATH = "/api/appliance-settings"

# The key the appliance HMACs its secrets with before reporting them
# (ConfigUtility.hashSecret: HMAC-SHA256 with a fixed key, "deterministic for
# drift detection"). Hashing a password the same way tells whether it is the
# one the appliance holds without the API ever returning it.
SECRET_HASH_KEY = b"morpheus-secret-hash-key"

# Each argument's attribute in the API's applianceSettings object, as the
# GET response reports it and the PUT body sends it.
WIRE_KEYS: Dict[str, str] = {
    "agent_ssl_verify": "agentSSLVerify",
    "api_allowed_origins": "corsAllowed",
    "appliance_url": "applianceUrl",
    "cloud_sync_interval_seconds": "cloudSyncIntervalSeconds",
    "cluster_sync_interval_seconds": "clusterSyncIntervalSeconds",
    "currency_provider": "currencyProvider",
    "currency_provider_api_key": "currencyKey",
    "dashboards_to_display": "dashboardsToDisplay",
    "default_locale": "defaultLocale",
    "default_role_id": "defaultRoleId",
    "default_user_role_id": "defaultUserRoleId",
    "default_vdi_gateway_id": "defaultVdiGateway",
    "disable_ssh_password_auth": "disableSSHPasswordAuth",
    "disable_user_after_attempts": "disableAfterAttempts",
    "disable_user_after_days_inactive": "disableAfterDaysInactive",
    "docker_privileged_mode": "dockerPrivilegedMode",
    "enable_murph": "enableMurph",
    "expire_password_after_days": "expirePwdDays",
    "http_approvelist_hosts": "httpApprovelistHosts",
    "http_blacklist_hosts": "httpBlacklistHosts",
    "incident_retainment_period": "incidentRetainmentPeriod",
    "internal_appliance_url": "internalApplianceUrl",
    "invoice_retainment_period": "invoiceRetainmentPeriod",
    "max_option_list_size": "maxOptionListSize",
    "no_agent": "noAgent",
    "no_proxy": "noProxy",
    "password_min_length": "passwordMinLength",
    "password_min_numbers": "passwordMinNumbers",
    "password_min_symbols": "passwordMinSymbols",
    "password_min_upper_case": "passwordMinUpperCase",
    "proxy_domain": "proxyDomain",
    "proxy_host": "proxyHost",
    "proxy_password": "proxyPassword",
    "proxy_port": "proxyPort",
    "proxy_user": "proxyUser",
    "proxy_workstation": "proxyWorkstation",
    "registration_enabled": "registrationEnabled",
    "reports_retainment_period": "reportsRetainmentPeriod",
    "smtp_from_address": "smtpMailFrom",
    "smtp_password": "smtpPassword",
    "smtp_port": "smtpPort",
    "smtp_server": "smtpServer",
    "smtp_use_ssl": "smtpSSL",
    "smtp_use_tls": "smtpTLS",
    "smtp_username": "smtpUser",
    "stats_retainment_period": "statsRetainmentPeriod",
    "twilio_account_sid": "twilioAccountSid",
    "twilio_auth_token": "twilioAuthToken",
    "twilio_sms_from": "twilioSmsFrom",
    "usage_retainment_period": "usageRetainmentPeriod",
    "user_browser_session_timeout": "userBrowserSessionTimeout",
    "user_browser_session_warning": "userBrowserSessionWarning",
    "warn_user_days_before_disable": "warnUserDaysBefore",
}

# Settings compared with the appliance's value; an empty string clears one.
# The appliance stores every setting as a string and reports a cleared one as
# "" or null, both of which read as None here.
STRING_FIELDS = [
    "api_allowed_origins",
    "appliance_url",
    "currency_provider",
    "currency_provider_api_key",
    "dashboards_to_display",
    "default_locale",
    "http_approvelist_hosts",
    "http_blacklist_hosts",
    "internal_appliance_url",
    "no_proxy",
    "proxy_domain",
    "proxy_host",
    "proxy_user",
    "proxy_workstation",
    "smtp_from_address",
    "smtp_server",
    "smtp_username",
    "twilio_account_sid",
    "twilio_sms_from",
]

# Integer references and ports; 0 clears one (sent as "", the only clear the
# API takes: every setting is a string to it, including the ports and the ids
# it reports as strings).
CLEARABLE_INTEGER_FIELDS = ["default_role_id", "default_user_role_id", "default_vdi_gateway_id", "proxy_port", "smtp_port"]

# Integer settings where 0 is a value (a disabled policy, a zero retention)
# or the API refuses a blank ("" is not a number to its validation), so none
# of them clears; set the appliance's default instead.
PLAIN_INTEGER_FIELDS = [
    "cloud_sync_interval_seconds",
    "cluster_sync_interval_seconds",
    "disable_user_after_attempts",
    "disable_user_after_days_inactive",
    "expire_password_after_days",
    "incident_retainment_period",
    "invoice_retainment_period",
    "max_option_list_size",
    "password_min_length",
    "password_min_numbers",
    "password_min_symbols",
    "password_min_upper_case",
    "reports_retainment_period",
    "stats_retainment_period",
    "usage_retainment_period",
    "user_browser_session_timeout",
    "user_browser_session_warning",
    "warn_user_days_before_disable",
]

INTEGER_FIELDS = CLEARABLE_INTEGER_FIELDS + PLAIN_INTEGER_FIELDS

BOOLEAN_FIELDS = [
    "agent_ssl_verify",
    "disable_ssh_password_auth",
    "docker_privileged_mode",
    "enable_murph",
    "no_agent",
    "registration_enabled",
    "smtp_use_ssl",
    "smtp_use_tls",
]

UPDATABLE_FIELDS = STRING_FIELDS + INTEGER_FIELDS + BOOLEAN_FIELDS

# Compared by digest rather than by value (the API reports <name>Hash, never
# the password). With currency_provider_api_key -- which the API does return,
# so it is compared by value -- and the masked token below, these are the
# schema's WRITE_ONLY_FIELDS: never in the result, shown in the diff as
# <set>/<updated>.
PASSWORD_FIELDS = ["smtp_password", "proxy_password"]

# Masked by the API with no digest ("************" when one is set, null when
# none), so it can be compared by presence only: sent when the appliance has
# none, cleared with "", and re-sent only with update_secrets=always.
MASKED_FIELDS = ["twilio_auth_token"]

# Sent together whenever one of them changes: the API validates the two roles
# of the request it receives, and only when the flag it receives is true.
REGISTRATION_FIELDS = ["registration_enabled", "default_role_id", "default_user_role_id"]

# What the API reports for a masked secret that is set.
MASK = "************"


def secret_digest(value: Optional[str]) -> Optional[str]:
    """The digest the appliance reports for a secret: HMAC-SHA256 hex, None for no secret."""
    if not value:
        return None

    return hmac.new(SECRET_HASH_KEY, value.encode("utf-8"), hashlib.sha256).hexdigest()


def blank_to_none(value: Any) -> Any:
    """The API's two spellings of "no value" ("" and null) as None."""
    value = unset_to_none(value)

    return None if value == "" else value


class ApiValueError(ValueError):
    """A value the API reported in a form the module cannot read (a port that is not a number)."""


def to_int(value: Any, name: str) -> Optional[int]:
    """An integer the API reports as a string ("465"), or None when it reports none."""
    value = blank_to_none(value)

    if value is None:
        return None

    try:
        return int(value)
    except (TypeError, ValueError):
        raise ApiValueError("%s: the API reported %r, not an integer" % (name, value)) from None


def settings_from_api(api: sdk_models.ListApplianceSettingsApplianceSettings) -> SettingApplianceModel:
    """Map the SDK's appliance-settings response model to the generated model."""
    return SettingApplianceModel(
        api_allowed_origins=blank_to_none(api.cors_allowed),
        appliance_url=blank_to_none(api.appliance_url),
        currency_provider=blank_to_none(api.currency_provider),
        currency_provider_api_key=blank_to_none(api.currency_key),
        default_role_id=to_int(api.default_role_id, "default_role_id"),
        default_user_role_id=to_int(api.default_user_role_id, "default_user_role_id"),
        docker_privileged_mode=unset_to_none(api.docker_privileged_mode),
        internal_appliance_url=blank_to_none(api.internal_appliance_url),
        no_proxy=blank_to_none(api.no_proxy),
        proxy_domain=blank_to_none(api.proxy_domain),
        proxy_host=blank_to_none(api.proxy_host),
        proxy_port=to_int(api.proxy_port, "proxy_port"),
        proxy_user=blank_to_none(api.proxy_user),
        proxy_workstation=blank_to_none(api.proxy_workstation),
        registration_enabled=unset_to_none(api.registration_enabled),
        smtp_from_address=blank_to_none(api.smtp_mail_from),
        smtp_port=to_int(api.smtp_port, "smtp_port"),
        smtp_server=blank_to_none(api.smtp_server),
        smtp_use_ssl=unset_to_none(api.smtp_ssl),
        smtp_use_tls=unset_to_none(api.smtp_tls),
        smtp_username=blank_to_none(api.smtp_user),
        agent_ssl_verify=unset_to_none(api.agent_ssl_verify),
        cloud_sync_interval_seconds=to_int(api.cloud_sync_interval_seconds, "cloud_sync_interval_seconds"),
        cluster_sync_interval_seconds=to_int(api.cluster_sync_interval_seconds, "cluster_sync_interval_seconds"),
        dashboards_to_display=blank_to_none(api.dashboards_to_display),
        default_locale=blank_to_none(api.default_locale),
        default_vdi_gateway_id=to_int(api.default_vdi_gateway, "default_vdi_gateway_id"),
        disable_user_after_attempts=to_int(api.disable_after_attempts, "disable_user_after_attempts"),
        disable_user_after_days_inactive=to_int(api.disable_after_days_inactive, "disable_user_after_days_inactive"),
        disable_ssh_password_auth=unset_to_none(api.disable_ssh_password_auth),
        enable_murph=unset_to_none(api.enable_murph),
        expire_password_after_days=to_int(api.expire_pwd_days, "expire_password_after_days"),
        http_approvelist_hosts=blank_to_none(api.http_approvelist_hosts),
        http_blacklist_hosts=blank_to_none(api.http_blacklist_hosts),
        incident_retainment_period=to_int(api.incident_retainment_period, "incident_retainment_period"),
        invoice_retainment_period=to_int(api.invoice_retainment_period, "invoice_retainment_period"),
        max_option_list_size=to_int(api.max_option_list_size, "max_option_list_size"),
        no_agent=unset_to_none(api.no_agent),
        password_min_length=to_int(api.password_min_length, "password_min_length"),
        password_min_numbers=to_int(api.password_min_numbers, "password_min_numbers"),
        password_min_symbols=to_int(api.password_min_symbols, "password_min_symbols"),
        password_min_upper_case=to_int(api.password_min_upper_case, "password_min_upper_case"),
        reports_retainment_period=to_int(api.reports_retainment_period, "reports_retainment_period"),
        stats_retainment_period=to_int(api.stats_retainment_period, "stats_retainment_period"),
        twilio_account_sid=blank_to_none(api.twilio_account_sid),
        twilio_sms_from=blank_to_none(api.twilio_sms_from),
        usage_retainment_period=to_int(api.usage_retainment_period, "usage_retainment_period"),
        user_browser_session_timeout=to_int(api.user_browser_session_timeout, "user_browser_session_timeout"),
        user_browser_session_warning=to_int(api.user_browser_session_warning, "user_browser_session_warning"),
        warn_user_days_before_disable=to_int(api.warn_user_days_before, "warn_user_days_before_disable"),
    )


def normalize_desired(desired: SettingApplianceModel) -> SettingApplianceModel:
    """Apply the playbook's clear-value conventions.

    "" means "no value" for a string or a credential; 0 means it for an
    integer reference or port (the other integers take 0 as a value).
    """
    for name in STRING_FIELDS + PASSWORD_FIELDS + MASKED_FIELDS:
        if getattr(desired, name) == "":
            setattr(desired, name, None)

    for name in CLEARABLE_INTEGER_FIELDS:
        if getattr(desired, name) == 0:
            setattr(desired, name, None)

    return desired


def is_set(params: Dict[str, Any], name: str) -> bool:
    """True when the playbook supplied the argument (an empty string or 0 counts as supplied)."""
    return params.get(name) is not None


def wire_value(name: str, value: Any) -> Any:
    """A setting's value as the PUT body carries it.

    "" clears; an integer setting goes as a string -- the appliance stores
    every setting as one, and that is how the sdkv2 resource (TypeString
    ports and role ids) has always sent them -- so one field has one wire
    type whether it is set or cleared; everything else goes as it is.
    """
    if value is None:
        return ""

    if name in INTEGER_FIELDS:
        return str(value)

    return value


def settings_result(settings: SettingApplianceModel) -> Dict[str, Any]:
    """The RETURN payload: every setting the API reports, never the credentials."""
    data = settings.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


def mark_credential(result: Dict[str, Any], name: str, present: bool, marker: str) -> None:
    """Show a credential in a diff as ``marker`` when it is set and null when it is not, never its value."""
    result[name] = marker if present else None


def refusal_message(response: Any) -> str:
    """Why the API refused an update it answered with success:false.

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


def redacted_body(body: Dict[str, Any]) -> Dict[str, Any]:
    """The PUT body with the credentials replaced, for reporting a refused request."""
    settings = dict(body.get("applianceSettings", {}))

    for name in schema.WRITE_ONLY_FIELDS:
        if WIRE_KEYS[name] in settings:
            settings[WIRE_KEYS[name]] = REDACTED

    return {"applianceSettings": settings}


class ApplianceSettings:
    """The settings as read from the appliance: the model, the password digests and which credentials are set."""

    def __init__(self, api: sdk_models.ListApplianceSettingsApplianceSettings) -> None:
        self.model = settings_from_api(api)
        self.digests: Dict[str, Optional[str]] = {
            "smtp_password": blank_to_none(api.smtp_password_hash),
            "proxy_password": blank_to_none(api.proxy_password_hash),
        }
        # The API reports a credential that is set as a mask and none as null
        # (ConfigUtility.maskSecret), on every release; the passwords' digests
        # are the newer addition. A password's presence comes from either, so
        # a clear reaches one the appliance reports no digest for; the token
        # has only its mask.
        self.present: Dict[str, bool] = {
            "smtp_password": blank_to_none(api.smtp_password) is not None or self.digests["smtp_password"] is not None,
            "proxy_password": blank_to_none(api.proxy_password) is not None or self.digests["proxy_password"] is not None,
            "twilio_auth_token": blank_to_none(api.twilio_auth_token) is not None,
        }

    @classmethod
    def predicted(cls, current: ApplianceSettings, changes: Dict[str, Any], secrets: Dict[str, Optional[str]]) -> ApplianceSettings:
        """The settings as they would read after ``changes`` and ``secrets`` were applied (check mode)."""
        predicted = cls.__new__(cls)
        predicted.model = SettingApplianceModel.from_dict({**current.model.to_dict(omit_none=False), **changes})
        predicted.digests = {**current.digests, **{name: secret_digest(value) for name, value in secrets.items() if name in PASSWORD_FIELDS}}
        predicted.present = {**current.present, **{name: value is not None for name, value in secrets.items()}}

        return predicted

    def has_secret(self, name: str) -> bool:
        """Whether the appliance holds a value for a credential: its mask or, for a password, its digest."""
        return self.present.get(name, False)


class SettingApplianceManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params
        self.desired = normalize_desired(SettingApplianceModel.from_dict(module.params))

    # -- read -----------------------------------------------------------------

    def read(self) -> ApplianceSettings:
        with self.module.api_call("reading the appliance settings"):
            response = self.module.sdk.appliance_settings.list_appliance_settings()

        if response.appliance_settings is None:
            self.module.fail_json(msg="reading the appliance settings: the API returned no applianceSettings object")

        try:
            return ApplianceSettings(response.appliance_settings)
        except ApiValueError as err:
            self.module.fail_json(msg="reading the appliance settings: %s" % err)

    # -- comparison -----------------------------------------------------------

    def changes(self, current: SettingApplianceModel) -> Dict[str, Any]:
        """Settings the playbook sets to a value different from the appliance's."""
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not is_set(self.params, name):
                continue

            if getattr(self.desired, name) != getattr(current, name):
                changed[name] = getattr(self.desired, name)

        return changed

    def secret_changes(self, current: ApplianceSettings) -> Dict[str, Optional[str]]:
        """The credentials to send: a password whose digest differs from the appliance's, a
        masked token the appliance lacks (or is told to take again), None where one is cleared.

        A clear goes by presence, which the API reports as a mask whether or
        not it reports a digest.
        """
        changed: Dict[str, Optional[str]] = {}

        for name in PASSWORD_FIELDS:
            if not is_set(self.params, name):
                continue

            value = getattr(self.desired, name)

            if value is None:
                if current.has_secret(name):
                    changed[name] = None
                continue

            reported = current.digests.get(name)

            if secret_digest(value) != (reported.lower() if reported else None):
                changed[name] = value

        for name in MASKED_FIELDS:
            if not is_set(self.params, name):
                continue

            value = getattr(self.desired, name)
            held = current.has_secret(name)

            # Nothing to compare the value with: the API masks it and reports
            # no digest. Presence decides, and a rotation needs saying so.
            if (value is None) == held or (value is not None and self.params["update_secrets"] == "always"):
                changed[name] = value

        return changed

    def effective(self, name: str, current: SettingApplianceModel) -> Any:
        """A setting's value after this run: the playbook's when given, else the appliance's."""
        if is_set(self.params, name):
            return getattr(self.desired, name)

        return getattr(current, name)

    def check_registration(self, changes: Dict[str, Any], current: SettingApplianceModel) -> None:
        """Fail when the run would leave registration enabled without one of its default roles.

        The API checks the roles in the request it receives, so the module
        sends them with the flag (see payload()); this is the earlier, clearer
        failure for the cases the API would refuse.
        """
        if not changes.keys() & set(REGISTRATION_FIELDS):
            return

        if not self.effective("registration_enabled", current):
            return

        situation = "enabling tenant registration" if "registration_enabled" in changes else "tenant registration is enabled and"

        for name in REGISTRATION_FIELDS[1:]:
            if self.effective(name, current) is not None:
                continue

            if is_set(self.params, name):
                self.module.fail_json(msg="%s cannot be cleared while tenant registration is enabled" % name)

            self.module.fail_json(
                msg="%s requires default_role_id and default_user_role_id; the appliance has no %s and the task does not give one" % (situation, name)
            )

    # -- payload --------------------------------------------------------------

    def payload(self, changes: Dict[str, Any], secrets: Dict[str, Optional[str]], current: ApplianceSettings) -> Dict[str, Any]:
        """The applianceSettings object of the PUT body.

        The attributes that change and the credentials to send, each by its API
        name; the API binds just the keys present. The registration flag and
        the two default roles travel together whenever one of them is sent,
        because the API validates the roles of the request only when the flag
        it receives is true (as the Terraform resource sends them). Nothing
        else is added: the endpoint refuses a key that is not one of its
        settings -- exchangeUrl included, although it resets that one to its
        default on every update (see the module notes).
        """
        settings: Dict[str, Any] = {}

        for name, value in changes.items():
            settings[WIRE_KEYS[name]] = wire_value(name, value)

        for name, value in secrets.items():
            settings[WIRE_KEYS[name]] = wire_value(name, value)

        if changes.keys() & set(REGISTRATION_FIELDS):
            for name in REGISTRATION_FIELDS:
                value = self.effective(name, current.model)
                if value is not None:
                    settings.setdefault(WIRE_KEYS[name], wire_value(name, value))

        return settings

    # -- state handlers -------------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        current = self.read()

        changes = self.changes(current.model)
        secrets = self.secret_changes(current)

        self.check_registration(changes, current.model)

        if not changes and not secrets:
            return {"changed": False, "setting_appliance": settings_result(current.model)}

        before_result = settings_result(current.model)
        self.mark_credentials(before_result, current, changes, secrets, "<set>")

        if self.module.check_mode:
            # The prediction: the appliance's settings with the changes applied.
            predicted = ApplianceSettings.predicted(current, changes, secrets)
            after_result = settings_result(predicted.model)
            self.mark_credentials(after_result, predicted, changes, secrets, "<updated>")

            return {"changed": True, "setting_appliance": settings_result(predicted.model), "diff": {"before": before_result, "after": after_result}}

        # The read-back, not the prediction: what the appliance holds after the
        # update is what the diff should show (a cleared smtp_from_address, for
        # one, reads back as the API's default sender).
        updated = self.update(changes, secrets, current)
        self.check_digests(secrets, updated.digests)
        after_result = settings_result(updated.model)
        self.mark_credentials(after_result, updated, changes, secrets, "<updated>")

        return {"changed": True, "setting_appliance": settings_result(updated.model), "diff": {"before": before_result, "after": after_result}}

    def check_digests(self, passwords: Dict[str, Optional[str]], digests: Dict[str, Optional[str]]) -> None:
        """Warn when the appliance's digest of a password just sent is not the module's.

        The comparison that keeps a password from being re-sent relies on the
        appliance hashing secrets the way the module does (SECRET_HASH_KEY).
        A release that reports no digest, or hashes differently, would make
        every run re-send the password and report a change; say so once,
        when it can be seen, rather than leave a perpetual change to explain
        itself.
        """
        for name, value in passwords.items():
            if value is None or name not in PASSWORD_FIELDS:
                continue

            reported = digests.get(name)

            if reported is None:
                self.module.warn(
                    "%s: the appliance reports no digest for it, so the module cannot tell when it is already set; "
                    "the password will be sent, and a change reported, on every run" % name
                )
            elif reported.lower() != secret_digest(value):
                self.module.warn(
                    "%s: the appliance's digest of the password just sent is not the one the module computes; "
                    "this release may hash secrets differently, so the password will be sent, and a change reported, "
                    "on every run" % name
                )

    @staticmethod
    def mark_credentials(
        result: Dict[str, Any], settings: ApplianceSettings, changes: Dict[str, Any], secrets: Dict[str, Optional[str]], marker: str
    ) -> None:
        """Show the credentials this run sends in a diff by presence only, never by value.

        A credential's presence is what the API's mask tells (or, for a
        password, its digest); the currency key's what the API returns.
        """
        for name in secrets:
            mark_credential(result, name, settings.has_secret(name), marker)

        for name in set(changes) & set(schema.WRITE_ONLY_FIELDS):
            mark_credential(result, name, getattr(settings.model, name) is not None, marker)

    def update(self, changes: Dict[str, Any], secrets: Dict[str, Optional[str]], current: ApplianceSettings) -> ApplianceSettings:
        """PUT the changes and read the settings back.

        The body goes through request_json(): the generated request model
        cannot carry the "" that clears an integer setting (it types smtpPort
        and the role ids as integers, and drops a None). The PUT answers with
        a success envelope only, and a refusal is an HTTP 200 whose success is
        false, so the envelope decides; the result is the GET afterwards.
        """
        body = {"applianceSettings": self.payload(changes, secrets, current)}

        with self.module.api_call("updating the appliance settings"):
            response = self.module.request_json("PUT", SETTINGS_PATH, body=body)

        if not isinstance(response, dict) or response.get("success") is not True:
            # The same shape api_call() gives a 4XX: the reason, the status,
            # the appliance's errors and body, and the failing request with
            # the credentials redacted.
            result: Dict[str, Any] = {
                "msg": "updating the appliance settings: %s" % refusal_message(response),
                "status_code": 200,
                "api_request": {"method": "PUT", "url": self.module.params["api_url"].rstrip("/") + SETTINGS_PATH, "body": redacted_body(body)},
            }

            if isinstance(response, dict):
                errors = response.get("errors")
                if isinstance(errors, dict) and errors:
                    result["errors"] = errors
                result["body"] = response

            self.module.fail_json(**result)

        return self.read()


def main() -> None:
    # A singleton: the generated schema has no state argument (the resource
    # has no id to select or delete by), so every run is ensure_present().
    module = MorpheusModule(
        schema,
        extra_argument_spec={
            # A mode, not a secret: no_log is set explicitly so Ansible's
            # "*secret*" heuristic does not warn.
            "update_secrets": {"type": "str", "choices": ["when_unset", "always"], "default": "when_unset", "no_log": False},
        },
        supports_check_mode=True,
    )

    module.exit_json(**SettingApplianceManager(module).ensure_present())


if __name__ == "__main__":
    main()
