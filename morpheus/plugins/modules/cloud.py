#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: cloud
short_description: Manage Morpheus clouds
version_added: 0.1.0
description:
  - Create, update or delete a cloud in HPE Morpheus.
  - An existing cloud is located by O(id) when given, otherwise by O(name)
    (within O(tenant_id) when that is set; cloud names are unique per tenant).
  - Creating a cloud requires O(name), O(tenant_id) and exactly one configuration
    block, which also selects the cloud type - O(config_hvm) (type C(standard)),
    O(config_vmware) (C(vmware)), O(config_azure) (C(azure)), O(config_aws)
    (C(amazon)), or the free-form O(config) together with O(cloud_type_code).
  - Updating or deleting a cloud only needs O(id) or O(name). Omitted arguments
    leave the corresponding attributes unchanged. In a configuration block,
    only the sub-options you provide are managed. The block must match the
    existing cloud's type.
    A sub-option's documented default (for example O(config_vmware.cluster))
    applies when the cloud is created; omitting the sub-option on an update
    leaves the current value unchanged. A sub-option the cloud has never had
    set (for example on a cloud created in the UI) is reported as its
    documented default, the value Morpheus applies in its place.
  - Set a string argument to V(null) to clear it (an empty string clears it
    too), and O(labels) to V(null) or an empty list to remove every label.
    O(import_existing_vms) is a choice, so it is turned off with V(off)
    rather than cleared. A null value in the free-form O(config) is sent as
    the empty string, the API's cleared form.
    The keys the module manages at the top level (C(applianceUrl),
    C(datacenterName), C(externalId), C(inventoryLevel), C(consoleKeymap)) are
    rejected inside O(config); use the matching argument.
  - The API never returns O(config_vmware.password), O(config_azure.client_secret),
    O(config_aws.secret_key) or O(config_aws.costing_secret) (nor any O(config) value
    it masks), so they are sent only when the cloud is created unless
    O(update_secrets=always).
  - O(tenant_id) and the cloud type cannot be changed on an existing cloud; the
    module fails rather than deleting and recreating it. With O(state=absent),
    a mismatched O(tenant_id) also fails the task. The API ignores O(group_id)
    on update. It applies only on create, and the module warns when it differs.
    Manage group membership with M(hpe.morpheus.group).
  - Deleting a cloud is asynchronous on the appliance. A cloud the appliance is
    still removing (status C(removing)) is treated as absent.
author:
  - Hewlett Packard Enterprise (@HPE)
options:
  update_secrets:
    description:
      - V(on_create) sends the write-only secrets (O(config_vmware.password),
        O(config_azure.client_secret), O(config_aws.secret_key),
        O(config_aws.costing_secret) and masked O(config) values) only when the
        cloud is created.
      - V(always) also sends supplied secrets on every run for an existing cloud.
        Sending a secret always reports a change because the API cannot confirm
        its current value.
    type: str
    choices: [on_create, always]
    default: on_create
  force:
    description:
      - Delete the cloud even when it is still assigned to groups; without
        it the appliance refuses to delete such a cloud.
    type: bool
    default: false
  remove_resources:
    description:
      - Also delete the instances and other resources provisioned in the cloud
        when deleting it. Leave unset to keep them.
    type: bool
    default: false
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.cloud_gen
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.cloud_gen) fragment and the
    RETURN block are generated from the Morpheus OpenAPI specification.
  - A check-mode prediction omits free-form O(config) values whose keys look
    like secrets (containing C(password), C(pwd), C(secret), C(sshkey) or
    C(privatekey)), matching what an apply reports back - Morpheus masks them.
  - Only the master tenant may set O(visibility=public); the module fails before
    changing anything when another tenant asks for it.
  - RV(cloud.write_only_revision) is set only on the run that sent a write-only
    secret (a create, or an update with O(update_secrets=always)); it is not stored.
'''

EXAMPLES = r'''
- name: Create an HVM cloud
  hpe.morpheus.cloud:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: hvm-lab
    tenant_id: 1
    group_id: 1
    code: hvm-lab
    labels: [lab, hvm]
    location: Building 3
    appliance_url: https://morpheus.example.com
    agent_install_mode: ssh
    config_hvm:
      certificate_provider: internal
      enable_network_type_selection: false

- name: Create a vSphere cloud
  hpe.morpheus.cloud:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: vcenter-dc1
    tenant_id: 1
    group_id: 1
    import_existing_vms: basic
    config_vmware:
      api_url: https://vcenter.example.com/sdk
      api_version: "7.0"
      datacenter: DC1
      cluster: Cluster-A
      username: "{{ vcenter_username }}"
      password: "{{ vcenter_password }}"
      rpc_mode: guestexec

- name: Create a cloud of any type with a free-form configuration
  hpe.morpheus.cloud:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: standard-generic
    tenant_id: 1
    cloud_type_code: standard
    config:
      certificateProvider: internal
      enableNetworkTypeSelection: false

- name: Disable a cloud and clear its location
  hpe.morpheus.cloud:
    api_url: https://morpheus.example.com
    api_username: admin
    api_password: "{{ morpheus_admin_password }}"
    name: hvm-lab
    enabled: false
    location: null

- name: Rotate the vCenter password
  hpe.morpheus.cloud:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: vcenter-dc1
    config_vmware:
      api_url: https://vcenter.example.com/sdk
      api_version: "7.0"
      datacenter: DC1
      password: "{{ vcenter_new_password }}"
    update_secrets: always

