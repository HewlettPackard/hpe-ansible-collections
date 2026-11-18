# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Canned Morpheus API payloads for the unit tests.

The unit tests mock the SDK client (see ``conftest.py``) to write pinning
tests: a test wires the responses the mocked methods return and asserts the
one call that encodes the API quirk it pins. The helpers here build those
responses as the SDK's own response models, from the JSON the appliance would
have sent (camelCase keys, as the API returns them), and the exceptions the
SDK raises for error responses.
They hold no state and implement no behaviour. Each resource has the canned
object (``user()``, ``role()``, ...) and the builders for the responses the
pins read; add a builder when a pin needs it, not ahead of one.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import httpx
from openapi import errors as sdk_errors
from openapi import models

TOKEN = "test-token"
BASE_URL = "https://morpheus.test"

# The value of an override that leaves its key out of the response entirely,
# as the appliance does for some fields (whoami writes isMasterAccount only
# when it is true), rather than writing null: ``whoami(isMasterAccount=ABSENT)``.
# The SDK parses a key that is left out as Unset, an explicit null as None.
ABSENT: Any = object()


def without_absent(mapping: Dict[str, Any]) -> Dict[str, Any]:
    """``mapping`` without the keys whose value is ABSENT."""
    return {key: value for key, value in mapping.items() if value is not ABSENT}


# A user as GET /api/users/{id} returns it; overrides use the same camelCase keys.
USER: Dict[str, Any] = {
    "id": 100,
    "accountId": 1,
    "username": "jdoe",
    "email": "jdoe@example.com",
    "firstName": None,
    "lastName": None,
    "linuxUsername": None,
    "windowsUsername": None,
    "linuxKeyPairId": None,
    "passwordExpired": False,
    "receiveNotifications": True,
    "roles": [{"id": 3, "authority": "Standard User", "name": "Standard User"}],
    "dateCreated": "2026-01-01T00:00:00Z",
    "lastUpdated": "2026-01-01T00:00:00Z",
}


def user(**overrides: Any) -> Dict[str, Any]:
    """A user object as the API returns it, with ``overrides`` applied."""
    return {**USER, **overrides}


def get_user(**overrides: Any) -> models.GetUserResponse:
    """The response of GET /api/users/{id}."""
    return models.GetUserResponse.model_validate({"user": user(**overrides)})


def list_users(*users: Dict[str, Any]) -> models.ListUsersResponse:
    """The response of GET /api/users listing ``users`` (built with ``user()``)."""
    return models.ListUsersResponse.model_validate(
        {"users": list(users), "meta": {"size": len(users), "total": len(users), "offset": 0, "max": 100}}
    )


def add_user(**overrides: Any) -> models.AddUserResponse:
    """The response of POST /api/users."""
    return models.AddUserResponse.model_validate({"success": True, "user": user(**overrides)})


def http_error(status: int, path: str, method: str = "GET", msg: Optional[str] = None) -> sdk_errors.SDKError:
    """The SDKError request_json() raises for an HTTP failure of ``method`` ``path`` (a plain one, no operation model behind it).

    ``msg`` is the appliance's message in the body, for a test that tells
    answers apart by it; by default a placeholder naming the status.
    """
    response = httpx.Response(
        status,
        json={"success": False, "msg": msg if msg is not None else "the appliance says %d" % status},
        request=httpx.Request(method, BASE_URL + path),
    )

    return sdk_errors.SDKError(response.reason_phrase, response)


def api_error(
    operation: str,
    status_code: int,
    msg: Optional[str] = None,
    errors: Optional[Dict[str, str]] = None,
    body: Optional[Dict[str, Any]] = None,
    raw_body: Optional[Dict[str, Any]] = None,
    method: str = "GET",
    path: str = "/",
    request_body: Optional[bytes] = None,
) -> sdk_errors.SDKError:
    """The exception the SDK raises when ``operation`` answers ``status_code``.

    ``operation`` is the SDK method name (``get_user``, ``list_users``, ...);
    the SDK raises a per-operation ``...ClientError`` (4xx) or
    ``...ServerError`` (5xx) carrying the parsed error body. ``body`` is that
    JSON body; by default the standard ``{"success": false, "msg": ...,
    "errors": ...}`` one. ``raw_body`` is what the HTTP response carries when
    it differs from what the SDK's error model could parse out of it.
    ``method``, ``path`` and ``request_body`` describe the request the
    response answers, which the module names in its failure
    (``(HTTP 401 from GET /api/users)``, ``api_request``).
    """
    if body is None:
        body = {"success": False, "msg": msg}
        if errors is not None:
            body["errors"] = errors

    response = httpx.Response(
        status_code, json=body if raw_body is None else raw_body, request=httpx.Request(method, BASE_URL + path, content=request_body)
    )
    prefix = "".join(part.capitalize() for part in operation.split("_"))
    kind = "ServerError" if status_code >= 500 else "ClientError"
    error_class = getattr(sdk_errors, prefix + kind)
    data_class = getattr(sdk_errors, prefix + kind + "Data")

    return error_class(data_class.model_validate(body), response)


def get_role(role_id: int, parent_role_id: Optional[int] = None, **overrides: Any) -> models.GetRoleResponse:
    """The response of GET /api/roles/{id}; ``parent_role_id`` marks a tenant's copy of a master role."""
    role: Dict[str, Any] = {
        "id": role_id,
        "authority": "role-%d" % role_id,
        "name": "role-%d" % role_id,
        "roleType": "user",
        "parentRoleId": parent_role_id,
    }
    role.update(overrides)

    return models.GetRoleResponse.model_validate({"role": role})


# A role as GET /api/roles/{id} returns it: the role object plus the
# permission lists beside it. The appliance reports every feature permission
# and only the resource entries whose access is not "default".
ROLE: Dict[str, Any] = {
    "id": 300,
    "authority": "operators",
    "name": "operators",
    "description": None,
    "landingUrl": None,
    "scope": "Account",
    "roleType": "user",
    "multitenant": False,
    "multitenantLocked": False,
    "parentRoleId": None,
    "diverged": False,
    "ownerId": 1,
    "defaultPersona": None,
    "dateCreated": "2026-01-01T00:00:00Z",
    "lastUpdated": "2026-01-01T00:00:00Z",
}

ROLE_PERMISSIONS: Dict[str, Any] = {
    "featurePermissions": [
        {"id": 11, "code": "activity", "name": "Activity", "access": "none", "subCategory": "operations"},
        {"id": 12, "code": "apps", "name": "Apps", "access": "full", "subCategory": "provisioning"},
        {"id": 13, "code": "terminal-access", "name": "Remote Console Auto Login", "access": "none", "subCategory": "provisioning"},
    ],
    "globalSiteAccess": "none",
    "sites": [],
    "globalZoneAccess": "none",
    "zones": [],
    "globalInstanceTypeAccess": "none",
    "instanceTypePermissions": [],
    "globalAppTemplateAccess": "none",
    "appTemplatePermissions": [],
    "globalCatalogItemTypeAccess": "none",
    "catalogItemTypePermissions": [],
    "globalPersonaAccess": "none",
    "personaPermissions": [],
    "globalVdiPoolAccess": "none",
    "vdiPoolPermissions": [],
    "globalReportTypeAccess": "none",
    "reportTypePermissions": [],
    "globalTaskAccess": "none",
    "taskPermissions": [],
    "globalTaskSetAccess": "none",
    "taskSetPermissions": [],
}


