#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: datastore_info
short_description: Look up a Morpheus datastore
version_added: 0.1.0
description:
  - Look up one datastore in HPE Morpheus by O(id) or by O(name) and return
    it.
  - Exactly one of O(id) or O(name) must be given. Datastore names are matched
    case-insensitively, as the API matches them.
  - Every HVM cluster has datastores of its own named C(local),
    C(morpheus-cloud-init) and C(morpheus-images), so on an appliance with
    more than one cluster a name alone matches one per cluster. The task then
    fails listing their C(ids); set O(cluster_id) to look the name up among
    that cluster's datastores only, or select one by O(id).
  - With O(id) and O(cluster_id), the datastore must be one of that cluster's
    datastores (as the API's cluster-scoped read decides); otherwise the task
    fails.
  - The task fails when no datastore matches, or when O(cluster_id) names a
    cluster that does not exist.
  - This module makes no changes and always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.datastore_info_gen
attributes:
  check_mode:
    description: Runs the lookup in check mode without modifying the appliance.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.datastore_info_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - See the collection README for shared lookup behaviour and examples.
  - RV(datastore.config) is returned as the API sends it, with the API's
    camelCase keys and its raw values. For an NFS, GFS2, Alletra MP HVM or
    Alletra MP BMaaS datastore the same values are also returned in the typed
    block of that type (RV(datastore.config_nfs), RV(datastore.config_gfs2),
    RV(datastore.config_alletramp_hvm), RV(datastore.config_alletramp_bmaas));
    the Alletra MP blocks' remaining keys are in RV(datastore.config_from_api).
    The typed blocks of the other types are null.
  - Some appliances return HTTP 404 when reading a datastore that appears in
    the listing. Users without the storage permission receive HTTP 403.
    In either case, a lookup by O(name) returns the listing entry instead.
    It may contain fewer attributes. Older appliances and users without the
    storage permission receive only ids and names in the listing.
  - RV(datastore.associated_resource_type) and RV(datastore.associated_resource_id)
    are the cloud or cluster the datastore reports it belongs to; they are null
    when the appliance does not report that association or reports one this
    module does not know. RV(datastore.tenants) and RV(datastore.resource_permissions)
    come from that cloud's or cluster's read of the datastore. They are also
    null if that read fails; the lookup itself still succeeds.
  - RV(datastore.cluster_id) is the O(cluster_id) the task gave (null when
    none), not an attribute of the datastore.
'''

EXAMPLES = r'''
- name: Look up a cluster's datastore by name
  hpe.morpheus.datastore_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: local
    cluster_id: 4
  register: ds

- name: Look up a datastore by id
  hpe.morpheus.datastore_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 12

- name: Look up a datastore whose name is unique on the appliance
  hpe.morpheus.datastore_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: nfs-shared
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.datastore_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
datastore:
  description:
    - The datastore object.
  returned: success
  type: dict
  contains:
    active:
      description:
        - No description available.
      returned: success
      type: bool
    allow_provision:
      description:
        - No description available.
      returned: success
      type: bool
    allow_read:
      description:
        - No description available.
      returned: success
      type: bool
    allow_write:
      description:
        - No description available.
      returned: success
      type: bool
    associated_resource_id:
      description:
        - The ID of the resource this datastore is associated with, e.g. Cloud, Cluster
      returned: success
      type: int
    associated_resource_type:
      description:
        - Type of the resource this datastore is associated with, can be 'Cloud' or 'Cluster'
      returned: success
      type: str
    cloud:
      description:
        - The Cloud this datastore is associated with
      returned: success
      type: dict
      contains:
        id:
          description:
            - No description available.
          returned: success
          type: int
    cluster_id:
      description:
        - >-
          Cluster whose datastores the lookup is limited to. Every HVM cluster has datastores of its
          own — `local`, `morpheus-cloud-init`, `morpheus-images` — so with two clusters on an
          appliance a lookup by `name` alone finds one of each and fails. Set `cluster_id` to look
          the name up among that cluster's datastores only; with `id`, the datastore must be one of
          that cluster's. A filter on the lookup, not an attribute of the datastore: the API does
          not report it, and the value is the one given.
      returned: success
      type: int
    code:
      description:
        - No description available.
      returned: success
      type: str
    config:
      description:
        - Generic configuration options for the datastore, varies based on the type of datastore.
      returned: success
      type: raw
    config_alletramp_bmaas:
      description:
        - Alletra MP Bare Metal (BMaaS) configuration
      returned: success
      type: dict
      contains:
        protocol_type:
          description:
            - Storage protocol type, either iSCSI or FC (Fibre Channel)
          returned: success
          type: str
    config_alletramp_hvm:
      description:
        - Alletra MP HVM configuration
      returned: success
      type: dict
      contains:
        enable_ransomware:
          description:
            - Enable ransomware protection for this datastore
          returned: success
          type: bool
        protocol_type:
          description:
            - Storage protocol type, either iSCSI or FC (Fibre Channel)
          returned: success
          type: str
    config_from_api:
      description:
        - Configuration options for the datastore as returned from the API.
      returned: success
      type: raw
    config_gfs2:
      description:
        - GFS2 configuration
      returned: success
      type: dict
      contains:
        block_device:
          description:
            - Block device for target GFS2
          returned: success
          type: str
    config_nfs:
      description:
        - NFS datastore config
      returned: success
      type: dict
      contains:
        source_dir_path:
          description:
            - Path to the target NFS export directory
          returned: success
          type: str
        source_hostname:
          description:
            - Host name or IP address for target NFS instance
          returned: success
          type: str
    datastore_type:
      description:
        - The type of datastore.
      returned: success
      type: dict
      contains:
        code:
          description:
            - The code of the datastore type.
          returned: success
          type: str
        id:
          description:
            - The ID of the datastore type.
          returned: success
          type: int
    datastores:
      description:
        - List of datastores associated with this datastore, for use with vSphere clouds.
      returned: success
      type: list
      elements: dict
      contains:
        id:
          description:
            - id of the component datastore
          returned: success
          type: int
        name:
          description:
            - Name of the component datastore
          returned: success
          type: str
    default_store:
      description:
        - No description available.
      returned: success
      type: bool
    drs_enabled:
      description:
        - No description available.
      returned: success
      type: bool
    external_id:
      description:
        - UUID for the datastore
      returned: success
      type: str
    external_path:
      description:
        - External path for the datastore, e.g. mount path, datastore path, etc.
      returned: success
      type: str
    external_type:
      description:
        - External type for the datastore, e.g. rbd, netfs, dir:gfs2
      returned: success
      type: str
    free_space:
      description:
        - No description available.
      returned: success
      type: int
    heart_beat_target:
      description:
        - No description available.
      returned: success
      type: bool
    id:
      description:
        - The ID of the datastore
      returned: success
      type: int
    locations:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        ref_id:
          description:
            - No description available.
          returned: success
          type: int
        ref_type:
          description:
            - Type of the location, e.g. 'ComputeServer'
          returned: success
          type: str
        status:
          description:
            - Status of the location, e.g. 'provisioned', 'provisioning', 'failed', 'warning'
          returned: success
          type: str
        status_message:
          description:
            - No description available.
          returned: success
          type: str
    name:
      description:
        - >-
          The name of the datastore. Must not be empty. Clusters' datastores share names (`local` on
          every HVM cluster); see `cluster_id`.
      returned: success
      type: str
    online:
      description:
        - No description available.
      returned: success
      type: bool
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
    resource_permissions:
      description:
        - No description available.
      returned: success
      type: dict
      contains:
        groups:
          description:
            - No description available.
          returned: success
          type: list
          elements: dict
          contains:
            default:
              description:
                - Is the datastore the group default
              returned: success
              type: bool
            id:
              description:
                - The group id
              returned: success
              type: int
            name:
              description:
                - The group name
              returned: success
              type: str
    resource_pool:
      description:
        - The resource pool this datastore is associated with (for some Cloud datastores)
      returned: success
      type: dict
      contains:
        id:
          description:
            - No description available.
          returned: success
          type: int
    status:
      description:
        - >-
          The current status of the datastore, e.g. 'provisioned', 'provisioning', 'failed',
          'warning'
      returned: success
      type: str
    status_message:
      description:
        - Additional details about the current status of the datastore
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
    storage_size:
      description:
        - No description available.
      returned: success
      type: int
    tenants:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        default_store:
          description:
            - If the datastore is the default store
          returned: success
          type: bool
        default_target:
          description:
            - If the datastore is the default target
          returned: success
          type: bool
        id:
          description:
            - The tenant ID
          returned: success
          type: int
    type:
      description:
        - >-
          The underlying type of the datastore, e.g. 'generic', 'cluster', 'nfs', 'vmfs', 'NFS
          Pool', 'Directory Pool', 'GFS2 Pool (Global File System 2)', 'storage-profile', 'ext'
      returned: success
      type: str
    visibility:
      description:
        - >-
          Visibility level of the datastore, can be 'private' or 'public'. If not specified,
          defaults to 'private'.
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import PAGE_SIZE, read
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import datastore_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi.clouds import Clouds
    from openapi.clusters import Clusters

