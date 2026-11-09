#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cluster_info
short_description: Look up a Morpheus cluster
version_added: 0.1.0
description:
  - Look up one cluster in HPE Morpheus by O(id) or by O(name) and return it.
  - Exactly one of O(id) or O(name) must be given.
  - Cluster names are matched case-insensitively, as the API filters them and
    as the Terraform provider's C(hpe_morpheus_cluster) data source matches
    them; the C(hpe.morpheus.cluster) module selects a cluster by name the
    same way.
  - The task fails when no cluster matches, or when more than one cluster
    matches the name (the failure lists their C(ids); select one by O(id)).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cluster_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.cluster_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
  - The cluster is returned as the API reports it. RV(cluster.config) keeps the
    API's camelCase keys and raw values; its contents depend on the cluster
    type (an HVM cluster reports C(cpuArch), C(cpuModel),
    C(dynamicPlacementMode) and C(powerPolicy), for example).
    RV(cluster.integrations), RV(cluster.tenants) and the C(groups) and
    C(plans) of RV(cluster.permissions.resource_permissions) are returned as
    the API lists them (the C(hpe_morpheus_cluster) data source reports only
    their count). RV(cluster.servers) is sorted by id.
  - Cluster names are matched by the API's own name filter, an equality
    test under the database's case-insensitive collation; the lookup then
    compares case-insensitively too, so the two never disagree.
  - RV(cluster.worker_stats.used_cpu) is passed through as the API sends it,
    which can be a fraction (C(0.0)) although the specification types it as
    an integer; the cluster is read as plain JSON for that reason.
  - The API does not reveal the cluster's service credentials;
    RV(cluster.service_password), RV(cluster.service_token) and their
    C(*_hash) companions come back empty (C(null)).
'''

EXAMPLES = r'''
- name: Look up a cluster by name
  hpe.morpheus.cluster_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: hvm-prod
  register: cls

- name: Look up a cluster by id
  hpe.morpheus.cluster_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 1

- name: Show the cluster's resource pool
  ansible.builtin.debug:
    msg: "pool-{{ cls.cluster.permissions.resource_pool.id }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.cluster_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
