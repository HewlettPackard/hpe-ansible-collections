# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Canned Morpheus API payloads for the unit tests.

The unit tests mock the SDK client (see ``conftest.py``): each test wires the
responses the mocked methods return and asserts the calls the module makes.
The helpers here build those responses as the SDK's own response models, from
the JSON the appliance would have sent (camelCase keys, as the API returns
them), and the exceptions the SDK raises for error responses. They hold no
state and implement no behaviour.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import httpx
from openapi import errors as sdk_errors
from openapi import models

TOKEN = "test-token"
BASE_URL = "https://morpheus.test"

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


def update_user(**overrides: Any) -> models.UpdateUserResponse:
    """The response of PUT /api/users/{id}."""
    return models.UpdateUserResponse.model_validate({"success": True, "user": user(**overrides)})


def delete_user() -> models.DeleteUserResponse:
    """The response of DELETE /api/users/{id}."""
    return models.DeleteUserResponse.model_validate({"success": True})


def access_token(token: str = TOKEN) -> models.GetAccessTokenResponse:
    """The response of POST /oauth/token."""
    return models.GetAccessTokenResponse.model_validate(
        {"access_token": token, "token_type": "bearer", "expires_in": 3600, "scope": "write"}
    )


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


def transport_error(err: httpx.HTTPError, method: str = "GET", path: str = "/") -> httpx.HTTPError:
    """A transport failure as httpx raises it from inside the SDK: with the request attached."""
    err.request = httpx.Request(method, BASE_URL + path)

    return err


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


def whoami(is_master_account: bool = True) -> models.WhoamiResponse:
    """The response of GET /api/whoami, as far as the modules read it."""
    return models.WhoamiResponse.model_validate(
        {"user": {"id": 1, "accountId": 1, "username": "admin"}, "isMasterAccount": is_master_account}
    )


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
    """The response of GET /api/virtual-images/{id}."""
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


def add_group(**overrides: Any) -> models.AddGroupsResponse:
    """The response of POST /api/groups."""
    return models.AddGroupsResponse.model_validate({"success": True, "group": group(**overrides)})


def update_group(**overrides: Any) -> models.UpdateGroupsResponse:
    """The response of PUT /api/groups/{id}."""
    return models.UpdateGroupsResponse.model_validate({"success": True, "group": group(**overrides)})


def update_group_zones() -> models.UpdateGroupsZonesResponse:
    """The response of PUT /api/groups/{id}/update-zones."""
    return models.UpdateGroupsZonesResponse.model_validate({"success": True})


def remove_group() -> models.RemoveGroupsResponse:
    """The response of DELETE /api/groups/{id}."""
    return models.RemoveGroupsResponse.model_validate({"success": True})
