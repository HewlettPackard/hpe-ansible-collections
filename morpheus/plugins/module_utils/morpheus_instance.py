# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Pure functions behind the hpe.morpheus.instance module.

No AnsibleModule and no SDK here: the request payloads, the read-back of
``GET /api/instances/{id}`` into the generated InstanceModel's terms and the
"already in sync" comparison are plain data transformations, so the unit
tests can pin the API quirks they code around without simulating the
appliance.

The reference implementation is the Terraform provider's
``hpe_morpheus_instance`` resource: ``instance_create.go`` and ``mappings.go``
for the create request, and the *import* path of ``instance_read.go`` for the
read-back (Ansible keeps no state, so every read is an import).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, cast

# -- statuses -------------------------------------------------------------------

# A create is done when the instance reaches one of these. "stopped" counts:
# a cloud with "Automatically Power On VMs" off (the API default for clouds
# created through the API) leaves a successfully provisioned instance stopped.
CREATE_TARGET_STATUSES = ("running", "stopped")

# A create has failed when the instance reaches one of these.
CREATE_ERROR_STATUSES = ("denied", "cancelled", "failed", "suspended", "removing", "pendingRemoval")

# An instance found by the lookup on a later run, in one of these, is not
# adopted: its create did not succeed, or it is being removed. Reporting it
# unchanged would pass off a failed create as a working instance.
ADOPT_REFUSED_STATUSES = ("failed", "denied", "cancelled")
REMOVING_STATUSES = ("removing", "pendingRemoval")

# An instance found by the lookup in one of these is still being created --
# "pending" includes awaiting approval, "finishing" its post-provisioning
# tasks -- and is waited for as a new instance is.
CREATING_STATUSES = ("pending", "provisioning", "finishing")

# Seconds between polls of the instance status, and of its container IPs
# (the provider's constant back-offs).
STATUS_POLL_INTERVAL = 5
IP_POLL_INTERVAL = 10

# The provider's default create timeout: 45 minutes.
DEFAULT_WAIT_TIMEOUT = 45 * 60

# -- power states ------------------------------------------------------------------
#
# state=running|stopped|suspended: the target status and the action that
# reaches it. The action is fired from any other status -- suspended to
# running is a start -- and Morpheus decides whether it can.
POWER_ACTIONS: Dict[str, str] = {"running": "start", "stopped": "stop", "suspended": "suspend"}

# The server power state (containerDetails[].server.powerState) that goes
# with each target status. Morpheus marks the instance status as soon as it
# has processed the action, whatever the hypervisor did. A start or a suspend
# sets the power state from the hypervisor's answer (KVM: on success only),
# so the two disagreeing after one of those is the sign of an action that did
# not take; a stop sets it to off whatever happened, so after a stop both are
# bookkeeping until the next sync and no comparison is made.
POWER_STATES: Dict[str, str] = {"running": "on", "stopped": "off", "suspended": "suspended"}

# Seconds a power action is given to reach its status. Five minutes: a
# start, stop or suspend either takes within that or has stuck, so it is
# bounded separately from the 45-minute create wait.
DEFAULT_POWER_TIMEOUT = 5 * 60

# The longest check mode waits for a transition under way before predicting
# from the target instead.
CHECK_MODE_TRANSITION_WAIT = 60

# Statuses the power path never produces; kept as a safety net should an
# instance be found in one while waiting.
POWER_ERROR_STATUSES = ("failed", "denied", "cancelled")

# An instance in one of these (Instance.Status in morpheus-ui) is already in a
# transition Morpheus is carrying out; it is waited out before the status is
# compared, so a stop is not fired at an instance that is already stopping.
# A suspend has no transitional status: the instance goes running -> suspended.
POWER_TRANSITIONAL_STATUSES = ("starting", "stopping", "suspending", "restarting", "resizing", "cloning", "restoring")

# The status a transition ends in when it completes, where that is known:
# what check mode predicts from when a transition outlasts its bounded wait
# (a create that completes leaves the instance running). A resize, clone or
# restore ends wherever it began, so those are predicted from the target.
TRANSITION_ENDS: Dict[str, str] = {
    "starting": "running",
    "restarting": "running",
    "stopping": "stopped",
    "suspending": "suspended",
    "pending": "running",
    "provisioning": "running",
    "finishing": "running",
}

# An instance awaiting an approval or its removal is not touched: Morpheus
# would accept the action, but the pending decision is somebody else's.
POWER_HELD_STATUSES = ("pendingDeleteApproval", "pendingReconfigureApproval", "pendingRemoval")

# Provision types whose "server" is a shared host (Docker). The power actions
# take server=true to act on the VM rather than its service; for a container
# layout that would act on the host, so it is not sent (as the UI does).
CONTAINER_HOST_TYPE = "container"


def power_action(status: Optional[str], target: str) -> Optional[str]:
    """The action (start, stop, suspend) that takes ``status`` to ``target``; None when it is there already."""
    if status == target:
        return None

    return POWER_ACTIONS[target]


def power_status(status: Optional[str], target: str, action: Optional[str] = None) -> Tuple[bool, bool]:
    """(done, failed) while waiting for a power action.

    A start or a stop marks the instance starting/stopping before it answers,
    so once the status has left the transition and settled on anything but
    the target -- the sync put it back, say -- the action has failed and the
    wait ends. A suspend has no transitional status, so only the error
    statuses and the deadline end it.
    """
    if status == target:
        return True, False

    if status in POWER_ERROR_STATUSES:
        return True, True

    if action in ("start", "stop") and status not in POWER_TRANSITIONAL_STATUSES:
        return True, True

    return False, False


def power_refusal(echo: Any, instance_id: int) -> Optional[str]:
    """The reason the start/stop/suspend endpoint refused, or None.

    The endpoints answer ``{"success": true, "results": {"<id>": result}}``;
    a refusal ("Operation not allowed when instance is in its current state")
    is ``result.success == false``. A top-level ``success: false`` is read too.
    """
    if not isinstance(echo, dict):
        return None

    results = cast(Dict[str, Any], echo).get("results")

    if isinstance(results, dict):
        result = cast(Dict[str, Any], results).get(str(instance_id))
        reason = refusal(result)

        if reason is not None:
            return reason

    return refusal(echo)


def power_state_mismatch(instance: Dict[str, Any], target: str) -> Optional[str]:
    """The servers whose power state disagrees with ``target`` after the wait, as a message; None when none does."""
    expected = POWER_STATES[target]
    wrong: List[str] = []

    for container in instance.get("containerDetails") or []:
        server = container.get("server") if isinstance(container, dict) else None

        if not isinstance(server, dict):
            continue

        power_state = server.get("powerState")

        # No power state is no evidence, not a disagreement: clouds other than
        # HVM may not have reported one yet, and warning on every run there
        # would teach users to ignore the warning that matters.
        if power_state is not None and power_state != expected:
            wrong.append("server %s is %r" % (server.get("id"), power_state))

    if not wrong:
        return None

    return "the instance reports status %r but %s (expected %r)" % (target, ", ".join(wrong), expected)


# -- classification of the generated root options ----------------------------------
#
# Every generated root option is in exactly one of these (held against the
# schema by test_every_argument_is_classified), so a regenerated schema with a
# new attribute fails the unit tests until a human decides how it is managed.

# Updated in place by PUT /api/instances/{id} (stage 3).
PUT_FIELDS = ["name", "description", "instance_context", "group_id", "labels", "tags"]

# Updated in place by PUT /api/instances/{id}/resize (stage 3).
RESIZE_FIELDS = ["plan_id", "service_plan_options", "volumes", "network_interfaces"]

# Updated through the per-instance environment-variable endpoints (stage 3).
EVAR_FIELDS = ["evars"]

# Deliberately not updated, with the reason.
NOT_UPDATABLE: Dict[str, str] = {
    "id": "control: selects the instance; never sent",
    "state": "control: present/absent, or the power state to reach; never sent",
    "wait_for_ip_address": "control: a create-time wait, never stored by the appliance",
    "cloud_id": "provision-time: refused on mismatch",
    "instance_type_id": "provision-time: refused on mismatch",
    "layout_id": "provision-time: refused on mismatch",
    "layout_size": "provision-time: refused on mismatch",
    "host_name": "provision-time: the update API cannot change the hostname; refused on mismatch",
    "server_uuid": "provision-time: refused on mismatch",
    "user_group": "provision-time: refused on mismatch",
    "network_domain_id": "provision-time: refused on mismatch",
    "ports": "create-only: the API returns the layout's ports mixed in, so they are not compared",
    "task_set_id": "create-only: the API never returns it",
    "config": "free-form, create-only: a mismatch is warned about, never refused",
    # Morpheus applies the typed blocks only when it provisions the instance,
    # and the Terraform provider's in-place update of config_hvm and
    # config_vmware is a silent no-op: every sub-option is provision-time.
    "config_hvm": "provision-time (every sub-option): refused on mismatch",
    "config_vmware": "provision-time (every sub-option): refused on mismatch",
    "config_aws": "provision-time (every sub-option): refused on mismatch",
    "config_azure": "provision-time (every sub-option): refused on mismatch",
    "config_bmaas": "provision-time (every sub-option): refused on mismatch",
}

# Create-only options the API never returns as given, so there is nothing to
# compare (and refuse) them against.
UNREADABLE_CREATE_ONLY = ["ports", "task_set_id"]

# The NOT_UPDATABLE options refused when they differ from the read-back.
PROVISION_TIME_FIELDS = [
    "cloud_id",
    "instance_type_id",
    "layout_id",
    "layout_size",
    "host_name",
    "server_uuid",
    "user_group",
    "network_domain_id",
]

# The typed blocks, refused sub-option by sub-option on mismatch.
PROVISION_TIME_BLOCKS = ["config_hvm", "config_vmware", "config_aws", "config_azure", "config_bmaas"]

# -- typed configuration blocks ------------------------------------------------------

# How a block sub-option is sent on create:
#   always - sent on every create, from the (default-filled) argument; a
#            string that is unset is sent as "" (the provider's ValueString)
#   set    - sent only when it has a value
#   given  - sent only when the task itself gave it (create_user: the API
#            then applies its own per-cloud default)
ALWAYS = "always"
WHEN_SET = "set"
WHEN_GIVEN = "given"


