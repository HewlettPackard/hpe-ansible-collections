#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cluster
short_description: Manage Morpheus clusters
version_added: 0.1.0
description:
  - Create, update or delete a cluster in HPE Morpheus. Use O(config_hvm) for
    an HVM cluster. For any cluster type, use the free-form O(config) with
    O(cluster_type_code).
  - An existing cluster is located by O(id) when given, otherwise by O(name).
    Names must match exactly, ignoring case. If several clusters match, the task
    fails and lists their ids.
  - Creating a cluster requires O(name), O(cloud_id), O(group_id), O(layout_id),
    O(server) and a configuration - O(config_hvm) (cluster type C(mvm-cluster))
    or the free-form O(config) with O(cluster_type_code).
  - The module waits until Morpheus reports status C(ok) and a host for each
    entry in O(server.ssh_hosts). If provisioning fails, it deletes the new
    cluster and fails the task so that the next run can start again. The error
    includes failed steps from the cluster's history, which deletion removes.
    While waiting, the module retries reads with no response or an HTTP 429 or
    5xx response. Other API failures also cause it to delete the new cluster
    and fail. If O(wait_timeout) expires while provisioning continues, the
    task fails but leaves the cluster to finish. The next run waits for it again.
  - Morpheus does not add a host whose IP address another server in the
    cluster's cloud already has - a virtual machine it manages in that cloud,
    for example. It reports the cluster provisioned without it, which the module
    treats as a failed create.
  - An existing cluster Morpheus is still provisioning - one an interrupted run
    left behind, or one an earlier run stopped waiting for at O(wait_timeout) -
    is waited for in the same way. When its provisioning fails, or it ends
    without a host for each of O(server.ssh_hosts), the task fails and the
    cluster is left as it is.
  - A cluster of the task's O(name) that Morpheus is removing is waited for
    until it is gone, within O(wait_timeout), and then created as the task
    describes. A task that selects it by O(id), or gives neither O(config_hvm)
    nor O(config), fails at once instead.
  - For an existing cluster only the arguments the task gives are compared, and
    only the sub-options a given O(config_hvm) sets and the keys a given
    O(config) sets. When they all match, the task reports no change; otherwise
    what differs is updated in place. Morpheus updates O(name),
    O(description), O(labels), the keys of O(config) and these sub-options of
    O(config_hvm) - O(config_hvm.cpu_arch), O(config_hvm.cpu_model),
    O(config_hvm.power_policy), O(config_hvm.dynamic_placement),
    O(config_hvm.vcpu_placement_mode) (not Morpheus 9.0.1, see the notes) and
    the HVM 2.0 network settings
    O(config_hvm.dns1), O(config_hvm.dns2), O(config_hvm.dns3),
    O(config_hvm.search_domain), O(config_hvm.ntp1), O(config_hvm.ntp2),
    O(config_hvm.proxy) and O(config_hvm.no_proxy). Set O(description), a
    O(config_hvm) text sub-option or O(labels) to V(null) to clear it; an
    empty string clears a text too, and an empty list the labels.
  - O(cloud_id), O(group_id), O(layout_id), the cluster type and the
    O(config_hvm) sub-options O(config_hvm.compute_vlans),
    O(config_hvm.virt_switch_name), O(config_hvm.compute_interface_name),
    O(config_hvm.storage_interface_name) and
    O(config_hvm.overlay_interface_name) apply only when Morpheus provisions the
    cluster. When they differ from the existing cluster the module fails before
    changing anything, rather than deleting and recreating the cluster. The
    same keys in an HVM cluster's O(config) (C(computeVlans), C(virtSwitchName),
    C(computeInterfaceName), C(storageInterfaceName) and
    C(overlayInterfaceName)) are refused the same way.
  - O(server), O(workflow_id) and O(config_hvm.create_user) are applied when the
    cluster is created and never compared afterwards, because Morpheus does not
    report them; so is the C(createUser) key of O(config). In particular the
    hosts of a cluster are fixed when it is created (O(server.ssh_hosts)); the
    module never adds or removes hosts.
  - With O(state=absent) the module forcibly deletes the cluster, even if it is
    still provisioning, and waits until Morpheus has removed it. A cluster that is
    not found is reported unchanged, and one Morpheus is already removing is
    waited for.
author:
  - Hewlett Packard Enterprise (@HPE)
options:
  update_secrets:
    description:
      - V(on_create) sends the O(config) values Morpheus masks (text under keys
        containing C(password), C(pwd) or C(kubeToken), at any depth) when the
        cluster is created and, for an existing cluster, only to set one that
        has no value, to clear one, or with a change elsewhere in the same key
        of O(config), which is sent whole.
      - V(always) also sends supplied secrets on every run for an existing
        cluster. Sending a secret always reports a change because the API cannot
        confirm its current value.
      - It does not apply to O(server.ssh_password), which Morpheus cannot
        change once the cluster is created.
    type: str
    choices: [on_create, always]
    default: on_create
  wait_timeout:
    description:
      - Seconds to wait for a new cluster to finish provisioning or for a
        deleted cluster to disappear. Must be at least 1.
      - Deleting a cluster after provisioning fails has a separate timeout
        of the same length.
      - If a new cluster is still provisioning when the timeout expires, it is
        left to finish. Run the task again to keep waiting for it.
      - The default is 45 minutes.
    type: int
    default: 2700
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cluster_gen
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.cluster_gen) fragment and the
    RETURN block are generated from the Terraform provider's schema. Where an
    option "cannot be changed after the object is created", this module fails
    instead of deleting and recreating the cluster.
  - The HVM 2.0 network settings of O(config_hvm) (O(config_hvm.virt_switch_name),
    O(config_hvm.dns1), O(config_hvm.dns2), O(config_hvm.dns3),
    O(config_hvm.search_domain), O(config_hvm.ntp1), O(config_hvm.ntp2),
    O(config_hvm.proxy) and O(config_hvm.no_proxy)) take effect only with a
    cluster layout whose C(clusterVersion) is 2.0 or greater; Morpheus silently
    drops them for an older layout. The module rejects them before making
    changes, including the same keys in an HVM cluster's O(config). If the
    layout's version cannot be determined, the module sends the settings.
  - Morpheus applies a change to an existing cluster's HVM 2.0 network settings
    to its hosts through its daily node-settings sync. The hosts receive the
    changes within a day of the task. Clearing a setting does not undo the
    changes on the hosts.
  - O(server.ssh_password) is sent only when the cluster is created. Morpheus
    cannot change it afterwards, so a different value on a later run is not a
    change. It is never logged or returned, and RV(cluster.write_only_revision)
    is set only on the run that sent it.
  - Morpheus masks a set value under a key containing C(password), C(pwd) or
    C(kubeToken), at any depth of O(config), so it is not compared (see
    O(update_secrets)), while clearing one (an empty string or null) is a
    change. The result leaves such values out, and the digests Morpheus
    reports beside them (C(<key>Hash)); the diff shows one the task sends as
    C(<unknown>) before, when it is set, and C(<updated>) after.
  - An update merges the maps under the C(customOptions) and
    C(templateParameter) keys of O(config) key by key, as it merges O(config)
    itself, so only the keys the task gives in them are compared. Morpheus
    never reports a key starting with C(_), at any depth, nor the keys it keeps
    for itself (such as C(kubeToken) and C(joinCommand)), so such a key is sent
    again on every run - as is C(useAgent) false, which an update stores as
    null.
  - The result reports O(server), O(workflow_id) and O(config_hvm.create_user)
    as the task gave them, and RV(cluster.config) when the task gives O(config)
    or the cluster is not an HVM cluster (an HVM cluster's configuration is
    RV(cluster.config_hvm)). A sub-option of O(config_hvm) or a key of O(config)
    that Morpheus does not report cannot be compared - an updatable one is
    sent, a provision-time one is not checked. When Morpheus accepts an update
    but does not report the new value back, the module warns.
  - O(config_hvm.vcpu_placement_mode) and the C(vcpuPlacementMode) key of
    O(config) set the cluster's C(cpuPlacementMode), the "vCPU Placement"
    setting in HVM cluster layouts. On update, the module compares against
    C(cpuPlacementMode) when Morpheus reports it. It updates both that field
    and the C(vcpuPlacementMode) configuration key. Morpheus stores the
    configuration key but does not apply it.
    RV(cluster.config_hvm.vcpu_placement_mode) reports
    C(cpuPlacementMode).
  - Morpheus 9.0.1 neither reports nor updates C(cpuPlacementMode), so there
    the vCPU placement is set only when a cluster is created and is not
    checked afterwards. Should Morpheus refuse to update it, the module fails,
    naming the cluster's placement, and nothing is changed.
  - >-
    On Morpheus 9.0.x with an HVM 1.x cluster layout, set both
    O(config_hvm.compute_interface_name) and
    O(config_hvm.overlay_interface_name). Morpheus 9.0.1 passes an unset
    compute interface to the hosts' network build (C(build-ovs.py)) as an
    interface named C(null), so every host fails to build at the "HVM Host
    Build OVS Interface" step with C(KeyError: None); the overlay option
    describes the same failure for an unset overlay interface. The build
    creates no separate bridge for a compute or overlay interface that is the
    management interface (O(server.management_net_interface)), so hosts with a
    single network interface can name it for both.
'''

EXAMPLES = r'''
- name: Create an HVM cluster on three existing hosts
  hpe.morpheus.cluster:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: hvm-prod
    description: Production HVM cluster
    cloud_id: 1
    group_id: 1
    layout_id: 2
    labels: [production, hvm]
    config_hvm:
      cpu_arch: x86_64
      cpu_model: host-model
      power_policy: balanced
      dynamic_placement: false
      compute_interface_name: ens224
      overlay_interface_name: ens193
    server:
      service_plan_id: 1
      ssh_username: hvmadmin
      ssh_key_pair_id: 1
      management_net_interface: eth0
      ssh_hosts:
        - name: host1
          ip: 10.0.0.1
        - name: host2
          ip: 10.0.0.2
        - name: host3
          ip: 10.0.0.3
      tags:
        - name: source
          value: ansible
    wait_timeout: 3600

- name: Create a cluster through the free-form configuration
  hpe.morpheus.cluster:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: hvm-generic
    cloud_id: 1
    group_id: 1
    layout_id: 2
    cluster_type_code: mvm-cluster
    config:
      cpuArch: x86_64
      cpuModel: host-model
      dynamicPlacementMode: "off"
      powerPolicy: balanced
    server:
      service_plan_id: 1
      ssh_username: hvmadmin
      ssh_password: "{{ hvm_host_password }}"
      ssh_hosts:
        - name: host1
          ip: 10.0.0.1