def role(**overrides: Any) -> Dict[str, Any]:
    """A role object as the API returns it, with ``overrides`` applied."""
    return {**ROLE, **overrides}


def get_role_full(role_overrides: Optional[Dict[str, Any]] = None, **permission_overrides: Any) -> models.GetRoleResponse:
    """The response of GET /api/roles/{id} with its permission lists.

    ``role_overrides`` change the role object, ``permission_overrides`` the
    top-level permission keys (``sites``, ``globalSiteAccess``, ...).
    """
    body: Dict[str, Any] = {"role": role(**(role_overrides or {})), **ROLE_PERMISSIONS}
    body.update(permission_overrides)

    return models.GetRoleResponse.model_validate(body)


def list_roles(*roles: Dict[str, Any]) -> models.ListRolesResponse:
    """The response of GET /api/roles listing ``roles`` (built with ``role()``)."""
    return models.ListRolesResponse.model_validate(
        {"roles": list(roles), "meta": {"size": len(roles), "total": len(roles), "offset": 0, "max": 100}}
    )


def delete_role() -> models.DeleteRoleResponse:
    """The response of DELETE /api/roles/{id}."""
    return models.DeleteRoleResponse.model_validate({"success": True, "roleName": "operators"})


def get_cloud(cloud_id: int, visibility: str = "public", **overrides: Any) -> models.GetCloudsResponse:
    """The response of GET /api/zones/{id}, as far as the modules read it."""
    zone: Dict[str, Any] = {"id": cloud_id, "name": "cloud-%d" % cloud_id, "visibility": visibility, "accountId": 1, "owner": {"id": 1, "name": "Master"}}
    zone.update(overrides)

    return models.GetCloudsResponse.model_validate({"zone": zone})


WHOAMI_USER: Dict[str, Any] = {
    "id": 1,
    "accountId": 1,
    "username": "admin",
    "displayName": "Admin",
    "email": "admin@example.com",
    "firstName": "Ad",
    "lastName": "Min",
    "enabled": True,
    "receiveNotifications": True,
    "isUsing2FA": False,
    "accountExpired": False,
    "accountLocked": False,
    "passwordExpired": False,
    "loginCount": 5,
    "loginAttempts": 0,
    "lastLoginDate": "2026-10-07T00:00:00Z",
    "roles": [{"id": 1, "name": "System Admin", "authority": "System Admin", "description": None}],
    "account": {"id": 1, "name": "root"},
    "linuxUsername": "admin",
    "linuxPassword": "************",
    "linuxKeyPairId": 3,
    "windowsUsername": "Administrator",
    "windowsPassword": "************",
    "defaultPersona": {"id": 1, "code": "standard", "name": "Standard"},
    "dateCreated": "2026-01-01T00:00:00Z",
    "lastUpdated": "2026-10-07T00:00:00Z",
}


def whoami(is_master_account: bool = True, build_version: Optional[str] = None, **overrides: Any) -> models.WhoamiResponse:
    """The response of GET /api/whoami.

    ``build_version`` fills ``appliance.buildVersion``; left None, the response
    carries no ``appliance`` at all, as from an appliance that does not report
    its version (what the version gates' tests rely on). Overrides replace
    top-level camelCase keys: ``user=None`` writes a null user, and ABSENT as
    a value -- at the top level or in a ``user`` mapping -- leaves the key out
    of the response, as the view does for a false ``isMasterAccount``.
    """
    body: Dict[str, Any] = {
        "user": dict(WHOAMI_USER),
        "isMasterAccount": is_master_account,
        "permissions": [{"name": "Admin: Roles", "code": "admin-roles", "access": "full"}],
    }

    if build_version is not None:
        body["appliance"] = {"buildVersion": build_version}

    body.update(overrides)

    if isinstance(body.get("user"), dict):
        body["user"] = without_absent(body["user"])

    return models.WhoamiResponse.model_validate(without_absent(body))


# A virtual image as GET /api/virtual-images/{id} returns it (sizes in bytes);
# overrides use the same camelCase keys.
VIRTUAL_IMAGE: Dict[str, Any] = {
    "id": 200,
    "name": "alpine",
    "description": None,
    "labels": [],
    "imageType": "qcow2",
    "userUploaded": True,
    "systemImage": False,
    "isCloudInit": True,
    "sshUsername": None,
    "osType": None,
    "minRam": None,
    "minDisk": None,
    "rawSize": None,
    "trialVersion": False,
    "virtioSupported": True,
    "uefi": None,
    "isAutoJoinDomain": False,
    "vmToolsInstalled": True,
    "installAgent": True,
    "isForceCustomization": False,
    "isSysprep": False,
    "fipsEnabled": False,
    "userData": None,
    "storageProvider": None,
    "externalId": None,
    "visibility": "private",
    "accounts": [],
    "tags": [],
    "status": "Active",
}


def virtual_image(**overrides: Any) -> Dict[str, Any]:
    """A virtual image object as the API returns it, with ``overrides`` applied."""
    return {**VIRTUAL_IMAGE, **overrides}


def get_virtual_image(**overrides: Any) -> models.GetVirtualImageResponse:
    """The response of GET /api/virtual-images/{id} (``overrides`` as for ``virtual_image()``)."""
    return models.GetVirtualImageResponse.model_validate({"virtualImage": virtual_image(**overrides)})


def list_virtual_images(*images: Dict[str, Any]) -> models.ListVirtualImagesResponse:
    """The response of GET /api/virtual-images listing ``images`` (built with ``virtual_image()``)."""
    return models.ListVirtualImagesResponse.model_validate(
        {"virtualImages": list(images), "meta": {"size": len(images), "total": len(images), "offset": 0, "max": 100}}
    )


# A group as GET /api/groups/{id} returns it; overrides use the same camelCase keys.
GROUP: Dict[str, Any] = {
    "id": 200,
    "uuid": "0f7c7a0e-5d0e-4d1e-9f0a-2b1c3d4e5f60",
    "name": "Production",
    "code": None,
    "labels": [],
    "location": None,
    "accountId": 1,
    "account": {"id": 1, "name": "Master Tenant"},
    "active": True,
    "config": {},
    "dateCreated": "2026-01-01T00:00:00Z",
    "lastUpdated": "2026-01-01T00:00:00Z",
    "zones": [],
    "stats": {"instanceCounts": {"all": 0}, "serverCounts": {"all": 0}},
    "serverCount": 0,
}


def group(**overrides: Any) -> Dict[str, Any]:
    """A group object as the API returns it, with ``overrides`` applied.

    ``zones`` is given as the API gives it (``[{"id": 1, "name": "..."}]``);
    the API sorts them by name and the labels alphabetically, which the
    canned payload does not do for you.
    """
    return {**GROUP, **overrides}


def get_group(**overrides: Any) -> models.GetGroupsResponse:
    """The response of GET /api/groups/{id}."""
    return models.GetGroupsResponse.model_validate({"group": group(**overrides)})