@dataclass(frozen=True)
class Field:
    """One sub-option of a typed block and its wire key(s) in the create request's ``config``.

    ``encode`` turns the argument into the wire value; ``root`` puts it at the
    request root instead of inside ``config`` (AWS security groups).
    """

    name: str
    keys: Tuple[str, ...]
    send: str = WHEN_SET
    encode: Optional[Callable[[Any], Any]] = None
    root: bool = False
    blank: bool = False  # ALWAYS-sent string: None goes out as ""


def _ec2(value: Any) -> str:
    # Morpheus stores isEC2 as a string; the provider sends "true"/"false".
    return "true" if value else "false"


def _hosts(value: Any) -> List[Dict[str, Any]]:
    # The baremetal plugin reads each selected host as {"value": <host id>}.
    return [{"value": host} for host in cast(List[Any], value)]


def _security_groups(value: Any) -> List[Dict[str, Any]]:
    return [{"id": group["id"]} for group in cast(List[Dict[str, Any]], value)]


@dataclass(frozen=True)
class Variant:
    """A typed configuration block and the instance type it describes."""

    name: str
    code: str
    fields: Tuple[Field, ...]


VARIANTS: Dict[str, Variant] = {
    "config_hvm": Variant(
        "config_hvm",
        "mvm-cluster",
        (
            Field("resource_pool_id", ("resourcePoolId",), ALWAYS, blank=True),
            Field("nested_virtualization", ("nestedVirtualization",), ALWAYS, blank=True),
            Field("no_agent", ("noAgent",), ALWAYS),
            Field("create_user", ("createUser",), WHEN_GIVEN),
            Field("kvm_host_id", ("kvmHostId",)),
            Field("user_data", ("userData",)),
            Field("image_id", ("imageId",)),
            # config.affinityGroup records the membership, host selection
            # reads config.affinityGroupId: both are needed for KEEP_TOGETHER.
            Field("affinity_group_id", ("affinityGroup", "affinityGroupId")),
        ),
    ),
    "config_vmware": Variant(
        "config_vmware",
        "vmware",
        (
            Field("resource_pool_id", ("resourcePoolId",), ALWAYS, blank=True),
            Field("nested_virtualization", ("nestedVirtualization",), ALWAYS, blank=True),
            Field("no_agent", ("noAgent",), ALWAYS),
            Field("create_user", ("createUser",), WHEN_GIVEN),
            Field("vmware_folder_id", ("vmwareFolderId",), ALWAYS, blank=True),
            Field("image_id", ("imageId",)),
            Field("affinity_group_id", ("affinityGroup",)),
        ),
    ),
    "config_aws": Variant(
        "config_aws",
        "amazon",
        (
            Field("resource_pool_id", ("resourcePoolId",), ALWAYS, blank=True),
            Field("no_agent", ("noAgent",), ALWAYS),
            Field("is_ec2", ("isEC2",), ALWAYS, encode=_ec2),
            Field("kms_key_id", ("kmsKeyId",), ALWAYS, blank=True),
            Field("instance_profile", ("instanceProfile",), ALWAYS, blank=True),
            Field("public_ip_type", ("publicIpType",), ALWAYS, blank=True),
            Field("availability_zone_id", ("availabilityId",), ALWAYS, blank=True),
            Field("create_user", ("createUser",), WHEN_GIVEN),
            Field("security_groups", ("securityGroups",), encode=_security_groups, root=True),
        ),
    ),
    "config_azure": Variant(
        "config_azure",
        "azure",
        (
            Field("resource_pool_id", ("resourcePoolId",), ALWAYS, blank=True),
            Field("create_user", ("createUser",), WHEN_GIVEN),
            Field("azure_region", ("azureRegion",)),
            Field("azuresecurity_group_id", ("azuresecurityGroupId",)),
            Field("availability_options", ("availabilityOptions",)),
            Field("availability_set", ("availabilitySet",)),
            Field("availability_zone", ("availabilityZone",)),
            Field("azurefloating_ip", ("azurefloatingIp",)),
            Field("boot_diagnostics", ("bootDiagnostics",)),
            Field("os_guest_diagnostics", ("osGuestDiagnostics",)),
            Field("diagnostics_storage_account", ("diagnosticsStorageAccount",)),
        ),
    ),
    "config_bmaas": Variant(
        "config_bmaas",
        "hpe-baremetal-plugin.provision",
        (
            Field("image_id", ("imageId",), ALWAYS),
            Field("resource_pool_id", ("resourcePoolId",), ALWAYS, blank=True),
            Field("create_user", ("createUser",), WHEN_GIVEN),
            Field("enforce_raid_boot_volume", ("enforceRaidBootVolume",)),
            Field("no_agent", ("noAgent",)),
            Field("selected_hosts", ("selectedHosts",), encode=_hosts),
        ),
    ),
}

VARIANT_BY_CODE = {variant.code: variant for variant in VARIANTS.values()}

# -- list element wire maps (create request) -------------------------------------------

VOLUME_KEYS = {
    "name": "name",
    "root_volume": "rootVolume",
    "size": "size",
    "size_id": "sizeId",
    "storage_type_id": "storageType",
    "datastore_id": "datastoreId",
    "datastore_auto_selection": "datastoreId",
    "storage_profile": "storageProfile",
    "controller_mount_point": "controllerMountPoint",
}

# network_id, network_group_id and subnet_id are all encoded into network.id.
NIC_KEYS = {
    "network_id": "network.id",
    "network_group_id": "network.id",
    "subnet_id": "network.id",
    "ip_pool": "network.pool.id",
    "ip_mode": "ipMode",
    "ip_address": "ipAddress",
    "network_type_id": "networkInterfaceTypeId",
    "child_virtual_networks": "networkInterfaces",
}
CHILD_NIC_KEYS = {name: key for name, key in NIC_KEYS.items() if name != "child_virtual_networks"}

PORT_KEYS = {"name": "name", "port": "port", "load_balancer_protocol": "lb"}
TAG_KEYS = {"name": "name", "value": "value"}
# The create request carries name and value only (the API drops export and
# masked there); the two options are applied right after the create.
EVAR_KEYS = {"name": "name", "value": "value", "export": "export", "masked": "masked"}
SERVICE_PLAN_KEYS = {"max_memory": "maxMemory", "max_cores": "maxCores", "cores_per_socket": "coresPerSocket"}

MB_SHIFT = 20
GB_SHIFT = 30

# -- small helpers ----------------------------------------------------------------------


def as_dict(value: Any) -> Dict[str, Any]:
    return cast(Dict[str, Any], value) if isinstance(value, dict) else {}


def as_list(value: Any) -> List[Any]:
    return cast(List[Any], value) if isinstance(value, list) else []


def ref_id(value: Any) -> Optional[int]:
    """The id of a ``{"id": N}`` reference (or None)."""
    return to_int(as_dict(value).get("id"))


def to_int(value: Any) -> Optional[int]:
    """A JSON number or numeric string as an int; None otherwise (bool is not a number)."""
    if isinstance(value, bool) or value is None:
        return None

    if isinstance(value, int):
        return value

    if isinstance(value, float):
        return int(value)

    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return None

    return None


def bool_from_config(value: Any, default: bool) -> bool:
    """A config-map boolean in any form Morpheus stores (bool, on/off, true/false, 1/0, yes/no); ``default`` otherwise."""
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("on", "true", "1", "yes"):
            return True
        if lowered in ("off", "false", "0", "no"):
            return False

    return default


def blank_none(value: Any) -> Any:
    """"" read back as unset."""
    return None if value == "" else value


# -- create request ------------------------------------------------------------------------


def network_id(nic: Dict[str, Any]) -> str:
    """The wire network id: "<id>", "networkGroup-<id>" or "subnet-<id>".

    In the provider's precedence: subnet_id over network_id over
    network_group_id (the module's mutually_exclusive rules make only one
    present in practice).
    """
    if nic.get("subnet_id") is not None:
        return "subnet-%d" % nic["subnet_id"]

    if nic.get("network_id") is not None:
        return str(nic["network_id"])

    if nic.get("network_group_id") is not None:
        return "networkGroup-%d" % nic["network_group_id"]

    return ""


def nic_payload(nic: Dict[str, Any], child: bool = False) -> Dict[str, Any]:
    """One network interface as the create request carries it (mappings.go createNetworkInterfaceMapper).

    The pool object is always sent, empty without an ip_pool, as the provider does.
    """
    pool: Dict[str, Any] = {} if nic.get("ip_pool") is None else {"id": nic["ip_pool"]}
    out: Dict[str, Any] = {"network": {"id": network_id(nic), "pool": pool}}

    if nic.get("ip_mode") is not None:
        out["ipMode"] = nic["ip_mode"]

    if nic.get("ip_address") is not None:
        out["ipAddress"] = nic["ip_address"]

    if nic.get("network_type_id") is not None:
        out["networkInterfaceTypeId"] = nic["network_type_id"]

    if not child and nic.get("child_virtual_networks") is not None:
        out["networkInterfaces"] = [nic_payload(sub, child=True) for sub in as_list(nic["child_virtual_networks"])]

    return out


def volume_payload(volume: Dict[str, Any]) -> Dict[str, Any]:
    """One volume as the create request carries it (mappings.go createVolumeMapper).

    id -1 asks for a new volume. datastoreId goes out as a string: the
    datastore id, or the auto-selection value, which wins when both are set.
    size_id is sent as sizeId -- the provider accepts the attribute but never
    sends it.
    """
    out: Dict[str, Any] = {"id": -1}

    for name in ("name", "root_volume", "size", "storage_profile", "controller_mount_point", "size_id"):
        if volume.get(name) is not None:
            out[VOLUME_KEYS[name]] = volume[name]

    if volume.get("storage_type_id") is not None:
        out["storageType"] = volume["storage_type_id"]

    if volume.get("datastore_id") is not None:
        out["datastoreId"] = str(volume["datastore_id"])

    if volume.get("datastore_auto_selection") is not None:
        out["datastoreId"] = volume["datastore_auto_selection"]

    return out