- name: Remove a cloud by id
  hpe.morpheus.cloud:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 7
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.cloud_gen.RETURN_DOC (a unit test keeps them in step). ansible-doc
# only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
cloud:
  description:
    - The cloud object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    agent_install_mode:
      description:
        - >-
          The method used to install the Morpheus agent on virtual machines provisioned in the cloud
          (ssh, cloudInit)
      returned: success
      type: str
    appliance_url:
      description:
        - >-
          The URL used by workloads provisioned in the cloud for interacting with the Morpheus
          appliance.
      returned: success
      type: str
    auto_recover_power_state:
      description:
        - Automatically Power on VMs
      returned: success
      type: bool
    backup_provider_ids:
      description:
        - >-
          IDs of the backup provider integrations assigned to this cloud. Morpheus defaults to the
          internal backup provider when none is supplied, so this attribute is server-defaulted:
          leave it unset to accept the default.
      returned: success
      type: list
      elements: int
    cloud_type_code:
      description:
        - Cloud (zone) type code
      returned: success
      type: str
    code:
      description:
        - Optional code for use with policies
      returned: success
      type: str
    config:
      description:
        - Generic Cloud Configuration
      returned: success
      type: raw
    config_aws:
      description:
        - Amazon Cloud
      returned: success
      type: dict
      contains:
        access_key:
          description:
            - AWS access key
          returned: success
          type: str
        api_proxy:
          description:
            - The API proxy to use for API calls to the cloud.
          returned: success
          type: str
        bypass_proxy:
          description:
            - Whether to bypass the proxy for cloud API calls
          returned: success
          type: bool
        change_management_config:
          description:
            - >-
              The change management configuration for this cloud to use for syncing with the change
              management system.
          returned: success
          type: str
        cmdb_config:
          description:
            - The CMDB configuration for this cloud to use for syncing with the CMDB.
          returned: success
          type: str
        cmdb_discovery:
          description:
            - Whether to enable CMDB discovery on the cloud
          returned: success
          type: bool
        config_management_id:
          description:
            - The id of the configuration management integration associated with the AWS cloud
          returned: success
          type: str
        costing:
          description:
            - Whether to enable costing for this cloud or not.
          returned: success
          type: str
        costing_bucket:
          description:
            - The S3 bucket to use for storing costing reports.
          returned: success
          type: str
        costing_folder:
          description:
            - The folder within the S3 bucket to use for storing costing reports.
          returned: success
          type: str
        costing_key:
          description:
            - The AWS access key to use for generating costing reports.
          returned: success
          type: str
        costing_report_name:
          description:
            - The name of the costing report to generate.
          returned: success
          type: str
        costing_secret:
          description:
            - The AWS secret key to use for generating costing reports.
          returned: success
          type: str
        credentials:
          description:
            - Stored AWS credentials
          returned: success
          type: str
        dark_mode_logo:
          description:
            - The logo to use for this cloud in dark mode.
          returned: success
          type: str
        domain:
          description:
            - The domain to use for this cloud.
          returned: success
          type: str
        ebs_encryption:
          description:
            - Determines whether to configure default EBS volume encryption or not
          returned: success
          type: str
        endpoint:
          description:
            - AWS endpoint
          returned: success
          type: str
        guidance:
          description:
            - Optional guidance field if you want to put more info there
          returned: success
          type: str
        logo:
          description:
            - The logo to use for this cloud.
          returned: success
          type: str
        network_mode:
          description:
            - >-
              Whether to use public or private IP addresses for provisioning and managing instances
              in this cloud.
          returned: success
          type: str
        no_proxy:
          description:
            - >-
              A comma separated list of hosts to bypass the proxy for when making API calls to the
              cloud.
          returned: success
          type: str
        proxy:
          description:
            - The proxy to use for this cloud.
          returned: success
          type: str
        region:
          description:
            - The AWS region to use for this cloud.
          returned: success
          type: str
        replication_provider:
          description:
            - The replication provider for the cloud
          returned: success
          type: str
        role_arn:
          description:
            - The AWS IAM role ARN to assume for authentication
          returned: success
          type: str
        secret_key:
          description:
            - AWS secret key
          returned: success
          type: str
        timezone:
          description:
            - The timezone to use for this cloud.
          returned: success
          type: str
        user_data:
          description:
            - The user data script to use for provisioning instances in this cloud.
          returned: success
          type: str
        vdi_gateway:
          description:
            - The VDI gateway for this cloud to use for provisioning virtual desktops.
          returned: success
          type: str
        vpc:
          description:
            - The VPC ID for a specific VPC
          returned: success
          type: str
    config_azure:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        azure_region:
          description:
            - The Azure region associated with the cloud integration
          returned: success
          type: str
        client_id:
          description:
            - The Azure client (application) ID
          returned: success
          type: str
        cloud_type:
          description:
            - The Azure cloud type (global, usgov, german, china)
          returned: success
          type: str
        cmdb_discovery:
          description:
            - Whether to enable CMDB discovery on the cloud
          returned: success
          type: bool
        import_existing:
          description:
            - Whether to import existing resources from the cloud (on, off)
          returned: success
          type: str
        resource_group:
          description:
            - The Azure resource group
          returned: success
          type: str
        rpc_mode:
          description:
            - >-
              The method for interacting with cloud workloads (guestexec (VMware Tools) or rpc
              (SSH/WinRM))
          returned: success
          type: str
        storage_account:
          description:
            - The Azure storage account to use
          returned: success
          type: str
        subscriber_id:
          description:
            - The Azure subscription ID
          returned: success
          type: str
        tenant_id:
          description:
            - The Azure Active Directory tenant ID
          returned: success
          type: str
    config_hvm:
      description:
        - HVM Cloud
      returned: success
      type: dict
      contains:
        certificate_provider:
          description:
            - Certificate provider
          returned: success
          type: str
        enable_network_type_selection:
          description:
            - Whether to enable the user to select the network interface type during provisioning
          returned: success
          type: bool
    config_vmware:
      description:
        - VSphere Cloud
      returned: success
      type: dict
      contains:
        api_url:
          description:
            - The SDK URL of the vCenter server.
          returned: success
          type: str
        api_version:
          description:
            - The SDK version of the vCenter server.
          returned: success
          type: str
        certificate_provider:
          description:
            - Certificate provider
          returned: success
          type: str
        cluster:
          description:
            - The name of the vSphere cluster
          returned: success
          type: str
        config_management_id:
          description:
            - The id of the configuration management integration associated with the vSphere cloud.
          returned: success
          type: str
        datacenter:
          description:
            - The vSphere datacenter to add.
          returned: success
          type: str
        enable_disk_type_selection:
          description:
            - Whether to enable the user to select the disk type during provisioning.
          returned: success
          type: bool
        enable_network_type_selection:
          description:
            - Whether to enable the user to select the network type during provisioning.
          returned: success
          type: bool
        enable_storage_type_selection:
          description:
            - Whether to enable the user to select the storage type during provisioning.
          returned: success
          type: bool
        enable_vnc:
          description:
            - Enable VNC access to the console.
          returned: success
          type: bool
        hide_host_selection:
          description:
            - >-
              Whether to hide the ability to select the vSphere host from the user during
              provisioning.
          returned: success
          type: bool
        resource_pool:
          description:
            - The name of the vSphere resource pool
          returned: success
          type: str
        rpc_mode:
          description:
            - >-
              The method for interacting with cloud workloads (guestexec (VMware Tools) or rpc
              (SSH/WinRM))
          returned: success
          type: str
        username:
          description:
            - Username.
          returned: success
          type: str
    costing_mode:
      description:
        - Whether to enable costing on the cloud (off, costing, reservations, full)
      returned: success
      type: str
    data_center_name:
      description:
        - A custom name used to reference the datacenter for the cloud.
      returned: success
      type: str
    default_datastore_sync_active:
      description:
        - Sets the default active state during discovery of new datastores.
      returned: success
      type: bool
    default_folder_sync_active:
      description:
        - Sets the default active state during discovery of new folders.
      returned: success
      type: bool
    default_network_sync_active:
      description:
        - Sets the default active state during discovery of new networks.
      returned: success
      type: bool
    default_plan_sync_active:
      description:
        - Sets the default active state during discovery of new plans.
      returned: success
      type: bool
    default_pool_sync_active:
      description:
        - Sets the default active state during discovery of new resource pools.
      returned: success
      type: bool
    default_security_group_sync_active:
      description:
        - Sets the default active state during discovery of new security groups.
      returned: success
      type: bool
    enabled:
      description:
        - Can be used to disable the cloud
      returned: success
      type: bool
    external_id:
      description:
        - The external id of the cloud
      returned: success
      type: str
    group_id:
      description:
        - Specifies which Server group this cloud should be assigned to
      returned: success
      type: int
    guidance_mode:
      description:
        - Whether to enable guidance recommendations on the cloud (manual, off)
      returned: success
      type: str
    id:
      description:
        - The ID of the cloud
      returned: success
      type: int
    import_existing_vms:
      description:
        - Whether to import existing virtual machines (off, basic, full)
      returned: success
      type: str
    keyboard_layout:
      description:
        - The keyboard layout to use for the console
      returned: success
      type: str
    labels:
      description:
        - Array of label strings, can be used for filtering.
      returned: success
      type: list
      elements: str
    location:
      description:
        - Optional location for your cloud
      returned: success
      type: str
    name:
      description:
        - A unique name scoped to your account for the cloud
      returned: success
      type: str
    security_mode:
      description:
        - host firewall. `off` or `internal`. a.k.a. "local firewall"
      returned: success
      type: str
    tenant_id:
      description:
        - Specifies which Tenant this cloud should be assigned to
      returned: success
      type: int
    visibility:
      description:
        - >-
          The visibility of the cloud (private or public). Setting "public" requires the master
          tenant.
      returned: success
      type: str
    write_only_revision:
      description:
        - >-
          The time, in seconds since the Unix epoch, at which a write-only value
          (config_vmware.password or config_azure.client_secret) was last sent to Morpheus. Changes
          whenever one of those values changes; not configurable.
      returned: success
      type: int
