#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cloud_affinity_group
short_description: Manage Morpheus cloud affinity groups
version_added: 0.1.0
description:
  - Create, update or delete an affinity group of a cloud in HPE Morpheus.
    An affinity group is a placement rule for the virtual machines in it,
    keeping them on the same host (C(KEEP_TOGETHER)) or on different hosts
    (C(KEEP_SEPARATE)); on VMware it is a DRS rule of the resource pool the
    group is scoped to.
  - An existing group is located by O(id) when given, otherwise by O(name)
    within the cloud. Names are matched case-insensitively and need not be
    unique within a cloud. If several groups match, the task fails and lists
    their ids. O(cloud_id) is required for every operation.
  - Creating a group requires O(cloud_id), O(name) and O(pool_id) - and, on
    Morpheus 9.1 or later, at least one server in O(servers) or
    O(server_ids), as a group there cannot be empty (an affinity rule needs
    either a servers list or a VM group and a host group); updating or
    deleting one needs O(id) or O(name) in addition to O(cloud_id). To rename a group select it by
    O(id); selecting it by the old O(name) creates a second group.
  - Arguments that are omitted leave the corresponding attribute unchanged.
  - O(servers) is the group's exact membership, owned by the task. The
    group is created with these servers; on update the membership is
    compared with O(servers) as a set and, when it differs, replaced by
    exactly this list, so a server added by other means (an instance
    provisioned into the group, M(hpe.morpheus.cloud_affinity_group_member))
    is removed again. Leave O(servers) out to leave the membership alone,
    or to manage it with O(server_ids) or M(hpe.morpheus.cloud_affinity_group_member).
    O(servers) and O(server_ids) are mutually exclusive.
  - O(server_ids) lists the compute servers the group must hold. Servers it
    holds beyond those are left in place, so O(server_ids) never removes a
    member - an instance provisioned into the group, or a server added with
    M(hpe.morpheus.cloud_affinity_group_member), stays. Remove a member
    with that module and V(state=absent).
  - O(affinity_type) and O(pool_id) are set when the group is created. A
    group created without O(affinity_type) is a C(KEEP_SEPARATE) group, the
    API's default; set it for a C(KEEP_TOGETHER) group. Morpheus ignores a
    changed type on update, and the module does not delete and recreate the
    group, so a different value fails the task with nothing changed; remove
    the group and create it again to change them.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cloud_affinity_group_gen
