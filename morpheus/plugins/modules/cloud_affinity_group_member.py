#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cloud_affinity_group_member
short_description: Manage the members of a Morpheus cloud affinity group
version_added: 0.1.0
description:
  - Add compute servers to a cloud affinity group in HPE Morpheus, or remove
    them. Other members are left unchanged.
  - The group is located by O(affinity_group_id) when given, otherwise by
    O(affinity_group_name) within the cloud (matched case-insensitively;
    several groups of that name fail the task, naming their ids). A group
    that does not exist fails the task with V(state=present); with
    V(state=absent) there is nothing to take out of it.
  - O(server_ids) names the compute servers whose membership the task
    manages. With V(state=present) each of them is in the group afterwards,
    with V(state=absent) none of them is. Other members are left unchanged.
    These can include instances provisioned into the group and servers
    listed by M(hpe.morpheus.cloud_affinity_group) in
    O(hpe.morpheus.cloud_affinity_group#module:server_ids).
  - Morpheus writes a group's membership only as a whole. The module reads
    it, applies the change and writes the whole list back, under a lock on
    the group so that two tasks of one play do not overwrite each other,
    and reads the group again to confirm the change took; a membership
    another process overwrote meanwhile fails the task.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
options:
  cloud_id:
    description:
      - The ID of the cloud the affinity group belongs to.
    type: int
    required: true
  affinity_group_id:
    description:
      - The ID of the affinity group.
      - One of O(affinity_group_id) and O(affinity_group_name) is required.
    type: int
  affinity_group_name:
    description:
      - The name of the affinity group, looked up within the cloud.
    type: str
  server_ids:
    description:
      - IDs of the compute servers whose membership the task manages. These
        are guest virtual machines, not their hypervisor hosts.
    type: list
    elements: int
    required: true
  state:
    description:
      - V(present) adds every server in O(server_ids) to the group.
        V(absent) removes each of them.
    type: str
    choices:
      - present
      - absent
    default: present
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - The RETURN block is the affinity group's, generated from the Morpheus
    OpenAPI specification; the module returns the group as it is after the
    task.
  - Affinity groups require Morpheus 8.0.10 or later. On older versions, the
    module fails before making changes. If it cannot read the version, it
    skips this check and lets the API validate the request.
  - Morpheus 9.1 refuses to leave an affinity group with no servers. On
    Morpheus 9.1 or later a V(state=absent) task that would take out the
    group's last members therefore fails before anything is sent, in check
    mode too, naming the members and the appliance version, so that a later
    task cannot take the removal as done. Add another member first, or
    remove the group with M(hpe.morpheus.cloud_affinity_group), which takes
    its membership with it. On older versions, or when the module cannot
    read the version, the removal is sent and the API's answer stands.
  - Do not manage the members of a group whose
    O(hpe.morpheus.cloud_affinity_group#module:servers) is set;
    that option owns the whole membership, and each would undo the other.
  - A VMware DRS rule needs two virtual machines; a group left with one
    member records a rule vCenter rejects.
  - A group that cloud sync discovered (RV(cloud_affinity_group.source) is
    C(sync)) is a DRS rule the cloud owns; the module does not change its
    members.
'''

EXAMPLES = r'''
- name: Add a database virtual machine to the db tier's affinity group
  hpe.morpheus.cloud_affinity_group_member:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cloud_id: 2
    affinity_group_name: db-tier
    server_ids:
      - 572255

- name: Remove two virtual machines from an affinity group by id
  hpe.morpheus.cloud_affinity_group_member:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cloud_id: 2
    affinity_group_id: 6045
    server_ids:
      - 572255
      - 572256
    state: absent
'''

# The affinity group's RETURN, generated from the Morpheus OpenAPI
# specification; identical to schemas.cloud_affinity_group_member.RETURN_DOC,
# which is schemas.cloud_affinity_group_gen.RETURN_DOC (a unit test keeps
# them in step). ansible-doc only reads string literals, so it cannot be
# referenced from the schema.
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
          The compute servers in the affinity group, as the API reports them after the task.
          Read-only here: this module adds and removes members one server at a time with
          server_ids. To own the whole membership instead, set the servers option of
          hpe.morpheus.cloud_affinity_group (never both on one group).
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

from ansible_collections.hpe.morpheus.plugins.module_utils.affinity import AffinityGroupMemberManager, CloudAffinityGroups
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_affinity_group_member as schema


class CloudAffinityGroupMemberManager(AffinityGroupMemberManager):
    feature = "cloud affinity groups"


def main() -> None:
    module = MorpheusModule(schema, supports_check_mode=True)
    manager = CloudAffinityGroupMemberManager(module, CloudAffinityGroups(module, module.params["cloud_id"]))

    module.exit_json(**manager.run())


if __name__ == "__main__":
    main()
