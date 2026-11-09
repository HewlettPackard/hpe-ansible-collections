#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cluster_affinity_group
short_description: Manage Morpheus cluster affinity groups
version_added: 0.1.0
description:
  - Create, update or delete an affinity group of a cluster in HPE Morpheus.
    An affinity group is a placement rule for the virtual machines in it,
    keeping them on the same host (C(KEEP_TOGETHER)) or on different hosts
    (C(KEEP_SEPARATE)).
  - An existing group is located by O(id) when given, otherwise by O(name)
    within the cluster (matched case-insensitively). Morpheus does not keep
    the names of a cluster's groups unique, so several matches fail the task,
    naming their ids. O(cluster_id) is always needed, a group's API living
    under its cluster.
  - Creating a group requires O(cluster_id), O(name) and O(affinity_type);
    updating or deleting one needs O(id) or O(name) beside O(cluster_id). To
    rename a group select it by O(id); selecting it by the old O(name)
    creates a second group.
  - Arguments that are omitted leave the corresponding attribute unchanged.
  - O(server_ids) lists the compute servers the group must hold. Servers it
    holds beyond those are left in place, so the module never removes a
    member - an instance provisioned into the group stays. Morpheus writes
    a group's membership only as a whole, so taking a member out is left to
    a module of its own rather than done here. Every server a write carries
    is read first, since Morpheus empties a group's whole membership rather
    than write a list with a server it cannot load; an id that does not
    exist or that the user cannot see fails the task with nothing sent, as
    does a server that reports a host or a cloud not the cluster's, which
    Morpheus would accept and a KEEP_TOGETHER rule would then pin placement
    to. A server the user can see but not fully access passes the read and
    empties the group all the same; the read-back afterwards catches that,
    and the task fails naming it.
  - O(affinity_type) is set when the group is created. Morpheus ignores a
    changed type on update, and the module does not delete and recreate the
    group, so a different value fails the task with nothing changed; remove
    the group and create it again to change its type.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cluster_affinity_group_gen