DatastoreModel = schema.DatastoreModel

# The datastore type codes that select a typed configuration block (the
# provider's datasources/datastore consts).
NFS_CODE = "libvirt-netfs-nfs"
ALLETRA_MP_HVM_CODE = "hpedatastore-alletra-mp"
ALLETRA_MP_BMAAS_CODE = "hpedatastore-alletra-mp-bmaas"
GFS2_CODE = "libvirt-dir-gfs2"

# refType values naming what the datastore belongs to, and the
# associated_resource_type each is reported as.
CLOUD_REF_TYPE = "ComputeZone"
CLUSTER_REF_TYPE = "ComputeServerGroup"
ASSOCIATED_TYPES = {CLOUD_REF_TYPE: "Cloud", CLUSTER_REF_TYPE: "Cluster"}

# A datastore as the API reports it: the JSON object, camelCase keys. Every
# source (the single read, either listing's entry) is mapped from this one
# shape, so a listing entry used as the fallback maps exactly like a read.
Raw = Dict[str, Any]

# The appliance-wide read and listing are read as raw JSON through
# request_json(), not through the SDK. Their generated models require
# datastoreType, type and status, which the appliance leaves null on legacy
# datastores and omits altogether for a user without the storage permission
# (listBasic: id and name only), so the SDK would reject exactly the listing
# entries the fallback below is for; and they spell the key heartBeatTarget
# where the appliance sends heartbeatTarget, so the SDK drops it. The
# cluster- and cloud-scoped operations' models are lenient and used as
# generated. (Spec fixes to report: storageDatastore.yaml's required list and
# that key.)
DATASTORES_PATH = "/api/data-stores"


