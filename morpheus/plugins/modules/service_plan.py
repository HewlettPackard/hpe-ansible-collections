#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: service_plan
short_description: Manage Morpheus service plans
version_added: 0.1.0
description:
  - Create, update or delete a service plan in HPE Morpheus. Service plans
    determine the memory, storage and core configuration offered when an
    instance is provisioned or reconfigured.
  - An existing plan is located by O(id) when given, otherwise by O(name).
    Names are matched exactly and case-sensitively, and they are not unique
    (the seeded plans share names across provision types), so when several
    plans carry the name the module fails and lists their ids; select one by
    O(id). To rename a plan select it by O(id). The lookup cannot see hidden
    plans or plans that are not provisionable (such as some plugin-seeded
    plans); select those by O(id) too.
  - Deactivated plans are found and managed like active ones. Plans that have
    been deleted are not found, so a plan can be created again under the name
    (but not the code, since Morpheus refuses to create a plan with the code of a
    plan that is not deleted, and the module refuses to change a plan's code
    to one another such plan carries).
  - Creating a plan requires O(name), O(code), O(provision_type_code),
    O(max_memory), O(max_storage) and O(cores_per_socket); updating or deleting
    one only needs O(id) or O(name).
  - Omitted arguments leave the corresponding attributes unchanged.
    The module sends only attributes that differ. O(config_ranges) manages
    only the sub-options you provide, so you can set some ranges without
    changing the others. Once set, a range cannot be removed.
  - Set O(description), O(price_set_ids) or O(max_disks) to V(null) to clear
    it. An empty string clears O(description) too, and an empty list
    O(price_set_ids). O(price_set_ids) is the complete list of price sets the
    plan carries; price sets not listed are removed.
  - O(max_cores), O(max_cpu), O(max_disks) and O(sort_order) are only sent when
    the task sets them, so a plan created without O(max_disks) has no disk
    count limit. Morpheus would store a literal V(0) as a limit that rejects
    every instance on the plan, so the module refuses O(max_disks=0); V(null)
    clears the limit, as the Morpheus UI does.
  - For plans synchronised from a cloud, the API silently ignores changes to
    the name, code, description, limits, flags or provision type. The module
    rejects these changes instead. Their
    O(price_set_ids), O(memory_size_type), O(storage_size_type) and
    O(config_ranges) can be changed, and they can be deleted with
    O(state=absent).
  - Morpheus answers a validation failure (a duplicate O(code), a range whose
    minimum exceeds its maximum, an unknown price set) with a successful HTTP
    status and an error payload; the module reports those as failures.
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.service_plan_gen
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.service_plan_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - The ranges in O(config_ranges) only take effect when the matching flag is
    enabled, V(custom_max_memory) for the memory range, V(custom_max_storage)
    for the storage range, V(custom_cores) for the cores range and
    V(add_volumes) for the per-disk size range. Setting a range while the task
    sets its flag to V(false) is rejected before anything is sent.
  - The memory ranges in O(config_ranges) are bytes on every appliance
    version. Morpheus 9.1 and later store them in whole units of
    O(memory_size_type), so the module converts what it sends there, and a
    byte value that is not a whole number of the unit is refused.
  - Morpheus validates O(cores_per_socket) against O(max_cores) (it cannot
    exceed it, and must divide it) and the socket and cores-per-socket ranges
    against both; a plan created without O(max_cores) has one core. Morpheus
    reports a O(cores_per_socket) of V(0) as V(1); the module compares the two
    as the same value.
  - With O(provision_type_code=manual) Morpheus forces the memory, storage,
    core and CPU limits to V(0) and the custom flags to V(true), and clears
    O(max_disks); state the values that way in the task or every run reports a
    change.
  - A plan's stored configuration must already contain a ranges object before
    ranges can be added. Morpheus silently drops them otherwise, and the API
    cannot add that object later. Plans created by this module always have
    one. Plans created without ranges in the Morpheus UI or Terraform do not.
    The module refuses to set O(config_ranges) on those plans. Recreate such
    a plan to use ranges.
  - Morpheus reports, and accepts in O(price_set_ids), only price sets that are
    active, so a deactivated price set disappears from the plan's list and cannot
    be sent again until it is reactivated.
  - After an update the module reads the plan back and fails when an attribute
    it changed was not stored as requested.
'''

EXAMPLES = r'''
- name: Ensure a 4 GB KVM plan exists
  hpe.morpheus.service_plan:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: 2 CPU, 4GB Memory
    code: kvm-2-4096
    provision_type_code: kvm
    max_memory: 4294967296
    max_storage: 0
    max_cores: 2
    cores_per_socket: 1
    custom_max_storage: true
    config_ranges:
      min_storage: 10
      max_storage: 100
    price_set_ids:
      - 14
    state: present

