# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Hand-written option documentation for the hpe.morpheus.option_source_value_info
# module, kept in step with schemas/option_source_value_info.py by hand: the
# provider's data source has no specs/ entry, so nothing is generated. The
# descriptions are ported from optionsourcecommon.InputAttributes() and
# optionsourcevalue/datasource.go in terraform-provider-hpe.
#
# Extend from a module with:
#
#   extends_documentation_fragment:
#     - hpe.morpheus.option_source_value_info

from __future__ import annotations


class ModuleDocFragment:
    DOCUMENTATION = r'''
options:
  source:
    description:
      - The option source name, as the API names it, for example C(zonePools),
        C(zoneNetworkOptions), C(groups), C(scvmmLibraryShares). Must not be empty.
    type: str
    required: true
  service_type:
    description:
      - Selects the two-segment path C(/api/options/{service_type}/{source}), which is
        how a source defined on a cloud-specific service is reached, for example
        V(scvmm) for C(scvmmLibraryShares). A source that needs one and is called
        without it fails with a generic server error.
    type: str
  parameters:
    description:
      - Parameters for the source, keyed as the API names them (C(zoneId),
        C(layoutId), ...). Values are sent as strings.
      - Morpheus reads parameters from two places, the query string and
        C(config[<key>]), and a parameter in the wrong place is silently ignored
        rather than rejected, so by default each key is sent in both (see
        O(parameter_style)).
      - The typed arguments below are shortcuts for the common keys; a key given
        both ways is an error.
      - Morpheus sets C(accountId) (and a few internal keys) itself on every
        option-source call and discards the value supplied; such a key produces a
        warning.
    type: dict
  parameter_style:
    description:
      - Where each parameter is placed. V(auto) (the default when omitted) sends it
        both in the query string and as C(config[<key>]); V(top_level) and
        V(config) send it in one place only. Use them only for a source that
        misbehaves when a parameter is duplicated.
    type: str
    choices: [auto, top_level, config]
  collection:
    description:
      - For a source that returns an object of lists rather than a single list
        (C(zoneNetworkOptions) returns C(networks), C(networkGroups),
        C(networkSubnets) and C(networkTypes)), the list to read.
      - Required for such a source; the error names the lists available. Not
        allowed for a source that returns a list.
    type: str
  cloud_id:
    description:
      - The cloud to evaluate the source in. Sent as C(zoneId), the API's name for
        a cloud (and as C(cloudId), which some newer sources read instead).
    type: int
  phrase:
    description:
      - A search phrase, for sources that narrow by name server-side. Sent as
        C(phrase).
    type: str
  parent_id:
    description:
      - The id of the object a dependent source is scoped to, such as the load
        balancer for its pools or the network server for its objects. Sent as
        C(parentId) (and C(parentid), which some sources read).
    type: int
  credential_id:
    description:
      - The id of a credential, for sources that authenticate to a target system
        (SCVMM, Amazon, OpenStack). Sent as C(credential.type). This is the route
        for secrets; never put them in O(parameters).
    type: int
  group_id:
    description:
      - The group (site) to evaluate the source for. Sent as both C(groupId) and
        C(siteId), since sources read one or the other.
    type: int
  layout_id:
    description:
      - The instance type layout that gives a provisioning source its context; the
        provisioning wizard's sources (C(zonePools), C(zoneNetworkOptions)) return
        an empty list without one. Sent as C(layoutId).
    type: int
  provision_type_code:
    description:
      - The provision type code (V(kvm), V(vmware), ...) as an alternative to
        O(layout_id). Sent as both C(provisionTypeCode) and C(provisionType), since
        sources read one or the other.
    type: str
  provision_type_id:
    description:
      - The provision type by id, for the sources that read the id rather than the
        code (C(zonePools) reads both; C(storageControllerTypes) reads only the id).
        Sent as C(provisionTypeId).
    type: int
  pool_id:
    description:
      - The resource pool to scope a provisioning source to, as C(pool-<id>) or a
        bare id (the form C(zonePools) returns as its value). Sent as C(poolId).
    type: str
  plan_id:
    description:
      - The service plan, for sources whose options depend on it (plan-scoped
        sizing and storage options). Sent as C(planId).
    type: int
  server_group_id:
    description:
      - The cluster (server group), for sources scoped to one (its VMs, hosts,
        affinity groups, datastores). Sent as C(serverGroupId).
    type: int
  provider_id:
    description:
      - The backup provider, for the backup and replication sources scoped to one.
        Sent as C(providerId).
    type: int
  name:
    description:
      - The display label of the value to select. When set, only values with
        exactly this name are considered. Also returned.
    type: str
  value:
    description:
      - The value to select, for example V(pool-2). When set, only values with
        exactly this value are considered. Also returned, as the value to use in
        configuration (the source's C(value), or its C(id) when it has no
        C(value)).
    type: str
'''