- name: Switch the CPU model and turn dynamic placement on
  hpe.morpheus.cluster:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: hvm-prod
    config_hvm:
      cpu_arch: x86_64
      cpu_model: host-passthrough
      power_policy: performance
      dynamic_placement: true

- name: Remove the description and every label
  hpe.morpheus.cluster:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: hvm-prod
    description: null
    labels: null

- name: Delete a cluster
  hpe.morpheus.cluster:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: hvm-prod
    state: absent
'''

# Generated from the Terraform provider's schema; identical to
# schemas.cluster_gen.RETURN_DOC (a unit test keeps them in step). ansible-doc
# only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
cluster:
  description:
    - The cluster object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    cloud_id:
      description:
        - The Cloud ID to provision the host into
      returned: success
      type: int
    cluster_type_code:
      description:
        - >-
          Code of type of cluster to be created. Automatically set to the appropriate code by the
          provider when using a static config.
      returned: success
      type: str
    config:
      description:
        - Generic Cluster Configuration
      returned: success
      type: raw
    config_hvm:
      description:
        - Configuration for HVM cluster servers
      returned: success
      type: dict
      contains:
        compute_interface_name:
          description:
            - No description available.
          returned: success
          type: str
        compute_vlans:
          description:
            - No description available.
          returned: success
          type: str
        cpu_arch:
          description:
            - No description available.
          returned: success
          type: str
        cpu_model:
          description:
            - No description available.
          returned: success
          type: str
        create_user:
          description:
            - Whether to create a user on the cluster's workers. The default is 'false'.
          returned: success
          type: bool
        dns1:
          description:
            - >-
              Primary DNS server for the HVM cluster. Requires a cluster layout with clusterVersion
              2.0 or greater.
          returned: success
          type: str
        dns2:
          description:
            - >-
              Secondary DNS server for the HVM cluster. Requires a cluster layout with
              clusterVersion 2.0 or greater.
          returned: success
          type: str
        dns3:
          description:
            - >-
              Tertiary DNS server for the HVM cluster. Requires a cluster layout with clusterVersion
              2.0 or greater.
          returned: success
          type: str
        dynamic_placement:
          description:
            - >-
              When enabled, Dynamic Placement will automatically balance VMs across cluster hosts
              based on resource utilization. When disabled, VMs will only migrate to a new host if
              they are pinned to a specific host or failed over and not running on the preferred
              host.
          returned: success
          type: bool
        no_proxy:
          description:
            - >-
              Comma-separated list of hosts that bypass the proxy. Requires a cluster layout with
              clusterVersion 2.0 or greater.
          returned: success
          type: str
        ntp1:
          description:
            - >-
              Primary NTP server for the HVM cluster. Requires a cluster layout with clusterVersion
              2.0 or greater.
          returned: success
          type: str
        ntp2:
          description:
            - >-
              Secondary NTP server for the HVM cluster. Requires a cluster layout with
              clusterVersion 2.0 or greater.
          returned: success
          type: str
        overlay_interface_name:
          description:
            - >-
              Name of the host network interface used for the overlay (VXLAN) Open vSwitch bridge,
              for example `ens193`. Optional: Morpheus creates the overlay bridge only when it is
              set, and recommends setting it whenever overlay networks will be used. Applies to HVM
              1.x cluster layouts; HVM 2.0 (virtual switch) layouts do not use it. Note that on
              Morpheus 9.0.x with an HVM 1.x layout, omitting it makes every host fail to build at
              the "HVM Host Build OVS Interface" step (`build-ovs.py` exits with `KeyError: None`),
              so set it until the appliance fix is available.
          returned: success
          type: str
        power_policy:
          description:
            - No description available.
          returned: success
          type: str
        proxy:
          description:
            - >-
              Proxy server for the HVM cluster. Requires a cluster layout with clusterVersion 2.0 or
              greater.
          returned: success
          type: str
        search_domain:
          description:
            - >-
              DNS search domain for the HVM cluster. Requires a cluster layout with clusterVersion
              2.0 or greater.
          returned: success
          type: str
        storage_interface_name:
          description:
            - No description available.
          returned: success
          type: str
        vcpu_placement_mode:
          description:
            - No description available.
          returned: success
          type: str
        virt_switch_name:
          description:
            - >-
              Name of the HVM virtual switch. Requires a cluster layout with clusterVersion 2.0 or
              greater.
          returned: success
          type: str
    cpu_placement_mode:
      description:
        - Cluster CPU placement mode
      returned: success
      type: str
    description:
      description:
        - Description of the cluster to be created
      returned: success
      type: str
    group_id:
      description:
        - The Group ID to provision the cluster into
      returned: success
      type: int
    id:
      description:
        - The ID of the cluster
      returned: success
      type: int
    labels:
      description:
        - Array of strings (keywords).
      returned: success
      type: list
      elements: str
    layout_id:
      description:
        - The Layout ID for the host type(s) that will be provisioned for the cluster
      returned: success
      type: int
    name:
      description:
        - Name of the cluster to be created
      returned: success
      type: str
    server:
      description:
        - Configuration options for the cluster's workers.
      returned: success
      type: dict
      contains:
        data_device:
          description:
            - No description available.
          returned: success
          type: str
        hostname:
          description:
            - Hostname for server host
          returned: success
          type: str
        lvm_enabled:
          description:
            - No description available.
          returned: success
          type: bool
        management_net_interface:
          description:
            - >-
              The primary management interface name to establish a management bridge (i.e.
              eth0,ens192,bond0,etc)
          returned: success
          type: str
        name:
          description:
            - Name to be used for host(s) created in the cluster
          returned: success
          type: str
        network_domain:
          description:
            - Network domain
          returned: success
          type: str
        network_interfaces:
          description:
            - The networkInterfaces parameter is for network configuration.
            - >-
              The Options API /api/options/zoneNetworkOptions can be used to see which options are
              available.
            - It should be passed as an array of Objects with the following attributes
          returned: success
          type: list
          elements: dict
          contains:
            ip_mode:
              description:
                - The mode for determining ip address. Can be 'static', 'dhcp' or empty string.
              returned: success
              type: str
            network_id:
              description:
                - The ID of the network.
              returned: success
              type: int
        security_groups:
          description:
            - Key for security group configuration.
          returned: success
          type: list
          elements: str
        service_plan_id:
          description:
            - ID of the cluster server service plan.
          returned: success
          type: int
        ssh_hosts:
          description:
            - >-
              Array of Host IPs and Names. This is used in conjunction with sshUsername and
              sshPassword/sshKeyPair to add existing hosts such as with HPE VM clusters.
          returned: success
          type: list
          elements: dict
          contains:
            ip:
              description:
                - Host IP
              returned: success
              type: str
            name:
              description:
                - Host Name
              returned: success
              type: str
        ssh_key_pair_id:
          description:
            - SSH Key Pair ID.
          returned: success
          type: int
        ssh_port:
          description:
            - The port which the worker's SSH server is listening on.
          returned: success
          type: int
        ssh_username:
          description:
            - SSH Username
          returned: success
          type: str
        tags:
          description:
            - Metadata tags, Array of objects having a name and value.
          returned: success
          type: list
          elements: dict
          contains:
            name:
              description:
                - No description available.
              returned: success
              type: str
            value:
              description:
                - No description available.
              returned: success
              type: str
        user_group_id:
          description:
            - User Group ID for server host
          returned: success
          type: int
        visibility:
          description:
            - Visibility for server host
          returned: success
          type: str
        volumes:
          description:
            - >-
              The (optional) volumes parameter is for LV configuration, can create additional LVs at
              provision It should be passed as an array of Objects
          returned: success
          type: list
          elements: dict
          contains:
            datastore_auto_selection:
              description:
                - Auto selection can be specified as auto or autoCluster (for clusters).
              returned: success
              type: str
            datastore_id:
              description:
                - The ID of the specific datastore.
              returned: success
              type: int
            id:
              description:
                - The id for the LV configuration being created
              returned: success
              type: int
            name:
              description:
                - Name/type of the LV being created
              returned: success
              type: str
            root_volume:
              description:
                - If set to false then a non-root LV will be created
              returned: success
              type: bool
            size:
              description:
                - Size of the LV to be created in GBs
                - Default is from the service plan
              returned: success
              type: int
            size_id:
              description:
                - Can be used to select pre-existing LV choices from Morpheus
              returned: success
              type: str
            storage_type_id:
              description:
                - Identifier for LV type
              returned: success
              type: int
    service_url:
      description:
        - No description available.
      returned: success
      type: str
    uuid:
      description:
        - No description available.
      returned: success
      type: str
    workflow_id:
      description:
        - Optional Workflow Id desired to be run
      returned: success
      type: int
    write_only_revision:
      description:
        - >-
          The time, in seconds since the Unix epoch, at which a write-only value
          (server.ssh_password_wo) was last sent to Morpheus. Changes whenever the cluster is
          created; not configurable.
      returned: success
      type: int
'''

import copy
import re
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict, List, NoReturn, Optional, Tuple, cast

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import is_secret_key, to_bool, to_onoff
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi.clusters import Clusters

ClusterModel = schema.ClusterModel

CLUSTERS_PATH = "/api/clusters"
CLUSTER_PATH = "/api/clusters/%d"
CLUSTER_LAYOUT_PATH = "/api/library/cluster-layouts/%d"
CLUSTER_HISTORY_PATH = "/api/clusters/%d/history"

# How many failed steps from a cluster's history a failure names.
FAILED_STEPS_SHOWN = 3

# Page sizes of the name lookup, of the cluster type listing and of a cluster's
# history (read for why a build failed).
LOOKUP_PAGE = 100
TYPES_PAGE = 200
HISTORY_PAGE = 100

# The cluster type a config_hvm block creates (the provider's clusterTypeCodeMVM).
HVM_TYPE_CODE = "mvm-cluster"

# The cluster GET reports the type by id and name only. The codes come from
# GET /api/cluster-types; these names, the provider's whole mapping
# (clusterTypeCodeForName), are the fallback when that listing is unavailable.
TYPE_CODES_BY_NAME = {
    "HVM": HVM_TYPE_CODE,
    "Kubernetes Cluster": "kubernetes-cluster",
    "External Kubernetes Cluster": "external-kubernetes-cluster",
    "AKS Cluster": "aks-cluster",
    "GKE Cluster": "gke-cluster",
    "EKS Cluster": "eks-cluster",
    "Docker Cluster": "docker-cluster",
}