def list_groups(*groups: Dict[str, Any]) -> models.ListGroupsResponse:
    """The response of GET /api/groups listing ``groups`` (built with ``group()``)."""
    return models.ListGroupsResponse.model_validate(
        {"groups": list(groups), "meta": {"size": len(groups), "total": len(groups), "offset": 0, "max": 100}}
    )


def update_group(**overrides: Any) -> models.UpdateGroupsResponse:
    """The response of PUT /api/groups/{id}."""
    return models.UpdateGroupsResponse.model_validate({"success": True, "group": group(**overrides)})


def update_group_zones() -> models.UpdateGroupsZonesResponse:
    """The response of PUT /api/groups/{id}/update-zones."""
    return models.UpdateGroupsZonesResponse.model_validate({"success": True})


# A host network as GET /api/networks/{id} returns it; overrides use the same
# camelCase keys.
NETWORK: Dict[str, Any] = {
    "id": 500,
    "name": "net-a",
    "displayName": None,
    "description": None,
    "labels": [],
    "zone": {"id": 17, "name": "cloud-17"},
    "group": {"id": 1, "name": "group-1"},
    "type": {"id": 1, "code": "host", "name": "Host Network"},
    "owner": {"id": 1, "name": "Master"},
    "cidr": "10.0.0.0/24",
    "visibility": "private",
    "active": True,
    "dhcpServer": False,
    "status": "available",
    "config": {},
    "tenants": [{"id": 1, "name": "Master"}],
    "resourcePermission": {"all": True, "sites": []},
}


def network(**overrides: Any) -> Dict[str, Any]:
    """A network object as the API returns it, with ``overrides`` applied."""
    return {**NETWORK, **overrides}


def get_network(network_id: Optional[int] = None, cloud_id: Optional[int] = None, **overrides: Any) -> models.GetNetworkResponse:
    """The response of GET /api/networks/{id}: the NETWORK fixture with ``overrides`` (wire keys).

    ``network_id`` and ``cloud_id`` set the id and the zone, the way the
    network_info tests select a network; the network module's tests go by
    the fixture's own (500, cloud 17).
    """
    fields: Dict[str, Any] = {}

    if network_id is not None:
        fields["id"] = network_id

    if cloud_id is not None:
        fields["zone"] = {"id": cloud_id, "name": "cloud-%d" % cloud_id}

    fields.update(overrides)

    return models.GetNetworkResponse.model_validate({"network": network(**fields)})


def list_networks(*networks: Dict[str, Any], total: Optional[int] = None) -> models.ListNetworksResponse:
    """The response of GET /api/networks listing ``networks`` (``network()`` objects, or the bare dicts
    network_info reads); the appliance pages at 25 and takes no max, so ``total`` beyond the page is
    how a test says the listing is incomplete."""
    return models.ListNetworksResponse.model_validate(
        {"networks": list(networks), "meta": {"size": len(networks), "total": len(networks) if total is None else total, "offset": 0, "max": 25}}
    )


# Network types as GET /api/network-types/{id} returns them, reduced to what
# the network module reads: the editability flags and the option types.
HOST_NETWORK_TYPE: Dict[str, Any] = {
    "id": 1,
    "code": "host",
    "name": "Host Network",
    "creatable": True,
    "nameEditable": True,
    "cidrEditable": True,
    "gatewayEditable": True,
    "vlanIdEditable": True,
    "dhcpServerEditable": True,
    "dnsEditable": True,
    "canAssignPool": True,
    "optionTypes": [],
}

OVS_PORT_GROUP_TYPE: Dict[str, Any] = {
    "id": 63,
    "code": "ovsPortGroup",
    "name": "HVM Standard Network",
    "creatable": True,
    "hasNetworkServer": True,
    "nameEditable": False,
    "cidrEditable": True,
    "gatewayEditable": True,
    "vlanIdEditable": True,
    "dhcpServerEditable": True,
    "dnsEditable": True,
    "canAssignPool": True,
    "optionTypes": [
        {"fieldName": "zonePool.id", "fieldContext": "network", "type": "select", "required": True, "editable": False},
        {"fieldName": "switchId", "fieldContext": "network", "type": "select", "required": True, "editable": False},
        {"fieldName": "vlanId", "fieldContext": "network", "type": "number", "required": True, "editable": False},
        {"fieldName": "hvmVlanTrunks", "fieldContext": "config", "type": "text", "editable": True},
        {"fieldName": "hvmTrunkOnly", "fieldContext": "config", "type": "checkbox", "editable": True, "defaultValue": "off"},
    ],
}


def network_type(**overrides: Any) -> Dict[str, Any]:
    """A network type as the API returns it (the host type unless overridden)."""
    return {**HOST_NETWORK_TYPE, **overrides}


def get_network_type(**overrides: Any) -> models.GetNetworkTypeResponse:
    """The response of GET /api/network-types/{id}."""
    return models.GetNetworkTypeResponse.model_validate({"networkType": network_type(**overrides)})


def list_network_types(*types: Dict[str, Any]) -> models.ListNetworkTypesResponse:
    """The response of GET /api/network-types listing ``types`` (built with ``network_type()``)."""
    return models.ListNetworkTypesResponse.model_validate(
        {"networkTypes": list(types), "meta": {"size": len(types), "total": len(types), "offset": 0, "max": 25}}
    )


# An HVM instance as GET /api/instances/{id} returns it (the "instance"
# object; the module reads it as raw JSON through request_json()). Trimmed
# to the keys the read-back uses; two containers (a scaled instance) so the
# primary-container choice is visible.
GB = 1 << 30


def instance(**overrides: Any) -> Dict[str, Any]:
    """An HVM instance object as the API returns it, with ``overrides`` applied (top-level keys)."""
    base: Dict[str, Any] = {
        "id": 500,
        "name": "web-01",
        "description": "a web server",
        "instanceContext": "dev",
        "hostName": "web-01",
        "status": "running",
        "cloud": {"id": 3},
        "group": {"id": 1},
        "instanceType": {"id": 42, "code": "ubuntu"},
        "layout": {"id": 120, "provisionTypeCode": "kvm"},
        "cluster": {"id": 9, "type": {"code": "mvm-cluster"}},
        "plan": {"id": 210},
        "labels": ["web", "a"],
        "tags": [{"name": "Owner", "value": "platform"}],
        "maxMemory": 4096 << 20,
        "maxCores": 2,
        "coresPerSocket": 1,
        "connectionInfo": [{"ip": "10.0.0.5", "port": 22}, {"ip": None}],
        "config": {
            "resourcePoolId": "pool-7",
            "noAgent": "on",
            "layoutSize": 1,
            "networkDomain": {"id": 11},
            "userGroup": {"id": 12},
            "affinityGroupId": 4,
            "template": {"value": "77"},
            "userData": "#cloud-config\n",
        },
        "interfaces": [
            {"network": {"id": 15}, "ipMode": "dhcp", "networkInterfaceTypeId": 0},
            {"network": {"id": 16}, "ipMode": None, "networkInterfaceTypeId": 5},
        ],
        "containerDetails": [
            {"id": 902, "ip": "10.0.0.9", "server": {"id": 802, "uuid": "uuid-b", "volumes": [], "interfaces": []}},
            {
                "id": 901,
                "ip": "10.0.0.5",
                "server": {
                    "id": 801,
                    "uuid": "uuid-a",
                    "volumes": [
                        {
                            "id": 2,
                            "name": "data",
                            "rootVolume": False,
                            "maxStorage": 10 * GB,
                            "typeId": 1,
                            "datastoreId": 30,
                            "controllerMountPoint": "55:0:1:1",
                        },
                        {
                            "id": 1,
                            "name": "root",
                            "rootVolume": True,
                            "maxStorage": 21 * GB,
                            "typeId": 1,
                            "datastoreId": 30,
                            "storageProfile": "kvm-cache-none",
                        },
                        {"id": 3, "name": "CD Drive", "maxStorage": 0},
                        {"id": 4, "name": "lun", "rootVolume": False, "storageServer": {"id": 1}, "maxStorage": GB},
                    ],
                    "interfaces": [
                        {"id": 61, "name": "eth0", "ipAddress": None, "network": {"id": 15}, "primaryInterface": True},
                        {"id": 62, "name": "eth0", "ipAddress": "10.0.0.5"},
                        {"id": 63, "name": "eth1", "network": {"id": 16}, "networkPool": {"id": 8}, "ipMode": "static", "ipAddress": "10.1.0.5"},
                    ],
                },
            },
        ],
    }
    base.update(overrides)

    return base


