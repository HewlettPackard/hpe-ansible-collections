#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: service_plan_info
short_description: Look up a Morpheus service plan
version_added: 0.1.0
description:
  - Look up one service plan in HPE Morpheus by O(id), or by O(name) together
    with O(provision_type_code), and return it.
  - Exactly one of O(id) or O(name) must be given. O(name) requires
    O(provision_type_code), since plan names are only unique within a
    provision type (the same name is commonly seeded for several), and
    O(provision_type_code) requires O(name).
  - Names are matched case-insensitively, as the API filters them (the
    Terraform data source compares them exactly on top of that filter, so a
    differently-cased name finds nothing there). The provision type code
    must match one provision type exactly.
  - O(cloud_id) narrows a name lookup to the plans available in that cloud;
    it disambiguates plans that share a name and provision type across
    clouds or regions (for example Azure). It requires O(name) and
    O(provision_type_code), and is reported back as given.
  - The task fails when no plan matches, or when more than one plan matches
    (the failure lists their C(ids); select one by O(id) or narrow it with
    O(cloud_id)).
  - The plan is reported as the API reports it. RV(service_plan.config_ranges)
    is null when the plan has no custom ranges;
    RV(service_plan.price_set_ids) is sorted.
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.service_plan_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.service_plan_info_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - In check mode the lookup still runs, since it changes nothing.
  - A name lookup reads one page of at most 100 plans of the provision type
    with that name (the Terraform data source reads 250); more fail the
    lookup, which then needs O(id).
  - A plan found by name is read back by id. A sub-tenant can list a private
    plan shared into it through resource permissions but cannot read it by
    id (the API answers 404); such a plan is then reported from the listing
    entry, as the Terraform data source reports every plan.
  - Names are matched by the API's own name filter, an equality test under
    the database's case-insensitive collation, and the lookup then compares
    case-insensitively too. The C(hpe_morpheus_service_plan) data source
    compares exactly on top of that filter, so a differently-cased name
    finds the plan here and nothing there.
'''

EXAMPLES = r'''
- name: Look up a service plan by name and provision type
  hpe.morpheus.service_plan_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: "1 CPU, 4GB Memory"
    provision_type_code: vmware
  register: small_plan

- name: Look up a service plan by id
  hpe.morpheus.service_plan_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42

- name: Select the plan of that name available in one Azure cloud
  hpe.morpheus.service_plan_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Standard_B2s
    provision_type_code: azure
    cloud_id: 7
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.service_plan_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
service_plan:
  description:
    - The service_plan object.
  returned: success
  type: dict
  contains:
    add_volumes:
      description:
        - No description available.
      returned: success
      type: bool
    cloud_id:
      description:
        - >-
          ID of the cloud the service plan must be available in. Disambiguates plans that share a
          name across clouds/regions (e.g. Azure). Requires name and provision_type_code.
      returned: success
      type: int
    code:
      description:
        - The code of the Morpheus service plan
      returned: success
      type: str
    config_ranges:
      description:
        - The min and max ranges that instances using this service plan must conform to.
      returned: success
      type: dict
      contains:
        max_cores:
          description:
            - Custom max cores
          returned: success
          type: int
        max_cores_per_socket:
          description:
            - Custom max cores allowed per socket
          returned: success
          type: int
        max_memory:
          description:
            - Custom max memory in bytes
          returned: success
          type: int
        max_per_disk_size:
          description:
            - Custom max per disk size in GB
          returned: success
          type: int
        max_sockets:
          description:
            - Custom max sockets
          returned: success
          type: int
        max_storage:
          description:
            - Custom max storage in GB
          returned: success
          type: int
        min_cores:
          description:
            - Custom min cores
          returned: success
          type: int
        min_cores_per_socket:
          description:
            - Custom min cores allowed per socket
          returned: success
          type: int
        min_memory:
          description:
            - Custom min memory in bytes
          returned: success
          type: int
        min_per_disk_size:
          description:
            - Custom min per disk size in GB
          returned: success
          type: int
        min_sockets:
          description:
            - Custom min sockets
          returned: success
          type: int
        min_storage:
          description:
            - Custom min storage in GB
          returned: success
          type: int
    cores_per_socket:
      description:
        - Number of cores per CPU
      returned: success
      type: int
    custom_cores:
      description:
        - No description available.
      returned: success
      type: bool
    custom_cpu:
      description:
        - Can be used to enable / disable customizable cpu
      returned: success
      type: bool
    custom_max_memory:
      description:
        - No description available.
      returned: success
      type: bool
    custom_max_storage:
      description:
        - No description available.
      returned: success
      type: bool
    description:
      description:
        - The description of the Morpheus service plan
      returned: success
      type: str
    id:
      description:
        - Morpheus ID of the Object being referenced
      returned: success
      type: int
    max_cores:
      description:
        - Max number of total cores
      returned: success
      type: int
    max_cpu:
      description:
        - Max CPUs
      returned: success
      type: int
    max_disks:
      description:
        - Max disks allowed
      returned: success
      type: int
    max_memory:
      description:
        - Max memory size in bytes
      returned: success
      type: int
    max_storage:
      description:
        - Max storage size in bytes
      returned: success
      type: int
    memory_size_type:
      description:
        - No description available.
      returned: success
      type: str
    name:
      description:
        - The name of the Morpheus service plan. Must not be empty.
      returned: success
      type: str
    price_set_ids:
      description:
        - The IDs of the price sets included in the service plan
      returned: success
      type: list
      elements: int
    provision_type_code:
      description:
        - The provision type code of the Morpheus service plan
      returned: success
      type: str
    sort_order:
      description:
        - Sort order
      returned: success
      type: int
    storage_size_type:
      description:
        - No description available.
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import service_plan_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models

