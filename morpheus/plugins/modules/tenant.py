#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: tenant
short_description: Manage Morpheus tenants
version_added: 0.1.0
description:
  - Create, update or delete a tenant (account) in HPE Morpheus.
  - An existing tenant is located by O(id) when given, otherwise by O(name).
    Tenant names are unique and matched case-insensitively, as the API matches
    them. To rename a tenant select it by O(id); selecting it by the new
    O(name) creates a second tenant.
  - Creating a tenant requires O(name); updating or deleting one only needs
    O(id) or O(name). O(currency) defaults to V(USD) and O(enabled) to V(true)
    when a tenant is created.
  - Omitted arguments leave the corresponding attributes unchanged.
    The module sends only attributes that differ.
  - Set O(description), O(subdomain), O(account_number), O(account_name) or
    O(customer_number) to V(null) to clear it. An empty string clears it
    too. O(enabled), O(currency) and O(base_role_id) cannot be cleared
    (Morpheus requires a base role; the current one is kept).
  - O(subdomain) is checked before any API call - 1-63 letters, digits and
    hyphens, not starting or ending with a hyphen, and not entirely numeric.
  - O(parent_id) is bound on create. Changing it on an existing tenant fails
    rather than deleting and recreating the tenant, and with O(state=absent)
    a tenant whose parent differs from a given O(parent_id) is not deleted.
  - Nominating a parent with O(parent_id) needs Morpheus 8.1.0 or later and the
    master tenant; Morpheus ignores it for other tenants, so the module refuses
    it before creating anything. When it is omitted the tenant is created under
    the caller's tenant, which is reported as its O(parent_id).
  - The master tenant cannot be disabled, given a base role, or deleted; the
    module refuses each before any change.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.tenant_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.tenant_gen) fragment and
    the RETURN block are generated from the Morpheus OpenAPI specification.
  - Morpheus deletes a tenant in a background job. With O(state=absent) the
    module waits until the tenant is gone (polling every 5 seconds, for up to
    5 minutes), so its name and subdomain can be reused at once.
  - O(remove_resources) applies to O(state=absent) only and is ignored when
    creating or updating a tenant.
  - The base role must be one of the parent tenant's available account roles;
    when O(base_role_id) is omitted under the master tenant Morpheus assigns
    its default account role, under a sub-tenant it fails with
    C(Role is required).
  - The O(currency) choices are the ISO 4217 codes of the Morpheus release the
    collection was generated from. The list is fixed in each Morpheus build
    and the API stores a code without checking it, so before a tenant is
    created, or its currency changed, the code is checked against the list
    the appliance reports (C(GET /api/options/currencies)) and one the
    appliance does not know fails the task, naming the codes it knows, before
    anything is sent -- in check mode too. When that list cannot be read the
    module warns and carries on.
'''

EXAMPLES = r'''
- name: Create a tenant with a tenant base role
  hpe.morpheus.tenant:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Acme
    subdomain: acme
    base_role_id: 7
    description: Acme Corporation
    account_name: Acme billing
  register: acme

- name: Create a sub-tenant of Acme
  hpe.morpheus.tenant:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Acme Dublin
    parent_id: "{{ acme.tenant.id }}"
    base_role_id: 7

- name: Clear the description
  hpe.morpheus.tenant:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Acme
    description: null