def instance_detailed(**overrides: Any) -> Dict[str, Any]:
    """``instance()`` with every top-level key the read reports set, as a lookup maps it."""
    detailed: Dict[str, Any] = {
        "uuid": "8c7d9e0f-1a2b-3c4d-5e6f-7a8b9c0d1e2f",
        "displayName": "web-01",
        "environment": "dev",
        "environmentPrefix": "web",
        "domainName": "example.com",
        "configGroup": "grp",
        "configId": "cfg",
        "configRole": "role",
        "currentDeployId": "deploy-1",
        "dateCreated": "2026-01-01T00:00:00Z",
        "errorMessage": "",
        "statusMessage": "",
        "statusEta": "0",
        "statusPercent": "100",
        "userStatus": "running",
        "notes": "",
        "powerSchedule": "none",
        "networkLevel": "container",
        "instanceVersion": "1.0",
        "maxStorage": 21 * GB,
        "maxCpu": 2,
        "hourlyCost": 0.0,
        "hourlyPrice": 0.0,
        "instancePrice": {"price": 0.0, "cost": 0.0, "currency": "USD", "unit": "hour"},
        "expireCount": 0,
        "expireDays": 0,
        "renewDays": 0,
        "shutdownCount": 0,
        "shutdownDays": 0,
        "shutdownRenewDays": 0,
        "containers": [901, 902],
        "servers": [801, 802],
        "tenant": {"id": 1, "name": "Root"},
        "owner": {"id": 2, "username": "admin"},
        "createdBy": {"id": 2, "username": "admin"},
        "controllers": [{"id": 1, "name": "IDE 0", "type": {"id": 1, "code": "ide", "name": "IDE"}, "maxDevices": 2, "reservedUnitNumber": -1}],
        "volumes": [{"id": 1, "name": "root", "rootVolume": True, "datastoreId": 30, "size": 21}],
        "evars": [{"name": "PORT", "value": 8080.0, "export": True}, {"name": "TOKEN", "value": "****", "masked": True}],
        # The booleans left out (expireWarningSent, isBusy, ...) read as false.
        "autoScale": False,
        "firewallEnabled": True,
    }

    return instance(**{**detailed, **overrides})


# -- cluster ------------------------------------------------------------------
#
# The cluster module reads GET /api/clusters/{id} as JSON (see
# ClusterManager.get), so the cluster is a plain dict shaped like the
# appliance's, as far as the module reads it: an HVM cluster on layout 449.

CLUSTER: Dict[str, Any] = {
    "id": 5,
    "uuid": "6b0f8c1e-2d4a-4f5b-8c7d-9e0f1a2b3c4d",
    "name": "hvm-cluster",
    "description": None,
    "labels": [],
    "status": "ok",
    "statusMessage": None,
    "type": {"id": 4, "name": "HVM"},
    "zone": {"id": 1, "name": "hvm", "zoneType": {"id": 10}},
    "site": {"id": 2, "name": "HVM"},
    "layout": {"id": 449, "name": "HVM 1.3 Cluster", "provisionTypeCode": "mvm"},
    "serviceUrl": None,
    "cpuPlacementMode": "unmanaged",
    "config": {"cpuArch": "x86_64", "cpuModel": "host-model", "powerPolicy": "balanced", "dynamicPlacementMode": "off"},
}


def cluster(**overrides: Any) -> Dict[str, Any]:
    """A cluster object as the API returns it, with ``overrides`` applied."""
    return {**CLUSTER, **overrides}


def list_clusters(*clusters: Dict[str, Any], total: Optional[int] = None) -> models.ListClustersResponse:
    """The response of GET /api/clusters listing ``clusters`` (built with ``cluster()``); ``total`` overrides meta.total."""
    return models.ListClustersResponse.model_validate(
        {"clusters": list(clusters), "meta": {"size": len(clusters), "total": len(clusters) if total is None else total, "offset": 0, "max": 100}}
    )


def delete_cluster() -> models.DeleteClusterResponse:
    """The response of DELETE /api/clusters/{id}."""
    return models.DeleteClusterResponse.model_validate({"success": True})


# -- cluster affinity group ---------------------------------------------------

# An affinity group as GET /api/clusters/{clusterId}/affinity-groups/{id}
# returns it (a Morpheus 9.0.2 response); overrides use the same camelCase keys.
AFFINITY_GROUP: Dict[str, Any] = {
    "id": 6221,
    "name": "web-tier",
    "affinityType": "KEEP_TOGETHER",
    "source": "user",
    "externalId": None,
    "refType": "ComputeServerGroup",
    "refId": 15056,
    "active": True,
    "pool": {"id": 77},
    "servers": [{"id": 572308, "name": "web-1"}, {"id": 572309, "name": "web-2"}],
    "owner": {"id": 1},
    "vmGroup": None,
    "hostGroup": None,
    "visibility": "private",
    "tenants": [],
    "resourcePermissions": {"all": False, "sites": []},
}


def affinity_group(**overrides: Any) -> Dict[str, Any]:
    """A cluster affinity group as the API returns it, with ``overrides`` applied."""
    return {**AFFINITY_GROUP, **overrides}


def get_cluster_affinity_group(**overrides: Any) -> models.GetClusterAffinityGroupResponse:
    """The response of GET /api/clusters/{clusterId}/affinity-groups/{id}."""
    return models.GetClusterAffinityGroupResponse.model_validate({"affinityGroup": affinity_group(**overrides)})


def list_cluster_affinity_groups(*groups: Dict[str, Any]) -> models.ListClusterAffinityGroupsResponse:
    """The response of GET /api/clusters/{clusterId}/affinity-groups listing ``groups`` (built with ``affinity_group()``)."""
    return models.ListClusterAffinityGroupsResponse.model_validate(
        {"affinityGroups": list(groups), "meta": {"size": len(groups), "total": len(groups), "offset": 0, "max": 100}}
    )