cluster:
  description:
    - The cluster object.
  returned: success
  type: dict
  contains:
    auto_recover_power_state:
      description:
        - Automatically Power on VMs
      returned: success
      type: bool
    category:
      description:
        - No description available.
      returned: success
      type: str
    cloud:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        cloud_type:
          description:
            - No description available.
          returned: success
          type: dict
          contains:
            id:
              description:
                - No description available.
              returned: success
              type: int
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
    config:
      description:
        - No description available.
      returned: success
      type: raw
    containers_count:
      description:
        - No description available.
      returned: success
      type: int
    created_by:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        id:
          description:
            - No description available.
          returned: success
          type: int
        username:
          description:
            - No description available.
          returned: success
          type: str
    datacenter_id:
      description:
        - No description available.
      returned: success
      type: str
    date_created:
      description:
        - No description available.
      returned: success
      type: str
    deployments_count:
      description:
        - No description available.
      returned: success
      type: int
    description:
      description:
        - No description available.
      returned: success
      type: str
    enable_internal_dns:
      description:
        - No description available.
      returned: success
      type: bool
    enabled:
      description:
        - No description available.
      returned: success
      type: bool
    external_id:
      description:
        - No description available.
      returned: success
      type: str
    group:
      description:
        - No description available.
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
        - The ID of the cluster
      returned: success
      type: int
    integrations:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
    internal_id:
      description:
        - No description available.
      returned: success
      type: str
    inventory_level:
      description:
        - No description available.
      returned: success
      type: str
    jobs_count:
      description:
        - No description available.
      returned: success
      type: int
    labels:
      description:
        - No description available.
      returned: success
      type: list
      elements: str
    last_sync:
      description:
        - No description available.
      returned: success
      type: str
    last_sync_duration:
      description:
        - No description available.
      returned: success
      type: int
    last_updated:
      description:
        - No description available.
      returned: success
      type: str
    layout:
      description:
        - No description available.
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
        provision_type_code:
          description:
            - No description available.
          returned: success
          type: str
    location:
      description:
        - No description available.
      returned: success
      type: str
    managed:
      description:
        - No description available.
      returned: success
      type: bool
    name:
      description:
        - The name of the cluster. Must not be empty.
      returned: success
      type: str
    namespaces_count:
      description:
        - No description available.
      returned: success
      type: int
    next_run_date:
      description:
        - No description available.
      returned: success
      type: str
    owner:
      description:
        - No description available.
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
    permissions:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        resource_permissions:
          description:
            - No description available.
          returned: success
          type: dict
          contains:
            all:
              description:
                - No description available.
              returned: success
              type: bool
            all_plans:
              description:
                - No description available.
              returned: success
              type: bool
            can_manage:
              description:
                - No description available.
              returned: success
              type: bool
            default_store:
              description:
                - No description available.
              returned: success
              type: bool
            default_target:
              description:
                - No description available.
              returned: success
              type: bool
            groups:
              description:
                - No description available.
              returned: success
              type: list
              elements: dict
            plans:
              description:
                - No description available.
              returned: success
              type: list
              elements: dict
            tenant:
              description:
                - No description available.
              returned: success
              type: dict
              contains:
                id:
                  description:
                    - No description available.
                  returned: success
                  type: int
        resource_pool:
          description:
            - >-
              The resource pool Morpheus created for this cluster. This is the pool to provision
              into when targeting the cluster: pass its `id` as `config_hvm.resource_pool_id`
              (`"pool-<id>"`) on `hpe_morpheus_instance`. The pool is attached to the cluster rather
              than to the cloud, so the cloud's resource-pool listing does not include it and
              `hpe_morpheus_resource_pool` cannot find it by name.
          returned: success
          type: dict
          contains:
            id:
              description:
                - >-
                  The id of the cluster's resource pool. Use `"pool-<id>"` as the instance
                  `resource_pool_id`.
              returned: success
              type: int
            name:
              description:
                - The name of the cluster's resource pool. Usually the cluster name.
              returned: success
              type: str
            visibility:
              description:
                - The visibility of the cluster's resource pool, `public` or `private`.
              returned: success
              type: str
    pods_count:
      description:
        - No description available.
      returned: success
      type: int
    provision_complete:
      description:
        - Changes from false to true once provisioning is finished.
      returned: success
      type: bool
    search_domains:
      description:
        - No description available.
      returned: success
      type: str
    servers:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        compute_server_type:
          description:
            - No description available.
          returned: success
          type: dict
          contains:
            code:
              description:
                - No description available.
              returned: success
              type: str
            id:
              description:
                - No description available.
              returned: success
              type: int
            node_type:
              description:
                - No description available.
              returned: success
              type: str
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
        type_set:
          description:
            - No description available.
          returned: success
          type: dict
          contains:
            code:
              description:
                - No description available.
              returned: success
              type: str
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
    service_access:
      description:
        - No description available.
      returned: success
      type: str
    service_access_hash:
      description:
        - No description available.
      returned: success
      type: str
    service_cert:
      description:
        - No description available.
      returned: success
      type: str
    service_cert_hash:
      description:
        - No description available.
      returned: success
      type: str
    service_entry:
      description:
        - No description available.
      returned: success
      type: str
    service_host:
      description:
        - No description available.
      returned: success
      type: str
    service_hostname:
      description:
        - No description available.
      returned: success
      type: str
    service_password:
      description:
        - No description available.
      returned: success
      type: str
    service_password_hash:
      description:
        - No description available.
      returned: success
      type: str
    service_path:
      description:
        - No description available.
      returned: success
      type: str
    service_port:
      description:
        - No description available.
      returned: success
      type: int
    service_token:
      description:
        - No description available.
      returned: success
      type: str
    service_token_hash:
      description:
        - No description available.
      returned: success
      type: str
    service_url:
      description:
        - No description available.
      returned: success
      type: str
    service_username:
      description:
        - No description available.
      returned: success
      type: str
    service_version:
      description:
        - No description available.
      returned: success
      type: str
    services_count:
      description:
        - No description available.
      returned: success
      type: int
    status:
      description:
        - No description available.
      returned: success
      type: str
    status_date:
      description:
        - No description available.
      returned: success
      type: str
    status_message:
      description:
        - No description available.
      returned: success
      type: str
    tenants:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
    type:
      description:
        - No description available.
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
    use_agent:
      description:
        - Use the Agent to relay communications for the Kubernetes API instead of direct.
      returned: success
      type: str
    user_group:
      description:
        - No description available.
      returned: success
      type: str
    uuid:
      description:
        - No description available.
      returned: success
      type: str
    visibility:
      description:
        - No description available.
      returned: success
      type: str
    volumes_count:
      description:
        - No description available.
      returned: success
      type: int
    worker_stats:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        cpu_usage:
          description:
            - No description available.
          returned: success
          type: float
        cpu_usage_avg:
          description:
            - No description available.
          returned: success
          type: float
        cpu_usage_peak:
          description:
            - No description available.
          returned: success
          type: float
        max_memory:
          description:
            - No description available.
          returned: success
          type: int
        max_storage:
          description:
            - No description available.
          returned: success
          type: int
        used_cpu:
          description:
            - No description available.
          returned: success
          type: int
        used_memory:
          description:
            - No description available.
          returned: success
          type: int
        used_storage:
          description:
            - No description available.
          returned: success
          type: int
    workers_count:
      description:
        - No description available.
      returned: success
      type: int
