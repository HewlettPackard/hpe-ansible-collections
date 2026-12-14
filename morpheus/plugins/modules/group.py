#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: group
short_description: Manage Morpheus groups
version_added: 0.1.0
description:
  - Create, update or delete a group in HPE Morpheus.
  - An existing group is located by O(id) when given, otherwise by O(name).
    Group names are unique per tenant and matched case-insensitively, as the
    API matches them. You can manage only groups in the connection's tenant.
  - Creating a group requires O(name); updating or deleting one only needs
    O(id) or O(name). To rename a group select it by O(id); selecting it by
    the old O(name) creates a second group.
  - Omitted arguments leave the corresponding attributes unchanged.
    The module sends only attributes that differ.
  - Set O(code) or O(location) to V(null) to clear it. An empty string
    clears it too.
  - O(labels) and O(cloud_ids) are the complete sets the group holds after
    the task, so an empty list (or V(null)) removes every label or detaches
    every cloud. Detaching a cloud only removes it from the group; the cloud
    itself is not deleted.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.group_gen
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.group_gen) fragment and the
    RETURN block are generated from the Morpheus OpenAPI specification.
  - A group that still has instances or clusters cannot be deleted; the API
    refuses the deletion and the task fails with its message.
'''

EXAMPLES = r'''
- name: Ensure a group exists with two clouds attached
  hpe.morpheus.group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Production
    code: prod
    location: Dublin
    labels:
      - env:prod
      - team:platform
    cloud_ids:
      - 1
      - 5
    state: present

- name: Rename a group by id
  hpe.morpheus.group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    name: Production EU

- name: Clear a group's code and detach every cloud
  hpe.morpheus.group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Production
    code: null
    cloud_ids: []

- name: Remove a group by name
  hpe.morpheus.group:
    api_url: https://morpheus.example.com
    api_username: admin
    api_password: "{{ morpheus_admin_password }}"
    name: Staging
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.group_gen.RETURN_DOC (a unit test keeps them in step). ansible-doc
# only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
group:
  description:
    - The group object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    cloud_ids:
      description:
        - List of cloud ids to add to the group
      returned: success
      type: list
      elements: int
    code:
      description:
        - Optional code for use with policies
      returned: success
      type: str
    id:
      description:
        - The ID of the group
      returned: success
      type: int
    labels:
      description:
        - The organization labels associated with the group
      returned: success
      type: list
      elements: str
    location:
      description:
        - Optional location for the group
      returned: success
      type: str
    name:
      description:
        - A unique name for the group
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, Dict, List, Optional, TypeVar

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import group_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute and request key used below against
    # the generated models.
    from openapi import models as sdk_models
    from openapi.groups import Groups

GroupModel = schema.GroupModel

T = TypeVar("T")

# Attributes sent with PUT /api/groups/{id}.
UPDATABLE_FIELDS = ["name", "code", "location", "labels"]

# Attributes sent with PUT /api/groups/{id}/update-zones, a separate call
# (see GroupManager.update).
CLOUD_FIELDS = ["cloud_ids"]

# Nullable API attributes: a null in the playbook clears the value on the
# appliance (an empty string does too: Morpheus binds "" as null, so a
# literal "" could never read back). The SDK omits a None from the request,
# so "" is what goes on the wire for a clear (see cleared_value()).
CLEARABLE_STRINGS = ["code", "location"]

# Lists that are the complete set the group holds: compared as sorted sets,
# sent whole; an empty list, or a null, clears them.
SET_FIELDS = ["labels", "cloud_ids"]

# Every attribute a null clears.
CLEARABLE = CLEARABLE_STRINGS + SET_FIELDS


def nullable_str(value: Any) -> Optional[str]:
    """Map the SDK's Unset marker and the empty string to None: both mean "no value"."""
    value = unset_to_none(value)

    return None if value in (None, "") else value


def group_from_api(api_group: sdk_models.GetGroupsGroup) -> GroupModel:
    """Map the SDK's group response model to the generated GroupModel."""
    zones: List[sdk_models.GetGroupsZone] = api_group.zones or []

    return GroupModel(
        id=api_group.id,
        name=api_group.name,
        code=nullable_str(api_group.code),
        location=nullable_str(api_group.location),
        labels=sorted(set(api_group.labels or [])),
        cloud_ids=sorted(zone.id for zone in zones if zone.id is not None),
    )


