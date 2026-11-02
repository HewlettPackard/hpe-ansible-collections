#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: user
short_description: Manage Morpheus users
version_added: 0.1.0
description:
  - Create, update or delete a user in HPE Morpheus.
  - An existing user is located by O(id) when given, otherwise by O(username)
    (within O(tenant_id) when that is set; usernames are unique per tenant and
    matched case-insensitively, as the API matches them).
  - Creating a user requires O(username), O(email), O(password) and O(role_ids);
    updating or deleting one only needs O(id) or O(username). To rename a user
    select it by O(id); selecting it by the old O(username) creates a second user.
  - Arguments that are omitted leave the corresponding user attribute unchanged,
    and only the attributes that differ are sent to the API.
  - Set O(first_name), O(last_name), O(linux_username) or O(windows_username) to
    an empty string, or O(linux_key_pair_id) to V(0), to clear it. O(username)
    and O(email) cannot be cleared.
  - O(role_ids) lists the roles the user must hold; roles the user holds beyond
    those are left in place, so the module never removes a role. A user in a
    sub-tenant who is given a master-tenant role holds the tenant's own copy of
    it, which the module recognises as that role.
  - The API cannot report whether a stored password matches, so passwords are
    sent only when the user is created unless O(update_password=always).
  - O(tenant_id) cannot be changed on an existing user; the module fails rather
    than deleting and recreating the user, and with O(state=absent) it refuses
    to delete a user that lives in another tenant.
author:
  - Hewlett Packard Enterprise (@HPE)
options:
  update_password:
    description:
      - V(on_create) sends O(password), O(linux_password) and O(windows_password)
        only when the user is created.
      - V(always) also sends them on every run for an existing user, which
        always reports a change because the API cannot confirm the current values.
        Every password argument that is set is sent, so on a task that only
        rotates O(linux_password) or O(windows_password), leave O(password) out
        (it is required only when the user is created).
    type: str
    choices: [on_create, always]
    default: on_create
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.user_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.user_gen) fragment and the
    RETURN block are generated from the Morpheus OpenAPI specification.
  - O(require_password_change) takes effect whenever this task sets
    O(password), that is when the user is created and, for an existing user,
    with O(update_password=always). The user's own password change clears the
    expiry, which the read-only RV(user.password_expired) reflects; the module
    never re-applies it on its own.
  - Users that an identity source synchronises on login have role changes
    ignored by the API unless the source allows manual role assignment, so a
    role listed in O(role_ids) that such a user lacks is reported as a change
    on every run.
'''

EXAMPLES = r'''
- name: Ensure an operator user exists
  hpe.morpheus.user:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    username: jdoe
    email: jdoe@example.com
    password: "{{ jdoe_initial_password }}"
    require_password_change: true
    first_name: Jane
    last_name: Doe
    role_ids:
      - 3
    state: present

- name: Rotate a user's password
  hpe.morpheus.user:
    api_url: https://morpheus.example.com
    api_username: admin
    api_password: "{{ morpheus_admin_password }}"
    username: jdoe
    password: "{{ jdoe_new_password }}"
    update_password: always

- name: Clear a user's last name and key pair
  hpe.morpheus.user:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    username: jdoe
    last_name: ""
    linux_key_pair_id: 0

- name: Remove a user by id
  hpe.morpheus.user:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.user_gen.RETURN_DOC (a unit test keeps them in step). ansible-doc