- name: Rename a plan and clear its description
  hpe.morpheus.service_plan:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    name: 2 CPU, 4GB Memory (legacy)
    description: null

- name: Remove every price set from a plan
  hpe.morpheus.service_plan:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: 2 CPU, 4GB Memory
    price_set_ids: []

- name: Remove a plan by id
  hpe.morpheus.service_plan:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.service_plan_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
service_plan:
  description:
    - The service_plan object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    add_volumes:
      description:
        - Can be used to enable / disable ability to add volumes
      returned: success
      type: bool
    code:
      description:
        - Service plan code, must be unique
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
        - Can be used to enable / disable customizable cores
      returned: success
      type: bool
    custom_cpu:
      description:
        - Can be used to enable / disable customizable cpu
      returned: success
      type: bool
    custom_max_memory:
      description:
        - Can be used to enable / disable customizable memory.
      returned: success
      type: bool
    custom_max_storage:
      description:
        - Can be used to enable / disable customizable storage
      returned: success
      type: bool
    description:
      description:
        - Service plan description
      returned: success
      type: str
    id:
      description:
        - The ID of the service plan
      returned: success
      type: int
    max_cores:
      description:
        - Max number of total cores
      returned: success
      type: int
    max_cpu:
      description:
        - Max CPU's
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
        - Specifies range min / max memory multiplier
      returned: success
      type: str
    name:
      description:
        - Service plan name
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
        - Specifies range min / max storage multiplier
      returned: success
      type: str
