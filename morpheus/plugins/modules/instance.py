#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: instance
short_description: Manage Morpheus instances
version_added: 0.1.0
description:
  - Provision an instance in HPE Morpheus, or update an existing instance
    to match the task.
  - An existing instance is located by O(id) when given, otherwise by O(name).
    Names must match exactly, ignoring case. If several instances match, the task
    fails and lists their ids.
  - Creating an instance requires O(name), O(group_id), O(instance_type_id),
    O(layout_id), O(plan_id), O(network_interfaces) and exactly one
    configuration block - O(config_hvm), O(config_vmware), O(config_aws),
    O(config_azure), O(config_bmaas), or the free-form O(config). The module
    waits for the instance to finish provisioning (status C(running), or
    C(stopped) on a cloud that does not power new machines on).
  - For an existing instance only the arguments the task gives are compared,
    and only the sub-options a given block or list element sets. When they all
    match the read-back, the task reports no change.
  - An existing instance is changed in up to three steps, each only when
    something it carries differs - the instance update (O(name),
    O(description), O(instance_context), O(group_id), O(tags), O(labels)),
    the resize (O(plan_id), O(volumes), O(network_interfaces),
    O(service_plan_options)), then the environment variables (O(evars)).
    O(tags), O(labels), O(evars), O(volumes) and O(network_interfaces) are the
    complete set when given; an empty list clears O(tags), O(labels) and
    O(evars), as does V(null). Set O(description) to V(null) (or an empty
    string) to clear it.
  - A resize waits until the instance is back in the status it had (C(running)
    or C(stopped)). Volumes are matched to the existing ones by name, then one
    flagged O(volumes[].root_volume) that no name matched to the root volume,
    then an unnamed, unflagged one to the volume at its position - or, when
    that position is already taken, to the next data volume left - so a
    volume the task names, or flags as the root, is the same volume wherever
    the task lists it (the read-back has the root volume first), and a root
    volume the task leaves unidentified is refused rather than given to
    another entry. An existing volume can only grow (a smaller requested size
    is already satisfied), a volume left out is removed, and removing the
    root volume is refused.
    Interfaces are matched by position; an existing interface can change its
    network or interface type, one left out is removed. Morpheus does not
    report the type of a
    child (bond) interface, so there O(network_interfaces[].child_virtual_networks[].network_type_id)
    is sent when the interface is added and not compared afterwards.
  - Everything is checked before anything is written. A failure part-way
    through an update says what was already applied.
  - With O(state=absent) the instance is deleted through the instance API
    (with C(force), C(removeVolumes), C(releaseEIPs) and C(releaseFloatingIps)),
    after waiting (up to 10 minutes) while it is provisioning, restarting,
    resizing or cloning. The module waits until it is gone, then confirms its
    servers went with it, force-deleting any left behind. An instance that is
    not found is reported unchanged.
author:
  - Hewlett Packard Enterprise (@HPE)
options:
  state:
    description:
      - V(present) - the instance exists; its power state is left alone.
      - V(absent) - the instance does not exist.
      - V(running), V(stopped), V(suspended) - the instance exists, created as
        for V(present) when it is missing, and is in that power state. When its
        status differs, the module starts, stops or suspends its servers (from
        C(suspended), V(running) is a start) and waits within O(power_timeout)
        until the status is the one requested.
    type: str
    default: present
    choices:
      - present
      - absent
      - running
      - stopped
      - suspended
  wait_timeout:
    description:
      - Seconds to wait for provisioning, resizing or deletion to finish.
        With O(wait_for_ip_address), this also includes waiting for an IP
        address. One deadline covers the whole run.
      - The default is 45 minutes.
    type: int
    default: 2700
  power_timeout:
    description:
      - Seconds a power change (O(state=running), O(state=stopped) or
        O(state=suspended)) is given to reach its status, counted separately
        from O(wait_timeout). It also bounds the wait for a transition the
        instance is already in when the module finds it.
      - The default is 5 minutes.
    type: int
    default: 300
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.instance_gen
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - O(service_plan_options) applies only where the plan allows it - custom
    memory (O(service_plan_options.max_memory)) or custom cores
    (O(service_plan_options.max_cores), O(service_plan_options.cores_per_socket)).
    Otherwise Morpheus keeps the plan's own values and ignores the request, so
    a value other than the plan's own is refused before anything is written.
    When O(plan_id) changes, the given options are checked against the new
    plan and sent with the resize, even where they equal the current values,
    because the new plan would otherwise bring its own.
  - The option documentation in the C(hpe.morpheus.instance_gen) fragment and
    the return documentation come from the Terraform provider's schema and
    use some Terraform terms. Where an attribute "forces replacement", this
    module fails instead of deleting and recreating the instance.
  - Provision-time options (O(cloud_id), O(instance_type_id), O(layout_id),
    O(layout_size), O(host_name), O(server_uuid), O(user_group),
    O(network_domain_id)), the choice of configuration block and
    every sub-option of O(config_hvm), O(config_vmware), O(config_aws),
    O(config_azure) and O(config_bmaas) are refused when they differ from the
    existing instance - Morpheus applies them only when it provisions. On/off
    sub-options compare by meaning (V(on), V(true) and true are the same). A
    free-form
    O(config) that differs only produces a warning. O(ports) and
    O(task_set_id) are applied when the instance is created and never compared.
  - Morpheus silently ignores a O(server_uuid) already used by another server;
    the module checks after the create and fails, naming the instance it created.
  - A failure after the create request was accepted reports RV(instance.id);
    the instance exists and is not removed. A create request that gets no
    answer (a timeout, a dropped connection, a 5XX) may still have created
    the instance; the failure says whether one with the name exists after it.
  - An instance the lookup finds whose create did not succeed (status
    C(failed), C(denied) or C(cancelled)), or that is being removed
    (C(removing), C(pendingRemoval)), is not adopted - the task fails and says
    so. Remove it and re-run to create it again. One still being created
    (C(pending), awaiting approval included, C(provisioning) or C(finishing))
    is waited for within O(wait_timeout), as a new instance is, and then
    compared; check mode compares it as it is, or fails when it has no
    volumes or interfaces yet and the task gives them.
  - The resize cannot change an existing volume's name, root flag, storage
    type, datastore, storage profile or controller mount point, nor an
    existing interface's IP mode, IP address or IP pool; such a change is
    refused with the current and requested values, never ignored.
    O(volumes[].datastore_auto_selection) and O(volumes[].size_id) only apply
    to volumes being added.
  - A resize is planned against the instance's own volumes and interfaces.
    When the API returns none for a settled instance (no container, a server
    without them, or every volume filtered out as a CD drive, an external LUN
    or a RAID member) and the task gives O(volumes) or O(network_interfaces),
    the task fails rather than send each as new - a second root disk among
    them.
  - Changing O(network_interfaces) or O(service_plan_options) in place needs
    Morpheus 8.1.2 or later; on an older appliance the task fails before
    anything is written.
    When the appliance does not report its version, the module warns and
    sends the change.
  - When Morpheus refuses the instance delete, or the removal stops in an error
    status, the module warns and falls back to the server API. It stops and
    force-deletes each server behind the instance, with its resources and
    instances. On Morpheus 8.1.x that path can
    leave the virtual machine in the hypervisor; check it afterwards. A delete
    denied because the caller is not signed in or not allowed to delete the
    instance (HTTP 401 or 403) is reported as an error and never falls back.
  - A server is only ever force-deleted (by that fallback, or when one is left
    behind after the instance is gone) when it is a guest VM whose containers
    all belong to this instance. A hypervisor, a container host, a server
    carrying another instance's container, or one that cannot be read is left
    alone, and the module stops with an error naming the server and the
    reason. In the fallback every server is checked before any is deleted;
    after a normal delete, servers left behind are checked one at a time,
    each just before it is removed.
  - O(instance_context) accepts an environment's code or name, for example
    V(qa) or V(Test). The module sends and compares the code, which is what
    Morpheus stores. Using the name does not cause repeated changes.
  - With O(state=absent), provision-time options the task gives (for example
    O(cloud_id) or O(layout_id)) must match the instance found; otherwise the
    module refuses and deletes nothing. One O(wait_timeout) deadline covers the
    whole delete.
  - When Morpheus rejects a create with C(Invalid network), the error is
    followed by an explanation - which requested network is not selectable,
    which resource pool it belongs to against the one requested, and which
    networks Morpheus would accept for the cloud, group, layout and pool (or
    that the pool has none).
  - The integration tests exercise only O(config_hvm); the other configuration blocks are covered by unit tests only.
  - No live test can exercise the server force-delete fallback; it runs only when
    Morpheus refuses or fails an instance delete, which a live test cannot bring about on demand. Unit tests simulate it.
  - The values of environment variables with O(evars[].masked=true) are hidden
    from Ansible's logs and results; other values are shown. Set C(no_log) to
    true on the task to hide everything.
  - When Morpheus refuses to list the environment variables (HTTP 403 for a role
    without the permission, or 404 on an edition without them such as HPE VM
    Essentials), O(evars) is left alone with a warning. Any other failure to
    read them fails a task that gives O(evars).
  - With O(state=running), O(state=stopped) or O(state=suspended), an instance
    already in a transition (C(starting), C(stopping), C(suspending),
    C(restarting), C(resizing), C(cloning), C(restoring)) is waited for, within
    O(power_timeout), before its status is compared; one awaiting an approval
    or its removal is not touched. A start or a stop is fired from any other
    status, and Morpheus decides whether it can - a refusal fails the task at
    once. A suspend is fired from C(running) only, because Morpheus would mark
    a stopped instance suspended with its VM off and the next cloud sync would
    put it back, so the module refuses instead.
    The action acts on the instance's servers (the appliance's C(server=true)),
    so the VM itself is powered off or on, not just its service; for a
    container layout, whose server is the shared host, it acts on the service.
  - A start or a stop fails as soon as the instance settles on a status other
    than the one requested, or when O(power_timeout) runs out. Not every cloud
    supports suspending, and such a cloud does not refuse - Morpheus accepts
    the request and leaves the instance as it was, so a suspend there fails
    when O(power_timeout) runs out. After a start or a suspend the module
    compares the servers' power state - the hypervisor's answer - with the
    status. A disagreement fails a suspend, since nothing corrects a suspend
    that did not take, and is warned about after a start, which the next
    cloud sync corrects. A stop sets the power state with the status, so
    none is made after a stop.
  - The status the module compares is the appliance's view, which can lag the
    hypervisor by a cloud sync interval (5 minutes by default) after a host
    event - right after a host reboot, O(state=running) may find a stale
    C(running) and do nothing until the sync has run.
  - The power change runs after any create or update, with its own
    O(power_timeout). Check mode predicts it as RV(instance.status); it waits
    at most a minute for a transition under way - a create still in progress
    included - and then predicts from the status the transition ends in
    (C(starting) as C(running), say), or from the requested state when that
    is not known.