# only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
user:
  description:
    - The user object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    email:
      description:
        - Email address
      returned: success
      type: str
    first_name:
      description:
        - User's first name
      returned: success
      type: str
    id:
      description:
        - User id
      returned: success
      type: int
    last_name:
      description:
        - User's last name
      returned: success
      type: str
    linux_key_pair_id:
      description:
        - Linux key pair id
      returned: success
      type: int
    linux_username:
      description:
        - Linux username
      returned: success
      type: str
    password_expired:
      description:
        - >-
          Whether the user must change their password at their next sign-in to the Morpheus UI: true
          after a create or password change with require_password_change set, false once the user
          has chosen a new password.
      returned: success
      type: bool
    receive_notifications:
      description:
        - Receive Notifications?
      returned: success
      type: bool
    require_password_change:
      description:
        - >-
          Require the user to choose a new password at their next sign-in to the Morpheus UI. While
          true, the password is marked as expired whenever the provider sets or re-sets it: on
          create, when the attribute is turned on for an existing user (their current password
          expires), and whenever password_wo changes. The next UI sign-in then redirects the user to
          the change-password page (signing in to the API with the password is not affected). The
          user's own change clears the flag, which the read-only password_expired reflects; this
          attribute is not read back, so it never fights with the user's change. False, or leaving
          it out, sends nothing: an expiry already set stays until the user changes the password
          (clear it in the UI if it is no longer wanted).
      returned: success
      type: bool
    role_ids:
      description:
        - No description available.
      returned: success
      type: list
      elements: int
    tenant_id:
      description:
        - Tenant Id (accountId) create user in a sub tenant account instead of your own.
      returned: success
      type: int
    username:
      description:
        - Username (unique per tenant).
      returned: success
      type: str
    windows_username:
      description:
        - Windows username
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, Dict, List, Optional, TypeVar

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import user_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute and request key used below against
    # the generated models.
    from openapi import models as sdk_models
    from openapi.users import Users

UserModel = schema.UserModel

T = TypeVar("T")

# Attributes compared against the existing user to decide whether a PUT is
# needed. Roles are compared separately (see UserManager.missing_roles).
UPDATABLE_FIELDS = [
    "username",
    "email",
    "first_name",
    "last_name",
    "linux_username",
    "windows_username",
    "linux_key_pair_id",
    "receive_notifications",
]

# Nullable API attributes: an empty string (or 0 for the key pair id) in the
# playbook clears the value on the appliance.
CLEARABLE_STRINGS = ["first_name", "last_name", "linux_username", "windows_username"]

# Cleared by sending "" rather than null: the API validates these two on key
# presence with a validator that is not null-safe and answers an explicit
# null with HTTP 500 (MORPH-18060), whereas "" clears the field and reads
# back as null, so the comparison still converges (MORPH-18061).
CLEARED_AS_EMPTY_STRING = ["linux_username", "windows_username"]

# Credentials re-sent with update_password=always: the schema's
# WRITE_ONLY_FIELDS.
PASSWORD_FIELDS = ["password", "linux_password", "windows_password"]


def user_from_api(api_user: sdk_models.GetUserUser) -> UserModel:
    """Map the SDK's user response model to the generated UserModel."""
    roles: List[sdk_models.GetUserRole] = api_user.roles or []

    key_pair = unset_to_none(api_user.linux_key_pair_id)
    if key_pair in ("", 0):
        key_pair = None

    return UserModel(
        id=api_user.id,
        tenant_id=api_user.account_id,
        username=api_user.username,
        email=api_user.email,
        first_name=unset_to_none(api_user.first_name),
        last_name=unset_to_none(api_user.last_name),
        linux_username=unset_to_none(api_user.linux_username),
        windows_username=unset_to_none(api_user.windows_username),
        linux_key_pair_id=key_pair,
        password_expired=unset_to_none(api_user.password_expired),
        receive_notifications=unset_to_none(api_user.receive_notifications),
        role_ids=sorted(role.id for role in roles if role.id is not None),
    )


def normalize_desired(desired: UserModel) -> UserModel:
    """Apply the playbook's clear-value conventions and canonical ordering."""
    for name in CLEARABLE_STRINGS:
        if getattr(desired, name) == "":
            setattr(desired, name, None)

    if desired.linux_key_pair_id == 0:
        desired.linux_key_pair_id = None

    if desired.role_ids is not None:
        desired.role_ids = sorted(set(desired.role_ids))

    return desired