'''

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple, cast

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import is_secret_key, to_bool, to_onoff
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.clouds import Clouds

CloudModel = schema.CloudModel

# The appliance returns this in place of any configuration value it treats as
# a secret (keys containing "password", "pwd" or "secret", plus SSH keys).
MASKED = "************"

# Top-level attributes compared against the existing cloud to decide whether
# a PUT is needed, in the order they are reported in --diff output.
UPDATABLE_FIELDS = [
    "name",
    "code",
    "labels",
    "location",
    "visibility",
    "enabled",
    "agent_install_mode",
    "auto_recover_power_state",
    "costing_mode",
    "guidance_mode",
    "security_mode",
    "default_datastore_sync_active",
    "default_folder_sync_active",
    "default_network_sync_active",
    "default_plan_sync_active",
    "default_pool_sync_active",
    "default_security_group_sync_active",
    "backup_provider_ids",
    "appliance_url",
    "data_center_name",
    "external_id",
    "import_existing_vms",
    "keyboard_layout",
]

# Top-level arguments deliberately absent from UPDATABLE_FIELDS, with the
# reason. A unit test (test_every_argument_is_classified) fails until every
# generated argument is updatable, a configuration block (VARIANTS) or
# recorded here - so a regenerated schema cannot add an attribute the module
# silently ignores.
NOT_UPDATABLE = {
    "id": "selects the cloud; never sent",
    "state": "the present/absent switch; not a cloud attribute",
    "tenant_id": "create-only (accountId); immutable, a change is refused",
    "group_id": "create-only; the API ignores groupId on update, the module warns instead",
    "cloud_type_code": "selects the zone type on create; immutable, a change is refused",
    "config": "free-form configuration; compared and merged key by key by raw_changes, not as one attribute",
}

# Top-level string attributes a null clears (an empty string does too: the
# appliance keeps either as "no value", so a literal "" could never read
# back). code and location are zone properties (null clears them on the
# wire); the rest live in the cloud's configuration map, where Morpheus keeps
# a cleared key as an empty string. import_existing_vms is not among them:
# its choices leave no room for a clear, and "off" is the appliance's own
# value for not importing.
CLEARABLE_STRINGS = ["code", "location", "appliance_url", "data_center_name", "external_id", "keyboard_layout"]

# Lists a null clears like an empty list. backup_provider_ids is not among
# them: Morpheus falls back to its internal provider when the list is empty,
# so leaving it unset is the way to accept the default.
CLEARABLE_LISTS = ["labels"]

CLEARABLE = CLEARABLE_STRINGS + CLEARABLE_LISTS

# Zone (top-level) request keys for the attributes that are not part of the
# configuration map, and their wire names.
ZONE_KEYS = {
    "name": "name",
    "code": "code",
    "labels": "labels",
    "location": "location",
    "visibility": "visibility",
    "enabled": "enabled",
    "agent_install_mode": "agentMode",
    "auto_recover_power_state": "autoRecoverPowerState",
    "costing_mode": "costingMode",
    "guidance_mode": "guidanceMode",
    "security_mode": "securityMode",
    "default_datastore_sync_active": "defaultDatastoreSyncActive",
    "default_folder_sync_active": "defaultFolderSyncActive",
    "default_network_sync_active": "defaultNetworkSyncActive",
    "default_plan_sync_active": "defaultPlanSyncActive",
    "default_pool_sync_active": "defaultPoolSyncActive",
    "default_security_group_sync_active": "defaultSecurityGroupSyncActive",
    "backup_provider_ids": "backupProviders",
}

# Zone properties that are nullable on the wire: null clears them. The other
# zone keys are never sent as null.
NULLABLE_ZONE_KEYS = ["code", "location"]


@dataclass(frozen=True)
class Field:
    """One attribute stored in the cloud's configuration map.

    ``kind`` is ``str`` (sent and read verbatim), ``onoff`` (a boolean the
    appliance stores as the strings "on"/"off") or ``secret`` (write-only:
    the appliance masks it on read).
    """

    name: str
    key: str
    kind: str = "str"


# Attributes common to every cloud type that nevertheless live in the
# configuration map (as the Terraform provider sends them).
COMMON_CONFIG_FIELDS = [
    Field("appliance_url", "applianceUrl"),
    Field("data_center_name", "datacenterName"),
    Field("external_id", "externalId"),
    Field("import_existing_vms", "inventoryLevel"),
    Field("keyboard_layout", "consoleKeymap"),
]


@dataclass(frozen=True)
class Variant:
    """A typed configuration block: the cloud type it selects, its generated model and its fields."""

    name: str
    type_code: str
    model: Any
    fields: Tuple[Field, ...]

    def field(self, name: str) -> Field:
        return next(f for f in self.fields if f.name == name)

    @property
    def secrets(self) -> List[str]:
        return [f.name for f in self.fields if f.kind == "secret"]


VARIANTS: Dict[str, Variant] = {
    "config_hvm": Variant(
        "config_hvm",
        "standard",
        schema.CloudConfigHvmModel,
        (
            Field("certificate_provider", "certificateProvider"),
            Field("enable_network_type_selection", "enableNetworkTypeSelection", "onoff"),
        ),
    ),
    "config_vmware": Variant(
        "config_vmware",
        "vmware",
        schema.CloudConfigVmwareModel,
        (
            Field("api_url", "apiUrl"),
            Field("api_version", "apiVersion"),
            Field("certificate_provider", "certificateProvider"),
            Field("cluster", "cluster"),
            Field("config_management_id", "configManagementId"),
            Field("datacenter", "datacenter"),
            Field("enable_disk_type_selection", "enableDiskTypeSelection", "onoff"),
            Field("enable_network_type_selection", "enableNetworkTypeSelection", "onoff"),
            Field("enable_storage_type_selection", "enableStorageTypeSelection", "onoff"),
            Field("enable_vnc", "enableVnc", "onoff"),
            Field("hide_host_selection", "hideHostSelection", "onoff"),
            Field("password", "password", "secret"),
            Field("resource_pool", "resourcePool"),
            Field("rpc_mode", "rpcMode"),
            Field("username", "username"),
        ),
    ),
    "config_azure": Variant(
        "config_azure",
        "azure",
        schema.CloudConfigAzureModel,
        (
            Field("azure_region", "azureRegion"),
            Field("client_id", "clientId"),
            Field("client_secret", "clientSecret", "secret"),
            Field("cloud_type", "cloudType"),
            Field("cmdb_discovery", "configCmdbDiscovery", "onoff"),
            Field("import_existing", "importExisting"),
            Field("resource_group", "resourceGroup"),
            Field("rpc_mode", "rpcMode"),
            Field("storage_account", "storageAccount"),
            Field("subscriber_id", "subscriberId"),
            Field("tenant_id", "tenantId"),
        ),
    ),
    # The configuration keys are the ones the appliance's own AWS cloud form
    # submits and its Amazon services read (costingAccessKey,
    # costingSecretKey, useHostCredentials, stsAssumeRole, userDataLinux).
    "config_aws": Variant(
        "config_aws",
        "amazon",
        schema.CloudConfigAwsModel,
        (
            Field("access_key", "accessKey"),
            Field("api_proxy", "apiProxy"),
            Field("bypass_proxy", "bypassProxyForCloud", "onoff"),
            Field("change_management_config", "changeManagementConfig"),
            Field("cmdb_config", "cmdbConfig"),
            Field("cmdb_discovery", "configCmdbDiscovery", "onoff"),
            Field("config_management_id", "configManagementId"),
            Field("costing", "costing"),
            Field("costing_bucket", "costingBucket"),
            Field("costing_folder", "costingFolder"),
            Field("costing_key", "costingAccessKey"),
            Field("costing_report_name", "costingReportName"),
            Field("costing_secret", "costingSecretKey", "secret"),
            Field("credentials", "useHostCredentials"),
            Field("dark_mode_logo", "darkModeLogo"),
            Field("domain", "domain"),
            Field("ebs_encryption", "ebsEncryption"),
            Field("endpoint", "endpoint"),
            Field("guidance", "guidance"),
            Field("logo", "logo"),
            Field("network_mode", "networkMode"),
            Field("no_proxy", "noProxy"),
            Field("proxy", "proxy"),
            Field("region", "region"),
            Field("replication_provider", "replicationMode"),
            Field("role_arn", "stsAssumeRole"),
            Field("secret_key", "secretKey", "secret"),
            Field("timezone", "timezone"),
            Field("user_data", "userDataLinux"),
            Field("vdi_gateway", "vdiGateway"),
            Field("vpc", "vpc"),
        ),
    ),
}

# The typed block for each cloud type the module knows.
VARIANT_BY_TYPE = {variant.type_code: variant for variant in VARIANTS.values()}


def blank_to_none(value: Any) -> Any:
    """Morpheus keeps a cleared configuration key as an empty string; read it as unset."""
    return None if value == "" else value


def sub_option_supplied(raw_block: Dict[str, Any], field: Field) -> bool:
    """True when the task's value for a typed-block sub-option is to be applied.

    A value always is; a null only on a string sub-option, as its clear
    (the configuration map keeps a cleared key as the empty string).
    """
    if raw_block.get(field.name) is not None:
        return True

    return field.kind == "str" and field.name in raw_block


def is_set(value: Any) -> bool:
    """True when the playbook supplied the argument (an empty string counts as supplied)."""
    return value is not None


def as_dict(value: Any) -> Dict[str, Any]:
    """A copy of a free-form configuration value, or an empty dict when it is not a mapping."""
    return dict(cast(Dict[str, Any], value)) if isinstance(value, dict) else {}


def config_map(api_cloud: sdk_models.GetCloudsZone) -> Dict[str, Any]:
    """The cloud's configuration map as the appliance returned it.

    The SDK decodes it as whichever typed variant matched first (or a plain
    dict); the per-type models are incomplete, so the map is always flattened
    back to a dict, which keeps the undeclared keys as well.
    """
    cfg = unset_to_none(api_cloud.config)

    if cfg is None:
        return {}

    if isinstance(cfg, dict):
        return dict(cfg)

    return cfg.model_dump(by_alias=True)


def read_field(cfg: Dict[str, Any], field: Field) -> Any:
    """A configuration-map attribute in the module's terms, or None."""
    value = cfg.get(field.key)

    if field.kind == "secret":
        # Never readable: the appliance masks it (and adds a <key>Hash).
        return None

    if field.kind == "onoff":
        return to_bool(value)

    if isinstance(value, str) and value == MASKED:
        return None

    return blank_to_none(value)


def read_block_field(cfg: Dict[str, Any], variant: Variant, field: Field) -> Any:
    """A typed-block attribute in the module's terms, the documented default when never set.

    Morpheus leaves a configuration key that was never set out of the
    response altogether: a cloud created in the UI, or through the API
    without certificateProvider, reads back without the key and runs with the
    default (MORPH-16192). That default is what is reported, so a task
    stating it is not a change. A key that is present but blank was cleared
    and reads as unset.
    """
    if field.key not in cfg and field.kind != "secret":
        default = schema.ARGUMENT_SPEC[variant.name]["options"][field.name].get("default")

        if default is not None:
            return default

    return read_field(cfg, field)


def write_field(field: Field, value: Any) -> Any:
    """The wire value of a configuration-map attribute set in the playbook.

    None is a clear: Morpheus stores the empty string and reads it back as unset.
    """
    if field.kind == "onoff":
        return to_onoff(bool(value))

    return "" if value is None else value


def generic_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """The free-form view of a configuration map: without the common attributes
    reported at the top level, the masked secrets and their hashes."""
    lifted = {field.key for field in COMMON_CONFIG_FIELDS}
    out: Dict[str, Any] = {}

    for key, value in cfg.items():
        if key in lifted or key.endswith("Hash"):
            continue
        if isinstance(value, str) and value == MASKED:
            continue
        out[key] = value

    return out


def cloud_from_api(api_cloud: sdk_models.GetCloudsZone, want_group_id: Optional[int], include_raw: bool) -> CloudModel:
    """Map the SDK's cloud response model to the generated CloudModel.

    The typed configuration block for the cloud's type is always populated;
    the free-form ``config`` only when asked for (the playbook manages it or
    the type has no typed block).
    """
    cfg = config_map(api_cloud)
    zone_type = unset_to_none(api_cloud.zone_type)
    type_code = unset_to_none(zone_type.code) if zone_type is not None else None

    groups = [g.id for g in (api_cloud.groups or []) if g.id is not None]
    group_id: Optional[int] = None
    if want_group_id is not None and want_group_id in groups:
        group_id = want_group_id
    elif groups:
        group_id = groups[0]

    common: Dict[str, Any] = {}
    for field in COMMON_CONFIG_FIELDS:
        if field.key in cfg:
            common[field.name] = read_field(cfg, field)
        else:
            common[field.name] = None

    # The zone also carries some of these as properties; they are only
    # authoritative when the configuration map has never held the key.
    if "externalId" not in cfg:
        common["external_id"] = blank_to_none(unset_to_none(api_cloud.external_id))
    if "inventoryLevel" not in cfg:
        common["import_existing_vms"] = blank_to_none(unset_to_none(api_cloud.inventory_level))
    if "consoleKeymap" not in cfg:
        common["keyboard_layout"] = blank_to_none(unset_to_none(api_cloud.console_keymap))

    labels = unset_to_none(api_cloud.labels)
    backup_providers = unset_to_none(api_cloud.backup_providers)

    cloud = CloudModel(
        id=api_cloud.id,
        tenant_id=unset_to_none(api_cloud.account_id),
        group_id=group_id,
        name=api_cloud.name,
        cloud_type_code=type_code,
        code=blank_to_none(unset_to_none(api_cloud.code)),
        labels=sorted(labels) if labels is not None else [],
        location=blank_to_none(unset_to_none(api_cloud.location)),
        visibility=unset_to_none(api_cloud.visibility),
        enabled=unset_to_none(api_cloud.enabled),
        agent_install_mode=unset_to_none(api_cloud.agent_mode),
        auto_recover_power_state=unset_to_none(api_cloud.auto_recover_power_state),
        costing_mode=unset_to_none(api_cloud.costing_mode),
        guidance_mode=unset_to_none(api_cloud.guidance_mode),
        security_mode=unset_to_none(api_cloud.security_mode),
        default_datastore_sync_active=unset_to_none(api_cloud.default_datastore_sync_active),
        default_folder_sync_active=unset_to_none(api_cloud.default_folder_sync_active),
        default_network_sync_active=unset_to_none(api_cloud.default_network_sync_active),
        default_plan_sync_active=unset_to_none(api_cloud.default_plan_sync_active),
        default_pool_sync_active=unset_to_none(api_cloud.default_pool_sync_active),
        default_security_group_sync_active=unset_to_none(api_cloud.default_security_group_sync_active),
        # None when this appliance does not report them (before 9.0.2).
        backup_provider_ids=sorted(backup_providers) if backup_providers is not None else None,
        **common,
    )

    variant = VARIANT_BY_TYPE.get(type_code or "")

    if variant is not None:
        block = {field.name: read_block_field(cfg, variant, field) for field in variant.fields}
        setattr(cloud, variant.name, variant.model.from_dict(block))

    if include_raw or variant is None:
        cloud.config = generic_config(cfg)

    return cloud


def normalize_desired(desired: CloudModel) -> CloudModel:
    """Apply the playbook's clear-value conventions and canonical ordering."""
    for name in CLEARABLE_STRINGS:
        if getattr(desired, name) == "":
            setattr(desired, name, None)

    if desired.labels is not None:
        desired.labels = sorted(set(desired.labels))

    if isinstance(desired.config, dict):
        # The API's cleared form for a configuration key is the empty string;
        # a null would otherwise be sent as-is and never compare equal.
        desired.config = {key: ("" if value is None else value) for key, value in cast(Dict[str, Any], desired.config).items()}

    if desired.backup_provider_ids is not None:
        desired.backup_provider_ids = sorted(set(desired.backup_provider_ids))

    for variant in VARIANTS.values():
        block = getattr(desired, variant.name)
        if block is None:
            continue
        for field in variant.fields:
            if field.kind == "str" and getattr(block, field.name) == "":
                setattr(block, field.name, None)

    return desired


def cloud_result(cloud: CloudModel) -> Dict[str, Any]:
    """The RETURN payload: every readable attribute, never a secret."""
    data = cloud.to_dict(omit_none=False)

    for variant in VARIANTS.values():
        block = data.get(variant.name)
        if isinstance(block, dict):
            for name in variant.secrets:
                block.pop(name, None)

    return data


def drop_raw_secrets(result: Dict[str, Any]) -> None:
    """Remove free-form configuration values the appliance masks on read.

    A check-mode prediction would otherwise echo a secret in plain text;
    dropping the key matches what an apply reports, because the read-back
    drops masked values (generic_config).
    """
    cfg = result.get("config")

    if not isinstance(cfg, dict):
        return

    for key in [k for k in cfg if is_secret_key(k)]:
        del cfg[key]


class CloudManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params
        self.desired = normalize_desired(CloudModel.from_dict(module.params))
        module.clear_lists(self.desired, CLEARABLE_LISTS)
        self.tenant_id: Optional[int] = module.params.get("tenant_id")
        self.resend_secrets = module.params["update_secrets"] == "always"
        self.variant = self.selected_variant()
        self.manages_raw_config = is_set(module.params.get("config"))

        if self.manages_raw_config and not isinstance(self.desired.config, dict):
            module.fail_json(msg="config must be a mapping of configuration keys to values")

        # The free-form configuration the playbook manages (empty when it does not).
        self.raw_config: Dict[str, Any] = as_dict(self.desired.config) if self.manages_raw_config else {}

        # The lifted keys are managed through the top-level arguments; inside
        # config they would be compared against a view that drops them and
        # never converge.
        lifted = [field for field in COMMON_CONFIG_FIELDS if field.key in self.raw_config]
        if lifted:
            module.fail_json(
                msg="config cannot manage %s: use the matching argument (%s)"
                % (", ".join(f.key for f in lifted), ", ".join(f.name for f in lifted))
            )

        # The appliance derives *Hash keys from their secrets and the read
        # drops them, so they too would never converge.
        hash_keys = sorted(key for key in self.raw_config if key.endswith("Hash"))
        if hash_keys:
            module.fail_json(msg="config cannot manage %s: the API derives *Hash keys from their secrets" % ", ".join(hash_keys))

        # config is a raw argument, so Ansible's no_log heuristics never see
        # its values: register the secret-looking ones ourselves to keep them
        # out of the invocation echo and the logs (results are scrubbed
        # separately by drop_raw_secrets/mark_secrets).
        for key, value in self.raw_config.items():
            if is_secret_key(key) and isinstance(value, str) and value:
                module.no_log_values.add(value)

    @property
    def clouds(self) -> Clouds:
        return self.module.sdk.clouds

    def raw_block(self) -> Dict[str, Any]:
        """The given typed block as the task supplied it: sub-options it omitted are absent.

        Read from the raw arguments rather than ``params`` because Ansible
        fills the sub-options' documented defaults into ``params`` whenever
        the block is given; those apply when the cloud is created, not to
        the sub-options an update omits.
        """
        return as_dict(self.module.given(self.variant.name)) if self.variant is not None else {}

    def selected_variant(self) -> Optional[Variant]:
        """The typed configuration block the playbook gave, if any."""
        given = [name for name in VARIANTS if is_set(self.params.get(name))]

        if len(given) > 1:
            self.module.fail_json(msg="only one configuration block may be given, not %s" % ", ".join(given))

        return VARIANTS[given[0]] if given else None

    def desired_type_code(self) -> Optional[str]:
        """The cloud type implied by the playbook, checking it is consistent."""
        code = self.params.get("cloud_type_code")

        if self.variant is None:
            return code

        if code is not None and code != self.variant.type_code:
            self.module.fail_json(
                msg="%s configures a %r cloud; it cannot be combined with cloud_type_code %r" % (self.variant.name, self.variant.type_code, code)
            )

        return self.variant.type_code

    def includes_raw(self) -> bool:
        return self.manages_raw_config

    # -- lookup -------------------------------------------------------------

    def find(self) -> Optional[sdk_models.GetCloudsZone]:
        """Return the SDK cloud model for the targeted cloud, or None."""
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_id(self, cloud_id: int) -> Optional[sdk_models.GetCloudsZone]:
        try:
            response = self.clouds.get_clouds(id=cloud_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading cloud %s" % cloud_id):
                raise

        return self.cloud_object(response, cloud_id)

    def get(self, cloud_id: int) -> sdk_models.GetCloudsZone:
        """Return the SDK cloud model for an id that is known to exist."""
        with self.module.api_call("reading cloud %s" % cloud_id):
            response = self.clouds.get_clouds(id=cloud_id)

        return self.cloud_object(response, cloud_id)

    def cloud_object(self, response: sdk_models.GetCloudsResponse, cloud_id: int) -> sdk_models.GetCloudsZone:
        if response.zone is None:
            self.module.fail_json(msg="reading cloud %s: the API returned no cloud object" % cloud_id)

        return response.zone

    def find_by_name(self, name: str) -> Optional[sdk_models.GetCloudsZone]:
        with self.module.api_call("looking up cloud %r" % name):
            response = self.clouds.list_clouds(name=name, max=100)

        zones = response.zones or []

        # More exact-name matches than one page (an identically named cloud
        # in over 100 tenants): the right one may be missing, and "absent"
        # here would create a duplicate.
        meta = unset_to_none(response.meta)
        total = unset_to_none(meta.total) if meta is not None else None
        if total is not None and total > len(zones):
            self.module.fail_json(msg="looking up cloud %r: %d clouds match, more than one page; use id to select one" % (name, total))

        matches = [z for z in zones if z.name == name]

        # Names are unique per tenant the cloud is assigned to.
        if self.tenant_id is not None:
            matches = [z for z in matches if unset_to_none(z.account_id) == self.tenant_id]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up cloud %r: %d clouds match; use id or tenant_id to select one" % (name, len(matches)),
                ids=[z.id for z in matches],
            )

        match_id = matches[0].id

        if match_id is None:
            self.module.fail_json(msg="looking up cloud %r: the API returned a cloud without an id" % name)

        # The list entry is a summary; fetch the full object.
        return self.get(match_id)

    # -- tenancy ------------------------------------------------------------

    def check_visibility_allowed(self, what: str) -> None:
        """Fail before changing anything when a non-master tenant asks for visibility=public.

        Morpheus silently stores "private" for other tenants. Fails open when
        the caller's tenancy cannot be determined; the result is checked
        again after the change.

        Every API failure fails open, deliberately, including one that will
        fail the change itself a moment later (an appliance that stopped
        answering): the check is advisory, and the change is the operation
        that reports the failure, through api_call(), with the request that
        failed. It cannot be the first request to fail -- find() has reached
        the appliance by the time this runs -- so an unusable api_url, for
        one, never gets this far. Only a non-API exception, a programming
        error, propagates.
        """
        if self.desired.visibility != "public":
            return

        try:
            whoami = self.module.sdk.authentication.whoami()
        except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.warn(
                "%s: could not determine whether the tenant is the master tenant (%s); visibility will be checked after the change"
                % (what, self.module.describe_api_error(err))
            )
            return

        if not unset_to_none(whoami.is_master_account):
            self.module.fail_json(msg="%s: visibility 'public' requires the master tenant; this tenant can only create private clouds" % what)

    def check_visibility_applied(self, what: str, current: CloudModel) -> None:
        if self.desired.visibility == "public" and current.visibility != "public":
            self.module.fail_json(
                msg="%s: visibility 'public' requires the master tenant; Morpheus stored %r" % (what, current.visibility),
                cloud=cloud_result(current),
            )

    # -- comparison ---------------------------------------------------------

    def changes(self, current: CloudModel) -> Dict[str, Any]:
        """Top-level attributes the playbook sets to a value different from the appliance.

        A null on a clearable attribute is a value here (None, the cleared
        form); on any other attribute, and when omitted, the argument leaves
        the attribute alone.
        """
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not self.module.supplied(name, clearable=name in CLEARABLE):
                continue

            if name == "backup_provider_ids" and current.backup_provider_ids is None:
                # This appliance does not report them; nothing to compare against.
                continue

            if getattr(self.desired, name) != getattr(current, name):
                changed[name] = getattr(self.desired, name)

        return changed

    def block_changes(self, current: CloudModel) -> Dict[str, Any]:
        """Sub-options of the given typed block that differ from the appliance (secrets excluded).

        "Set" is judged on the raw block the task gave: a value, or -- for a
        string sub-option, which a null clears -- a null; the compared value
        is the normalised one (None for a clear, whether given as null or as
        the empty string). A null on an on/off sub-option leaves it alone.
        """
        if self.variant is None:
            return {}

        raw_block = self.raw_block()
        desired_block = getattr(self.desired, self.variant.name)
        current_block = getattr(current, self.variant.name)
        changed: Dict[str, Any] = {}

        for field in self.variant.fields:
            if field.kind == "secret" or not sub_option_supplied(raw_block, field):
                continue

            value = getattr(desired_block, field.name)

            if current_block is None or getattr(current_block, field.name) != value:
                changed[field.name] = value

        return changed

    def raw_changes(self, current: CloudModel, api_cfg: Dict[str, Any]) -> Dict[str, Any]:
        """Keys of the free-form config that differ from the appliance.

        A key the appliance masks cannot be compared; it counts as in sync
        unless secrets are being re-sent.
        """
        changed: Dict[str, Any] = {}
        current_cfg = as_dict(current.config)

        for key, value in self.raw_config.items():
            if api_cfg.get(key) == MASKED:
                if self.resend_secrets:
                    changed[key] = value
                continue

            if current_cfg.get(key) != value:
                changed[key] = value

        return changed

    def secret_updates(self) -> Dict[str, Any]:
        """The typed-block secrets to re-send (update_secrets=always only)."""
        if not self.resend_secrets or self.variant is None:
            return {}

        block = getattr(self.desired, self.variant.name)

        return {name: getattr(block, name) for name in self.variant.secrets if getattr(block, name) is not None}

    # -- payloads -----------------------------------------------------------

    def config_payload(self, block_values: Dict[str, Any], raw_values: Dict[str, Any], common_values: Dict[str, Any]) -> Dict[str, Any]:
        """The configuration map to send: typed block fields, free-form keys and the common attributes.

        A None value is a clear and goes out as the empty string, which
        Morpheus stores and reads back as unset.
        """
        cfg: Dict[str, Any] = {}

        if self.variant is not None:
            for name, value in block_values.items():
                field = self.variant.field(name)
                cfg[field.key] = write_field(field, value)

        cfg.update(raw_values)

        for field in COMMON_CONFIG_FIELDS:
            if field.name in common_values:
                cfg[field.key] = write_field(field, common_values[field.name])

        return cfg

    def zone_payload(self, values: Dict[str, Any]) -> Dict[str, Any]:
        """The zone (top-level) keys for a set of attribute values."""
        zone: Dict[str, Any] = {}

        for name, value in values.items():
            key = ZONE_KEYS.get(name)

            if key is None:
                continue

            if value is None:
                if name in NULLABLE_ZONE_KEYS:
                    zone[key] = None
                continue

            zone[key] = value

        return zone

    def create_payload(self, type_code: str) -> Dict[str, Any]:
        d = self.desired
        values = {name: getattr(d, name) for name in ZONE_KEYS if getattr(d, name) is not None}
        zone = self.zone_payload(values)

        zone["zoneType"] = {"code": type_code}
        zone["accountId"] = d.tenant_id

        if d.group_id is not None:
            zone["groupId"] = d.group_id

        if d.external_id is not None:
            zone["externalId"] = d.external_id

        block_values: Dict[str, Any] = {}
        if self.variant is not None:
            block = getattr(d, self.variant.name)
            block_values = {f.name: getattr(block, f.name) for f in self.variant.fields if getattr(block, f.name) is not None}

        raw_values: Dict[str, Any] = dict(self.raw_config)
        common_values = {f.name: getattr(d, f.name) for f in COMMON_CONFIG_FIELDS if getattr(d, f.name) is not None}

        zone["config"] = self.config_payload(block_values, raw_values, common_values)

        return {"zone": zone}

    def update_payload(self, current: CloudModel, changes: Dict[str, Any], block_changes: Dict[str, Any], raw_changes: Dict[str, Any]) -> Dict[str, Any]:
        """The PUT body: the name, the changed attributes and any secrets to re-send.

        The appliance merges the configuration map key by key, so only the
        changed keys are sent; an empty string clears one.
        """
        zone = self.zone_payload(changes)
        zone["name"] = changes.get("name", current.name)

        block_values = dict(block_changes)
        block_values.update(self.secret_updates())

        common_values = {name: value for name, value in changes.items() if name in {f.name for f in COMMON_CONFIG_FIELDS}}

        cfg = self.config_payload(block_values, raw_changes, common_values)

        if cfg:
            zone["config"] = cfg

        return {"zone": zone}

    # -- state handlers -----------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        api_cloud = self.find()

        if api_cloud is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="cloud %s not found; omit id to create a new cloud" % self.params["id"])

            return self.create()

        want_group = self.desired.group_id
        current = cloud_from_api(api_cloud, want_group, self.includes_raw())
        what = "updating cloud %r" % current.name

        if self.tenant_id is not None and current.tenant_id != self.tenant_id:
            self.module.fail_json(
                msg="cloud %r exists in tenant %s and cannot be moved to tenant %s (tenant_id is immutable)"
                % (current.name, current.tenant_id, self.tenant_id),
                cloud=cloud_result(current),
            )

        type_code = self.desired_type_code()

        if type_code is not None and current.cloud_type_code != type_code:
            self.module.fail_json(
                msg="cloud %r is a %r cloud; its type cannot be changed to %r%s"
                % (
                    current.name,
                    current.cloud_type_code,
                    type_code,
                    " (%s applies to %r clouds)" % (self.variant.name, self.variant.type_code) if self.variant is not None else "",
                ),
                cloud=cloud_result(current),
            )

        if want_group is not None and current.group_id != want_group:
            membership = "stays in group %s" % current.group_id if current.group_id is not None else "is not assigned to a group"
            self.module.warn("%s: the API ignores group_id on update; the cloud %s. Manage group membership with the group." % (what, membership))

        changes = self.changes(current)
        block_changes = self.block_changes(current)
        api_cfg = config_map(api_cloud)
        raw_changes = self.raw_changes(current, api_cfg)
        secret_updates = self.secret_updates()
        raw_secret_keys = [key for key in raw_changes if api_cfg.get(key) == MASKED]
        resending = bool(secret_updates) or bool(raw_secret_keys)

        if not changes and not block_changes and not raw_changes and not secret_updates:
            return {"changed": False, "cloud": cloud_result(current)}

        if "visibility" in changes:
            self.check_visibility_allowed(what)

        after = self.predicted(current, changes, block_changes, raw_changes)
        before_result = cloud_result(current)
        after_result = cloud_result(after)
        # Never echo a free-form secret in the prediction; mark_secrets then
        # re-adds opaque markers for the values this run re-sends.
        drop_raw_secrets(after_result)
        self.mark_secrets(before_result, after_result, list(secret_updates), raw_secret_keys)

        diff = {"before": before_result, "after": after_result}

        if self.module.check_mode:
            return {"changed": True, "cloud": after_result, "diff": diff}

        updated = self.update(current, changes, block_changes, raw_changes, resending)

        self.check_visibility_applied(what, updated)

        return {"changed": True, "cloud": cloud_result(updated), "diff": diff}

    def mark_secrets(self, before: Dict[str, Any], after: Dict[str, Any], secret_names: List[str], raw_keys: List[str]) -> None:
        """Show the write-only values a run re-sends in its diff, without revealing them."""
        for result, marker in ((before, "<unknown>"), (after, "<updated>")):
            if self.variant is not None and secret_names:
                block = result.get(self.variant.name)
                if not isinstance(block, dict):
                    block = result[self.variant.name] = {}
                for name in secret_names:
                    block[name] = marker

            if raw_keys:
                cfg = result.get("config")
                if not isinstance(cfg, dict):
                    cfg = result["config"] = {}
                for key in raw_keys:
                    cfg[key] = marker

    def predicted(self, current: CloudModel, changes: Dict[str, Any], block_changes: Dict[str, Any], raw_changes: Dict[str, Any]) -> CloudModel:
        """The cloud as it will read back after the update."""
        data = current.to_dict(omit_none=False)
        data.update(changes)

        if self.variant is not None and block_changes:
            block = dict(data.get(self.variant.name) or {})
            block.update(block_changes)
            data[self.variant.name] = block

        if raw_changes:
            raw = dict(data.get("config") or {})
            raw.update(raw_changes)
            data["config"] = raw

        return CloudModel.from_dict(data)

    def create(self) -> Dict[str, Any]:
        what = "creating cloud %r" % self.desired.name
        self.module.validate_create(self.desired.to_dict(), what)

        type_code = self.desired_type_code()

        if type_code is None:
            self.module.fail_json(msg="%s: cloud_type_code is required with a free-form config" % what)

        self.module.apply_create_defaults(self.desired)
        self.check_visibility_allowed(what)

        after = CloudModel.from_dict(self.desired.to_dict())
        after.cloud_type_code = type_code
        if after.labels is None:
            after.labels = []
        after_result = cloud_result(after)
        # The prediction matches what the apply reports: the appliance masks
        # these values, and the read-back drops them.
        drop_raw_secrets(after_result)
        diff = {"before": None, "after": after_result}

        if self.module.check_mode:
            return {"changed": True, "cloud": after_result, "diff": diff}

        payload = self.create_payload(type_code)

        with self.module.api_call(what):
            response = self.module.request_json("POST", "/api/zones", body=payload)

        created_id = ((response or {}).get("zone") or {}).get("id") if isinstance(response, dict) else None

        if created_id is None:
            self.module.fail_json(msg="%s: the API returned no cloud id" % what, response=response)

        api_created = self.get(created_id)
        created = cloud_from_api(api_created, self.desired.group_id, self.includes_raw())

        self.check_visibility_applied(what, created)

        # A create sends every configured secret: the typed block's, and any
        # free-form key the appliance masks on read.
        sent_config = payload["zone"]["config"]
        created_cfg = config_map(api_created)
        if self.block_secrets_in(sent_config) or any(created_cfg.get(key) == MASKED for key in self.raw_config):
            created.write_only_revision = int(time.time())

        return {"changed": True, "cloud": cloud_result(created), "diff": {"before": None, "after": cloud_result(created)}}

    def block_secrets_in(self, cfg: Dict[str, Any]) -> List[str]:
        """The typed-block secrets present in a configuration payload, by attribute name."""
        if self.variant is None:
            return []

        return [f.name for f in self.variant.fields if f.kind == "secret" and f.key in cfg]

    def update(self, current: CloudModel, changes: Dict[str, Any], block_changes: Dict[str, Any], raw_changes: Dict[str, Any], resending: bool) -> CloudModel:
        cloud_id = current.id

        if cloud_id is None:
            self.module.fail_json(msg="updating cloud %r: the API returned a cloud without an id" % current.name)

        payload = self.update_payload(current, changes, block_changes, raw_changes)

        with self.module.api_call("updating cloud %r" % current.name):
            self.module.request_json("PUT", "/api/zones/%d" % cloud_id, body=payload)

        updated = cloud_from_api(self.get(cloud_id), self.desired.group_id, self.includes_raw())

        if resending:
            updated.write_only_revision = int(time.time())

        return updated

    def ensure_absent(self) -> Dict[str, Any]:
        api_cloud = self.find()

        # The appliance removes clouds asynchronously; one it is still
        # removing is as good as gone.
        if api_cloud is None or unset_to_none(api_cloud.status) == "removing":
            return {"changed": False, "cloud": None}

        current = cloud_from_api(api_cloud, self.desired.group_id, self.includes_raw())

        if self.tenant_id is not None and current.tenant_id != self.tenant_id:
            self.module.fail_json(
                msg="cloud %r exists in tenant %s, not tenant %s; it was not deleted" % (current.name, current.tenant_id, self.tenant_id),
                cloud=cloud_result(current),
            )

        diff = {"before": cloud_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "cloud": cloud_result(current), "diff": diff}

        cloud_id = current.id

        if cloud_id is None:
            self.module.fail_json(msg="deleting cloud %r: the API returned a cloud without an id" % current.name)

        with self.module.api_call("deleting cloud %s" % cloud_id):
            self.clouds.remove_clouds(id=cloud_id, force=self.params["force"], remove_resources=self.params["remove_resources"])

        return {"changed": True, "cloud": cloud_result(current), "diff": diff}


def main() -> None:
    module = MorpheusModule(
        schema,
        extra_argument_spec={
            # A mode, not a secret: no_log is set explicitly so Ansible's
            # "*secret*" heuristic does not warn.
            "update_secrets": {"type": "str", "choices": ["on_create", "always"], "default": "on_create", "no_log": False},
            "force": {"type": "bool", "default": False},
            "remove_resources": {"type": "bool", "default": False},
        },
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    manager = CloudManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