def save_cluster_affinity_group(**overrides: Any) -> models.SaveClusterAffinityGroupResponse:
    """The response of POST /api/clusters/{clusterId}/affinity-groups."""
    return models.SaveClusterAffinityGroupResponse.model_validate({"success": True, "affinityGroup": affinity_group(**overrides)})


def update_cluster_affinity_group(**overrides: Any) -> models.UpdateClusterAffinityGroupResponse:
    """The response of PUT /api/clusters/{clusterId}/affinity-groups/{id}."""
    return models.UpdateClusterAffinityGroupResponse.model_validate({"success": True, "affinityGroup": affinity_group(**overrides)})


def delete_cluster_affinity_group() -> models.DeleteClusterAffinityGroupResponse:
    """The response of DELETE /api/clusters/{clusterId}/affinity-groups/{id}."""
    return models.DeleteClusterAffinityGroupResponse.model_validate({"success": True})


# The appliance settings as GET /api/appliance-settings returns them. The
# appliance stores every setting as a string and reports it that way (the
# ports and the role ids included); a secret is masked and accompanied by its
# HMAC digest (<name>Hash), null when none is set. Overrides use the same
# camelCase keys.
APPLIANCE_SETTINGS: Dict[str, Any] = {
    "uuid": "6b1d2c3e-4f50-4a61-b728-9c0d1e2f3a4b",
    "applianceId": "6b1d2c3e-4f50-4a61-b728-9c0d1e2f3a4b",
    "applianceUrl": "https://morpheus.test",
    "internalApplianceUrl": None,
    "corsAllowed": None,
    "registrationEnabled": False,
    "defaultRoleId": None,
    "defaultUserRoleId": None,
    "dockerPrivilegedMode": False,
    "cloudSyncIntervalSeconds": "300",
    "clusterSyncIntervalSeconds": None,
    "usageRetainmentPeriod": None,
    "invoiceRetainmentPeriod": None,
    "incidentRetainmentPeriod": None,
    "statsRetainmentPeriod": "30",
    "reportsRetainmentPeriod": "90",
    "httpBlacklistHosts": None,
    "httpApprovelistHosts": None,
    "exchangeUrl": "https://share.morpheusdata.com",
    "noAgent": False,
    "agentSSLVerify": False,
    "disableSSHPasswordAuth": False,
    "defaultLocale": None,
    "defaultVdiGateway": None,
    "maxOptionListSize": "1000",
    "passwordMinLength": "8",
    "passwordMinUpperCase": "1",
    "passwordMinNumbers": "1",
    "passwordMinSymbols": "1",
    "userBrowserSessionTimeout": "20",
    "userBrowserSessionWarning": "15",
    "expirePwdDays": None,
    "disableAfterAttempts": None,
    "disableAfterDaysInactive": None,
    "warnUserDaysBefore": None,
    "smtpMailFrom": "info@gomorpheus.com",
    "smtpServer": None,
    "smtpPort": None,
    "smtpSSL": False,
    "smtpTLS": False,
    "smtpUser": None,
    "smtpPassword": None,
    "smtpPasswordHash": None,
    "twilioAccountSid": None,
    "twilioSmsFrom": None,
    "twilioAuthToken": None,
    "proxyHost": None,
    "proxyPort": None,
    "proxyUser": None,
    "proxyPassword": None,
    "proxyPasswordHash": None,
    "proxyDomain": None,
    "proxyWorkstation": None,
    "noProxy": None,
    "currencyProvider": None,
    "currencyKey": None,
    "maintenanceMode": False,
    "enabledZoneTypes": [{"id": 1, "name": "VMware vCenter"}],
    "dashboardsToDisplay": None,
    "enableMurph": False,
    "vmeAppliance": False,
    "latestWindowsAgentVersion": "9.0.0",
    "latestLinuxAgentVersion": "9.0.0",
}


def appliance_settings(**overrides: Any) -> Dict[str, Any]:
    """The appliance settings object as the API returns it, with ``overrides`` applied."""
    return {**APPLIANCE_SETTINGS, **overrides}


def list_appliance_settings(**overrides: Any) -> models.ListApplianceSettingsResponse:
    """The response of GET /api/appliance-settings."""
    return models.ListApplianceSettingsResponse.model_validate({"applianceSettings": appliance_settings(**overrides)})


# -- backup settings ------------------------------------------------------------

# GET /api/backup-settings, as BackupSettingsController renders it.
BACKUP_SETTINGS: Dict[str, Any] = {
    "backupsEnabled": True,
    "createBackups": True,
    "backupAppliance": False,
    "defaultStorageBucket": {"id": 7, "name": "backups"},
    "defaultSchedule": {"id": 3, "code": "daily", "name": "Daily"},
    "retentionCount": 21,
    "defaultSyntheticFullBackupsEnabled": False,
    "defaultSyntheticFullBackupSchedule": None,
}


def list_backup_settings(**overrides: Any) -> models.ListBackupSettingsResponse:
    """The response of GET /api/backup-settings, with ``overrides`` applied."""
    return models.ListBackupSettingsResponse.model_validate({"backupSettings": {**BACKUP_SETTINGS, **overrides}})


# -- licence ------------------------------------------------------------------
#
# The licence module reads /api/license as JSON (see LicenseManager.report), so
# the builders here are plain dicts shaped like the appliance's report, not SDK
# response models. The installed licence is modelled on the zodiac appliance's:
# a capacity-tier, perpetual licence with nearly every limit unlimited (null).
# The key it was issued for is unknown; a key the tests can hold is
# LICENSE_KEY, whose key id and digest the module derives the same way the
# appliance does.

LICENSE_KEY = (
    "cf0a11ceb95177704166936436e03b4bf1144e237a35dd2de14c612b396032c7ff21b1c0f17059b19e0309110c8d0ea6"
    "af88acbb544e9e401e873fd44f70db25ca1a3608bce2047f6c236f74cdb5ca9113e7f4195ffdbca1747ce2c2"
)
LICENSE_KEY_ID = "cf0a11ce"
LICENSE_KEY_HASH = "0320d343693a649d598096c47e8e8e1e29982c6afeb9096bd2f5aaac6ef06d42"

LICENSE: Dict[str, Any] = {
    "id": 2,
    "keyId": LICENSE_KEY_ID,
    "hash": LICENSE_KEY_HASH,
    "licenseVersion": 3,
    "productTier": "capacity",
    "startDate": "2026-10-22T08:33:49Z",
    "endDate": None,
    "maxInstances": None,
    "maxMemory": None,
    "maxStorage": None,
    "limitType": "standard",
    "maxManagedServers": 100000,
    "maxDiscoveredServers": None,
    "maxHosts": 100000,
    "maxMvm": 100000,
    "maxMvmSockets": 100000,
    "maxSockets": None,
    "maxIac": None,
    "maxXaas": 100000,
    "maxExecutions": None,
    "maxDistributedWorkers": 100000,
    "maxDiscoveredObjects": None,
    "hardLimit": True,
    "multiTenant": True,
    "whiteLabel": True,
    "reportStatus": False,
    "supportLevel": None,
    "accountName": "Hewlett Packard Enterprise",
    "config": None,
    "amazonProductCodes": None,
    "features": {"dashboard": True, "instances": True, "tenants": True},
    "zoneTypes": None,
    "zoneTypesExcluded": None,
    "taskTypes": None,
    "taskTypesExcluded": None,
    "lastUpdated": "2026-10-22T08:33:49Z",
    "dateCreated": "2026-10-22T08:33:49Z",
    "recalculationDate": None,
}