def is_set(params: Dict[str, Any], name: str) -> bool:
    """True when the playbook supplied the argument (an empty string counts as supplied)."""
    return params.get(name) is not None


def user_result(user: UserModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute the API reports, never the write-only ones."""
    data = user.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


class UserManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params
        self.desired = normalize_desired(UserModel.from_dict(module.params))
        self.tenant_id = module.params.get("tenant_id")
        self.require_password_change = bool(module.params.get("require_password_change"))

        if self.desired.role_ids == []:
            # A user always holds at least one role and the module never
            # removes roles, so an empty list can only be a mistake.
            module.fail_json(msg="role_ids must list at least one role")

    @property
    def users(self) -> Users:
        return self.module.sdk.users

    def tenant_kwargs(self) -> Dict[str, Any]:
        """Tenant scoping for list and create; by-id calls are unscoped (ids are global)."""
        return {"account_id": self.tenant_id} if self.tenant_id is not None else {}

    def settled(self, value: Optional[T], name: str) -> T:
        """Return a value validate_create() has already guaranteed to be set."""
        if value is None:
            self.module.fail_json(msg="creating user: %s is required" % name)

        return value

    def refuse_tenant_mismatch(self, current: UserModel, consequence: str) -> None:
        """Fail when tenant_id is set and the user found lives in another tenant."""
        if self.tenant_id is not None and current.tenant_id != self.tenant_id:
            self.module.fail_json(
                msg="user %r exists in tenant %s, not tenant %s; %s" % (current.username, current.tenant_id, self.tenant_id, consequence),
                user=user_result(current),
            )

    # -- lookup -------------------------------------------------------------

    def find(self) -> Optional[sdk_models.GetUserUser]:
        """Return the SDK user model for the targeted user, or None."""
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        return self.find_by_username(self.params["username"])

    def find_by_id(self, user_id: int) -> Optional[sdk_models.GetUserUser]:
        """Return the SDK user model for an id, or None when it does not exist."""
        try:
            response = self.users.get_user(id=user_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading user %s" % user_id):
                raise

        return self.user_object(response, user_id)

    def get(self, user_id: int) -> sdk_models.GetUserUser:
        """Return the SDK user model for an id that is known to exist."""
        with self.module.api_call("reading user %s" % user_id):
            response = self.users.get_user(id=user_id)

        return self.user_object(response, user_id)

    def user_object(self, response: sdk_models.GetUserResponse, user_id: int) -> sdk_models.GetUserUser:
        if response.user is None:
            self.module.fail_json(msg="reading user %s: the API returned no user object" % user_id)

        return response.user

    def find_by_username(self, username: str) -> Optional[sdk_models.GetUserUser]:
        with self.module.api_call("looking up user %r" % username):
            response = self.users.list_users(username=username, max=100, **self.tenant_kwargs())

        # The API filters usernames exactly but by database collation, which
        # is case-insensitive (as is the per-tenant uniqueness constraint).
        wanted = username.casefold()
        matches = [u for u in (response.users or []) if (u.username or "").casefold() == wanted]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up user %r: %d users match; use id to select one" % (username, len(matches)),
                ids=[u.id for u in matches],
            )

        match_id = matches[0].id

        if match_id is None:
            self.module.fail_json(msg="looking up user %r: the API returned a user without an id" % username)

        # The list entry is a summary; fetch the full object.
        return self.get(match_id)

    def parent_role_id(self, role_id: int) -> Optional[int]:
        """The master role a tenant's copy of a multitenant role was cloned from, or None."""
        try:
            response = self.module.sdk.roles.get_role(id=role_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading role %s" % role_id):
                raise

        parent = unset_to_none(response.role.parent_role_id) if response.role is not None else None

        if parent in (None, "", 0):
            return None

        try:
            return int(parent)
        except (TypeError, ValueError):
            return None

    # -- payloads -----------------------------------------------------------

    def create_payload(self) -> sdk_models.AddUserUserRequestTypedDict:
        d = self.desired
        user: sdk_models.AddUserUserRequestTypedDict = {
            "username": self.settled(d.username, "username"),
            "email": self.settled(d.email, "email"),
            "password": self.settled(d.password, "password"),
            "roles": [{"id": role_id} for role_id in self.settled(d.role_ids, "role_ids")],
        }

        if d.first_name is not None:
            user["first_name"] = d.first_name
        if d.last_name is not None:
            user["last_name"] = d.last_name
        if d.linux_username is not None:
            user["linux_username"] = d.linux_username
        if d.linux_password is not None:
            user["linux_password"] = d.linux_password
        if d.windows_username is not None:
            user["windows_username"] = d.windows_username
        if d.windows_password is not None:
            user["windows_password"] = d.windows_password
        if d.linux_key_pair_id is not None:
            user["linux_key_pair_id"] = d.linux_key_pair_id
        if d.receive_notifications is not None:
            user["receive_notifications"] = d.receive_notifications
        if self.require_password_change:
            user["password_expired"] = True

        return user

    def changes(self, current: UserModel) -> Dict[str, Any]:
        """Updatable attributes the playbook sets to a value different from the appliance."""
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not is_set(self.params, name):
                continue

            if getattr(self.desired, name) != getattr(current, name):
                changed[name] = getattr(self.desired, name)

        return changed

    def missing_roles(self, current: UserModel) -> List[int]:
        """Roles in role_ids the user holds neither directly nor as the tenant's copy."""
        if self.desired.role_ids is None:
            return []

        held = set(current.role_ids or [])
        missing = [role_id for role_id in self.desired.role_ids if role_id not in held]

        # A user in a sub-tenant is given the tenant's own copy of a master
        # multitenant role; the copy has its own id and the master as its
        # parent. Only resolved when something looks missing, so the common
        # case costs no extra API calls.
        for held_id in sorted(held.difference(self.desired.role_ids)):
            if not missing:
                break

            parent = self.parent_role_id(held_id)

            if parent in missing:
                missing.remove(parent)

        return missing

    def password_updates(self) -> Dict[str, str]:
        if self.params["update_password"] != "always":
            return {}

        return {name: getattr(self.desired, name) for name in PASSWORD_FIELDS if getattr(self.desired, name) is not None}

    def update_payload(self, changes: Dict[str, Any]) -> sdk_models.UpdateUserUserRequestTypedDict:
        """The PUT body: only the attributes that change, plus any password re-send.

        The API binds just the keys present in the payload, so nothing else
        is sent. ``changes["role_ids"]`` is the complete set the user holds
        afterwards (the API replaces the roles with the list it is given).
        """
        user: sdk_models.UpdateUserUserRequestTypedDict = {}

        if "username" in changes:
            user["username"] = changes["username"]
        if "email" in changes:
            user["email"] = changes["email"]
        if "first_name" in changes:
            user["first_name"] = changes["first_name"]
        if "last_name" in changes:
            user["last_name"] = changes["last_name"]
        if "linux_username" in changes:
            user["linux_username"] = self.cleared_value("linux_username", changes["linux_username"])
        if "windows_username" in changes:
            user["windows_username"] = self.cleared_value("windows_username", changes["windows_username"])
        if "linux_key_pair_id" in changes:
            user["linux_key_pair_id"] = changes["linux_key_pair_id"]
        if "receive_notifications" in changes:
            user["receive_notifications"] = changes["receive_notifications"]
        if "role_ids" in changes:
            user["roles"] = [{"id": role_id} for role_id in changes["role_ids"]]

        passwords = self.password_updates()

        if "password" in passwords:
            user["password"] = passwords["password"]
            if self.require_password_change:
                user["password_expired"] = True
        if "linux_password" in passwords:
            user["linux_password"] = passwords["linux_password"]
        if "windows_password" in passwords:
            user["windows_password"] = passwords["windows_password"]

        return user

    @staticmethod
    def cleared_value(name: str, value: Optional[str]) -> Optional[str]:
        """The wire value that clears ``name``: "" for the attributes the API cannot null."""
        if value is None and name in CLEARED_AS_EMPTY_STRING:
            return ""

        return value

    # -- state handlers -----------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        api_user = self.find()

        if api_user is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="user %s not found; omit id to create a new user" % self.params["id"])

            return self.create()

        current = user_from_api(api_user)
        self.refuse_tenant_mismatch(current, "it cannot be moved (tenant_id is immutable)")

        changes = self.changes(current)
        missing_roles = self.missing_roles(current)

        if missing_roles:
            changes["role_ids"] = sorted(set(current.role_ids or []).union(missing_roles))

        password_updates = self.password_updates()

        if not changes and not password_updates:
            return {"changed": False, "user": user_result(current)}

        after = UserModel.from_dict({**current.to_dict(omit_none=False), **changes})

        if "password" in password_updates and self.require_password_change:
            after.password_expired = True

        before_result = user_result(current)
        after_result = user_result(after)

        for name in password_updates:
            before_result[name] = "<unknown>"
            after_result[name] = "<updated>"

        diff = {"before": before_result, "after": after_result}

        if self.module.check_mode:
            return {"changed": True, "user": user_result(after), "diff": diff}

        updated = self.update(current, changes)

        return {"changed": True, "user": user_result(updated), "diff": diff}

    def create(self) -> Dict[str, Any]:
        self.module.validate_create(self.desired.to_dict(), "creating user %r" % self.desired.username)
        self.module.apply_create_defaults(self.desired)

        after = UserModel.from_dict(self.desired.to_dict())
        after.tenant_id = self.tenant_id
        after.password_expired = self.require_password_change
        diff = {"before": None, "after": user_result(after)}

        if self.module.check_mode:
            return {"changed": True, "user": user_result(after), "diff": diff}

        with self.module.api_call("creating user %r" % self.desired.username):
            response = self.users.add_user(body={"user": self.create_payload()}, **self.tenant_kwargs())

        created_id = response.user.id if response.user is not None else None

        if created_id is None:
            self.module.fail_json(msg="creating user %r: the API returned no user id" % self.desired.username, response=response.model_dump(mode="json"))

        created = user_from_api(self.get(created_id))

        return {"changed": True, "user": user_result(created), "diff": {"before": None, "after": user_result(created)}}

    def update(self, current: UserModel, changes: Dict[str, Any]) -> UserModel:
        user_id = current.id

        if user_id is None:
            self.module.fail_json(msg="updating user %r: the API returned a user without an id" % current.username)

        with self.module.api_call("updating user %r" % current.username):
            self.users.update_user(id=user_id, user=self.update_payload(changes))

        return user_from_api(self.get(user_id))

    def ensure_absent(self) -> Dict[str, Any]:
        api_user = self.find()

        if api_user is None:
            return {"changed": False, "user": None}

        current = user_from_api(api_user)
        self.refuse_tenant_mismatch(current, "it was not deleted")

        diff = {"before": user_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "user": user_result(current), "diff": diff}

        user_id = current.id

        if user_id is None:
            self.module.fail_json(msg="deleting user %r: the API returned a user without an id" % current.username)

        with self.module.api_call("deleting user %s" % user_id):
            self.users.delete_user(id=user_id)

        return {"changed": True, "user": user_result(current), "diff": diff}


def main() -> None:
    module = MorpheusModule(
        schema,
        extra_argument_spec={
            # A mode, not a secret: no_log is set explicitly so Ansible's
            # "*password*" heuristic does not warn.
            "update_password": {"type": "str", "choices": ["on_create", "always"], "default": "on_create", "no_log": False},
        },
        required_one_of=[["id", "username"]],
        supports_check_mode=True,
    )

    manager = UserManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