'''

EXAMPLES = r'''
- name: Provision an HVM instance
  hpe.morpheus.instance:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: web-01
    cloud_id: 3
    group_id: 1
    instance_type_id: 42
    layout_id: 120
    plan_id: 210
    config_hvm:
      resource_pool_id: pool-7
    network_interfaces:
      - network_id: 15
    volumes:
      - name: root
        root_volume: true
        size: 20
        datastore_auto_selection: auto
    labels: [web]
    tags:
      - name: owner
        value: platform
    wait_for_ip_address: true

- name: Re-run the same task - reports no change once the instance matches
  hpe.morpheus.instance:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: web-01
    cloud_id: 3
    group_id: 1
    instance_type_id: 42
    layout_id: 120
    plan_id: 210
    config_hvm:
      resource_pool_id: pool-7
    network_interfaces:
      - network_id: 15
    volumes:
      - name: root
        root_volume: true
        size: 20
        datastore_auto_selection: auto
    labels: [web]
    tags:
      - name: owner
        value: platform

- name: Make sure the instance is running, e.g. after a host reboot
  hpe.morpheus.instance:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: web-01
    state: running

- name: Stop it
  hpe.morpheus.instance:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: web-01
    state: stopped
'''

RETURN = r'''
instance:
  description:
    - The instance object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    cloud_id:
      description:
        - The Cloud ID to provision the instance onto.
      returned: success
      type: int
    compute_servers:
      description:
        - >-
          The IDs of the compute servers backing this instance. An instance has one compute server
          initially and gains more when scaled with hpe_morpheus_instance_node. These are the values
          to use with the affinity group resources' servers attribute.
      returned: success
      type: list
      elements: int
    config:
      description:
        - Configuration object. Settings vary by type.
      returned: success
      type: raw
    config_aws:
      description:
        - Configuration options for AWS instances.
      returned: success
      type: dict
      contains:
        availability_zone_id:
          description:
            - The id of the AWS zone to provision the instance in.
          returned: success
          type: str
        create_user:
          description:
            - Whether to create a user when provisioning the instance. The default is 'false'
          returned: success
          type: bool
        instance_profile:
          description:
            - The AWS IAM Profile to use for provisioning.
          returned: success
          type: str
        is_ec2:
          description:
            - Whether this instance is an EC2 instance. The default is 'false'.
          returned: success
          type: bool
        kms_key_id:
          description:
            - The AWS KMS Key ID to use for provisioning.
          returned: success
          type: str
        no_agent:
          description:
            - Whether to skip installing the Morpheus agent on the instance. The default is 'true'
          returned: success
          type: bool
        public_ip_type:
          description:
            - The type of public IP to associate with the instance.
          returned: success
          type: str
        resource_pool_id:
          description:
            - >-
              The id of the resource pool to provision into, optionally prefixed with 'pool-'. A
              resource pool group can be specified instead by prefixing its id with 'poolGroup-'.
          returned: success
          type: str
        security_groups:
          description:
            - >-
              a list of objects containing the ids of the AWS security groups to assign the instance
              to.
          returned: success
          type: list
          elements: dict
          contains:
            id:
              description:
                - id of the AWS security group to assign the instance to.
              returned: success
              type: str
    config_azure:
      description:
        - Configuration options for Azure instances.
      returned: success
      type: dict
      contains:
        availability_options:
          description:
            - The availability option for the instance (zone, set).
          returned: success
          type: str
        availability_set:
          description:
            - The availability set to use when availability_options is 'set'.
          returned: success
          type: str
        availability_zone:
          description:
            - The availability zone to use when availability_options is 'zone'.
          returned: success
          type: str
        azure_region:
          description:
            - The Azure region to provision the instance in.
          returned: success
          type: str
        azurefloating_ip:
          description:
            - Whether to assign a public IP to the instance (on, off).
          returned: success
          type: str
        azuresecurity_group_id:
          description:
            - The id of the Azure security group to assign the instance to.
          returned: success
          type: str
        boot_diagnostics:
          description:
            - Boot diagnostics setting (enable, enable_custom_storage).
          returned: success
          type: str
        create_user:
          description:
            - Whether to create a user when provisioning the instance.
          returned: success
          type: bool
        diagnostics_storage_account:
          description:
            - >-
              The diagnostics storage account to use when boot_diagnostics is
              'enable_custom_storage'.
          returned: success
          type: str
        os_guest_diagnostics:
          description:
            - OS guest diagnostics setting (on, off).
          returned: success
          type: str
        resource_pool_id:
          description:
            - >-
              The id of the Azure resource group to provision the instance in, can be prefixed with
              'pool-'. A resource pool group can be specified instead by prefixing its ID with
              'poolGroup-'.
          returned: success
          type: str
    config_bmaas:
      description:
        - Configuration options for HPE bare metal (BMaaS) instances.
      returned: success
      type: dict
      contains:
        create_user:
          description:
            - Whether to create a user when provisioning the bare metal instance.
          returned: success
          type: bool
        enforce_raid_boot_volume:
          description:
            - >-
              When enabled, provisioning fails if a RAID boot volume cannot be created. When
              disabled, provisioning falls back to a single disk if RAID1 is unavailable.
          returned: success
          type: bool
        image_id:
          description:
            - The id of the ISO virtual image to boot the bare metal instance from.
          returned: success
          type: int
        no_agent:
          description:
            - Whether to skip installing the Morpheus agent on the instance. The default is 'true'
          returned: success
          type: bool
        resource_pool_id:
          description:
            - >-
              The id of the resource pool to provision the bare metal instance in, can be prefixed
              with 'pool-'. A resource pool group can be specified instead by prefixing its ID with
              'poolGroup-'.
          returned: success
          type: str
        selected_hosts:
          description:
            - IDs of the bare metal host(s) to provision this workload on.
          returned: success
          type: list
          elements: int
    config_hvm:
      description:
        - Configuration options for HVM instances.
      returned: success
      type: dict
      contains:
        affinity_group_id:
          description:
            - >-
              The affinity group to place the instance into at provision time. Create-only: changing
              it replaces the instance.
            - >-
              On VMware the group must already contain at least one member. A vSphere DRS rule
              requires two virtual machines, so provisioning the first machine into an empty group
              produces a one-machine rule that vCenter rejects. The instance then fails at power on,
              and cannot be removed with terraform destroy because it never started.
            - >-
              On HVM an empty group is accepted, but placement is only enforced when the cluster has
              dynamic placement enabled.
          returned: success
          type: int
        create_user:
          description:
            - Whether to create a user when provisioning the instance. The default is 'false'
          returned: success
          type: bool
        image_id:
          description:
            - >-
              The id of the virtual image to provision the instance from. Overrides the image
              configured on the instance type layout, so it is only needed when the layout default
              is not the wanted image. Create-only: changing it replaces the instance.
          returned: success
          type: int
        kvm_host_id:
          description:
            - The id of the KVM host to use for provisioning.
          returned: success
          type: int
        nested_virtualization:
          description:
            - >-
              Enable nested virtualization on the instance. Can be a number of valid string values:
              "on", "off", "0", "1", "true", "false", "yes", "no", "". The default is "off".
          returned: success
          type: str
        no_agent:
          description:
            - Whether to skip installing the Morpheus agent on the instance. The default is 'true'
          returned: success
          type: bool
        resource_pool_id:
          description:
            - >-
              The resource pool to provision the instance into, as `pool-<id>`. For an HVM cluster
              this is the pool Morpheus created for the cluster: read it from the
              `hpe_morpheus_cluster` data source as `permissions.resource_pool.id`. That pool is
              attached to the cluster rather than to the cloud, so the cloud's resource-pool listing
              does not include it and `hpe_morpheus_resource_pool` cannot find it by name. A network
              belongs to the pool of the cluster it was discovered on; a pool that does not contain
              the requested network fails with `Invalid network`.
          returned: success
          type: str
        user_data:
          description:
            - >-
              Cloud-init user data for the virtual machine: cloud-config YAML (starting
              `#cloud-config`) or a plain script. Applied once, when the virtual machine is first
              provisioned, so changing it replaces the instance; use `lifecycle { ignore_changes }`
              to update the stored value for later clones without replacing the VM. Your `bootcmd`
              and `runcmd` entries run *before* the ones Morpheus generates (which install the
              agent), so `bootcmd` is the place for guest network fix-ups that must precede the
              agent install. Other keys are merged over the user data of the cloud, OS type, image,
              layout and type set; list values (for example `write_files`, `packages`) *replace*
              Morpheus's rather than append to them. All `runcmd` entries run as one shell script,
              so a failing command of yours stops Morpheus's: guard with `|| true` where a failure
              is acceptable. Morpheus trims the value, so wrap it in `trimspace()` to avoid a
              perpetual diff. Honoured by HVM; the generic `config` block carries `userData` for
              other clouds, where support depends on the appliance's cloud plugin.
          returned: success
          type: str
    config_vmware:
      description:
        - Configuration options for VMware instances.
      returned: success
      type: dict
      contains:
        affinity_group_id:
          description:
            - >-
              The affinity group to place the instance into at provision time. Create-only: changing
              it replaces the instance.
            - >-
              On VMware the group must already contain at least one member. A vSphere DRS rule
              requires two virtual machines, so provisioning the first machine into an empty group
              produces a one-machine rule that vCenter rejects. The instance then fails at power on,
              and cannot be removed with terraform destroy because it never started.
            - >-
              On HVM an empty group is accepted, but placement is only enforced when the cluster has
              dynamic placement enabled.
          returned: success
          type: int
        create_user:
          description:
            - Whether to create a user when provisioning the instance. The default is 'false'
          returned: success
          type: bool
        image_id:
          description:
            - >-
              The id of the virtual image to provision the instance from. Overrides the image
              configured on the instance type layout, so it is only needed when the layout default
              is not the wanted image. Create-only: changing it replaces the instance.
          returned: success
          type: int
        nested_virtualization:
          description:
            - >-
              Enable nested virtualization on the instance. Can be a number of valid string values:
              "on", "off", "0", "1", "true", "false", "yes", "no", "". The default is "off".
          returned: success
          type: str
        no_agent:
          description:
            - Whether to skip installing the Morpheus agent on the instance. The default is 'true'
          returned: success
          type: bool
        resource_pool_id:
          description:
            - >-
              The id of the resource pool to provision into, optionally prefixed with 'pool-'. A
              resource pool group can be specified instead by prefixing its id with 'poolGroup-'.
          returned: success
          type: str
        vmware_folder_id:
          description:
            - VMware folder external ID.
          returned: success
          type: str
    connection_info:
      description:
        - List of IP addresses to use when connecting to instance
      returned: success
      type: list
      elements: str
    container_id:
      description:
        - >-
          The container ID of the single container provisioned by this instance. Populated at create
          time and preserved across reads. Used internally to scope the server_uuid read-back to the
          owned container only.
      returned: success
      type: int
    description:
      description:
        - A description of the instance.
      returned: success
      type: str
    evars:
      description:
        - >-
          Environment variables for the instance. Each has a name and value, plus optional export
          (default true) and masked (default false). Variables can be added, changed and removed in
          place.
      returned: success
      type: list
      elements: dict
      contains:
        export:
          description:
            - >-
              Whether the variable is exported to the instance environment. Defaults to true when
              omitted.
          returned: success
          type: bool
        masked:
          description:
            - >-
              Whether the value is masked in the Morpheus UI and API. Defaults to false when
              omitted.
          returned: success
          type: bool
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
    group_id:
      description:
        - The Group ID to provision the instance into.
      returned: success
      type: int
    host_name:
      description:
        - >-
          The hostname of the instance. When not set, Morpheus derives the hostname from the
          instance name, so this value is also computed. Set it to make the instance name and
          hostname differ. The instance update API cannot modify the hostname, so changing it forces
          replacement.
      returned: success
      type: str
    id:
      description:
        - No description available.
      returned: success
      type: int
    instance_context:
      description:
        - Environment
      returned: success
      type: str
    instance_type_id:
      description:
        - The type of instance by id we want to fetch.
      returned: success
      type: int
    labels:
      description:
        - Organization labels (keywords) assigned to the instance.
      returned: success
      type: list
      elements: str
    layout_id:
      description:
        - >-
          The layout id for the instance type that you want to provision. i.e. single process or
          cluster
      returned: success
      type: int
    layout_size:
      description:
        - Apply a multiply factor of containers/vms within the instance.
      returned: success
      type: int
    name:
      description:
        - Name of the instance to be created.
      returned: success
      type: str
    network_domain_id:
      description:
        - The Network Domain ID to provision the instance into.
      returned: success
      type: int
    network_interfaces:
      description:
        - The networkInterfaces parameter is for network configuration.
        - >-
          The Options API "/api/options/zoneNetworkOptions?zoneId=5&provisionTypeId=10" can be used
          to see which options are available.
      returned: success
      type: list
      elements: dict
      contains:
        child_virtual_networks:
          description:
            - >-
              The child_virtual_networks parameter is for network configuration of child virtual
              networks. Note that this list cannot be empty, it can either not be specified in HCL
              or if specified must contain at least one element.
            - >-
              The Options API "/api/options/zoneNetworkOptions?zoneId=5&provisionTypeId=10" can be
              used to see which options are available.
          returned: success
          type: list
          elements: dict
          contains:
            id:
              description:
                - The id of the network interface
              returned: success
              type: int
            ip_address:
              description:
                - The ip address. Not applicable when using DHCP or IP Pools.
              returned: success
              type: str
            ip_mode:
              description:
                - >-
                  The mode for determining ip address. Can be 'static', 'dhcp' or ''. The default is
                  ''.
              returned: success
              type: str
            ip_pool:
              description:
                - id of the ip pool to be used with this network
              returned: success
              type: int
            name:
              description:
                - The name of the interface, e.g. 'eth0', 'eth1'
              returned: success
              type: str
            network_group_id:
              description:
                - >-
                  id of the network group to be used. Cannot be used with 'network_id', will be used
                  instead of 'network_id'
              returned: success
              type: int
            network_id:
              description:
                - id of the network to be used. This cannot be used with 'network_group_id'
              returned: success
              type: int
            network_type_id:
              description:
                - The id of the type of network interface
              returned: success
              type: int
            primary_interface:
              description:
                - Is this interface the 'primary interface'?
              returned: success
              type: bool
            subnet_id:
              description:
                - >-
                  id of the subnet to be used (required by some clouds, e.g. Azure). Cannot be used
                  with 'network_id' or 'network_group_id'.
              returned: success
              type: int
        id:
          description:
            - The id of the network interface
          returned: success
          type: int
        ip_address:
          description:
            - The ip address. Not applicable when using DHCP or IP Pools.
          returned: success
          type: str
        ip_mode:
          description:
            - The mode for determining ip address. Can be 'static', 'dhcp' or ''. The default is ''.
          returned: success
          type: str
        ip_pool:
          description:
            - id of the ip pool to be used with this network
          returned: success
          type: int
        name:
          description:
            - The name of the interface, e.g. 'eth0', 'eth1'
          returned: success
          type: str
        network_group_id:
          description:
            - >-
              id of the network group to be used. Cannot be used with 'network_id', will be used
              instead of 'network_id'
          returned: success
          type: int
        network_id:
          description:
            - id of the network to be used. This cannot be used with 'network_group_id'
          returned: success
          type: int
        network_type_id:
          description:
            - The id of the type of network interface
          returned: success
          type: int
        primary_interface:
          description:
            - Is this interface the 'primary interface'?
          returned: success
          type: bool
        subnet_id:
          description:
            - >-
              id of the subnet to be used (required by some clouds, e.g. Azure). Cannot be used with
              'network_id' or 'network_group_id'.
          returned: success
          type: int
    plan_id:
      description:
        - The id for the memory and storage option pre-configured within Morpheus.
      returned: success
      type: int
    ports:
      description:
        - The ports parameter is for port configuration.
        - >-
          The layout may have default ports, which are defined in node types, that are always
          configured. This parameter will be for additional custom ports to be opened.
        - >-
          Ports can only be set when the instance is created. Changing or removing them forces a new
          instance to be created.
      returned: success
      type: list
      elements: dict
      contains:
        load_balancer_protocol:
          description:
            - Enable a load balancer and set load balancer protocol. HTTP, HTTPS, or TCP.
          returned: success
          type: str
        name:
          description:
            - A name for the port.
          returned: success
          type: str
        port:
          description:
            - Port number.
          returned: success
          type: int
    server_uuid:
      description:
        - >-
          UUID to assign to the single server provisioned for this instance. Morpheus assigns UUIDs
          strictly by position; an instance provisions exactly one server (layout_size is always 1),
          so this is the only UUID that takes effect. Use hpe_morpheus_instance_node to set UUIDs on
          scaled nodes. A UUID already in use by another server is silently ignored by the API,
          which assigns a generated one instead; the provider detects that after create and fails
          the apply. Set at provision time only; changing it forces replacement.
      returned: success
      type: str
    service_plan_options:
      description:
        - >-
          Custom options for selected service plan - the supported options depend on the service
          plan selected
      returned: success
      type: dict
      contains:
        cores_per_socket:
          description:
            - >-
              The number of cores per socket to use for the instance. This is only applicable for
              certain service plans.
          returned: success
          type: int
        max_cores:
          description:
            - >-
              The maximum number of cores to use for the instance. This is only applicable for
              certain service plans.
          returned: success
          type: int
        max_memory:
          description:
            - >-
              The maximum amount of memory (in MB) to use for the instance. This is only applicable
              for certain service plans.
          returned: success
          type: int
    status:
      description:
        - >-
          The status of the instance (e.g. running, stopped, failed, unknown). The provider
          refreshes this on read, so an out-of-band deletion of the underlying VM - which Morpheus
          reports as "unknown" while retaining the instance record - surfaces as a change on the
          next plan.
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
    task_set_id:
      description:
        - The Workflow ID to execute.
      returned: success
      type: int
    user_group:
      description:
        - >-
          The id of the user group to associate with the instance. When create_user is enabled on
          the relevant config_* block, the user group's members can be created as users on the
          provisioned instance. The user group can only be set at provision time; changing it forces
          replacement of the instance.
      returned: success
      type: int
    volumes:
      description:
        - Logical Volume configuration to create additional LVs at provision time
      returned: success
      type: list
      elements: dict
      contains:
        actual_size:
          description:
            - The size in GB that Morpheus actually provisioned for this volume.
            - >-
              This can exceed `size`. A request smaller than the image's minimum disk is rejected
              outright, but a request that clears the minimum while falling short of the image's own
              size is rounded up to fit — so asking for 10GB with an image occupying a little over
              10GB yields an 11GB volume. `size` keeps the request; this reports what exists.
            - >-
              This is also where an out-of-band resize becomes visible: a disk grown outside
              Terraform is reflected here on the next refresh.
          returned: success
          type: int
        controller_mount_point:
          description:
            - >-
              The controller mount point specification for this volume in the format:
              "id:busNumber:typeId:unitNumber" For new storage controllers the id is passed as -1,
              so an example value would be: "-1:1:6:0" which translates to id: -1 (new), busNumber:
              1, storage controller type id: 6 (SCSI VMware Paravirtual), unit number: 0. The
              current list of storage controllers is returned for instances and servers for
              determining existing id values. Use /api/provision-types?code=vmware to see the
              available controllerTypes for vmware."
          returned: success
          type: str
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
            - The id for the LV configuration being created.
          returned: success
          type: int
        name:
          description:
            - Name/type of the LV being created.
          returned: success
          type: str
        root_volume:
          description:
            - If set to false then a non-root LV will be created.
          returned: success
          type: bool
        size:
          description:
            - Size of the LV to be created in GBs. Uses default from service plan.
            - >-
              This records the size that was *requested*. Morpheus rounds a request up when the
              image needs more room, in which case `actual_size` reports the volume that was really
              created and this attribute is left as the request; a difference between the two is
              normal and produces no plan diff. Note a request below the image's minimum disk is
              rejected rather than rounded. Lowering this below the size already provisioned has no
              effect, as the platform cannot shrink a disk in place.
          returned: success
          type: int
        size_id:
          description:
            - Can be used to select pre-existing LV choices from Morpheus.
          returned: success
          type: int
        storage_profile:
          description:
            - >-
              Storage profile code for the volume. The available codes depend on the provision type;
              query `/api/provision-types` to list the `storageProfiles` for a type. For example,
              KVM/HVM volumes use cache-mode profiles such as `"kvm-cache-none"` or
              `"kvm-cache-directsync"` (`/api/provision-types?code=kvm`).
          returned: success
          type: str
        storage_type_id:
          description:
            - Identifier for LV type
          returned: success
          type: int
    wait_for_ip_address:
      description:
        - >-
          When true, the provider waits after create or update until at least one container on the
          instance reports an IP address that is not a placeholder. On timeout, a warning is emitted
          and the apply continues — the instance provisioned successfully but the address is not
          yet available. The wait consumes the remaining budget of the create or update timeout.
      returned: success
      type: bool
