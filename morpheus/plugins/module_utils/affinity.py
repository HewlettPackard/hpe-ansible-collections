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

The cluster and the cloud modules differ in their scope alone -- the parent
the groups belong to, the SDK calls that reach them, and the pool, which
Morpheus assigns to a cluster's group and takes for a cloud's. So the
policy lives here: ``AffinityGroupManager`` for a group, and
``AffinityGroupMemberManager`` for its members, each over an
``AffinityGroups`` scope (``ClusterAffinityGroups``, ``CloudAffinityGroups``)
that holds the reads and writes of one parent's groups through the SDK.
A module documents its scope, classifies its generated options and runs
the manager.
"""

from __future__ import annotations

import fcntl
import os
import stat
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Dict, Generator, Iterable, List, Optional, Set, Tuple, cast

from ansible_collections.hpe.morpheus.plugins.module_utils import version_check
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import cloud_affinity_group_gen, cluster_affinity_group_gen

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute and request key used below against
    # the generated models, which are optional at runtime.
    from openapi import models as sdk_models
    from openapi.clusters import Clusters

# The affinity group API arrived in Morpheus 8.0.8, but its semantics moved
# twice after that: 8.0.9 made the pool required, and 8.0.10 dropped the
# constraint that a name be unique per cluster and pool. 8.0.10 is therefore
# the first release the modules can rely on, and the one they check for
# (version_check.require). The provider gates on the same
# value (MORPH-15506); a unit test holds this one to the documented text.
AFFINITY_GROUP_MIN_VERSION = "8.0.10"

# Morpheus 9.1 validates an affinity group's rule shape: a group is either a
# VM-to-VM rule with at least one server, or a VM-to-Host rule (a VM group
# and a host group, no servers). An empty group is neither, and the API
# refuses it -- on create, and on an update that removes the last server
# (HTTP 400, errors.servers = affinityGroup.ruleShape.invalid). Morpheus 9.0
# accepted empty groups. The modules refuse (or, for the member modules,
# skip) such a write before it is sent, from this version on; an appliance
# whose version cannot be read is not pre-empted, and the API's own answer
# stands (version_check's fail-open policy).
AFFINITY_RULE_SHAPE_MIN_VERSION = "9.1.0"

# The source of a group that cloud sync discovered (a VMware DRS rule), which
# the cloud rewrites on every sync: read, never written.
SYNC_SOURCE = "sync"

# The affinity type the API gives a group created without one: the domain's
# own default, which the create leaves to the appliance rather than send.
DEFAULT_AFFINITY_TYPE = "KEEP_SEPARATE"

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


def rule_shape_enforced(module: MorpheusModule, feature: str) -> Tuple[bool, Optional[str]]:
    """Whether the appliance refuses a memberless affinity group (Morpheus 9.1), and the version it reports.

    False when the version cannot be read: fail open, and let the API's own
    answer stand.
    """
    version, reported, _reason = version_check.appliance_version(module, feature)

    if version is None:
        return False, reported

    return version_check.version_at_least(version, version_check.parse_minimum_version(AFFINITY_RULE_SHAPE_MIN_VERSION)), reported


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


def field(api: Any, name: str) -> Any:
    """An attribute of an API object: an SDK model, or the plain dict of a raw read (keyed as the API keys it)."""
    if isinstance(api, dict):
        return cast(Dict[str, Any], api).get(name)

    return nullable(getattr(api, name, None))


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


def permissions_from_api(api: Any) -> Optional[Dict[str, Any]]:
    """The API's resourcePermissions ({all, sites}) as the generated model's dict ({all, groups}), canonical."""
    if api is None:
        return None

    return {"all": field(api, "all"), "groups": permission_groups(field(api, "sites"))}


def normalize_permissions(permissions: Any) -> Optional[Dict[str, Any]]:
    """The task's resource_permissions (the generated model, or its dict) in the form the appliance reports them in.

    A sub-option the task leaves out stays None: it is neither compared nor
    sent (an omitted ``groups`` taken for an empty list would clear the
    group's sites).
    """
    if permissions is None:
        return None

    data = permissions if isinstance(permissions, dict) else permissions.to_dict(omit_none=False)
    groups = data.get("groups")

    return {"all": data.get("all"), "groups": None if groups is None else permission_groups(groups)}


def permissions_changed(desired: Any, current: Any) -> bool:
    """Whether the resource permissions the task gives differ from the group's; a sub-option left out is not compared.

    Both are the generated nested model (of either scope), or None.
    """
    if desired is None:
        return False

    for name in ("all", "groups"):
        wanted = getattr(desired, name)

        if wanted is not None and wanted != (None if current is None else getattr(current, name)):
            return True

    return False


def merged_permissions(current: Any, desired: Any) -> Dict[str, Any]:
    """The group's resource permissions with the task's sub-options over them: what an update sends, whole.

    The API takes the block as a whole, and what it does with a sub-option
    left out is not documented, so the sub-options the task does not set
    go back as the group has them.
    """
    merged: Dict[str, Any] = {} if current is None else current.to_dict(omit_none=False)

    for name in ("all", "groups"):
        if getattr(desired, name) is not None:
            merged[name] = desired.to_dict(omit_none=False)[name]

    return merged


def permissions_payload(permissions: Dict[str, Any]) -> Dict[str, Any]:
    """resourcePermissions as the API takes them: {all, sites: [{id, default}]}.

    A plain dict: the create and the update request of each scope declare
    the block separately, in the same shape (TestSDKContract pins it).
    """
    payload: Dict[str, Any] = {}

    if permissions.get("all") is not None:
        payload["all"] = permissions["all"]

    if permissions.get("groups") is not None:
        # Every default is an explicit bool by here (permission_groups
        # canonicalises the task's and the API's alike): the PUT says what
        # the comparison compared, whatever the API makes of a missing flag.
        payload["sites"] = [{"id": group["id"], "default": bool(group.get("default"))} for group in permissions["groups"] if group.get("id") is not None]

    return payload


def reference_id(reference: Any) -> Optional[int]:
    """The id of a nested {id, ...} object the API reports, or None."""
    reference = nullable(reference)

    return None if reference is None else field(reference, "id")


def dict_id(reference: Any) -> Optional[int]:
    """The id of a nested {id, ...} object of a raw JSON read, or None."""
    if not isinstance(reference, dict):
        return None

    value = reference.get("id")

    return value if isinstance(value, int) else None


def named_reference(reference: Any) -> Optional[Dict[str, Any]]:
    """A nested {id, name} object the API reports as a plain dict, or None."""
    reference = nullable(reference)

    return None if reference is None else {"id": field(reference, "id"), "name": field(reference, "name")}


def group_dict(api: Any) -> Dict[str, Any]:
    """An affinity group as the API reports it -- an SDK model of either scope's read or listing, or the raw JSON
    object of one -- as the generated model's dict, less the parent."""

    def value(snake: str, camel: str) -> Any:
        # The SDK's models carry the API's camelCase keys as snake_case attributes.
        return field(api, camel if isinstance(api, dict) else snake)

    owner_id = reference_id(value("owner", "owner"))

    return {
        "id": value("id", "id"),
        "name": value("name", "name"),
        "affinity_type": value("affinity_type", "affinityType"),
        "active": value("active", "active"),
        "visibility": value("visibility", "visibility"),
        "source": value("source", "source"),
        "pool_id": reference_id(value("pool", "pool")),
        "servers": server_ids(value("servers", "servers")),
        "owner": None if owner_id is None else {"id": owner_id},
        "host_group": named_reference(value("host_group", "hostGroup")),
        "vm_group": named_reference(value("vm_group", "vmGroup")),
        "resource_permissions": permissions_from_api(value("resource_permissions", "resourcePermissions")),
    }


@dataclass
class GroupWrite:
    """What a create or an update sends, independently of the scope; each scope turns it into its SDK request.

    ``servers`` is None when the write does not carry the membership (a
    create without members); an update always carries it. ``name`` and
    ``active`` are None when an update does not change them: the API leaves
    alone what a PUT does not carry, and a create always has both.
    ``affinity_type`` and ``pool_id`` are create-only, the pool for a
    cloud's group alone.
    """

    visibility: str
    name: Optional[str] = None
    active: Optional[bool] = None
    servers: Optional[List[int]] = None
    affinity_type: Optional[str] = None
    pool_id: Optional[int] = None
    resource_permissions: Optional[Dict[str, Any]] = None


# What a 403 from the create means: the API gates it on both, at full
# (AffinityGroupsController.save's @HasPermission), and its body does not say.
CREATE_PERMISSIONS = "both Infrastructure: Clusters (infrastructure-cluster) and Infrastructure: Storage (infrastructure-storage) at Full"
# What a 403 from the listing means: index is gated on the clouds permission (admin-zones), read or better.
LIST_PERMISSION = "the Infrastructure: Clouds permission (admin-zones) at Read, which listing affinity groups needs"
# What a 403 from a server's read means: /api/servers/{id} is gated on the hosts permission (admin-servers), read or better.
SERVER_PERMISSION = "the Infrastructure: Hosts permission (admin-servers) at Read, which reading the servers a write carries needs"


# -- one parent's affinity groups ---------------------------------------------------


class AffinityGroups:
    """The reads and writes of one parent's affinity groups, through the SDK.

    Reads come back as the scope's generated model. A group that cannot be
    read on its own is read from the parent's listing (see
    ``find_in_listing``); ``partial_read`` says whether the last read went
    that way, since the listing does not carry the resource permissions.
    The SDK calls are the subclasses' (``api_*``); everything else is
    shared.
    """

    # The scope: its name in messages and the lock's key, the generated
    # option that selects the parent, the generated model and the key the
    # modules return the group under.
    kind = ""
    what = ""
    parent_key = ""
    result_key = ""
    model: Any = None
    write_only_fields: List[str] = []

    def __init__(self, module: MorpheusModule, parent_id: int) -> None:
        self.module = module
        self.parent_id = parent_id
        self.partial_read = False
        # The cluster's hosts and cloud, read once a write needs them (see check_servers).
        self._scope: Optional[Tuple[Set[int], Optional[int]]] = None

    # -- the SDK calls, per scope ---------------------------------------------

    def api_get(self, group_id: int) -> Any:
        """The SDK's group object of GET .../affinity-groups/{id}, or None when the response has none; raises the SDK's errors."""
        raise NotImplementedError

    def api_list(self, exact_name: Optional[str], offset: int) -> Tuple[List[Any], Optional[int]]:
        """One page of GET .../affinity-groups (with ``exact_name``, the API's name filter applied) and the total."""
        raise NotImplementedError

    def api_save(self, write: GroupWrite) -> Tuple[Optional[int], Any]:
        """POST .../affinity-groups; the id the API gave the group (None when the response has none) and the response as JSON.

        The response is what the failure reports when there is no id: each
        scope knows how to make its own JSON-able.
        """
        raise NotImplementedError

    def api_update(self, group_id: int, write: GroupWrite) -> None:
        """PUT .../affinity-groups/{id}."""
        raise NotImplementedError

    def api_delete(self, group_id: int) -> Optional[bool]:
        """DELETE .../affinity-groups/{id}; the body's success flag."""
        raise NotImplementedError

    # -- conversions ----------------------------------------------------------

    def group_from_api(self, api: Any) -> Any:
        """The API's group object (the SDK's model, or the raw read) as the scope's generated model.

        A group reported without its membership list is refused: every
        write sends the membership whole, and a missing list taken for an
        empty one would empty the group on the next rename. The API always
        reports the list, empty or not; one it leaves out is not a group the
        module can manage.
        """
        if not isinstance(field(api, "servers"), list):
            self.module.fail_json(
                msg="reading %s %s: the API reported the affinity group without its membership (servers); nothing was changed"
                % (self.what, field(api, "id"))
            )

        return self.model.from_dict({**group_dict(api), self.parent_key: self.parent_id})

    def group_from_dict(self, data: Dict[str, Any]) -> Any:
        return self.model.from_dict(data)

    def permissions_from_dict(self, data: Dict[str, Any]) -> Any:
        """A resource permissions dict as the scope's generated nested model."""
        return self.model.from_dict({"resource_permissions": data}).resource_permissions

    def result(self, group: Any) -> Dict[str, Any]:
        """The RETURN payload: every attribute the API reports, never the write-only ones."""
        data: Dict[str, Any] = group.to_dict(omit_none=False)

        for name in self.write_only_fields:
            data.pop(name, None)

        return data

    def id_of(self, group: Any, what: str) -> int:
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

        with membership_lock(self.kind, self.parent_id, group_id, directory):
            yield

    # -- reads ----------------------------------------------------------------

    def find_by_id(self, group_id: int) -> Any:
        """The group of an id as the generated model, or None when the parent has no such group."""
        # Describes this read, whatever an earlier one had to fall back to.
        self.partial_read = False

        try:
            api = self.api_get(group_id)
        except Exception as err:  # noqa: BLE001 - a 404 is absence, a 500 the listing fallback; the rest is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            if self.module.sdk_status_is(err, 500):
                return self.find_in_listing(group_id, err)

            with self.module.api_call("reading %s %s" % (self.what, group_id)):
                raise

        if api is None:
            self.module.fail_json(msg="reading %s %s: the API returned no affinity group object" % (self.what, group_id))

        return self.group_from_api(api)

    def get(self, group_id: int) -> Any:
        """The group of an id that is known to exist."""
        group = self.find_by_id(group_id)

        if group is None:
            self.module.fail_json(msg="reading %s %s: the %s no longer has it" % (self.what, group_id, self.kind))

        return group

    def find_in_listing(self, group_id: int, err: Exception) -> Any:
        """The group of an id read from the parent's listing, the fallback for a group whose own endpoint fails.

        On Morpheus 9.0.x a group that has been sent tenant permissions
        answers its single-item GET with 500 from then on, although its
        record is undamaged and the listing still renders it (MORPH-15806,
        fixed in 9.1.2). The listing lacks only the resource permissions, so
        a read from it is marked partial and reports none. Any other 500 of
        the endpoint takes the same route, so the warning carries what the
        appliance answered (``err``) for the reader to tell the two apart.
        """
        for entry in self.list(exact_name=None):
            if field(entry, "id") == group_id:
                self.partial_read = True
                self.module.warn(
                    "%s %s cannot be read on its own: %s. That is how a group that was given tenant permissions answers on "
                    "Morpheus 9.0.x (MORPH-15806, fixed in 9.1.2); it was read from the %s's listing, which does not carry its "
                    "resource permissions"
                    % (self.what, group_id, self.module.describe_api_error(err), self.kind)
                )
                group = self.group_from_api(entry)
                group.resource_permissions = None

                return group

        return None

    def find_by_name(self, name: str) -> Any:
        """The one group of a name, or None; several of that name fail the module, naming their ids."""
        # The API's name filter is by database collation, which is
        # case-insensitive; names are not unique, so several may match.
        wanted = name.casefold()
        matches = [entry for entry in self.list(exact_name=name) if (field(entry, "name") or "").casefold() == wanted]

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(
                msg="looking up %s %r: %d affinity groups of %s %s match; use id to select one" % (self.what, name, len(matches), self.kind, self.parent_id),
                ids=[field(entry, "id") for entry in matches],
            )

        match_id = field(matches[0], "id")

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

    def list(self, exact_name: Optional[str]) -> List[Any]:
        """Every affinity group of the parent (with ``exact_name``, those the API's name filter keeps)."""
        what = "listing the affinity groups of %s %s" % (self.kind, self.parent_id)
        groups: List[Any] = []
        offset = 0

        while True:
            with self.module.api_call(what, explain=self.forbidden(LIST_PERMISSION)):
                page, total = self.api_list(exact_name, offset)

            groups.extend(page)
            offset += len(page)

            if not page or total is None or offset >= total:
                return groups

    # -- the servers a write carries ------------------------------------------

    def api_scope(self) -> Tuple[Set[int], Optional[int]]:
        """The ids of the parent's hosts (none when the scope has no hosts to hold a server to) and of its cloud."""
        raise NotImplementedError

    def scope(self) -> Tuple[Set[int], Optional[int]]:
        """``api_scope``, read once per run, the first time a write needs it."""
        if self._scope is None:
            with self.module.api_call("reading %s %s" % (self.kind, self.parent_id)):
                self._scope = self.api_scope()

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

        Nor does Morpheus check that a server belongs to the parent: a
        foreign one joins silently, and a KEEP_TOGETHER rule then pins
        placement to a host outside the cluster. A server that reports a
        host not among the parent's (``api_scope``), or a cloud not the
        parent's, is refused; one that reports neither is let through, so a
        cluster type that reports neither is never blocked.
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

            hosts, parent_zone_id = self.scope()

            if (host_id is not None and hosts and host_id not in hosts) or (zone_id is not None and parent_zone_id is not None and zone_id != parent_zone_id):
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
                msg="%s: server(s) %s are not on %s %s. Morpheus does not check that, and a KEEP_TOGETHER rule would pin placement "
                "to a host outside the cluster; nothing was sent" % (what, ", ".join(elsewhere), self.kind, self.parent_id)
            )

    # -- writes ---------------------------------------------------------------

    def save(self, what: str, write: GroupWrite) -> Tuple[int, Optional[Exception]]:
        """Create a group; the id the API gave it, or of the group of that name it made before answering 500 (the 500 beside it).

        On Morpheus 9.0.x a group with a permission row applies a write and
        then fails to render the response (MORPH-15806, the failure of its
        own GET from then on), so a 500 may be a group that was made. It is
        looked for by name -- the create only runs when the name matched
        nothing -- rather than left behind with no id in the result; not
        there, the 500 is reported like any other failure.
        """
        try:
            created_id, response = self.api_save(write)
        except Exception as err:  # noqa: BLE001 - a 500 may be a group that was made; the rest is re-raised through api_call
            namesakes = self.list(exact_name=write.name) if self.module.sdk_status_is(err, 500) else []
            # Exactly one namesake is the group this create made (the create
            # runs only when the name matched nothing); several cannot be
            # told apart, and the 500 is reported with that caveat.
            namesake_id = field(namesakes[0], "id") if len(namesakes) == 1 else None
            created = self.find_by_id(namesake_id) if namesake_id is not None else None

            if created is None:
                with self.module.api_call(
                    what,
                    explain=lambda failure: (
                        "A group of that name may have been created (%d are listed now); check the %s" % (len(namesakes), self.kind)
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

        if created_id is None:
            self.module.fail_json(msg="%s: the API returned no affinity group id" % what, response=response)

        return created_id, None

    def update(self, what: str, group_id: int, write: GroupWrite) -> Optional[Exception]:
        """PUT the group; the 500 Morpheus answered with, if it did, for the read-back to decide on (None on success).

        A group with a permission row applies a write and then fails to
        render the response on Morpheus 9.0.x (MORPH-15806), so a 500 says
        nothing about the write: the caller reads the group back, and
        ``verify`` says whether it took. Every other failure is the task's.
        """
        try:
            self.api_update(group_id, write)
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
            success = self.api_delete(group_id)

        return success is not False


class ClusterAffinityGroups(AffinityGroups):
    """A cluster's affinity groups: /api/clusters/{clusterId}/affinity-groups."""

    kind = "cluster"
    what = "cluster affinity group"
    parent_key = "cluster_id"
    result_key = "cluster_affinity_group"
    model = cluster_affinity_group_gen.ClusterAffinityGroupModel
    write_only_fields = cluster_affinity_group_gen.WRITE_ONLY_FIELDS

    @property
    def api(self) -> Clusters:
        return self.module.sdk.clusters

    def api_get(self, group_id: int) -> Optional[sdk_models.GetClusterAffinityGroupAffinityGroup]:
        return self.api.get_cluster_affinity_group(cluster_id=self.parent_id, id=group_id).affinity_group

    def api_list(self, exact_name: Optional[str], offset: int) -> Tuple[List[sdk_models.ListClusterAffinityGroupsAffinityGroup], Optional[int]]:
        response = self.api.list_cluster_affinity_groups(cluster_id=self.parent_id, name=exact_name, max=LIST_PAGE, offset=offset)

        return response.affinity_groups or [], nullable(response.meta.total) if response.meta is not None else None

    def api_scope(self) -> Tuple[Set[int], Optional[int]]:
        cluster = self.api.get_cluster(cluster_id=self.parent_id).cluster
        hosts = {host.id for host in (cluster.servers if cluster is not None else None) or [] if host.id is not None}

        return hosts, reference_id(cluster.zone) if cluster is not None else None

    def api_save(self, write: GroupWrite) -> Tuple[Optional[int], Any]:
        payload: sdk_models.SaveClusterAffinityGroupAffinityGroupRequestTypedDict = {
            "name": write.name or "",
            "active": write.active is not False,
            "visibility": cast("sdk_models.SaveClusterAffinityGroupVisibility", write.visibility),
        }

        # Left out when the task does not set it: the API then makes a
        # DEFAULT_AFFINITY_TYPE group. The choices the generated schema
        # enforces are the SDK's literals.
        if write.affinity_type is not None:
            payload["affinity_type"] = cast("sdk_models.SaveClusterAffinityGroupAffinityTypeRequest", write.affinity_type)

        if write.servers is not None:
            payload["servers"] = write.servers

        if write.resource_permissions is not None:
            payload["resource_permissions"] = cast(
                "sdk_models.SaveClusterAffinityGroupResourcePermissionsRequestTypedDict", permissions_payload(write.resource_permissions)
            )

        response = self.api.save_cluster_affinity_group(cluster_id=self.parent_id, affinity_group=payload)

        return (response.affinity_group.id if response.affinity_group is not None else None), response.model_dump(mode="json")

    def api_update(self, group_id: int, write: GroupWrite) -> None:
        payload: sdk_models.UpdateClusterAffinityGroupAffinityGroupRequestTypedDict = {
            "visibility": cast("sdk_models.UpdateClusterAffinityGroupVisibility", write.visibility),
            "servers": write.servers or [],
        }

        if write.name is not None:
            payload["name"] = write.name

        if write.active is not None:
            payload["active"] = write.active

        if write.resource_permissions is not None:
            payload["resource_permissions"] = cast(
                "sdk_models.UpdateClusterAffinityGroupResourcePermissionsRequestTypedDict", permissions_payload(write.resource_permissions)
            )

        self.api.update_cluster_affinity_group(cluster_id=self.parent_id, id=group_id, affinity_group=payload)

    def api_delete(self, group_id: int) -> Optional[bool]:
        return self.api.delete_cluster_affinity_group(cluster_id=self.parent_id, id=group_id).success


class CloudAffinityGroups(AffinityGroups):
    """A cloud's affinity groups: /api/zones/{zoneId}/affinity-groups.

    Morpheus enables them on the vmware, vmwareCloudAws and macstadium cloud
    types, where a group is a DRS rule; a cloud's group needs a resource
    pool (of type Cluster) at create, which the API force-assigns for a
    cluster's.

    Read and written as raw JSON (MorpheusModule.request_json) rather than
    through the SDK's models: the cloud specification leaves the resource
    permission sites without properties, so the generated site models are
    empty on both sides -- a write would send ``sites: [{}]`` and a read
    report no group ids (TestSDKContract pins it). The cluster scope's
    models carry them and stay typed.
    """

    kind = "cloud"
    what = "cloud affinity group"
    parent_key = "cloud_id"
    result_key = "cloud_affinity_group"
    model = cloud_affinity_group_gen.CloudAffinityGroupModel
    write_only_fields = cloud_affinity_group_gen.WRITE_ONLY_FIELDS

    @property
    def path(self) -> str:
        return "/api/zones/%d/affinity-groups" % self.parent_id

    @staticmethod
    def body(write: GroupWrite, create: bool) -> Dict[str, Any]:
        """The request body, keyed as the API keys it; the name and active flag only when the write carries them."""
        group: Dict[str, Any] = {"visibility": write.visibility}

        if write.name is not None:
            group["name"] = write.name

        if write.active is not None:
            group["active"] = write.active

        if create:
            # Left out when the task does not set it: the API then makes a
            # DEFAULT_AFFINITY_TYPE group.
            if write.affinity_type is not None:
                group["affinityType"] = write.affinity_type

            # The API takes a missing active as false on create, against its
            # own default of true.
            group["active"] = write.active is not False

            if write.pool_id is not None:
                group["pool"] = {"id": write.pool_id}

            if write.servers is not None:
                group["servers"] = write.servers
        else:
            group["servers"] = write.servers or []

        if write.resource_permissions is not None:
            group["resourcePermissions"] = permissions_payload(write.resource_permissions)

        return {"affinityGroup": group}

    def api_scope(self) -> Tuple[Set[int], Optional[int]]:
        # A cloud has no hosts to hold a server to; its own id is the cloud a
        # server must report. The group's pool is not held to either: a
        # virtual machine's resourcePoolId may be a child pool under the
        # cluster the pool names, so equality would refuse real members.
        return set(), self.parent_id

    def api_get(self, group_id: int) -> Optional[Dict[str, Any]]:
        response = self.module.request_json("GET", "%s/%d" % (self.path, group_id))

        return response.get("affinityGroup") if isinstance(response, dict) else None

    def api_list(self, exact_name: Optional[str], offset: int) -> Tuple[List[Dict[str, Any]], Optional[int]]:
        query: Dict[str, Any] = {"max": LIST_PAGE, "offset": offset}

        if exact_name is not None:
            query["name"] = exact_name

        response = self.module.request_json("GET", self.path, query=query)

        # A response that is not a listing is a failure, not an empty cloud:
        # taken for one, a lookup by name would create a second group, or
        # leave one it should have deleted (the SDK's models reject such a
        # response for the cluster scope). The same for an entry that is not
        # a group object with an id.
        if not isinstance(response, dict) or not isinstance(response.get("affinityGroups"), list):
            self.module.fail_json(msg="listing the affinity groups of cloud %s: the API returned no affinity group listing" % self.parent_id)

        page = cast(List[Any], response["affinityGroups"])

        if any(not isinstance(entry, dict) or entry.get("id") is None for entry in page):
            self.module.fail_json(msg="listing the affinity groups of cloud %s: the API returned an affinity group without an id" % self.parent_id)

        meta = cast(Dict[str, Any], response.get("meta") or {})

        return cast(List[Dict[str, Any]], page), meta.get("total")

    def api_save(self, write: GroupWrite) -> Tuple[Optional[int], Any]:
        response = self.module.request_json("POST", self.path, body=self.body(write, create=True))
        group = response.get("affinityGroup") if isinstance(response, dict) else None

        return (group.get("id") if isinstance(group, dict) else None), response

    def api_update(self, group_id: int, write: GroupWrite) -> None:
        self.module.request_json("PUT", "%s/%d" % (self.path, group_id), body=self.body(write, create=False))

    def api_delete(self, group_id: int) -> Optional[bool]:
        response = self.module.request_json("DELETE", "%s/%d" % (self.path, group_id))

        return response.get("success") if isinstance(response, dict) else None


# -- the group ------------------------------------------------------------------------


def describe_refusals(refusals: List[Tuple[str, Any, Any]]) -> str:
    return ", ".join("%s is %r, not %r" % (name, have, want) for name, have, want in refusals)


class AffinityGroupManager:
    """One affinity group in the state the task asks for: the policy the group modules share.

    A module subclasses it with the scope (``groups``) and its
    classification of the generated options -- which of them are compared
    and sent, which are set when the group is created and refused when they
    differ, and which must be given to create one -- so that a regenerated
    schema with a new attribute is decided on in the module, where the
    unit tests hold the classification to the schema.
    """

    # Names the feature in the appliance version check.
    feature = "affinity groups"

    # Compared with what the appliance reports and sent with the PUT.
    updatable_fields: List[str] = ["name", "active", "visibility", "resource_permissions"]

    # Set when the group is created. Morpheus ignores a change on update,
    # and the module does not delete and recreate the group: a differing
    # value is refused, nothing sent.
    create_time_fields: List[str] = ["affinity_type"]

    # Needed to create a group beyond the schema's CREATE_REQUIRED. The
    # affinity type is not among them: an omitted affinityType leaves the
    # appliance's own default, KEEP_SEPARATE (AffinityGroup.affinityType's
    # initialiser; AffinityGroupService.createAffinityGroup only sets the
    # field when the payload carries one), as the Terraform resource relies
    # on. The create sends none, and the prediction shows the default.
    create_also_required: List[str] = []

    def __init__(self, module: MorpheusModule, groups: AffinityGroups) -> None:
        self.module = module
        self.params = module.params
        self.groups = groups
        self.desired = groups.group_from_dict({**module.params, "resource_permissions": normalize_permissions(module.params.get("resource_permissions"))})
        self.wanted_servers: Optional[List[int]] = None if module.params.get("server_ids") is None else sorted(set(module.params["server_ids"]))
        # servers: the group's exact membership, owned by the task (exclusive
        # with server_ids, which only adds; MorpheusModule enforces that).
        self.exact_servers: Optional[List[int]] = None if module.params.get("servers") is None else sorted(set(module.params["servers"]))

        if self.params.get("name") is not None and not self.params["name"].strip():
            # The API answers a blank name with a 403 that says nothing about
            # the name (MORPH-16730), and a blank selector matches nothing.
            module.fail_json(msg="name must not be empty")

    @property
    def what(self) -> str:
        return self.groups.what

    def is_set(self, name: str) -> bool:
        """True when the playbook supplied the argument (an empty list counts as supplied)."""
        return self.params.get(name) is not None

    def result(self, group: Any) -> Dict[str, Any]:
        return self.groups.result(group)

    # -- reads ----------------------------------------------------------------

    def find(self) -> Any:
        """The targeted group as the generated model, or None."""
        if self.params.get("id") is not None:
            return self.groups.find_by_id(self.params["id"])

        return self.groups.find_by_name(self.params["name"])

    # -- comparison -----------------------------------------------------------

    def refusals(self, current: Any) -> List[Tuple[str, Any, Any]]:
        """The create-time attributes the task sets to something other than what the group has."""
        return [
            (name, getattr(current, name), getattr(self.desired, name))
            for name in self.create_time_fields
            if self.is_set(name) and getattr(self.desired, name) != getattr(current, name)
        ]

    @property
    def task_servers(self) -> Optional[List[int]]:
        """The servers the task names, by either option; None when it names none."""
        return self.exact_servers if self.exact_servers is not None else self.wanted_servers

    def refuse_memberless(self, what: str, consequence: str) -> None:
        """Refuse a write that would leave the group without servers on an appliance that refuses one (Morpheus 9.1).

        Mirrors the API's rule-shape check before anything is sent, so the
        task fails with a message that says why rather than with the API's
        400 -- in check mode too. Fails open on an unknown version.
        """
        enforced, reported = rule_shape_enforced(self.module, self.feature)

        if enforced:
            self.module.fail_json(
                msg="%s: Morpheus %s refuses an affinity group with no servers (an affinity rule needs either a servers list or a VM "
                "group and a host group), so a group on this version needs at least one server; %s. Nothing was sent"
                % (what, reported, consequence),
                appliance_version=reported,
            )

    def missing_servers(self, current: Any) -> List[int]:
        """The servers the task lists that the group does not hold."""
        if self.wanted_servers is None:
            return []

        held = set(current.servers or [])

        return [server_id for server_id in self.wanted_servers if server_id not in held]

    def changes(self, current: Any, permissions: bool = True) -> Dict[str, Any]:
        """Attributes the playbook sets to a value different from the appliance, the membership included.

        ``permissions`` False leaves the resource permissions out of it: a
        read-back from the listing cannot check them.
        """
        changed: Dict[str, Any] = {}

        for name in self.updatable_fields:
            if not self.is_set(name):
                continue

            if name == "resource_permissions":
                wanted = self.desired.resource_permissions

                if wanted is None or not permissions:
                    continue

                if self.groups.partial_read:
                    # Unreadable (see AffinityGroups.find_in_listing):
                    # nothing to merge the task's sub-options with, so sent
                    # as given -- whole, or not at all, since what the API
                    # makes of a sub-option left out is undocumented.
                    if wanted.all is None or wanted.groups is None:
                        self.module.fail_json(
                            msg="updating %s %r: its resource permissions could not be read, so the task's cannot be merged with them, "
                            "and all without groups (or groups without all) would leave a sub-option to the API; give both, or leave "
                            "resource_permissions out. Nothing was changed" % (self.what, current.name),
                            **{self.groups.result_key: self.result(current)},
                        )

                    changed[name] = wanted
                elif permissions_changed(wanted, current.resource_permissions):
                    # Sent whole, the sub-options the task leaves out as the
                    # group has them (see merged_permissions).
                    changed[name] = self.groups.permissions_from_dict(merged_permissions(current.resource_permissions, wanted))

                continue

            if getattr(self.desired, name) != getattr(current, name):
                changed[name] = getattr(self.desired, name)

        if self.exact_servers is not None:
            # The whole membership, compared as a set: the PUT carries exactly
            # the task's list, evicting any server it does not name.
            if self.exact_servers != sorted(set(current.servers or [])):
                changed["servers"] = list(self.exact_servers)

            return changed

        missing = self.missing_servers(current)

        if missing:
            changed["servers"] = merged_members(current.servers or [], missing)

        return changed

    def refuse_unwritable(self, current: Any, consequence: str) -> None:
        """Refuse a group the module reads but never writes: a sync-discovered one, a combined VM-to-Host rule.

        Checked on the first read, so a task that would change such a group
        fails before the lock, and again on the read under the lock, since
        a combined rule's two groups are writable and a write landing in
        between would otherwise be followed by this one's server list.
        """
        self.refuse_sync(current, consequence)
        self.refuse_combined_rule(current, consequence)

    def refuse_combined_rule(self, current: Any, consequence: str) -> None:
        """A combined VM-to-Host rule (Morpheus 9.1) is read, never written: refuse, naming the group.

        Its membership is a VM group paired with a host group, not a server
        list, and the API takes the two shapes as exclusive; every PUT here
        carries the list and neither group, so a write would at best be
        refused and at worst clear the rule. Unverifiable below 9.1, where
        neither field is reported.
        """
        if current.host_group is not None or current.vm_group is not None:
            self.module.fail_json(
                msg="%s %r (id %s) is a combined VM-to-Host rule (host_group and vm_group), whose membership is the two groups' and "
                "not a server list; the module does not write such a rule, and %s" % (self.what, current.name, current.id, consequence),
                **{self.groups.result_key: self.result(current)},
            )

    def refuse_sync(self, current: Any, consequence: str) -> None:
        """A group that cloud sync discovered is the cloud's to change: refuse, naming the group."""
        if current.source == SYNC_SOURCE:
            self.module.fail_json(
                msg="%s %r (id %s) was discovered by cloud sync and is managed by the cloud; %s" % (self.what, current.name, current.id, consequence),
                **{self.groups.result_key: self.result(current)},
            )

    # -- the writes -----------------------------------------------------------

    def create_write(self) -> GroupWrite:
        d = self.desired

        return GroupWrite(
            name=d.name,
            affinity_type=d.affinity_type,
            # Always sent: the API treats a missing value as false and would
            # create the group inactive, against its own default of true.
            active=True if d.active is None else d.active,
            visibility=d.visibility,
            servers=self.task_servers,
            pool_id=getattr(d, "pool_id", None) if "pool_id" in self.create_time_fields else None,
            resource_permissions=None if d.resource_permissions is None else d.resource_permissions.to_dict(omit_none=False),
        )

    def update_write(self, current: Any, changes: Dict[str, Any]) -> GroupWrite:
        """The PUT: what changes, the visibility, and the whole membership.

        The API replaces the membership with the list it is given and has no
        encoding for "leave it alone" (a missing list and an empty list both
        empty the group), so every PUT carries the membership as it is right
        now -- read under the group's lock -- plus the servers the task adds.
        The visibility always goes, as the group has it, since the cluster
        scope's SDK update model would fill in private; the name and the
        active flag go only when the task changes them, since the API leaves
        alone what a PUT does not carry and echoing them would revert a
        change another writer landed since the read.
        """
        visibility = changes.get("visibility", current.visibility)

        if visibility is None:
            self.module.fail_json(msg="updating %s %r: the API returned an affinity group without a visibility" % (self.what, current.name))

        permissions = changes.get("resource_permissions")

        return GroupWrite(
            visibility=visibility,
            name=changes.get("name"),
            active=changes.get("active"),
            servers=changes.get("servers", current.servers or []),
            resource_permissions=None if permissions is None else permissions.to_dict(omit_none=False),
        )

    def check_create(self, what: str) -> None:
        """Fail before a create whose create-time arguments the scope can see are wrong; nothing to see for a cluster's."""

    def create(self) -> Dict[str, Any]:
        what = "creating %s %r" % (self.what, self.desired.name)
        self.module.validate_create(self.desired.to_dict(), what)

        missing = [name for name in self.create_also_required if getattr(self.desired, name) is None]

        if missing:
            self.module.fail_json(msg="%s: %s %s required to create it" % (what, ", ".join(missing), "is" if len(missing) == 1 else "are"))

        self.module.apply_create_defaults(self.desired)

        after = self.groups.group_from_dict(self.desired.to_dict())
        after.active = True if after.active is None else after.active
        after.affinity_type = DEFAULT_AFFINITY_TYPE if after.affinity_type is None else after.affinity_type
        after.servers = self.task_servers or []
        diff = {"before": None, "after": self.result(after)}

        # Before the check-mode return: a memberless group the appliance
        # would refuse, a server the API would not load, or a create-time
        # argument the scope can see is wrong, is a failure the prediction
        # should show too.
        if not self.task_servers:
            self.refuse_memberless(what, "give servers (or server_ids) at least one compute server, or create the group after the servers it will hold")

        if self.task_servers:
            self.groups.check_servers(what, self.task_servers)

        self.check_create(what)

        if self.module.check_mode:
            return {"changed": True, self.groups.result_key: self.result(after), "diff": diff}

        created_id, inconclusive = self.groups.save(what, self.create_write())
        created = self.groups.get(created_id)
        # The create-time attributes too: this is the one write that sets
        # them, and a later run could only refuse to. A group whose own read
        # answers 500 is read from the listing, which cannot show whether the
        # permissions it was created with took.
        undone = sorted(self.undone(created) + [refusal[0] for refusal in self.refusals(created)])
        unverifiable = ["resource_permissions"] if self.desired.resource_permissions is not None and self.groups.partial_read else []
        self.verify(what, created, undone=undone, inconclusive=inconclusive, unverifiable=unverifiable)

        return {"changed": True, self.groups.result_key: self.result(created), "diff": {"before": None, "after": self.result(created)}}

    def update(self, current: Any) -> Tuple[Any, Any, bool]:
        """Apply the task to the group as it is under the lock; the group then and afterwards, and whether anything was sent.

        What to send is decided from the group as it is now, not as it was
        when the task looked. Another writer may have added a server since,
        and echoing the earlier list would evict it; or changed an attribute
        the task sets, which the first comparison found already right and
        the payload would otherwise take from this read and write back as
        if the task had asked for it. Nothing left to change -- the other
        writer did it all -- is nothing to send.
        """
        what = "updating %s %r" % (self.what, current.name)
        group_id = self.groups.id_of(current, what)
        sent: List[int] = []
        inconclusive: Optional[Exception] = None

        with self.groups.locked(group_id):
            latest = self.groups.get(group_id)
            self.refuse_unwritable(latest, "it was not changed")
            changes = self.changes(latest)

            if changes:
                write = self.update_write(latest, changes)
                sent = write.servers or []
                # Every one the PUT carries, the group's own members included:
                # one the API would not load empties the group.
                self.groups.check_servers(what, sent)
                inconclusive = self.groups.update(what, group_id, write)

            updated = self.groups.get(group_id)

        # The listing does not carry the resource permissions: a read-back
        # from it cannot say whether the ones the PUT carried took.
        unverifiable = ["resource_permissions"] if "resource_permissions" in changes and self.groups.partial_read else []
        self.verify(what, updated, sent, self.undone(updated), inconclusive, unverifiable, before=latest)

        return latest, updated, bool(changes)

    def undone(self, group: Any) -> List[str]:
        """The attributes the task sets that the group, read back after the write, does not have.

        The comparison that decides an update, made against the read-back
        of a create or an update. The membership is ``verify``'s, with the
        list the write carried; the resource permissions are left out when
        the read-back came from the listing, which does not carry them.
        """
        undone = self.changes(group, permissions=not self.groups.partial_read)
        undone.pop("servers", None)

        return sorted(undone)

    def verify(
        self,
        what: str,
        group: Any,
        sent: Iterable[int] = (),
        undone: Iterable[str] = (),
        inconclusive: Optional[Exception] = None,
        unverifiable: Iterable[str] = (),
        before: Any = None,
    ) -> None:
        """Fail when the group, read back after a write, does not have what the write gave it.

        The write being accepted is not proof it took: Morpheus empties a
        group's whole membership when the list carries a server it cannot
        load -- the read before the write catches the ids it can, not the
        full access the write needs -- and the API replaces the record with
        the request, so a writer that read before this write and wrote after
        it has silently undone it; and a group reported made must be the one
        the task described. ``undone`` names the attributes the task sets
        that the read-back does not have. The membership is held to the
        servers the task listed and to every one the write carried
        (``sent``): a carried member the group does not hold afterwards was
        lost the same way, whatever the task set out to change. A write
        Morpheus answered 500 (``inconclusive``) is judged here alone: taken
        when the read-back has it, the 500 reported when it does not -- except
        for what the read-back could not see (``unverifiable``: the resource
        permissions, when it came from the listing), which is then neither
        confirmed nor denied, and said so. Such a failure reports a change
        when the read-back differs from the group as read under the lock
        (``before``), or when there was no group before (a create): a write
        that took in part, or emptied the membership, or made the group,
        changed it all the same.
        """
        held = set(group.servers or [])
        missing = sorted(set(self.task_servers or []).union(sent).difference(held))
        # servers is the whole membership: one the group holds beyond it was
        # not evicted (or came back) and the group is not as the task sets.
        extra = [] if self.exact_servers is None else sorted(held.difference(self.exact_servers))
        undone = list(undone)
        unverifiable = list(unverifiable)

        if not undone and not missing and not extra:
            if inconclusive is not None and unverifiable:
                self.module.warn(
                    "%s: Morpheus answered %s, and whether the %s the write carried took cannot be read back: the group is read from "
                    "the listing, which does not carry them" % (what, self.module.describe_api_error(inconclusive), ", ".join(unverifiable))
                )

            return

        problems = []

        if undone:
            problems.append("its %s %s not as the task sets" % (", ".join(undone), "is" if len(undone) == 1 else "are"))

        if missing:
            problems.append("it does not hold server(s) %s" % ", ".join(str(server_id) for server_id in missing))

        if extra:
            problems.append("it holds server(s) %s, which servers does not list" % ", ".join(str(server_id) for server_id in extra))

        if inconclusive is not None:
            changed = before is None or self.result(group) != self.result(before)
            self.module.fail_json(
                msg="%s: Morpheus answered %s and afterwards %s: the write did not %stake"
                % (what, self.module.describe_api_error(inconclusive), " and ".join(problems), "all " if changed else ""),
                changed=changed,
                **{self.groups.result_key: self.result(group)},
            )

        self.module.fail_json(
            msg="%s: Morpheus accepted the request but afterwards %s. The likelier cause is a server in the list that Morpheus could "
            "not load - one that does not exist, or that this user cannot fully access - for which it drops the whole membership and "
            "answers success; otherwise a write from another process managing the group at the same time, which replaces it as a "
            "whole. Check the group and its servers, and do not manage one group from several places at once"
            % (what, " and ".join(problems)),
            changed=True,
            **{self.groups.result_key: self.result(group)},
        )

    # -- the states -----------------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        version_check.require(self.module, self.feature, AFFINITY_GROUP_MIN_VERSION)
        current = self.find()

        if current is None:
            if self.params.get("id") is not None:
                self.module.fail_json(
                    msg="%s %s not found in %s %s; omit id to create a new affinity group"
                    % (self.what, self.params["id"], self.groups.kind, self.groups.parent_id)
                )

            return self.create()

        refusals = self.refusals(current)

        if refusals:
            self.module.fail_json(
                msg="%s %r: %s. Morpheus sets these only when it creates an affinity group; the module does not delete and recreate it"
                % (self.what, current.name, describe_refusals(refusals)),
                **{self.groups.result_key: self.result(current)},
            )

        changes = self.changes(current)

        if not changes:
            return {"changed": False, self.groups.result_key: self.result(current)}

        self.refuse_unwritable(current, "it was not changed")

        if changes.get("servers") == []:
            self.refuse_memberless(
                "updating %s %r" % (self.what, current.name),
                "servers: [] would empty it. Keep at least one server, or remove the group",
            )

        # The prediction: the scalar changes over the current state, then the
        # nested ones, which the generated model builds from dicts only.
        scalars = {name: value for name, value in changes.items() if name in ("name", "active", "visibility")}
        after = self.groups.group_from_dict({**current.to_dict(omit_none=False), **scalars})
        after.servers = changes.get("servers", current.servers)
        after.resource_permissions = changes.get("resource_permissions", current.resource_permissions)
        diff = {"before": self.result(current), "after": self.result(after)}

        if self.module.check_mode:
            # The prediction is held to the task's own ids at least; the list
            # the PUT would carry is only known under the lock.
            if "servers" in changes:
                self.groups.check_servers("updating %s %r" % (self.what, current.name), self.task_servers or [])

            return {"changed": True, self.groups.result_key: self.result(after), "diff": diff}

        latest, updated, written = self.update(current)

        if not written:
            # Another writer got there first: nothing was sent, and the change
            # predicted from the first read did not happen.
            return {"changed": False, self.groups.result_key: self.result(updated)}

        # The diff is of the write: the group the PUT replaced, read under the
        # lock, and the one it left. What another writer changed between the
        # task's first read and the lock is on both sides of it, not claimed
        # as this task's doing; the prediction above is check mode's.
        return {"changed": True, self.groups.result_key: self.result(updated), "diff": {"before": self.result(latest), "after": self.result(updated)}}

    def ensure_absent(self) -> Dict[str, Any]:
        version_check.require(self.module, self.feature, AFFINITY_GROUP_MIN_VERSION)
        current = self.find()

        if current is None:
            return {"changed": False, self.groups.result_key: None}

        refusals = self.refusals(current)

        if refusals:
            self.module.fail_json(
                msg="%s %r does not match the task (%s); it was not deleted" % (self.what, current.name, describe_refusals(refusals)),
                **{self.groups.result_key: self.result(current)},
            )

        self.refuse_sync(current, "it was not deleted")

        diff = {"before": self.result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, self.groups.result_key: self.result(current), "diff": diff}

        what = "deleting %s %r" % (self.what, current.name)

        if not self.groups.delete(what, self.groups.id_of(current, what)):
            self.module.fail_json(
                msg="%s: Morpheus accepted the request but refused the delete (success: false); the group was not deleted" % what,
                **{self.groups.result_key: self.result(current)},
            )

        return {"changed": True, self.groups.result_key: self.result(current), "diff": diff}

    def run(self) -> Dict[str, Any]:
        if self.params["state"] == "absent":
            return self.ensure_absent()

        return self.ensure_present()


# -- the members ------------------------------------------------------------------------


class AffinityGroupMemberManager:
    """The membership of named servers in one affinity group: the policy the member modules share."""

    feature = "affinity groups"

    def __init__(self, module: MorpheusModule, groups: AffinityGroups) -> None:
        self.module = module
        self.params = module.params
        self.groups = groups
        self.server_ids: List[int] = sorted(set(module.params["server_ids"]))
        self.present: bool = module.params["state"] != "absent"
        # Whether the appliance refuses an empty group, read once when a
        # removal would empty one (see refuse_emptying).
        self._rule_shape: Optional[Tuple[bool, Optional[str]]] = None

        if not self.server_ids:
            module.fail_json(msg="server_ids must list at least one server")

        name = self.params.get("affinity_group_name")

        if name is not None and not name.strip():
            module.fail_json(msg="affinity_group_name must not be empty")

    @property
    def group_label(self) -> str:
        """The group as the task names it, for messages."""
        if self.params.get("affinity_group_id") is not None:
            return "affinity group %s" % self.params["affinity_group_id"]

        return "affinity group %r" % self.params["affinity_group_name"]

    def result(self, group: Any) -> Dict[str, Any]:
        return self.groups.result(group)

    # -- reads ----------------------------------------------------------------

    def find(self) -> Any:
        """The group as the generated model, or None."""
        if self.params.get("affinity_group_id") is not None:
            return self.groups.find_by_id(self.params["affinity_group_id"])

        return self.groups.find_by_name(self.params["affinity_group_name"])

    # -- comparison -----------------------------------------------------------

    def membership_after(self, current: Any) -> Optional[List[int]]:
        """The membership the group must have for the task, or None when it has it already."""
        held = set(current.servers or [])

        if self.present:
            missing = [server_id for server_id in self.server_ids if server_id not in held]

            return merged_members(held, missing) if missing else None

        extra = [server_id for server_id in self.server_ids if server_id in held]

        return without_members(held, extra) if extra else None

    def refuse_emptying(self, group: Any, servers: Optional[List[int]]) -> None:
        """Fail a removal that would leave the group with no servers on Morpheus 9.1 or later, before anything is sent.

        Morpheus 9.1 refuses an affinity group with no servers (HTTP 400,
        affinityGroup.ruleShape.invalid), so a group's last members cannot be
        taken out while the group stands. The task fails -- in check mode too
        -- rather than report a removal that did not happen: a later task
        must be able to rely on state=absent. (The Terraform member resource
        warns and leaves the server instead, so that a destroy of the group
        and its members together still works; a playbook orders its own
        tasks, and removing the group takes the membership with it.) Below
        9.1, or when the version cannot be read (fail open), the write goes
        out and the API answers.
        """
        if self.present or servers is None or servers or not group.servers:
            return

        if self._rule_shape is None:
            self._rule_shape = rule_shape_enforced(self.module, self.feature)

        enforced, reported = self._rule_shape

        if not enforced:
            return

        kept = sorted(group.servers)
        self.module.fail_json(
            msg="removing the members of %s %r (id %s): Morpheus %s refuses to leave an affinity group with no servers, and %s %s %s "
            "the group's only %s; nothing was sent. Add another member first, or remove the group, which takes its membership with it"
            % (
                self.groups.what,
                group.name,
                group.id,
                reported,
                "server" if len(kept) == 1 else "servers",
                ", ".join(str(server_id) for server_id in kept),
                "is" if len(kept) == 1 else "are",
                "member" if len(kept) == 1 else "members",
            ),
            appliance_version=reported,
            **{self.groups.result_key: self.result(group)},
        )

    # -- the write ------------------------------------------------------------

    def write_for(self, latest: Any, servers: List[int]) -> GroupWrite:
        """The PUT: the membership, and the one attribute a PUT must always carry.

        The API leaves a group's name and active flag alone when an update
        does not carry them, so neither is sent: echoing them would revert a
        change another writer landed between the read under the lock and
        the PUT. The cluster scope's SDK update model, though, fills in
        visibility=private when it is left out, so the visibility goes as
        the group has it.
        """
        if latest.visibility is None:
            self.module.fail_json(msg="updating the members of %s: the API returned an affinity group without a visibility" % self.group_label)

        return GroupWrite(visibility=latest.visibility, servers=servers)

    def refuse_unwritable(self, group: Any) -> None:
        """Refuse a group whose members the module never writes: a sync-discovered one, a combined VM-to-Host rule.

        Checked on the first read and again on the read under the lock: a
        combined rule's two groups are writable, and a group turned into one
        between the two reads would otherwise be sent this write's list.
        """
        if group.source == SYNC_SOURCE:
            self.module.fail_json(
                msg="%s %r (id %s) was discovered by cloud sync and is managed by the cloud; its members were not changed"
                % (self.groups.what, group.name, group.id),
                **{self.groups.result_key: self.result(group)},
            )

        # A combined VM-to-Host rule (Morpheus 9.1) pairs a VM group with a
        # host group and holds no servers of its own; the API takes the two
        # shapes as exclusive. Refused rather than sent, as the sync one is.
        if group.host_group is not None or group.vm_group is not None:
            self.module.fail_json(
                msg="%s %r (id %s) is a combined VM-to-Host rule (host_group and vm_group), which holds no servers of its own; its "
                "members were not changed" % (self.groups.what, group.name, group.id),
                **{self.groups.result_key: self.result(group)},
            )

    def write(self, current: Any) -> Tuple[Any, Any, bool]:
        """Apply the change to the membership as it is right now, and confirm it took.

        Returns the group as it was under the lock and as it is afterwards,
        and whether anything was sent: another writer may have brought the
        membership to what the task asks for between the task's read and the
        lock, leaving nothing to write.
        """
        what = "updating the members of %s" % self.group_label
        group_id = self.groups.id_of(current, what)
        inconclusive: Optional[Exception] = None

        with self.groups.locked(group_id):
            # The membership as it is now, not as it was when the task
            # decided: another writer may have changed it since, and echoing
            # the earlier list would undo that.
            latest = self.groups.get(group_id)
            servers = self.membership_after(latest)
            self.refuse_emptying(latest, servers)

            if servers is not None:
                self.refuse_unwritable(latest)
                # Every server the PUT carries, the members that stay
                # included: one the API would not load empties the group.
                self.groups.check_servers(what, servers)
                inconclusive = self.groups.update(what, group_id, self.write_for(latest, servers))

            updated = self.groups.get(group_id)

        self.verify_members(what, updated, servers, inconclusive, before=latest)

        return latest, updated, servers is not None

    def verify_members(
        self, what: str, group: Any, sent: Optional[List[int]], inconclusive: Optional[Exception] = None, before: Any = None
    ) -> None:
        """Fail when the membership is not as the task asked, or a member the write carried is gone, after the write.

        The write being accepted is not proof it took: Morpheus empties a
        group's whole membership when the list carries a server it cannot
        load -- the read before the write catches the ids it can, not the
        full access the write needs -- and the API replaces the whole list,
        so a writer that read before this write and wrote after it has
        silently dropped the servers again. The write carries the
        membership it read under the lock (``sent``), so a member it
        carried and the group does not hold afterwards was lost the same
        way, not only one the task named. A write Morpheus answered 500
        (``inconclusive``) is judged here alone: taken when the read-back
        has it, the 500 reported when it does not -- with a change reported
        when the read-back differs from the group as read under the lock
        (``before``), since a write that took in part changed it too.
        """
        held = set(group.servers or [])
        named = set(self.server_ids)
        missing = sorted(set(sent or []).union(named if self.present else ()).difference(held))
        kept = [] if self.present else sorted(named.intersection(held))

        if not missing and not kept:
            return

        problems = ["does not hold server(s) %s" % ", ".join(str(server_id) for server_id in missing)] if missing else []

        if kept:
            problems.append("still holds server(s) %s" % ", ".join(str(server_id) for server_id in kept))

        if inconclusive is not None:
            changed = before is not None and self.result(group) != self.result(before)
            self.module.fail_json(
                msg="%s: Morpheus answered %s and the group %s afterwards: the write did not %stake"
                % (what, self.module.describe_api_error(inconclusive), " and ".join(problems), "all " if changed else ""),
                changed=changed,
                **{self.groups.result_key: self.result(group)},
            )

        self.module.fail_json(
            msg="%s: Morpheus accepted the request but the group %s afterwards. The likelier cause is a server in the list that Morpheus "
            "could not load - one that does not exist, or that this user cannot fully access - for which it drops the whole membership "
            "and answers success; otherwise a write from another process managing the group at the same time, which replaces it as a "
            "whole. Check the group's members and the servers, and do not manage one group's membership from several places at once"
            % (what, " and ".join(problems)),
            changed=sent is not None,
            **{self.groups.result_key: self.result(group)},
        )

    # -- the state ------------------------------------------------------------

    def run(self) -> Dict[str, Any]:
        version_check.require(self.module, self.feature, AFFINITY_GROUP_MIN_VERSION)
        current = self.find()

        if current is None:
            if not self.present:
                return {"changed": False, self.groups.result_key: None}

            # A missing parent is a failure, not a membership that is
            # silently not there (the provider's MORPH-16734).
            self.module.fail_json(msg="%s %s has no %s; the servers cannot be put into it" % (self.groups.kind, self.groups.parent_id, self.group_label))

        servers = self.membership_after(current)

        if servers is None:
            return {"changed": False, self.groups.result_key: self.result(current)}

        # Refused only when the task would change it: a membership the
        # cloud's rule already has is not the module's to write, and nothing
        # to fail over.
        self.refuse_unwritable(current)
        # Refused before the check-mode return too: a removal the appliance
        # would refuse is a failure the prediction should show.
        self.refuse_emptying(current, servers)

        if self.module.check_mode:
            # The prediction is held to the servers the task names at least;
            # the list the PUT would carry is only known under the lock.
            if self.present:
                self.groups.check_servers("updating the members of %s" % self.group_label, self.server_ids)

            after = self.groups.group_from_dict(current.to_dict(omit_none=False))
            after.servers = servers

            return {"changed": True, self.groups.result_key: self.result(after), "diff": {"before": self.result(current), "after": self.result(after)}}

        latest, updated, written = self.write(current)

        if not written:
            # Another writer got there first: nothing was sent, and the change
            # predicted from the first read did not happen.
            return {"changed": False, self.groups.result_key: self.result(updated)}

        # The diff is of the write: the membership the PUT replaced, read
        # under the lock, and the one it left. A member another writer added
        # between the task's first read and the lock is on both sides of it,
        # not claimed as this task's doing.
        return {"changed": True, self.groups.result_key: self.result(updated), "diff": {"before": self.result(latest), "after": self.result(updated)}}
