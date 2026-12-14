#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: instances_info
short_description: List Morpheus instances matching filters
version_added: 0.1.0
description:
  - List the instances in HPE Morpheus that match the given filters and
    return them as a list.
  - Every option is optional. With none the module lists every instance the
    caller can see.
  - The structured options are sent to the API as query parameters. The
    O(filter) blocks are regular expressions applied by the module to what the
    API returned. Blocks are ANDed; the values within one block are ORed.
  - No match is not an error; the module returns an empty list.
  - This module makes no changes and always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.instances_info_gen
attributes:
  check_mode:
    description: Runs the lookup in check mode without modifying the appliance.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.instances_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
    RV(instances) is a list in the order the API served the instances; it can
    be indexed. Within each instance the lists C(labels), C(servers) and
    C(containers) are sorted, and empty rather than null when there are none.
  - Every page of the API's answer is read before the O(filter) blocks are
    applied, so a block never misses an instance on a later page. An
    instance the API serves twice while paging is returned once.
  - A O(filter) value is a Python regular expression, matched with
    C(re.search) - unanchored (use C(^...$) for a whole value) and
    case-sensitive. An invalid expression fails the task before any API call.
    An instance without a value for the filtered field never matches; numeric
    ids are matched on their decimal text.
  - When O(phrase) is not given and a O(filter) block on C(name) has one value
    starting with literal text, that text is sent as O(phrase) to narrow the
    fetch; the block is still applied to what comes back.
  - O(last_updated) must be an RFC 3339 timestamp such as
    C(2026-01-31T00:00:00Z); anything else fails before any API call.
  - Booleans are always C(true) or C(false), never null. The list fields
    (C(labels), C(servers), C(containers), C(tags), C(connection_info)) are an
    empty list when the instance has none; C(labels), C(servers) and
    C(containers) are sorted. Nested objects the API leaves out are null.
'''

EXAMPLES = r'''
- name: List the running instances of a cloud
  hpe.morpheus.instances_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    cloud_id: 3
    status: running
  register: running

- name: Find web servers by name pattern
  hpe.morpheus.instances_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    filter:
      - name: name
        values:
          - "^web-[0-9]+$"
      - name: environment
        values:
          - "^production$"
  register: web

- name: Show their ids
  ansible.builtin.debug:
    msg: "{{ web.instances | map(attribute='id') | list }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.instances_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