# Appliance-wide usage as zodiac reports it: the socket counts are fractional.
LICENSE_USAGE: Dict[str, Any] = {
    "memory": 96869504896,
    "storage": 466725355520,
    "workloads": 29,
    "managedServers": 3,
    "discoveredServers": 4,
    "hosts": 2,
    "mvm": 1,
    "mvmSockets": 1,
    "mvmVirtualMachines": 3,
    "sockets": 10.6,
    "hypervisorSocketCount": 10,
    "publicVirtualMachineCount": 9,
    "publicVirtualMachineSocketCount": 0.6,
    "privateVirtualMachineCount": 0,
    "privateVirtualMachineSocketCount": 0,
    "iac": 0,
    "xaas": 0,
    "executions": 0,
    "distributedWorkers": 0,
    "discoveredObjects": 0,
}


def license_entry(**overrides: Any) -> Dict[str, Any]:
    """An installed licence as the report lists it, with ``overrides`` applied."""
    return {**LICENSE, **overrides}


def license_report(*installed: Dict[str, Any]) -> Dict[str, Any]:
    """GET /api/license (and POST /api/license/test) listing ``installed`` (built with ``license_entry()``).

    With nothing installed the appliance reports ``license: null`` and leaves
    ``licenseLimits`` and ``limitReached`` out; with one licence the merged
    ``license`` object is that licence.
    """
    report: Dict[str, Any] = {"license": None, "installedLicenses": list(installed), "currentUsage": dict(LICENSE_USAGE)}

    if installed:
        report["license"] = dict(installed[0])
        report["licenseLimits"] = [
            {
                "code": "maxManagedServers",
                "max": installed[0].get("maxManagedServers"),
                "used": 3,
                "percentUsed": 0.00003,
                "warning": False,
                "limitReached": False,
            }
        ]
        report["limitReached"] = False

    return report


# A morpheus-type network pool as GET /api/networks/pools/{id} returns it.
NETWORK_POOL: Dict[str, Any] = {
    "id": 400,
    "type": {"id": 1, "name": "Morpheus", "code": "morpheus"},
    "name": "lab-pool",
    "dnsDomain": "example.com",
    "dhcpServer": False,
    "gateway": "10.0.1.1",
    "netmask": "255.255.255.0",
    "subnetAddress": "10.0.1.0",
    "ipCount": 41,
    "freeCount": 41,
    "poolEnabled": True,
    "ipRanges": [{"id": 9, "startAddress": "10.0.1.10", "endAddress": "10.0.1.50"}],
}


def network_pool(**overrides: Any) -> Dict[str, Any]:
    """A network pool object as the API returns it, with ``overrides`` applied."""
    return {**NETWORK_POOL, **overrides}


def get_network_pool(**overrides: Any) -> models.GetNetworkPoolResponse:
    """The response of GET /api/networks/pools/{id}."""
    return models.GetNetworkPoolResponse.model_validate({"networkPool": network_pool(**overrides)})


def list_network_pools(*pools: Dict[str, Any]) -> models.GetNetworkPoolsResponse:
    """The response of GET /api/networks/pools listing ``pools`` (built with ``network_pool()``)."""
    return models.GetNetworkPoolsResponse.model_validate({"networkPools": list(pools)})


# A service plan as GET /api/service-plans/{id} returns it (a plan created
# with the required attributes only, with an empty ranges object as the
# module creates it); overrides use the same camelCase keys.
SERVICE_PLAN: Dict[str, Any] = {
    "id": 300,
    "name": "ansible-test-plan",
    "code": "ansible-test-plan",
    "active": True,
    "sortOrder": 10000,
    "description": None,
    "maxStorage": 0,
    "maxMemory": 4294967296,
    "maxCpu": None,
    "maxGpus": 0,
    "maxCores": 1,
    "maxDisks": None,
    "coresPerSocket": 1,
    "customCpu": False,
    "customCores": False,
    "customMaxStorage": False,
    "customMaxDataStorage": False,
    "customMaxMemory": False,
    "addVolumes": False,
    "memoryOptionSource": None,
    "cpuOptionSource": None,
    "dateCreated": "2026-01-01T00:00:00Z",
    "lastUpdated": "2026-01-01T00:00:00Z",
    "regionCode": None,
    "visibility": "public",
    "editable": True,
    "provisionType": {"id": 19, "name": "ARM", "code": "arm"},
    "priceSets": [],
    "config": {"storageSizeType": "gb", "memorySizeType": "mb", "ranges": {}},
    "zones": [],
}


def service_plan(**overrides: Any) -> Dict[str, Any]:
    """A service plan object as the API returns it, with ``overrides`` applied."""
    return {**SERVICE_PLAN, **overrides}


def get_service_plan(**overrides: Any) -> models.GetServicePlansResponse:
    """The response of GET /api/service-plans/{id}."""
    return models.GetServicePlansResponse.model_validate({"servicePlan": service_plan(**overrides)})


def list_service_plans(*plans: Dict[str, Any], total: Optional[int] = None) -> models.ListServicePlansResponse:
    """The response of GET /api/service-plans listing ``plans`` (built with ``service_plan()``); ``total`` overrides meta.total."""
    return models.ListServicePlansResponse.model_validate(
        {"servicePlans": list(plans), "meta": {"size": len(plans), "total": len(plans) if total is None else total, "offset": 0, "max": 100}}
    )


def list_provision_types(*codes: str) -> models.ListProvisionTypesResponse:
    """The response of GET /api/provision-types listing one provision type per code (ids from 100)."""
    types = [{"id": 100 + index, "name": code.upper(), "code": code} for index, code in enumerate(codes)]

    return models.ListProvisionTypesResponse.model_validate(
        {"provisionTypes": types, "meta": {"size": len(types), "total": len(types), "offset": 0, "max": 100}}
    )
# -- cloud affinity group -----------------------------------------------------
#
# The same object under /api/zones/{zoneId}/affinity-groups, which the cloud
# scope reads and writes as raw JSON (see CloudAffinityGroups): plain dicts
# shaped like the appliance's. A cloud's group carries the pool it was
# scoped to (Morpheus takes it; a cluster's is assigned) and the cloud as
# refType/refId.


def cloud_affinity_group(**overrides: Any) -> Dict[str, Any]:
    """A cloud affinity group as the API returns it, with ``overrides`` applied."""
    return {**AFFINITY_GROUP, "id": 6045, "name": "db-tier", "refType": "ComputeZone", "refId": 2, "pool": {"id": 15}, **overrides}


def cloud_affinity_group_listing(*groups: Dict[str, Any]) -> Dict[str, Any]:
    """The JSON of GET /api/zones/{zoneId}/affinity-groups listing ``groups`` (built with ``cloud_affinity_group()``)."""
    return {"affinityGroups": list(groups), "meta": {"size": len(groups), "total": len(groups), "offset": 0, "max": 100}}


