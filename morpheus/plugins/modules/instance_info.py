#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: instance_info
short_description: Look up a Morpheus instance
version_added: 0.1.0
description:
  - Look up one instance in HPE Morpheus by O(id) or by O(name) and return it.
  - Exactly one of O(id) or O(name) must be given.
  - Instance names are matched case-insensitively, as the API matches them.
  - The task fails when no instance matches, or when more than one instance
    matches the name (the failure lists their C(ids); select one by O(id)).
  - This module makes no changes and always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.instance_info_gen
attributes:
  check_mode:
    description: Runs the lookup in check mode without modifying the appliance.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.instance_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - See the collection README for shared lookup behaviour and examples.
  - The instance is returned as the API reports it. RV(instance.config) keeps
    the API's camelCase keys and raw values (an HVM instance reports
    C(resourcePoolId) as C(pool-<id>) and C(noAgent), for example); its
    contents depend on the instance type. Lists are returned in the order the
    API lists them.
  - The values of masked environment variables (RV(instance.evars)) stay
    masked, as the API reports them.
  - To manage the instance, use M(hpe.morpheus.instance), which returns it in
    its own, argument-shaped terms.
'''

EXAMPLES = r'''
- name: Look up an instance by name
  hpe.morpheus.instance_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: web-01
  register: inst

- name: Look up an instance by id
  hpe.morpheus.instance_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 99

- name: Show the instance's first address
  ansible.builtin.debug:
    msg: "{{ inst.instance.connection_info[0].ip }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.instance_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