# -- statuses -------------------------------------------------------------------

# A create is done when the cluster reaches this status, and has failed when
# it reaches one of the error statuses (the provider's CreateTargetStatuses
# and CreateErrorStatuses).
CREATE_TARGET_STATUSES = ("ok",)
CREATE_ERROR_STATUSES = (
    "cancelled",
    "denied",
    "failed",
    "deprovisioned",
    "deprovisioning",
    "pendingRemoval",
    "stopping",
    "removed",
    "removing",
    "warning",
)

# An existing cluster in one of these is still being built: the module waits
# for it, as it waits for one it creates.
PROVISIONING_STATUSES = ("pending", "provisioning")

# An existing cluster in one of these is being deleted.
REMOVAL_STATUSES = ("deprovisioning", "pendingRemoval", "removing")

# An existing cluster in one of these never came up; the module warns.
FAILED_STATUSES = ("cancelled", "denied", "failed")

# Seconds between status polls (the provider's constant back-off).
STATUS_POLL_INTERVAL = 5

# The provider's default create and delete timeouts: 45 minutes.
DEFAULT_WAIT_TIMEOUT = 45 * 60

# The options of DELETE /api/clusters/{id}. force removes a cluster in any
# status, as the provider's delete does (it must remove one that is still
# provisioning). The SDK sends every option, its specification's defaults
# included, where the provider sends force alone; the appliance
# (ClustersController.delete) defaults releaseFloatingIps and releaseEIPs to
# off when they are absent but the specification to on, so those two are sent
# off explicitly. The other defaults agree.
DELETE_OPTIONS: Dict[str, str] = {"force": "on", "release_floating_ips": "off", "release_ei_ps": "off"}

# What the appliance reports in place of a configuration value it treats as a
# secret (masked_on_read).
MASKED = "************"

# The diff's stand-ins for a masked secret an update sends, as the cloud
# module shows them: its value is not known before, and not shown after.
SECRET_BEFORE = "<unknown>"
SECRET_AFTER = "<updated>"

# The lowest cluster layout clusterVersion that honours the HVM 2.0 network
# settings (the provider's ClusterHvmVirtSwitchMinLayoutVersion, ">= 2.0").
HVM2_MIN_LAYOUT_VERSION = (2, 0)

# -- classification of the generated root options ----------------------------------
#
# Every generated root option is in exactly one of these (held against the
# schema by test_every_argument_is_classified), so a regenerated schema with a
# new attribute fails the unit tests until a human decides how it is managed.

# Updated in place by PUT /api/clusters/{id}.
UPDATABLE_FIELDS = ["name", "description", "labels"]

# Applied only when Morpheus provisions the cluster: compared with the
# read-back and refused when they differ (the provider's RequiresReplace).
PROVISION_TIME_FIELDS = ["cloud_id", "group_id", "layout_id", "cluster_type_code"]

# Deliberately not compared as a whole, with the reason.
NOT_UPDATABLE: Dict[str, str] = {
    "id": "selects the cluster; never sent",
    "state": "the present/absent switch; not a cluster attribute",
    "server": "create-only: Morpheus does not report it, so it is never compared",
    "workflow_id": "create-only: Morpheus does not report it, so it is never compared",
    "config_hvm": "typed configuration block: compared sub-option by sub-option (HVM_FIELDS)",
    "config": "free-form configuration: compared and merged key by key",
}

# -- the typed configuration block ----------------------------------------------------

# How a config_hvm sub-option is managed:
#   update    - compared with the cluster's configuration and sent through the
#               PUT's config when it differs (or Morpheus does not report it)
#   provision - provision-time: compared and refused when it differs
#   create    - sent when the cluster is created; Morpheus never reports it
UPDATE = "update"
PROVISION = "provision"
CREATE = "create"


@dataclass(frozen=True)
class Field:
    """One config_hvm sub-option and its key in the cluster's configuration map.

    ``onoff`` marks a boolean the appliance stores as "on"/"off"; ``hvm2`` one
    of the HVM 2.0 network settings, which need a cluster layout with
    clusterVersion 2.0 or greater.
    """

    name: str
    key: str
    mode: str = UPDATE
    onoff: bool = False
    hvm2: bool = False


# The provider's create.go (create), update.go (update) and the import branch
# of read.go (read-back); requires_replace in its config.yaml marks the
# provision-time ones. The provider never sends the three interface names on
# update, so a change to them there is an in-place update that changes
# nothing; here they are provision-time.
HVM_FIELDS: Tuple[Field, ...] = (
    Field("cpu_arch", "cpuArch"),
    Field("cpu_model", "cpuModel"),
    Field("power_policy", "powerPolicy"),
    Field("dynamic_placement", "dynamicPlacementMode", onoff=True),
    Field("vcpu_placement_mode", "vcpuPlacementMode"),
    Field("dns1", "dns1", hvm2=True),
    Field("dns2", "dns2", hvm2=True),
    Field("dns3", "dns3", hvm2=True),
    Field("search_domain", "searchDomain", hvm2=True),
    Field("ntp1", "ntp1", hvm2=True),
    Field("ntp2", "ntp2", hvm2=True),
    Field("proxy", "proxy", hvm2=True),
    Field("no_proxy", "noProxy", hvm2=True),
    Field("virt_switch_name", "virtSwitchName", mode=PROVISION, hvm2=True),
    Field("compute_vlans", "computeVlans", mode=PROVISION),
    Field("compute_interface_name", "computeInterfaceName", mode=PROVISION),
    Field("storage_interface_name", "storageInterfaceName", mode=PROVISION),
    Field("overlay_interface_name", "overlayInterfaceName", mode=PROVISION),
    Field("create_user", "createUser", mode=CREATE),
)

HVM_FIELD = {f.name: f for f in HVM_FIELDS}

# The configuration keys only a create takes (createUser): Morpheus never
# reports them, so in the free-form config, too, they are sent on create and
# never compared -- a comparison could never converge.
CREATE_ONLY_KEYS = frozenset(f.key for f in HVM_FIELDS if f.mode == CREATE)

# The configuration keys of config_hvm's provision-time sub-options and of
# its HVM 2.0 network settings: given in an HVM cluster's free-form config,
# they are refused and gated as the sub-options are -- sent instead, Morpheus
# would only store them.
PROVISION_KEYS = frozenset(f.key for f in HVM_FIELDS if f.mode == PROVISION)
HVM2_KEYS = frozenset(f.key for f in HVM_FIELDS if f.hvm2)

# The configuration keys whose maps an update merges key by key, where it
# replaces any other value whole (ComputeClusterService.bindServerGroup):
# compared, as the configuration itself is, by the keys the task gives.
MERGED_KEYS = frozenset(("customOptions", "templateParameter"))

# vcpu_placement_mode is the HVM cluster layouts' "vCPU Placement" option
# (vcpuPlacementMode), whose value Morpheus keeps in the cluster's own
# cpuPlacementMode (MorpheusComputeTypeSeed: fieldName cpuPlacementMode,
# fieldContext domain). A create sets it from the server map, where
# MorpheusUtils.applyOptionTypes reads a domain option (server_payload()).
# From 9.0.2 the GET reports it (_cluster.gson) and the PUT accepts it
# (ClustersController.update's allowedUpdates); 9.0.1 does neither, so there
# it is set only by the create and not compared after. The provider sends it
# as the configuration key instead, which Morpheus stores but never applies,
# and never reads it back; both are sent -- for the typed sub-option and for
# that key in the free-form config alike.
VCPU_PLACEMENT = "vcpu_placement_mode"
VCPU_PLACEMENT_CONFIG_KEY = "vcpuPlacementMode"
CPU_PLACEMENT_KEY = "cpuPlacementMode"

# -- the server block (create only) ---------------------------------------------------

# Sub-options sent as they are, by their key in the create request's server.
SERVER_KEYS = {
    "name": "name",
    "hostname": "hostname",
    "network_domain": "networkDomain",
    "ssh_port": "sshPort",
    "ssh_username": "sshUsername",
    "ssh_password": "sshPassword",
    "visibility": "visibility",
    "data_device": "dataDevice",
    "lvm_enabled": "lvmEnabled",
    "security_groups": "securityGroups",
}

# Sub-options sent as a reference, {"id": <value>}.
SERVER_REFERENCES = {
    "service_plan_id": "plan",
    "ssh_key_pair_id": "sshKeyPair",
    "user_group_id": "userGroup",
}

# Sub-options with a shape of their own (server_payload()).
SERVER_SHAPED = ["management_net_interface", "network_interfaces", "ssh_hosts", "tags", "volumes"]


# -- conversions ----------------------------------------------------------------------


def as_dict(value: Any) -> Dict[str, Any]:
    """A copy of a JSON object, or an empty dict when it is not one."""
    return dict(cast(Dict[str, Any], value)) if isinstance(value, dict) else {}


def ref_id(value: Any) -> Optional[int]:
    """The id of a reference the API returns (``{"id": 1, "name": "..."}``), or None."""
    ident = as_dict(value).get("id")

    return ident if isinstance(ident, int) and not isinstance(ident, bool) else None


def blank_to_none(value: Any) -> Any:
    """Morpheus keeps a cleared text as an empty string (or null); read either as unset."""
    return None if value == "" else value


def label_key(labels: Optional[List[str]]) -> List[str]:
    """Labels as compared: a set, ignoring case -- the appliance may change the case it stores."""
    return sorted({label.lower() for label in labels or []})


def config_value_equal(desired: Any, current: Any, resend_secrets: bool = False) -> bool:
    """Whether a free-form configuration value is already in place.

    The map comes back as the appliance stores it, which may be text where
    the task gave a boolean or a number ("on" for true, "2" for 2); a null
    is the cleared form, the empty string. Mappings and lists are compared
    entry by entry, so that a secret Morpheus masks inside one is compared
    as one at the top is (config_entry_equal); the digests Morpheus reports
    beside such secrets are not compared.
    """
    if desired is None:
        desired = ""

    if isinstance(desired, dict) and isinstance(current, dict):
        wanted = cast(Dict[str, Any], desired)
        reported = {key: value for key, value in cast(Dict[str, Any], current).items() if not is_secret_digest(key)}

        return set(wanted) == set(reported) and all(config_entry_equal(wanted[key], reported[key], resend_secrets) for key in wanted)

    if isinstance(desired, list) and isinstance(current, list):
        wanted_items = cast(List[Any], desired)
        reported_items = cast(List[Any], current)

        return len(wanted_items) == len(reported_items) and all(
            config_value_equal(want, have, resend_secrets) for want, have in zip(wanted_items, reported_items)
        )

    if desired == current:
        return True

    if isinstance(desired, bool) or isinstance(current, bool):
        wanted_bool = to_bool(desired)
        return wanted_bool is not None and wanted_bool == to_bool(current)

    if isinstance(desired, (int, float)) or isinstance(current, (int, float)):
        return str(desired) == str(current)

    return blank_to_none(desired) == blank_to_none(current)