options:
  servers:
    description:
      - IDs of the compute servers that make up the group, exactly. These are
        guest virtual machines, not their hypervisor hosts.
      - The group is created with these members. On update, a group whose
        membership differs from this list as a set is given exactly this
        list; servers it holds beyond it are removed.
      - Omit this option to leave membership unchanged. Do not set it on a
        group whose members M(hpe.morpheus.cloud_affinity_group_member)
        manages; each would undo the other.
      - On Morpheus 9.1 or later a group needs at least one server, so
        V([]) is refused; see the notes.
      - Mutually exclusive with O(server_ids).
    type: list
    elements: int
  server_ids:
    description:
      - IDs of the compute servers that must belong to the group. These are
        guest virtual machines, not their hypervisor hosts.
      - Servers the group holds beyond these are kept; see the description.
      - Omit this option to leave membership unchanged.
      - Mutually exclusive with O(servers).
    type: list
    elements: int
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.cloud_affinity_group_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - Affinity groups require Morpheus 8.0.10 or later. On older versions, the
    module fails before making changes. If it cannot read the version, it
    skips this check and lets the API validate the request.
  - Morpheus 9.1 refuses an affinity group with no servers (an affinity
    rule needs either a servers list or a VM group and a host group). On
    Morpheus 9.1 or later the module therefore fails, before anything is
    sent and in check mode too, a create that neither O(servers) nor
    O(server_ids) gives at least one server, and an update with
    V(servers=[]), which would empty the group; create the group after the
    servers it will hold. On older versions, or when the module cannot
    read the version, the request is sent and the API's answer stands.
  - Use O(servers) or the member module
    M(hpe.morpheus.cloud_affinity_group_member) on a group, not both; O(servers)
    removes every member it does not list.
  - Morpheus enables cloud affinity groups on the VMware, VMware Cloud on
    AWS and MacStadium cloud types. For an HVM cluster use
    M(hpe.morpheus.cluster_affinity_group).
  - O(pool_id) must identify a resource pool of type Cluster in the cloud.
    VMware creates the DRS rule on that cluster and refuses a group without
    a pool ("No pool specified for affinity group"). The module checks the
    pool's cloud and type before creating the group because Morpheus does
    not, and vCenter's error does not identify a wrong pool.
  - For each server sent in a write, the module checks the cloud but not
    the pool. A virtual machine may use a child pool within the cluster.
    List only servers from that cluster; Morpheus does not check this.
    A VMware DRS rule needs two virtual machines. With only one member,
    vCenter rejects the rule and an instance provisioned into the group
    fails at power on.
  - An omitted O(active) creates an active group. The API treats a missing
    value as false on create and would make the group inactive, so the
    module always sends one there; an update leaves alone what it does not
    carry. On VMware the DRS rule is made before Morpheus records the flag,
    so a group created with V(active=false) has an enabled rule in vCenter
    while Morpheus reports it inactive, and a later task setting
    V(active=false) finds nothing to change. Create the group active and
    disable it in a later task.
  - Tenant permissions (the API's C(tenants)) are not supported;
    O(resource_permissions), which controls group access, is. On Morpheus 9.0.x the API
    refuses tenant permissions on an affinity group and, once it has been
    sent them, answers every read of that group with an error (MORPH-15806,
    fixed in 9.1.2). Such a group is read from the cloud's listing instead,
    which does not carry its resource permissions; the module warns, and
    sends them only when the task gives them whole - both
    O(resource_permissions.all) and O(resource_permissions.groups) - since
    the current permissions are unavailable for a partial update. A write
    to such a group applies the changes but returns the same error. The
    module reads the group back and reports the changes with a warning.
    It cannot confirm changes to resource permissions because the listing
    does not include them.
  - O(resource_permissions) may cause the same read failure on Morpheus 9.0.x.
    The server code suggests this, but it has not been tested on an appliance.
    Use this option on Morpheus 9.0.x at your own risk.
  - A group that cloud sync discovered (RV(cloud_affinity_group.source) is
    C(sync)) is a DRS rule the cloud owns and rewrites on every sync. The
    module reads it but neither changes nor deletes it. Sync also matches a
    group the module made to its rule in vCenter and takes the rule's type,
    active flag and members from there, so a change made in vCenter comes
    back to Morpheus on the next sync; the module's next run re-applies
    what the task sets, and re-adds a server in O(server_ids) the rule
    lost. Nor does the module write a combined VM-to-Host rule of Morpheus
    9.1 (RV(cloud_affinity_group.host_group) and
    RV(cloud_affinity_group.vm_group) set), whose membership is the two
    groups' and not a server list; a task that would change one fails.
'''

EXAMPLES = r'''
- name: Keep the database tier's virtual machines apart
  hpe.morpheus.cloud_affinity_group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cloud_id: 2
    name: db-tier
    affinity_type: KEEP_SEPARATE
    pool_id: 15
    server_ids:
      - 572255
      - 572256

- name: Suspend a rule without removing it
  hpe.morpheus.cloud_affinity_group:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cloud_id: 2
    name: db-tier
    active: false

- name: Remove a group by id
  hpe.morpheus.cloud_affinity_group:
    api_url: https://morpheus.example.com
    api_username: admin
    api_password: "{{ morpheus_admin_password }}"
    cloud_id: 2
    id: 6045
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.cloud_affinity_group_gen.RETURN_DOC (a unit test keeps them in
# step). ansible-doc only reads string literals, so it cannot be referenced
# from the schema.
RETURN = r'''
cloud_affinity_group:
  description:
    - The cloud_affinity_group object.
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
        - >-
          The affinity type. Valid values are KEEP_TOGETHER and KEEP_SEPARATE. Defaults to
          KEEP_SEPARATE on the appliance when omitted at creation.
      returned: success
      type: str
    cloud_id:
      description:
        - The ID of the cloud.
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
        - The ID of the cloud affinity group.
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
        - The ID of the resource pool to scope the affinity group to.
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
          The compute servers in this affinity group, as the API reports them. Set it to own the
          group's membership: the group is created with these members and every later run re-asserts
          exactly this set, so a server added by other means -- an instance provisioned into the
          group, a node added to one -- is removed again. Leave it out to manage membership one
          server at a time with hpe_morpheus_cloud_affinity_group_member (never both on one group).
          Morpheus 9.1 refuses to create an affinity group with no members: a VM-to-VM rule needs
          this set, and the other shape it accepts -- a VM-to-host rule from a VM group and a host
          group -- is read-only here, so against 9.1 a group can only be created with this set
          (refused up front on 9.1 and later, before the API is called).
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

from typing import Dict

from ansible_collections.hpe.morpheus.plugins.module_utils.affinity import AffinityGroupManager, CloudAffinityGroups, nullable
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_affinity_group_gen as schema

# -- classification of the generated root options ----------------------------
#
# Every generated root option is in exactly one of these (held against the
# schema by test_every_argument_is_classified), so a regenerated schema with
# a new attribute fails the unit tests until a human decides how it is
# managed. The policy itself is module_utils/affinity.py's, shared with the
# cluster module.

# Sent with PUT /api/zones/{zoneId}/affinity-groups/{id}; compared with what
# the appliance reports.
UPDATABLE_FIELDS = ["name", "active", "visibility", "resource_permissions"]

# Set when the group is created. Morpheus ignores a change on update, and
# the module does not delete and recreate the group: a differing value is
# refused, nothing sent. The pool is the cloud's own: Morpheus takes it for
# a cloud's group and assigns it for a cluster's.
CREATE_TIME_FIELDS = ["affinity_type", "pool_id"]

# Generated root options that are not attributes of the group.
NOT_UPDATABLE: Dict[str, str] = {
    "cloud_id": "the cloud the group belongs to: selects the API path, never sent",
}

# The membership: the module's own server_ids, the servers the group must
# hold, compared as a subset of the membership; and the generated
# servers, the group's exact membership, compared as a set and sent whole.
MEMBER_FIELDS = ["server_ids", "servers"]

# Sent with every PUT, changed or not, as the cluster scope's is: its SDK
# update model fills in visibility=private when it is left out (see
# TestSDKContract), which would silently change the group; the raw body of
# this scope sends the same so that both scopes' PUTs say what the group is.
# The API leaves alone what a PUT does not carry (a missing active counts as
# false on create only), so nothing else the task does not change is sent.
ALWAYS_SENT = ["visibility"]


class CloudAffinityGroupManager(AffinityGroupManager):
    feature = "cloud affinity groups"
    updatable_fields = UPDATABLE_FIELDS
    create_time_fields = CREATE_TIME_FIELDS
    # The pool is the cluster the DRS rule is made on: VMware refuses a group
    # without one ("No pool specified for affinity group"), and Morpheus
    # checks neither that the pool is the cloud's nor that it is a cluster --
    # a wrong one fails at vCenter with a message that does not name it. The
    # type is not required: see AffinityGroupManager.create_also_required.
    create_also_required = ["pool_id"]

    def check_create(self, what: str) -> None:
        """Fail before a create whose pool is not a resource pool of the cloud of type Cluster."""
        pool_id = self.desired.pool_id

        try:
            pool = self.module.sdk.clouds.get_cloud_resource_pools(zone_id=self.groups.parent_id, id=pool_id).resource_pool
        except Exception as err:  # noqa: BLE001 - a 404 names the pool; the rest is re-raised through api_call
            if self.module.is_not_found(err):
                self.module.fail_json(msg="%s: cloud %s has no resource pool %s; nothing was sent" % (what, self.groups.parent_id, pool_id))

            with self.module.api_call("%s: reading resource pool %s" % (what, pool_id)):
                raise

        pool_type = None if pool is None else nullable(pool.type)

        if pool_type != "Cluster":
            self.module.fail_json(
                msg="%s: resource pool %s (%r) is of type %r, not Cluster; a cloud affinity group is a DRS rule of a cluster. Nothing was sent"
                % (what, pool_id, None if pool is None else nullable(pool.name), pool_type)
            )


def main() -> None:
    module = MorpheusModule(
        schema,
        extra_argument_spec={"server_ids": {"type": "list", "elements": "int"}},
        required_one_of=[["id", "name"]],
        # servers owns the whole membership, server_ids only adds to it.
        mutually_exclusive=[["servers", "server_ids"]],
        required_by={"id": ["cloud_id"], "name": ["cloud_id"]},
        supports_check_mode=True,
    )

    manager = CloudAffinityGroupManager(module, CloudAffinityGroups(module, module.params["cloud_id"]))

    module.exit_json(**manager.run())


if __name__ == "__main__":
    main()