instance:
  description:
    - The instance object.
  returned: success
  type: dict
  contains:
    auto_scale:
      description:
        - No description available.
      returned: success
      type: bool
    cloud:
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
        type:
          description:
            - No description available.
          returned: success
          type: str
    cluster:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        cluster_type:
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
        - Configuration object. Settings vary by type.
      returned: success
      type: raw
    config_group:
      description:
        - No description available.
      returned: success
      type: str
    config_id:
      description:
        - No description available.
      returned: success
      type: str
    config_role:
      description:
        - No description available.
      returned: success
      type: str
    connection_info:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        ip:
          description:
            - No description available.
          returned: success
          type: str
        name:
          description:
            - No description available.
          returned: success
          type: str
        port:
          description:
            - No description available.
          returned: success
          type: int
    container_details:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        account_id:
          description:
            - No description available.
          returned: success
          type: int
        container_created:
          description:
            - No description available.
          returned: success
          type: bool
        container_type:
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
        container_type_set:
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
        external_domain:
          description:
            - No description available.
          returned: success
          type: str
        external_fqdn:
          description:
            - No description available.
          returned: success
          type: str
        external_hostname:
          description:
            - No description available.
          returned: success
          type: str
        hostname:
          description:
            - No description available.
          returned: success
          type: str
        id:
          description:
            - No description available.
          returned: success
          type: int
        instance:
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
        internal_hostname:
          description:
            - No description available.
          returned: success
          type: str
        internal_ip:
          description:
            - No description available.
          returned: success
          type: str
        ip:
          description:
            - No description available.
          returned: success
          type: str
        name:
          description:
            - No description available.
          returned: success
          type: str
        ports:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            display_name:
              description:
                - No description available.
              returned: success
              type: str
            export:
              description:
                - No description available.
              returned: success
              type: bool
            export_name:
              description:
                - No description available.
              returned: success
              type: str
            external:
              description:
                - No description available.
              returned: success
              type: int
            external_ip:
              description:
                - No description available.
              returned: success
              type: str
            id:
              description:
                - No description available.
              returned: success
              type: int
            internal:
              description:
                - No description available.
              returned: success
              type: int
            internal_ip:
              description:
                - No description available.
              returned: success
              type: str
            link:
              description:
                - No description available.
              returned: success
              type: bool
            load_balance:
              description:
                - No description available.
              returned: success
              type: bool
            load_balance_protocol:
              description:
                - No description available.
              returned: success
              type: str
            primary_port:
              description:
                - No description available.
              returned: success
              type: bool
            protocol:
              description:
                - No description available.
              returned: success
              type: str
            visible:
              description:
                - No description available.
              returned: success
              type: bool
        server:
          description:
            - No description available.
          returned: success
          type: dict
          contains:
            account:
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
            account_id:
              description:
                - No description available.
              returned: success
              type: int
            agent_installed:
              description:
                - No description available.
              returned: success
              type: bool
            child_volumes:
              description:
                - No description available.
              returned: success
              type: list
              elements: dict
              contains:
                category:
                  description:
                    - No description available.
                  returned: success
                  type: str
                configurable_iops:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                controller_id:
                  description:
                    - No description available.
                  returned: success
                  type: int
                controller_mount_point:
                  description:
                    - No description available.
                  returned: success
                  type: str
                datastore:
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
                datastore_id:
                  description:
                    - No description available.
                  returned: success
                  type: int
                device_display_name:
                  description:
                    - No description available.
                  returned: success
                  type: str
                device_name:
                  description:
                    - No description available.
                  returned: success
                  type: str
                disk_mode:
                  description:
                    - No description available.
                  returned: success
                  type: str
                disk_type:
                  description:
                    - No description available.
                  returned: success
                  type: str
                external_id:
                  description:
                    - No description available.
                  returned: success
                  type: str
                id:
                  description:
                    - No description available.
                  returned: success
                  type: int
                internal_id:
                  description:
                    - No description available.
                  returned: success
                  type: str
                max_iops:
                  description:
                    - No description available.
                  returned: success
                  type: str
                max_storage:
                  description:
                    - No description available.
                  returned: success
                  type: int
                name:
                  description:
                    - No description available.
                  returned: success
                  type: str
                resizeable:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                root_volume:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                storage_profile:
                  description:
                    - >-
                      Storage Profile Code for the volume storage profile assignment. eg.
                      `"kvm-cache-none"` or `"kvm-cache-directsync"`. Use
                      `/api/provision-types?code=kvm` to see the available `storageProfiles` for HVM
                      and KVM.
                  returned: success
                  type: str
                storage_server:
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
                type_id:
                  description:
                    - No description available.
                  returned: success
                  type: int
                unique_id:
                  description:
                    - No description available.
                  returned: success
                  type: str
                unit_number:
                  description:
                    - No description available.
                  returned: success
                  type: str
                uuid:
                  description:
                    - No description available.
                  returned: success
                  type: str
                volume_zone:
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
                zone_id:
                  description:
                    - No description available.
                  returned: success
                  type: int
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
                external_delete:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                format:
                  description:
                    - No description available.
                  returned: success
                  type: str
                id:
                  description:
                    - No description available.
                  returned: success
                  type: int
                managed:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                name:
                  description:
                    - No description available.
                  returned: success
                  type: str
            container_interfaces:
              description:
                - No description available.
              returned: success
              type: list
              elements: dict
              contains:
                active:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                child_interfaces:
                  description:
                    - No description available.
                  returned: success
                  type: list
                  elements: dict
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
                child_network:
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
                dhcp:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                id:
                  description:
                    - No description available.
                  returned: success
                  type: int
                ip_address:
                  description:
                    - No description available.
                  returned: success
                  type: str
                ip_mode:
                  description:
                    - No description available.
                  returned: success
                  type: str
                mac_address:
                  description:
                    - No description available.
                  returned: success
                  type: str
                name:
                  description:
                    - No description available.
                  returned: success
                  type: str
                network_group:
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
                network_pool:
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
                pool_assigned:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                primary_interface:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                public_ip_address:
                  description:
                    - No description available.
                  returned: success
                  type: str
                subnet:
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
                unique_id:
                  description:
                    - No description available.
                  returned: success
                  type: str
            container_owner:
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
            container_plan:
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
            description:
              description:
                - No description available.
              returned: success
              type: str
            error_message:
              description:
                - No description available.
              returned: success
              type: str
            external_id:
              description:
                - No description available.
              returned: success
              type: str
            external_ip:
              description:
                - No description available.
              returned: success
              type: str
            host_name:
              description:
                - No description available.
              returned: success
              type: str
            id:
              description:
                - No description available.
              returned: success
              type: int
            internal_id:
              description:
                - No description available.
              returned: success
              type: str
            internal_ip:
              description:
                - No description available.
              returned: success
              type: str
            max_cores:
              description:
                - No description available.
              returned: success
              type: int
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
            platform:
              description:
                - No description available.
              returned: success
              type: str
            resource_pool_id:
              description:
                - No description available.
              returned: success
              type: int
            server_os:
              description:
                - No description available.
              returned: success
              type: dict
              contains:
                bit_count:
                  description:
                    - No description available.
                  returned: success
                  type: int
                category:
                  description:
                    - No description available.
                  returned: success
                  type: str
                code:
                  description:
                    - No description available.
                  returned: success
                  type: str
                description:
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
                os_family:
                  description:
                    - No description available.
                  returned: success
                  type: str
                os_version:
                  description:
                    - No description available.
                  returned: success
                  type: str
                platform:
                  description:
                    - No description available.
                  returned: success
                  type: str
                vendor:
                  description:
                    - No description available.
                  returned: success
                  type: str
            site_id:
              description:
                - No description available.
              returned: success
              type: int
            source_image:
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
            ssh_host:
              description:
                - No description available.
              returned: success
              type: str
            ssh_port:
              description:
                - No description available.
              returned: success
              type: int
            status:
              description:
                - No description available.
              returned: success
              type: str
            status_eta:
              description:
                - No description available.
              returned: success
              type: int
            status_message:
              description:
                - No description available.
              returned: success
              type: str
            status_percent:
              description:
                - No description available.
              returned: success
              type: int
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
            zone:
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
            zone_id:
              description:
                - No description available.
              returned: success
              type: int
        uuid:
          description:
            - No description available.
          returned: success
          type: str
        volume_created:
          description:
            - No description available.
          returned: success
          type: bool
    containers:
      description:
        - No description available.
      returned: success
      type: list
      elements: int
    controllers:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        controllers_type:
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
        id:
          description:
            - No description available.
          returned: success
          type: int
        max_devices:
          description:
            - No description available.
          returned: success
          type: int
        name:
          description:
            - No description available.
          returned: success
          type: str
        reserved_unit_number:
          description:
            - No description available.
          returned: success
          type: int
    cores_per_socket:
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
    current_deploy_id:
      description:
        - No description available.
      returned: success
      type: str
    date_created:
      description:
        - No description available.
      returned: success
      type: str
    description:
      description:
        - No description available.
      returned: success
      type: str
    display_name:
      description:
        - No description available.
      returned: success
      type: str
    domain_name:
      description:
        - No description available.
      returned: success
      type: str
    environment:
      description:
        - No description available.
      returned: success
      type: str
    environment_prefix:
      description:
        - No description available.
      returned: success
      type: str
    error_message:
      description:
        - No description available.
      returned: success
      type: str
    evars:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        export:
          description:
            - No description available.
          returned: success
          type: bool
        masked:
          description:
            - No description available.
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
    expire_count:
      description:
        - No description available.
      returned: success
      type: int
    expire_days:
      description:
        - No description available.
      returned: success
      type: int
    expire_warning_sent:
      description:
        - No description available.
      returned: success
      type: bool
    firewall_enabled:
      description:
        - No description available.
      returned: success
      type: bool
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
    host_name:
      description:
        - No description available.
      returned: success
      type: str
    hourly_cost:
      description:
        - No description available.
      returned: success
      type: float
    hourly_price:
      description:
        - No description available.
      returned: success
      type: float
    id:
      description:
        - The ID of the instance.
      returned: success
      type: int
    instance_context:
      description:
        - No description available.
      returned: success
      type: str
    instance_price:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        cost:
          description:
            - No description available.
          returned: success
          type: float
        currency:
          description:
            - No description available.
          returned: success
          type: str
        price:
          description:
            - No description available.
          returned: success
          type: float
        unit:
          description:
            - No description available.
          returned: success
          type: str
    instance_type:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        category:
          description:
            - No description available.
          returned: success
          type: str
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
        image:
          description:
            - No description available.
          returned: success
          type: str
        name:
          description:
            - No description available.
          returned: success
          type: str
    instance_version:
      description:
        - No description available.
      returned: success
      type: str
    interfaces:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        id:
          description:
            - No description available.
          returned: success
          type: int
        ip_address:
          description:
            - No description available.
          returned: success
          type: str
        ip_mode:
          description:
            - No description available.
          returned: success
          type: str
        network:
          description:
            - No description available.
          returned: success
          type: dict
          contains:
            dhcp_server:
              description:
                - No description available.
              returned: success
              type: bool
            group:
              description:
                - No description available.
              returned: success
              type: int
            id:
              description:
                - No description available.
              returned: success
              type: int
            interface_network_pool:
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
            name:
              description:
                - No description available.
              returned: success
              type: str
            subnet:
              description:
                - No description available.
              returned: success
              type: str
        network_interface_type_id:
          description:
            - No description available.
          returned: success
          type: int
        network_interfaces:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            id:
              description:
                - No description available.
              returned: success
              type: int
            interface_network:
              description:
                - No description available.
              returned: success
              type: dict
              contains:
                dhcp_server:
                  description:
                    - No description available.
                  returned: success
                  type: bool
                group:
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
                pool:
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
                subnet:
                  description:
                    - No description available.
                  returned: success
                  type: str
            ip_address:
              description:
                - No description available.
              returned: success
              type: str
            ip_mode:
              description:
                - No description available.
              returned: success
              type: str
            network_interface_type_id:
              description:
                - No description available.
              returned: success
              type: int
    is_busy:
      description:
        - No description available.
      returned: success
      type: bool
    is_scalable:
      description:
        - No description available.
      returned: success
      type: bool
    labels:
      description:
        - No description available.
      returned: success
      type: list
      elements: str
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
        provision_type_id:
          description:
            - No description available.
          returned: success
          type: int
    locked:
      description:
        - No description available.
      returned: success
      type: bool
    max_cores:
      description:
        - No description available.
      returned: success
      type: int
    max_cpu:
      description:
        - No description available.
      returned: success
      type: int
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
    name:
      description:
        - The name of the instance. Must not be empty.
      returned: success
      type: str
    network_level:
      description:
        - No description available.
      returned: success
      type: str
    notes:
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
        username:
          description:
            - No description available.
          returned: success
          type: str
    plan:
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
    power_schedule:
      description:
        - No description available.
      returned: success
      type: str
    renew_days:
      description:
        - No description available.
      returned: success
      type: int
    servers:
      description:
        - No description available.
      returned: success
      type: list
      elements: int
    shutdown_count:
      description:
        - No description available.
      returned: success
      type: int
    shutdown_days:
      description:
        - No description available.
      returned: success
      type: int
    shutdown_renew_days:
      description:
        - No description available.
      returned: success
      type: int
    shutdown_warning_sent:
      description:
        - No description available.
      returned: success
      type: bool
    status:
      description:
        - No description available.
      returned: success
      type: str
    status_eta:
      description:
        - No description available.
      returned: success
      type: str
    status_message:
      description:
        - No description available.
      returned: success
      type: str
    status_percent:
      description:
        - No description available.
      returned: success
      type: str
    tags:
      description:
        - No description available.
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
        name:
          description:
            - No description available.
          returned: success
          type: str
    tenant_id:
      description:
        - No description available.
      returned: success
      type: int
    user_status:
      description:
        - No description available.
      returned: success
      type: str
    uuid:
      description:
        - No description available.
      returned: success
      type: str
    volumes:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        controller_id:
          description:
            - No description available.
          returned: success
          type: int
        controller_mount_point:
          description:
            - No description available.
          returned: success
          type: str
        create_for_multi_attach:
          description:
            - No description available.
          returned: success
          type: bool
        datastore_id:
          description:
            - No description available.
          returned: success
          type: str
        display_order:
          description:
            - No description available.
          returned: success
          type: int
        id:
          description:
            - No description available.
          returned: success
          type: int
        max_iops:
          description:
            - No description available.
          returned: success
          type: str
        max_storage:
          description:
            - No description available.
          returned: success
          type: int
        name:
          description:
            - No description available.
          returned: success
          type: str
        plan_resizable:
          description:
            - No description available.
          returned: success
          type: bool
        resizeable:
          description:
            - No description available.
          returned: success
          type: bool
        root_volume:
          description:
            - No description available.
          returned: success
          type: bool
        short_name:
          description:
            - No description available.
          returned: success
          type: str
        size:
          description:
            - No description available.
          returned: success
          type: int
        storage_profile:
          description:
            - >-
              Storage Profile Code for the volume storage profile assignment. eg. `"kvm-cache-none"`
              or `"kvm-cache-directsync"`. Use `/api/provision-types?code=kvm` to see the available
              `storageProfiles` for HVM and KVM.
          returned: success
          type: str
        storage_type:
          description:
            - No description available.
          returned: success
          type: int
        unit_number:
          description:
            - No description available.
          returned: success
          type: str
        uuid:
          description:
            - No description available.
          returned: success
          type: str