'''

from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple, cast

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_info_gen as schema

if TYPE_CHECKING:
    from openapi import models as sdk_models
    from openapi.clusters import Clusters

ClusterModel = schema.ClusterModel

CLUSTER_PATH = "/api/clusters/%d"

# The cluster is read as JSON (request_json) rather than through
# clusters.get_cluster: the specification types workerStats.usedCpu as an
# integer while the API sends a number (0.0 on an idle cluster, a fraction
# on a busy one), and the generated model rejects a fraction outright, so a
# typed read would fail on exactly the clusters worth looking at. (The
# config map, which the generated model used to drop, is kept since the
# specification declared it free-form.) A TestSDKContract unit test pins the
# rejection; once the specification types usedCpu as a number, read through
# get_cluster again. Every attribute is mapped from that one JSON body, so
# the module reads a single source.

Raw = Dict[str, Any]


def _obj(value: Any) -> Optional[Raw]:
    """A JSON object, or None when the API sent null (or anything else)."""
    return cast(Raw, value) if isinstance(value, dict) else None


def _dicts(value: Any) -> Optional[List[Raw]]:
    """A JSON array of objects as the API sent it, or None when absent."""
    if not isinstance(value, list):
        return None

    return [cast(Raw, item) for item in cast(List[Any], value) if isinstance(item, dict)]


def _cloud(zone: Optional[Raw]) -> Optional[Raw]:
    if zone is None:
        return None

    zone_type = _obj(zone.get("zoneType"))

    return {
        "id": zone.get("id"),
        "name": zone.get("name"),
        "cloud_type": None if zone_type is None else {"id": zone_type.get("id")},
    }


def _permissions(permissions: Optional[Raw]) -> Optional[Raw]:
    if permissions is None:
        return None

    resource_permissions = _obj(permissions.get("resourcePermissions"))
    resource_pool = _obj(permissions.get("resourcePool"))
    rp: Optional[Raw] = None

    if resource_permissions is not None:
        account = _obj(resource_permissions.get("account"))
        rp = {
            "all": resource_permissions.get("all"),
            "all_plans": resource_permissions.get("allPlans"),
            "can_manage": resource_permissions.get("canManage"),
            "default_store": resource_permissions.get("defaultStore"),
            "default_target": resource_permissions.get("defaultTarget"),
            "groups": _dicts(resource_permissions.get("sites")),
            "plans": _dicts(resource_permissions.get("plans")),
            "tenant": None if account is None else {"id": account.get("id")},
        }

    pool: Optional[Raw] = None

    if resource_pool is not None:
        pool = {"id": resource_pool.get("id"), "name": resource_pool.get("name"), "visibility": resource_pool.get("visibility")}

    return {"resource_permissions": rp, "resource_pool": pool}


def _server(server: Raw) -> Raw:
    server_type = _obj(server.get("computeServerType"))
    type_set = _obj(server.get("typeSet"))

    return {
        "id": server.get("id"),
        "name": server.get("name"),
        "compute_server_type": None
        if server_type is None
        else {"id": server_type.get("id"), "code": server_type.get("code"), "node_type": server_type.get("nodeType")},
        "type_set": None if type_set is None else {"id": type_set.get("id"), "code": type_set.get("code"), "name": type_set.get("name")},
    }


def _pair(value: Any, *keys: str) -> Optional[Raw]:
    obj = _obj(value)

    return None if obj is None else {key: obj.get(key) for key in keys}


def _worker_stats(stats: Optional[Raw]) -> Optional[Raw]:
    if stats is None:
        return None

    return {
        "cpu_usage": stats.get("cpuUsage"),
        "cpu_usage_avg": stats.get("cpuUsageAvg"),
        "cpu_usage_peak": stats.get("cpuUsagePeak"),
        "max_memory": stats.get("maxMemory"),
        "max_storage": stats.get("maxStorage"),
        "used_cpu": stats.get("usedCpu"),
        "used_memory": stats.get("usedMemory"),
        "used_storage": stats.get("usedStorage"),
    }


# Attributes copied as they are: module attribute -> API key.
SCALARS: Dict[str, str] = {
    "auto_recover_power_state": "autoRecoverPowerState",
    "category": "category",
    "containers_count": "containersCount",
    "datacenter_id": "datacenterId",
    "date_created": "dateCreated",
    "deployments_count": "deploymentsCount",
    "description": "description",
    "enable_internal_dns": "enableInternalDns",
    "enabled": "enabled",
    "external_id": "externalId",
    "id": "id",
    "internal_id": "internalId",
    "inventory_level": "inventoryLevel",
    "jobs_count": "jobsCount",
    "last_sync": "lastSync",
    "last_sync_duration": "lastSyncDuration",
    "last_updated": "lastUpdated",
    "location": "location",
    "managed": "managed",
    "name": "name",
    "namespaces_count": "namespacesCount",
    "next_run_date": "nextRunDate",
    "pods_count": "podsCount",
    "provision_complete": "provisionComplete",
    "search_domains": "searchDomains",
    "service_access": "serviceAccess",
    "service_access_hash": "serviceAccessHash",
    "service_cert": "serviceCert",
    "service_cert_hash": "serviceCertHash",
    "service_entry": "serviceEntry",
    "service_host": "serviceHost",
    "service_hostname": "serviceHostname",
    "service_password": "servicePassword",
    "service_password_hash": "servicePasswordHash",
    "service_path": "servicePath",
    "service_port": "servicePort",
    "service_token": "serviceToken",
    "service_token_hash": "serviceTokenHash",
    "service_url": "serviceUrl",
    "service_username": "serviceUsername",
    "service_version": "serviceVersion",
    "services_count": "servicesCount",
    "status": "status",
    "status_date": "statusDate",
    "status_message": "statusMessage",
    "use_agent": "useAgent",
    "user_group": "userGroup",
    "uuid": "uuid",
    "visibility": "visibility",
    "volumes_count": "volumesCount",
    "workers_count": "workersCount",
}


def cluster_from_api(cluster: Raw) -> ClusterModel:
    """Map the cluster as GET /api/clusters/{id} returns it to the generated ClusterModel.

    Shaped as the provider's populateClusterData does: the zone becomes
    ``cloud`` (with ``cloud_type``), the site ``group``, the accounts
    ``tenants``.
    """
    data: Raw = {name: cluster.get(key) for name, key in SCALARS.items()}
    servers = _dicts(cluster.get("servers"))
    labels = cluster.get("labels")

    data.update(
        cloud=_cloud(_obj(cluster.get("zone"))),
        config=_obj(cluster.get("config")),
        created_by=_pair(cluster.get("createdBy"), "id", "username"),
        group=_pair(cluster.get("site"), "id", "name"),
        integrations=_dicts(cluster.get("integrations")),
        labels=sorted(cast(List[str], labels)) if isinstance(labels, list) else None,
        layout=_pair(cluster.get("layout"), "id", "name", "provisionTypeCode"),
        owner=_pair(cluster.get("owner"), "id", "name"),
        permissions=_permissions(_obj(cluster.get("permissions"))),
        # Sorted by id: the API renders the servers from an unordered relation,
        # and the provider's data source stores them as a set.
        servers=None if servers is None else sorted((_server(server) for server in servers), key=lambda server: server["id"] or 0),
        tenants=_dicts(cluster.get("accounts")),
        type=_pair(cluster.get("type"), "id", "name"),
        worker_stats=_worker_stats(_obj(cluster.get("workerStats"))),
    )

    layout = data["layout"]

    if layout is not None:
        layout["provision_type_code"] = layout.pop("provisionTypeCode")

    return ClusterModel.from_dict(data)


def lookup(module: MorpheusModule) -> Raw:
    clusters: Clusters = module.sdk.clusters

    def get(cluster_id: int) -> Optional[Raw]:
        body = module.request_json("GET", CLUSTER_PATH % cluster_id)

        return _obj(body.get("cluster")) if isinstance(body, dict) else None

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListClustersCluster], Optional[int]]:
        response = clusters.list_clusters(name=name, max=page)
        meta = unset_to_none(response.meta)

        return unset_to_none(response.clusters) or [], unset_to_none(meta.total) if meta is not None else None

    return find_one(
        module,
        "cluster",
        "clusters",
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

    cluster = cluster_from_api(lookup(module))

    module.exit_json(changed=False, cluster=cluster.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