ServicePlanModel = schema.ServicePlanModel
ConfigRangesModel = schema.ServicePlanConfigRangesModel

RANGE_FIELDS = (
    "min_storage",
    "max_storage",
    "min_per_disk_size",
    "max_per_disk_size",
    "min_memory",
    "max_memory",
    "min_cores",
    "max_cores",
    "min_sockets",
    "max_sockets",
    "min_cores_per_socket",
    "max_cores_per_socket",
)


def service_plan_from_api(plan: sdk_models.GetServicePlansServicePlan, cloud_id: Optional[int]) -> ServicePlanModel:
    """Map the SDK's service plan to the generated model, as the data source's servicePlanAsState does."""
    config = unset_to_none(plan.config)
    ranges = unset_to_none(config.ranges) if config is not None else None
    provision_type = plan.provision_type

    config_ranges = None
    if ranges is not None:
        config_ranges = ConfigRangesModel(**{field: unset_to_none(getattr(ranges, field)) for field in RANGE_FIELDS})

    return ServicePlanModel(
        add_volumes=unset_to_none(plan.add_volumes),
        cloud_id=cloud_id,
        code=plan.code,
        config_ranges=config_ranges,
        cores_per_socket=unset_to_none(plan.cores_per_socket),
        custom_cores=plan.custom_cores,
        custom_cpu=plan.custom_cpu,
        custom_max_memory=unset_to_none(plan.custom_max_memory),
        custom_max_storage=unset_to_none(plan.custom_max_storage),
        description=plan.description,
        id=plan.id,
        max_cores=unset_to_none(plan.max_cores),
        max_cpu=unset_to_none(plan.max_cpu),
        max_disks=unset_to_none(plan.max_disks),
        max_memory=plan.max_memory,
        max_storage=plan.max_storage,
        memory_size_type=unset_to_none(config.memory_size_type) if config is not None else None,
        name=plan.name,
        price_set_ids=sorted(price_set.id for price_set in plan.price_sets or [] if price_set.id is not None),
        provision_type_code=provision_type.code if provision_type is not None else None,
        sort_order=plan.sort_order,
        storage_size_type=unset_to_none(config.storage_size_type) if config is not None else None,
    )


def in_cloud(entry: sdk_models.ListServicePlansServicePlan, cloud_id: int) -> bool:
    """Whether the plan is available in the cloud: the data source's servicePlanInZone."""
    return any(zone.id == cloud_id for zone in entry.zones or [])