'''

import time

from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils import version_check
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import service_plan_gen as schema

if TYPE_CHECKING:
    # Type checking only: lets pyright verify every SDK attribute used below.
    from openapi import models as sdk_models
    from openapi.provisioning import Provisioning
    from openapi.service_plans import ServicePlans

ServicePlanModel = schema.ServicePlanModel
ConfigRangesModel = schema.ServicePlanConfigRangesModel

# Every generated argument is in exactly one of UPDATABLE_FIELDS and
# NOT_UPDATABLE (a unit test checks it), so a regenerated schema with a new
# attribute fails until someone decides how the module manages it.

# Compared against the existing plan; the differing ones are sent in the PUT.
UPDATABLE_FIELDS = [
    "add_volumes",
    "code",
    "config_ranges",
    "cores_per_socket",
    "custom_cores",
    "custom_cpu",
    "custom_max_memory",
    "custom_max_storage",
    "description",
    "max_cores",
    "max_cpu",
    "max_disks",
    "max_memory",
    "max_storage",
    "memory_size_type",
    "name",
    "price_set_ids",
    "provision_type_code",
    "sort_order",
    "storage_size_type",
]

# Arguments never sent in an update, and why.
NOT_UPDATABLE: Dict[str, str] = {
    "id": "the selector; ids are assigned by the API",
    "state": "module control, not a service plan attribute",
}

# Root attribute -> field of the SDK's request models (the create and update
# models name these alike; the wire key is the field's alias). Values are
# converted by wire_value().
ROOT_KEYS: Dict[str, str] = {
    "add_volumes": "add_volumes",
    "code": "code",
    "cores_per_socket": "cores_per_socket",
    "custom_cores": "custom_cores",
    "custom_cpu": "custom_cpu",
    "custom_max_memory": "custom_max_memory",
    "custom_max_storage": "custom_max_storage",
    "description": "description",
    "max_cores": "max_cores",
    "max_cpu": "max_cpu",
    "max_disks": "max_disks",
    "max_memory": "max_memory",
    "max_storage": "max_storage",
    "name": "name",
    "price_set_ids": "price_sets",  # priceSets: [{"id": ...}], the complete list
    "provision_type_code": "provision_type",  # provisionType: {"id": ...}, resolved from the code
    "sort_order": "sort_order",
}

# Attributes that live under the plan's config object -> field of the SDK's
# config models (AddServicePlansConfig / UpdateServicePlansConfig).
CONFIG_KEYS: Dict[str, str] = {
    "config_ranges": "ranges",
    "memory_size_type": "memory_size_type",
    "storage_size_type": "storage_size_type",
}

# The sub-options of config_ranges, named as the SDK's ranges models name them.
RANGE_FIELDS = sorted(schema.ARGUMENT_SPEC["config_ranges"]["options"])

# Each range only takes effect when its flag is enabled (the provider's
# ValidateConfig): a range set while the task sets the flag to false is a
# mistake, refused before anything is sent.
RANGE_FLAGS: Dict[str, str] = {
    "min_memory": "custom_max_memory",
    "max_memory": "custom_max_memory",
    "min_storage": "custom_max_storage",
    "max_storage": "custom_max_storage",
    "min_cores": "custom_cores",
    "max_cores": "custom_cores",
    "min_per_disk_size": "add_volumes",
    "max_per_disk_size": "add_volumes",
}

# Nullable attributes a null clears: description goes out as an explicit
# JSON null (an empty string clears it too), the price sets as an empty list
# (so does an empty list), and the disk count limit as an explicit null. A
# max_disks of 0 is refused: Morpheus would store it as a limit that rejects
# every instance on the plan (MORPH-18341), where the UI maps a 0 to null.
CLEARABLE_STRINGS = ["description"]
CLEARABLE_INTS = ["max_disks"]
CLEARABLE_LISTS = ["price_set_ids"]
CLEARABLE = CLEARABLE_STRINGS + CLEARABLE_INTS + CLEARABLE_LISTS

# The attributes the API binds only on an editable plan. update() binds a
# plan Morpheus synchronised from a cloud (editable: false) with
# include: ['active'], so a change to any of these is accepted and ignored;
# the config keys and the price sets are applied regardless of editable (the
# Morpheus UI prices synchronised plans the same way).
NON_EDITABLE_IGNORED = [name for name in UPDATABLE_FIELDS if name not in ("price_set_ids", "config_ranges", "memory_size_type", "storage_size_type")]


def ranges_dict(ranges: Optional[ConfigRangesModel]) -> Dict[str, Any]:
    """The sub-options of a ranges model that are set, by name."""
    if ranges is None:
        return {}

    return {name: getattr(ranges, name) for name in RANGE_FIELDS if getattr(ranges, name) is not None}


def ranges_changes(desired: Optional[ConfigRangesModel], current: Optional[ConfigRangesModel]) -> Dict[str, Any]:
    """The ranges the task sets to a value different from the appliance's.

    Sub-options the task leaves out are not compared: the API merges the
    ranges key by key, so they are left alone.
    """
    have = ranges_dict(current)

    return {name: value for name, value in ranges_dict(desired).items() if have.get(name) != value}


# config_ranges.min_memory and max_memory are in bytes: that is how Morpheus
# stores them and compares them with an instance's memory, and how the module
# has always taken them.
#
# From Morpheus 9.1 the API treats the memory ranges of a request as being in
# the request's memorySizeType -- mb or gb, the unit the UI shows them in --
# and multiplies them into bytes before storing them (the UI sends MB or GB
# figures; before 9.1 it stored them as sent, which was the bug). A request
# of byte values would therefore store bytes x 1 MiB. The module keeps its
# byte values and, on an appliance that converts, sends them divided by the
# unit, which the appliance multiplies back; what it reads back is bytes on
# every version, so check_stored() compares the configured bytes regardless.
# MORPH-21130.
MEMORY_RANGE_NORMALIZED_FROM = "9.1.0"
MEMORY_RANGE_FIELDS = ("max_memory", "min_memory")

ONE_MIB = 1 << 20
ONE_GIB = 1 << 30


def memory_range_divisor(module: MorpheusModule, memory_size_type: Optional[str]) -> int:
    """What the configured memory-range bytes are divided by before being sent.

    The memory size type's bytes on an appliance that converts them back into
    bytes (9.1 and later), 1 on an older one that stores them as sent. An
    unreadable version is refused rather than guessed: either wrong guess
    stores a corrupted range before check_stored() could report it.
    """
    version, _reported, reason = version_check.appliance_version(module, "memory ranges")

    if version is None:
        module.fail_json(
            msg="cannot send config_ranges.min_memory/max_memory: %s, so whether this appliance stores a request's "
            "memory ranges as bytes (before 9.1) or as whole units of memory_size_type (9.1 and later) cannot be told" % reason
        )

    if not version_check.version_at_least(version, version_check.parse_minimum_version(MEMORY_RANGE_NORMALIZED_FROM)):
        return 1

    return ONE_GIB if (memory_size_type or "").lower() == "gb" else ONE_MIB


def wire_memory_ranges(ranges: Dict[str, Any], divisor: int, memory_size_type: Optional[str]) -> Tuple[Dict[str, Any], List[str]]:
    """The ranges payload with its memory values divided by the unit, and the values that cannot be.

    On an appliance that stores whole units, a byte value that is not a whole
    number of memory_size_type cannot be stored as configured, so it is
    refused rather than silently rounded.
    """
    if divisor == 1:
        return ranges, []

    wired = dict(ranges)
    problems: List[str] = []

    for name in MEMORY_RANGE_FIELDS:
        value = ranges.get(name)

        if value is None:
            continue

        if value % divisor:
            problems.append(
                "config_ranges.%s = %d bytes is not a whole number of %s: Morpheus 9.1 and later store a plan's "
                "memory ranges in whole units of memory_size_type (%d bytes each); use a multiple, or change "
                "memory_size_type" % (name, value, (memory_size_type or "mb").upper(), divisor)
            )
            continue

        wired[name] = value // divisor

    return wired, problems


def normalize_desired(desired: ServicePlanModel) -> ServicePlanModel:
    """Turn the empty string -- the clear's alias on the description -- into None and sort the price set ids."""
    if desired.description == "":
        desired.description = None

    if desired.price_set_ids is not None:
        desired.price_set_ids = sorted(set(desired.price_set_ids))

    return desired


def same_value(name: str, desired: Any, current: Any) -> bool:
    """Whether a desired attribute value matches the appliance's."""
    if name == "price_set_ids":
        return set(desired or []) == set(current or [])

    # The API reports a cores-per-socket of 0 (or null) as 1.
    if name == "cores_per_socket":
        return (desired or 1) == (current or 1)

    return desired == current


def wire_value(name: str, value: Any, provision_type_id: Optional[int] = None) -> Any:
    """The request-model value of a root attribute; None (a clear) stays an explicit null."""
    if name == "price_set_ids":
        return [{"id": price_set_id} for price_set_id in (value or [])]
    if name == "provision_type_code":
        return {"id": provision_type_id}

    return value


def check_range_flags(params: Dict[str, Any]) -> List[str]:
    """Ranges the task sets while setting the flag that enables them to false."""
    ranges = params.get("config_ranges") or {}
    problems: List[str] = []

    for name in RANGE_FIELDS:
        flag = RANGE_FLAGS.get(name)

        if ranges.get(name) is None or flag is None or params.get(flag) is not False:
            continue

        problems.append("config_ranges.%s is set but %s is false; set %s to true to use the range" % (name, flag, flag))

    return problems


def create_body(fields: Dict[str, Any]) -> Dict[str, Any]:
    """The POST body (wire keys) for a set of create-model fields.

    Validated through the SDK's create model (which enforces the attributes
    the API requires), then dumped with exclude_unset so that the model's
    own spec defaults (editable, customMaxDataStorage, ...) and, above all,
    the optional limits the task left out stay out of the request: a
    maxDisks sent as 0 makes Morpheus reject every instance on the plan
    (MORPH-18341).
    """
    # Imported on use: MorpheusModule reports a missing SDK before any call.
    from openapi import models as request_models

    model = request_models.AddServicePlansServicePlan.model_validate(fields)

    return {"servicePlan": model.model_dump(mode="json", by_alias=True, exclude_unset=True)}


def update_body(fields: Dict[str, Any]) -> Dict[str, Any]:
    """The PUT body (wire keys) for a set of update-model fields.

    Dumped with exclude_unset: the SDK's update model otherwise serialises
    editable and both size types for every request that leaves them out,
    which would reset the size types on each partial update. A field set to
    None (the description clear, the max_disks clear) still serialises as an
    explicit JSON null.
    """
    from openapi import models as request_models

    model = request_models.UpdateServicePlansServicePlan.model_validate(fields)

    return {"servicePlan": model.model_dump(mode="json", by_alias=True, exclude_unset=True)}


def ranges_cannot_be_added(api: sdk_models.GetServicePlansServicePlan) -> bool:
    """True for a plan whose stored configuration has keys but no ranges object.

    The update handler merges the request's ranges into the stored
    configuration's ranges map and copies the other keys over; a stored
    configuration with keys but no ranges map has nothing to merge into, and
    the ranges are dropped without an error. Only an empty configuration gets
    a fresh map (the appliance's fallback), and nothing in the API adds the
    map to an existing one. Plans created without a range in the UI or by the
    Terraform provider look like this; this module always stores one.
    """
    config = unset_to_none(api.config)

    if config is None:
        return False

    has_other_keys = any(unset_to_none(getattr(config, name)) is not None for name in ("storage_size_type", "memory_size_type"))

    return has_other_keys and unset_to_none(config.ranges) is None


def service_plan_from_api(api: sdk_models.GetServicePlansServicePlan) -> ServicePlanModel:
    """Map the SDK's service plan response model to the generated ServicePlanModel."""
    config = unset_to_none(api.config)
    ranges = unset_to_none(config.ranges) if config is not None else None

    config_ranges = None
    if ranges is not None:
        values = {name: unset_to_none(getattr(ranges, name)) for name in RANGE_FIELDS}
        # An empty or all-null ranges object is "no ranges", not a block of nulls.
        if any(value is not None for value in values.values()):
            config_ranges = ConfigRangesModel(**values)

    price_sets: List[sdk_models.GetServicePlansPriceSet] = unset_to_none(api.price_sets) or []

    return ServicePlanModel(
        id=api.id,
        name=api.name,
        code=api.code,
        description=unset_to_none(api.description),
        add_volumes=unset_to_none(api.add_volumes),
        config_ranges=config_ranges,
        cores_per_socket=unset_to_none(api.cores_per_socket),
        custom_cores=api.custom_cores,
        custom_cpu=api.custom_cpu,
        custom_max_memory=unset_to_none(api.custom_max_memory),
        custom_max_storage=unset_to_none(api.custom_max_storage),
        max_cores=unset_to_none(api.max_cores),
        max_cpu=unset_to_none(api.max_cpu),
        max_disks=unset_to_none(api.max_disks),
        max_memory=api.max_memory,
        max_storage=api.max_storage,
        memory_size_type=unset_to_none(config.memory_size_type) if config is not None else None,
        storage_size_type=unset_to_none(config.storage_size_type) if config is not None else None,
        price_set_ids=sorted(price_set.id for price_set in price_sets if price_set.id is not None),
        provision_type_code=api.provision_type.code if api.provision_type is not None else None,
        sort_order=api.sort_order,
    )


def service_plan_result(plan: ServicePlanModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute the API reports, never the write-only ones."""
    data = plan.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


class ServicePlanManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params

        problems = check_range_flags(module.params)
        if problems:
            module.fail_json(msg="; ".join(problems))

        module.refuse_zero(CLEARABLE_INTS)
        self.desired = normalize_desired(ServicePlanModel.from_dict(module.params))
        module.clear_lists(self.desired, CLEARABLE_LISTS)

    @property
    def service_plans(self) -> ServicePlans:
        return self.module.sdk.service_plans

    @property
    def provisioning(self) -> Provisioning:
        return self.module.sdk.provisioning

    def is_set(self, name: str) -> bool:
        """True when the task's value for the argument is to be applied: a value, or a null on a clearable attribute."""
        return self.module.supplied(name, clearable=name in CLEARABLE)

    # -- lookup -------------------------------------------------------------

    def find(self) -> Optional[sdk_models.GetServicePlansServicePlan]:
        """Return the SDK model of the targeted plan, or None."""
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_id(self, plan_id: int) -> Optional[sdk_models.GetServicePlansServicePlan]:
        try:
            response = self.service_plans.get_service_plans(id=plan_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading service plan %s" % plan_id):
                raise

        return self.plan_object(response, plan_id)

    def get(self, plan_id: int) -> sdk_models.GetServicePlansServicePlan:
        """Return the SDK model of a plan that is known to exist."""
        with self.module.api_call("reading service plan %s" % plan_id):
            response = self.service_plans.get_service_plans(id=plan_id)

        return self.plan_object(response, plan_id)

    def plan_object(self, response: sdk_models.GetServicePlansResponse, plan_id: int) -> sdk_models.GetServicePlansServicePlan:
        if response.service_plan is None:
            self.module.fail_json(msg="reading service plan %s: the API returned no service plan object" % plan_id)

        return response.service_plan

    def find_by_name(self, name: str) -> Optional[sdk_models.GetServicePlansServicePlan]:
        # The API filters the name exactly but by database collation, which
        # is case-insensitive, so walk every page and keep the exact matches.
        # includeInactive brings deactivated plans in (they are managed like
        # active ones), and with them the deleted plans, which answer 404.
        candidates: List[int] = []
        offset = 0

        while True:
            with self.module.api_call("looking up service plan %r" % name):
                response = self.service_plans.list_service_plans(name=name, include_inactive=True, max=100, offset=offset)

            rows = response.service_plans or []
            candidates.extend(row.id for row in rows if row.name == name and row.id is not None)

            total = response.meta.total if response.meta is not None and response.meta.total is not None else 0
            offset += len(rows)

            if not rows or offset >= total:
                break

        # The list entries are summaries, and the deleted plans among them
        # are only told apart by the 404 they answer; fetch the full objects.
        found = [plan for plan in (self.find_by_id(plan_id) for plan_id in candidates) if plan is not None]

        if not found:
            return None

        if len(found) > 1:
            self.module.fail_json(
                msg="looking up service plan %r: %d plans match; use id to select one" % (name, len(found)),
                ids=sorted(plan.id for plan in found if plan.id is not None),
            )

        return found[0]

    def provision_type_id(self, code: str) -> int:
        """The id of the provision type with the given code."""
        with self.module.api_call("looking up provision type %r" % code):
            response = self.provisioning.list_provision_types(code=code, max=100)

        matches = [pt for pt in response.provision_types or [] if pt.code == code]

        if not matches:
            self.module.fail_json(msg="provision type %r not found" % code)

        if len(matches) > 1:
            self.module.fail_json(msg="%d provision types have the code %r" % (len(matches), code))

        provision_type_id = matches[0].id

        if provision_type_id is None:
            self.module.fail_json(msg="provision type %r: the API returned it without an id" % code)

        return provision_type_id

    def code_holders(self, code: str, what: str) -> List[int]:
        """The ids of the plans that are not deleted and carry ``code``.

        The create handler refuses a code another plan that is not deleted
        carries; the update handler does not check, and the domain has no
        uniqueness constraint, so a code change has to be checked here with
        the create-time rule. The ``code`` filter of the listing is not in the
        specification, hence the raw request; like ``name`` it is an exact
        match by database collation, so the code is compared again here, and
        the deleted plans the inactive listing includes are told apart by the
        404 they answer.
        """
        candidates: List[int] = []
        offset = 0

        while True:
            with self.module.api_call(what):
                response = self.module.request_json(
                    "GET", "/api/service-plans", query={"code": code, "includeInactive": "true", "max": 100, "offset": offset}
                )

            rows = response.get("servicePlans") if isinstance(response, dict) else None
            rows = [row for row in rows or [] if isinstance(row, dict)]
            candidates.extend(row["id"] for row in rows if row.get("code") == code and isinstance(row.get("id"), int))

            meta = response.get("meta") if isinstance(response, dict) else None
            total = (meta or {}).get("total") or 0
            offset += len(rows)

            if not rows or offset >= total:
                break

        return sorted(plan.id for plan in (self.find_by_id(plan_id) for plan_id in candidates) if plan is not None and plan.id is not None)

    # -- the API's result envelope ----------------------------------------

    def ensure_success(self, what: str, response: Any) -> Dict[str, Any]:
        """Fail when a POST/PUT answered with success: false.

        Morpheus reports validation failures (a duplicate code, a range whose
        minimum exceeds its maximum, an unknown price set, ...) with HTTP 200
        and a {success: false, errors: {...}} body, which the generated
        response models cannot carry.
        """
        if not isinstance(response, dict):
            self.module.fail_json(msg="%s: the API returned no result object" % what, response=response)

        if response.get("success") is False:
            errors = response.get("errors")
            message = response.get("msg")

            if not message and isinstance(errors, dict):
                message = "; ".join("%s: %s" % (field, problem) for field, problem in sorted(errors.items()))

            result: Dict[str, Any] = {"msg": "%s: %s" % (what, message or "the API reported a failure")}

            if errors:
                result["errors"] = errors

            self.module.fail_json(**result)

        return response

    # -- comparison ---------------------------------------------------------

    def changes(self, current: ServicePlanModel) -> Dict[str, Any]:
        """Updatable attributes the playbook sets to a value different from the appliance.

        ``changes["config_ranges"]`` holds only the sub-options that change.
        """
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not self.is_set(name):
                continue

            want = getattr(self.desired, name)

            if name == "config_ranges":
                diff = ranges_changes(want, current.config_ranges)

                if diff:
                    changed[name] = diff

                continue

            if not same_value(name, want, getattr(current, name)):
                changed[name] = want

        return changed

    def stored_mismatches(self, changes: Dict[str, Any], updated: ServicePlanModel) -> List[str]:
        """Attributes the update changed that do not read back as requested."""
        mismatched: List[str] = []

        for name, want in changes.items():
            if name == "config_ranges":
                mismatched.extend("config_ranges.%s" % sub for sub in ranges_changes(ConfigRangesModel.from_dict(want), updated.config_ranges))
            elif not same_value(name, want, getattr(updated, name)):
                mismatched.append(name)

        return mismatched

    def check_stored(self, what: str, changes: Dict[str, Any], updated: ServicePlanModel) -> None:
        """Fail when an attribute the update changed does not read back as requested."""
        mismatched = self.stored_mismatches(changes, updated)

        if mismatched:
            self.module.fail_json(
                msg="%s: Morpheus did not store the requested value of %s" % (what, ", ".join(sorted(mismatched))),
                service_plan=service_plan_result(updated),
            )

    # -- payloads -----------------------------------------------------------

    def wired_ranges(self, what: str, ranges: Dict[str, Any], memory_size_type: Optional[str]) -> Dict[str, Any]:
        """The ranges payload as it goes on the wire: memory ranges in the unit the appliance stores."""
        if not any(ranges.get(name) is not None for name in MEMORY_RANGE_FIELDS):
            return ranges

        wired, problems = wire_memory_ranges(ranges, memory_range_divisor(self.module, memory_size_type), memory_size_type)

        if problems:
            self.module.fail_json(msg="%s: %s" % (what, "; ".join(problems)))

        return wired

    def create_fields(self, provision_type_id: int) -> Dict[str, Any]:
        """The create-model fields for the desired plan."""
        d = self.desired
        fields: Dict[str, Any] = {}

        for name, key in ROOT_KEYS.items():
            value = getattr(d, name)

            if value is not None:
                fields[key] = wire_value(name, value, provision_type_id)

        config: Dict[str, Any] = {}

        for name in ("memory_size_type", "storage_size_type"):
            if getattr(d, name) is not None:
                config[CONFIG_KEYS[name]] = getattr(d, name)

        # Always a ranges object, empty when the task sets no range: the API
        # only merges ranges into a plan whose stored config already has a
        # ranges key, and silently drops them otherwise. A plan created with
        # an empty one can be given ranges later.
        config[CONFIG_KEYS["config_ranges"]] = ranges_dict(d.config_ranges)
        fields["config"] = config

        return fields

    def update_fields(self, changes: Dict[str, Any], provision_type_id: Optional[int]) -> Dict[str, Any]:
        """The update-model fields for the changed attributes.

        The API binds just the keys present in the payload and merges the
        config keys and the ranges individually, so only what changes is sent.
        """
        fields: Dict[str, Any] = {}
        config: Dict[str, Any] = {}

        for name, value in changes.items():
            if name in ROOT_KEYS:
                fields[ROOT_KEYS[name]] = wire_value(name, value, provision_type_id)
            else:
                config[CONFIG_KEYS[name]] = value

        if config:
            fields["config"] = config

        return fields

    # -- state handlers -----------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        api_plan = self.find()

        if api_plan is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="service plan %s not found; omit id to create a new service plan" % self.params["id"])

            return self.create()

        current = service_plan_from_api(api_plan)
        what = "updating service plan %r" % current.name

        changes = self.changes(current)

        if not changes:
            return {"changed": False, "service_plan": service_plan_result(current)}

        # Plans synchronised from a cloud are not editable: the API binds only
        # `active` on them, answering a change to anything else with success
        # and ignoring it. The price sets and the config keys are applied
        # regardless, so only the ignored attributes are refused.
        if api_plan.editable is False:
            ignored = [name for name in NON_EDITABLE_IGNORED if name in changes]

            if ignored:
                self.module.fail_json(
                    msg="%s: the plan is not editable (a plan synchronised from a cloud); Morpheus ignores changes to %s on it, "
                    "only price_set_ids, memory_size_type, storage_size_type and config_ranges can be changed" % (what, ", ".join(ignored)),
                    service_plan=service_plan_result(current),
                )

        # The API drops the ranges sent to a plan whose stored configuration has
        # keys but no ranges object (nothing in the API can add the object
        # later), so the change is refused rather than reported by the
        # read-back check as a value Morpheus did not store.
        if "config_ranges" in changes and ranges_cannot_be_added(api_plan):
            self.module.fail_json(
                msg="%s: this plan's stored configuration has no ranges object, so Morpheus silently drops any range sent to it "
                "(plans created without a range in the UI or by the Terraform provider); recreate the plan to use config_ranges" % what,
                service_plan=service_plan_result(current),
            )

        plan_id = current.id

        if plan_id is None:
            self.module.fail_json(msg="%s: the API returned a service plan without an id" % what)

        # The API checks a code for uniqueness among the plans that are not
        # deleted only at creation; a code change is checked here the same way.
        if "code" in changes:
            holders = [holder for holder in self.code_holders(changes["code"], what) if holder != plan_id]

            if holders:
                self.module.fail_json(
                    msg="%s: the code %r is already carried by service plan %s; Morpheus requires codes to be unique among plans that are not deleted"
                    % (what, changes["code"], ", ".join(str(holder) for holder in holders)),
                    ids=holders,
                    service_plan=service_plan_result(current),
                )

        merged = {**current.to_dict(omit_none=False), **changes}
        merged.pop("config_ranges", None)
        after = ServicePlanModel.from_dict(merged)
        after.config_ranges = current.config_ranges

        if "config_ranges" in changes:
            after.config_ranges = ConfigRangesModel.from_dict({**ranges_dict(current.config_ranges), **changes["config_ranges"]})

        diff = {"before": service_plan_result(current), "after": service_plan_result(after)}

        # What goes on the wire: the memory ranges in the unit the appliance
        # stores. Wired before the check-mode return, so check mode predicts
        # the refusal a real run makes (the version read behind the divisor is
        # read-only). check_stored() below keeps comparing the configured
        # bytes, which is what every appliance version reads back.
        to_send = changes

        if changes.get("config_ranges"):
            unit = changes.get("memory_size_type") or current.memory_size_type
            to_send = {**changes, "config_ranges": self.wired_ranges(what, changes["config_ranges"], unit)}

        if self.module.check_mode:
            return {"changed": True, "service_plan": service_plan_result(after), "diff": diff}

        provision_type_id = self.provision_type_id(changes["provision_type_code"]) if "provision_type_code" in changes else None

        with self.module.api_call(what):
            response = self.module.request_json("PUT", "/api/service-plans/%d" % plan_id, body=update_body(self.update_fields(to_send, provision_type_id)))

        self.ensure_success(what, response)

        updated = service_plan_from_api(self.get(plan_id))

        # Morpheus persists some of an update a beat after the PUT returns:
        # observed live on 9.1.0.2, an update clearing price_set_ids read the
        # old associations back immediately after a successful PUT, where the
        # same update stores cleanly in other runs of identical code. One
        # re-read after a pause is the bounded retry for that asynchronous
        # persistence; a real mismatch still fails below.
        if self.stored_mismatches(changes, updated):
            time.sleep(2)
            updated = service_plan_from_api(self.get(plan_id))

        self.check_stored(what, changes, updated)

        return {"changed": True, "service_plan": service_plan_result(updated), "diff": diff}

    def create(self) -> Dict[str, Any]:
        what = "creating service plan %r" % self.desired.name
        self.module.validate_create(self.desired.to_dict(), what)
        self.module.apply_create_defaults(self.desired)

        after = ServicePlanModel.from_dict(self.desired.to_dict())
        if after.price_set_ids is None:
            after.price_set_ids = []
        if not ranges_dict(after.config_ranges):
            after.config_ranges = None
        diff = {"before": None, "after": service_plan_result(after)}

        # Wired (and possibly refused) before the check-mode return, so check
        # mode predicts the refusal a real run makes; the version read behind
        # the divisor is read-only.
        wired = self.wired_ranges(what, ranges_dict(self.desired.config_ranges), self.desired.memory_size_type)

        if self.module.check_mode:
            return {"changed": True, "service_plan": service_plan_result(after), "diff": diff}

        provision_type_code = self.desired.provision_type_code

        if provision_type_code is None:
            self.module.fail_json(msg="%s: provision_type_code is required" % what)

        fields = self.create_fields(self.provision_type_id(provision_type_code))
        fields["config"][CONFIG_KEYS["config_ranges"]] = wired
        body = create_body(fields)

        with self.module.api_call(what):
            response = self.ensure_success(what, self.module.request_json("POST", "/api/service-plans", body=body))

        created_id = response.get("id")

        if not isinstance(created_id, int):
            self.module.fail_json(msg="%s: the API returned no service plan id" % what, response=response)

        created = service_plan_from_api(self.get(created_id))

        # The memory ranges read back as the configured bytes on every version
        # the module knows how to send them for; a version that stores them
        # another way would otherwise corrupt them silently.
        requested = ranges_dict(self.desired.config_ranges)
        stored = ranges_dict(created.config_ranges)
        mismatched = sorted(
            "config_ranges.%s" % name
            for name in MEMORY_RANGE_FIELDS
            if requested.get(name) is not None and stored.get(name) != requested[name]
        )

        if mismatched:
            self.module.fail_json(
                msg="%s: Morpheus did not store the requested value of %s; the plan was created and is left as stored"
                % (what, ", ".join(mismatched)),
                service_plan=service_plan_result(created),
            )

        return {"changed": True, "service_plan": service_plan_result(created), "diff": {"before": None, "after": service_plan_result(created)}}

    def ensure_absent(self) -> Dict[str, Any]:
        api_plan = self.find()

        if api_plan is None:
            return {"changed": False, "service_plan": None}

        current = service_plan_from_api(api_plan)
        diff = {"before": service_plan_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "service_plan": service_plan_result(current), "diff": diff}

        plan_id = current.id

        if plan_id is None:
            self.module.fail_json(msg="deleting service plan %r: the API returned a service plan without an id" % current.name)

        what = "deleting service plan %s" % plan_id

        # The API soft-deletes the plan and saves it; when the save fails it
        # answers HTTP 200 with success: false and the domain errors (the
        # provider's DeleteRefusedError). The typed response model drops the
        # errors' keys, so the raw body is read instead.
        try:
            response = self.module.request_json("DELETE", "/api/service-plans/%d" % plan_id)
        except Exception as err:  # noqa: BLE001 - a 404 means it is already gone; anything else is reported
            if not self.module.is_not_found(err):
                with self.module.api_call(what):
                    raise

            response = {"success": True}

        self.ensure_success(what, response)

        return {"changed": True, "service_plan": service_plan_result(current), "diff": diff}


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    manager = ServicePlanManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