options:
  server_ids:
    description:
      - The compute servers the group must hold, by id. A compute server is
        the machine record behind an instance - a guest virtual machine -
        not the hypervisor host it runs on.
      - Servers the group holds beyond these are kept; see the description.
      - Omitted, the membership is left as it is.
    type: list
    elements: int
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.cluster_affinity_group_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - Affinity groups need Morpheus 8.0.10 or later. The module reads the
    appliance version and fails before changing anything on an older one;
    when the version cannot be read the check is skipped and the API's own
    answer stands.
  - Today Morpheus enables affinity groups on HVM (C(mvm-cluster)) clusters
    only. The capability belongs to the cluster type, so a type a plugin
    contributes can carry it too.
  - On HVM the rule is applied by the cluster's dynamic placement
    (O(hpe.morpheus.cluster#module:config_hvm.dynamic_placement), off by
    default). With it off, the rule and its members are recorded but no
    virtual machine is moved. With it on, the task returns once Morpheus has
    recorded the rule; the virtual machines move when placement next runs,
    which has been observed to take between ninety seconds and six minutes.
  - An omitted O(active) creates an active group. The API treats a missing
    value as false on create and would make the group inactive, so the
    module always sends one there; an update leaves alone what it does not
    carry.
  - Tenant permissions (the API's C(tenants)) are not supported;
    O(resource_permissions), the sites block, is. On Morpheus 9.0.x the API
    refuses tenant permissions on an affinity group and, once it has been
    sent them, answers every read of that group with an error (MORPH-15806,
    fixed in 9.1.2). Such a group is read from the cluster's listing
    instead, which does not carry its resource permissions; the module
    warns, and sends them only when the task gives them whole - both
    O(resource_permissions.all) and O(resource_permissions.groups) - since
    there is nothing to merge a part with. A write of such a group is
    applied and then answered with the same error; the module reads the
    group back and reports what took, with a warning - except the resource
    permissions, which the listing does not carry, so whether they took is
    said to be unknown.
  - Whether O(resource_permissions) itself puts a group into that state on
    Morpheus 9.0.x - the server code suggests it does - has not yet been
    checked against an appliance; until it has, the option is sent there at
    the user's risk.
  - A group that cloud sync discovered (RV(cluster_affinity_group.source) is
    C(sync)) belongs to the cloud. The module reads it but neither changes
    nor deletes it. Nor does it write a combined VM-to-Host rule of
    Morpheus 9.1 (RV(cluster_affinity_group.host_group) and
    RV(cluster_affinity_group.vm_group) set), whose membership is the two
    groups' and not a server list; a task that would change one fails.
  - RV(cluster_affinity_group.pool_id) is assigned by Morpheus for a cluster's
    group and cannot be set.
'''

EXAMPLES = r'''
- name: Keep the web tier's virtual machines on different hosts
  hpe.morpheus.cluster_affinity_group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cluster_id: 15056
    name: web-tier
    affinity_type: KEEP_SEPARATE
    server_ids:
      - 572308
      - 572309

- name: Suspend a rule without removing it
  hpe.morpheus.cluster_affinity_group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cluster_id: 15056
    name: web-tier
    active: false

- name: Rename a group by id
  hpe.morpheus.cluster_affinity_group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cluster_id: 15056
    id: 6221
    name: web-tier-eu

- name: Read a group's members
  hpe.morpheus.cluster_affinity_group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cluster_id: 15056
    name: web-tier-eu
  register: web_tier

- name: Remove a group
  hpe.morpheus.cluster_affinity_group:
    api_url: https://morpheus.example.com
    api_username: admin
    api_password: "{{ morpheus_admin_password }}"
    cluster_id: 15056
    name: web-tier-eu
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.cluster_affinity_group_gen.RETURN_DOC (a unit test keeps them in
# step). ansible-doc only reads string literals, so it cannot be referenced
# from the schema.
RETURN = r'''
cluster_affinity_group:
  description:
    - The cluster_affinity_group object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    active:
      description:
        - Whether the affinity group is active.
      returned: success
      type: bool
    affinity_type:
      description:
        - The affinity type. Valid values are KEEP_TOGETHER and KEEP_SEPARATE.
      returned: success
      type: str
    cluster_id:
      description:
        - The ID of the cluster.
      returned: success
      type: int
    host_group:
      description:
        - >-
          The Host Group side of a combined VM-to-Host rule. Must be sent together with `vmGroup`,
          and `servers` must be empty.
      returned: success
      type: dict
      contains:
        id:
          description:
            - No description available.
          returned: success
          type: int
        name:
          description:
            - No description available.
          returned: success
          type: str
    id:
      description:
        - The ID of the cluster affinity group.
      returned: success
      type: int
    name:
      description:
        - The name of the affinity group.
      returned: success
      type: str
    owner:
      description:
        - Owning tenant account
      returned: success
      type: dict
      contains:
        id:
          description:
            - No description available.
          returned: success
          type: int
    pool_id:
      description:
        - The ID of the resource pool associated with the affinity group.
      returned: success
      type: int
    resource_permissions:
      description:
        - Resource permissions for group access.
      returned: success
      type: dict
      contains:
        all:
          description:
            - Pass true to allow access to all groups.
          returned: success
          type: bool
        groups:
          description:
            - Set of groups allowed access.
          returned: success
          type: list
          elements: dict
          contains:
            default:
              description:
                - Whether this is the default group.
              returned: success
              type: bool
            id:
              description:
                - Group ID.
              returned: success
              type: int
    servers:
      description:
        - >-
          The compute servers currently in this affinity group, reported by the API. Read-only:
          membership is managed with hpe_morpheus_cluster_affinity_group_member, one resource per
          member, so that servers added by other means -- an instance provisioned into the group, or
          a node added to one -- are not evicted.
      returned: success
      type: list
      elements: int
    source:
      description:
        - The source of the affinity group (e.g. user, sync).
      returned: success
      type: str
    visibility:
      description:
        - The visibility of the affinity group (public or private).
      returned: success
      type: str
    vm_group:
      description:
        - >-
          The VM Group side of a combined VM-to-Host rule. Must be sent together with `hostGroup`,
          and `servers` must be empty. Send `null` for both group fields to clear a combined rule.
      returned: success
      type: dict
      contains:
        id:
          description:
            - No description available.
          returned: success
          type: int
        name:
          description:
            - No description available.
          returned: success
          type: str
'''

from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional, Tuple, TypeVar, cast

from ansible_collections.hpe.morpheus.plugins.module_utils.affinity import (
    AFFINITY_GROUP_MIN_VERSION,
    SYNC_SOURCE,
    ClusterAffinityGroups,
    GroupModel,
    PermissionsModel,
    group_result,
    merged_members,
    merged_permissions,
    normalize_permissions,
    permissions_changed,
)
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every request key used below against the generated
    # models.
    from openapi import models as sdk_models

T = TypeVar("T")

# Names the feature in the appliance version check.
FEATURE = "cluster affinity groups"

# -- classification of the generated root options ----------------------------
#
# Every generated root option is in exactly one of these (held against the
# schema by test_every_argument_is_classified), so a regenerated schema with
# a new attribute fails the unit tests until a human decides how it is
# managed.

# Sent with PUT /api/clusters/{clusterId}/affinity-groups/{id}; compared with
# what the appliance reports.
UPDATABLE_FIELDS = ["name", "active", "visibility", "resource_permissions"]

# Set when the group is created. Morpheus ignores a change on update, and
# the module does not delete and recreate the group: a differing value is
# refused, nothing sent.
CREATE_TIME_FIELDS = ["affinity_type"]

# Generated root options that are not attributes of the group.
NOT_UPDATABLE: Dict[str, str] = {
    "cluster_id": "the cluster the group belongs to: selects the API path, never sent",
}

# The module's own option, beside the generated ones: the servers the group
# must hold. Compared as a subset of the membership, never the whole of it.
MEMBER_FIELDS = ["server_ids"]

# Sent with every PUT, changed or not: the SDK's update model fills in
# visibility=private when it is left out (see TestSDKContract), which would
# silently change the group. The API leaves alone what a PUT does not carry
# (a missing active counts as false on create only), so nothing else the
# task does not change is sent -- echoing it would revert a change another
# writer lands between the read under the lock and the PUT.
ALWAYS_SENT = ["visibility"]


def normalize_desired(desired: GroupModel) -> GroupModel:
    """Apply canonical ordering to what the task gives, so like compares with like."""
    desired.resource_permissions = normalize_permissions(desired.resource_permissions)

    return desired


def is_set(params: Dict[str, Any], name: str) -> bool:
    """True when the playbook supplied the argument (an empty list counts as supplied)."""
    return params.get(name) is not None


def describe_refusals(refusals: List[Tuple[str, Any, Any]]) -> str:
    return ", ".join("%s is %r, not %r" % (name, have, want) for name, have, want in refusals)


class ClusterAffinityGroupManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params
        self.desired = normalize_desired(GroupModel.from_dict(module.params))
        self.cluster_id: int = module.params["cluster_id"]
        self.groups = ClusterAffinityGroups(module, self.cluster_id)
        self.wanted_servers: Optional[List[int]] = None if module.params.get("server_ids") is None else sorted(set(module.params["server_ids"]))

        if self.params.get("name") is not None and not self.params["name"].strip():
            # The API's own answer to a blank name is no help (a bare field
            # error at best; the 403 the provider met, MORPH-16730, was more
            # likely its permission gate's), and a blank selector matches
            # nothing.
            module.fail_json(msg="name must not be empty")

    def settled(self, value: Optional[T], name: str) -> T:
        """Return a value validate_create() has already guaranteed to be set."""
        if value is None:
            self.module.fail_json(msg="creating cluster affinity group: %s is required" % name)

        return value

    # -- reads ----------------------------------------------------------------

    def find(self) -> Optional[GroupModel]:
        """The targeted group as the generated model, or None."""
        if self.params.get("id") is not None:
            return self.groups.find_by_id(self.params["id"])

        return self.groups.find_by_name(self.params["name"])

    # -- comparison -----------------------------------------------------------

    def refusals(self, current: GroupModel) -> List[Tuple[str, Any, Any]]:
        """The create-time attributes the task sets to something other than what the group has."""
        return [
            (name, getattr(current, name), getattr(self.desired, name))
            for name in CREATE_TIME_FIELDS
            if is_set(self.params, name) and getattr(self.desired, name) != getattr(current, name)
        ]

    def missing_servers(self, current: GroupModel) -> List[int]:
        """The servers the task lists that the group does not hold."""
        if self.wanted_servers is None:
            return []

        held = set(current.servers or [])

        return [server_id for server_id in self.wanted_servers if server_id not in held]

    def changes(self, current: GroupModel, permissions: bool = True) -> Dict[str, Any]:
        """Attributes the playbook sets to a value different from the appliance, the membership included.

        ``permissions`` False leaves the resource permissions out of it: a
        read-back from the listing cannot check them.
        """
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not is_set(self.params, name):
                continue

            if name == "resource_permissions":
                wanted = self.desired.resource_permissions

                if wanted is None or not permissions:
                    continue

                if self.groups.partial_read:
                    # Unreadable (see ClusterAffinityGroups.find_in_listing):
                    # nothing to merge the task's sub-options with, so sent
                    # as given -- whole, or not at all, since what the API
                    # makes of a sub-option left out is undocumented.
                    if wanted.all is None or wanted.groups is None:
                        self.module.fail_json(
                            msg="updating cluster affinity group %r: its resource permissions could not be read, so the task's cannot be "
                            "merged with them, and all without groups (or groups without all) would leave a sub-option to the API; give "
                            "both, or leave resource_permissions out. Nothing was changed" % current.name,
                            cluster_affinity_group=group_result(current),
                        )

                    changed[name] = wanted
                elif permissions_changed(wanted, current.resource_permissions):
                    # Sent whole, the sub-options the task leaves out as the
                    # group has them (see merged_permissions).
                    changed[name] = merged_permissions(current.resource_permissions, wanted)

                continue

            if getattr(self.desired, name) != getattr(current, name):
                changed[name] = getattr(self.desired, name)

        missing = self.missing_servers(current)

        if missing:
            changed["servers"] = merged_members(current.servers or [], missing)

        return changed

    def refuse_sync(self, current: GroupModel, consequence: str) -> None:
        """A group that cloud sync discovered is the cloud's to change: refuse, naming the group."""
        if current.source == SYNC_SOURCE:
            self.module.fail_json(
                msg="cluster affinity group %r (id %s) was discovered by cloud sync and is managed by the cloud; %s" % (current.name, current.id, consequence),
                cluster_affinity_group=group_result(current),
            )

    def refuse_unwritable(self, current: GroupModel, consequence: str) -> None:
        """Refuse a group the module reads but never writes: a sync-discovered one, a combined VM-to-Host rule.

        Checked on the first read, so a task that would change such a group
        fails before the lock, and again on the read under the lock, since
        a combined rule's two groups are writable and a write landing in
        between would otherwise be followed by this one's server list.
        """
        self.refuse_sync(current, consequence)
        self.refuse_combined_rule(current, consequence)

    def refuse_combined_rule(self, current: GroupModel, consequence: str) -> None:
        """A combined VM-to-Host rule (Morpheus 9.1) is read, never written: refuse, naming the group.

        Its membership is a VM group paired with a host group, not a server
        list, and the API takes the two shapes as exclusive; every PUT here
        carries the list and neither group, so a write would at best be
        refused and at worst clear the rule. Unverifiable below 9.1, where
        neither field is reported.
        """
        if current.host_group is not None or current.vm_group is not None:
            self.module.fail_json(
                msg="cluster affinity group %r (id %s) is a combined VM-to-Host rule (host_group and vm_group), whose membership is "
                "the two groups' and not a server list; the module does not write such a rule, and %s" % (current.name, current.id, consequence),
                cluster_affinity_group=group_result(current),
            )

    # -- payloads -------------------------------------------------------------

    @staticmethod
    def permissions_payload(permissions: PermissionsModel) -> sdk_models.UpdateClusterAffinityGroupResourcePermissionsRequestTypedDict:
        """resourcePermissions as the API takes them: {all, sites: [{id, default}]}.

        The create and the update request declare the block separately, in
        the same shape; the update's type stands for both.
        """
        payload: sdk_models.UpdateClusterAffinityGroupResourcePermissionsRequestTypedDict = {}

        if permissions.all is not None:
            payload["all"] = permissions.all

        if permissions.groups is not None:
            sites: List[sdk_models.UpdateClusterAffinityGroupSiteRequestTypedDict] = []

            for group in permissions.groups:
                if group.id is None:
                    continue

                site: sdk_models.UpdateClusterAffinityGroupSiteRequestTypedDict = {"id": group.id}

                if group.default is not None:
                    site["default"] = group.default

                sites.append(site)

            payload["sites"] = sites

        return payload

    def create_payload(self) -> sdk_models.SaveClusterAffinityGroupAffinityGroupRequestTypedDict:
        d = self.desired
        group: sdk_models.SaveClusterAffinityGroupAffinityGroupRequestTypedDict = {
            "name": self.settled(d.name, "name"),
            # The choices the generated schema enforces are the SDK's literals.
            "affinity_type": cast("sdk_models.SaveClusterAffinityGroupAffinityTypeRequest", self.settled(d.affinity_type, "affinity_type")),
            # Always sent: the API treats a missing value as false and would
            # create the group inactive, against its own default of true.
            "active": True if d.active is None else d.active,
            "visibility": cast("sdk_models.SaveClusterAffinityGroupVisibility", self.settled(d.visibility, "visibility")),
        }

        if self.wanted_servers is not None:
            group["servers"] = self.wanted_servers

        if d.resource_permissions is not None:
            group["resource_permissions"] = self.permissions_payload(d.resource_permissions)

        return group

    def update_payload(self, current: GroupModel, changes: Dict[str, Any]) -> sdk_models.UpdateClusterAffinityGroupAffinityGroupRequestTypedDict:
        """The PUT body: what changes, the visibility, and the whole membership.

        The API replaces the membership with the list it is given and has no
        encoding for "leave it alone" (a missing list and an empty list both
        empty the group), so every PUT carries the membership as it is right
        now -- read under the group's lock -- plus the servers the task adds.
        The name and the active flag go only when the task changes them: the
        API leaves alone what a PUT does not carry, and echoing them would
        revert a change another writer landed since the read.
        """
        visibility = changes.get("visibility", current.visibility)

        if visibility is None:
            self.module.fail_json(msg="updating cluster affinity group %r: the API returned an affinity group without a visibility" % current.name)

        group: sdk_models.UpdateClusterAffinityGroupAffinityGroupRequestTypedDict = {
            "visibility": cast("sdk_models.UpdateClusterAffinityGroupVisibility", visibility),
            "servers": changes.get("servers", current.servers or []),
        }

        if "name" in changes:
            group["name"] = changes["name"]

        if "active" in changes:
            group["active"] = changes["active"]

        if "resource_permissions" in changes and changes["resource_permissions"] is not None:
            group["resource_permissions"] = self.permissions_payload(changes["resource_permissions"])

        return group

    # -- writes ---------------------------------------------------------------

    def create(self) -> Dict[str, Any]:
        what = "creating cluster affinity group %r" % self.desired.name
        self.module.validate_create(self.desired.to_dict(), what)

        if self.desired.affinity_type is None:
            self.module.fail_json(msg="%s: affinity_type is required to create it" % what)

        self.module.apply_create_defaults(self.desired)

        after = GroupModel.from_dict(self.desired.to_dict())
        after.active = True if after.active is None else after.active
        after.servers = self.wanted_servers or []
        diff = {"before": None, "after": group_result(after)}

        # Before the check-mode return: a server the API would not load is
        # a failure the prediction should show too.
        if self.wanted_servers:
            self.groups.check_servers(what, self.wanted_servers)

        if self.module.check_mode:
            return {"changed": True, "cluster_affinity_group": group_result(after), "diff": diff}

        created_id, inconclusive = self.groups.save(what, self.create_payload())
        created = self.groups.get(created_id)
        # The create-time attributes too: this is the one write that sets
        # them, and a later run could only refuse to. A group whose own read
        # answers 500 is read from the listing, which cannot show whether the
        # permissions it was created with took.
        undone = sorted(self.undone(created) + [refusal[0] for refusal in self.refusals(created)])
        unverifiable = ["resource_permissions"] if self.desired.resource_permissions is not None and self.groups.partial_read else []
        self.verify(what, created, undone=undone, inconclusive=inconclusive, unverifiable=unverifiable)

        return {"changed": True, "cluster_affinity_group": group_result(created), "diff": {"before": None, "after": group_result(created)}}

    def update(self, current: GroupModel) -> Tuple[GroupModel, GroupModel, bool]:
        """Apply the task to the group as it is under the lock; the group then and afterwards, and whether anything was sent.

        What to send is decided from the group as it is now, not as it was
        when the task looked. Another writer may have added a server since,
        and echoing the earlier list would evict it; or changed an attribute
        the task sets, which the first comparison found already right and
        the payload would otherwise take from this read and write back as
        if the task had asked for it. Nothing left to change -- the other
        writer did it all -- is nothing to send.
        """
        what = "updating cluster affinity group %r" % current.name
        group_id = self.groups.id_of(current, what)
        sent: List[int] = []
        inconclusive: Optional[Exception] = None

        with self.groups.locked(group_id):
            latest = self.groups.get(group_id)
            self.refuse_unwritable(latest, "it was not changed")
            changes = self.changes(latest)

            if changes:
                payload = self.update_payload(latest, changes)
                sent = payload.get("servers") or []
                # Every one the PUT carries, the group's own members included:
                # one the API would not load empties the group.
                self.groups.check_servers(what, sent)
                inconclusive = self.groups.update(what, group_id, payload)

            updated = self.groups.get(group_id)

        # The listing does not carry the resource permissions: a read-back
        # from it cannot say whether the ones the PUT carried took.
        unverifiable = ["resource_permissions"] if "resource_permissions" in changes and self.groups.partial_read else []
        self.verify(what, updated, sent, self.undone(updated), inconclusive, unverifiable, before=latest)

        return latest, updated, bool(changes)

    def undone(self, group: GroupModel) -> List[str]:
        """The attributes the task sets that the group, read back after the write, does not have.

        The comparison that decides an update, made against the read-back
        of a create or an update. The membership is ``verify``'s, with the
        list the write carried; the resource permissions are left out when
        the read-back came from the listing, which does not carry them.
        """
        undone = self.changes(group, permissions=not self.groups.partial_read)
        undone.pop("servers", None)

        return sorted(undone)

    def verify(
        self,
        what: str,
        group: GroupModel,
        sent: Iterable[int] = (),
        undone: Iterable[str] = (),
        inconclusive: Optional[Exception] = None,
        unverifiable: Iterable[str] = (),
        before: Optional[GroupModel] = None,
    ) -> None:
        """Fail when the group, read back after a write, does not have what the write gave it.

        The write being accepted is not proof it took: Morpheus empties a
        group's whole membership when the list carries a server it cannot
        load -- the read before the write catches the ids it can, not the
        full access the write needs -- and the API replaces the record with
        the request, so a writer that read before this write and wrote after
        it has silently undone it; and a group reported made must be the one
        the task described. ``undone`` names the attributes the task sets
        that the read-back does not have. The membership is held to the
        servers the task listed and to every one the write carried
        (``sent``): a carried member the group does not hold afterwards was
        lost the same way, whatever the task set out to change. A write
        Morpheus answered 500 (``inconclusive``) is judged here alone: taken
        when the read-back has it, the 500 reported when it does not -- except
        for what the read-back could not see (``unverifiable``: the resource
        permissions, when it came from the listing), which is then neither
        confirmed nor denied, and said so. Such a failure reports a change
        when the read-back differs from the group as read under the lock
        (``before``), or when there was no group before (a create): a write
        that took in part, or emptied the membership, or made the group,
        changed it all the same.
        """
        held = set(group.servers or [])
        missing = sorted(set(self.wanted_servers or []).union(sent).difference(held))
        undone = list(undone)
        unverifiable = list(unverifiable)

        if not undone and not missing:
            if inconclusive is not None and unverifiable:
                self.module.warn(
                    "%s: Morpheus answered %s, and whether the %s the write carried took cannot be read back: the group is read from "
                    "the listing, which does not carry them" % (what, self.module.describe_api_error(inconclusive), ", ".join(unverifiable))
                )

            return

        problems = []

        if undone:
            problems.append("its %s %s not as the task sets" % (", ".join(undone), "is" if len(undone) == 1 else "are"))

        if missing:
            problems.append("it does not hold server(s) %s" % ", ".join(str(server_id) for server_id in missing))

        if inconclusive is not None:
            changed = before is None or group_result(group) != group_result(before)
            self.module.fail_json(
                msg="%s: Morpheus answered %s and afterwards %s: the write did not %stake"
                % (what, self.module.describe_api_error(inconclusive), " and ".join(problems), "all " if changed else ""),
                changed=changed,
                cluster_affinity_group=group_result(group),
            )

        self.module.fail_json(
            msg="%s: Morpheus accepted the request but afterwards %s. The likelier cause is a server in the list that Morpheus could "
            "not load - one that does not exist, or that this user cannot fully access - for which it drops the whole membership and "
            "answers success; otherwise a write from another process managing the group at the same time, which replaces it as a "
            "whole. Check the group and its servers, and do not manage one group from several places at once"
            % (what, " and ".join(problems)),
            changed=True,
            cluster_affinity_group=group_result(group),
        )

    # -- state handlers -------------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        self.module.require_appliance_version(FEATURE, AFFINITY_GROUP_MIN_VERSION)
        current = self.find()

        if current is None:
            if self.params.get("id") is not None:
                self.module.fail_json(
                    msg="cluster affinity group %s not found in cluster %s; omit id to create a new affinity group" % (self.params["id"], self.cluster_id)
                )

            return self.create()

        refusals = self.refusals(current)

        if refusals:
            self.module.fail_json(
                msg="cluster affinity group %r: %s. Morpheus sets these only when it creates an affinity group; the module does not delete and recreate it"
                % (current.name, describe_refusals(refusals)),
                cluster_affinity_group=group_result(current),
            )

        changes = self.changes(current)

        if not changes:
            return {"changed": False, "cluster_affinity_group": group_result(current)}

        self.refuse_unwritable(current, "it was not changed")

        # The prediction: the scalar changes over the current state, then the
        # nested ones, which the generated model builds from dicts only.
        scalars = {name: value for name, value in changes.items() if name in ("name", "active", "visibility")}
        after = GroupModel.from_dict({**current.to_dict(omit_none=False), **scalars})
        after.servers = changes.get("servers", current.servers)
        after.resource_permissions = changes.get("resource_permissions", current.resource_permissions)
        diff = {"before": group_result(current), "after": group_result(after)}

        if self.module.check_mode:
            # The prediction is held to the task's own ids at least; the list
            # the PUT would carry is only known under the lock.
            if "servers" in changes:
                self.groups.check_servers("updating cluster affinity group %r" % current.name, self.wanted_servers or [])

            return {"changed": True, "cluster_affinity_group": group_result(after), "diff": diff}

        latest, updated, written = self.update(current)

        if not written:
            # Another writer got there first: nothing was sent, and the change
            # predicted from the first read did not happen.
            return {"changed": False, "cluster_affinity_group": group_result(updated)}

        # The diff is of the write: the group the PUT replaced, read under the
        # lock, and the one it left. What another writer changed between the
        # task's first read and the lock is on both sides of it, not claimed
        # as this task's doing; the prediction above is check mode's.
        return {"changed": True, "cluster_affinity_group": group_result(updated), "diff": {"before": group_result(latest), "after": group_result(updated)}}

    def ensure_absent(self) -> Dict[str, Any]:
        self.module.require_appliance_version(FEATURE, AFFINITY_GROUP_MIN_VERSION)
        current = self.find()

        if current is None:
            return {"changed": False, "cluster_affinity_group": None}

        refusals = self.refusals(current)

        if refusals:
            self.module.fail_json(
                msg="cluster affinity group %r does not match the task (%s); it was not deleted" % (current.name, describe_refusals(refusals)),
                cluster_affinity_group=group_result(current),
            )

        self.refuse_sync(current, "it was not deleted")

        diff = {"before": group_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "cluster_affinity_group": group_result(current), "diff": diff}

        what = "deleting cluster affinity group %r" % current.name

        if not self.groups.delete(what, self.groups.id_of(current, what)):
            self.module.fail_json(
                msg="%s: Morpheus accepted the request but refused the delete (success: false); the group was not deleted" % what,
                cluster_affinity_group=group_result(current),
            )

        return {"changed": True, "cluster_affinity_group": group_result(current), "diff": diff}


def main() -> None:
    module = MorpheusModule(
        schema,
        extra_argument_spec={"server_ids": {"type": "list", "elements": "int"}},
        required_one_of=[["id", "name"]],
        required_by={"id": ["cluster_id"], "name": ["cluster_id"]},
        supports_check_mode=True,
    )

    manager = ClusterAffinityGroupManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
