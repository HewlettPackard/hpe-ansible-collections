#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: compute_server_info
short_description: Look up a Morpheus compute server
version_added: 0.1.0
description:
  - Look up one compute server (a host or a virtual machine) in HPE Morpheus
    by O(id) or by O(name) and return it.
  - Exactly one of O(id) or O(name) must be given. Compute server names are
    matched case-insensitively, as the API matches them.
  - Compute server names are not unique - a virtual machine's server carries
    its instance's name, and the same name may recur across clouds. When
    several compute servers match, the task fails listing their C(ids);
    select one by O(id).
  - The task fails when no compute server matches.
  - This module makes no changes and always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.compute_server_info_gen
attributes:
  check_mode:
    description: Runs the lookup in check mode without modifying the appliance.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.compute_server_info_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - The lookup needs the Hosts permission (C(admin-servers)).
  - See the collection README for shared lookup behaviour and examples.
  - The server is returned as the API reports it, except that an empty string
    is reported as null. RV(compute_server.parent_host_id) and
    RV(compute_server.parent_host_name) are null for a host, which has no
    parent.
  - A name lookup reads up to 100 matches. If there are more, the task fails.
    Select the server by O(id) instead.
'''

EXAMPLES = r'''
- name: Look up a compute server by name
  hpe.morpheus.compute_server_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: hvm-host-01
  register: server

- name: Look up a compute server by id
  hpe.morpheus.compute_server_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42

- name: Tolerate a missing server
  hpe.morpheus.compute_server_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: maybe-there
  register: maybe
  failed_when: false
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.compute_server_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
compute_server:
  description:
    - The compute_server object.
  returned: success
  type: dict
  contains:
    agent_installed:
      description:
        - Whether the Morpheus agent is installed on this compute server.
      returned: success
      type: bool
    cloud_id:
      description:
        - The ID of the cloud this compute server belongs to.
      returned: success
      type: int
    cloud_name:
      description:
        - The name of the cloud this compute server belongs to.
      returned: success
      type: str
    compute_server_type_code:
      description:
        - The code of the compute server type.
      returned: success
      type: str
    compute_server_type_id:
      description:
        - The ID of the compute server type.
      returned: success
      type: int
    compute_server_type_managed:
      description:
        - Whether the compute server type is managed.
      returned: success
      type: bool
    compute_server_type_name:
      description:
        - The name of the compute server type.
      returned: success
      type: str
    description:
      description:
        - The description of the compute server.
      returned: success
      type: str
    external_id:
      description:
        - The external ID of the compute server.
      returned: success
      type: str
    external_ip:
      description:
        - The external IP address of the compute server.
      returned: success
      type: str
    group_id:
      description:
        - The ID of the group this compute server belongs to.
      returned: success
      type: int
    guest_agent_status:
      description:
        - No description available.
      returned: success
      type: str
    hostname:
      description:
        - The hostname of the compute server.
      returned: success
      type: str
    id:
      description:
        - The ID of the compute server. Conflicts with name.
      returned: success
      type: int
    instance_id:
      description:
        - The ID of the instance associated with this compute server, if any.
      returned: success
      type: int
    internal_id:
      description:
        - The internal ID of the compute server.
      returned: success
      type: str
    internal_ip:
      description:
        - The internal IP address of the compute server.
      returned: success
      type: str
    labels:
      description:
        - The labels associated with the compute server.
      returned: success
      type: list
      elements: str
    max_memory:
      description:
        - The maximum memory allocated to the compute server in bytes.
      returned: success
      type: int
    max_storage:
      description:
        - The maximum storage allocated to the compute server in bytes.
      returned: success
      type: int
    name:
      description:
        - The name of the compute server. Conflicts with id. Must not be empty.
      returned: success
      type: str
    parent_host_id:
      description:
        - >-
          The ID of the hypervisor host this compute server runs on, or null for a host itself. In
          Morpheus a host is a compute server record too, so this is the parent compute server,
          exposed as "host" for clarity.
      returned: success
      type: int
    parent_host_name:
      description:
        - >-
          The name of the hypervisor host this compute server runs on, or null for a host itself.
          Reflects placement at the time of read: it changes when the guest is migrated, once
          Morpheus has picked the move up in its next inventory sync.
      returned: success
      type: str
    plan_code:
      description:
        - The code of the service plan.
      returned: success
      type: str
    plan_id:
      description:
        - The ID of the service plan.
      returned: success
      type: int
    plan_name:
      description:
        - The name of the service plan.
      returned: success
      type: str
    platform:
      description:
        - The platform of the compute server (e.g. linux, windows).
      returned: success
      type: str
    power_state:
      description:
        - The power state of the compute server (e.g. on, off).
      returned: success
      type: str
    status:
      description:
        - The status of the compute server (e.g. provisioned, running).
      returned: success
      type: str
    uuid:
      description:
        - The UUID of the compute server.
      returned: success
      type: str
    visibility:
      description:
        - The visibility of the compute server (public or private).
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import compute_server_info_gen as schema