# A tenant as GET /api/accounts/{id} returns it; overrides use the same camelCase keys.
TENANT: Dict[str, Any] = {
    "id": 2,
    "name": "Zodiac",
    "description": "A sub-tenant",
    "subdomain": "zodiac",
    "currency": "USD",
    "externalId": "ext-2",
    "customerNumber": "cust-2",
    "accountNumber": "acct-2",
    "accountName": "Zodiac Billing",
    "active": True,
    "master": False,
    "parent": {"id": 1, "name": "Master Tenant", "subdomain": "master"},
    "role": {"id": 3, "name": "Tenant Admin", "authority": "Tenant Admin", "description": None},
    "stats": {"instanceCount": 4, "userCount": 2},
    "dateCreated": "2025-10-31T17:47:38Z",
    "lastUpdated": "2025-11-01T08:00:00Z",
}


def tenant(**overrides: Any) -> Dict[str, Any]:
    """A tenant object as the API returns it, with ``overrides`` applied."""
    return {**TENANT, **overrides}


def get_tenant(**overrides: Any) -> models.GetTenantResponse:
    """The response of GET /api/accounts/{id}."""
    return models.GetTenantResponse.model_validate({"account": tenant(**overrides)})


def list_tenants(*tenants: Dict[str, Any]) -> models.ListTenantsResponse:
    """The response of GET /api/accounts listing ``tenants`` (built with ``tenant()``)."""
    return models.ListTenantsResponse.model_validate(
        {"accounts": list(tenants), "meta": {"size": len(tenants), "total": len(tenants), "offset": 0, "max": 100}}
    )


# A cluster layout as GET /api/library/cluster-layouts/{id} returns it; every
# attribute the module maps is set. Overrides use the same camelCase keys.
CLUSTER_LAYOUT: Dict[str, Any] = {
    "id": 449,
    "name": "HVM 1.3 Cluster on HVM/Ubuntu 24.04",
    "code": "mvm-1.3-ubuntu-24.04-cluster",
    "description": "An HVM cluster layout",
    "internalId": "internal-449",
    "clusterVersion": "1.3",
    "computeVersion": "24.04",
    "creatable": True,
    "enabled": True,
    "hasAutoScale": False,
    "hasConfig": True,
    "hasSettings": False,
    "installContainerRuntime": False,
    "memoryRequirement": 1073741824,
    "serverCount": 3,
    "sortOrder": 10,
    "labels": ["zeta", "alpha"],
    "dateCreated": "2025-10-31T17:47:38Z",
    "lastUpdated": "2025-11-01T08:00:00Z",
}


def cluster_layout(**overrides: Any) -> Dict[str, Any]:
    """A cluster layout object as the API returns it, with ``overrides`` applied."""
    return {**CLUSTER_LAYOUT, **overrides}


def get_cluster_layout(**overrides: Any) -> models.GetClusterLayoutResponse:
    """The response of GET /api/library/cluster-layouts/{id}."""
    return models.GetClusterLayoutResponse.model_validate({"layout": cluster_layout(**overrides)})


def list_cluster_layouts(*layouts: Dict[str, Any]) -> models.ListClusterLayoutsResponse:
    """The response of GET /api/library/cluster-layouts listing ``layouts`` (built with ``cluster_layout()``)."""
    return models.ListClusterLayoutsResponse.model_validate(
        {"layouts": list(layouts), "meta": {"size": len(layouts), "total": len(layouts), "offset": 0, "max": 100}}
    )


# A compute server as GET /api/servers/{id} returns it (the "server" object),
# every attribute the module maps set; overrides use the same camelCase keys.
COMPUTE_SERVER: Dict[str, Any] = {
    "id": 42,
    "uuid": "6a2b1c9e-0d3f-4e5a-8b7c-1d2e3f4a5b6c",
    "externalId": "vm-1042",
    "internalId": "i-42",
    "name": "web-01",
    "hostname": "web-01.example.com",
    "description": "a web server",
    "parentServer": {"id": 7, "name": "hvm-host-01"},
    "zone": {"id": 3, "name": "dublin"},
    "zoneId": 3,
    "siteId": 2,
    "plan": {"id": 11, "code": "small", "name": "Small"},
    "computeServerType": {"id": 5, "code": "mvmVm", "name": "HVM Instance", "managed": True},
    "instance": {"id": 99},
    "visibility": "private",
    "externalIp": "203.0.113.10",
    "internalIp": "10.0.0.10",
    "platform": "linux",
    "status": "provisioned",
    "powerState": "on",
    "agentInstalled": True,
    "guestAgentStatus": "connected",
    "maxMemory": 4294967296,
    "maxStorage": 42949672960,
    "labels": ["zeta", "alpha"],
}


def compute_server(**overrides: Any) -> Dict[str, Any]:
    """A compute server object as the API returns it, with ``overrides`` applied."""
    return {**COMPUTE_SERVER, **overrides}


def list_hosts(*servers: Dict[str, Any]) -> models.ListHostsResponse:
    """The response of GET /api/servers listing ``servers`` (built with ``compute_server()``)."""
    return models.ListHostsResponse.model_validate(
        {"servers": list(servers), "meta": {"size": len(servers), "total": len(servers), "offset": 0, "max": 100}}
    )


PLUGIN: Dict[str, Any] = {
    "id": 12,
    "name": "Infoblox",
    "code": "morpheus-infoblox-plugin",
    "description": "Infoblox IPAM and DNS",
    "version": "1.4.2",
    "author": "Morpheus",
    "websiteUrl": "https://example.com",
    "sourceCodeLocationUrl": "https://example.com/src",
    "issueTrackerUrl": "https://example.com/issues",
    "enabled": True,
    "valid": True,
    "hasValidUpdate": True,
    "isPrepackaged": True,
    "status": "loaded",
    "statusMessage": "ok",
    "dateCreated": "2026-01-01T00:00:00Z",
    "lastUpdated": "2026-01-02T00:00:00Z",
    "providers": [{"name": "Infoblox DNS", "type": "DNS"}, {"name": "Infoblox", "type": "IPAM"}],
    "config": {"url": "https://ipam", "password": "************", "passwordHash": "abc"},
}


def plugin(**overrides: Any) -> Dict[str, Any]:
    """A plugin object as GET /api/plugins/{id} returns it, with ``overrides`` applied."""
    return {**PLUGIN, **overrides}


# An OS type as GET /api/library/operating-systems/os-types/{id} returns it
# (the "osType" object), every attribute the module maps set; overrides use
# the same camelCase keys.
OS_TYPE: Dict[str, Any] = {
    "id": 7,
    "name": "debian 12 64-bit",
    "code": "debian.12.64",
    "description": "Debian 12",
    "platform": "linux",
    "owner": {"id": 1, "name": "System"},
    "category": "debian",
    "vendor": "debian",
    "osName": "debian",
    "osVersion": "12",
    "osCodename": "bookworm",
    "osFamily": "debian",
    "bitCount": 64,
    "cloudInitVersion": "22.4",
    "installAgent": True,
    "images": [
        {
            "id": 12,
            "virtualImageId": 340,
            "virtualImageName": "debian-12",
            "account": 1,
            "provisionType": 3,
            "computeZoneType": 4,
            "zone": 5,
        }
    ],
}