def dump(model: Any) -> Raw:
    """An SDK response model as the API's JSON object (camelCase keys, unset fields left out)."""
    return model.model_dump(by_alias=True)


def as_bool(value: Any) -> Optional[bool]:
    """A config boolean the API sends as a bool or as a string.

    The Alletra MP plugin's enableransomware is a checkbox, so it arrives as
    "on"/"off" (the provider writes it so); the provider's StringToBool also
    reads "true"/"false", "yes"/"no" and "1"/"0". Anything else is None.
    """
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        word = value.strip().lower()
        if word in ("on", "true", "yes", "1"):
            return True
        if word in ("off", "false", "no", "0"):
            return False

    return None


def as_str(value: Any) -> Optional[str]:
    return value if isinstance(value, str) else None


def typed_config(type_code: Optional[str], config: Optional[Raw]) -> Dict[str, Any]:
    """The typed configuration blocks the datastore type selects, from the raw config map.

    Returns every block (config_nfs, config_gfs2, config_alletramp_hvm,
    config_alletramp_bmaas, config_from_api); all but the one the type
    selects are None, and all are None for any other type. The Alletra MP
    plugins report keys besides the typed ones; those go to config_from_api,
    as the provider's data source does.
    """
    cfg: Raw = config or {}
    blocks: Dict[str, Any] = dict.fromkeys(
        ("config_nfs", "config_gfs2", "config_alletramp_hvm", "config_alletramp_bmaas", "config_from_api")
    )

    def rest(*typed: str) -> Raw:
        return {key: value for key, value in cfg.items() if key not in typed}

    if type_code == NFS_CODE:
        blocks["config_nfs"] = schema.DatastoreConfigNfsModel(
            source_hostname=as_str(cfg.get("sourceHostname")), source_dir_path=as_str(cfg.get("sourceDirPath"))
        )
    elif type_code == GFS2_CODE:
        blocks["config_gfs2"] = schema.DatastoreConfigGfs2Model(block_device=as_str(cfg.get("blockDevice")))
    elif type_code == ALLETRA_MP_HVM_CODE:
        blocks["config_alletramp_hvm"] = schema.DatastoreConfigAlletrampHvmModel(
            enable_ransomware=as_bool(cfg.get("enableransomware")), protocol_type=as_str(cfg.get("protocolType"))
        )
        blocks["config_from_api"] = rest("enableransomware", "protocolType")
    elif type_code == ALLETRA_MP_BMAAS_CODE:
        blocks["config_alletramp_bmaas"] = schema.DatastoreConfigAlletrampBmaasModel(protocol_type=as_str(cfg.get("protocolType")))
        blocks["config_from_api"] = rest("protocolType")

    return blocks