'''

import copy
import time
from typing import Any, Dict, List, NoReturn, Optional, Set, Tuple, cast
from urllib.parse import quote

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_instance as mi
from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus_provisionhint as hint
from ansible_collections.hpe.morpheus.plugins.module_utils import version_check
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, may_have_been_acted_on
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import instance_gen as schema

InstanceModel = schema.InstanceModel

# Instances listed per page by the name lookup.
PAGE_SIZE = 100

# Options a null clears: the description goes out as null (as an empty
# string does), the complete-set lists as an empty list (as [] does). The
# volumes and network interfaces are complete sets too, but an instance
# always has some, so a null there is an omitted option.
CLEARABLE_STRINGS = ["description"]
CLEARABLE_LISTS = ["labels", "tags", "evars"]


class LookupUnreadable(Exception):
    """A page of the name lookup that is not a list of instances (mi.unreadable_list)."""


class InstanceModule(MorpheusModule):
    """MorpheusModule that, once the create request was accepted, names the instance in every failure.

    api_call() reports API failures through fail_json() itself, so this is
    the one place every failure after the POST passes through.
    """

    created_id: Optional[int] = None
    # Set while an existing instance is being changed: what is done so far, and the step under way.
    updating_id: Optional[int] = None
    applied: List[str] = []
    step: Optional[str] = None
    # Set while an instance is being deleted, so every failure names it and its servers.
    deleting_id: Optional[int] = None
    deleting_servers: List[int] = []

    def _log_invocation(self) -> None:
        """Hide the values of masked environment variables from the start-up log line.

        AnsibleModule.__init__ logs the invocation before any module code
        runs, sanitising it with ``no_log_values`` as it stands then, so the
        masked values are registered here, ahead of it (the runtime additions
        in InstanceManager only reach the result). evars.value is deliberately
        not ``no_log`` in the argument spec: Ansible hides a no_log value by
        replacing every occurrence of its text anywhere in the output, so a
        variable whose value is "1" would mangle the instance id 1234 and the
        name "prod-web-01".
        """
        for evar in self.params.get("evars") or []:
            if isinstance(evar, dict):
                value = cast(Dict[str, Any], evar).get("value")
                if evar.get("masked") and value:
                    self.no_log_values.add(value)

        super()._log_invocation()  # pylint: disable=protected-access

    def fail_json(self, msg: str, **kwargs: Any) -> NoReturn:
        created = getattr(self, "created_id", None)
        updating = getattr(self, "updating_id", None)

        if created is not None:
            msg = (
                "%s (instance %d was created and still exists: a re-run waits for it while it is pending, approval included, "
                "or provisioning, and refuses it if its create failed; remove it to start over)" % (msg, created)
            )
            kwargs.setdefault("instance", {"id": created})
        elif updating is not None:
            # A failure part-way through an update says what was already applied.
            applied = list(getattr(self, "applied", []))
            done = " and ".join(applied) if applied else "nothing was changed"
            msg = "instance %d: %s; %s failed: %s" % (updating, done, getattr(self, "step", None) or "the update", msg)
            kwargs.setdefault("instance", {"id": updating})
        elif getattr(self, "deleting_id", None) is not None:
            servers = list(getattr(self, "deleting_servers", []))
            deleting = cast(int, getattr(self, "deleting_id"))
            msg = "deleting instance %s (servers %s): %s" % (deleting, servers, msg)
            kwargs.setdefault("instance", {"id": deleting})
            kwargs.setdefault("server_ids", servers)

        super().fail_json(msg=msg, **kwargs)


def instance_result(data: Dict[str, Any]) -> Dict[str, Any]:
    """The RETURN payload: the read-back as the generated model has it."""
    return InstanceModel.from_dict(data).to_dict(omit_none=False)


class InstanceManager:
    def __init__(self, module: InstanceModule) -> None:
        self.module = module
        self.params = module.params
        self.deadline: Optional[float] = None

        for evar in self.params.get("evars") or []:
            if evar.get("masked") and evar.get("value"):
                module.no_log_values.add(evar["value"])

    def run_deadline(self) -> float:
        """The run's one O(wait_timeout) deadline, set by its first wait."""
        deadline = self.deadline

        if deadline is None:
            deadline = self.deadline = time.monotonic() + self.params["wait_timeout"]

        return deadline

    # -- validation -----------------------------------------------------------

    def validate(self) -> None:
        hvm = self.params.get("config_hvm")

        if hvm is not None and hvm.get("kvm_host_id") is not None and hvm.get("affinity_group_id") is not None:
            self.module.fail_json(msg=mi.HVM_HOST_AFFINITY_CONFLICT)

        problems = mi.check_constraints(self.params, schema.CONSTRAINTS)

        if problems:
            self.module.fail_json(msg="; ".join(problems))

    def variant_name(self) -> Optional[str]:
        return next((name for name in mi.VARIANTS if self.params.get(name) is not None), None)

    def given(self) -> Dict[str, Any]:
        """The root options the task gave, each reduced to the sub-options it gave.

        A null on a clearable option is its cleared form: the empty string for
        the description (put_payload sends it as null), the empty list for a
        complete-set list. A null anywhere else is an omitted option.
        """
        out: Dict[str, Any] = {}

        for name in schema.ARGUMENT_SPEC:
            value = self.params.get(name)
            raw = self.module.given(name)

            if value is None:
                if self.module.clears(name):
                    if name in CLEARABLE_STRINGS:
                        out[name] = ""
                    elif name in CLEARABLE_LISTS:
                        out[name] = []
                continue

            if raw is None:
                continue

            out[name] = mi.prune_to_given(value, raw)

        return out

    # -- reads ------------------------------------------------------------------

    def get_instance(self, instance_id: int) -> Optional[Dict[str, Any]]:
        """GET /api/instances/{id}; None on 404."""
        try:
            response = self.module.request_json("GET", "/api/instances/%d" % instance_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading instance %d" % instance_id):
                raise

        instance = mi.as_dict(mi.as_dict(response).get("instance"))

        if not instance:
            self.module.fail_json(msg="reading instance %d: the API returned no instance object" % instance_id)

        return instance

    def get_envs(self, instance_id: int) -> Optional[List[Any]]:
        """The user-defined environment variables; None (with a warning) when the endpoint is unavailable.

        Editions without the environmentVariables licence feature (HPE VM
        Essentials, 404), or a role without the permission (403), refuse the
        endpoint (mi.envs_unavailable). Any other failure -- including a 2xx
        answer that refuses with success: false or carries no envs list
        (mi.unreadable_list) -- fails a task that gives evars, which would
        otherwise pass as "nothing to change" or re-add every variable.
        """
        try:
            response = self.module.request_json("GET", "/api/instances/%d/envs" % instance_id)
        except Exception as err:  # noqa: BLE001 - only API failures are handled here
            if not self.module.is_api_error(err):
                raise

            if not mi.envs_unavailable(getattr(err, "status_code", None)) and self.module.supplied("evars", clearable=True):
                with self.module.api_call("reading the environment variables of instance %d" % instance_id):
                    raise

            self.module.warn("could not read the environment variables of instance %d: %s" % (instance_id, self.module.describe_api_error(err)))
            return None

        unreadable = mi.unreadable_list(response, "envs")

        if unreadable is not None:
            if self.module.supplied("evars", clearable=True):
                self.module.fail_json(msg="reading the environment variables of instance %d: %s" % (instance_id, unreadable))

            self.module.warn("could not read the environment variables of instance %d: %s" % (instance_id, unreadable))
            return None

        envs = mi.as_list(mi.as_dict(response).get("envs"))

        for env in envs:
            env = mi.as_dict(env)
            if env.get("masked") and isinstance(env.get("value"), str) and env["value"]:
                self.module.no_log_values.add(env["value"])

        return envs

    def find(self) -> Optional[Dict[str, Any]]:
        if self.params.get("id") is not None:
            return self.get_instance(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        with self.module.api_call("looking up instance %r" % name):
            try:
                matches = self.name_matches(name)
            except LookupUnreadable as err:
                self.module.fail_json(msg="looking up instance %r: %s" % (name, err))

        if not matches:
            return None

        if len(matches) > 1:
            ids = [m.get("id") for m in matches]
            self.module.fail_json(msg="looking up instance %r: %d instances have that name (ids %s); use id to select one" % (name, len(ids), ids), ids=ids)

        match_id = mi.to_int(matches[0].get("id"))

        if match_id is None:
            self.module.fail_json(msg="looking up instance %r: the API returned an instance without an id" % name)

        return self.get_instance(match_id)

    def name_matches(self, name: str) -> List[Dict[str, Any]]:
        """Walk every page of ?name= (an ilike match) and keep the exact ones.

        Raises what request_json() raises, and LookupUnreadable for a page
        that is not a list of instances: read as an empty page, it would pass
        for "not found". A caller that must not fail the module
        (created_anyway) can catch both.
        """
        matches: List[Dict[str, Any]] = []
        offset = 0

        while True:
            response = mi.as_dict(self.module.request_json("GET", "/api/instances", query={"name": name, "max": PAGE_SIZE, "offset": offset}))
            unreadable = mi.unreadable_list(response, "instances")

            if unreadable is not None:
                raise LookupUnreadable(unreadable)

            page = [mi.as_dict(i) for i in mi.as_list(response.get("instances"))]
            matches.extend(mi.exact_name_matches(page, name))
            offset += len(page)
            total = mi.to_int(mi.as_dict(response.get("meta")).get("total"))

            if not page or len(page) < PAGE_SIZE or (total is not None and offset >= total):
                return matches

    def read(self, instance: Dict[str, Any]) -> Dict[str, Any]:
        instance_id = cast(int, mi.to_int(instance.get("id")))

        return mi.instance_from_api(instance, self.get_envs(instance_id))

    def normalize_instance_context(self) -> None:
        """An environment's name given as instance_context becomes the code Morpheus stores (mi.environment_code).

        Create and update both send, and compare with, the code. Without the
        list of environments (the endpoint failed or is not permitted) the
        value is sent and compared as given, as before.
        """
        value = self.params.get("instance_context")

        if not value:
            return

        try:
            response = self.module.request_json("GET", "/api/environments", query={"max": 1000})
        except Exception:  # noqa: BLE001 - without the list the value is used as given
            return

        self.params["instance_context"] = mi.environment_code(value, mi.as_dict(response).get("environments"))

    # -- present ------------------------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        self.validate()
        self.normalize_instance_context()
        found = self.find()

        if found is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="instance %d does not exist; omit id to create it" % self.params["id"])

            return self.create()

        return self.check_existing(found)

    def settle(self, instance: Dict[str, Any]) -> Dict[str, Any]:
        """The instance the lookup found, ready to compare.

        One whose create did not succeed, or that is being removed, is refused
        rather than adopted: a re-run after a failed create must not report the
        failed instance unchanged. One still being created -- pending (approval
        included), provisioning or finishing -- is waited for within the run's
        deadline, as a new instance is; check mode compares it as it is.
        """
        instance_id = mi.to_int(instance.get("id"))
        status = instance.get("status")
        what = "instance %s (%s)" % (instance_id, instance.get("name"))

        if status in mi.ADOPT_REFUSED_STATUSES:
            message = instance.get("statusMessage") or "no status message"
            self.module.fail_json(
                msg="%s is in status %r: %s. Its create did not succeed, so the module does not adopt it; "
                "remove it (state=absent), then re-run to create it again" % (what, status, message),
                status=status,
                status_message=instance.get("statusMessage"),
                instance={"id": instance_id},
            )

        if status in mi.REMOVING_STATUSES:
            self.module.fail_json(
                msg="%s is being removed (status %r); re-run once it is gone to create it again" % (what, status),
                status=status,
                instance={"id": instance_id},
            )

        if status not in mi.CREATING_STATUSES or instance_id is None:
            return instance

        if self.module.check_mode:
            self.module.warn("%s is still being created (status %r); check mode compares it as it is now" % (what, status))
            return instance

        deadline = self.run_deadline()
        settled = self.wait_until_provisioned(instance_id, deadline)

        if self.params.get("wait_for_ip_address"):
            settled = self.wait_for_ip(instance_id, deadline, settled)

        return settled

    def check_existing(self, instance: Dict[str, Any]) -> Dict[str, Any]:
        instance = self.settle(instance)
        current = self.read(instance)
        desired = self.given()
        comparison = mi.compare(desired, current, mi.as_dict(instance.get("config")), mi.instance_variant(instance))
        what = "instance %s (%s)" % (current.get("id"), current.get("name"))

        if comparison.refused:
            details = "; ".join(
                "%s can't be changed after the instance is created (current %r, requested %r)" % (name, have, want)
                for name, have, want in comparison.refused
            )
            self.module.fail_json(
                msg="%s: %s; the module does not recreate instances" % (what, details),
                instance=instance_result(current),
            )

        if comparison.config_keys:
            self.module.warn(
                "%s: config differs from the instance at %s; config is applied only when the instance is created"
                % (what, ", ".join(sorted(comparison.config_keys)))
            )

        # Nothing to match the task's volumes or interfaces against: the resize
        # would add each as new, the root disk among them (mi.RESIZE_COLLECTIONS).
        unmatched = mi.unmatched_collections(desired, current)
        if unmatched:
            labels = " and ".join(label for label, count in unmatched)
            status = instance.get("status")
            # Check mode compares an instance still being created as it is
            # (settle() does not wait then); one without its disks yet cannot be.
            if status in mi.CREATING_STATUSES:
                self.module.fail_json(
                    msg="%s is still being created (status %r), so its %s cannot be compared yet; re-run without check mode to wait for it"
                    % (what, status, labels),
                    status=status,
                    instance=instance_result(current),
                )
            details = "; ".join("the API returned no %s for the instance, while the task gives %d" % (label, count) for label, count in unmatched)
            self.module.fail_json(msg="%s: %s; refusing to plan a resize that would add them as new" % (what, details), instance=instance_result(current))

        plan = mi.plan_update(desired, current)

        # Every refusal before any write.
        if plan.refused:
            details = "; ".join(
                "%s can't be changed on an existing instance (current %r, requested %r)" % (name, have, want) for name, have, want in plan.refused
            )
            self.module.fail_json(msg="%s: %s; the module does not recreate instances" % (what, details), instance=instance_result(current))

        self.check_in_place_resize(what, plan.resize_fields, current)

        before = instance_result(current)

        if "service_plan_options" in plan.resize_fields:
            target_plan = desired["plan_id"] if "plan_id" in plan.resize_fields else current.get("plan_id")
            self.check_plan_options(what, target_plan, desired.get("service_plan_options"))

        if plan.empty():
            return {"changed": False, "instance": before}

        if self.module.check_mode:
            after = instance_result(mi.predicted_after(desired, current, plan))
            return {"changed": True, "instance": after, "diff": {"before": before, "after": after}}

        final = self.update(instance, current, plan)
        result = instance_result(final)

        return {"changed": True, "instance": result, "diff": {"before": before, "after": result}}

    def update(self, instance: Dict[str, Any], current: Dict[str, Any], plan: mi.UpdatePlan) -> Dict[str, Any]:
        """Apply a planned update: the instance PUT, the resize, the variables, then the IP wait and read-back."""
        instance_id = cast(int, current.get("id"))
        deadline = self.run_deadline()
        module = self.module
        module.updating_id = instance_id
        module.applied = []

        if plan.put is not None:
            module.step = "the instance update"
            with module.api_call("updating instance %d" % instance_id):
                echo = module.request_json("PUT", "/api/instances/%d" % instance_id, plan.put)
            # A 200 can still be a refusal: never report it as an update.
            refused = mi.refusal(echo)
            if refused is not None:
                module.fail_json(msg="updating instance %d: Morpheus refused: %s" % (instance_id, refused))
            module.applied.append("%s updated" % " and ".join(plan.put_fields))

        if plan.resize is not None:
            module.step = "the resize"
            target = mi.resize_wait_target(instance.get("status"))
            with module.api_call("resizing instance %d" % instance_id):
                echo = module.request_json("PUT", "/api/instances/%d/resize" % instance_id, plan.resize)
            # A refused resize never starts: fail now rather than wait out the deadline.
            refused = mi.refusal(echo)
            if refused is not None:
                module.fail_json(msg="resizing instance %d: Morpheus refused: %s" % (instance_id, refused))
            self.wait_for_resize(instance_id, target, deadline)
            module.applied.append("resized (%s)" % ", ".join(plan.resize_fields))

        if not plan.evars.empty():
            module.step = "updating the environment variables"
            # apply_evars records each write in module.applied as it succeeds.
            self.apply_evars(instance_id, plan.evars)

        if self.params.get("wait_for_ip_address"):
            module.step = "waiting for an IP address"
            self.wait_for_ip(instance_id, deadline, instance)

        module.step = "reading the instance back"
        latest = self.get_instance(instance_id)

        if latest is None:
            module.fail_json(msg="the instance disappeared")

        final = self.read(latest)
        module.updating_id = None

        return final

    def wait_for_resize(self, instance_id: int, target: str, deadline: float) -> None:
        """Wait until the instance is back in the status it had (running or stopped), as on create otherwise."""

        def check() -> Tuple[bool, Dict[str, Any]]:
            latest = self.get_instance(instance_id)

            if latest is None:
                self.module.fail_json(msg="the instance disappeared while it was resizing")

            done, failed = mi.resize_status(latest.get("status"), target)

            if failed:
                self.module.fail_json(
                    msg="status %r: %s" % (latest.get("status"), latest.get("statusMessage") or "no status message"),
                    status=latest.get("status"),
                    status_message=latest.get("statusMessage"),
                )

            return done, latest

        done, latest = self.poll(deadline, mi.STATUS_POLL_INTERVAL, check)

        if not done:
            self.module.fail_json(
                msg="the instance did not return to %r within %d seconds (status %r)" % (target, self.params["wait_timeout"], latest.get("status")),
                status=latest.get("status"),
            )

    def apply_evars(self, instance_id: int, diff: mi.EvarsDiff) -> None:
        """applyEvarsUpdate: delete the ones to re-create, add or update, then remove; each judged by its 2xx status.

        Each write is recorded in module.applied as soon as it succeeds, so a
        failure part-way says exactly which variables were already deleted or
        written (a re-created variable is gone between its delete and the add).
        """
        for entry in diff.recreate:
            self.delete_evar(instance_id, entry["name"])
            self.module.applied.append("environment variable %r deleted to re-create it" % entry["name"])

        upserts = diff.upsert + diff.recreate

        if upserts:
            what = "adding or updating %d environment variable(s) of instance %d" % (len(upserts), instance_id)
            echo = self.envs_write("POST", "/api/instances/%d/envs" % instance_id, {"envs": upserts}, what)

            # A refused add must not be recorded as done (any re-created
            # variable was already deleted above, and is recorded as such).
            refused = mi.refusal(echo)
            if refused is not None:
                self.module.fail_json(msg="%s: Morpheus refused: %s" % (what, refused))
            self.module.applied.append("environment variable(s) %s added or updated" % ", ".join(repr(e["name"]) for e in upserts))

        for name in diff.remove:
            self.delete_evar(instance_id, name)
            self.module.applied.append("environment variable %r removed" % name)

    def delete_evar(self, instance_id: int, name: str) -> None:
        what = "removing environment variable %r from instance %d" % (name, instance_id)
        echo = self.envs_write("DELETE", "/api/instances/%d/envs/%s" % (instance_id, quote(name, safe="")), None, what)

        # A 2xx is the signal, but a decoded success:false is a refusal (MORPH-17987).
        if isinstance(echo, dict) and cast(Dict[str, Any], echo).get("success") is False:
            self.module.fail_json(msg="%s: the API refused: %s" % (what, cast(Dict[str, Any], echo).get("msg") or "no message"))

    # -- power state ----------------------------------------------------------------

    def ensure_power(self, result: Dict[str, Any], target: str) -> Dict[str, Any]:
        """After ensure_present(): bring the instance to ``target`` (running, stopped, suspended).

        No action when the status is the target already, otherwise start, stop or
        suspend (mi.POWER_ACTIONS) the instance's servers and wait, within
        O(power_timeout), until the target status is reached. A transition
        already under way (mi.POWER_TRANSITIONAL_STATUSES) is waited out first;
        an instance awaiting an approval or its removal (mi.POWER_HELD_STATUSES)
        is not touched.
        """
        module = self.module
        before_power = result["instance"]
        instance_id = mi.to_int(before_power.get("id"))
        diff_before = result["diff"]["before"] if "diff" in result else before_power

        if module.check_mode:
            # A predicted create: the instance is made in the target state.
            if instance_id is None:
                after = dict(before_power, status=target)
                return {"changed": True, "instance": after, "diff": {"before": diff_before, "after": after}}

            # The real run waits a transition out before comparing, so the
            # prediction does too (GETs only) -- but briefly: past
            # mi.CHECK_MODE_TRANSITION_WAIT the change is predicted from the
            # target and the unresolved transition is reported.
            current = before_power
            if before_power.get("status") in mi.POWER_TRANSITIONAL_STATUSES or before_power.get("status") in mi.CREATING_STATUSES:
                module.step = "waiting for the transition under way"
                bound = time.monotonic() + min(self.params["power_timeout"], mi.CHECK_MODE_TRANSITION_WAIT)
                settled, current = self.wait_out_transition(cast(int, instance_id), bound, fail=False)

                if not settled:
                    # Predicted from the status the transition ends in, so the
                    # guards and the comparison below see what the real run
                    # would; one with no known end is predicted from the target.
                    assumed = mi.TRANSITION_ENDS.get(cast(str, current.get("status")))
                    waited = min(self.params["power_timeout"], mi.CHECK_MODE_TRANSITION_WAIT)
                    module.warn(
                        "the instance was still %r after %d seconds; the prediction assumes the transition completes%s"
                        % (current.get("status"), waited, "" if assumed is None else " (status %r)" % assumed)
                    )

                    if assumed is None:
                        after = dict(before_power, status=target)
                        return {"changed": True, "instance": after, "diff": {"before": diff_before, "after": after}}

                    current = dict(current, status=assumed)

            self.refuse_held(current)
            self.refuse_suspend(current, target)

            if mi.power_action(current.get("status"), target) is None:
                if current is before_power:
                    return result
                after = self.power_read_back(current, before_power)
                result = dict(result, instance=after)
                if "diff" in result:
                    result["diff"] = dict(result["diff"], after=after)
                return result

            after = dict(before_power, status=target)
            return {"changed": True, "instance": after, "diff": {"before": diff_before, "after": after}}

        instance_id = cast(int, instance_id)
        # The power step has its own, shorter deadline: a stuck transition or
        # an action that never takes fails in minutes, not the create wait.
        deadline = time.monotonic() + self.params["power_timeout"]
        module.updating_id = instance_id
        # What ensure_present() applied is kept for a failure message here; a
        # create records nothing itself, so it is named.
        if result.get("changed") and not module.applied:
            module.applied = ["the instance was created"]
        module.step = "waiting for the transition under way"
        # The wait fails the task itself when the deadline passes.
        current = self.wait_out_transition(instance_id, deadline)[1]
        self.refuse_held(current)
        self.refuse_suspend(current, target)
        action = mi.power_action(current.get("status"), target)

        if action is None:
            module.updating_id = None

            # Already there. ensure_present() may have read the instance
            # mid-transition (found 'starting', 'running' by now): the report
            # is then the instance as the wait left it, not the stale read.
            # Nothing was fired, so changed stays ensure_present()'s.
            if current.get("status") == before_power.get("status"):
                return result

            after = self.power_read_back(current, before_power)
            result = dict(result, instance=after)
            if "diff" in result:
                result["diff"] = dict(result["diff"], after=after)
            return result

        # server=true acts on the VM; without it the appliance only stops or
        # starts the service (node types with start/stop scripts never power
        # off). A container layout's "server" is the shared Docker host, so
        # there it is left out, as the UI does.
        query = {"server": "true"} if self.power_acts_on_server(current) else None
        module.step = "the %s action" % action
        what = "%s instance %d (status %r, state %s)" % (action, instance_id, current.get("status"), target)
        with module.api_call(what):
            echo = module.request_json("PUT", "/api/instances/%d/%s" % (instance_id, action), query=query)
        # A 200 can still be a refusal, nested under results[<id>]: never wait
        # out the deadline for it.
        refused = mi.power_refusal(echo, instance_id)
        if refused is not None:
            module.fail_json(msg="%s: Morpheus refused: %s" % (what, refused), status=current.get("status"))

        module.step = "waiting for status %r" % target
        self.wait_for_power(instance_id, target, action, deadline)
        latest = self.get_instance(instance_id)

        if latest is None:
            module.fail_json(msg="the instance disappeared")

        # The status is Morpheus's bookkeeping, set once it has processed the
        # action; the servers' power state is the hypervisor's answer to a
        # start or a suspend (a stop sets it with the status, so after a stop
        # the two cannot disagree -- see mi.POWER_STATES). For a container
        # layout the action was the service's, and the shared host staying on
        # is the expected outcome, not a mismatch.
        mismatch = mi.power_state_mismatch(latest, target) if query is not None and action != "stop" else None
        if mismatch is not None:
            # Nothing corrects a suspend that did not take: the sync acts only
            # on a power-state change, and the status never leaves 'suspended'
            # by itself -- so for a suspend the disagreement is the failure.
            # After a start the next sync puts the status back, and on clouds
            # other than KVM the power state can lag it, so that is a warning.
            if target == "suspended":
                module.fail_json(msg="%s: %s; the suspend did not take" % (what, mismatch), status=latest.get("status"))
            module.warn("%s: %s; the next cloud sync may revert the status" % (what, mismatch))

        after = self.power_read_back(latest, before_power)
        module.updating_id = None

        return {"changed": True, "instance": after, "diff": {"before": diff_before, "after": after}}

    def refuse_held(self, current: Dict[str, Any]) -> None:
        """Fail before any action on an instance awaiting an approval or its removal."""
        status = current.get("status")

        if status in mi.POWER_HELD_STATUSES:
            self.module.fail_json(
                msg="instance %s is %r; its power state is not changed while that is pending" % (current.get("id"), status),
                status=status,
            )

    def refuse_suspend(self, current: Dict[str, Any], target: str) -> None:
        """Fail before a suspend of anything but a running instance.

        Morpheus accepts the suspend of a stopped instance and marks it
        suspended with the VM off; the next cloud sync puts it back to
        stopped, and the task would do it again every run.
        """
        status = current.get("status")

        if target == "suspended" and status not in ("running", "suspended"):
            self.module.fail_json(
                msg="instance %s is %r; only a running instance can be suspended" % (current.get("id"), status),
                status=status,
            )

    def power_acts_on_server(self, instance: Dict[str, Any]) -> bool:
        """Whether the power action takes server=true: every layout but a container one.

        The layout's provision type says (GET /api/provision-types/{id},
        hostType); failing to learn it fails the task rather than guess at
        powering a shared host off.
        """
        raw_layout = instance.get("layout")
        layout: Dict[str, Any] = raw_layout if isinstance(raw_layout, dict) else {}
        provision_type_id = mi.to_int(layout.get("provisionTypeId"))

        if provision_type_id is None:
            self.module.fail_json(
                msg="instance %s: its layout names no provision type, so whether the power action may take server=true is unknown"
                % instance.get("id")
            )

        with self.module.api_call("reading provision type %d (to tell a VM layout from a container one)" % provision_type_id):
            response = self.module.request_json("GET", "/api/provision-types/%d" % provision_type_id)

        provision_type = response.get("provisionType") if isinstance(response, dict) else None
        host_type = provision_type.get("hostType") if isinstance(provision_type, dict) else None

        if not isinstance(host_type, str) or not host_type:
            self.module.fail_json(msg="provision type %d reports no hostType, so whether the power action may take server=true is unknown" % provision_type_id)

        return host_type != mi.CONTAINER_HOST_TYPE

    def power_read_back(self, latest: Dict[str, Any], before_power: Dict[str, Any]) -> Dict[str, Any]:
        """The RETURN instance after the power step, from the GET ``latest``.

        Create-only values the read-back does not carry (ports, task_set_id,
        wait_for_ip_address) are kept as ensure_present() reported them.
        """
        final = self.read(latest)

        for key in ("ports", "task_set_id", "wait_for_ip_address"):
            if before_power.get(key) is not None:
                final[key] = before_power[key]

        return instance_result(final)

    def wait_out_transition(self, instance_id: int, deadline: float, fail: bool = True) -> Tuple[bool, Dict[str, Any]]:
        """(settled, instance) once the instance is out of any transition Morpheus is carrying out.

        A create still under way counts as one: the real run has waited it out
        in settle() already, check mode has not, and its prediction should be
        of the instance the create leaves. Past ``deadline`` the task fails, or
        -- with ``fail`` False, for check mode's bounded wait -- the
        still-transitional instance is returned.
        """

        def check() -> Tuple[bool, Dict[str, Any]]:
            latest = self.get_instance(instance_id)

            if latest is None:
                self.module.fail_json(msg="the instance disappeared")

            status = latest.get("status")

            return status not in mi.POWER_TRANSITIONAL_STATUSES and status not in mi.CREATING_STATUSES, latest

        done, latest = self.poll(deadline, mi.STATUS_POLL_INTERVAL, check)

        if not done and fail:
            self.module.fail_json(
                msg="the instance was still in status %r after %d seconds (power_timeout)" % (latest.get("status"), self.params["power_timeout"]),
                status=latest.get("status"),
            )

        return done, latest

    def wait_for_power(self, instance_id: int, target: str, action: str, deadline: float) -> None:
        """Poll until the instance reports ``target``; fail once it has settled elsewhere.

        "Settled" is two consecutive polls on the same non-target status: a
        single reading can be transient (a multi-container instance reads
        'warning' while one container is still starting; the sync can touch a
        'stopping' instance), and a second poll five seconds later costs little.
        """
        elsewhere: List[Optional[str]] = []

        def check() -> Tuple[bool, Dict[str, Any]]:
            latest = self.get_instance(instance_id)

            if latest is None:
                self.module.fail_json(msg="the instance disappeared while changing its power state")

            status = latest.get("status")
            done, failed = mi.power_status(status, target, action)

            if not failed:
                elsewhere.clear()
                return done, latest

            elsewhere.append(status)

            if len(elsewhere) < 2 or elsewhere[-1] != elsewhere[-2]:
                return False, latest

            self.module.fail_json(
                msg="the %s did not take: the instance settled on status %r, not %r%s"
                % (action, status, target, ": %s" % latest.get("statusMessage") if latest.get("statusMessage") else ""),
                status=status,
                status_message=latest.get("statusMessage"),
            )

        done, latest = self.poll(deadline, mi.STATUS_POLL_INTERVAL, check)

        if not done:
            self.module.fail_json(
                msg="the instance did not reach %r within %d seconds (power_timeout; status %r)" % (target, self.params["power_timeout"], latest.get("status")),
                status=latest.get("status"),
            )

    # -- absent ---------------------------------------------------------------------

    def ensure_absent(self) -> Dict[str, Any]:
        found = self.find()

        if found is None:
            return {"changed": False, "instance": None}

        # Variables are not needed to delete, and their endpoint may be unlicensed.
        current = mi.instance_from_api(found, None)
        what = "instance %s (%s)" % (current.get("id"), current.get("name"))
        comparison = mi.compare(self.given(), current, mi.as_dict(found.get("config")), mi.instance_variant(found))

        # A selector that does not match the instance found never deletes it.
        if comparison.refused:
            details = "; ".join("%s is %r, the task gives %r" % (name, have, want) for name, have, want in comparison.refused)
            self.module.fail_json(
                msg="%s: %s; refusing to delete an instance that does not match the task" % (what, details),
                instance=instance_result(current),
            )

        before = instance_result(current)

        if not self.module.check_mode:
            self.delete(found)

        return {"changed": True, "instance": before, "diff": {"before": before, "after": None}}

    def delete(self, instance: Dict[str, Any]) -> None:
        module = self.module
        instance_id = cast(int, mi.to_int(instance.get("id")))
        deadline = time.monotonic() + self.params["wait_timeout"]
        module.deleting_id = instance_id

        # Remembered first, so that once the instance is gone the module can
        # confirm its servers went with it.
        try:
            server_ids = mi.server_ids_of(instance)
        except ValueError as err:
            module.fail_json(msg=str(err))

        module.deleting_servers = server_ids
        container_ids = mi.container_ids_of(instance)
        refused = self.delete_via_instance_api(instance, deadline)

        if refused is not None:
            # Every server is checked before any is touched: one that is not
            # this instance's alone stops the fallback with nothing deleted.
            dedicated = [sid for sid in server_ids if self.confirm_dedicated(sid, container_ids, "the server fallback was needed because %s" % refused)]
            module.warn(
                "instance %d: %s. Its server(s) %s are being force-deleted instead, with their resources; "
                "on Morpheus 8.1.x check the hypervisor afterwards, as that path can leave the virtual machine behind (MORPH-18513)"
                % (instance_id, refused, dedicated)
            )
            for server_id in dedicated:
                self.force_delete_server(server_id, deadline)

            # The server path removes the instance record itself; confirm.
            failure = self.wait_for_instance_gone(instance_id, deadline)
            if failure is not None:
                module.fail_json(msg="the instance removal failed after its servers were deleted: %s" % failure)
        else:
            # The instance is gone; its servers should be too.
            for server_id in server_ids:
                self.ensure_server_gone(server_id, deadline, container_ids)

        module.deleting_id = None

    def confirm_dedicated(self, server_id: int, container_ids: Set[int], why: str) -> bool:
        """True when the server is a guest VM carrying only this instance's containers; False when it is already gone.

        Anything else fails the module and leaves the server alone: a forced
        server delete removes every instance on the server (removeInstances),
        so it must never reach a hypervisor, a container host or a server
        another instance shares.
        """
        try:
            response = self.module.request_json("GET", "/api/servers/%d" % server_id)
        except Exception as err:  # noqa: BLE001 - an unreadable server is left alone
            if self.module.is_not_found(err):
                return False
            if not self.module.is_api_error(err):
                raise
            reason = "%s (%s)" % (mi.server_not_dedicated(None, container_ids), self.module.describe_api_error(err))
        else:
            reason = mi.server_not_dedicated(mi.as_dict(mi.as_dict(response).get("server")) or None, container_ids)

        if reason is not None:
            self.module.fail_json(msg="server %d was left alone and not force-deleted: %s. %s" % (server_id, reason, why), server_id=server_id)

        return True

    def delete_via_instance_api(self, instance: Dict[str, Any], deadline: float) -> Optional[str]:
        """Delete through the instance API; the reason when Morpheus refused or the removal failed (the fallback cases)."""
        instance_id = cast(int, mi.to_int(instance.get("id")))
        self.wait_while_busy(instance_id, instance, min(deadline, time.monotonic() + mi.DELETE_BUSY_WAIT))

        try:
            echo = self.module.request_json("DELETE", "/api/instances/%d" % instance_id, query=mi.INSTANCE_DELETE_QUERY)
        except Exception as err:  # noqa: BLE001 - a refusal falls back, anything else is reported
            status = getattr(err, "status_code", None)

            if self.module.is_api_error(err) and self.module.is_not_found(err):
                # Gone since it was found (deleted elsewhere): what a delete wants,
                # as the provider's errfmt.CheckDeleted treats a 404. Not a refusal,
                # so no fallback; the caller still confirms each server went away.
                return None

            if self.module.is_api_error(err) and mi.delete_refused(status, None):
                return "Morpheus refused the instance delete: %s" % self.module.describe_api_error(err)

            with self.module.api_call("deleting instance %d" % instance_id):
                raise

        if mi.delete_refused(200, echo):
            return "Morpheus refused the instance delete: %s" % (cast(Dict[str, Any], echo).get("msg") or "success: false")

        failure = self.wait_for_instance_gone(instance_id, deadline)

        # A removal that stopped in an error status is something the server path can still clean up.
        return None if failure is None else "the instance removal failed: %s" % failure

    def wait_while_busy(self, instance_id: int, instance: Dict[str, Any], until: float) -> None:
        """Wait while Morpheus would refuse the delete; at the bound, delete anyway and let Morpheus decide."""
        if instance.get("status") not in mi.DELETE_BUSY_STATUSES:
            return

        def check() -> Tuple[bool, Any]:
            current = self.get_instance(instance_id)
            return current is None or current.get("status") not in mi.DELETE_BUSY_STATUSES, None

        self.poll(until, mi.DELETE_POLL_INTERVAL, check)

    def wait_for_instance_gone(self, instance_id: int, deadline: float) -> Optional[str]:
        """Poll until the instance is gone (404); the failure reason when it stops in an error status."""

        def check() -> Tuple[bool, Tuple[Optional[str], Optional[Dict[str, Any]]]]:
            current = self.get_instance(instance_id)

            if current is None:
                return True, (None, None)

            if not current.get("status"):
                self.module.fail_json(msg="the API returned the instance without a status")

            failure = mi.delete_failure(current.get("status"), current.get("statusMessage"))

            return failure is not None, (failure, current)

        done, (failure, current) = self.poll(deadline, mi.DELETE_POLL_INTERVAL, check)

        if not done:
            last = current or {}
            self.module.fail_json(
                msg="the instance was not removed within %d seconds (status %r: %s)"
                % (self.params["wait_timeout"], last.get("status"), last.get("statusMessage") or "no status message"),
                status=last.get("status"),
                status_message=last.get("statusMessage"),
            )

        return failure

    def get_server(self, server_id: int) -> Optional[Dict[str, Any]]:
        """GET /api/servers/{id}; None on 404."""
        try:
            response = self.module.request_json("GET", "/api/servers/%d" % server_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is reported
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading server %d" % server_id):
                raise

        server = mi.as_dict(mi.as_dict(response).get("server"))

        if not server.get("status"):
            self.module.fail_json(msg="reading server %d: the API returned no status" % server_id)

        return server

    def ensure_server_gone(self, server_id: int, deadline: float, container_ids: Set[int]) -> None:
        """A server still deprovisioning is waited for; one left behind by the instance removal is force-deleted if it is this instance's alone."""
        server = self.get_server(server_id)

        if server is None:
            return

        if server.get("status") in mi.SERVER_REMOVING_STATUSES:
            self.wait_for_server(server_id, deadline, mi.server_gone_status, "to be deleted")
            return

        if not self.confirm_dedicated(server_id, container_ids, "It was left behind (status %r) after the instance was deleted" % server.get("status")):
            return

        self.module.warn(
            "server %d (status %r) was left behind by the removal of instance %s; force-deleting it"
            % (server_id, server.get("status"), self.module.deleting_id)
        )
        self.force_delete_server(server_id, deadline)

    def force_delete_server(self, server_id: int, deadline: float) -> None:
        """Stop the server (it cannot be deleted running), DELETE it with its resources and instances, wait for it to go."""
        try:
            self.module.request_json("PUT", "/api/servers/%d/stop" % server_id)
        except Exception as err:  # noqa: BLE001 - 404: already gone; 409: already stopped
            if self.module.is_not_found(err):
                return

            if not self.module.sdk_status_is(err, 409):
                with self.module.api_call("stopping server %d before deleting it" % server_id):
                    raise

        if not self.wait_for_server(server_id, deadline, mi.server_stop_status, "to stop"):
            return

        try:
            echo = self.module.request_json("DELETE", "/api/servers/%d" % server_id, query=mi.SERVER_DELETE_QUERY)
        except Exception as err:  # noqa: BLE001 - reported with the request
            if self.module.is_not_found(err):
                return

            with self.module.api_call("deleting server %d" % server_id):
                raise

        if isinstance(echo, dict) and cast(Dict[str, Any], echo).get("success") is False:
            self.module.fail_json(msg="deleting server %d: Morpheus refused: %s" % (server_id, cast(Dict[str, Any], echo).get("msg") or "success: false"))

        self.wait_for_server(server_id, deadline, mi.server_gone_status, "to be deleted")

    def wait_for_server(self, server_id: int, deadline: float, classify: Any, what: str) -> bool:
        """Poll a server until ``classify`` says done (or it is gone: False); fail on an error status or the deadline."""

        def check() -> Tuple[bool, Optional[Dict[str, Any]]]:
            server = self.get_server(server_id)

            if server is None:
                return True, None

            done, failed = classify(server.get("status"))

            if failed:
                self.module.fail_json(
                    msg="waiting for server %d %s: reached error status %r (%s)"
                    % (server_id, what, server.get("status"), server.get("statusMessage") or "no status message"),
                    status=server.get("status"),
                    status_message=server.get("statusMessage"),
                )

            return done, server

        done, server = self.poll(deadline, mi.DELETE_POLL_INTERVAL, check)

        if not done:
            self.module.fail_json(
                msg="timed out after %d seconds waiting for server %d %s (status %r)"
                % (self.params["wait_timeout"], server_id, what, (server or {}).get("status")),
            )

        return server is not None

    # -- create ---------------------------------------------------------------------

    def create_params(self) -> Dict[str, Any]:
        model = InstanceModel.from_dict(self.params)
        self.module.apply_create_defaults(model)
        params = dict(self.params)

        for name in schema.CREATE_DEFAULTS:
            params[name] = getattr(model, name)

        return params

    def instance_type_code(self, type_id: int) -> str:
        with self.module.api_call("reading instance type %d" % type_id):
            response = self.module.request_json("GET", "/api/instance-types/%d" % type_id)

        code = mi.as_dict(mi.as_dict(response).get("instanceType")).get("code")

        if not code:
            self.module.fail_json(msg="reading instance type %d: the API returned no code" % type_id)

        return code

    def explain_create_failure(self, err: Exception, params: Dict[str, Any], body: Dict[str, Any]) -> str:
        """What a failed create request's error does not say, or "".

        When the request may still have been acted on -- no answer, a dropped
        connection, a 5XX -- whether Morpheus created the instance anyway (see
        created_anyway); when Morpheus refused it, the "Invalid network"
        explanation (the provider's provisionhint.InvalidNetwork).

        The rejection's body is the failed response's, which request_json()
        keeps on the SDKError it raises.
        """
        if may_have_been_acted_on(err):
            return self.created_anyway(params["name"])

        variant = self.variant_name()
        request = hint.HintRequest(
            cloud_id=params.get("cloud_id") or 0,
            group_id=params.get("group_id") or 0,
            layout_id=params.get("layout_id") or 0,
            config=body.get("config"),
            interfaces=body.get("networkInterfaces"),
            pool_option="%s.resource_pool_id" % variant if variant is not None else "config.resourcePoolId",
        )

        def get_network(network_id: int) -> Tuple[Optional[Dict[str, Any]], Optional[int]]:
            try:
                response = self.module.request_json("GET", "/api/networks/%d" % network_id)
            except Exception as lookup_error:  # noqa: BLE001 - reported in the explanation
                if not self.module.is_api_error(lookup_error):
                    raise
                return None, getattr(lookup_error, "status_code", None)

            network = mi.as_dict(response).get("network")

            return (mi.as_dict(network), None) if isinstance(network, dict) else (None, None)

        def list_selectable(query: Dict[str, str]) -> Any:
            return self.module.request_json("GET", "/api/options/zoneNetworkOptions", query=query)

        return hint.invalid_network(getattr(err, "body", None), request, get_network, list_selectable)

    def created_anyway(self, name: str) -> str:
        """After a create request that may still have been acted on, whether an instance with the name exists now.

        The lookup must not fail the module itself: the create's own failure
        is the one reported, and this only adds to it.
        """
        try:
            matches = self.name_matches(name)
        except Exception as err:  # noqa: BLE001 - only a note on the failure being reported
            if not (self.module.is_api_error(err) or isinstance(err, LookupUnreadable)):
                raise

            return "Morpheus may still have created the instance, and looking it up failed too; check for an instance named %r before re-running." % name

        if not matches:
            return (
                "No instance named %r exists after it, so Morpheus did not create one (or has not yet); "
                "a re-run creates it if it still does not exist." % name
            )

        ids = ", ".join(str(m.get("id")) for m in matches)

        return (
            "Morpheus created it anyway: instance %s named %r exists now. A re-run adopts it, waiting while it is pending "
            "or provisioning, and refuses it if its create failed; remove it to start over." % (ids, name)
        )

    def check_plan_options(self, what: str, plan_id: Any, options: Optional[Dict[str, Any]]) -> None:
        """Refuse, before any write, service plan options the plan would silently ignore."""
        if not options or plan_id is None:
            return

        with self.module.api_call("reading service plan %s" % plan_id):
            response = self.module.request_json("GET", "/api/service-plans/%d" % plan_id)

        service_plan = mi.as_dict(mi.as_dict(response).get("servicePlan"))

        if not service_plan:
            self.module.fail_json(msg="%s: reading service plan %s: the API returned no plan" % (what, plan_id))

        refusals = mi.plan_option_refusals(options, service_plan)

        if refusals:
            self.module.fail_json(msg=mi.plan_option_message(what, service_plan, plan_id, refusals))

    def check_in_place_resize(self, what: str, resize_fields: List[str], current: Dict[str, Any]) -> None:
        """Refuse, before any write, the resize changes an appliance below 8.1.2 cannot apply in place.

        The provider's version gate (resource.go, checkForAttributeUpdate):
        below 8.1.2 a network_interfaces or service_plan_options change forces
        a replacement there. This module never recreates, so it refuses. An
        appliance whose version cannot be read is warned about and the change
        sent, as the provider skips the check then; the warning carries why
        the version is unknown (the API's error, when whoami failed) and what
        that means for this change.
        """
        gated = mi.version_gated_fields(resize_fields)

        if not gated:
            return

        changing = " and ".join(gated)
        minimum = version_check.parse_minimum_version(mi.IN_PLACE_RESIZE_MIN_VERSION)
        version, reported, reason = version_check.appliance_version(self.module, what)

        if version is None:
            self.module.warn(
                "%s: %s; %s is changed in place regardless, which needs Morpheus %s or later" % (what, reason, changing, mi.IN_PLACE_RESIZE_MIN_VERSION)
            )
            return

        if not version_check.version_at_least(version, minimum):
            self.module.fail_json(
                msg="%s: changing %s in place needs Morpheus %s or later; this appliance is %s; the module does not recreate instances"
                % (what, changing, mi.IN_PLACE_RESIZE_MIN_VERSION, reported),
                appliance_version=reported,
                instance=instance_result(current),
            )

    def create(self) -> Dict[str, Any]:
        what = "creating instance %r" % self.params.get("name")
        self.module.validate_create(self.params, what)
        params = self.create_params()
        variant = self.variant_name()
        given_block = mi.as_dict(self.module.given(variant)) if variant is not None else {}
        code = self.instance_type_code(params["instance_type_id"])
        body = mi.create_payload(params, given_block, code)
        self.check_plan_options(what, params.get("plan_id"), self.given().get("service_plan_options"))

        if self.module.check_mode:
            predicted = instance_result(params)
            return {"changed": True, "instance": predicted, "diff": {"before": None, "after": predicted}}

        deadline = time.monotonic() + params["wait_timeout"]

        with self.module.api_call(what, explain=lambda err: self.explain_create_failure(err, params, body)):
            response = self.module.request_json("POST", "/api/instances", body)

        created_id = mi.to_int(mi.as_dict(mi.as_dict(response).get("instance")).get("id"))

        if created_id is None:
            refused = mi.refusal(response)
            reason = "Morpheus refused: %s" % refused if refused is not None else "the API returned no instance id"
            self.module.fail_json(msg="%s: %s" % (what, reason), response=response)

        self.module.created_id = created_id
        instance = self.wait_until_provisioned(created_id, deadline)

        if params.get("wait_for_ip_address"):
            instance = self.wait_for_ip(created_id, deadline, instance)

        requested = [params["server_uuid"]] if params.get("server_uuid") is not None else []
        missing = mi.missing_server_uuids(requested, instance)

        if missing:
            self.module.fail_json(
                msg="instance %d was provisioned, but Morpheus silently ignored the requested server UUID(s) %s: "
                "a UUID already in use by another server (or one beyond the servers provisioned) is replaced by a generated one"
                % (created_id, ", ".join(missing))
            )

        self.apply_evar_options(created_id, params.get("evars"))

        final = self.get_instance(created_id)

        if final is None:
            self.module.fail_json(msg="instance %d disappeared after it was created" % created_id)

        current = self.read(final)
        current["ports"] = params.get("ports")
        current["task_set_id"] = params.get("task_set_id")
        current["wait_for_ip_address"] = params.get("wait_for_ip_address")
        result = instance_result(current)
        self.module.created_id = None

        return {"changed": True, "instance": result, "diff": {"before": None, "after": result}}

    def poll(self, deadline: float, interval: int, check: Any) -> Tuple[bool, Any]:
        while True:
            done, value = check()

            if done or time.monotonic() >= deadline:
                return done, value

            time.sleep(min(interval, max(0.0, deadline - time.monotonic())))

    def wait_until_provisioned(self, instance_id: int, deadline: float) -> Dict[str, Any]:
        def check() -> Tuple[bool, Dict[str, Any]]:
            instance = self.get_instance(instance_id)

            if instance is None:
                self.module.fail_json(msg="instance %d disappeared while it was provisioning" % instance_id)

            done, failed = mi.status_done(instance.get("status"))

            if failed:
                self.module.fail_json(
                    msg="instance %d: provisioning failed with status %r: %s"
                    % (instance_id, instance.get("status"), instance.get("statusMessage") or "no status message"),
                    status=instance.get("status"),
                    status_message=instance.get("statusMessage"),
                )

            return done, instance

        done, instance = self.poll(deadline, mi.STATUS_POLL_INTERVAL, check)

        if not done:
            self.module.fail_json(
                msg="instance %d did not finish provisioning within %d seconds (status %r)"
                % (instance_id, self.params["wait_timeout"], instance.get("status")),
                status=instance.get("status"),
            )

        return instance

    def wait_for_ip(self, instance_id: int, deadline: float, instance: Dict[str, Any]) -> Dict[str, Any]:
        def check() -> Tuple[bool, Dict[str, Any]]:
            latest = self.get_instance(instance_id)

            if latest is None:
                self.module.fail_json(msg="instance %d disappeared while waiting for its IP address" % instance_id)

            return mi.any_container_ip_ready(latest), latest

        ready, latest = self.poll(deadline, mi.IP_POLL_INTERVAL, check)

        if not ready:
            self.module.warn(
                "instance %d is ready but no container reported a usable IP address within the timeout; "
                "it may appear on a later run" % instance_id
            )

        return latest

    def envs_write(self, method: str, path: str, body: Optional[Dict[str, Any]], what: str) -> Any:
        """An environment-variable write, judged by its 2xx status: the echo it answers with may not decode."""
        try:
            return self.module.request_json(method, path, body)
        except Exception as err:  # noqa: BLE001 - a 2xx whose echo did not decode is a success
            status = getattr(err, "status_code", None)

            if self.module.is_api_error(err) and isinstance(status, int) and 200 <= status < 300:
                return None

            with self.module.api_call(what):
                raise

    def apply_evar_options(self, instance_id: int, evars: Optional[List[Dict[str, Any]]]) -> None:
        """Re-create the variables whose export/masked the create request dropped (MORPH-17657)."""
        recreate = mi.evars_to_recreate(evars)

        if not recreate:
            return

        for entry in recreate:
            what = "removing environment variable %r from instance %d to apply its options" % (entry["name"], instance_id)
            echo = self.envs_write("DELETE", "/api/instances/%d/envs/%s" % (instance_id, quote(entry["name"], safe="")), None, what)

            if isinstance(echo, dict) and cast(Dict[str, Any], echo).get("success") is False:
                self.module.fail_json(msg="%s: the API refused: %s" % (what, cast(Dict[str, Any], echo).get("msg") or "no message"))

        what = "applying export/masked to %d environment variable(s) of instance %d" % (len(recreate), instance_id)
        echo = self.envs_write("POST", "/api/instances/%d/envs" % instance_id, {"envs": recreate}, what)

        # The variables were deleted above: a refused add must not pass as done.
        refused = mi.refusal(echo)
        if refused is not None:
            self.module.fail_json(msg="%s: Morpheus refused: %s" % (what, refused))


def state_spec() -> Dict[str, Any]:
    """The generated state option widened with the power states (mi.POWER_ACTIONS).

    The generator emits present/absent only; the override keeps the rest of
    the generated spec, and the option is documented again in DOCUMENTATION.
    """
    spec = copy.deepcopy(schema.ARGUMENT_SPEC["state"])
    spec["choices"] = list(spec["choices"]) + [s for s in mi.POWER_ACTIONS if s not in spec["choices"]]

    return spec


def main() -> None:
    variants = list(mi.VARIANTS)
    module = InstanceModule(
        schema,
        extra_argument_spec={
            "wait_timeout": {"type": "int", "default": mi.DEFAULT_WAIT_TIMEOUT},
            "power_timeout": {"type": "int", "default": mi.DEFAULT_POWER_TIMEOUT},
            "state": state_spec(),
        },
        required_one_of=[["id", "name"]],
        mutually_exclusive=[[a, b] for i, a in enumerate(variants) for b in variants[i + 1 :]],
        supports_check_mode=True,
    )

    manager = InstanceManager(module)

    if module.params["state"] == "absent":
        module.exit_json(**manager.ensure_absent())

    result = manager.ensure_present()

    if module.params["state"] in mi.POWER_ACTIONS:
        result = manager.ensure_power(result, module.params["state"])

    module.exit_json(**result)


if __name__ == "__main__":
    main()