instances:
  description:
    - The instances matching the supplied filters.
    - >-
      Each carries the instance's identity, status, placement (cloud, group, cluster), instance
      type, layout, plan, owner, labels and tags, and the ids of its servers and containers — not
      the per-container detail, interfaces, volumes, controllers, environment variables or
      configuration.
  returned: success
  type: list
  elements: dict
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
    containers:
      description:
        - No description available.
      returned: success
      type: list
      elements: int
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
        - No description available.
      returned: success
      type: int
    instance_context:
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
    is_busy:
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
        - No description available.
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
'''

import re
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Pattern, Set, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag, from_rfc3339, to_rfc3339
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import instances_info_gen as schema

if TYPE_CHECKING:
    # Type checking only: lets pyright verify every SDK attribute used below.
    import pydantic
    from openapi import models as sdk_models

try:
    import pydantic
except ImportError:  # pragma: no cover - MorpheusModule reports the missing SDK
    pass

# Records per request while reading every page.
PAGE_SIZE = 1000

# The keys of a listed instance the element is mapped from (camelCase, as
# the API sends them); the rest of each record is never parsed.
ELEMENT_KEYS: Set[str] = {
    "id", "uuid", "accountId", "tenant", "instanceType", "group", "cloud", "cluster", "containers", "servers",
    "connectionInfo", "layout", "plan", "name", "displayName", "description", "environment", "configGroup",
    "configId", "configRole", "instanceVersion", "labels", "tags", "maxMemory", "maxStorage", "maxCores",
    "coresPerSocket", "maxCpu", "hourlyCost", "hourlyPrice", "dateCreated", "hostName", "domainName",
    "environmentPrefix", "firewallEnabled", "networkLevel", "autoScale", "instanceContext", "currentDeployId",
    "locked", "status", "statusMessage", "errorMessage", "statusPercent", "statusEta", "userStatus",
    "expireDays", "renewDays", "expireCount", "expireWarningSent", "shutdownDays", "shutdownRenewDays",
    "shutdownCount", "shutdownWarningSent", "createdBy", "owner", "notes", "isBusy",
}

# Module argument -> list_instances keyword. Arguments not listed keep their name.
SDK_KEYWORDS: Dict[str, str] = {
    "instance_id": "id",
    "cloud_id": "zone_id",
    "group_id": "site_id",
    "plan_name": "plan",
    "created_by_id": "created_by",
}

# Arguments applied by the module itself, never sent as query parameters.
CLIENT_SIDE: Set[str] = {"filter"}

# Characters that end the literal text at the start of a regular expression.
REGEX_META = set(".^$*+?{}[]\\|()")
# Quantifiers that make the character before them optional.
OPTIONAL_QUANTIFIERS = set("*?{")

CompiledFilter = Tuple[str, List[Pattern[str]]]


def compile_filters(module: MorpheusModule, blocks: Optional[List[Dict[str, Any]]]) -> List[CompiledFilter]:
    """Compile every filter value; fail before any API call on an invalid one."""
    compiled: List[CompiledFilter] = []

    for block in blocks or []:
        field = block["name"]
        patterns: List[Pattern[str]] = []

        for value in block["values"]:
            try:
                patterns.append(re.compile(value))
            except re.error as err:
                module.fail_json(msg='invalid regular expression "%s" for filter "%s": %s' % (value, field, err))

        compiled.append((field, patterns))

    return compiled


def literal_prefix(pattern: str) -> str:
    """The literal text every match of ``pattern`` contains, or "" when in doubt.

    Conservative: an optional leading ``^``, then the characters up to the
    first metacharacter; a character an optional quantifier follows is
    dropped, and a pattern with an alternation anywhere gives nothing.
    """
    if "|" in pattern:
        return ""

    body = pattern[1:] if pattern.startswith("^") else pattern
    end = 0

    while end < len(body) and body[end] not in REGEX_META:
        end += 1

    if end < len(body) and body[end] in OPTIONAL_QUANTIFIERS:
        end -= 1

    return body[:max(end, 0)]


def phrase_from_filters(filters: List[CompiledFilter]) -> Optional[str]:
    """A server-side phrase from a single-valued block on name, where one is sound.

    The API's phrase is a case-insensitive substring of the name, so it
    returns a superset of what the block accepts; the block still runs.
    """
    for field, patterns in filters:
        if field != "name" or len(patterns) != 1:
            continue

        prefix = literal_prefix(patterns[0].pattern)

        if prefix:
            return prefix

    return None


def server_side_params(params: Dict[str, Any], last_updated: Optional[datetime]) -> Dict[str, Any]:
    """The list_instances keywords the arguments map to; only what the task set."""
    kwargs: Dict[str, Any] = {}

    for name in schema.ARGUMENT_SPEC:
        if name in CLIENT_SIDE or name == "last_updated":
            continue

        value = params.get(name)

        # An explicit false is a filter; an empty list is not.
        if value is None or (isinstance(value, list) and not value):
            continue

        kwargs[SDK_KEYWORDS.get(name, name)] = value

    if last_updated is not None:
        kwargs["last_updated"] = last_updated

    return kwargs


def tenant_id_of(inst: sdk_models.ListInstancesInstance) -> Optional[int]:
    """The owning tenant: tenant.id, else accountId."""
    tenant = unset_to_none(inst.tenant)

    if tenant is not None and tenant.id is not None:
        return tenant.id

    return unset_to_none(inst.account_id)


def _text(value: Any) -> Optional[str]:
    value = unset_to_none(value)
    return None if value is None else str(value)


def field_value(inst: sdk_models.ListInstancesInstance, field: str) -> Optional[str]:
    """The instance's value for a filter field as text; None when it has none."""
    instance_type = unset_to_none(inst.instance_type)
    layout = unset_to_none(inst.layout)
    plan = unset_to_none(inst.plan)
    cloud = unset_to_none(inst.cloud)
    group = unset_to_none(inst.group)
    cluster = unset_to_none(inst.cluster)
    created_by = unset_to_none(inst.created_by)

    values: Dict[str, Any] = {
        "name": inst.name,
        "display_name": inst.display_name,
        "description": inst.description,
        "status": inst.status,
        "environment": inst.environment,
        "host_name": inst.host_name,
        "uuid": inst.uuid,
        "instance_type_code": instance_type.code if instance_type is not None else None,
        "instance_type_name": instance_type.name if instance_type is not None else None,
        "layout_name": layout.name if layout is not None else None,
        "plan_code": plan.code if plan is not None else None,
        "plan_name": plan.name if plan is not None else None,
        "cloud_id": cloud.id if cloud is not None else None,
        "cloud_name": cloud.name if cloud is not None else None,
        "group_id": group.id if group is not None else None,
        "group_name": group.name if group is not None else None,
        "cluster_name": cluster.name if cluster is not None else None,
        "tenant_id": tenant_id_of(inst),
        "created_by_username": created_by.username if created_by is not None else None,
    }

    return _text(values.get(field))


def matches_filters(inst: sdk_models.ListInstancesInstance, filters: List[CompiledFilter]) -> bool:
    """Every block must match (AND); within a block any value may (OR)."""
    for field, patterns in filters:
        value = field_value(inst, field)

        if value is None or not any(pattern.search(value) for pattern in patterns):
            return False

    return True


def select_instances(instances: List[sdk_models.ListInstancesInstance], filters: List[CompiledFilter]) -> List[sdk_models.ListInstancesInstance]:
    """De-duplicate by id (first wins; an instance without an id is kept), then filter, keeping the API's order."""
    seen: Set[int] = set()
    out: List[sdk_models.ListInstancesInstance] = []

    for inst in instances:
        if inst.id is not None:
            if inst.id in seen:
                continue
            seen.add(inst.id)

        if matches_filters(inst, filters):
            out.append(inst)

    return out


def _float(value: Any) -> Optional[float]:
    value = unset_to_none(value)
    return None if value is None else float(value)


def instance_from_api(inst: sdk_models.ListInstancesInstance) -> schema.InstancesModel:
    """Map one listed instance to the generated element model."""
    cloud = unset_to_none(inst.cloud)
    cluster = unset_to_none(inst.cluster)
    cluster_type = unset_to_none(cluster.type) if cluster is not None else None
    created_by = unset_to_none(inst.created_by)
    group = unset_to_none(inst.group)
    instance_type = unset_to_none(inst.instance_type)
    layout = unset_to_none(inst.layout)
    owner = unset_to_none(inst.owner)
    plan = unset_to_none(inst.plan)
    tenant = unset_to_none(inst.tenant)
    connection_info = unset_to_none(inst.connection_info) or []
    tags = unset_to_none(inst.tags) or []

    return schema.InstancesModel(
        auto_scale=flag(inst.auto_scale),
        cloud=None if cloud is None else schema.InstancesCloudModel(id=cloud.id, name=cloud.name, type=cloud.type),
        cluster=None if cluster is None else schema.InstancesClusterModel(
            id=cluster.id,
            name=cluster.name,
            cluster_type=None if cluster_type is None else schema.InstancesClusterClusterTypeModel(
                code=cluster_type.code, id=cluster_type.id, name=cluster_type.name
            ),
        ),
        config_group=unset_to_none(inst.config_group),
        config_id=unset_to_none(inst.config_id),
        config_role=unset_to_none(inst.config_role),
        connection_info=[
            schema.InstancesConnectionInfoModel(ip=entry.ip, name=entry.name, port=unset_to_none(entry.port)) for entry in connection_info
        ],
        containers=sorted(unset_to_none(inst.containers) or []),
        cores_per_socket=unset_to_none(inst.cores_per_socket),
        created_by=None if created_by is None else schema.InstancesCreatedByModel(id=created_by.id, username=created_by.username),
        current_deploy_id=_text(inst.current_deploy_id),
        date_created=to_rfc3339(unset_to_none(inst.date_created)),
        description=unset_to_none(inst.description),
        display_name=unset_to_none(inst.display_name),
        domain_name=unset_to_none(inst.domain_name),
        environment=unset_to_none(inst.environment),
        environment_prefix=unset_to_none(inst.environment_prefix),
        error_message=unset_to_none(inst.error_message),
        expire_count=unset_to_none(inst.expire_count),
        expire_days=unset_to_none(inst.expire_days),
        expire_warning_sent=flag(inst.expire_warning_sent),
        firewall_enabled=flag(inst.firewall_enabled),
        group=None if group is None else schema.InstancesGroupModel(id=group.id, name=group.name),
        host_name=unset_to_none(inst.host_name),
        hourly_cost=_float(inst.hourly_cost),
        hourly_price=_float(inst.hourly_price),
        id=inst.id,
        instance_context=unset_to_none(inst.instance_context),
        instance_type=None if instance_type is None else schema.InstancesInstanceTypeModel(
            category=instance_type.category,
            code=instance_type.code,
            id=instance_type.id,
            image=instance_type.image,
            name=instance_type.name,
        ),
        instance_version=unset_to_none(inst.instance_version),
        is_busy=flag(inst.is_busy),
        labels=sorted(unset_to_none(inst.labels) or []),
        layout=None if layout is None else schema.InstancesLayoutModel(
            id=layout.id,
            name=layout.name,
            provision_type_code=unset_to_none(layout.provision_type_code),
            provision_type_id=unset_to_none(layout.provision_type_id),
        ),
        locked=flag(inst.locked),
        max_cores=unset_to_none(inst.max_cores),
        max_cpu=unset_to_none(inst.max_cpu),
        max_memory=unset_to_none(inst.max_memory),
        max_storage=unset_to_none(inst.max_storage),
        name=inst.name,
        network_level=unset_to_none(inst.network_level),
        notes=unset_to_none(inst.notes),
        owner=None if owner is None else schema.InstancesOwnerModel(id=owner.id, username=owner.username),
        plan=None if plan is None else schema.InstancesPlanModel(code=plan.code, id=plan.id, name=plan.name),
        renew_days=unset_to_none(inst.renew_days),
        servers=sorted(unset_to_none(inst.servers) or []),
        shutdown_count=unset_to_none(inst.shutdown_count),
        shutdown_days=unset_to_none(inst.shutdown_days),
        shutdown_renew_days=unset_to_none(inst.shutdown_renew_days),
        shutdown_warning_sent=flag(inst.shutdown_warning_sent),
        status=inst.status,
        status_eta=_text(inst.status_eta),
        status_message=unset_to_none(inst.status_message),
        status_percent=_text(inst.status_percent),
        tags=[schema.InstancesTagsModel(name=tag.name, value=unset_to_none(tag.value)) for tag in tags],
        tenant=None if tenant is None else schema.InstancesTenantModel(id=tenant.id, name=tenant.name),
        tenant_id=tenant_id_of(inst),
        user_status=unset_to_none(inst.user_status),
        uuid=inst.uuid,
    )


def wire_query(kwargs: Dict[str, Any]) -> List[Tuple[str, Any]]:
    """The list_instances keywords as query pairs, named and typed as the SDK sends them.

    The keywords are validated by the SDK's request model, so a mapping to a
    parameter the endpoint does not take fails here, as a generated call would.
    """
    from openapi import models as request_models  # pylint: disable=import-outside-toplevel  # the SDK is optional at import time

    request = request_models.ListInstancesRequest(**kwargs)
    pairs: List[Tuple[str, Any]] = []

    for name in kwargs:
        field = request_models.ListInstancesRequest.model_fields[name]
        value = getattr(request, name)
        key = field.alias or name

        for item in value if isinstance(value, list) else [value]:
            if isinstance(item, bool):
                item = "true" if item else "false"
            elif isinstance(item, datetime):
                item = item.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
            pairs.append((key, item))

    return pairs


def listed_instance(raw: Any) -> sdk_models.ListInstancesInstance:
    """One listed instance, parsed from the keys the element maps only.

    The rest of the record (config, volumes, controllers, ...) is dropped
    unread: a shape there the SDK's model rejects would fail the whole
    listing over a field the module does not return. The retention count of
    the backup block did exactly that (an integer against a string typing,
    since corrected) and is the case this guards against recurring.
    """
    from openapi import models as response_models  # pylint: disable=import-outside-toplevel  # the SDK is optional at import time

    kept = {key: value for key, value in (raw or {}).items() if key in ELEMENT_KEYS}

    return response_models.ListInstancesInstance.model_validate(kept)


def unreadable_instance(raw: Any, err: pydantic.ValidationError) -> str:
    """Why a listed instance could not be read, naming the instance and the field.

    The SDK's model is strict about the types the specification declares; an
    appliance that returns another type for a field the element keeps fails
    that one record here, with enough to raise a specification fix.
    """
    first = err.errors()[0]
    # The location names the field and then the type branch that failed
    # ("maxCpu", "nullable[int]"); keep the field path only.
    path: List[str] = []

    for part in first.get("loc", ()):
        if isinstance(part, str) and "[" in part:
            break

        path.append(str(part))

    field = ".".join(path) or "the record"
    instance_id = (raw or {}).get("id", "?")

    return 'listing instances: instance %s: %s is %r, which the SDK cannot read (%s); the API specification may need updating' % (
        instance_id, field, first.get("input"), first.get("msg")
    )


def fetch_all(module: MorpheusModule, kwargs: Dict[str, Any]) -> List[sdk_models.ListInstancesInstance]:
    """Every page of the list: a filter applied to a truncated fetch would miss instances.

    Read with request_json rather than list_instances, so that only the keys
    the element maps are validated (see listed_instance).
    """
    collected: List[sdk_models.ListInstancesInstance] = []
    seen: Set[int] = set()
    query = wire_query(kwargs)
    offset = 0

    while True:
        # The element carries no container detail: ask for the lightest response.
        page_query = query + [("max", PAGE_SIZE), ("offset", offset), ("summaryDetails", "false")]

        with module.api_call("listing instances"):
            response = module.request_json("GET", "/api/instances", query=page_query)

        # Parsed outside api_call: a record the model rejects is a response
        # problem, to be reported with the instance and the field, not as
        # "the request is invalid".
        page: List[sdk_models.ListInstancesInstance] = []
        new = 0

        for raw in (response or {}).get("instances") or []:
            try:
                inst = listed_instance(raw)
            except pydantic.ValidationError as err:
                module.fail_json(msg=unreadable_instance(raw, err))

            page.append(inst)

            # An instance without an id cannot be recognised, so it counts as new.
            if inst.id is None or inst.id not in seen:
                new += 1

            if inst.id is not None:
                seen.add(inst.id)

        meta = (response or {}).get("meta") or {}
        total = meta.get("total") if isinstance(meta.get("total"), int) else None
        collected.extend(page)
        offset += len(page)

        # A total below what was already served is not a total.
        if total is not None and total < offset and len(page) == PAGE_SIZE:
            total = None

        # A page that adds no instance is the end, whatever the envelope says:
        # an appliance re-serving records regardless of offset would otherwise
        # be read until its total was reached, or forever where it reports
        # none. Offset paging over a non-unique sort can legitimately repeat a
        # record or two across a page boundary, never a whole page.
        if not page or new == 0:
            return collected

        # The reported total decides; a short page only where none is reported
        # (an appliance capping max below PAGE_SIZE still serves short pages).
        if offset >= total if total is not None else len(page) < PAGE_SIZE:
            return collected


def main() -> None:
    module = MorpheusModule(schema, supports_check_mode=True)
    params = module.params

    # Validate before any call.
    filters = compile_filters(module, params.get("filter"))
    last_updated: Optional[datetime] = None

    if params.get("last_updated") is not None:
        last_updated = from_rfc3339(params["last_updated"])

        if last_updated is None:
            module.fail_json(msg='invalid last_updated "%s": must be an RFC 3339 timestamp such as 2026-01-31T00:00:00Z' % params["last_updated"])

    kwargs = server_side_params(params, last_updated)

    if "phrase" not in kwargs:
        phrase = phrase_from_filters(filters)

        if phrase is not None:
            kwargs["phrase"] = phrase

    selected = select_instances(fetch_all(module, kwargs), filters)

    result: Dict[str, Any] = {schema.COLLECTION: [instance_from_api(inst).to_dict(omit_none=False) for inst in selected]}
    module.exit_json(changed=False, **result)


if __name__ == "__main__":
    main()