def ref_id(value: Any) -> Optional[int]:
    """The ``id`` of a ``{"id": n}`` reference, or None."""
    return value.get("id") if isinstance(value, dict) else None


def id_model(model: Any, value: Any) -> Any:
    """A generated ``{id}`` model for a reference, or None when the API gave none."""
    found = ref_id(value)

    return None if found is None else model(id=found)


def entries(value: Any) -> List[Raw]:
    return [entry for entry in (value or []) if isinstance(entry, dict)]


def sort_key(*keys: str) -> Callable[[Raw], Tuple[str, ...]]:
    return lambda entry: tuple(str(entry.get(key)) for key in keys)


def association_from_api(owner: Optional[Raw]) -> Dict[str, Any]:
    """tenants and resource_permissions from the cloud's or cluster's read of the datastore.

    Groups only, as the provider: the read's resourcePermission(s).sites.
    """
    if owner is None:
        return {"tenants": None, "resource_permissions": None}

    tenants = [
        schema.DatastoreTenantsModel(id=tenant.get("id"), default_store=tenant.get("defaultStore"), default_target=tenant.get("defaultTarget"))
        for tenant in sorted(entries(owner.get("tenants")), key=sort_key("id"))
    ] if owner.get("tenants") is not None else None

    permissions = owner.get("resourcePermissions") or owner.get("resourcePermission")
    sites = permissions.get("sites") if isinstance(permissions, dict) else None
    groups = None if sites is None else schema.DatastoreResourcePermissionsModel(
        groups=[
            schema.DatastoreResourcePermissionsGroupsModel(id=site.get("id"), name=site.get("name"), default=site.get("default"))
            for site in sorted(entries(sites), key=sort_key("id"))
        ]
    )

    return {"tenants": tenants, "resource_permissions": groups}


def datastore_from_api(datastore: Raw, owner: Optional[Raw] = None, cluster_id: Optional[int] = None) -> DatastoreModel:
    """Map a datastore (and its owner's read of it, see read_owner) to the generated model.

    A pure mapping, mirroring the provider's datastoreToModel; ``owner`` is
    None when the association is unknown or its read failed.
    """
    datastore_type = datastore.get("datastoreType") if isinstance(datastore.get("datastoreType"), dict) else None
    type_code = datastore_type.get("code") if datastore_type is not None else None
    config = datastore.get("config") if isinstance(datastore.get("config"), dict) else None
    associated_type = ASSOCIATED_TYPES.get(datastore.get("refType") or "")
    known = associated_type is not None and datastore.get("refId") is not None

    return DatastoreModel(
        id=datastore.get("id"),
        name=datastore.get("name"),
        type=datastore.get("type"),
        code=datastore.get("code"),
        visibility=datastore.get("visibility"),
        status=datastore.get("status"),
        status_message=datastore.get("statusMessage"),
        active=datastore.get("active"),
        online=datastore.get("online"),
        external_id=datastore.get("externalId"),
        external_type=datastore.get("externalType"),
        external_path=datastore.get("externalPath"),
        storage_size=datastore.get("storageSize"),
        free_space=datastore.get("freeSpace"),
        heart_beat_target=datastore.get("heartbeatTarget"),  # the appliance's key (the spec's heartBeatTarget is never sent)
        allow_provision=datastore.get("allowProvision"),
        allow_write=datastore.get("allowWrite"),
        allow_read=datastore.get("allowRead"),
        drs_enabled=datastore.get("drsEnabled"),
        default_store=datastore.get("defaultStore"),
        datastore_type=None if datastore_type is None else schema.DatastoreDatastoreTypeModel(id=datastore_type.get("id"), code=type_code),
        cloud=id_model(schema.DatastoreCloudModel, datastore.get("zone")),
        resource_pool=id_model(schema.DatastoreResourcePoolModel, datastore.get("zonePool")),
        owner=id_model(schema.DatastoreOwnerModel, datastore.get("owner")),
        storage_server=id_model(schema.DatastoreStorageServerModel, datastore.get("storageServer")),
        datastores=None if datastore.get("datastores") is None else [
            schema.DatastoreDatastoresModel(id=entry.get("id"), name=entry.get("name"))
            for entry in sorted(entries(datastore.get("datastores")), key=sort_key("id"))
        ],
        locations=None if datastore.get("locations") is None else [
            schema.DatastoreLocationsModel(
                ref_id=entry.get("refId"), ref_type=entry.get("refType"), status=entry.get("status"), status_message=entry.get("statusMessage")
            )
            for entry in sorted(entries(datastore.get("locations")), key=sort_key("refType", "refId"))
        ],
        associated_resource_type=associated_type if known else None,
        associated_resource_id=datastore.get("refId") if known else None,
        config=config,
        cluster_id=cluster_id,
        **association_from_api(owner if known else None),
        **typed_config(type_code, config),
    )