'''

from typing import Any, Dict, List, Optional, Tuple, cast

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import instance_info_gen as schema

InstanceModel = schema.InstanceModel

INSTANCE_PATH = "/api/instances/%d"
INSTANCES_PATH = "/api/instances"

# The instance is read as JSON (request_json), not through the SDK's
# get_instance: the generated model types the free-form config key by key
# (noAgent and resourcePoolId as unions, nested objects as models), so the
# map a playbook reads would come back re-shaped rather than as the API sent
# it -- camelCase keys and raw values -- and the specification types an
# interface id as integer-or-string. The companion instance module reads the
# same JSON. The name search is raw too, so list entries and the object are
# both plain JSON. Every attribute is mapped from that one body.

Raw = Dict[str, Any]


def _obj(value: Any) -> Optional[Raw]:
    """A JSON object, or None when the API sent null (or anything else)."""
    return cast(Raw, value) if isinstance(value, dict) else None


def _objs(value: Any) -> List[Raw]:
    """The objects of a JSON array; [] when the API sent none."""
    if not isinstance(value, list):
        return []

    return [cast(Raw, item) for item in cast(List[Any], value) if isinstance(item, dict)]


def _list(value: Any, mapper: Any) -> Optional[List[Raw]]:
    """A JSON array of objects mapped one by one, or None when the API sent none."""
    if not isinstance(value, list):
        return None

    return [mapper(item) for item in _objs(value)]


def _int(value: Any) -> Optional[int]:
    """An id the specification types as integer-or-string: an int, a numeric string, else None."""
    if isinstance(value, bool):
        return None

    if isinstance(value, int):
        return value

    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return int(value)

    return None


def _pick(value: Any, **keys: str) -> Optional[Raw]:
    """A sub-object with its attributes renamed: attribute=API key; None when absent."""
    obj = _obj(value)

    return None if obj is None else {name: obj.get(key) for name, key in keys.items()}


def _id_name(value: Any) -> Optional[Raw]:
    return _pick(value, id="id", name="name")


def _evar_value(value: Any) -> Optional[str]:
    """An environment variable's value is a string or a number; the schema's is a string."""
    if value is None or isinstance(value, str):
        return value

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    return str(value)


def _evar(evar: Raw) -> Raw:
    return {"name": evar.get("name"), "value": _evar_value(evar.get("value")), "masked": flag(evar.get("masked")), "export": flag(evar.get("export"))}


def _volume(volume: Raw) -> Raw:
    return {
        "controller_id": volume.get("controllerId"),
        "controller_mount_point": volume.get("controllerMountPoint"),
        "create_for_multi_attach": flag(volume.get("createForMultiAttach")),
        "datastore_id": None if volume.get("datastoreId") is None else str(volume.get("datastoreId")),
        "display_order": volume.get("displayOrder"),
        "id": volume.get("id"),
        "max_iops": volume.get("maxIOPS"),
        "max_storage": volume.get("maxStorage"),
        "name": volume.get("name"),
        "plan_resizable": flag(volume.get("planResizable")),
        "resizeable": flag(volume.get("resizeable")),
        "root_volume": flag(volume.get("rootVolume")),
        "short_name": volume.get("shortName"),
        "size": volume.get("size"),
        "storage_profile": volume.get("storageProfile"),
        "storage_type": volume.get("storageType"),
        "unit_number": volume.get("unitNumber"),
        "uuid": volume.get("uuid"),
    }


def _network(network: Optional[Raw], pool_key: str) -> Optional[Raw]:
    if network is None:
        return None

    return {
        "dhcp_server": flag(network.get("dhcpServer")),
        "group": network.get("group"),
        "id": network.get("id"),
        "name": network.get("name"),
        "subnet": network.get("subnet"),
        pool_key: _id_name(network.get("pool")),
    }


def _network_interface(nic: Raw) -> Raw:
    return {
        "id": _int(nic.get("id")),
        "interface_network": _network(_obj(nic.get("network")), "pool"),
        "ip_address": nic.get("ipAddress"),
        "ip_mode": nic.get("ipMode"),
        "network_interface_type_id": nic.get("networkInterfaceTypeId"),
    }


def _interface(interface: Raw) -> Raw:
    return {
        "id": _int(interface.get("id")),
        "ip_address": interface.get("ipAddress"),
        "ip_mode": interface.get("ipMode"),
        "network": _network(_obj(interface.get("network")), "interface_network_pool"),
        "network_interface_type_id": interface.get("networkInterfaceTypeId"),
        "network_interfaces": _list(interface.get("networkInterfaces"), _network_interface),
    }


def _controller(controller: Raw) -> Raw:
    return {
        "controllers_type": _pick(controller.get("type"), code="code", id="id", name="name"),
        "id": controller.get("id"),
        "max_devices": controller.get("maxDevices"),
        "name": controller.get("name"),
        "reserved_unit_number": controller.get("reservedUnitNumber"),
    }


def _port(port: Raw) -> Raw:
    return {
        "display_name": port.get("displayName"),
        "export": flag(port.get("export")),
        "export_name": port.get("exportName"),
        "external": port.get("external"),
        "external_ip": port.get("externalIp"),
        "id": port.get("id"),
        "internal": port.get("internal"),
        "internal_ip": port.get("internalIp"),
        "link": flag(port.get("link")),
        "load_balance": flag(port.get("loadBalance")),
        "load_balance_protocol": port.get("loadBalanceProtocol"),
        "primary_port": flag(port.get("primaryPort")),
        "protocol": port.get("protocol"),
        "visible": flag(port.get("visible")),
    }


def _child_volume(volume: Raw) -> Raw:
    return {
        "category": volume.get("category"),
        "configurable_iops": flag(volume.get("configurableIOPS")),
        "controller_id": volume.get("controllerId"),
        "controller_mount_point": volume.get("controllerMountPoint"),
        "datastore": _id_name(volume.get("datastore")),
        "datastore_id": volume.get("datastoreId"),
        "device_display_name": volume.get("deviceDisplayName"),
        "device_name": volume.get("deviceName"),
        "disk_mode": volume.get("diskMode"),
        "disk_type": volume.get("diskType"),
        "external_id": volume.get("externalId"),
        "id": volume.get("id"),
        "internal_id": volume.get("internalId"),
        "max_iops": volume.get("maxIOPS"),
        "max_storage": volume.get("maxStorage"),
        "name": volume.get("name"),
        "resizeable": flag(volume.get("resizeable")),
        "root_volume": flag(volume.get("rootVolume")),
        "storage_profile": volume.get("storageProfile"),
        "storage_server": _id_name(volume.get("storageServer")),
        "type_id": volume.get("typeId"),
        "unique_id": volume.get("uniqueId"),
        "unit_number": volume.get("unitNumber"),
        "uuid": volume.get("uuid"),
        "volume_zone": _id_name(volume.get("zone")),
        "zone_id": volume.get("zoneId"),
    }


def _container_interface(interface: Raw) -> Raw:
    return {
        "active": flag(interface.get("active")),
        "child_interfaces": _list(interface.get("interfaces"), lambda child: {"id": child.get("id"), "name": child.get("name")}),
        "child_network": _id_name(interface.get("network")),
        "dhcp": flag(interface.get("dhcp")),
        "id": interface.get("id"),
        "ip_address": interface.get("ipAddress"),
        "ip_mode": interface.get("ipMode"),
        "mac_address": interface.get("macAddress"),
        "name": interface.get("name"),
        "network_group": _id_name(interface.get("networkGroup")),
        "network_pool": _id_name(interface.get("networkPool")),
        "pool_assigned": flag(interface.get("poolAssigned")),
        "primary_interface": flag(interface.get("primaryInterface")),
        "public_ip_address": interface.get("publicIpAddress"),
        "subnet": _id_name(interface.get("subnet")),
        "unique_id": interface.get("uniqueId"),
    }


def _server(server: Optional[Raw]) -> Optional[Raw]:
    if server is None:
        return None

    server_type = _obj(server.get("computeServerType"))
    server_os = _obj(server.get("serverOs"))

    return {
        "account": _id_name(server.get("account")),
        "account_id": server.get("accountId"),
        "agent_installed": flag(server.get("agentInstalled")),
        "child_volumes": _list(server.get("volumes"), _child_volume),
        "compute_server_type": None
        if server_type is None
        else {
            "code": server_type.get("code"),
            "external_delete": flag(server_type.get("externalDelete")),
            "format": server_type.get("format"),
            "id": server_type.get("id"),
            "managed": flag(server_type.get("managed")),
            "name": server_type.get("name"),
        },
        "container_interfaces": _list(server.get("interfaces"), _container_interface),
        "container_owner": _pick(server.get("owner"), id="id", username="username"),
        "container_plan": _pick(server.get("plan"), code="code", id="id", name="name"),
        "description": server.get("description"),
        "error_message": server.get("errorMessage"),
        "external_id": server.get("externalId"),
        "external_ip": server.get("externalIp"),
        "host_name": server.get("hostName"),
        "id": server.get("id"),
        "internal_id": server.get("internalId"),
        "internal_ip": server.get("internalIp"),
        "max_cores": server.get("maxCores"),
        "max_memory": server.get("maxMemory"),
        "max_storage": server.get("maxStorage"),
        "platform": server.get("platform"),
        "resource_pool_id": server.get("resourcePoolId"),
        "server_os": None
        if server_os is None
        else {
            "bit_count": server_os.get("bitCount"),
            "category": server_os.get("category"),
            "code": server_os.get("code"),
            "description": server_os.get("description"),
            "id": server_os.get("id"),
            "name": server_os.get("name"),
            "os_family": server_os.get("osFamily"),
            "os_version": server_os.get("osVersion"),
            "platform": server_os.get("platform"),
            "vendor": server_os.get("vendor"),
        },
        "site_id": server.get("siteId"),
        "source_image": _pick(server.get("sourceImage"), code="code", id="id", name="name"),
        "ssh_host": server.get("sshHost"),
        "ssh_port": server.get("sshPort"),
        "status": server.get("status"),
        "status_eta": server.get("statusEta"),
        "status_message": server.get("statusMessage"),
        "status_percent": server.get("statusPercent"),
        "uuid": server.get("uuid"),
        "visibility": server.get("visibility"),
        "zone": _id_name(server.get("zone")),
        "zone_id": server.get("zoneId"),
    }


def _container(container: Raw) -> Raw:
    return {
        "account_id": container.get("accountId"),
        "container_created": flag(container.get("containerCreated")),
        "container_type": _pick(container.get("containerType"), code="code", id="id", name="name"),
        "container_type_set": _pick(container.get("containerTypeSet"), code="code", id="id"),
        "external_domain": container.get("externalDomain"),
        "external_fqdn": container.get("externalFqdn"),
        "external_hostname": container.get("externalHostname"),
        "hostname": container.get("hostname"),
        "id": container.get("id"),
        "instance": _id_name(container.get("instance")),
        "internal_hostname": container.get("internalHostname"),
        "internal_ip": container.get("internalIp"),
        "ip": container.get("ip"),
        "name": container.get("name"),
        "ports": _list(container.get("ports"), _port),
        "server": _server(_obj(container.get("server"))),
        "uuid": container.get("uuid"),
        "volume_created": flag(container.get("volumeCreated")),
    }


def _cluster(cluster: Optional[Raw]) -> Optional[Raw]:
    if cluster is None:
        return None

    return {
        "cluster_type": _pick(cluster.get("type"), code="code", id="id", name="name"),
        "id": cluster.get("id"),
        "name": cluster.get("name"),
    }


# Attributes copied as they are: module attribute -> API key.
SCALARS: Dict[str, str] = {
    "config_group": "configGroup",
    "config_id": "configId",
    "config_role": "configRole",
    "containers": "containers",
    "cores_per_socket": "coresPerSocket",
    "current_deploy_id": "currentDeployId",
    "date_created": "dateCreated",
    "description": "description",
    "display_name": "displayName",
    "domain_name": "domainName",
    "environment": "environment",
    "environment_prefix": "environmentPrefix",
    "error_message": "errorMessage",
    "expire_count": "expireCount",
    "expire_days": "expireDays",
    "host_name": "hostName",
    "hourly_cost": "hourlyCost",
    "hourly_price": "hourlyPrice",
    "id": "id",
    "instance_context": "instanceContext",
    "instance_version": "instanceVersion",
    "labels": "labels",
    "max_cores": "maxCores",
    "max_cpu": "maxCpu",
    "max_memory": "maxMemory",
    "max_storage": "maxStorage",
    "name": "name",
    "network_level": "networkLevel",
    "notes": "notes",
    "power_schedule": "powerSchedule",
    "renew_days": "renewDays",
    "servers": "servers",
    "shutdown_count": "shutdownCount",
    "shutdown_days": "shutdownDays",
    "shutdown_renew_days": "shutdownRenewDays",
    "status": "status",
    "status_eta": "statusEta",
    "status_message": "statusMessage",
    "status_percent": "statusPercent",
    "user_status": "userStatus",
    "uuid": "uuid",
}

# Booleans: true or false, never null (an absent or null one is false).
FLAGS: Dict[str, str] = {
    "auto_scale": "autoScale",
    "expire_warning_sent": "expireWarningSent",
    "firewall_enabled": "firewallEnabled",
    "is_busy": "isBusy",
    "is_scalable": "isScalable",
    "locked": "locked",
    "shutdown_warning_sent": "shutdownWarningSent",
}


def instance_from_api(instance: Raw) -> InstanceModel:
    """Map the instance as GET /api/instances/{id} returns it to the generated InstanceModel.

    Shaped as the attribute names say: the cluster's ``type`` becomes
    ``cluster_type``, a controller's ``controllers_type``, the container's
    server ``owner``/``plan``/``volumes``/``interfaces`` become
    ``container_owner``/``container_plan``/``child_volumes``/``container_interfaces``,
    and ``tenant_id`` repeats ``tenant.id``. ``config`` is the API's own map.
    """
    data: Raw = {name: instance.get(key) for name, key in SCALARS.items()}
    data.update({name: flag(instance.get(key)) for name, key in FLAGS.items()})
    tenant = _id_name(instance.get("tenant"))
    price = _obj(instance.get("instancePrice"))

    data.update(
        cloud=_pick(instance.get("cloud"), id="id", name="name", type="type"),
        cluster=_cluster(_obj(instance.get("cluster"))),
        config=_obj(instance.get("config")),
        connection_info=_list(instance.get("connectionInfo"), lambda info: {"ip": info.get("ip"), "name": info.get("name"), "port": info.get("port")}),
        container_details=_list(instance.get("containerDetails"), _container),
        controllers=_list(instance.get("controllers"), _controller),
        created_by=_pick(instance.get("createdBy"), id="id", username="username"),
        evars=_list(instance.get("evars"), _evar),
        group=_id_name(instance.get("group")),
        instance_price=None
        if price is None
        else {"cost": price.get("cost"), "currency": price.get("currency"), "price": price.get("price"), "unit": price.get("unit")},
        instance_type=_pick(instance.get("instanceType"), category="category", code="code", id="id", image="image", name="name"),
        interfaces=_list(instance.get("interfaces"), _interface),
        layout=_pick(instance.get("layout"), id="id", name="name", provision_type_code="provisionTypeCode", provision_type_id="provisionTypeId"),
        owner=_pick(instance.get("owner"), id="id", username="username"),
        plan=_pick(instance.get("plan"), code="code", id="id", name="name"),
        tags=_list(instance.get("tags"), lambda tag: {"name": tag.get("name"), "value": tag.get("value")}),
        tenant=tenant,
        tenant_id=None if tenant is None else tenant["id"],
        volumes=_list(instance.get("volumes"), _volume),
    )

    return InstanceModel.from_dict(data)


def lookup(module: MorpheusModule) -> Raw:
    def get(instance_id: int) -> Optional[Raw]:
        body = module.request_json("GET", INSTANCE_PATH % instance_id)

        return _obj(body.get("instance")) if isinstance(body, dict) else None

    # The instances endpoint filters ?name= case-insensitively (an ilike
    # without wildcards), and instance names are not unique, so two
    # instances can share a name: find_one fails listing their ids.
    #
    # find_one makes one call for a single page of at most page_size entries
    # (its PAGE_SIZE) and fails the lookup, pointing at id, when the API's
    # total says there are more; it never pages, so no offset is sent.
    def search(name: str, page_size: int) -> Tuple[List[Raw], Optional[int]]:
        body = _obj(module.request_json("GET", INSTANCES_PATH, query={"name": name, "max": page_size})) or {}
        meta = _obj(body.get("meta")) or {}
        total = meta.get("total")

        return _objs(body.get("instances")), total if isinstance(total, int) else None

    return find_one(
        module,
        "instance",
        "instances",
        module.params.get("id"),
        module.params.get("name"),
        get=get,
        search=search,
        id_of=lambda entry: _int(entry.get("id")),
        name_of=lambda entry: entry.get("name"),
    )


def main() -> None:
    # The generated schema carries required_one_of [id, name] itself.
    module = MorpheusModule(schema, supports_check_mode=True)

    instance = instance_from_api(lookup(module))

    module.exit_json(changed=False, instance=instance.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