def config_entry_equal(desired: Any, current: Any, resend_secrets: bool = False) -> bool:
    """Whether one entry of the configuration is in place, where Morpheus may report a secret masked.

    A masked secret cannot be compared: it counts as in place unless it is
    being cleared -- Morpheus masks only a set one, so a clear is a change --
    or re-sent (``resend_secrets``, update_secrets=always).
    """
    if current == MASKED:
        return desired not in (None, "") and not resend_secrets

    return config_value_equal(desired, current, resend_secrets)


def config_key_equal(key: str, desired: Any, current: Any, resend_secrets: bool = False) -> bool:
    """config_entry_equal() for a key of the configuration: a map an update merges (MERGED_KEYS) is in place when the keys it gives are."""
    if key in MERGED_KEYS and isinstance(desired, dict) and isinstance(current, dict):
        reported = cast(Dict[str, Any], current)

        return all(
            name in reported and config_entry_equal(value, reported[name], resend_secrets) for name, value in cast(Dict[str, Any], desired).items()
        )

    return config_entry_equal(desired, current, resend_secrets)


def masked_on_read(key: Any) -> bool:
    """Whether Morpheus masks the text under this configuration key when it reports the cluster.

    ComputeServerGroup.getSafeConfigMap (ConfigUtility.deepCleanValues) masks
    keys containing "password" or "pwd", or "kubeToken" (its
    configPasswordKeys), ignoring case, at any depth of the map -- but only a
    set value: an empty one reads back null (ConfigUtility.maskSecret).
    """
    lowered = str(key).lower()

    return "password" in lowered or "pwd" in lowered or "kubetoken" in lowered


def is_secret_digest(key: Any) -> bool:
    """Whether a configuration key is the digest Morpheus reports beside a secret it masks (<key>Hash)."""
    text = str(key)

    return text.endswith("Hash") and masked_on_read(text[: -len("Hash")])


def visible_config(value: Any, masked_as: Optional[str] = None) -> Any:
    """A configuration value as the results show it, at any depth.

    Without the digests of secrets, and without the secrets Morpheus masks
    -- or with ``masked_as`` in their place, for a diff.
    """
    if isinstance(value, dict):
        view: Dict[str, Any] = {}

        for key, item in cast(Dict[str, Any], value).items():
            if is_secret_digest(key) or (item == MASKED and masked_as is None):
                continue

            view[key] = masked_as if item == MASKED else visible_config(item, masked_as)

        return view

    if isinstance(value, list):
        return [visible_config(item, masked_as) for item in cast(List[Any], value)]

    return value


def as_reported(value: Any) -> Any:
    """A configuration value as Morpheus will report it, less the digests: set secrets masked, cleared ones null, at any depth."""
    if isinstance(value, dict):
        return {
            key: (MASKED if item else None) if isinstance(item, str) and masked_on_read(key) else as_reported(item)
            for key, item in cast(Dict[str, Any], value).items()
        }

    if isinstance(value, list):
        return [as_reported(item) for item in cast(List[Any], value)]

    return value


def holds_masked(value: Any) -> bool:
    """Whether a configuration value as Morpheus reports it holds a masked secret, at any depth."""
    if isinstance(value, dict):
        return any(item == MASKED or holds_masked(item) for item in cast(Dict[str, Any], value).values())

    if isinstance(value, list):
        return any(holds_masked(item) for item in cast(List[Any], value))

    return False


def secret_texts(value: Any, secret: bool = False) -> List[str]:
    """The text in a free-form configuration value under keys that look like a secret's, at any depth.

    Everything below such a key counts (``secret``), as everything in a
    no_log option does.
    """
    if isinstance(value, dict):
        return [
            text
            for key, item in cast(Dict[str, Any], value).items()
            for text in secret_texts(item, secret or is_secret_key(str(key)) or masked_on_read(key))
        ]

    if isinstance(value, list):
        return [text for item in cast(List[Any], value) for text in secret_texts(item, secret)]

    return [value] if secret and isinstance(value, str) and value else []


def hvm_wire_value(field: Field, value: Any) -> Any:
    """A config_hvm sub-option as the configuration map holds it; None (a clear) as the empty string."""
    if field.onoff:
        return to_onoff(bool(value))

    if field.mode == CREATE:
        return value

    return "" if value is None else value


def hvm_read_value(field: Field, cfg: Dict[str, Any]) -> Any:
    """A config_hvm sub-option as the configuration map reports it, or None."""
    if field.mode == CREATE:
        return None

    raw = cfg.get(field.key)

    return to_bool(raw) if field.onoff else blank_to_none(raw)


def hvm2_given(block: Dict[str, Any]) -> List[str]:
    """The HVM 2.0 network settings a config_hvm block sets (the provider's hvm2FieldsSet)."""
    return ["config_hvm.%s" % f.name for f in HVM_FIELDS if f.hvm2 and block.get(f.name) is not None]


def hvm2_keys_given(config: Dict[str, Any]) -> List[str]:
    """The HVM 2.0 network settings an HVM cluster's free-form config sets, as hvm2_given() has them."""
    return ["config.%s" % key for key in config if key in HVM2_KEYS and config[key] is not None]


# -- the HVM 2.0 layout gate ----------------------------------------------------------


def parse_cluster_version(value: Any) -> Optional[Tuple[int, int]]:
    """A layout's clusterVersion as (major, minor), or None when it is not a version."""
    if isinstance(value, bool) or value is None:
        return None

    match = re.match(r"\s*v?(\d+)(?:\.(\d+))?", str(value))

    if match is None:
        return None

    return int(match.group(1)), int(match.group(2) or 0)


def hvm2_refusal(cluster_version: Any) -> Optional[str]:
    """Why a layout of ``cluster_version`` cannot take the HVM 2.0 network settings, or None.

    The provider's decideHvm2Layout: refuse only when the version is known
    and older than 2.0; a missing or unreadable version fails open, so that
    an unreadable layout never blocks an otherwise healthy operation.
    """
    version = parse_cluster_version(cluster_version)

    if version is None or version >= HVM2_MIN_LAYOUT_VERSION:
        return None

    return (
        "the HVM 2.0 network settings are honoured only with a cluster layout whose clusterVersion "
        "is %d.%d or greater, and the layout reports clusterVersion %r (Morpheus would silently drop them); "
        "remove them or select a newer layout" % (HVM2_MIN_LAYOUT_VERSION + (str(cluster_version),))
    )


# -- statuses ---------------------------------------------------------------------------


def provision_state(status: Optional[str]) -> Tuple[bool, bool]:
    """(done, failed) for the status of a cluster being provisioned."""
    if status in CREATE_TARGET_STATUSES:
        return True, False

    if status in CREATE_ERROR_STATUSES:
        return True, True

    return False, False


def missing_hosts(params: Dict[str, Any], api: Dict[str, Any]) -> Optional[str]:
    """Why a cluster Morpheus reports provisioned lacks hosts of server.ssh_hosts, or None.

    Morpheus leaves out a host it cannot add -- one whose IP address another
    server in the cloud already has (ComputeService.nodeExists) -- without
    failing the cluster, and reports one left with no host at all ok
    (ComputeClusterService.clusterProvision).
    """
    wanted = len(cast(List[Any], as_dict(params.get("server")).get("ssh_hosts") or []))
    have = len(cast(List[Any], api.get("servers") or []))

    if wanted and have < wanted:
        return (
            "was provisioned with %d of the %d hosts in server.ssh_hosts: Morpheus leaves out a host it cannot add, "
            "such as one whose IP address another server in the cloud already has" % (have, wanted)
        )

    return None


def last_line(text: Any) -> str:
    """The last non-empty line of a step's output, where a script says why it failed."""
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]

    return lines[-1] if lines else ""


def failed_steps(history: Dict[str, Any]) -> List[str]:
    """The failed steps a cluster's history records (GET /api/clusters/{id}/history), as "host: step: error".

    Morpheus keeps why a build failed only there -- the cluster's status
    message is often empty, and deleting the cluster deletes its history. A
    step that completed may carry its script's stderr as its error too, so
    only the failed ones count.
    """
    found: List[str] = []

    for item in cast(List[Any], history.get("processes") or []):
        process = as_dict(item)
        events = [as_dict(event) for event in cast(List[Any], process.get("events") or [])]
        failed = [event for event in events if event.get("status") == "failed"]

        if not failed and process.get("status") == "failed":
            failed = [process]

        for step in failed:
            where = ": ".join(str(part) for part in (step.get("displayName"), step.get("description")) if part)
            why = last_line(step.get("error")) or last_line(step.get("message")) or "no error recorded"
            found.append("%s: %s" % (where, why) if where else why)

    return found


# -- the create request -----------------------------------------------------------------


def nic_payload(nic: Dict[str, Any]) -> Dict[str, Any]:
    """A server network interface as the create request takes it (the provider's createNetworkInterfacesMapper)."""
    body: Dict[str, Any] = {"network": {"id": nic.get("network_id")}}

    if nic.get("ip_mode") is not None:
        body["ipMode"] = nic["ip_mode"]

    return body


def volume_payload(volume: Dict[str, Any]) -> Dict[str, Any]:
    """A server volume as the create request takes it (the provider's createVolumeMapper).

    The id is -1, "a new volume". The datastore id goes out as text, and an
    automatic selection (auto, autoCluster) in its place. Unlike the provider,
    size_id is sent: the provider accepts it and drops it.
    """
    body: Dict[str, Any] = {"id": -1}

    if volume.get("datastore_id") is not None:
        body["datastoreId"] = str(volume["datastore_id"])

    if volume.get("datastore_auto_selection") is not None:
        body["datastoreId"] = volume["datastore_auto_selection"]

    for name, key in (("name", "name"), ("root_volume", "rootVolume"), ("size", "size"), ("size_id", "sizeId"), ("storage_type_id", "storageType")):
        if volume.get(name) is not None:
            body[key] = volume[name]

    return body