def os_type(**overrides: Any) -> Dict[str, Any]:
    """An OS type object as the API returns it, with ``overrides`` applied."""
    return {**OS_TYPE, **overrides}


def get_os_type(**overrides: Any) -> models.GetOsTypeResponse:
    """The response of GET /api/library/operating-systems/os-types/{id}."""
    return models.GetOsTypeResponse.model_validate({"osType": os_type(**overrides)})


def list_os_types(*os_types: Dict[str, Any]) -> models.ListOsTypesResponse:
    """The response of GET /api/library/operating-systems/os-types listing ``os_types`` (built with ``os_type()``)."""
    return models.ListOsTypesResponse.model_validate(
        {"osTypes": list(os_types), "meta": {"size": len(os_types), "total": len(os_types), "offset": 0, "max": 100}}
    )


def raw_error(status_code: int, method: str = "GET", path: str = "/") -> sdk_errors.SDKError:
    """The plain SDKError ``MorpheusModule.request_json()`` raises for a 4XX/5XX answer."""
    response = httpx.Response(status_code, json={"success": False}, request=httpx.Request(method, BASE_URL + path))

    return sdk_errors.SDKError(response.reason_phrase or "HTTP %d" % status_code, response)


# An instance type layout as GET /api/library/layouts/{id} returns it; every
# attribute the module maps is set. Overrides use the same camelCase keys.
INSTANCE_TYPE_LAYOUT: Dict[str, Any] = {
    "id": 1257,
    "name": "Single HVM VM",
    "code": "mvm-1.0-single",
    "description": "A single HVM virtual machine",
    "instanceVersion": "1.0",
    "sortOrder": 10,
    "instanceType": {"id": 42, "name": "HVM", "code": "mvm"},
}


def instance_type_layout(**overrides: Any) -> Dict[str, Any]:
    """An instance type layout object as the API returns it, with ``overrides`` applied."""
    return {**INSTANCE_TYPE_LAYOUT, **overrides}


def get_layout(**overrides: Any) -> models.GetLayoutResponse:
    """The response of GET /api/library/layouts/{id}."""
    return models.GetLayoutResponse.model_validate({"instanceTypeLayout": instance_type_layout(**overrides)})


def list_layouts(*layouts: Dict[str, Any]) -> models.ListLayoutsResponse:
    """The response of GET /api/library/layouts listing ``layouts`` (built with ``instance_type_layout()``)."""
    return models.ListLayoutsResponse.model_validate(
        {"instanceTypeLayouts": list(layouts), "meta": {"size": len(layouts), "total": len(layouts), "offset": 0, "max": 5000}}
    )


# -- datastores -------------------------------------------------------------------

# A cluster datastore as GET /api/data-stores/{id} returns it.
DATASTORE: Dict[str, Any] = {
    "id": 12,
    "name": "local",
    "type": "generic",
    "status": "online",
    "code": None,
    "visibility": "private",
    "active": True,
    "online": True,
    "storageSize": 107374182400,
    "freeSpace": 53687091200,
    "datastoreType": {"id": 3, "code": "kvm-local", "name": "Local"},
    "zone": {"id": 2},
    "owner": {"id": 1},
    "config": {},
    "refType": "ComputeServerGroup",
    "refId": 4,
    "locations": [{"refType": "ComputeServer", "refId": 9, "status": "provisioned"}],
}


def datastore(**overrides: Any) -> Dict[str, Any]:
    """A datastore object as the API returns it, with ``overrides`` applied."""
    return {**DATASTORE, **overrides}


def get_datastore(**overrides: Any) -> Dict[str, Any]:
    """The JSON of GET /api/data-stores/{id}, which the module reads raw (its SDK model rejects thin and legacy datastores)."""
    return {"datastore": datastore(**overrides)}


def list_datastores(*datastores: Dict[str, Any]) -> Dict[str, Any]:
    """The JSON of GET /api/data-stores listing ``datastores`` (built with ``datastore()``), which the module reads raw."""
    return {"datastores": list(datastores), "meta": {"size": len(datastores), "total": len(datastores), "offset": 0, "max": 100}}


def get_cluster_datastore(**overrides: Any) -> models.GetClusterDatastoreResponse:
    """The response of GET /api/clusters/{clusterId}/datastores/{id}: the owner's read, which carries the tenants and permissions."""
    return models.GetClusterDatastoreResponse.model_validate({"datastore": datastore(**overrides)})


def list_cluster_datastores(*datastores: Dict[str, Any]) -> models.ListClusterDatastoresResponse:
    """The response of GET /api/clusters/{clusterId}/datastores listing ``datastores`` (built with ``datastore()``)."""
    return models.ListClusterDatastoresResponse.model_validate(
        {"datastores": list(datastores), "meta": {"size": len(datastores), "total": len(datastores), "offset": 0, "max": 100}}
    )


LISTED_INSTANCE: Dict[str, Any] = {
    "id": 94,
    "uuid": "5f0c1c8e-6b8e-4f43-9d0e-0c6f3c1f2a94",
    "accountId": 1,
    "tenant": {"id": 1, "name": "Root"},
    "instanceType": {"id": 5, "code": "mvm", "category": "os", "name": "HVM", "image": "/assets/hvm.svg"},
    "group": {"id": 3, "name": "dev-group"},
    "cloud": {"id": 2, "name": "hvm", "type": "mvm"},
    "cluster": {"id": 4, "name": "Duck", "type": {"id": 7, "code": "mvm-cluster", "name": "HVM Cluster"}},
    "containers": [301],
    "servers": [201],
    "connectionInfo": [{"ip": "10.0.0.5", "name": "ssh", "port": 22}],
    "layout": {"id": 11, "name": "Single HVM", "provisionTypeId": 8, "provisionTypeCode": "kvm"},
    "plan": {"id": 21, "code": "kvm-vm-1024", "name": "1 CPU, 1GB Memory"},
    "name": "web-01",
    "displayName": "web-01",
    "description": "a web server",
    "environment": "dev",
    "labels": ["web"],
    "tags": [{"name": "team", "value": "infra"}],
    "maxMemory": 1073741824,
    "maxStorage": 10737418240,
    "maxCores": 1,
    "coresPerSocket": 1,
    "maxCpu": 1,
    "hourlyCost": 0.0123,
    "hourlyPrice": 0.0246,
    "dateCreated": "2026-03-04T05:06:07Z",
    "hostName": "web-01",
    "networkLevel": "container",
    "instanceContext": "dev",
    "locked": False,
    "status": "running",
    "isBusy": False,
    "createdBy": {"id": 1, "username": "admin"},
    "owner": {"id": 1, "username": "admin"},
}


def listed_instance(**overrides: Any) -> Dict[str, Any]:
    """An instance as GET /api/instances lists it, with ``overrides`` applied (ABSENT drops a key)."""
    return without_absent({**LISTED_INSTANCE, **overrides})


def list_instances(*instances: Dict[str, Any], total: Optional[int] = None) -> Dict[str, Any]:
    """The JSON of GET /api/instances listing ``instances`` (built with ``listed_instance()``), which the module reads raw."""
    return {"instances": list(instances), "meta": {"size": len(instances), "total": len(instances) if total is None else total, "offset": 0, "max": 1000}}
