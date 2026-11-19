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
    within the cluster. Names are matched case-insensitively and need not be
    unique within a cluster. If several groups match, the task fails and lists
    their ids. O(cluster_id) is required for every operation.
  - Creating a group requires O(cluster_id) and O(name) - and, on Morpheus
    9.1 or later, at least one server in O(server_ids), as a group there
    cannot be empty (an affinity rule needs either a servers list or a VM
    group and a host group); updating or deleting one needs O(id) or
    O(name) in addition to O(cluster_id). To rename a group select it by
    O(id); selecting it by the old O(name) creates a second group.
  - Arguments that are omitted leave the corresponding attribute unchanged.
  - O(server_ids) lists the compute servers the group must hold. Servers it
    holds beyond those are left in place, so the module never removes a
    member - an instance provisioned into the group stays. Morpheus writes
    a group's membership only as a whole, so taking a member out is left to
    M(hpe.morpheus.cluster_affinity_group_member) with V(state=absent)
    rather than done here. Every server a write carries is read first,
    since Morpheus empties a group's whole membership rather than write a
    list with a server it cannot load; an id that does not exist or that
    the user cannot see fails the task with nothing sent, as does a server
    that reports a host or a cloud not the cluster's, which Morpheus would
    accept and a KEEP_TOGETHER rule would then pin placement to. A server
    the user can see but not fully access passes the read and empties the
    group all the same; the read-back afterwards catches that, and the
    task fails naming it.
  - O(affinity_type) is set when the group is created. A group created
    without it is a C(KEEP_SEPARATE) group, the API's default; set it for a
    C(KEEP_TOGETHER) group. Morpheus ignores a changed type on update, and
    the module does not delete and recreate the group, so a different value
    fails the task with nothing changed; remove the group and create it
    again to change its type.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cluster_affinity_group_gen
options:
  server_ids:
    description:
      - IDs of the compute servers that must belong to the group. These are
        guest virtual machines, not their hypervisor hosts.
      - Servers the group holds beyond these are kept; see the description.
      - Omit this option to leave membership unchanged.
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
  - The option documentation in the C(hpe.morpheus.cluster_affinity_group_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - Affinity groups require Morpheus 8.0.10 or later. On older versions, the
    module fails before making changes. If it cannot read the version, it
    skips this check and lets the API validate the request.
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
    O(resource_permissions), which controls group access, is. On Morpheus 9.0.x the API
    refuses tenant permissions on an affinity group and, once it has been
    sent them, answers every read of that group with an error (MORPH-15806,
    fixed in 9.1.2). Such a group is read from the cluster's listing
    instead, which does not carry its resource permissions; the module
    warns, and sends them only when the task gives them whole - both
    O(resource_permissions.all) and O(resource_permissions.groups) - since
    the current permissions are unavailable for a partial update. A write
    to such a group applies the changes but returns the same error. The
    module reads the group back and reports the changes with a warning.
    It cannot confirm changes to resource permissions because the listing
    does not include them.
  - O(resource_permissions) may cause the same read failure on Morpheus 9.0.x.
    The server code suggests this, but it has not been tested on an appliance.
    Use this option on Morpheus 9.0.x at your own risk.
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

from typing import Dict, List

from ansible_collections.hpe.morpheus.plugins.module_utils.affinity import AffinityGroupManager, ClusterAffinityGroups
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_gen as schema

# -- classification of the generated root options ----------------------------
#
# Every generated root option is in exactly one of these (held against the
# schema by test_every_argument_is_classified), so a regenerated schema with
# a new attribute fails the unit tests until a human decides how it is
# managed. The policy itself is module_utils/affinity.py's, shared with the
# cloud module.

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


class ClusterAffinityGroupManager(AffinityGroupManager):
    feature = "cluster affinity groups"
    updatable_fields = UPDATABLE_FIELDS
    create_time_fields = CREATE_TIME_FIELDS
    # Nothing beyond the schema's CREATE_REQUIRED: the type is not required
    # (see AffinityGroupManager.create_also_required), and a cluster group's
    # pool is assigned by Morpheus.
    create_also_required: List[str] = []


def main() -> None:
    module = MorpheusModule(
        schema,
        extra_argument_spec={"server_ids": {"type": "list", "elements": "int"}},
        required_one_of=[["id", "name"]],
        required_by={"id": ["cluster_id"], "name": ["cluster_id"]},
        supports_check_mode=True,
    )

    manager = ClusterAffinityGroupManager(module, ClusterAffinityGroups(module, module.params["cluster_id"]))

    module.exit_json(**manager.run())


if __name__ == "__main__":
    main()