if TYPE_CHECKING:
    from openapi import models as sdk_models
    from openapi.hosts import Hosts

ComputeServerModel = schema.ComputeServerModel

# GET /api/servers/{id} (getHost) is sent through request_json(): the Python
# SDK has no getHost, because its id path parameter (server-id-path.yaml) is
# a oneOf of an int64 and a uuid, which the Speakeasy Python generation
# skipped. Once the spec/SDK carries the operation, call it instead.
SERVER_PATH = "/api/servers/%d"


def nullable_str(value: Any) -> Optional[str]:
    """Map the empty string to None: both mean "no value"."""
    return None if value in (None, "") else value


def nested(server: Dict[str, Any], key: str) -> Dict[str, Any]:
    """A nested reference object of the server, or {} when absent or null."""
    value = server.get(key)

    return value if isinstance(value, dict) else {}


def compute_server_from_api(server: Dict[str, Any]) -> ComputeServerModel:
    """Map the server JSON of GET /api/servers/{id} (camelCase keys) to the generated model.

    Mirrors the provider's serverAsState: cloud_id/group_id from zoneId/siteId,
    the type, plan, parent server and instance from their nested objects.
    """
    zone = nested(server, "zone")
    server_type = nested(server, "computeServerType")
    plan = nested(server, "plan")
    parent = nested(server, "parentServer")
    instance = nested(server, "instance")

    return ComputeServerModel(
        id=server.get("id"),
        name=server.get("name"),
        description=nullable_str(server.get("description")),
        hostname=nullable_str(server.get("hostname")),
        external_id=nullable_str(server.get("externalId")),
        external_ip=nullable_str(server.get("externalIp")),
        internal_id=nullable_str(server.get("internalId")),
        internal_ip=nullable_str(server.get("internalIp")),
        platform=nullable_str(server.get("platform")),
        power_state=nullable_str(server.get("powerState")),
        status=nullable_str(server.get("status")),
        uuid=nullable_str(server.get("uuid")),
        visibility=nullable_str(server.get("visibility")),
        agent_installed=server.get("agentInstalled"),
        guest_agent_status=nullable_str(server.get("guestAgentStatus")),
        max_memory=server.get("maxMemory"),
        max_storage=server.get("maxStorage"),
        cloud_id=server.get("zoneId"),
        cloud_name=nullable_str(zone.get("name")),
        group_id=server.get("siteId"),
        compute_server_type_id=server_type.get("id"),
        compute_server_type_code=nullable_str(server_type.get("code")),
        compute_server_type_name=nullable_str(server_type.get("name")),
        compute_server_type_managed=server_type.get("managed"),
        plan_id=plan.get("id"),
        plan_code=nullable_str(plan.get("code")),
        plan_name=nullable_str(plan.get("name")),
        parent_host_id=parent.get("id"),
        parent_host_name=nullable_str(parent.get("name")),
        instance_id=instance.get("id"),
        # No labels is an empty list, as every lookup reports it.
        labels=sorted(server.get("labels") or []),
    )


def lookup(module: MorpheusModule) -> Dict[str, Any]:
    hosts: Hosts = module.sdk.hosts

    def get(server_id: int) -> Optional[Dict[str, Any]]:
        # A 404 raises the SDKError module.is_not_found() recognises, so
        # find_one/read fail with "no compute server found with id N".
        body = module.request_json("GET", SERVER_PATH % server_id)

        server = body.get("server") if isinstance(body, dict) else None

        return server if isinstance(server, dict) else None

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListHostsServer], Optional[int]]:
        # stats=false: the listing otherwise computes usage stats for every
        # server it returns, which only the id and name are read from here.
        response = hosts.list_hosts(name=name, max=page, stats="false")
        meta = unset_to_none(response.meta)

        return response.servers or [], unset_to_none(meta.total) if meta is not None else None

    # /api/servers lists hosts and virtual machines alike, and its name filter
    # is case-insensitive. Server names are not unique (a VM's server carries
    # its instance's name; names recur across clouds), so same-name
    # collisions are real and fail with the candidates' ids.
    return find_one(
        module,
        "compute server",
        "compute servers",
        module.params.get("id"),
        module.params.get("name"),
        get=get,
        search=search,
        id_of=lambda entry: unset_to_none(entry.id),
        name_of=lambda entry: unset_to_none(entry.name),
    )


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    server = compute_server_from_api(lookup(module))

    module.exit_json(changed=False, compute_server=server.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
