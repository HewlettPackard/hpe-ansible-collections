# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""What the affinity group modules share.

An affinity group is a placement rule of a cluster (or, on VMware, of a
cloud): keep the virtual machines in it on one host, or on different hosts.
Its membership is a list of compute servers the API only ever writes as a
whole: there is no call to add or remove one server, a PUT without the list
empties the group, and so does a PUT with an empty list. Every module that
writes a group therefore reads the membership first and sends it back,
merged with its own change, and verifies the result afterwards.

Here: the version the API needs, the membership helpers and the lock around
a group's read-modify-write, the conversions between the API's shape and
the generated model, and ``ClusterAffinityGroups``, the reads and writes of
one cluster's groups, which the group module and the member module share.
"""

from __future__ import annotations

import fcntl
import os
import stat
import tempfile
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Callable, Dict, Generator, Iterable, List, Optional, Set, Tuple, Union

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cluster_affinity_group_gen

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models, which are optional at runtime.
    from openapi import models as sdk_models
    from openapi.clusters import Clusters

    # The single-item read and the listing report a group in the same shape.
    ApiGroup = Union[sdk_models.GetClusterAffinityGroupAffinityGroup, sdk_models.ListClusterAffinityGroupsAffinityGroup]

GroupModel = cluster_affinity_group_gen.ClusterAffinityGroupModel
PermissionsModel = cluster_affinity_group_gen.ClusterAffinityGroupResourcePermissionsModel

# The affinity group API arrived in Morpheus 8.0.8, but its semantics moved
# twice after that: 8.0.9 made the pool required, and 8.0.10 dropped the
# constraint that a name be unique per cluster and pool. 8.0.10 is therefore
# the first release the modules can rely on, and the one they check for
# (MorpheusModule.require_appliance_version). The provider gates on the same
# value (MORPH-15506); a unit test holds this one to the documented text.
AFFINITY_GROUP_MIN_VERSION = "8.0.10"

# The source of a group that cloud sync discovered (a VMware DRS rule), which
# the cloud rewrites on every sync: read, never written.
SYNC_SOURCE = "sync"

# Groups listed per page.
LIST_PAGE = 100


# -- the membership -------------------------------------------------------------


def server_ids(servers: Optional[Iterable[Any]]) -> List[int]:
    """The member ids of a group as the API reports them, in canonical order.

    The API takes a list of server ids and reports a list of ``{id, name}``
    objects (the SDK's models, or plain dicts from a raw read); only the ids
    take part in a comparison or a write.
    """
    ids: List[int] = []

    for server in servers or []:
        server_id = server.get("id") if isinstance(server, dict) else getattr(server, "id", None)

        if server_id is not None:
            ids.append(int(server_id))

    return sorted(set(ids))


def merged_members(current: Iterable[int], wanted: Iterable[int]) -> List[int]:
    """The membership to send so that a group holds ``wanted`` and keeps everything else."""
    return sorted(set(current).union(wanted))


def without_members(current: Iterable[int], unwanted: Iterable[int]) -> List[int]:
    """The membership to send so that a group holds none of ``unwanted`` and keeps everything else."""
    return sorted(set(current).difference(unwanted))


def lock_directory() -> str:
    """A directory of this user's own for the lock files, under the system temp directory.

    The system temp directory is shared on most controllers: a lock file
    another user made there first cannot be opened, and one they hold would
    hold every fork of ours. The directory is made private and checked to
    be this user's; a name another user has taken is refused (PermissionError)
    rather than used.
    """
    path = os.path.join(tempfile.gettempdir(), "hpe-morpheus-affinity-%d" % os.getuid())

    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass

    info = os.lstat(path)

    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
        raise PermissionError("%s is not a private directory of this user; remove it, or set TMPDIR to a directory of your own" % path)

    return path


@contextmanager
def membership_lock(scope: str, parent_id: int, group_id: int, directory: Optional[str] = None) -> Generator[None, None, None]:
    """Serialise the read-modify-write of one group's membership on this controller.

    Two such cycles interleaving lose one of the changes: each reads the
    list, each writes its own version back, and the last write wins. That
    happens in ordinary use -- a play adding each host's virtual machine to
    the same group runs its tasks in parallel forks -- so the modules take
    this lock, a file lock keyed by the group, around the cycle. It covers
    the forks of one controller only. Against a writer elsewhere, the one
    read-back the modules make afterwards is a partial check: it catches a
    write that landed between this one and itself, and a write that lands
    after it undoes this one unnoticed -- which is why the failure it
    raises says to manage a group from one place. Group ids are only unique
    within their parent, so the scope and the parent are part of the key.
    The file lives in ``directory``, by default this user's own
    (``lock_directory``).
    """
    path = os.path.join(directory or lock_directory(), "%s-%d-%d.lock" % (scope, parent_id, group_id))
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)

    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


# -- conversions ----------------------------------------------------------------


def nullable(value: Any) -> Any:
    """Map the SDK's Unset marker (field absent) to None; the SDK also reports an explicit null as None."""
    return unset_to_none(value)


def permission_groups(sites: Any) -> List[Dict[str, Any]]:
    """The resource permission groups in canonical form: by id, with an explicit default flag."""
    groups: List[Dict[str, Any]] = []

    for site in nullable(sites) or []:
        site_id = site.get("id") if isinstance(site, dict) else getattr(site, "id", None)

        if site_id is None:
            continue

        default = site.get("default") if isinstance(site, dict) else nullable(getattr(site, "default", None))
        groups.append({"id": int(site_id), "default": bool(default)})

    return sorted(groups, key=lambda group: group["id"])


def permissions_from_api(api: Any) -> Optional[PermissionsModel]:
    """Map the API's resourcePermissions ({all, sites}) to the generated model ({all, groups})."""
    if api is None:
        return None

    return PermissionsModel.from_dict({"all": nullable(api.all), "groups": permission_groups(api.sites)})


def normalize_permissions(permissions: Optional[PermissionsModel]) -> Optional[PermissionsModel]:
    """Put the task's resource_permissions in the form the appliance reports them in.

    A sub-option the task leaves out stays None: it is neither compared nor
    sent (an omitted ``groups`` taken for an empty list would clear the
    group's sites).
    """
    if permissions is None:
        return None

    groups = None if permissions.groups is None else permission_groups([group.to_dict(omit_none=False) for group in permissions.groups])

    return PermissionsModel.from_dict({"all": permissions.all, "groups": groups})


def permissions_changed(desired: Optional[PermissionsModel], current: Optional[PermissionsModel]) -> bool:
    """Whether the resource permissions the task gives differ from the group's; a sub-option left out is not compared."""
    if desired is None:
        return False

    for name in ("all", "groups"):
        wanted = getattr(desired, name)

        if wanted is not None and wanted != (None if current is None else getattr(current, name)):
            return True

    return False


def merged_permissions(current: Optional[PermissionsModel], desired: PermissionsModel) -> PermissionsModel:
    """The group's resource permissions with the task's sub-options over them: what an update sends, whole.

    The API takes the block as a whole, and what it does with a sub-option
    left out is not documented, so the sub-options the task does not set
    go back as the group has them.
    """
    merged = {} if current is None else current.to_dict(omit_none=False)

    for name in ("all", "groups"):
        if getattr(desired, name) is not None:
            merged[name] = desired.to_dict(omit_none=False)[name]

    return PermissionsModel.from_dict(merged)


def reference_id(reference: Any) -> Optional[int]:
    """The id of a nested {id, ...} object the API reports, or None."""
    reference = nullable(reference)

    return None if reference is None else nullable(reference.id)


def dict_id(reference: Any) -> Optional[int]:
    """The id of a nested {id, ...} object of a raw JSON read, or None."""
    if not isinstance(reference, dict):
        return None

    value = reference.get("id")

    return value if isinstance(value, int) else None


def named_reference(reference: Any) -> Optional[Dict[str, Any]]:
    """A nested {id, name} object the API reports as a plain dict, or None."""
    reference = nullable(reference)

    return None if reference is None else {"id": nullable(reference.id), "name": nullable(reference.name)}


def group_from_api(api: ApiGroup, cluster_id: int) -> GroupModel:
    """Map the SDK's affinity group model to the generated model."""
    owner_id = reference_id(api.owner)
    permissions = permissions_from_api(api.resource_permissions)

    return GroupModel.from_dict(
        {
            "id": api.id,
            "cluster_id": cluster_id,
            "name": api.name,
            "affinity_type": nullable(api.affinity_type),
            "active": api.active,
            "visibility": api.visibility,
            "source": api.source,
            "pool_id": reference_id(api.pool),
            "servers": server_ids(api.servers),
            "owner": None if owner_id is None else {"id": owner_id},
            "host_group": named_reference(api.host_group),
            "vm_group": named_reference(api.vm_group),
            "resource_permissions": None if permissions is None else permissions.to_dict(omit_none=False),
        }
    )


def group_result(group: GroupModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute the API reports, never the write-only ones."""
    data = group.to_dict(omit_none=False)

    for name in cluster_affinity_group_gen.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


# What a 403 from the create means: the API gates it on both, at full
# (AffinityGroupsController.save's @HasPermission), and its body does not say.
CREATE_PERMISSIONS = "both Infrastructure: Clusters (infrastructure-cluster) and Infrastructure: Storage (infrastructure-storage) at Full"
# What a 403 from the listing means: index is gated on the clouds permission (admin-zones), read or better.
LIST_PERMISSION = "the Infrastructure: Clouds permission (admin-zones) at Read, which listing affinity groups needs"
# What a 403 from a server's read means: /api/servers/{id} is gated on the hosts permission (admin-servers), read or better.
SERVER_PERMISSION = "the Infrastructure: Hosts permission (admin-servers) at Read, which reading the servers a write carries needs"


# -- one cluster's affinity groups ------------------------------------------------


class ClusterAffinityGroups:
    """The reads and writes of one cluster's affinity groups, through the SDK.

    Reads come back as the generated model. A group that cannot be read on
    its own is read from the cluster's listing (see ``find_in_listing``);
    ``partial_read`` says whether the last read went that way, since the
    listing does not carry the resource permissions.
    """

    # Names the scope in the membership lock's key and in messages.
    kind = "cluster"
    what = "cluster affinity group"

    def __init__(self, module: MorpheusModule, cluster_id: int) -> None:
        self.module = module
        self.cluster_id = cluster_id
        self.partial_read = False
        # The cluster's hosts and cloud, read once a write needs them (see check_servers).
        self._scope: Optional[Tuple[Set[int], Optional[int]]] = None

    @property
    def api(self) -> Clusters:
        return self.module.sdk.clusters

    def id_of(self, group: GroupModel, what: str) -> int:
        """The id of a group the API reported, which it always has."""
        if group.id is None:
            self.module.fail_json(msg="%s: the API returned an affinity group without an id" % what)

        return group.id

    @contextmanager
    def locked(self, group_id: int) -> Generator[None, None, None]:
        """Hold the group's membership lock (see ``membership_lock``)."""
        try:
            directory = lock_directory()
        except OSError as err:
            self.module.fail_json(msg="locking %s %s for its update: %s" % (self.what, group_id, err))

        with membership_lock(self.kind, self.cluster_id, group_id, directory):
            yield

    # -- reads ----------------------------------------------------------------

    def find_by_id(self, group_id: int) -> Optional[GroupModel]:
        """The group of an id, or None when the cluster has no such group."""
        # Describes this read, whatever an earlier one had to fall back to.
        self.partial_read = False

        try:
            response = self.api.get_cluster_affinity_group(cluster_id=self.cluster_id, id=group_id)
        except Exception as err:  # noqa: BLE001 - a 404 is absence, a 500 the listing fallback; the rest is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            if self.module.sdk_status_is(err, 500):
                return self.find_in_listing(group_id, err)

            with self.module.api_call("reading %s %s" % (self.what, group_id)):
                raise

        if response.affinity_group is None:
            self.module.fail_json(msg="reading %s %s: the API returned no affinity group object" % (self.what, group_id))

        return group_from_api(response.affinity_group, self.cluster_id)

    def get(self, group_id: int) -> GroupModel:
        """The group of an id that is known to exist."""
        group = self.find_by_id(group_id)

        if group is None:
            self.module.fail_json(msg="reading %s %s: the cluster no longer has it" % (self.what, group_id))

        return group

    def find_in_listing(self, group_id: int, err: Exception) -> Optional[GroupModel]:
        """The group of an id read from the cluster's listing, the fallback for a group whose own endpoint fails.

        A group that has been sent tenant permissions answers its single-item
        GET with 500 from then on, although its record is undamaged and the
        listing still renders it (MORPH-15806). The listing lacks only the
        resource permissions, so a read from it is marked partial and
        reports none. Any other 500 of the endpoint takes the same route, so
        the warning carries what the appliance answered (``err``) for the
        reader to tell the two apart.
        """
        for entry in self.list(exact_name=None):
            if entry.id == group_id:
                self.partial_read = True
                self.module.warn(
                    "%s %s cannot be read on its own: %s. That is how a group that was given tenant permissions answers "
                    "(MORPH-15806); it was read from the cluster's listing, which does not carry its resource permissions"
                    % (self.what, group_id, self.module.describe_api_error(err))
                )
                group = group_from_api(entry, self.cluster_id)
                group.resource_permissions = None

                return group

        return None

    def find_by_name(self, name: str) -> Optional[GroupModel]:
        """The one group of a name, or None; several of that name fail the module, naming their ids."""
        # The API's name filter is by database collation, which is
        # case-insensitive; names are not unique, so several may match.
        wanted = name.casefold()
        matches = [entry for entry in self.list(exact_name=name) if (entry.name or "").casefold() == wanted]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up %s %r: %d affinity groups of cluster %s match; use id to select one" % (self.what, name, len(matches), self.cluster_id),
                ids=[entry.id for entry in matches],
            )

        match_id = matches[0].id

        if match_id is None:
            self.module.fail_json(msg="looking up %s %r: the API returned an affinity group without an id" % (self.what, name))

        # Read the group back through the same call every other path uses:
        # the listing does not carry the resource permissions.
        group = self.find_by_id(match_id)

        if group is None:
            # The listing renders other tenants' public groups too, which the
            # read refuses: not this tenant's to manage, nor to make a
            # namesake of, which later runs could not tell from it.
            self.module.fail_json(
                msg="looking up %s %r: the cluster's listing has affinity group %s of that name, but it cannot be read: another "
                "tenant's group made public, or one deleted meanwhile. Select the group by id, or use a name of this tenant's own"
                % (self.what, name, match_id)
            )

        return group

    def forbidden(self, needs: str) -> Callable[[Exception], str]:
        """An api_call explanation of a 403, whose body does not name the permission the call needs."""

        def explain(err: Exception) -> str:
            if not self.module.sdk_status_is(err, 403):
                return ""

            return "Morpheus answers 403 here when the user lacks %s; its message does not say so" % needs

        return explain

    def list(self, exact_name: Optional[str]) -> List[sdk_models.ListClusterAffinityGroupsAffinityGroup]:
        """Every affinity group of the cluster (with ``exact_name``, those the API's name filter keeps)."""
        what = "listing the affinity groups of cluster %s" % self.cluster_id
        groups: List[sdk_models.ListClusterAffinityGroupsAffinityGroup] = []
        offset = 0

        while True:
            with self.module.api_call(what, explain=self.forbidden(LIST_PERMISSION)):
                response = self.api.list_cluster_affinity_groups(cluster_id=self.cluster_id, name=exact_name, max=LIST_PAGE, offset=offset)

            page = response.affinity_groups or []
            groups.extend(page)
            offset += len(page)
            total = nullable(response.meta.total) if response.meta is not None else None

            if not page or total is None or offset >= total:
                return groups

    # -- the servers a write carries ------------------------------------------

    def cluster_scope(self) -> Tuple[Set[int], Optional[int]]:
        """The ids of the cluster's hosts and of its cloud, read once per run (GET /api/clusters/{id})."""
        if self._scope is None:
            with self.module.api_call("reading cluster %s" % self.cluster_id):
                cluster = self.api.get_cluster(cluster_id=self.cluster_id).cluster

            hosts = {host.id for host in (cluster.servers if cluster is not None else None) or [] if host.id is not None}
            self._scope = (hosts, reference_id(cluster.zone) if cluster is not None else None)

        return self._scope

    def check_servers(self, what: str, servers: Iterable[int]) -> None:
        """Fail before a write that carries a server the API would not load for this user, or one of another cluster.

        Morpheus loads the servers of a write as one list and, when any one
        id is unknown or not accessible to the caller, loads none of them
        and empties the group -- answering success
        (ServerService.loadServersById). Every write carries the whole
        membership, so a typo in server_ids, or an existing member in a site
        the caller cannot see, would wipe the group on a rename. Each id is
        read first (the SDK has no read of one server); one the API does not
        know, or does not show this user, fails the task with nothing sent.
        A read proves less than the full access the write needs, so the
        read-back afterwards remains the last check.

        Nor does Morpheus check that a server belongs to the cluster: a
        foreign one joins silently, and a KEEP_TOGETHER rule then pins
        placement to a host outside the cluster. A server that reports a
        host not among the cluster's, or a cloud not the cluster's, is
        refused; one that reports neither is let through, so a cluster type
        that reports neither is never blocked.
        """
        unreadable: List[int] = []
        elsewhere: List[str] = []

        for server_id in servers:
            try:
                answer = self.module.request_json("GET", "/api/servers/%d" % server_id)
            except Exception as err:  # noqa: BLE001 - a 404 names the server, a 403 the permission; the rest is re-raised through api_call
                if self.module.is_not_found(err):
                    unreadable.append(server_id)
                    continue

                with self.module.api_call("%s: reading server %s" % (what, server_id), explain=self.forbidden(SERVER_PERMISSION)):
                    raise

            server = answer.get("server") if isinstance(answer, dict) else None
            host_id = dict_id((server or {}).get("parentServer"))
            zone_id = dict_id((server or {}).get("zone"))

            if host_id is None and zone_id is None:
                continue

            hosts, cluster_zone_id = self.cluster_scope()

            if (host_id is not None and hosts and host_id not in hosts) or (zone_id is not None and cluster_zone_id is not None and zone_id != cluster_zone_id):
                elsewhere.append("%s (host %s, cloud %s)" % (server_id, host_id, zone_id))

        if unreadable:
            self.module.fail_json(
                msg="%s: server(s) %s do not exist, or this user cannot see them. Morpheus empties a group's whole membership rather "
                "than write a list with such a server in it, so nothing was sent; check the ids, and the group's members"
                % (what, ", ".join(str(server_id) for server_id in unreadable)),
                unreadable_server_ids=unreadable,
            )

        if elsewhere:
            self.module.fail_json(
                msg="%s: server(s) %s are not on cluster %s. Morpheus does not check that, and a KEEP_TOGETHER rule would pin placement "
                "to a host outside the cluster; nothing was sent" % (what, ", ".join(elsewhere), self.cluster_id)
            )

    # -- writes ---------------------------------------------------------------

    def save(self, what: str, payload: sdk_models.SaveClusterAffinityGroupAffinityGroupRequestTypedDict) -> Tuple[int, Optional[Exception]]:
        """Create a group; the id the API gave it, or of the group of that name it made before answering 500 (the 500 beside it).

        On Morpheus 9.0.x a group with a permission row applies a write and
        then fails to render the response (MORPH-15806, the failure of its
        own GET from then on), so a 500 may be a group that was made. It is
        looked for by name -- the create only runs when the name matched
        nothing -- rather than left behind with no id in the result; not
        there, the 500 is reported like any other failure.
        """
        try:
            response = self.api.save_cluster_affinity_group(cluster_id=self.cluster_id, affinity_group=payload)
        except Exception as err:  # noqa: BLE001 - a 500 may be a group that was made; the rest is re-raised through api_call
            name = payload.get("name")
            namesakes = self.list(exact_name=name) if name and self.module.sdk_status_is(err, 500) else []
            # Exactly one namesake is the group this create made (the create
            # runs only when the name matched nothing); several cannot be
            # told apart, and the 500 is reported with that caveat.
            created = self.find_by_id(namesakes[0].id) if len(namesakes) == 1 and namesakes[0].id is not None else None

            if created is None:
                with self.module.api_call(
                    what,
                    explain=lambda failure: (
                        "A group of that name may have been created (%d are listed now); check the cluster" % len(namesakes)
                        if len(namesakes) > 1
                        else self.forbidden(CREATE_PERMISSIONS)(failure)
                    ),
                ):
                    raise

            self.module.warn(
                "%s: Morpheus answered %s after making the group; that is how a group with a permission row answers a write it "
                "has applied on Morpheus 9.0.x (MORPH-15806, fixed in 9.1.2). The group was found by name and read back"
                % (what, self.module.describe_api_error(err))
            )

            return self.id_of(created, what), err

        created_id = response.affinity_group.id if response.affinity_group is not None else None

        if created_id is None:
            self.module.fail_json(msg="%s: the API returned no affinity group id" % what, response=response.model_dump(mode="json"))

        return created_id, None

    def update(self, what: str, group_id: int, payload: sdk_models.UpdateClusterAffinityGroupAffinityGroupRequestTypedDict) -> Optional[Exception]:
        """PUT the group; the 500 Morpheus answered with, if it did, for the read-back to decide on (None on success).

        A group with a permission row applies a write and then fails to
        render the response on Morpheus 9.0.x (MORPH-15806), so a 500 says
        nothing about the write: the caller reads the group back, and
        ``verify`` says whether it took. Every other failure is the task's.
        """
        try:
            self.api.update_cluster_affinity_group(cluster_id=self.cluster_id, id=group_id, affinity_group=payload)
        except Exception as err:  # noqa: BLE001 - a 500 is the read-back's to decide on; the rest is re-raised through api_call
            if self.module.sdk_status_is(err, 500):
                self.module.warn(
                    "%s: Morpheus answered %s; that is how a group with a permission row answers a write it has applied on Morpheus "
                    "9.0.x (MORPH-15806, fixed in 9.1.2). The group is read back to tell" % (what, self.module.describe_api_error(err))
                )

                return err

            with self.module.api_call(what):
                raise

        return None

    def delete(self, what: str, group_id: int) -> bool:
        """DELETE the group; whether Morpheus made the delete, as against refusing it.

        A refused delete is a 400 on Morpheus 9.0 (``success: false``,
        "Failed to delete affinity group" for a cluster type without
        affinity groups), which api_call reports. The provider met a refusal
        answered with 200 and ``success: false`` on another release
        (MORPH-17987), so the flag is checked too; the SDK's model keeps no
        reason Morpheus may have given.
        """
        with self.module.api_call(what):
            response = self.api.delete_cluster_affinity_group(cluster_id=self.cluster_id, id=group_id)

        return response.success is not False