def server_payload(server: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    """The create request's server: the hosts, how to reach them, and the cluster type's configuration.

    A vcpu placement in the configuration also goes out as the server's
    cpuPlacementMode, from where the create applies it to the cluster: in
    the configuration map Morpheus only stores it (VCPU_PLACEMENT).
    """
    body: Dict[str, Any] = {}

    for name, key in SERVER_KEYS.items():
        if server.get(name) is not None:
            body[key] = server[name]

    for name, key in SERVER_REFERENCES.items():
        if server.get(name) is not None:
            body[key] = {"id": server[name]}

    if server.get("management_net_interface") is not None:
        body["network"] = {"name": server["management_net_interface"]}

    if server.get("network_interfaces") is not None:
        body["networkInterfaces"] = [nic_payload(as_dict(nic)) for nic in server["network_interfaces"]]

    if server.get("ssh_hosts") is not None:
        body["sshHosts"] = [{"ip": as_dict(host).get("ip"), "name": as_dict(host).get("name")} for host in server["ssh_hosts"]]

    if server.get("tags") is not None:
        body["tags"] = [{key: value for key, value in as_dict(tag).items() if value is not None} for tag in server["tags"]]

    if server.get("volumes") is not None:
        body["volumes"] = [volume_payload(as_dict(volume)) for volume in server["volumes"]]

    body["config"] = config

    placement = config.get(VCPU_PLACEMENT_CONFIG_KEY)

    if placement not in (None, ""):
        body[CPU_PLACEMENT_KEY] = placement

    return body


def hvm_create_config(block: Dict[str, Any]) -> Dict[str, Any]:
    """The server configuration a config_hvm block creates: every sub-option it sets."""
    return {f.key: hvm_wire_value(f, block[f.name]) for f in HVM_FIELDS if block.get(f.name) is not None}


def raw_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """A free-form configuration as sent: a null is the cleared form, the empty string."""
    return {key: "" if value is None else value for key, value in config.items()}


def create_payload(params: Dict[str, Any], type_code: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """The POST /api/clusters body (the provider's Create and buildCreateClusterServer).

    Sent through request_json(): the SDK's request model requires a server
    name and plan the API does not, and decodes the server configuration as
    one of its typed variants, dropping every key that variant does not
    declare -- a free-form configuration of only such keys goes out as {}.
    """
    cluster: Dict[str, Any] = {
        "name": params.get("name"),
        "type": type_code,
        "cloud": {"id": params.get("cloud_id")},
        "group": {"id": params.get("group_id")},
        "layout": {"id": params.get("layout_id")},
    }

    if params.get("description") is not None:
        cluster["description"] = params["description"]

    if params.get("labels"):
        cluster["labels"] = list(params["labels"])

    if params.get("workflow_id") is not None:
        cluster["taskSetId"] = params["workflow_id"]

    cluster["server"] = server_payload(as_dict(params.get("server")), config)

    return {"cluster": cluster}


# -- comparison and the update request --------------------------------------------------


@dataclass
class UpdatePlan:
    """What an existing cluster needs, against the arguments the task gives.

    ``fields`` are the root attributes to update (a None description is a
    clear), ``hvm`` the config_hvm sub-options and ``raw`` the free-form
    configuration keys whose desired value differs, and ``refusals`` the
    provision-time attributes that differ, as (name, current, requested).
    """

    fields: Dict[str, Any]
    hvm: Dict[str, Any]
    raw: Dict[str, Any]
    refusals: List[Tuple[str, Any, Any]]

    @property
    def empty(self) -> bool:
        return not (self.fields or self.hvm or self.raw)

    def names(self) -> List[str]:
        """What the plan changes, as the task names it."""
        return list(self.fields) + ["config_hvm.%s" % name for name in self.hvm] + ["config.%s" % key for key in self.raw]


def desired_type_code(params: Dict[str, Any]) -> Optional[str]:
    """The cluster type the task implies: an HVM cluster for config_hvm, else cluster_type_code (when given)."""
    if params.get("config_hvm") is not None:
        return HVM_TYPE_CODE

    return params.get("cluster_type_code")


def provision_refusals(params: Dict[str, Any], current: ClusterModel) -> List[Tuple[str, Any, Any]]:
    """The provision-time root attributes the task gives that differ from the cluster.

    A value the cluster does not report (a type whose code is unknown) cannot
    be compared and is not refused.
    """
    refusals: List[Tuple[str, Any, Any]] = []

    for name in ("cloud_id", "group_id", "layout_id"):
        want = params.get(name)
        have = getattr(current, name)

        if want is not None and have is not None and want != have:
            refusals.append((name, have, want))

    want_type = desired_type_code(params)

    if want_type is not None and current.cluster_type_code is not None and want_type != current.cluster_type_code:
        refusals.append(("the cluster type", current.cluster_type_code, want_type))

    return refusals


def plan_update(
    params: Dict[str, Any], api: Dict[str, Any], current: ClusterModel, resend_secrets: bool = False, given: Optional[Dict[str, Any]] = None
) -> UpdatePlan:
    """Compare the arguments the task gives with the cluster as the GET reports it (``api``, read into ``current``).

    ``given`` is the task's arguments as given (module.given_params()): a
    null there on description, labels or a text sub-option of config_hvm is
    a clear, where ``params`` alone cannot tell it from an omitted argument.
    Without it only the arguments with a value count. ``resend_secrets``
    (update_secrets=always) sends the free-form values Morpheus masks on
    read, which cannot be compared, whatever they are.
    """
    if given is None:
        given = {key: value for key, value in params.items() if value is not None}
        given["config_hvm"] = {key: value for key, value in as_dict(given.get("config_hvm")).items() if value is not None}

    plan = UpdatePlan(fields={}, hvm={}, raw={}, refusals=provision_refusals(params, current))
    cfg = as_dict(api.get("config"))

    name = params.get("name")
    if name is not None and name != current.name:
        plan.fields["name"] = name

    description = params.get("description")
    if (description is not None or "description" in given) and blank_to_none(description) != blank_to_none(current.description):
        plan.fields["description"] = blank_to_none(description)

    labels = params.get("labels")
    if labels is None and "labels" in given:
        labels = []
    if labels is not None and label_key(labels) != label_key(current.labels):
        plan.fields["labels"] = list(labels)

    block = params.get("config_hvm")
    raw_block = as_dict(given.get("config_hvm"))

    if isinstance(block, dict):
        for field in HVM_FIELDS:
            want = cast(Dict[str, Any], block).get(field.name)

            if field.mode == CREATE:
                continue

            # A null sub-option clears a text; it leaves an on/off switch
            # alone, and a provision-time setting too (not clearable: the
            # cluster is built with it, so a null there is an omitted one).
            if want is None and (field.onoff or field.mode == PROVISION or field.name not in raw_block):
                continue

            if field.name == VCPU_PLACEMENT:
                # Morpheus 9.0.1 neither reports nor updates the cluster's
                # cpuPlacementMode: not checked there, as a provision-time
                # value it does not report. Where the GET has the key, null
                # is a cleared setting.
                if CPU_PLACEMENT_KEY not in api:
                    continue

                have = api.get(CPU_PLACEMENT_KEY)
                reported = True
            else:
                have = cfg.get(field.key)
                reported = field.key in cfg

            if field.onoff:
                same = reported and to_bool(have) == bool(want)
            else:
                same = reported and blank_to_none(have) == blank_to_none(want)

            if same:
                continue

            if field.mode == PROVISION:
                # Not reported: nothing to compare against, so not refused.
                if reported:
                    plan.refusals.append(("config_hvm.%s" % field.name, blank_to_none(have), want))
                continue

            plan.hvm[field.name] = want

    config = params.get("config")
    hvm_cluster = current.cluster_type_code == HVM_TYPE_CODE

    if isinstance(config, dict):
        for key, want in cast(Dict[str, Any], config).items():
            if key in CREATE_ONLY_KEYS:
                continue

            if key == VCPU_PLACEMENT_CONFIG_KEY:
                # The setting config_hvm.vcpu_placement_mode is, kept in the
                # cluster's own cpuPlacementMode: compared there, like it,
                # and like it not checked where Morpheus does not report it.
                if CPU_PLACEMENT_KEY not in api or blank_to_none(api[CPU_PLACEMENT_KEY]) == blank_to_none(want):
                    continue
            elif hvm_cluster and key in PROVISION_KEYS:
                # As the provision-time sub-options of config_hvm: refused
                # when Morpheus reports another value, not checked when it
                # reports none, never sent.
                if key in cfg and blank_to_none(cfg[key]) != blank_to_none(want):
                    plan.refusals.append(("config.%s" % key, blank_to_none(cfg[key]), want))

                continue
            elif key in cfg and config_key_equal(key, want, cfg[key], resend_secrets):
                # A secret Morpheus masks, as the value or within it, counts as
                # in place unless cleared or re-sent (update_secrets=always).
                continue

            plan.raw[key] = "" if want is None else want

    return plan


def update_payload(plan: UpdatePlan) -> Dict[str, Any]:
    """The PUT /api/clusters/{id} body for a plan: only what differs.

    Sent through request_json(): the API rejects an empty labels list as an
    unrecognised field (ClustersController.update renames a non-empty one to
    labelArray, the key it binds), so the labels are cleared with an empty
    labelArray, which the SDK's request model silently drops.
    """
    cluster: Dict[str, Any] = {}

    if "name" in plan.fields:
        cluster["name"] = plan.fields["name"]

    if "description" in plan.fields:
        cluster["description"] = plan.fields["description"] or ""

    if "labels" in plan.fields:
        labels = list(plan.fields["labels"] or [])

        if labels:
            cluster["labels"] = labels
        else:
            cluster["labelArray"] = []

    config: Dict[str, Any] = {}

    for name, value in plan.hvm.items():
        field = HVM_FIELD[name]
        config[field.key] = hvm_wire_value(field, value)

        if name == VCPU_PLACEMENT:
            cluster[CPU_PLACEMENT_KEY] = value

    # The API merges the configuration map key by key: only these change.
    config.update(plan.raw)

    # The free-form vcpuPlacementMode is the cluster's cpuPlacementMode as
    # well, as the typed sub-option is; sent last, it wins over that.
    if VCPU_PLACEMENT_CONFIG_KEY in plan.raw:
        cluster[CPU_PLACEMENT_KEY] = plan.raw[VCPU_PLACEMENT_CONFIG_KEY]

    if config:
        cluster["config"] = config

    return {"cluster": cluster}


def placement_refusal(plan: UpdatePlan, error: Any, have: Optional[str]) -> Optional[str]:
    """Why Morpheus refused the plan's vcpu placement, or None when ``error`` is no such refusal.

    ClustersController.update answers a key it does not update with a 400
    whose errors name it, before it changes anything. 9.0.1 does so for
    cpuPlacementMode, which it does not report either, so the module sends
    none there (plan_update()); this explains it should an appliance report
    the placement but not update it. ``error`` is the MorpheusApiError of the
    failed PUT; ``have`` the cluster's placement.
    """
    errors = getattr(error, "errors", None)

    if getattr(error, "status_code", None) != 400 or not isinstance(errors, dict) or CPU_PLACEMENT_KEY not in errors:
        return None

    # As update_payload() sends it: the free-form key wins over the sub-option.
    if VCPU_PLACEMENT_CONFIG_KEY in plan.raw:
        option, want = "the %s key of config" % VCPU_PLACEMENT_CONFIG_KEY, plan.raw[VCPU_PLACEMENT_CONFIG_KEY]
    elif VCPU_PLACEMENT in plan.hvm:
        option, want = "config_hvm.%s" % VCPU_PLACEMENT, plan.hvm[VCPU_PLACEMENT]
    else:
        return None

    if have is None:
        current, advice = "no placement", "leave %s out" % option
    else:
        current, advice = repr(have), "leave %s at %r" % (option, have)

    return (
        "Morpheus refused to change %s from %s to %r (%s: %s): this appliance sets a cluster's vCPU placement "
        "only when it creates the cluster. Nothing was changed; %s to apply the rest"
        % (option, current, want, CPU_PLACEMENT_KEY, errors[CPU_PLACEMENT_KEY], advice)
    )


# -- read-back and results ----------------------------------------------------------------


def cluster_from_api(api: Dict[str, Any], type_code: Optional[str], params: Dict[str, Any], manages_config: bool) -> ClusterModel:
    """The cluster as the GET reports it, in the generated ClusterModel's terms.

    The provider's import branch of read.go (Ansible keeps no state, so every
    read is an import). What Morpheus does not report -- the server block,
    the workflow and config_hvm.create_user -- is carried over from the task.
    The free-form ``config`` is reported when the task manages it, and for a
    cluster of any type but HVM, whose configuration config_hvm reports -- as
    the provider's import reports it.
    """
    cfg = as_dict(api.get("config"))
    block = params.get("config_hvm")
    hvm: Optional[Dict[str, Any]] = None

    if type_code == HVM_TYPE_CODE:
        hvm = {f.name: hvm_read_value(f, cfg) for f in HVM_FIELDS}
        hvm[VCPU_PLACEMENT] = blank_to_none(api.get(CPU_PLACEMENT_KEY))
        hvm["create_user"] = as_dict(block).get("create_user") if block is not None else None

    labels = api.get("labels")

    data: Dict[str, Any] = {
        "id": api.get("id"),
        "uuid": api.get("uuid"),
        "name": api.get("name"),
        "description": blank_to_none(api.get("description")),
        "labels": [label for label in cast(List[Any], labels) if isinstance(label, str)] if isinstance(labels, list) else [],
        "cloud_id": ref_id(api.get("zone")),
        "group_id": ref_id(api.get("site")),
        "layout_id": ref_id(api.get("layout")),
        "cluster_type_code": type_code,
        "service_url": blank_to_none(api.get("serviceUrl")),
        "cpu_placement_mode": blank_to_none(api.get(CPU_PLACEMENT_KEY)),
        "config_hvm": hvm,
        "config": visible_config(cfg) if manages_config or type_code != HVM_TYPE_CODE else None,
        "server": params.get("server"),
        "workflow_id": params.get("workflow_id"),
    }

    return ClusterModel.from_dict(data)


def merge_read_back(view: Dict[str, Any], sent: Dict[str, Any]) -> Dict[str, Any]:
    """A free-form view with the configuration keys ``sent``, as the cluster will report them.

    Each key is replaced whole, as the update replaces it, but for the maps
    of MERGED_KEYS, which it merges key by key; the secrets in it
    are reported masked, which the view leaves out, or null when cleared
    (as_reported, visible_config).
    """
    merged = {key: value for key, value in view.items() if key not in sent}
    merged.update(visible_config(as_reported(sent)))

    for key in MERGED_KEYS & set(sent):
        if isinstance(view.get(key), dict) and isinstance(merged.get(key), dict):
            merged[key] = {**view[key], **merged[key]}

    return merged


def predicted_create(params: Dict[str, Any], type_code: str, manages_config: bool) -> ClusterModel:
    """The cluster a create would make, for check mode."""
    data = {name: params.get(name) for name in ("name", "description", "cloud_id", "group_id", "layout_id", "workflow_id", "server")}
    data["description"] = blank_to_none(data["description"])
    data["labels"] = list(params.get("labels") or [])
    data["cluster_type_code"] = type_code
    data["config"] = merge_read_back({}, raw_config(as_dict(params.get("config")))) if manages_config else None

    block = params.get("config_hvm")

    if block is not None:
        data["config_hvm"] = dict(as_dict(block))
        data["cpu_placement_mode"] = as_dict(block).get(VCPU_PLACEMENT)

    return ClusterModel.from_dict(data)


def predicted_update(current: ClusterModel, plan: UpdatePlan, manages_config: bool) -> ClusterModel:
    """The cluster as it will read back after the update, for check mode and the diff."""
    data = current.to_dict(omit_none=False)
    data.update(plan.fields)

    # The placement mode the update sets: the free-form key's, which
    # update_payload sends last, else the typed sub-option's.
    sets_placement = VCPU_PLACEMENT in plan.hvm or VCPU_PLACEMENT_CONFIG_KEY in plan.raw
    placement = blank_to_none(plan.raw.get(VCPU_PLACEMENT_CONFIG_KEY, plan.hvm.get(VCPU_PLACEMENT)))

    hvm = as_dict(data.get("config_hvm")) if data.get("config_hvm") is not None else None

    if hvm is not None:
        # What the update sends, as it reads back: the typed sub-options, then
        # the free-form keys that are one of them.
        for name, value in plan.hvm.items():
            field = HVM_FIELD[name]
            hvm[name] = hvm_read_value(field, {field.key: hvm_wire_value(field, value)})

        for field in HVM_FIELDS:
            if field.key in plan.raw and field.mode != CREATE:
                hvm[field.name] = hvm_read_value(field, plan.raw)

        if sets_placement:
            hvm[VCPU_PLACEMENT] = placement

        data["config_hvm"] = hvm

    if sets_placement:
        data["cpu_placement_mode"] = placement

    if manages_config and plan.raw:
        data["config"] = merge_read_back(as_dict(data.get("config")), plan.raw)

    return ClusterModel.from_dict(data)


def update_diff(before: Dict[str, Any], after: Dict[str, Any], plan: UpdatePlan, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """The diff of an update, showing the masked secrets it sends without revealing them.

    The results leave out what Morpheus masks, so a secret the update sets or
    replaces would not show at all. In the diff, a key the update sends that
    holds one, at any depth, shows it as <unknown> before where the cluster
    has one (``cfg`` is the configuration map the GET reported) and as
    <updated> after. A cleared one shows as cleared.
    """
    diff = {"before": copy.deepcopy(before), "after": copy.deepcopy(after)}

    for key, value in plan.raw.items():
        sides = (
            ("before", {key: cfg[key]} if key in cfg else {}, SECRET_BEFORE),
            ("after", as_reported({key: value}), SECRET_AFTER),
        )

        for side, reported, marker in sides:
            shown = visible_config(reported, marker)

            if holds_masked(reported) and key in shown:
                section = config_of(diff[side])

                # After, a map the update merges keeps the keys it did not send.
                if side == "after" and key in MERGED_KEYS and isinstance(section.get(key), dict) and isinstance(shown[key], dict):
                    section[key] = {**section[key], **shown[key]}
                else:
                    section[key] = shown[key]

    return diff


def config_of(result: Dict[str, Any]) -> Dict[str, Any]:
    """A result's free-form configuration, made a mapping when it is not one."""
    if not isinstance(result.get("config"), dict):
        result["config"] = {}

    return result["config"]


def cluster_result(cluster: ClusterModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute, never the SSH password."""
    data = cluster.to_dict(omit_none=False)
    server = data.get("server")

    if isinstance(server, dict):
        cast(Dict[str, Any], server).pop("ssh_password", None)

    return data


def describe_refusals(refusals: List[Tuple[str, Any, Any]]) -> str:
    """Refused attributes in a sentence: name, the cluster's value and the requested one."""
    return ", ".join("%s is %r, not %r" % (name, have, want) for name, have, want in refusals)


class ClusterReadError(Exception):
    """A read of a cluster that the API answered without the cluster object: a failed read, not a bug."""


class ClusterManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params
        self.wait_timeout: int = module.params["wait_timeout"]
        self.resend_secrets = module.params["update_secrets"] == "always"
        self.manages_config = module.params.get("config") is not None
        self._type_codes: Optional[Dict[int, str]] = None

        if self.manages_config and not isinstance(module.params["config"], dict):
            module.fail_json(msg="config must be a mapping of configuration keys to values")

        # config is a raw argument, so Ansible's no_log heuristics never see
        # its values: register the secret-looking ones, at any depth, to keep
        # them out of the invocation echo and the logs.
        for text in secret_texts(module.params.get("config")):
            module.no_log_values.add(text)

        # Below a second, every wait ends at its first read, before a cluster
        # can have been built or removed: none could succeed.
        if self.wait_timeout < 1:
            module.fail_json(msg="wait_timeout must be at least 1, got %d" % self.wait_timeout)

    @property
    def clusters(self) -> Clusters:
        return self.module.sdk.clusters

    # -- reads ------------------------------------------------------------------

    def get(self, cluster_id: int) -> Optional[Dict[str, Any]]:
        """GET /api/clusters/{id} as JSON, or None when the cluster does not exist; an API failure ends the module.

        Read as JSON rather than through the SDK's typed operation. Its
        response model used to declare no keys for the cluster's configuration
        map (GetClusterConfig) and dropped the whole map; the specification
        now declares the map free-form, so the typed read would do, but the
        JSON read needs no model and stays.
        """
        try:
            return self.fetch(cluster_id)
        except ClusterReadError as err:
            self.module.fail_json(msg="reading cluster %d: %s" % (cluster_id, err))
        except Exception:  # noqa: BLE001 - re-raised through api_call, which reports an API failure; anything else propagates
            with self.module.api_call("reading cluster %d" % cluster_id):
                raise

    def fetch(self, cluster_id: int) -> Optional[Dict[str, Any]]:
        """get() for the waits, which judge a failed read themselves (read_failure): anything but a 404 raises."""
        try:
            body = self.module.request_json("GET", CLUSTER_PATH % cluster_id)
        except Exception as err:  # noqa: BLE001 - a 404 is the answer "gone"; anything else propagates
            if self.module.is_not_found(err):
                return None

            raise

        cluster = as_dict(as_dict(body).get("cluster"))

        if not cluster:
            raise ClusterReadError("the API returned no cluster object")

        return cluster

    def read_failure(self, err: Exception) -> Optional[str]:
        """What a failed fetch() met, or None when ``err`` is no failed read at all (a bug, which propagates)."""
        if isinstance(err, ClusterReadError):
            return str(err)

        if self.module.is_api_error(err):
            return str(self.module.describe_api_error(err))

        return None

    def find(self) -> Optional[Dict[str, Any]]:
        """The targeted cluster as JSON, or None."""
        if self.params.get("id") is not None:
            return self.get(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        what = "looking up cluster %r" % name

        with self.module.api_call(what):
            response = self.clusters.list_clusters(name=name, max=LOOKUP_PAGE)

        listed = unset_to_none(response.clusters) or []
        meta = unset_to_none(response.meta)
        total = unset_to_none(meta.total) if meta is not None else None

        # More matches than one page: the right one may be missing, and
        # "absent" here would create a duplicate.
        if isinstance(total, int) and total > len(listed):
            self.module.fail_json(msg="%s: %d clusters match, more than one page; use id to select one" % (what, total))

        matches = [c for c in listed if isinstance(unset_to_none(c.name), str) and str(c.name).lower() == name.lower()]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(msg="%s: %d clusters match; use id to select one" % (what, len(matches)), ids=[c.id for c in matches])

        cluster_id = unset_to_none(matches[0].id)

        if not isinstance(cluster_id, int):
            self.module.fail_json(msg="%s: the API returned a cluster without an id" % what)

        return self.get(cluster_id)

    def type_code(self, api: Dict[str, Any]) -> Optional[str]:
        """The code of the cluster's type, which the GET reports by id and name only."""
        cluster_type = as_dict(api.get("type"))
        type_id = cluster_type.get("id")

        if self._type_codes is None:
            self._type_codes = self.load_type_codes()

        code = self._type_codes.get(type_id) if isinstance(type_id, int) else None

        if code is None:
            code = TYPE_CODES_BY_NAME.get(str(cluster_type.get("name")))

        return code

    def load_type_codes(self) -> Dict[int, str]:
        """GET /api/cluster-types: type codes by id. Fails open (to the provider's names) when unavailable."""
        try:
            response = self.clusters.list_cluster_types(max=TYPES_PAGE)
        except Exception as err:  # noqa: BLE001 - an API failure falls back to TYPE_CODES_BY_NAME; anything else propagates
            if not self.module.is_api_error(err):
                raise

            return {}

        codes: Dict[int, str] = {}

        for item in unset_to_none(response.cluster_types) or []:
            ident = unset_to_none(item.id)
            code = unset_to_none(item.code)

            if isinstance(ident, int) and isinstance(code, str):
                codes[ident] = code

        return codes

    def read(self, api: Dict[str, Any]) -> ClusterModel:
        return cluster_from_api(api, self.type_code(api), self.params, self.manages_config)

    # -- the HVM 2.0 layout gate -------------------------------------------------

    def check_hvm2_layout(self, what: str, layout_id: Optional[int], names: List[str]) -> None:
        """Refuse HVM 2.0 network settings for a cluster layout older than clusterVersion 2.0.

        The provider's requireHvm2Layout: the layout is read only when one of
        the settings is sent, and an unreadable layout fails open (with a
        warning here, where the provider only logs).
        """
        if not names or layout_id is None:
            return

        try:
            body = self.module.request_json("GET", CLUSTER_LAYOUT_PATH % layout_id)
        except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.warn(
                "%s: could not read cluster layout %d to check its clusterVersion (%s); %s sent unchecked"
                % (what, layout_id, self.module.describe_api_error(err), ", ".join(names))
            )
            return

        refusal = hvm2_refusal(as_dict(as_dict(body).get("layout")).get("clusterVersion"))

        if refusal is not None:
            self.module.fail_json(msg="%s: %s (%s; layout %d)" % (what, refusal, ", ".join(names), layout_id))

    # -- waits ---------------------------------------------------------------------

    def wait_until_provisioned(self, cluster_id: int, deadline: float) -> Tuple[Optional[Dict[str, Any]], Optional[str], bool]:
        """Poll until the cluster is provisioned: (the cluster, None, True), or (its last read, why it is not, whether that is final).

        Running out of time is not final: the cluster may still finish.
        A transient API failure (MorpheusModule.is_transient) does not end a
        wait that can run for most of an hour: the read is tried again until
        the deadline, and a timeout names the last such failure. Any other
        API failure ends the wait as a failure -- for a create, one the
        module cleans up -- rather than the module.
        """
        seen: Dict[str, Any] = {"cluster": None, "error": None}

        def check() -> Tuple[bool, Tuple[Optional[Dict[str, Any]], Optional[str]]]:
            try:
                cluster = self.fetch(cluster_id)
            except Exception as err:  # noqa: BLE001 - a failed read is judged here; anything else propagates
                failure = self.read_failure(err)

                if failure is None:
                    raise

                seen["error"] = failure

                if self.module.is_transient(err):
                    return False, (seen["cluster"], None)

                return True, (seen["cluster"], "could not be read while it was provisioning (%s)" % seen["error"])

            seen["cluster"], seen["error"] = cluster, None

            if cluster is None:
                return True, (None, "disappeared while it was provisioning")

            status = cluster.get("status")
            done, failed = provision_state(status)

            if failed:
                return True, (cluster, "failed to provision: status %r (%s)" % (status, cluster.get("statusMessage") or "no status message"))

            return done, (cluster, None)

        done, (cluster, failure) = self.module.poll(deadline, STATUS_POLL_INTERVAL, check)

        if not done:
            status = cluster.get("status") if cluster is not None else None
            failure = "did not finish provisioning within %d seconds (status %r)" % (self.wait_timeout, status)

            if seen["error"] is not None:
                failure += "; the last read failed: %s" % seen["error"]

        return cluster, failure, done

    def wait_until_gone(self, cluster_id: int, deadline: float) -> Optional[str]:
        """Poll until the GET answers 404: None once the cluster is gone, else why it is not known to be.

        Morpheus deletes a cluster in a background job, and the cluster stays
        readable until the job finishes; a create that reuses the name before
        then is refused (MORPH-18379). A transient API failure is tried again
        until the deadline, as while provisioning, and any other ends the
        wait: a cluster whose last read failed is not taken for gone.
        """
        seen: Dict[str, Any] = {"cluster": None, "error": None}

        def check() -> Tuple[bool, bool]:
            try:
                cluster = self.fetch(cluster_id)
            except Exception as err:  # noqa: BLE001 - a failed read is judged here; anything else propagates
                failure = self.read_failure(err)

                if failure is None:
                    raise

                seen["error"] = failure

                return not self.module.is_transient(err), False

            seen["cluster"], seen["error"] = cluster, None

            return cluster is None, cluster is None

        _done, gone = self.module.poll(deadline, STATUS_POLL_INTERVAL, check)

        if gone:
            return None

        if seen["error"] is not None:
            return "cluster %d could not be read to see it go (the last read failed: %s)" % (cluster_id, seen["error"])

        last = as_dict(seen["cluster"])

        return "cluster %d was still there after %d seconds (status %r: %s)" % (
            cluster_id,
            self.wait_timeout,
            last.get("status"),
            last.get("statusMessage") or "no status message",
        )

    # -- writes --------------------------------------------------------------------

    def delete(self, cluster_id: int) -> None:
        """DELETE /api/clusters/{id} with DELETE_OPTIONS (the provider's force delete)."""
        self.clusters.delete_cluster(
            cluster_id=cluster_id,
            force=DELETE_OPTIONS["force"],
            release_floating_ips=DELETE_OPTIONS["release_floating_ips"],
            release_ei_ps=DELETE_OPTIONS["release_ei_ps"],
        )

    def apply(self, cluster_id: int, plan: UpdatePlan, what: str, current: ClusterModel) -> ClusterModel:
        """PUT the plan, read the cluster back, and warn about any change Morpheus does not report.

        A vcpu placement Morpheus refuses to change fails the module with
        why (placement_refusal()): the refusal changed nothing.
        """
        try:
            self.module.request_json("PUT", CLUSTER_PATH % cluster_id, update_payload(plan))
        except Exception as err:  # noqa: BLE001 - a refused placement is explained; other API failures through api_call, anything else propagates
            if self.module.is_api_error(err):
                details = self.module.describe_api_error(err)
                refusal = placement_refusal(plan, details, current.cpu_placement_mode)

                if refusal is not None:
                    self.module.fail_json(
                        msg="%s: %s" % (what, refusal),
                        status_code=details.status_code,
                        errors=details.errors,
                        cluster=cluster_result(current),
                    )

            with self.module.api_call(what):
                raise

        api = self.get(cluster_id)

        if api is None:
            self.module.fail_json(msg="%s: cluster %d disappeared after the update" % (what, cluster_id))

        updated = self.read(api)
        remaining = plan_update(self.params, api, updated, given=self.module.given_params())

        if not remaining.empty:
            self.module.warn(
                "%s: Morpheus accepted the update but does not report %s as requested; a later run will send it again"
                % (what, ", ".join(remaining.names()))
            )

        return updated

    def explained(self, cluster_id: int, reason: str) -> Tuple[str, List[str]]:
        """``reason`` with the failed steps of the cluster's history, where Morpheus keeps why a build failed.

        Read before the cluster is deleted, which deletes its history; an
        unreadable history leaves the reason as it is.
        """
        try:
            body = self.module.request_json("GET", CLUSTER_HISTORY_PATH % cluster_id, query={"max": HISTORY_PAGE})
        except Exception as err:  # noqa: BLE001 - an API failure leaves the explanation out; anything else propagates
            if not self.module.is_api_error(err):
                raise

            return reason, []

        steps = failed_steps(as_dict(body))[:FAILED_STEPS_SHOWN]

        return ("%s; its history: %s" % (reason, "; ".join(steps)) if steps else reason), steps

    def remove_failed(self, cluster_id: int, reason: str, last: Optional[Dict[str, Any]]) -> NoReturn:
        """Delete a cluster whose provisioning failed, wait for it to go, and fail the task with ``reason``."""
        details: Dict[str, Any] = {"cluster": {"id": cluster_id}}

        if last is not None:
            details["status"] = last.get("status")
            details["status_message"] = last.get("statusMessage")

        # Not read since the create, or gone already: one that cannot be read
        # is not taken for gone, and the delete is tried.
        if last is None:
            try:
                gone = self.fetch(cluster_id) is None
            except Exception as err:  # noqa: BLE001 - a cluster that cannot be read may still exist; anything else propagates
                if self.read_failure(err) is None:
                    raise

                gone = False

            if gone:
                self.module.fail_json(msg=reason, **details)

        reason, steps = self.explained(cluster_id, reason)

        if steps:
            details["failed_steps"] = steps

        try:
            self.delete(cluster_id)
        except Exception as err:  # noqa: BLE001 - an API failure is reported with the reason; anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.fail_json(
                msg="%s; deleting it failed (%s), so cluster %d still exists: delete it before retrying"
                % (reason, self.module.describe_api_error(err), cluster_id),
                **details
            )

        left = self.wait_until_gone(cluster_id, time.monotonic() + self.wait_timeout)

        if left is None:
            self.module.fail_json(msg="%s; the cluster was deleted" % reason, **details)

        self.module.fail_json(msg="%s; it is being deleted, but %s" % (reason, left), **details)

    # -- state handlers ------------------------------------------------------------

    def create_config(self, what: str) -> Tuple[str, Dict[str, Any]]:
        """The type and the server configuration of a new cluster, from config_hvm or the free-form config."""
        block = self.params.get("config_hvm")

        if block is not None:
            return HVM_TYPE_CODE, hvm_create_config(as_dict(block))

        if self.manages_config:
            code = self.params.get("cluster_type_code")

            if code is None:
                self.module.fail_json(msg="%s: cluster_type_code is required with a free-form config" % what)

            return code, raw_config(as_dict(self.params.get("config")))

        self.module.fail_json(msg="%s: one of config_hvm or config (with cluster_type_code) is required to create it" % what)

    def create(self) -> Dict[str, Any]:
        params = self.params
        what = "creating cluster %r" % params.get("name")
        desired = ClusterModel.from_dict(params)

        self.module.validate_create(desired.to_dict(), what)
        self.module.apply_create_defaults(desired)

        type_code, config = self.create_config(what)

        if params.get("config_hvm") is not None:
            self.check_hvm2_layout(what, params.get("layout_id"), hvm2_given(as_dict(params["config_hvm"])))
        elif type_code == HVM_TYPE_CODE:
            self.check_hvm2_layout(what, params.get("layout_id"), hvm2_keys_given(as_dict(params.get("config"))))

        if self.module.check_mode:
            predicted = cluster_result(predicted_create(params, type_code, self.manages_config))
            return {"changed": True, "cluster": predicted, "diff": {"before": None, "after": predicted}}

        with self.module.api_call(what):
            response = self.module.request_json("POST", CLUSTERS_PATH, create_payload(params, type_code, config))

        cluster_id = as_dict(as_dict(response).get("cluster")).get("id")

        if not isinstance(cluster_id, int):
            self.module.fail_json(msg="%s: the API returned no cluster id" % what, response=response)

        api, failure, finished = self.wait_until_provisioned(cluster_id, time.monotonic() + self.wait_timeout)

        if not finished:
            # It may yet finish: left for the next run to wait for, as for any
            # cluster still provisioning (ensure_present).
            self.module.fail_json(
                msg="%s: cluster %d %s; it is left to finish: run the task again to keep waiting for it" % (what, cluster_id, failure),
                cluster={"id": cluster_id},
            )

        if failure is None and api is not None:
            failure = missing_hosts(params, api)

        if failure is not None or api is None:
            self.remove_failed(cluster_id, "%s: cluster %d %s" % (what, cluster_id, failure), api)

        current = self.read(api)

        # Should Morpheus not apply a setting of the create request, bring
        # what the task asks for in line now, as an update would.
        plan = plan_update(params, api, current, given=self.module.given_params())

        if plan.refusals:
            self.module.warn("%s: Morpheus reports %s" % (what, describe_refusals(plan.refusals)))

        if not plan.empty:
            current = self.apply(
                cluster_id, plan, "%s: updating %s, which the create did not set" % (what, ", ".join(plan.names())), current
            )

        result = cluster_result(current)

        if as_dict(params.get("server")).get("ssh_password") is not None:
            result["write_only_revision"] = int(time.time())

        return {"changed": True, "cluster": result, "diff": {"before": None, "after": result}}

    def ensure_present(self) -> Dict[str, Any]:
        api = self.find()

        if api is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="cluster %s not found; omit id to create a new cluster" % self.params["id"])

            return self.create()

        cluster_id = cast(int, api.get("id"))
        label = "cluster %r" % api.get("name")
        status = api.get("status")

        if status in REMOVAL_STATUSES:
            return self.create_after_removal(cluster_id, label, status)

        if status in PROVISIONING_STATUSES and not self.module.check_mode:
            latest, failure, finished = self.wait_until_provisioned(cluster_id, time.monotonic() + self.wait_timeout)

            # As after a create: Morpheus reports a cluster it built without
            # some of its hosts ok (missing_hosts).
            if failure is None and latest is not None:
                failure = missing_hosts(self.params, latest)

            if failure is not None or latest is None:
                msg, steps = "%s %s" % (label, failure), []

                # Still there: its history says why (a vanished one has none).
                if latest is not None:
                    msg, steps = self.explained(cluster_id, msg)

                # Out of time, it may yet finish, as after a create.
                if not finished:
                    msg += "; it is left to finish: run the task again to keep waiting for it"

                details: Dict[str, Any] = {"cluster": {"id": cluster_id}}

                if steps:
                    details["failed_steps"] = steps

                self.module.fail_json(msg=msg, **details)

            api = latest
        elif status in FAILED_STATUSES:
            self.module.warn("%s is in status %r: %s" % (label, status, api.get("statusMessage") or "no status message"))

        current = self.read(api)
        what = "updating cluster %r" % current.name
        plan = plan_update(self.params, api, current, self.resend_secrets, given=self.module.given_params())

        if plan.refusals:
            self.module.fail_json(
                msg="%s: %s. Morpheus applies these only when it provisions a cluster; the module does not delete and recreate it"
                % (what, describe_refusals(plan.refusals)),
                cluster=cluster_result(current),
            )

        if plan.empty:
            return {"changed": False, "cluster": cluster_result(current)}

        hvm2_names = ["config_hvm.%s" % name for name in plan.hvm if HVM_FIELD[name].hvm2]

        if current.cluster_type_code == HVM_TYPE_CODE:
            hvm2_names += ["config.%s" % key for key in plan.raw if key in HVM2_KEYS]

        self.check_hvm2_layout(what, current.layout_id, hvm2_names)

        before = cluster_result(current)
        predicted = cluster_result(predicted_update(current, plan, self.manages_config))
        reported = as_dict(api.get("config"))

        if self.module.check_mode:
            return {"changed": True, "cluster": predicted, "diff": update_diff(before, predicted, plan, reported)}

        after = cluster_result(self.apply(cluster_id, plan, what, current))

        return {"changed": True, "cluster": after, "diff": update_diff(before, after, plan, reported)}

    def ensure_absent(self) -> Dict[str, Any]:
        api = self.find()

        if api is None:
            return {"changed": False, "cluster": None}

        current = self.read(api)
        before = cluster_result(current)
        cluster_id = cast(int, current.id)
        refusals = provision_refusals(self.params, current)

        if refusals:
            self.module.fail_json(
                msg="cluster %r does not match the task (%s); it was not deleted" % (current.name, describe_refusals(refusals)),
                cluster=before,
            )

        if api.get("status") in REMOVAL_STATUSES:
            # Already being removed: wait for it to go, without a second delete.
            if not self.module.check_mode:
                self.wait_for_removal(cluster_id, "cluster %d is being removed" % cluster_id)

            return {"changed": False, "cluster": before}

        diff = {"before": before, "after": None}

        if self.module.check_mode:
            return {"changed": True, "cluster": before, "diff": diff}

        what = "deleting cluster %d" % cluster_id

        with self.module.api_call(what):
            self.delete(cluster_id)

        self.wait_for_removal(cluster_id, "%s: Morpheus accepted the delete" % what)

        return {"changed": True, "cluster": before, "diff": diff}

    def wait_for_removal(self, cluster_id: int, what: str) -> None:
        left = self.wait_until_gone(cluster_id, time.monotonic() + self.wait_timeout)

        if left is not None:
            self.module.fail_json(msg="%s, but %s" % (what, left), cluster={"id": cluster_id})

    def create_after_removal(self, cluster_id: int, label: str, status: Any) -> Dict[str, Any]:
        """Wait for Morpheus to remove the cluster of the task's name, then create the one the task describes.

        As ensure_absent() waits for a removal under way, rather than fail and
        leave the create to a later run -- which would race the removal of the
        cluster of the same name. A task that names the cluster by id, or
        gives no configuration to create it from, cannot create it again: it
        fails at once, as does one the create would refuse. Check mode
        predicts the create without waiting.
        """
        what = "%s is being removed (status %r)" % (label, status)

        if self.params.get("id") is not None:
            self.module.fail_json(msg="%s; a cluster cannot be created again by id: omit id to create a new one once it is gone" % what)

        if self.params.get("config_hvm") is None and not self.manages_config:
            self.module.fail_json(msg="%s; run the task again once it is gone" % what)

        self.module.validate_create(ClusterModel.from_dict(self.params).to_dict(), "creating cluster %r" % self.params.get("name"))

        if not self.module.check_mode:
            self.wait_for_removal(cluster_id, "%s, to be created again" % what)

        return self.create()


def main() -> None:
    module = MorpheusModule(
        schema,
        extra_argument_spec={
            # A mode, not a secret: no_log is set explicitly so Ansible's
            # "*secret*" heuristic does not warn.
            "update_secrets": {"type": "str", "choices": ["on_create", "always"], "default": "on_create", "no_log": False},
            "wait_timeout": {"type": "int", "default": DEFAULT_WAIT_TIMEOUT},
        },
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    manager = ClusterManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