- name: Delete a tenant and de-provision its instances
  hpe.morpheus.tenant:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Acme Dublin
    remove_resources: true
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.tenant_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
tenant:
  description:
    - The tenant object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    account_name:
      description:
        - An optional field that can be used for billing and accounting.
      returned: success
      type: str
    account_number:
      description:
        - An optional field that can be used for billing and accounting.
      returned: success
      type: str
    base_role_id:
      description:
        - >-
          The ID of the tenant's base role, which restricts the access available to this tenant's
          roles and users. The role must be one of the parent tenant's available account roles (the
          parent is parent_id, or the authenticated user's tenant when that is omitted); supplying
          an ID that is not available to the parent fails with an "Invalid role id" error. When
          omitted, Morpheus assigns the master tenant's default account role if the parent is the
          master tenant -- so base_role_id can be computed to a role you did not set -- and
          otherwise fails with a "Role is required" error. (Morpheus versions before 8.1.0 have no
          tenant hierarchy and always assign the default account role when base_role_id is omitted.)
      returned: success
      type: int
    base_role_name:
      description:
        - The authority (name) of the tenant's base role.
      returned: success
      type: str
    currency:
      description:
        - >-
          Currency ISO 4217 code for the tenant (e.g. USD, EUR, GBP). Must be a currency enabled on
          the target appliance; validated at plan time against the live currency list.
      returned: success
      type: str
    customer_number:
      description:
        - An optional field that can be used for billing and accounting.
      returned: success
      type: str
    date_created:
      description:
        - The date the tenant was created.
      returned: success
      type: str
    description:
      description:
        - The description of the tenant.
      returned: success
      type: str
    enabled:
      description:
        - Whether the tenant is enabled. Disabled tenants cannot be logged into.
      returned: success
      type: bool
    external_id:
      description:
        - The external ID of the tenant.
      returned: success
      type: str
    id:
      description:
        - The ID of the tenant.
      returned: success
      type: int
    instance_count:
      description:
        - The number of instances in the tenant.
      returned: success
      type: int
    last_updated:
      description:
        - The date the tenant was last updated.
      returned: success
      type: str
    master:
      description:
        - Whether this is the master tenant.
      returned: success
      type: bool
    name:
      description:
        - The name of the tenant.
      returned: success
      type: str
    parent_id:
      description:
        - >-
          The ID of the parent tenant. When set on create, the new tenant is created under this
          parent; this is only permitted when authenticated as the master tenant, and base_role_id
          must be a base role valid for the nominated parent. When omitted, it defaults to (and is
          computed as) the tenant of the authenticated user. Bound on create only, so changing it
          forces a new resource. Requires Morpheus 8.1.0 or later: earlier appliances have no tenant
          hierarchy, so setting parent_id is refused at plan time and, when omitted, it is computed
          as null.
      returned: success
      type: int
    parent_name:
      description:
        - >-
          The name of the parent tenant. Null on Morpheus versions before 8.1.0, which have no
          tenant hierarchy.
      returned: success
      type: str
    parent_subdomain:
      description:
        - >-
          The subdomain of the parent tenant. Null on Morpheus versions before 8.1.0, which have no
          tenant hierarchy.
      returned: success
      type: str
    remove_resources:
      description:
        - >-
          Delete-time only. When true, destroying this resource also de-provisions the tenant's
          managed instances (removing the underlying VMs). When false (the default), the tenant is
          removed from Morpheus but its provisioned resources are left running. Has no effect on
          create or update.
      returned: success
      type: bool
    subdomain:
      description:
        - >-
          The custom login subdomain (login URL prefix) for sub-tenant users. May contain only
          letters, numbers, and hyphens, must not start or end with a hyphen, must be 1-63
          characters long, cannot be entirely numeric, and must be globally unique across all
          tenants.
      returned: success
      type: str
    user_count:
      description:
        - The number of users in the tenant.
      returned: success
      type: int