def from_list_entry(entry: sdk_models.ListServicePlansServicePlan) -> sdk_models.GetServicePlansServicePlan:
    """The list entry as the GET shape: the data source's servicePlanFromListEntry.

    Both models are generated from the same API object; the entry is
    round-tripped through its JSON, so no field is mapped by hand.
    """
    # Imported here: the SDK is optional at import time (MorpheusModule
    # reports it missing), and this runs only after an SDK call.
    from openapi import models  # pylint: disable=import-outside-toplevel

    return models.GetServicePlansServicePlan.model_validate(entry.model_dump(mode="json", by_alias=True))


def provision_type_id(module: MorpheusModule, code: str) -> int:
    """The id of the one provision type with exactly this code, as the data source resolves it."""
    with module.api_call("looking up provision type %r" % code):
        response = module.sdk.provisioning.list_provision_types(code=code)

    entries = response.provision_types or []
    matches = [entry for entry in entries if entry.code == code]

    if not matches:
        # The API's code filter is case-insensitive; the match is exact, as
        # the data source's is, so name what the API did match.
        known = sorted({entry.code for entry in entries if entry.code})
        module.fail_json(
            msg="provision type with code %r not found%s" % (code, "; the API matched %s" % ", ".join(repr(k) for k in known) if known else "")
        )

    if len(matches) > 1:
        module.fail_json(msg="multiple provision types with code %r found" % code, ids=[entry.id for entry in matches])

    if matches[0].id is None:
        module.fail_json(msg="id not found for provision type with code %r" % code)

    return matches[0].id


def lookup(module: MorpheusModule) -> sdk_models.GetServicePlansServicePlan:
    code: Optional[str] = module.params.get("provision_type_code")
    cloud_id: Optional[int] = module.params.get("cloud_id")
    listed: Dict[int, sdk_models.ListServicePlansServicePlan] = {}

    def get(plan_id: int) -> Optional[sdk_models.GetServicePlansServicePlan]:
        try:
            return module.sdk.service_plans.get_service_plans(id=plan_id).service_plan
        except Exception as err:  # noqa: BLE001 - only a 404 of a listed plan is handled here
            # The data source never re-reads a plan it found by name, because
            # GET /api/service-plans/{id} can answer 404 for a plan the listing
            # returned (datasources/serviceplan/datasource.go,
            # servicePlanFromListEntry): the listing admits a private plan
            # shared into the caller's tenant through resource permissions
            # (ServicePlansController.loadServicePlans), but the show does not
            # (loadServicePlan has no such branch), so a sub-tenant sees the
            # plan listed and its read 404s. Report that plan from its listing
            # entry instead; a plain id lookup still fails on the 404.
            if plan_id in listed and module.is_not_found(err):
                return from_list_entry(listed[plan_id])
            raise

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListServicePlansServicePlan], Optional[int]]:
        # The provision type is resolved here, inside the lookup, so a blank
        # name is refused before any call.
        if code is None:  # unreachable: required_by makes name need provision_type_code
            raise AssertionError("provision_type_code is required with name")
        type_id = provision_type_id(module, code)

        response = module.sdk.service_plans.list_service_plans(name=name, provision_type_id=type_id, include_zones=True, max=page)
        entries = response.service_plans or []
        meta = response.meta
        total = meta.total if meta is not None else None

        if total is not None and total > len(entries):
            # More plans than one page: hand back the page and the total so
            # the lookup fails with its more-than-one-page message.
            return entries, total

        matches = [
            entry
            for entry in entries
            if entry.provision_type is not None
            and entry.provision_type.code == code
            and (cloud_id is None or in_cloud(entry, cloud_id))
        ]
        listed.update((entry.id, entry) for entry in matches if entry.id is not None)

        # The total counts the server's matches before the provision type
        # code and cloud filters above, so it no longer describes the
        # entries returned.
        return matches, None

    return find_one(
        module,
        "service plan",
        "service plans",
        module.params.get("id"),
        module.params.get("name"),
        get=get,
        search=search,
        id_of=lambda entry: entry.id,
        name_of=lambda entry: entry.name,
    )


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    plan = service_plan_from_api(lookup(module), module.params.get("cloud_id"))

    module.exit_json(changed=False, service_plan=plan.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