# -- the lookup ----------------------------------------------------------------


def fail_ambiguous(module: MorpheusModule, name: str, matches: List[Raw], cluster_id: Optional[int]) -> None:
    ids = [entry.get("id") for entry in matches]

    if cluster_id is None:
        # Every HVM cluster has its own local / morpheus-cloud-init /
        # morpheus-images, so this is the common case and cluster_id the fix.
        module.fail_json(msg="multiple datastores were returned for name %r; set cluster_id to select the cluster's, or use id" % name, ids=ids)

    module.fail_json(msg="multiple datastores were returned for name %r in cluster %d; use id to select one" % (name, cluster_id), ids=ids)


def match_one(module: MorpheusModule, name: str, listed: List[Raw], total: Optional[int], cluster_id: Optional[int]) -> Raw:
    """The one listing entry named ``name``: find_one's guard and match, with a cluster-aware ambiguity."""
    where = "" if cluster_id is None else " in cluster %d" % cluster_id

    if total is not None and total > len(listed):
        module.fail_json(msg="looking up datastore %r%s: %d datastores match, more than one page; use id to select one" % (name, where, total))

    wanted = name.casefold()
    matches = [entry for entry in listed if (entry.get("name") or "").casefold() == wanted]

    if not matches:
        module.fail_json(msg="no datastore found with name %r%s" % (name, where))

    if len(matches) > 1:
        fail_ambiguous(module, name, matches, cluster_id)

    if matches[0].get("id") is None:
        module.fail_json(msg="looking up datastore %r%s: the API returned a datastore without an id" % (name, where))

    return matches[0]


def read_or_entry(module: MorpheusModule, entry: Raw, get: Callable[[int], Optional[Raw]]) -> Raw:
    """The datastore a name resolved to: the single read, or the listing entry when that read fails.

    Some appliances answer GET /api/data-stores/{id} with 404 for a
    (cloud-associated) datastore their listing returns; a user without the
    storage permission gets 403 and is listed ids and names only, as older
    appliances list everyone. The read is the better answer when it works;
    when it fails, for any API reason as in the provider, the entry the
    listing gave is still the datastore, and resolving a name to an id is
    what this lookup is mostly asked for. This is why the lookup does not use
    find_one, which always re-reads and fails with the read (and why the
    appliance-wide calls are raw JSON: see DATASTORES_PATH).
    """
    try:
        found = get(entry["id"])
    except Exception as err:  # noqa: BLE001 - only API failures fall back
        if not module.is_api_error(err):
            raise
        found = None

    return found if found is not None else entry