'''

import re
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Set

from ansible_collections.hpe.morpheus.plugins.module_utils import version_check
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_tenant import common_attributes
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import tenant_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute and request key used below against
    # the generated models.
    from openapi import models as sdk_models
    from openapi.tenants import Tenants

TenantModel = schema.TenantModel

# Attributes compared against the existing tenant to decide whether a PUT is
# needed, with the key each takes in the PUT body's "account" object.
UPDATABLE_FIELDS: Dict[str, str] = {
    "name": "name",
    "description": "description",
    "subdomain": "subdomain",
    "currency": "currency",
    "enabled": "active",
    "base_role_id": "role",
    "account_number": "accountNumber",
    "account_name": "accountName",
    "customer_number": "customerNumber",
}

# Nullable API attributes: a null in the playbook clears the value (an empty
# string does too: the API binds "" as null, so a literal "" could never read
# back), sent as an explicit JSON null (the provider's clearable.Clear; the
# API accepts the null and the GET then reports the attribute as null or "").
CLEARABLE_STRINGS = ["description", "subdomain", "account_number", "account_name", "customer_number"]

# Every other argument, with why it cannot be cleared (the provider's
# clearable.go). A unit test keeps this and CLEARABLE_STRINGS complete.
NOT_CLEARABLE = {
    "name": "required; a tenant always has a name",
    "enabled": "boolean",
    "remove_resources": "boolean, and delete-time only",
    "currency": "has a default; the current currency is kept when it is omitted",
    "base_role_id": "the tenant's role; Morpheus requires one, so the current role is kept when it is omitted",
    "parent_id": "bound on create and immutable; the current parent is kept when it is omitted",
}

# Selectors and module controls: neither attributes nor clearable.
NOT_ATTRIBUTES = ["id", "state"]

# The provider's stringvalidator.RegexMatches(\D, ...): the generator cannot
# carry it into CONSTRAINTS, so it is enforced here with the format regex.
SUBDOMAIN_NOT_NUMERIC = re.compile(r"\D")

DELETE_TIMEOUT = 300
DELETE_POLL_INTERVAL = 5.0

# The tenant hierarchy (a nominated parent_id) exists from Morpheus 8.1.0;
# older appliances ignore parentAccount. The feature name is plural, as the
# gate's message reads "... need Morpheus 8.1.0 or later" (the provider's
# constants.TenantParentMinVersion and its parentIdFeature).
PARENT_MIN_VERSION = "8.1.0"
PARENT_FEATURE = "nominated parent tenants (parent_id)"

# The currencies the appliance knows (the provider's plan-time currency
# check). The argument's choices are the specification's ISO 4217 list, a
# snapshot of one Morpheus release; the list is a constant of each build
# (PriceManagerService.CURRENCIES, served by this option source), so an older
# or newer appliance can differ from it, and the accounts API binds the code
# without validating it -- a code the appliance does not know would be stored.
# Read raw: the SDK's option-source model has no fields and would drop the
# values.
CURRENCIES_PATH = "/api/options/currencies"

MASTER_DISABLE_MSG = "the master tenant cannot be disabled; Morpheus rejects enabled=false on the master account"
MASTER_ROLE_MSG = (
    "the master tenant has no base role; Morpheus ignores a role assigned to the master account, so base_role_id cannot be set on it"
)
MASTER_DELETE_MSG = "the master tenant cannot be deleted; Morpheus rejects deletion of the master account"


def tenant_from_api(api_tenant: sdk_models.GetTenantAccount) -> TenantModel:
    """Map the SDK's tenant response model to the generated TenantModel (shared with tenant_info)."""
    return TenantModel(**common_attributes(api_tenant))


def subdomain_error(subdomain: str) -> Optional[str]:
    """Why a subdomain is invalid, or None. "" (a clear) is valid."""
    if subdomain == "":
        return None

    constraint = schema.CONSTRAINTS["subdomain"]

    if not re.match(constraint["regex"], subdomain):
        return "subdomain %r %s" % (subdomain, constraint["regex_message"])

    if not SUBDOMAIN_NOT_NUMERIC.search(subdomain):
        return "subdomain %r must not be entirely numeric" % subdomain

    return None


def api_failure(body: Any) -> Optional[str]:
    """The reason of a 200 response that reports success: false, or None.

    Morpheus before 8.1.0 answers some rejections with HTTP 200 and
    ``success: false`` (the provider's apifailure.go); later appliances use
    HTTP 400, which api_call() reports.
    """
    if not isinstance(body, dict) or body.get("success") is not False:
        return None

    parts: List[str] = []

    if body.get("msg"):
        parts.append(str(body["msg"]))

    errors = body.get("errors")

    if isinstance(errors, dict):
        parts.extend("%s: %s" % (key, errors[key]) for key in sorted(errors))

    return "; ".join(parts) or "the API reported success=false without a message"


def update_body(changes: Dict[str, Any]) -> Dict[str, Any]:
    """The PUT /api/accounts/{id} account object: only the attributes that change.

    A cleared string is None here and goes out as an explicit JSON null.
    """
    account: Dict[str, Any] = {}

    for name, value in changes.items():
        key = UPDATABLE_FIELDS[name]
        account[key] = {"id": value} if name == "base_role_id" else value

    return account


class TenantManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params
        self.desired = TenantModel.from_dict(module.params)

        # The empty string is the clear's accepted alias.
        for name in CLEARABLE_STRINGS:
            if getattr(self.desired, name) == "":
                setattr(self.desired, name, None)

        # Refused before any call, as the provider's schema validators do.
        subdomain = self.params.get("subdomain")

        if subdomain is not None:
            error = subdomain_error(subdomain)

            if error:
                module.fail_json(msg=error)

    @property
    def tenants(self) -> Tenants:
        return self.module.sdk.tenants

    def result(self, tenant: TenantModel) -> Dict[str, Any]:
        data = tenant.to_dict(omit_none=False)
        data["remove_resources"] = bool(self.params.get("remove_resources"))

        for name in schema.WRITE_ONLY_FIELDS:
            data.pop(name, None)

        return data

    # -- lookup -------------------------------------------------------------

    def find(self) -> Optional[sdk_models.GetTenantAccount]:
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_id(self, tenant_id: int) -> Optional[sdk_models.GetTenantAccount]:
        try:
            response = self.tenants.get_tenant(id=tenant_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading tenant %s" % tenant_id):
                raise

        return self.tenant_object(response, tenant_id)

    def get(self, tenant_id: int) -> sdk_models.GetTenantAccount:
        with self.module.api_call("reading tenant %s" % tenant_id):
            response = self.tenants.get_tenant(id=tenant_id)

        return self.tenant_object(response, tenant_id)

    def tenant_object(self, response: sdk_models.GetTenantResponse, tenant_id: int) -> sdk_models.GetTenantAccount:
        if response.account is None:
            self.module.fail_json(msg="reading tenant %s: the API returned no tenant object" % tenant_id)

        return response.account

    def find_by_name(self, name: str) -> Optional[sdk_models.GetTenantAccount]:
        with self.module.api_call("looking up tenant %r" % name):
            response = self.tenants.list_tenants(name=name, max=100)

        # The name filter matches case-insensitively, and tenant names are
        # unique under the database's case-insensitive collation.
        wanted = name.casefold()
        matches = [t for t in (response.accounts or []) if (t.name or "").casefold() == wanted]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up tenant %r: %d tenants match; use id to select one" % (name, len(matches)),
                ids=[t.id for t in matches],
            )

        match_id = matches[0].id

        if match_id is None:
            self.module.fail_json(msg="looking up tenant %r: the API returned a tenant without an id" % name)

        # The list entry is a summary; fetch the full object.
        return self.get(match_id)

    # -- guards -------------------------------------------------------------

    def refuse_parent_change(self, current: TenantModel, consequence: str) -> None:
        wanted = self.desired.parent_id

        if wanted is not None and current.parent_id != wanted:
            self.module.fail_json(
                msg="tenant %r has parent tenant %s, not %s; %s" % (current.name, current.parent_id, wanted, consequence),
                tenant=self.result(current),
            )

    def refuse_master_changes(self, current: TenantModel) -> None:
        if not current.master:
            return

        if self.params.get("enabled") is False:
            self.module.fail_json(msg=MASTER_DISABLE_MSG, tenant=self.result(current))

        if self.params.get("base_role_id") is not None:
            self.module.fail_json(msg=MASTER_ROLE_MSG, tenant=self.result(current))

    def check_parent_allowed(self, what: str) -> None:
        """Refuse parent_id before creating when the appliance or the caller cannot honour it.

        Both checks fail open (an unreadable version or tenancy); the GET
        after the create verifies the parent either way.
        """
        version_check.require(self.module, PARENT_FEATURE, PARENT_MIN_VERSION)

        try:
            whoami = self.module.sdk.authentication.whoami()
        except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.warn(
                "%s: could not determine whether the caller is the master tenant (%s); parent_id will be checked after the create"
                % (what, self.module.describe_api_error(err))
            )
            return

        if unset_to_none(whoami.is_master_account) is False:
            self.module.fail_json(
                msg="%s: parent_id requires the master tenant; Morpheus ignores it for other tenants and would create the tenant "
                "under the caller's tenant. Nothing was changed" % what
            )

    def known_currencies(self, what: str) -> Optional[Set[str]]:
        """The currency codes the appliance knows, or None when there is nothing to check against.

        Fails open, as the provider's check does: when the list cannot be read
        the module warns and carries on. An empty list is treated the same way.
        """
        try:
            body = self.module.request_json("GET", CURRENCIES_PATH)
        except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.warn(
                "%s: could not read the currencies the appliance knows (%s); the currency is sent unchecked" % (what, self.module.describe_api_error(err))
            )
            return None

        data = body.get("data") if isinstance(body, dict) else None

        if not isinstance(data, list):
            return None

        codes = {item["value"] for item in data if isinstance(item, dict) and isinstance(item.get("value"), str) and item["value"]}

        return codes or None

    def check_currency_known(self, currency: str, what: str) -> None:
        """Refuse a currency the appliance does not know, before anything is sent (also in check mode)."""
        known = self.known_currencies(what)

        if known is None or currency in known:
            return

        self.module.fail_json(
            msg="%s: currency %r is not known to this appliance; the currencies it knows are %s. Nothing was changed"
            % (what, currency, ", ".join(sorted(known))),
            known_currencies=sorted(known),
        )

    # -- state handlers -----------------------------------------------------

    def changes(self, current: TenantModel) -> Dict[str, Any]:
        """Updatable attributes the playbook sets to a value different from the appliance.

        A null on a clearable attribute is a value here (None, the cleared
        form); on any other attribute, and when omitted, the argument leaves
        the attribute alone.
        """
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not self.module.supplied(name, clearable=name in CLEARABLE_STRINGS):
                continue

            wanted = getattr(self.desired, name)
            have = getattr(current, name)

            # The appliance stores subdomains as given but resolves them
            # case-insensitively; compare them as such.
            if name == "subdomain" and wanted is not None and have is not None:
                if wanted.casefold() == have.casefold():
                    continue

            if wanted != have:
                changed[name] = wanted

        return changed

    def ensure_present(self) -> Dict[str, Any]:
        api_tenant = self.find()

        if api_tenant is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="tenant %s not found; omit id to create a new tenant" % self.params["id"])

            return self.create()

        current = tenant_from_api(api_tenant)
        self.refuse_master_changes(current)
        self.refuse_parent_change(current, "it cannot be moved (parent_id is immutable); nothing was changed")

        changes = self.changes(current)

        if not changes:
            return {"changed": False, "tenant": self.result(current)}

        if "currency" in changes:
            self.check_currency_known(changes["currency"], "updating tenant %r" % current.name)

        after = TenantModel.from_dict({**current.to_dict(omit_none=False), **changes})

        # The name of a new base role is the appliance's to report: it is not
        # known until the update has been read back, so the prediction and
        # the diff do not carry the old role's name next to the new id.
        if "base_role_id" in changes:
            after.base_role_name = None

        diff = {"before": self.result(current), "after": self.result(after)}

        if self.module.check_mode:
            return {"changed": True, "tenant": self.result(after), "diff": diff}

        updated = self.update(current, changes)

        return {"changed": True, "tenant": self.result(updated), "diff": diff}

    def create_payload(self) -> sdk_models.AddTenantAccountRequestTypedDict:
        d = self.desired

        if d.name is None:
            self.module.fail_json(msg="creating tenant: name is required")

        account: sdk_models.AddTenantAccountRequestTypedDict = {"name": d.name}

        if d.description is not None:
            account["description"] = d.description
        if d.enabled is not None:
            account["active"] = d.enabled
        if d.subdomain is not None:
            account["subdomain"] = d.subdomain
        if d.currency is not None:
            account["currency"] = d.currency  # type: ignore[typeddict-item]  # validated by the argument choices
        if d.base_role_id is not None:
            account["role"] = {"id": d.base_role_id}
        if d.parent_id is not None:
            account["parent_account"] = {"id": d.parent_id}
        if d.account_number is not None:
            account["account_number"] = d.account_number
        if d.account_name is not None:
            account["account_name"] = d.account_name
        if d.customer_number is not None:
            account["customer_number"] = d.customer_number

        return account

    def create(self) -> Dict[str, Any]:
        what = "creating tenant %r" % self.desired.name
        self.module.validate_create(self.desired.to_dict(), what)
        self.module.apply_create_defaults(self.desired)

        if self.desired.parent_id is not None:
            self.check_parent_allowed(what)

        # The currency is always sent on create (the default fills it in), so
        # it is always checked -- as the provider checks the planned value.
        if self.desired.currency is not None:
            self.check_currency_known(self.desired.currency, what)

        after = TenantModel.from_dict(self.desired.to_dict())
        after.remove_resources = None
        diff = {"before": None, "after": self.result(after)}

        if self.module.check_mode:
            return {"changed": True, "tenant": self.result(after), "diff": diff}

        # The SDK's create model forces currency to USD when it is unset,
        # which is harmless: CREATE_DEFAULTS sets it anyway.
        with self.module.api_call(what):
            response = self.tenants.add_tenant(request={"account": self.create_payload()})

        if unset_to_none(response.success) is False:
            self.module.fail_json(msg="%s: Morpheus rejected the request: %s" % (what, api_failure(response.model_dump(mode="json"))))

        created_id = response.account.id if response.account is not None else None

        if created_id is None:
            self.module.fail_json(msg="%s: the API returned no tenant id" % what, response=response.model_dump(mode="json"))

        created = tenant_from_api(self.get(created_id))

        if self.desired.parent_id is not None and created.parent_id != self.desired.parent_id:
            # The tenant exists under the wrong parent: remove it rather than
            # leave an object the task did not ask for. The explanation is
            # also the context of the clean-up delete, so that a delete that
            # fails (or times out) still reports the wrong parent and that the
            # tenant may still exist.
            misplaced = (
                "%s: tenant %s was created, but Morpheus did not place it under parent tenant %s (the appliance reports parent %s). "
                "Either this appliance predates Morpheus 8.1.0, which introduced the tenant hierarchy, or the caller is not the master "
                "tenant; in both cases the parent is ignored"
                % (what, created_id, self.desired.parent_id, created.parent_id if created.parent_id is not None else "none")
            )
            self.delete(created_id, False, context="%s. The tenant may still exist: " % misplaced)
            self.module.fail_json(msg="%s. The tenant was deleted again" % misplaced)

        return {"changed": True, "tenant": self.result(created), "diff": {"before": None, "after": self.result(created)}}

    def update(self, current: TenantModel, changes: Dict[str, Any]) -> TenantModel:
        tenant_id = current.id

        if tenant_id is None:
            self.module.fail_json(msg="updating tenant %r: the API returned a tenant without an id" % current.name)

        what = "updating tenant %r" % current.name

        # Sent raw: the SDK's UpdateTenantAccountRequest defaults currency to
        # "USD" and serialises it even when unset, so every partial PUT would
        # reset a non-USD tenant's currency (the spec's CurrencyCode schema
        # carries `default: USD`). The body carries only the changed keys.
        with self.module.api_call(what):
            body = self.module.request_json("PUT", "/api/accounts/%d" % tenant_id, body={"account": update_body(changes)})

        failure = api_failure(body)

        if failure:
            self.module.fail_json(msg="%s: Morpheus rejected the request: %s" % (what, failure))

        return tenant_from_api(self.get(tenant_id))

    def delete(self, tenant_id: int, remove_resources: bool, context: str = "") -> None:
        """Delete a tenant and wait until the background job has removed it.

        ``context`` prefixes every failure, for a delete that cleans up after
        something else went wrong: the failure then reports both -- why the
        tenant is being deleted and why that did not work -- and that the
        tenant may still exist.
        """
        what = "%sdeleting tenant %s" % (context, tenant_id)

        with self.module.api_call(what):
            self.tenants.remove_tenant(id=tenant_id, remove_resources=remove_resources)

        def gone() -> Any:
            try:
                self.tenants.get_tenant(id=tenant_id)
            except Exception as err:  # noqa: BLE001 - anything but a 404 fails through api_call
                if self.module.is_not_found(err):
                    return True, None

                with self.module.api_call("%swaiting for tenant %s to be deleted" % (context, tenant_id)):
                    raise

            return False, None

        done, _value = self.module.poll(time.monotonic() + DELETE_TIMEOUT, DELETE_POLL_INTERVAL, gone)

        if not done:
            self.module.fail_json(
                msg="%swaiting (up to %d s) for tenant %s to be deleted: it still exists; the background deletion job may still be "
                "running on the appliance" % (context, DELETE_TIMEOUT, tenant_id)
            )

    def ensure_absent(self) -> Dict[str, Any]:
        api_tenant = self.find()

        if api_tenant is None:
            return {"changed": False, "tenant": None}

        current = tenant_from_api(api_tenant)

        if current.master:
            self.module.fail_json(msg=MASTER_DELETE_MSG, tenant=self.result(current))

        self.refuse_parent_change(current, "it was not deleted")

        diff = {"before": self.result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "tenant": self.result(current), "diff": diff}

        if current.id is None:
            self.module.fail_json(msg="deleting tenant %r: the API returned a tenant without an id" % current.name)

        self.delete(current.id, bool(self.params.get("remove_resources")))

        return {"changed": True, "tenant": self.result(current), "diff": diff}


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    manager = TenantManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