def normalize_desired(desired: GroupModel) -> GroupModel:
    """Apply the playbook's clear-value conventions and canonical ordering."""
    for name in CLEARABLE_STRINGS:
        if getattr(desired, name) == "":
            setattr(desired, name, None)

    if desired.labels is not None:
        desired.labels = sorted(set(desired.labels))

    if desired.cloud_ids is not None:
        desired.cloud_ids = sorted(set(desired.cloud_ids))

    return desired


def group_result(group: GroupModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute the API reports, never the write-only ones."""
    data = group.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


class GroupManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params
        self.desired = normalize_desired(GroupModel.from_dict(module.params))
        module.clear_lists(self.desired, SET_FIELDS)

        if self.params.get("name") is not None and not self.params["name"].strip():
            # The API rejects a blank name, and a blank selector matches nothing.
            module.fail_json(msg="name must not be empty")

    @property
    def groups(self) -> Groups:
        return self.module.sdk.groups

    def settled(self, value: Optional[T], name: str) -> T:
        """Return a value validate_create() has already guaranteed to be set."""
        if value is None:
            self.module.fail_json(msg="creating group: %s is required" % name)

        return value

    # -- lookup -------------------------------------------------------------

    def find(self) -> Optional[sdk_models.GetGroupsGroup]:
        """Return the SDK group model for the targeted group, or None."""
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_id(self, group_id: int) -> Optional[sdk_models.GetGroupsGroup]:
        """Return the SDK group model for an id, or None when it does not exist."""
        try:
            response = self.groups.get_groups(id=group_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading group %s" % group_id):
                raise

        return self.group_object(response, group_id)

    def get(self, group_id: int) -> sdk_models.GetGroupsGroup:
        """Return the SDK group model for an id that is known to exist."""
        with self.module.api_call("reading group %s" % group_id):
            response = self.groups.get_groups(id=group_id)

        return self.group_object(response, group_id)

    def group_object(self, response: sdk_models.GetGroupsResponse, group_id: int) -> sdk_models.GetGroupsGroup:
        if response.group is None:
            self.module.fail_json(msg="reading group %s: the API returned no group object" % group_id)

        return response.group

    def find_by_name(self, name: str) -> Optional[sdk_models.GetGroupsGroup]:
        with self.module.api_call("looking up group %r" % name):
            response = self.groups.list_groups(name=name, max=100)

        # The API filters names exactly but by database collation, which is
        # case-insensitive (as is the per-tenant uniqueness constraint).
        wanted = name.casefold()
        matches = [g for g in (response.groups or []) if (g.name or "").casefold() == wanted]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up group %r: %d groups match; use id to select one" % (name, len(matches)),
                ids=[g.id for g in matches],
            )

        match_id = matches[0].id

        if match_id is None:
            self.module.fail_json(msg="looking up group %r: the API returned a group without an id" % name)

        # Read the object back through the same call every other path uses.
        return self.get(match_id)

    # -- payloads -----------------------------------------------------------

    def create_payload(self) -> sdk_models.AddGroupsGroupRequestTypedDict:
        d = self.desired
        group: sdk_models.AddGroupsGroupRequestTypedDict = {
            "name": self.settled(d.name, "name"),
        }

        if d.code is not None:
            group["code"] = d.code
        if d.location is not None:
            group["location"] = d.location
        if d.labels is not None:
            group["labels"] = d.labels

        return group

    def changes(self, current: GroupModel) -> Dict[str, Any]:
        """Attributes the playbook sets to a value different from the appliance, clouds included.

        A null on a clearable attribute is a value here (None, the cleared
        form); on any other attribute, and when omitted, the argument leaves
        the attribute alone.
        """
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS + CLOUD_FIELDS:
            if not self.module.supplied(name, clearable=name in CLEARABLE):
                continue

            if getattr(self.desired, name) != getattr(current, name):
                changed[name] = getattr(self.desired, name)

        return changed

    def update_payload(self, current: GroupModel, changes: Dict[str, Any]) -> sdk_models.UpdateGroupsGroupRequestTypedDict:
        """The PUT body: the name (the API requires it) plus only the attributes that change.

        The API binds just the keys present in the payload, so nothing else
        is sent; labels are the complete list the group holds afterwards.
        """
        name = changes.get("name", current.name)

        if name is None:
            self.module.fail_json(msg="updating group %s: the API returned a group without a name" % current.id)

        group: sdk_models.UpdateGroupsGroupRequestTypedDict = {"name": name}

        if "code" in changes:
            group["code"] = self.cleared_value(changes["code"])
        if "location" in changes:
            group["location"] = self.cleared_value(changes["location"])
        if "labels" in changes:
            group["labels"] = changes["labels"]

        return group

    @staticmethod
    def cleared_value(value: Optional[str]) -> str:
        """The wire value for a nullable string: "" clears it (the API binds "" as null)."""
        return "" if value is None else value

    @staticmethod
    def clouds_payload(cloud_ids: List[int]) -> sdk_models.UpdateGroupsZonesGroupTypedDict:
        """The update-zones body: every cloud the group holds afterwards; empty detaches them all."""
        return {"zones": [{"id": cloud_id} for cloud_id in cloud_ids]}

    # -- state handlers -----------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        api_group = self.find()

        if api_group is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="group %s not found; omit id to create a new group" % self.params["id"])

            return self.create()

        current = group_from_api(api_group)
        changes = self.changes(current)

        if not changes:
            return {"changed": False, "group": group_result(current)}

        after = GroupModel.from_dict({**current.to_dict(omit_none=False), **changes})
        diff = {"before": group_result(current), "after": group_result(after)}

        if self.module.check_mode:
            return {"changed": True, "group": group_result(after), "diff": diff}

        updated = self.update(current, changes)

        return {"changed": True, "group": group_result(updated), "diff": diff}

    def create(self) -> Dict[str, Any]:
        self.module.validate_create(self.desired.to_dict(), "creating group %r" % self.desired.name)
        self.module.apply_create_defaults(self.desired)

        after = GroupModel.from_dict(self.desired.to_dict())
        after.labels = after.labels or []
        after.cloud_ids = after.cloud_ids or []
        diff = {"before": None, "after": group_result(after)}

        if self.module.check_mode:
            return {"changed": True, "group": group_result(after), "diff": diff}

        with self.module.api_call("creating group %r" % self.desired.name):
            response = self.groups.add_groups(request={"group": self.create_payload()})

        created_id = response.group.id if response.group is not None else None

        if created_id is None:
            self.module.fail_json(msg="creating group %r: the API returned no group id" % self.desired.name, response=response.model_dump(mode="json"))

        # The clouds are a separate call; a new group has none to detach.
        if self.desired.cloud_ids:
            self.update_clouds(created_id, self.desired.cloud_ids)

        created = group_from_api(self.get(created_id))

        return {"changed": True, "group": group_result(created), "diff": {"before": None, "after": group_result(created)}}

    def update(self, current: GroupModel, changes: Dict[str, Any]) -> GroupModel:
        group_id = current.id

        if group_id is None:
            self.module.fail_json(msg="updating group %r: the API returned a group without an id" % current.name)

        if any(name in changes for name in UPDATABLE_FIELDS):
            with self.module.api_call("updating group %r" % current.name):
                self.groups.update_groups(id=group_id, group=self.update_payload(current, changes))

        if "cloud_ids" in changes:
            self.update_clouds(group_id, changes["cloud_ids"])

        return group_from_api(self.get(group_id))

    def update_clouds(self, group_id: int, cloud_ids: List[int]) -> None:
        with self.module.api_call("updating the clouds of group %s" % group_id):
            self.groups.update_groups_zones(id=group_id, group=self.clouds_payload(cloud_ids))

    def ensure_absent(self) -> Dict[str, Any]:
        api_group = self.find()

        if api_group is None:
            return {"changed": False, "group": None}

        current = group_from_api(api_group)
        diff = {"before": group_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "group": group_result(current), "diff": diff}

        group_id = current.id

        if group_id is None:
            self.module.fail_json(msg="deleting group %r: the API returned a group without an id" % current.name)

        with self.module.api_call("deleting group %s" % group_id):
            self.groups.remove_groups(id=group_id)

        return {"changed": True, "group": group_result(current), "diff": diff}


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    manager = GroupManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