def lookup(module: MorpheusModule) -> Tuple[Raw, Optional[Raw]]:
    """The datastore the options select, and the lookup's own cluster-scoped read of it, if any.

    That read is the membership check of a lookup by O(id) within O(cluster_id):
    GET /api/clusters/{cluster_id}/datastores/{id}, the same call read_owner
    makes when that cluster is the datastore's own, so it is handed on rather
    than made twice. None on every other path.
    """
    clusters: Clusters = module.sdk.clusters
    object_id: Optional[int] = module.params.get("id")
    name: Optional[str] = module.params.get("name")
    cluster_id: Optional[int] = module.params.get("cluster_id")

    def get(datastore_id: int) -> Optional[Raw]:
        body = module.request_json("GET", "%s/%d" % (DATASTORES_PATH, datastore_id))
        found = body.get("datastore") if isinstance(body, dict) else None

        return found if isinstance(found, dict) else None

    if object_id is not None:
        datastore = read(module, "datastore", object_id, get)
        member: Optional[Raw] = None

        if cluster_id is not None:
            # The cluster-scoped read answers 404 for any datastore the
            # cluster does not have, shared ones included: the API's own
            # membership test (and a cluster that does not exist has none).
            try:
                response = clusters.get_cluster_datastore(cluster_id=cluster_id, id=object_id)
            except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
                if module.is_not_found(err):
                    module.fail_json(msg="no datastore found with id %s in cluster %d" % (object_id, cluster_id))

                with module.api_call("checking that datastore %s is one of cluster %d's" % (object_id, cluster_id)):
                    raise
            else:
                member = None if response.datastore is None else dump(response.datastore)

        return datastore, member

    if name is None or not name.strip():
        # A blank name matches nothing; refuse it before any call.
        module.fail_json(msg="name must not be empty")

    if cluster_id is None:
        # The name filter is exact (under the database's case-insensitive
        # collation) and meta.total counts the matches; same-name datastores
        # are the clusters' own (local, morpheus-cloud-init, ...).
        with module.api_call("looking up datastore %r" % name):
            body = module.request_json("GET", DATASTORES_PATH, query={"name": name, "max": PAGE_SIZE})
        page = body if isinstance(body, dict) else {}
        listed = entries(page.get("datastores"))
        meta = page.get("meta")
        total = meta.get("total") if isinstance(meta, dict) and isinstance(meta.get("total"), int) else None
    else:
        # The cluster's own listing takes the same filter and answers with
        # that cluster's datastores only; it answers 404 ("Cluster not found
        # with id N") when the cluster does not exist.
        try:
            cluster_response = clusters.list_cluster_datastores(cluster_id=cluster_id, name=name, max=PAGE_SIZE)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if module.is_not_found(err):
                module.fail_json(
                    msg="no datastore found with name %r in cluster %d: the cluster was not found (%s)"
                    % (name, cluster_id, module.describe_api_error(err))
                )

            with module.api_call("looking up datastore %r in cluster %d" % (name, cluster_id)):
                raise
        listed = [dump(entry) for entry in cluster_response.datastores or []]
        meta = unset_to_none(cluster_response.meta)
        total = unset_to_none(meta.total) if meta is not None else None

    return read_or_entry(module, match_one(module, name, listed, total, cluster_id), get), None


def read_owner(module: MorpheusModule, datastore: Raw, cluster_id: Optional[int] = None, cluster_read: Optional[Raw] = None) -> Optional[Raw]:
    """The owning cloud's or cluster's read of the datastore, or None.

    The tenants and group permissions are only there; the association itself
    (associated_resource_type / _id) is the datastore's own refType / refId
    and does not depend on this read. An appliance that does not report the
    association, an unknown refType, or a failed read leaves the tenants and
    permissions null: a datastore that can be named is still worth returning,
    as the provider's data source has it.

    ``cluster_read`` is the lookup's own read of the datastore through
    ``cluster_id`` (see lookup); when that cluster is the owner it is this
    read, and the endpoint is not asked again.
    """
    ref_type = datastore.get("refType")
    owner_id = datastore.get("refId")
    datastore_id = datastore.get("id")

    if owner_id is None or datastore_id is None or ref_type not in ASSOCIATED_TYPES:
        return None

    if ref_type == CLUSTER_REF_TYPE and cluster_read is not None and owner_id == cluster_id:
        return cluster_read

    clouds: Clouds = module.sdk.clouds
    clusters: Clusters = module.sdk.clusters

    try:
        if ref_type == CLOUD_REF_TYPE:
            found: Any = clouds.get_cloud_datastores(zone_id=owner_id, id=datastore_id).datastore
        else:
            found = clusters.get_cluster_datastore(cluster_id=owner_id, id=datastore_id).datastore
    except Exception as err:  # noqa: BLE001 - only API failures are tolerated
        if not module.is_api_error(err):
            raise
        module.warn("reading datastore %s through its %s %s failed, so its tenants and permissions are not returned: %s"
                    % (datastore_id, ASSOCIATED_TYPES[ref_type].lower(), owner_id, module.describe_api_error(err)))
        return None

    return None if found is None else dump(found)


def main() -> None:
    module = MorpheusModule(
        schema,
        # The generated schema carries neither rule (the provider's id/name
        # exclusivity is not in a form the generator reads); a unit test pins
        # both. cluster_id combines with either selector.
        mutually_exclusive=[["id", "name"]],
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    cluster_id: Optional[int] = module.params.get("cluster_id")
    datastore, cluster_read = lookup(module)
    mapped = datastore_from_api(datastore, read_owner(module, datastore, cluster_id, cluster_read), cluster_id)

    module.exit_json(changed=False, datastore=mapped.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