def variant_config(variant: Variant, block: Dict[str, Any], given: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """The ``config`` map and the request-root keys of a typed block.

    ``block`` is the block as Ansible filled it in (sub-option defaults
    applied, as the provider's plan has them); ``given`` is what the task
    itself gave, consulted for the WHEN_GIVEN sub-options.
    """
    config: Dict[str, Any] = {}
    root: Dict[str, Any] = {}

    for f in variant.fields:
        value = block.get(f.name)

        if f.send == WHEN_GIVEN:
            if given.get(f.name) is None:
                continue
        elif f.send == WHEN_SET and value is None:
            continue

        if value is None and f.blank:
            value = ""

        wire = f.encode(value) if f.encode is not None and value is not None else value
        target = root if f.root else config

        for key in f.keys:
            target[key] = wire

    return config, root


def create_payload(params: Dict[str, Any], given_block: Dict[str, Any], instance_type_code: str) -> Dict[str, Any]:
    """The POST /api/instances body, as instance_create.go builds it.

    ``params`` are the module arguments with CREATE_DEFAULTS applied;
    ``given_block`` the typed block as the task gave it.
    """
    instance: Dict[str, Any] = {
        "name": params.get("name"),
        "site": {"id": params.get("group_id")},
        "instanceType": {"code": instance_type_code},
        "layout": {"id": params.get("layout_id")},
        "plan": {"id": params.get("plan_id")},
    }

    for name, key in (("description", "description"), ("instance_context", "instanceContext"), ("host_name", "hostName")):
        if params.get(name) is not None:
            instance[key] = params[name]

    if params.get("network_domain_id") is not None:
        instance["networkDomain"] = {"id": params["network_domain_id"]}

    if params.get("user_group") is not None:
        instance["userGroup"] = {"id": params["user_group"]}

    body: Dict[str, Any] = {"instance": instance}

    if params.get("cloud_id") is not None:
        body["zoneId"] = params["cloud_id"]

    for name, variant in VARIANTS.items():
        block = params.get(name)
        if block is not None:
            config, root = variant_config(variant, as_dict(block), given_block)
            body["config"] = config
            body.update(root)
            break
    else:
        if params.get("config") is not None:
            body["config"] = dict(as_dict(params["config"]))

    if params.get("evars") is not None:
        body["evars"] = [{"name": e["name"], "value": e["value"]} for e in as_list(params["evars"])]

    if params.get("labels") is not None:
        body["labels"] = list(params["labels"])

    if params.get("tags") is not None:
        body["tags"] = [{"name": t["name"], "value": t["value"]} for t in as_list(params["tags"])]

    if params.get("ports") is not None:
        body["ports"] = [{"name": p.get("name"), "port": p["port"], "lb": p.get("load_balancer_protocol")} for p in as_list(params["ports"])]

    if params.get("volumes") is not None:
        body["volumes"] = [volume_payload(v) for v in as_list(params["volumes"])]

    if params.get("network_interfaces") is not None:
        body["networkInterfaces"] = [nic_payload(n) for n in as_list(params["network_interfaces"])]

    options = params.get("service_plan_options")
    if options is not None:
        spo: Dict[str, Any] = {}
        if options.get("max_memory") is not None:
            spo["maxMemory"] = options["max_memory"] << MB_SHIFT
        if options.get("max_cores") is not None:
            spo["maxCores"] = options["max_cores"]
        if options.get("cores_per_socket") is not None:
            spo["coresPerSocket"] = options["cores_per_socket"]
        body["servicePlanOptions"] = spo

    if params.get("task_set_id") is not None:
        body["taskSetId"] = params["task_set_id"]

    if params.get("layout_size") is not None:
        body["layoutSize"] = params["layout_size"]

    if params.get("server_uuid") is not None:
        body["serverUUIDs"] = [params["server_uuid"]]

    return body


def evars_to_recreate(evars: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """The variables whose export/masked the create dropped, to delete and add again (MORPH-17657).

    Variables at the appliance defaults (export true, masked false) are left
    alone: the create already produced them.
    """
    out: List[Dict[str, Any]] = []

    for e in evars or []:
        export = True if e.get("export") is None else bool(e["export"])
        masked = bool(e.get("masked"))

        if export and not masked:
            continue

        out.append({"name": e["name"], "value": e["value"], "export": export, "masked": masked})

    return sorted(out, key=lambda e: e["name"])


# -- polling decisions ------------------------------------------------------------------------


def status_done(status: Optional[str]) -> Tuple[bool, bool]:
    """(done, failed) for an instance status during a create."""
    if status in CREATE_TARGET_STATUSES:
        return True, False

    if status in CREATE_ERROR_STATUSES:
        return True, True

    return False, False


def ip_ready(ip: Any) -> bool:
    """containerip.Ready: a non-empty address that is not the 0.0.0.0 placeholder."""
    if not isinstance(ip, str):
        return False

    trimmed = ip.strip()

    return trimmed != "" and trimmed != "0.0.0.0"


def any_container_ip_ready(instance: Dict[str, Any]) -> bool:
    return any(ip_ready(as_dict(c).get("ip")) for c in as_list(instance.get("containerDetails")))


def missing_server_uuids(requested: List[str], instance: Dict[str, Any]) -> List[str]:
    """The requested server UUIDs no server of the instance carries.

    Morpheus silently ignores a UUID already in use by another server (and
    any beyond the number of servers) and generates one instead.
    """
    assigned = {as_dict(as_dict(c).get("server")).get("uuid") for c in as_list(instance.get("containerDetails"))}

    return [uuid for uuid in requested if uuid not in assigned]


# -- name lookup ---------------------------------------------------------------------------------


def exact_name_matches(instances: List[Dict[str, Any]], name: str) -> List[Dict[str, Any]]:
    """The listed instances whose name is ``name``, ignoring case.

    The API filters ?name= with an SQL ilike on displayName or name, so "_"
    and "%" are wildcards and a display-name match counts: only exact
    (case-insensitive, as the appliance compares) name matches are kept.
    """
    wanted = name.casefold()

    return [i for i in instances if isinstance(i.get("name"), str) and i["name"].casefold() == wanted]


# -- read-back --------------------------------------------------------------------------------------


def instance_code(instance: Dict[str, Any]) -> Optional[str]:
    """The instance's type as the provider's getCodeAndConfig derives it.

    The layout's provision type code, except that "kvm" is also what an HVM
    cluster reports: there the cluster type code ("mvm-cluster") decides.
    """
    code = as_dict(instance.get("layout")).get("provisionTypeCode")

    if code == "kvm":
        cluster = instance.get("cluster")
        if isinstance(cluster, dict):
            return as_dict(cast(Dict[str, Any], cluster).get("type")).get("code")

    return code


def resource_pool_id(cfg: Dict[str, Any]) -> Optional[str]:
    value = cfg.get("resourcePoolId")

    return None if value is None else str(value)


def image_id_from_config(cfg: Dict[str, Any]) -> Optional[int]:
    """config.imageId, else config.template (or its UI typeahead form, template.value)."""
    image = to_int(cfg.get("imageId"))

    if image is not None:
        return image

    template = cfg.get("template")

    if isinstance(template, dict):
        return to_int(cast(Dict[str, Any], template).get("value"))

    return to_int(template)


def selected_hosts_from_config(value: Any) -> Optional[List[int]]:
    hosts: List[int] = []

    for elem in as_list(value):
        host = to_int(as_dict(elem).get("value")) if isinstance(elem, dict) else to_int(elem)
        if host is not None:
            hosts.append(host)

    return hosts or None


def nested_virtualization(cfg: Dict[str, Any]) -> Optional[str]:
    """Absent means the default "off"."""
    if "nestedVirtualization" not in cfg:
        return "off"

    return cfg["nestedVirtualization"]


def additional_string(cfg: Dict[str, Any], key: str) -> Optional[str]:
    value = cfg.get(key)

    return None if value is None else str(value)


def read_hvm(cfg: Dict[str, Any]) -> Dict[str, Any]:
    user_data = cfg.get("userData")

    return {
        "affinity_group_id": to_int(cfg.get("affinityGroupId")),
        "create_user": bool_from_config(cfg.get("createUser"), False),
        "image_id": image_id_from_config(cfg),
        "kvm_host_id": to_int(cfg.get("kvmHostId")),
        "nested_virtualization": nested_virtualization(cfg),
        "no_agent": bool_from_config(cfg.get("noAgent"), True),
        "resource_pool_id": resource_pool_id(cfg),
        "user_data": user_data if isinstance(user_data, str) and user_data != "" else None,
    }


def read_vmware(cfg: Dict[str, Any]) -> Dict[str, Any]:
    return {
        # VMware is sent only affinityGroup, so that is what is read back.
        "affinity_group_id": to_int(cfg.get("affinityGroup")),
        "create_user": bool_from_config(cfg.get("createUser"), False),
        "image_id": image_id_from_config(cfg),
        "nested_virtualization": nested_virtualization(cfg),
        "no_agent": bool_from_config(cfg.get("noAgent"), True),
        "resource_pool_id": resource_pool_id(cfg),
        "vmware_folder_id": blank_none(cfg.get("vmwareFolderId")),
    }


def read_aws(cfg: Dict[str, Any]) -> Dict[str, Any]:
    groups = cfg.get("securityGroups")
    public_ip_type = cfg.get("publicIpType")

    return {
        "availability_zone_id": blank_none(cfg.get("availabilityId")),
        "create_user": bool_from_config(cfg.get("createUser"), False),
        "instance_profile": blank_none(cfg.get("instanceProfile")),
        "is_ec2": bool_from_config(cfg.get("isEC2"), False),
        "kms_key_id": blank_none(cfg.get("kmsKeyId")),
        "no_agent": bool_from_config(cfg.get("noAgent"), True),
        "public_ip_type": "subnet" if public_ip_type is None else public_ip_type,
        "resource_pool_id": resource_pool_id(cfg),
        "security_groups": None if groups is None else [{"id": None if as_dict(g).get("id") is None else str(as_dict(g)["id"])} for g in as_list(groups)],
    }


def read_azure(cfg: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "create_user": bool_from_config(cfg.get("createUser"), True),
        "resource_pool_id": resource_pool_id(cfg),
    }

    for f in VARIANTS["config_azure"].fields:
        if f.name not in out:
            out[f.name] = additional_string(cfg, f.keys[0])

    return out


def read_bmaas(cfg: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "create_user": bool_from_config(cfg.get("createUser"), False),
        "enforce_raid_boot_volume": bool_from_config(cfg.get("enforceRaidBootVolume"), True),
        "image_id": to_int(cfg.get("imageId")),
        "no_agent": bool_from_config(cfg.get("noAgent"), True),
        "resource_pool_id": resource_pool_id(cfg),
        "selected_hosts": selected_hosts_from_config(cfg.get("selectedHosts")),
    }


VARIANT_READERS: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {
    "config_hvm": read_hvm,
    "config_vmware": read_vmware,
    "config_aws": read_aws,
    "config_azure": read_azure,
    "config_bmaas": read_bmaas,
}


def primary_container(instance: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The container this instance provisioned: the one with the lowest id.

    The provider records containerDetails[0] at create and reads volumes from
    it, and merges interfaces across every container. This module reads both
    from the lowest-id container only: containers added later (a scaled
    instance's extra nodes, hpe_morpheus_instance_node) are not this
    module's, and the API does not promise an order for containerDetails.
    """
    containers = [as_dict(c) for c in as_list(instance.get("containerDetails")) if to_int(as_dict(c).get("id")) is not None]

    if not containers:
        return None

    return min(containers, key=lambda c: cast(int, to_int(c["id"])))


def is_cd_volume(volume: Dict[str, Any]) -> bool:
    """The virtual CD/DVD drive of an ISO boot: by category, by name when the category is absent."""
    category = volume.get("category")

    if category is not None:
        return isinstance(category, str) and category.lower() == "cd"

    name = volume.get("name")

    return isinstance(name, str) and (name.startswith("CD ROM") or name.startswith("CD Drive"))


def is_external_volume(volume: Dict[str, Any]) -> bool:
    """A storage-server LUN exported to the host, not one of the instance's own disks.

    A storageServer alone is not enough: a disk provisioned onto a
    storage-server-backed datastore inherits it. The root volume is never external.
    """
    if volume.get("storageServer") is None:
        return False

    if volume.get("rootVolume"):
        return False

    return volume.get("datastoreId") is None


def remove_raid_disks(volumes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Drop the member disks of a RAID volume: a shared device name, with a diskType and no diskMode."""
    counts: Dict[Any, int] = {}

    for v in volumes:
        if v.get("deviceName") is not None:
            counts[v["deviceName"]] = counts.get(v["deviceName"], 0) + 1

    return [
        v
        for v in volumes
        if not (v.get("deviceName") is not None and counts[v["deviceName"]] > 1 and v.get("diskType") is not None and v.get("diskMode") is None)
    ]


def boot_volume_first(volumes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [v for v in volumes if v.get("rootVolume")] + [v for v in volumes if not v.get("rootVolume")]


def bytes_to_gb(value: Any) -> Optional[int]:
    number = to_int(value)

    return None if number is None else number >> GB_SHIFT


def read_volumes(server: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    volumes = [as_dict(v) for v in as_list(server.get("volumes"))]
    volumes = [v for v in volumes if not is_cd_volume(v) and not is_external_volume(v)]
    volumes = boot_volume_first(remove_raid_disks(volumes))

    if not volumes:
        return None

    out: List[Dict[str, Any]] = []

    for v in volumes:
        size = bytes_to_gb(v.get("maxStorage"))
        out.append(
            {
                "id": to_int(v.get("id")),
                "name": v.get("name"),
                "root_volume": v.get("rootVolume"),
                "storage_type_id": to_int(v.get("typeId")),
                "datastore_id": to_int(v.get("datastoreId")),
                "controller_mount_point": v.get("controllerMountPoint"),
                "storage_profile": v.get("storageProfile"),
                "size": size,
                "actual_size": size,
                # Not readable: the request is not stored.
                "datastore_auto_selection": None,
                "size_id": None,
            }
        )

    return out


def merge_server_interfaces(server: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The server's interfaces with duplicate names merged (getAllServerInterfaces).

    Early in a server's life an interface name ("eth0") can appear more than
    once: the row carrying the network is the interface, and the first
    address found among the rows is its address. A name with no network row
    is dropped. Order is the first appearance of each name.
    """
    by_name: Dict[str, List[Dict[str, Any]]] = {}
    order: List[str] = []

    for iface in as_list(server.get("interfaces")):
        iface = as_dict(iface)
        name = iface.get("name")

        if name is None:
            continue

        if name not in by_name:
            by_name[name] = []
            order.append(name)

        by_name[name].append(iface)

    merged: List[Dict[str, Any]] = []

    for name in order:
        rows = by_name[name]

        if len(rows) == 1:
            merged.append(rows[0])
            continue

        base = next((r for r in rows if r.get("network") is not None), None)

        if base is None or base.get("id") is None:
            continue

        address = next((r["ipAddress"] for r in rows if r.get("ipAddress") is not None), None)
        merged.append({**base, "ipAddress": address})

    return merged


def network_type_id(value: Any) -> Optional[int]:
    """networkInterfaceTypeId 0 means unset."""
    number = to_int(value)

    return None if number == 0 else number


def interface_fields(iface: Dict[str, Any]) -> Dict[str, Any]:
    ip_mode = iface.get("ipMode")

    return {
        "id": to_int(iface.get("id")),
        "name": iface.get("name"),
        "ip_address": iface.get("ipAddress"),
        "ip_mode": "" if ip_mode is None else ip_mode,
        "network_id": ref_id(iface.get("network")),
        "network_group_id": ref_id(iface.get("networkGroup")),
        "subnet_id": ref_id(iface.get("subnet")),
        "ip_pool": ref_id(iface.get("networkPool")),
        "primary_interface": iface.get("primaryInterface"),
        "network_type_id": None,
    }


def read_network_interfaces(server: Dict[str, Any], instance: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """The interfaces of the instance's server, bond members attached to their bond.

    The server interfaces do not carry the interface type: it is filled from
    instance.interfaces by position, as the provider does.
    """
    interfaces = merge_server_interfaces(server)
    by_id = {to_int(i.get("id")): i for i in interfaces if to_int(i.get("id")) is not None}
    children: Dict[int, List[int]] = {}
    members: Set[int] = set()

    for iface in interfaces:
        iface_id = to_int(iface.get("id"))
        if iface_id is None:
            continue
        subs = [to_int(as_dict(s).get("id")) for s in as_list(iface.get("interfaces"))]
        subs_ids = [s for s in subs if s is not None]
        if subs_ids:
            children[iface_id] = subs_ids
            members.update(subs_ids)

    instance_ifaces = [as_dict(i) for i in as_list(instance.get("interfaces"))]
    out: List[Dict[str, Any]] = []

    for iface in interfaces:
        iface_id = to_int(iface.get("id"))

        if iface_id is None or iface_id in members:
            continue

        entry = interface_fields(iface)
        subs = [interface_fields(by_id[s]) for s in children.get(iface_id, []) if s in by_id]
        entry["child_virtual_networks"] = subs or None
        out.append(entry)

    for index, entry in enumerate(out):
        if index < len(instance_ifaces):
            entry["network_type_id"] = network_type_id(instance_ifaces[index].get("networkInterfaceTypeId"))

    return out or None


def read_evars(envs: Optional[List[Any]]) -> Optional[List[Dict[str, Any]]]:
    if envs is None:
        return None

    out: List[Dict[str, Any]] = []

    for e in envs:
        e = as_dict(e)
        value = e.get("value")
        out.append(
            {
                "name": e.get("name"),
                "value": None if value is None else str(value),
                "export": bool_from_config(e.get("export"), True),
                "masked": bool_from_config(e.get("masked"), False),
            }
        )

    # An empty list when the instance has none; None only when they could not be read.
    return sorted(out, key=lambda e: str(e["name"]))


def instance_from_api(instance: Dict[str, Any], envs: Optional[List[Any]]) -> Dict[str, Any]:
    """GET /api/instances/{id} (and its envs) in the generated InstanceModel's terms, as the provider imports it."""
    cfg = as_dict(instance.get("config"))
    containers = [as_dict(c) for c in as_list(instance.get("containerDetails"))]
    primary = primary_container(instance)
    server = as_dict(primary.get("server")) if primary is not None else {}
    servers = [as_dict(c.get("server")) for c in containers]

    server_ids = sorted(cast(int, to_int(s.get("id"))) for s in servers if to_int(s.get("id")) is not None)
    ips = [as_dict(c).get("ip") for c in as_list(instance.get("connectionInfo"))]
    labels = [str(label) for label in as_list(instance.get("labels"))]

    max_memory = to_int(instance.get("maxMemory"))
    plan_options = {
        "max_memory": None if max_memory is None else max_memory >> MB_SHIFT,
        "max_cores": to_int(instance.get("maxCores")),
        "cores_per_socket": to_int(instance.get("coresPerSocket")),
    }

    out: Dict[str, Any] = {
        "id": to_int(instance.get("id")),
        "name": instance.get("name"),
        "description": instance.get("description"),
        "instance_context": instance.get("instanceContext"),
        "host_name": instance.get("hostName"),
        "status": instance.get("status"),
        "cloud_id": ref_id(instance.get("cloud")),
        "group_id": ref_id(instance.get("group")),
        "instance_type_id": ref_id(instance.get("instanceType")),
        "layout_id": ref_id(instance.get("layout")),
        "plan_id": ref_id(instance.get("plan")),
        "labels": sorted(labels) or None,
        "tags": [{"name": as_dict(t).get("name"), "value": as_dict(t).get("value")} for t in as_list(instance.get("tags"))] or None,
        "layout_size": to_int(cfg.get("layoutSize")) or 1,
        "container_id": None if primary is None else to_int(primary.get("id")),
        "server_uuid": server.get("uuid"),
        "compute_servers": server_ids or None,
        "connection_info": [ip for ip in ips if isinstance(ip, str) and ip] or None,
        "network_domain_id": ref_id(cfg.get("networkDomain")),
        "user_group": ref_id(cfg.get("userGroup")),
        "service_plan_options": plan_options if any(v is not None for v in plan_options.values()) else None,
        "volumes": read_volumes(server),
        "network_interfaces": read_network_interfaces(server, instance),
        "evars": read_evars(envs),
    }

    code = instance_code(instance)
    variant = VARIANT_BY_CODE.get(code) if code is not None else None

    if variant is not None:
        out[variant.name] = VARIANT_READERS[variant.name](cfg)
    else:
        out["config"] = dict(cfg)

    return out


def instance_variant(instance: Dict[str, Any]) -> Optional[str]:
    """The typed block describing an instance, or None for a free-form one."""
    code = instance_code(instance)
    variant = VARIANT_BY_CODE.get(code) if code is not None else None

    return None if variant is None else variant.name


# -- the "already in sync" comparison ------------------------------------------------------------------


def prune_to_given(value: Any, raw: Any) -> Any:
    """``value`` (the default-filled argument) reduced to what ``raw`` (the task's own argument) holds.

    Ansible fills sub-option defaults into ``params``; only the sub-options
    the task gave are compared. Lists are pruned element by element.
    """
    if isinstance(value, dict) and isinstance(raw, dict):
        value_d = cast(Dict[str, Any], value)
        raw_d = cast(Dict[str, Any], raw)
        return {key: prune_to_given(item, raw_d[key]) for key, item in value_d.items() if raw_d.get(key) is not None}

    if isinstance(value, list) and isinstance(raw, list):
        value_l = cast(List[Any], value)
        raw_l = cast(List[Any], raw)
        return [prune_to_given(item, raw_l[i]) if i < len(raw_l) else item for i, item in enumerate(value_l)]

    return value


def environment_code(value: Any, environments: Any) -> Any:
    """instance_context as Morpheus stores it: an environment's code.

    Morpheus accepts an environment's name for instanceContext and stores the
    environment's code instead -- "test", the name of the Test environment,
    is stored as "qa" (found on a live appliance) -- so a task that gave the
    name would report a change on every run. The value is matched, ignoring
    case, against the codes first and then the names; anything else (or no
    list of environments at all) is returned as given, for Morpheus to judge.
    """
    if not isinstance(value, str) or not value:
        return value

    envs = [as_dict(e) for e in as_list(environments)]
    folded = value.casefold()

    for env in envs:
        code = env.get("code")
        if isinstance(code, str) and code.casefold() == folded:
            return code

    for env in envs:
        name, code = env.get("name"), env.get("code")
        if isinstance(name, str) and isinstance(code, str) and name.casefold() == folded:
            return code

    return value


def same_pool(desired: Any, current: Any) -> bool:
    """Resource pool ids: "pool-N" == "N" == N, but "poolGroup-N" is a different object."""

    def norm(value: Any) -> Optional[str]:
        if value is None:
            return None
        text = str(value)
        return text[len("pool-") :] if text.startswith("pool-") else text

    return norm(desired) == norm(current)


def same_mount_point(desired: Any, current: Any) -> bool:
    """"-1:b:t:u" (a new controller) is satisfied by "<id>:b:t:u": Morpheus matches on bus and type."""
    if desired == current:
        return True

    if not isinstance(desired, str) or not isinstance(current, str):
        return False

    want = desired.split(":")
    have = current.split(":")

    return len(want) == 4 and len(have) == 4 and want[0] == "-1" and want[1:] == have[1:]


def size_satisfied(desired: Any, actual: Any) -> bool:
    """A requested size up to the actual one is satisfied: Morpheus rounds up to fit the image and cannot shrink."""
    if desired is None:
        return True

    return actual is not None and desired <= actual


def blank_eq(desired: Any, current: Any) -> bool:
    """Equality where "" and None both mean unset."""
    return blank_none(desired) == blank_none(current)


# Typed-block sub-options that are on/off switches, whatever the spelling:
# a mismatch is refused, so "on"/"true"/True and "off"/"false"/False/absent
# must compare equal.
SWITCH_SUBOPTIONS = frozenset(
    ["nested_virtualization", "no_agent", "create_user", "is_ec2", "enforce_raid_boot_volume", "azurefloating_ip", "os_guest_diagnostics"]
)


def switch(value: Any) -> Any:
    """An on/off value as a bool; absent or "" is off. An unrecognised value is returned unchanged."""
    if value is None or value == "":
        return False

    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("on", "true", "1", "yes"):
            return True
        if lowered in ("off", "false", "0", "no"):
            return False

    return value


def same_block(name: str, desired: Dict[str, Any], current: Dict[str, Any]) -> List[Tuple[str, Any, Any]]:
    """The given sub-options of a typed block that differ from the read-back: (path, current, requested)."""
    differ: List[Tuple[str, Any, Any]] = []

    for key, want in desired.items():
        have = current.get(key)

        if key == "resource_pool_id":
            same = same_pool(want, have)
        elif key == "user_data":
            same = (want or "").strip() == (have or "").strip()
        elif key == "security_groups":
            same = sorted(str(g["id"]) for g in as_list(want)) == sorted(str(as_dict(g).get("id")) for g in as_list(have))
        elif key == "selected_hosts":
            same = list(want or []) == list(have or [])
        elif key in SWITCH_SUBOPTIONS:
            same = switch(want) == switch(have)
        else:
            same = blank_eq(want, have)

        if not same:
            differ.append(("%s.%s" % (name, key), have, want))

    return differ


def tag_set(tags: Any) -> Set[Tuple[str, Any]]:
    return {(str(as_dict(t).get("name")).casefold(), as_dict(t).get("value")) for t in as_list(tags)}


def evar_map(evars: Any) -> Dict[str, Tuple[Any, bool, bool]]:
    out: Dict[str, Tuple[Any, bool, bool]] = {}

    for e in as_list(evars):
        e = as_dict(e)
        export = True if e.get("export") is None else bool(e["export"])
        out[str(e.get("name"))] = (e.get("value"), export, bool(e.get("masked")))

    return out


@dataclass
class Comparison:
    """How a task's arguments relate to an existing instance."""

    # Provision-time options that differ: (name, current, requested).
    refused: List[Tuple[str, Any, Any]] = field(default_factory=lambda: cast(List[Tuple[str, Any, Any]], []))
    # Free-form config keys that differ (warned about only).
    config_keys: List[str] = field(default_factory=lambda: cast(List[str], []))


def compare(desired: Dict[str, Any], current: Dict[str, Any], raw_config: Dict[str, Any], current_variant: Optional[str]) -> Comparison:
    """Compare the options the task gave (``desired``, pruned to what was given) with the read-back.

    ``raw_config`` is the instance's config map as returned, for the
    free-form ``config`` argument; ``current_variant`` the typed block
    describing the instance (None for a free-form type).
    """
    result = Comparison()

    for name in PROVISION_TIME_FIELDS:
        want = desired.get(name)
        if want is None:
            continue
        have = current.get(name)
        if name == "host_name":
            same = blank_eq(want, have)
        else:
            same = want == have
        if not same:
            result.refused.append((name, have, want))

    for name in VARIANTS:
        block = desired.get(name)
        if block is None:
            continue
        if name != current_variant:
            result.refused.append((name, current_variant or "config", name))
            continue
        result.refused.extend(same_block(name, as_dict(block), as_dict(current.get(name))))

    config = desired.get("config")
    if isinstance(config, dict):
        for key, want in cast(Dict[str, Any], config).items():
            if raw_config.get(key) != want:
                result.config_keys.append(key)

    # Updatable options are not compared here: plan_update alone decides what
    # an update changes, so there is one implementation to keep right.
    return result


# -- updating an existing instance ------------------------------------------------------------------------
#
# The provider's Update (instance_update.go): one PUT /api/instances/{id}
# for the PUT_FIELDS, then PUT /api/instances/{id}/resize for the
# RESIZE_FIELDS, then the environment-variable operations. Each call is
# planned here from the given options (pruned to what the task gave) and the
# read-back, before anything is written, so every refusal happens first.

# Statuses that end a resize in failure. Besides the create error statuses,
# morpheus-ui's InstanceService.resizeInstance sets "unknown" (with the
# errors in statusMessage) when the resize fails, and "warning" when a
# container ended up failed.
RESIZE_ERROR_STATUSES = CREATE_ERROR_STATUSES + ("unknown", "warning")

# Existing-volume attributes the resize does not change. The provider sends
# only size changes (createVolumeFromPlanAndState keeps every other attribute
# from state); morpheus-ui's generic buildVolumeResizeSyncLists does not look
# at the storage type or the name at all, and whether a cloud plugin moves a
# disk to another datastore, re-profiles it or moves it to another
# controller is plugin-specific and untested. Refused rather than ignored.
REFUSED_VOLUME_CHANGES = ("name", "root_volume", "storage_type_id", "datastore_id", "storage_profile", "controller_mount_point")

# Request hints with nothing to compare against on an existing volume (the
# API does not store them); they apply only to volumes being added.
VOLUME_REQUEST_HINTS = ("datastore_auto_selection", "size_id")

# Existing-interface attributes the resize does not change: morpheus-ui's
# buildNetworkResizeSyncLists updates an existing interface only when its
# network (network, group or subnet) or its interface type changes, and
# resizeInstance clears every ipAddress in the interfaces it records.
REFUSED_NIC_CHANGES = ("ip_mode", "ip_address", "ip_pool")

NIC_SELECTORS = ("network_id", "network_group_id", "subnet_id")


def put_payload(desired: Dict[str, Any], current: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """The PUT /api/instances/{id} body for the given PUT_FIELDS that differ, and their names.

    name goes out as name and displayName (the provider's makeUpdateAPIcalls);
    an empty description clears it (null, as the provider sends); tags and
    labels are the complete set, so an empty list clears them -- Morpheus
    removes tags only when sent an explicit empty list.
    """
    body: Dict[str, Any] = {}
    changed: List[str] = []

    if desired.get("name") is not None and desired["name"] != current.get("name"):
        body["name"] = body["displayName"] = desired["name"]
        changed.append("name")

    if desired.get("description") is not None and not blank_eq(desired["description"], current.get("description")):
        body["description"] = blank_none(desired["description"])
        changed.append("description")

    if desired.get("instance_context") is not None and not blank_eq(desired["instance_context"], current.get("instance_context")):
        body["instanceContext"] = desired["instance_context"]
        changed.append("instance_context")

    if desired.get("group_id") is not None and desired["group_id"] != current.get("group_id"):
        body["site"] = {"id": desired["group_id"]}
        changed.append("group_id")

    if desired.get("tags") is not None and tag_set(desired["tags"]) != tag_set(current.get("tags")):
        body["tags"] = [{"name": t["name"], "value": t["value"]} for t in as_list(desired["tags"])]
        changed.append("tags")

    if desired.get("labels") is not None and sorted(set(desired["labels"])) != sorted(set(current.get("labels") or [])):
        body["labels"] = list(desired["labels"])
        changed.append("labels")

    return ({"instance": body} if body else None), changed


def match_resize_volumes(desired: List[Dict[str, Any]], current: List[Dict[str, Any]]) -> List[Optional[int]]:
    """For each requested volume, the index of the existing volume it is (None: a new one).

    The read-back has the root volume first whatever order the task gave
    (read_volumes), and the API returns the others in its own order, so the
    order the task lists its volumes in identifies none of them by itself. A
    requested volume is matched, in this order of preference, to the first
    unused existing volume

    1. of the same name;
    2. that is the root volume, when the request is flagged root_volume
       (an unnamed root, or one the task would rename -- refused later);
    3. at the request's own position, else the next one left over, so a
       volume the task neither names nor flags stays positional and a
       renamed volume is compared with (and the rename refused on) the
       volume it stands for rather than removed and added back. Only a
       named request takes the root volume as a leftover -- its rename is
       then refused -- never one with nothing to refuse on, which would
       otherwise resize the root volume unasked.

    When the counts are equal everything pairs up, whatever differs is
    refused, and the one request that can be left without a volume is an
    unnamed, unflagged one whose position a name claimed and that only the
    root volume remains for: the root volume is then left out, which
    resize_volumes refuses. When they differ a named request that no
    existing volume carries is a new volume instead (buildResizeVolumes),
    and a root volume the task neither names nor flags is never given to a
    request at another position, for the same refusal.
    """
    used: Set[int] = set()
    out: List[Optional[int]] = [None] * len(desired)
    equal = len(desired) == len(current)

    def claim(i: int, index: Optional[int]) -> None:
        if index is not None:
            used.add(index)
            out[i] = index

    for i, want in enumerate(desired):
        if want.get("name"):
            claim(i, next((s for s, v in enumerate(current) if s not in used and v.get("name") == want["name"]), None))

    for i, want in enumerate(desired):
        if out[i] is None and want.get("root_volume"):
            claim(i, next((s for s, v in enumerate(current) if s not in used and v.get("root_volume")), None))

    for i, want in enumerate(desired):
        if out[i] is not None or (want.get("name") and not equal):
            continue
        if i < len(current) and i not in used:
            claim(i, i)
        else:
            claim(i, next((s for s, v in enumerate(current) if s not in used and (want.get("name") or not v.get("root_volume"))), None))

    return out


def existing_volume_payload(current: Dict[str, Any], size: Optional[int]) -> Dict[str, Any]:
    """An existing volume as the resize carries it: its read-back attributes, kept by id (updateVolumeMapper)."""
    out: Dict[str, Any] = {"id": current.get("id")}

    for name, key in (
        ("name", "name"),
        ("root_volume", "rootVolume"),
        ("storage_profile", "storageProfile"),
        ("controller_mount_point", "controllerMountPoint"),
    ):
        if current.get(name) is not None:
            out[key] = current[name]

    if size is not None:
        out["size"] = size

    if current.get("storage_type_id") is not None:
        out["storageType"] = current["storage_type_id"]

    if current.get("datastore_id") is not None:
        out["datastoreId"] = str(current["datastore_id"])

    return out


def resize_volumes(desired: List[Dict[str, Any]], current: List[Dict[str, Any]]) -> Tuple[Optional[List[Dict[str, Any]]], List[Tuple[str, Any, Any]]]:
    """The resize's volume list (None when no volume changes) and the refused changes.

    An existing volume keeps its id; a new one goes out with id -1 (and
    sizeId when size_id is given); an existing volume the task omits is left
    out, so Morpheus removes it -- except the root volume, which is refused.
    When the root volume is left out because an unnamed, unflagged request
    found no volume to be (match_resize_volumes), the refusal names that
    request and how to identify the root volume. A requested size at or
    below the actual size is satisfied: Morpheus is never asked to shrink a
    disk.
    """
    refused: List[Tuple[str, Any, Any]] = []
    matches = match_resize_volumes(desired, current)
    resizing = len(desired) != len(current) or None in matches
    out: List[Dict[str, Any]] = []

    for i, (want, index) in enumerate(zip(desired, matches)):
        if index is None:
            out.append(volume_payload(want))
            continue

        have = current[index]

        for name in REFUSED_VOLUME_CHANGES:
            if name not in want or want[name] is None:
                continue
            same = same_mount_point(want[name], have.get(name)) if name == "controller_mount_point" else want[name] == have.get(name)
            if not same:
                refused.append(("volumes[%d].%s" % (i, name), have.get(name), want[name]))

        actual = have.get("actual_size")
        size = actual

        if want.get("size") is not None and not size_satisfied(want["size"], actual):
            size = want["size"]
            resizing = True

        out.append(existing_volume_payload(have, size))

    for index, have in enumerate(current):
        if index not in matches and have.get("root_volume"):
            # An unnamed, unflagged request that no volume was left for is
            # the likely stand-in for the root volume: say which, and how to
            # identify it.
            unidentified = [i for i, (want, m) in enumerate(zip(desired, matches)) if m is None and not want.get("name") and not want.get("root_volume")]
            how = "removed" if not unidentified else "removed (volumes[%d] identifies no volume: set the root volume's name or root_volume)" % unidentified[0]
            refused.append(("volumes", "root volume %r" % have.get("name"), how))

    return (out if resizing else None), refused


def _nic_selector_changed(want: Dict[str, Any], have: Dict[str, Any]) -> bool:
    given = [name for name in NIC_SELECTORS if want.get(name) is not None]

    return bool(given) and any(want[name] != have.get(name) for name in given)


def _resize_nic(
    want: Dict[str, Any], have: Optional[Dict[str, Any]], path: str, refused: List[Tuple[str, Any, Any]], child: bool
) -> Tuple[Dict[str, Any], bool]:
    """One interface of the resize request and whether it changes anything (createNetworkInterfaceFromPlanAndState)."""
    if have is None:
        return nic_payload(want, child=child), True

    changed = False
    merged = dict(have)

    for name in REFUSED_NIC_CHANGES:
        if want.get(name) is None:
            continue
        same = (want[name] or "") == (have.get(name) or "") if name == "ip_mode" else want[name] == have.get(name)
        if not same:
            refused.append(("%s.%s" % (path, name), have.get(name), want[name]))

    if _nic_selector_changed(want, have):
        for name in NIC_SELECTORS:
            merged[name] = want.get(name)
        changed = True

    # Morpheus reports a top-level interface's type (instance.interfaces; 0
    # there means "no type" and reads back as None, so a type the task gives is
    # a real change), but never a child (bond) interface's type. For a child an
    # unknown read-back cannot be compared: the type the task gives is carried
    # in the request, but it is not a change by itself (else every run would
    # resize).
    if want.get("network_type_id") is not None:
        if child and have.get("network_type_id") is None:
            merged["network_type_id"] = want["network_type_id"]
        elif want["network_type_id"] != have.get("network_type_id"):
            merged["network_type_id"] = want["network_type_id"]
            changed = True

    out = nic_payload({**merged, "child_virtual_networks": None}, child=True)
    out["id"] = have.get("id")

    if not child:
        wanted_children = want.get("child_virtual_networks")
        current_children = [as_dict(c) for c in as_list(have.get("child_virtual_networks"))]

        if wanted_children is not None:
            wanted = [as_dict(c) for c in as_list(wanted_children)]
            children, children_changed = _resize_nic_list(wanted, current_children, path + ".child_virtual_networks", refused, True)
            changed = changed or children_changed
            out["networkInterfaces"] = children
        elif current_children:
            out["networkInterfaces"] = [_resize_nic({}, c, "", [], True)[0] for c in current_children]

    return out, changed


def _resize_nic_list(
    desired: List[Dict[str, Any]], current: List[Dict[str, Any]], path: str, refused: List[Tuple[str, Any, Any]], child: bool
) -> Tuple[List[Dict[str, Any]], bool]:
    changed = len(desired) != len(current)
    out: List[Dict[str, Any]] = []

    for i, want in enumerate(desired):
        entry, entry_changed = _resize_nic(want, current[i] if i < len(current) else None, "%s[%d]" % (path, i), refused, child)
        changed = changed or entry_changed
        out.append(entry)

    return out, changed


def resize_nics(desired: List[Dict[str, Any]], current: List[Dict[str, Any]]) -> Tuple[Optional[List[Dict[str, Any]]], List[Tuple[str, Any, Any]]]:
    """The resize's interface list (None when no interface changes) and the refused changes.

    addNetworkInterfacesToResizeRequest: positional; an existing interface
    keeps its id, an added one is appended without one, a removed one is
    left out. Children follow the same rules.
    """
    refused: List[Tuple[str, Any, Any]] = []
    out, changed = _resize_nic_list(desired, current, "network_interfaces", refused, False)

    return (out if changed else None), refused


def plan_cores(value: Any) -> int:
    """A plan's core count as Morpheus uses it: null or 0 means 1."""
    number = to_int(value)

    return number if number else 1


def plan_option_refusals(options: Optional[Dict[str, Any]], plan: Dict[str, Any]) -> List[Tuple[str, Any, Any]]:
    """The given service plan options the plan will not honour: (option, the plan's value, requested).

    Morpheus applies servicePlanOptions.maxMemory only when the plan has
    customMaxMemory, and maxCores / coresPerSocket only when it has
    customCores (morpheus-ui InstanceService and ContainerService); otherwise
    it keeps the plan's values and silently ignores the request. A value equal
    to the plan's own is always fine.
    """
    out: List[Tuple[str, Any, Any]] = []
    options = options or {}

    memory = options.get("max_memory")
    if memory is not None and plan.get("customMaxMemory") is not True:
        plan_memory = (to_int(plan.get("maxMemory")) or 0) >> MB_SHIFT
        if memory != plan_memory:
            out.append(("max_memory", plan_memory, memory))

    if plan.get("customCores") is not True:
        cores = options.get("max_cores")
        if cores is not None and cores != plan_cores(plan.get("maxCores")):
            out.append(("max_cores", plan_cores(plan.get("maxCores")), cores))

        per_socket = options.get("cores_per_socket")
        if per_socket is not None and per_socket != plan_cores(plan.get("coresPerSocket")):
            out.append(("cores_per_socket", plan_cores(plan.get("coresPerSocket")), per_socket))

    return out


def plan_option_message(what: str, plan: Dict[str, Any], plan_id: Any, refusals: List[Tuple[str, Any, Any]]) -> str:
    """The refusal message, one clause per refused option joined with "; "."""
    parts = []

    for option, plan_value, _requested in refusals:
        if option == "max_memory":
            flag, kept, noun = "customMaxMemory", "%s MB" % plan_value, "size"
        else:
            flag, kept, noun = "customCores", "%s %s" % (plan_value, "core(s)" if option == "max_cores" else "core(s) per socket"), "core count"
        parts.append(
            "plan '%s' (id %s) does not allow a custom %s (its %s is off), so Morpheus would keep the plan's %s; "
            "choose a plan with that %s or one that allows a custom %s" % (plan.get("name"), plan_id, option, flag, kept, noun, noun)
        )

    return "%s: %s" % (what, "; ".join(parts))


def service_plan_payload(desired: Optional[Dict[str, Any]], current: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The given service plan options, when any of them differs; maxMemory in bytes."""
    if not desired:
        return None

    have = current or {}

    if all(have.get(name) == value for name, value in desired.items()):
        return None

    return {SERVICE_PLAN_KEYS[name]: (value << MB_SHIFT if name == "max_memory" else value) for name, value in desired.items() if value is not None}


@dataclass
class EvarsDiff:
    """diffEvars: what moves the instance's variables to the requested ones."""

    # New variables, or ones whose value alone changed (one add-or-update call).
    upsert: List[Dict[str, Any]] = field(default_factory=lambda: cast(List[Dict[str, Any]], []))
    # Existing variables whose export or masked changed: the add-or-update
    # call only replaces the value, so they are deleted and added again.
    recreate: List[Dict[str, Any]] = field(default_factory=lambda: cast(List[Dict[str, Any]], []))
    # Variables no longer requested.
    remove: List[str] = field(default_factory=lambda: cast(List[str], []))

    def empty(self) -> bool:
        return not (self.upsert or self.recreate or self.remove)


# The answers of GET /api/instances/{id}/envs that mean "not available here"
# rather than "failed": 404 from an edition without the environmentVariables
# licence feature (HPE VM Essentials, MORPH-13817) and 403 from a role without
# the provisioning-environment permission. Anything else -- a 5xx, a transport
# failure -- is a failure.
ENVS_UNAVAILABLE_STATUSES = (403, 404)


def envs_unavailable(status_code: Optional[int]) -> bool:
    """True when reading the environment variables was refused rather than failed."""
    return status_code in ENVS_UNAVAILABLE_STATUSES


def unreadable_list(response: Any, key: str) -> Optional[str]:
    """Why a 2xx answer that should carry a ``key`` list cannot be read as one; None when it can.

    morpheus-ui answers the list reads the module relies on with the list
    (``instances`` from InstancesController.index, which refuses with a 4xx;
    ``envs`` from InstanceEvarController.index), so a refusal with
    ``success: false`` or an answer without the list says nothing about what
    exists. Read as an empty list it would pass for "none": a name lookup
    would create a duplicate instance, or report a present one absent, and an
    evars read would plan to re-add every variable a task gives.
    """
    refused = refusal(response)

    if refused is not None:
        return "Morpheus refused: %s" % refused

    if not isinstance(as_dict(response).get(key), list):
        return "the API returned no %s list" % key

    return None


def diff_evars(desired: Optional[List[Dict[str, Any]]], current: Optional[List[Dict[str, Any]]]) -> EvarsDiff:
    """The variable changes, sorted by name; nothing when either side is unknown.

    None for ``current`` means the variables could not be read (the endpoint
    is unlicensed or not permitted): they are left alone. A masked variable is
    compared by value like any other: GET /api/instances/{id}/envs returns the
    stored value unmasked (morpheus-ui InstanceEvarController.index ->
    EnvironmentVariableService.getInstanceUserEnvironmentVariables), so a new
    secret is written when it differs from the current one.
    """
    out = EvarsDiff()

    if desired is None or current is None:
        return out

    want = evar_map(desired)
    have = evar_map(current)

    for name in sorted(want):
        value, export, masked = want[name]
        entry = {"name": name, "value": value, "export": export, "masked": masked}

        if name not in have:
            out.upsert.append(entry)
            continue

        cur_value, cur_export, cur_masked = have[name]

        if (export, masked) != (cur_export, cur_masked):
            out.recreate.append(entry)
            continue

        if value != cur_value:
            out.upsert.append(entry)

    out.remove = sorted(name for name in have if name not in want)

    return out


def refusal(echo: Any) -> Optional[str]:
    """The reason Morpheus refused a write it answered with HTTP 200 and ``success: false``; None otherwise.

    The reason is the message, else the field errors ("name: is taken; ..."),
    else "success: false" itself.
    """
    if not isinstance(echo, dict) or cast(Dict[str, Any], echo).get("success") is not False:
        return None

    body = cast(Dict[str, Any], echo)
    msg = body.get("msg")

    if isinstance(msg, str) and msg.strip():
        return msg.strip()

    errors = body.get("errors")

    if isinstance(errors, dict) and errors:
        return "; ".join("%s: %s" % (key, value) for key, value in sorted(cast(Dict[str, Any], errors).items()))

    return "success: false"


def resize_wait_target(status: Optional[str]) -> str:
    """The status a resize returns the instance to.

    morpheus-ui's InstanceService.resizeInstance ends a successful resize in
    "stopped" when the instance was suspended or a container is stopped, and
    in "running" otherwise.
    """
    return "stopped" if status in ("stopped", "suspended") else "running"


def resize_status(status: Optional[str], target: str) -> Tuple[bool, bool]:
    """(done, failed) while waiting for a resize.

    asyncResizeInstance sets "resizing" (and flushes it) before the API
    answers, so the first poll cannot see the old status as the final one.
    """
    if status == target:
        return True, False

    if status in RESIZE_ERROR_STATUSES:
        return True, True

    return False, False


@dataclass
class UpdatePlan:
    """Every call an update makes, planned before any of them."""

    put: Optional[Dict[str, Any]] = None
    put_fields: List[str] = field(default_factory=lambda: cast(List[str], []))
    resize: Optional[Dict[str, Any]] = None
    resize_fields: List[str] = field(default_factory=lambda: cast(List[str], []))
    evars: EvarsDiff = field(default_factory=EvarsDiff)
    refused: List[Tuple[str, Any, Any]] = field(default_factory=lambda: cast(List[Tuple[str, Any, Any]], []))

    def empty(self) -> bool:
        return self.put is None and self.resize is None and self.evars.empty()


# The collections a resize matches against the instance's own. A read-back
# with none -- no container, a server without them, or every volume filtered
# out (CD, external, RAID members) -- leaves nothing to match, and the resize
# would send each requested one as new, the root disk among them. The
# provider fails there (getVolumes, getStateInterfacesFromInstance); a healthy
# instance always has both.
RESIZE_COLLECTIONS = (("volumes", "volumes"), ("network_interfaces", "network interfaces"))


def unmatched_collections(desired: Dict[str, Any], current: Dict[str, Any]) -> List[Tuple[str, int]]:
    """The collections the task gives that the read-back has none of: (label, how many the task gives)."""
    return [(label, len(as_list(desired[name]))) for name, label in RESIZE_COLLECTIONS if desired.get(name) is not None and current.get(name) is None]


# Below this appliance version Morpheus cannot change an instance's network
# interfaces or service plan options in place: the provider (resource.go,
# checkForAttributeUpdate) forces a replacement there; this module refuses.
# Parsed and compared by module_utils/version_check.py.
IN_PLACE_RESIZE_MIN_VERSION = "8.1.2"
VERSION_GATED_RESIZE_FIELDS = ("network_interfaces", "service_plan_options")


def version_gated_fields(resize_fields: List[str]) -> List[str]:
    return [name for name in resize_fields if name in VERSION_GATED_RESIZE_FIELDS]


def plan_update(desired: Dict[str, Any], current: Dict[str, Any]) -> UpdatePlan:
    """Plan the update of an existing instance from the given options (pruned to what the task gave)."""
    plan = UpdatePlan()
    plan.put, plan.put_fields = put_payload(desired, current)

    body: Dict[str, Any] = {}

    if desired.get("plan_id") is not None and desired["plan_id"] != current.get("plan_id"):
        plan.resize_fields.append("plan_id")

    if desired.get("volumes") is not None:
        volumes, refused = resize_volumes([as_dict(v) for v in as_list(desired["volumes"])], [as_dict(v) for v in as_list(current.get("volumes"))])
        plan.refused.extend(refused)
        if volumes is not None:
            body["volumes"] = volumes
            plan.resize_fields.append("volumes")

    if desired.get("network_interfaces") is not None:
        wanted_nics = [as_dict(n) for n in as_list(desired["network_interfaces"])]
        nics, refused = resize_nics(wanted_nics, [as_dict(n) for n in as_list(current.get("network_interfaces"))])
        plan.refused.extend(refused)
        if nics is not None:
            body["networkInterfaces"] = nics
            plan.resize_fields.append("network_interfaces")

    # A new plan brings its own sizes, and Morpheus applies them unless the
    # resize carries the options: when plan_id changes, the given options are
    # sent (and so checked against the new plan before any write) even where
    # they equal the current values.
    plan_changing = "plan_id" in plan.resize_fields
    options = service_plan_payload(desired.get("service_plan_options"), None if plan_changing else current.get("service_plan_options"))
    if options is not None:
        body["servicePlanOptions"] = options
        plan.resize_fields.append("service_plan_options")

    if plan.resize_fields:
        target_plan = desired.get("plan_id") if desired.get("plan_id") is not None else current.get("plan_id")
        plan.resize = {"instance": {"id": current.get("id"), "plan": {"id": target_plan}}, **body}

    plan.evars = diff_evars(desired.get("evars"), current.get("evars"))

    return plan


def predicted_after(desired: Dict[str, Any], current: Dict[str, Any], plan: UpdatePlan) -> Dict[str, Any]:
    """The read-back as the update is expected to leave it (check and diff mode)."""
    after = dict(current)

    for name in plan.put_fields:
        after[name] = blank_none(desired[name]) if name == "description" else desired[name]

    if "plan_id" in plan.resize_fields:
        after["plan_id"] = desired["plan_id"]

    if "service_plan_options" in plan.resize_fields:
        after["service_plan_options"] = {**as_dict(current.get("service_plan_options")), **as_dict(desired["service_plan_options"])}

    for name in ("volumes", "network_interfaces"):
        if name in plan.resize_fields:
            after[name] = desired[name]

    if not plan.evars.empty():
        after["evars"] = [{"name": e["name"], "value": e["value"], "export": e["export"], "masked": e["masked"]} for e in evar_list(desired.get("evars"))]

    return after


def evar_list(evars: Any) -> List[Dict[str, Any]]:
    return [{"name": name, "value": v, "export": x, "masked": m} for name, (v, x, m) in sorted(evar_map(evars).items())]


# -- deleting an instance ------------------------------------------------------------------------------------
#
# The provider's Delete (instance_delete.go): the instance API first -- the
# path the Morpheus UI uses, which tears the virtual machine down through the
# cloud's provisioning service -- and the server API (stop, then DELETE
# /api/servers/{id}) only as the fallback #902 introduced it for: a delete
# Morpheus refuses, or a removal that stops in an error status. It is no
# longer the primary path because on Morpheus 8.1.x it can remove the records
# but leave the virtual machine in the hypervisor (MORPH-18513).

# Instance statuses that mean a removal failed and will not complete.
# "stopped" and "suspended" are deliberately absent: the container-to-instance
# status sync writes them onto a "removing" instance during a normal teardown
# (MORPH-4733). "warning" is what Morpheus sets when the removal job fails,
# with the reason in statusMessage.
DELETE_ERROR_STATUSES = ("denied", "cancelled", "failed", "warning", "restoring")

# Server statuses that end a stop, or a server delete, in failure.
STOP_ERROR_STATUSES = ("denied", "cancelled", "failed", "restoring")

# A server is stopped (and can be deleted) in one of these.
SERVER_STOPPED_STATUSES = ("provisioned", "stopped")

# A server still being torn down with its instance: waited for, not force-deleted.
SERVER_REMOVING_STATUSES = ("deprovisioning", "removing")

# Instance statuses in which Morpheus refuses the delete
# (InstanceService.canDeleteInstance) unless force is honoured, which needs
# the "Provisioning: Force Delete" permission. The delete waits for them to
# clear, for at most DELETE_BUSY_WAIT seconds, then is attempted anyway.
DELETE_BUSY_STATUSES = ("provisioning", "restarting", "resizing", "cloning")
DELETE_BUSY_WAIT = 10 * 60
DELETE_POLL_INTERVAL = 5

# The provider's fixed flags.
INSTANCE_DELETE_QUERY = {"force": "on", "removeVolumes": "on", "releaseEIPs": "on", "releaseFloatingIps": "on"}
SERVER_DELETE_QUERY = {"force": "on", "removeResources": "on", "removeInstances": "on"}


def server_ids_of(instance: Dict[str, Any]) -> List[int]:
    """The servers behind the instance's containers; ValueError when the response lacks them.

    Every container counts, including nodes added after the create
    (hpe_morpheus_instance_node, scaling in Morpheus): they are this
    instance's containers, and Morpheus's own instance delete removes them
    too, so limiting the delete to the primary container would leave servers
    behind. What keeps the server path safe is server_not_dedicated(), not a
    narrower list.
    """
    containers = instance.get("containerDetails")

    if not isinstance(containers, list):
        raise ValueError("the API returned no containers")

    ids: List[int] = []

    for container in cast(List[Any], containers):
        server = as_dict(as_dict(container).get("server"))
        server_id = to_int(server.get("id"))

        if server_id is None:
            raise ValueError("the API returned a container without a server id")

        ids.append(server_id)

    return ids


def delete_failure(status: Optional[str], status_message: Any) -> Optional[str]:
    """Why a removal failed, for an instance still present after its DELETE; None means keep polling.

    statusMessage carries the reason of a failed removal ("Unable to remove
    instance: ..."); it is the only place Morpheus records it.
    """
    if status not in DELETE_ERROR_STATUSES:
        return None

    reason = "reached error status: %s" % status

    if isinstance(status_message, str) and status_message.strip():
        reason += " (%s)" % status_message.strip()

    return reason


def delete_refused(status_code: Optional[int], body: Any) -> bool:
    """True when Morpheus declined the instance DELETE: a 4xx, or a 2xx whose body says success:false.

    Those are the cases the server fallback exists for (locked, busy, a
    policy); any other failure is a hard error. A 404 is not a refusal: the
    instance is already gone, which is what a delete wants (the provider's
    errfmt.CheckDeleted treats it the same way). Nor are 401 and 403: a
    caller who is not signed in, or not allowed to delete the instance, must
    never be escalated to force-deleting its servers (the provider does not
    make this distinction).
    """
    if status_code is not None and 400 <= status_code < 500 and status_code not in (401, 403, 404):
        return True

    return status_code is not None and 200 <= status_code < 300 and isinstance(body, dict) and cast(Dict[str, Any], body).get("success") is False


def server_stop_status(status: Optional[str]) -> Tuple[bool, bool]:
    """(done, failed) while waiting for a server to stop."""
    if status in STOP_ERROR_STATUSES:
        return True, True

    return status in SERVER_STOPPED_STATUSES, False


def server_gone_status(status: Optional[str]) -> Tuple[bool, bool]:
    """(done, failed) for a server still present while waiting for it to go: only a 404 ends the wait."""
    return (True, True) if status in STOP_ERROR_STATUSES else (False, False)


# The only server format the module force-deletes. morpheus-ui renders it as
# computeServerType.format from ComputeServerType.getServerFormat(), which
# tests the host flags first (comboHypervisor, containerHypervisor,
# vmHypervisor, cluster controller/worker, dbHypervisor, cloudService,
# bareMetal) and answers guestVm only when none applies -- so a hypervisor or
# container host can never read as a guest VM.
DEDICATED_SERVER_FORMAT = "guestVm"


def server_not_dedicated(server: Optional[Dict[str, Any]], instance_container_ids: Set[int]) -> Optional[str]:
    """Why a server may not be force-deleted for this instance; None when it is a VM belonging to the instance alone.

    Force-deleting removes the server's resources and every instance on it
    (removeInstances=on), so it is only safe for a guest VM whose containers
    all belong to this instance. The containers come from GET
    /api/servers/{id} ``containers``: the ids of every container on the
    server or on a server whose parent it is (ComputeServer.getContainers()).
    Anything that cannot be shown to be dedicated is left alone.
    """
    if server is None:
        return "it could not be read, so it cannot be shown to belong to this instance alone"

    server_type = as_dict(server.get("computeServerType"))
    server_format = server_type.get("format")

    if server_format != DEDICATED_SERVER_FORMAT:
        return "it is not a guest VM (server type %r, format %r): a host can carry other instances" % (server_type.get("code"), server_format)

    containers = server.get("containers")

    if not isinstance(containers, list):
        return "the API did not list the containers on it"

    others = sorted(c for c in (to_int(item) for item in cast(List[Any], containers)) if c is not None and c not in instance_container_ids)
    unreadable = [item for item in cast(List[Any], containers) if to_int(item) is None]

    if unreadable:
        return "the API listed containers on it without ids"

    if others:
        return "it also carries container(s) %s of other instances" % others

    return None


def container_ids_of(instance: Dict[str, Any]) -> Set[int]:
    return {cid for cid in (to_int(as_dict(c).get("id")) for c in as_list(instance.get("containerDetails"))) if cid is not None}


# -- generic CONSTRAINTS checking ---------------------------------------------------------------------------

CONSTRAINT_KINDS = ("min", "max", "min_length", "max_length", "min_items", "max_items", "object_map")


def _values_at(params: Any, path: List[str], prefix: str) -> List[Tuple[str, Any]]:
    """Every value at a dotted path, descending into lists of sub-option dicts."""
    if not path:
        return [(prefix, params)]

    if isinstance(params, list):
        found: List[Tuple[str, Any]] = []
        for index, item in enumerate(cast(List[Any], params)):
            found.extend(_values_at(item, path, "%s[%d]" % (prefix, index)))
        return found

    if not isinstance(params, dict):
        return []

    head = path[0]
    value = cast(Dict[str, Any], params).get(head)

    if value is None:
        return []

    return _values_at(value, path[1:], "%s.%s" % (prefix, head) if prefix else head)


def check_constraints(params: Dict[str, Any], constraints: Dict[str, Dict[str, Any]]) -> List[str]:
    """Violations of the schema's CONSTRAINTS by the arguments that are set, nested paths included.

    Generic over the kinds the generator emits; an unknown kind is reported
    rather than silently ignored.
    """
    problems: List[str] = []

    for path, rules in sorted(constraints.items()):
        for where, value in _values_at(params, path.split("."), ""):
            for kind, bound in rules.items():
                if kind == "min" and value < bound:
                    problems.append("%s must be at least %s, got %s" % (where, bound, value))
                elif kind == "max" and value > bound:
                    problems.append("%s must be at most %s, got %s" % (where, bound, value))
                elif kind == "min_length" and len(value) < bound:
                    problems.append("%s must be at least %s characters long" % (where, bound))
                elif kind == "max_length" and len(value) > bound:
                    problems.append("%s must be at most %s characters long" % (where, bound))
                elif kind == "min_items" and len(value) < bound:
                    problems.append("%s must have at least %s item(s); omit it instead of giving an empty list" % (where, bound))
                elif kind == "max_items" and len(value) > bound:
                    problems.append("%s must have at most %s item(s)" % (where, bound))
                elif kind == "object_map" and bound and not isinstance(value, dict):
                    problems.append("%s must be a mapping of keys to values" % where)
                elif kind not in CONSTRAINT_KINDS:
                    problems.append("%s: the generated schema has an unsupported constraint %r" % (where, kind))

    return problems


HVM_HOST_AFFINITY_CONFLICT = (
    "config_hvm.kvm_host_id and config_hvm.affinity_group_id cannot both be set. "
    "Morpheus lets the affinity group silently override an explicit host pin - "
    "the instance would land on a host chosen by the affinity group, not the one "
    "you specified. Remove one of the two attributes."
)
