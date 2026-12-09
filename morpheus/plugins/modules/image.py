#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: image
short_description: Manage Morpheus virtual images
version_added: 0.1.0
description:
  - Create, update or delete a virtual image in the HPE Morpheus library.
  - An existing image is located by O(id) when given, otherwise by O(name). Names
    are matched exactly and case-sensitively among the user-uploaded images the
    caller can see; when several images share the name the module fails and lists
    their ids, so select one by O(id). To rename an image select it by O(id).
  - Creating an image requires O(name) and O(image_type); updating or deleting one
    only needs O(id) or O(name).
  - When an image is created the module waits until Morpheus reports it V(Active)
    (polling every 5 seconds for up to 45 minutes), which with O(url) includes the
    appliance downloading the image. If the image fails, or the wait times out,
    the module fails and reports the id of the image it created so that it can be
    removed. Deleting an image likewise waits until the appliance no longer
    returns it.
  - Omitted arguments leave the corresponding attributes unchanged.
    The module sends only attributes that differ.
  - Set O(ssh_username), O(user_data), O(os_type_id), O(min_disk), O(labels)
    or O(tenant_ids) to V(null) to clear it. An empty string clears
    O(ssh_username) or O(user_data) too, and an empty list O(labels) or
    O(tenant_ids). V(0) is refused for O(os_type_id) and O(min_disk), since
    Morpheus would store the 0 rather than clear the attribute. O(min_ram) cannot be
    cleared (Morpheus ignores V(0) and rejects a clear), so the module refuses
    O(min_ram=0) and leaves a null alone.
  - O(min_ram) and O(min_disk) are in GB; the module converts them to and from
    the bytes the API stores.
  - O(tenant_ids), O(tags) and O(labels) are the complete lists the image must
    carry. O(labels) are compared case-insensitively because Morpheus may change
    their case.
  - O(description), O(image_type), O(storage_provider_id) and O(config_azure)
    cannot be changed on an existing image; the module fails rather than deleting
    and recreating the image. With O(state=absent) the same attributes guard the
    delete - when a supplied value does not match the image found, the module
    fails rather than delete a different image than the one described. O(url) is
    only used when the image is created; the API never returns it, so it is not
    compared with an existing image.
  - The API cannot report whether a stored SSH password matches, so
    O(ssh_password) is sent only when the image is created unless
    O(update_password=always).
  - Only the master tenant can make an image public; Morpheus silently stores
    V(private) for other tenants, so the module fails when a sub-tenant asks for
    O(visibility=public), and checks the stored visibility after every change.
author:
  - Hewlett Packard Enterprise (@HPE)
options:
  update_password:
    description:
      - V(on_create) sends O(ssh_password) only when the image is created.
      - V(always) also sends the supplied password on every run for an existing
        image. Sending a password always reports a change because the API cannot
        confirm its current value.
    type: str
    choices: [on_create, always]
    default: on_create
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.image_gen
attributes:
  check_mode:
    description: Predicts changes without modifying the appliance.
    support: full
  diff_mode:
    description: Shows changes, or predicted changes in check mode.
    support: full
notes:
  - The option documentation in the C(hpe.morpheus.image_gen) fragment and the
    RETURN block are generated from the Morpheus OpenAPI specification.
  - O(config_azure) applies to V(azure-reference) images only; Morpheus does not
    return it for other image types, and the module ignores it for them.
'''

EXAMPLES = r'''
- name: Ensure an Alpine cloud image is in the library
  hpe.morpheus.image:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: alpine-3.22
    image_type: qcow2
    url: https://dl-cdn.alpinelinux.org/alpine/v3.22/releases/cloud/generic_alpine-3.22.2-x86_64-bios-cloudinit-r0.qcow2
    storage_provider_id: 3
    os_type_id: 75
    ssh_username: alpine
    min_ram: 1
    min_disk: 20
    labels:
      - alpine
    state: present

- name: Rotate the image's SSH password
  hpe.morpheus.image:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: alpine-3.22
    ssh_password: "{{ alpine_password }}"
    update_password: always

- name: Clear the user data and the OS type
  hpe.morpheus.image:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: alpine-3.22
    user_data: null
    os_type_id: null

- name: Remove an image by id
  hpe.morpheus.image:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
    state: absent
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.image_gen.RETURN_DOC (a unit test keeps them in step). ansible-doc
# only reads string literals, so it cannot be referenced from the schema.
RETURN = r'''
image:
  description:
    - The image object.
  returned: success; null when state=absent and the object did not exist
  type: dict
  contains:
    auto_join_domain:
      description:
        - Auto Join Domain?
      returned: success
      type: bool
    cloud_init:
      description:
        - Cloud Init Enabled?
      returned: success
      type: bool
    config_azure:
      description:
        - Azure Reference Virtual Image Parameters
      returned: success
      type: dict
      contains:
        offer:
          description:
            - The name of the offer in the Azure Marketplace
          returned: success
          type: str
        publisher:
          description:
            - The name of the publisher in the Azure Marketplace
          returned: success
          type: str
        sku:
          description:
            - The name of the sku in the Azure Marketplace
          returned: success
          type: str
        version:
          description:
            - The name of the version in the Azure Marketplace
          returned: success
          type: str
    description:
      description:
        - A description for the virtual image
      returned: success
      type: str
    external_id:
      description:
        - No description available.
      returned: success
      type: str
    fips_enabled:
      description:
        - FIPS enabled?
      returned: success
      type: bool
    force_customization:
      description:
        - Force Guest Customization?
      returned: success
      type: bool
    id:
      description:
        - No description available.
      returned: success
      type: int
    image_type:
      description:
        - Code of image type. eg. vmware, ami, etc.
      returned: success
      type: str
    install_agent:
      description:
        - Install Agent?
      returned: success
      type: bool
    labels:
      description:
        - Array of label strings, can be used for filtering.
      returned: success
      type: list
      elements: str
    min_disk:
      description:
        - Minimal required amount of disk space for provisioning in GB
      returned: success
      type: int
    min_ram:
      description:
        - Minimal required amount of RAM for provisioning in GB
      returned: success
      type: int
    name:
      description:
        - A name for the virtual image
      returned: success
      type: str
    os_type_id:
      description:
        - ID of the OS Type
      returned: success
      type: int
    owner_id:
      description:
        - ID of the user which created this image
      returned: success
      type: int
    raw_size:
      description:
        - Size of image in bytes
      returned: success
      type: int
    ssh_username:
      description:
        - SSH Username
      returned: success
      type: str
    storage_provider_id:
      description:
        - ID of the storage provider where the image will be uploaded
      returned: success
      type: int
    sysprep:
      description:
        - Sysprep Enabled?
      returned: success
      type: bool
    system_image:
      description:
        - Is created by system?
      returned: success
      type: bool
    tags:
      description:
        - Metadata tags, Array of objects having a name and value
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
    tenant_ids:
      description:
        - List of tenant IDs
      returned: success
      type: list
      elements: int
    trial_version:
      description:
        - Trial Version
      returned: success
      type: bool
    uefi:
      description:
        - UEFI enabled?
      returned: success
      type: bool
    url:
      description:
        - Image File URL, a virtual image file will be created by fetching the specified URL
      returned: success
      type: str
    user_data:
      description:
        - Cloud-Init User Data, a bash script
      returned: success
      type: str
    virtio_supported:
      description:
        - VirtIO Drivers Loaded?
      returned: success
      type: bool
    visibility:
      description:
        - private or public. Setting "public" requires the master tenant.
      returned: success
      type: str
    vm_tools_installed:
      description:
        - VM Tools Installed?
      returned: success
      type: bool
'''

import time
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Set, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_image import GB, azure_config, bytes_to_gb
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import image_gen as schema

if TYPE_CHECKING:
    # Type checking only: lets pyright verify every SDK attribute used below.
    from openapi import models as sdk_models
    from openapi.library import Library

ImageModel = schema.ImageModel

# The provider's conventions (create.go, delete.go): poll every 5 seconds for
# up to 45 minutes.
POLL_INTERVAL = 5
POLL_TIMEOUT = 45 * 60

# Image statuses (the provider's image.go); Saving, Converting and Downloading
# are transient.
READY_STATUSES = ["Active"]
FAILED_STATUSES = ["Failed", "Error"]

# Every generated argument is in exactly one of UPDATABLE_FIELDS and
# NOT_UPDATABLE (a unit test checks it), so a regenerated schema with a new
# attribute fails until someone decides how the module manages it.

# Compared against the existing image; the differing ones are sent in the PUT.
UPDATABLE_FIELDS = [
    "auto_join_domain",
    "cloud_init",
    "fips_enabled",
    "force_customization",
    "install_agent",
    "labels",
    "min_disk",
    "min_ram",
    "name",
    "os_type_id",
    "ssh_username",
    "sysprep",
    "tags",
    "tenant_ids",
    "trial_version",
    "uefi",
    "user_data",
    "virtio_supported",
    "visibility",
    "vm_tools_installed",
]

# Arguments never sent in an update, and why.
NOT_UPDATABLE: Dict[str, str] = {
    "id": "the selector; ids are assigned by the API",
    "state": "module control, not an image attribute",
    "ssh_password": "write-only; re-sent only with update_password=always",
    "description": "immutable: the API does not update it; a change fails",
    "image_type": "immutable; a change fails",
    "storage_provider_id": "immutable: the API ignores it on update; a change fails",
    "url": "immutable and never returned, so it cannot be compared; used on create only",
    "config_azure": "immutable Azure marketplace reference, read back for azure-reference images only; a change fails",
}

# Nullable attributes: a null in the playbook clears them. The clear goes out
# as an explicit JSON null (min_disk, os_type_id, ssh_username, user_data) or
# as an empty list (labels, tenant_ids). The strings take the empty string
# as the clear's alias too, and the lists the empty list; the integers refuse
# a 0 (Morpheus would store it, not clear the attribute).
CLEARABLE_STRINGS = ["ssh_username", "user_data"]
CLEARABLE_INTS = ["min_disk", "os_type_id"]
CLEARABLE_LISTS = ["labels", "tenant_ids"]
CLEARABLE = CLEARABLE_STRINGS + CLEARABLE_INTS + CLEARABLE_LISTS

LIST_FIELDS = ["labels", "tags", "tenant_ids"]

# Attribute -> field of the SDK's create request model
# (AddVirtualImageVirtualImageRequest; the wire key is the field's alias).
# Values are converted by create_value().
CREATE_KEYS: Dict[str, str] = {
    "auto_join_domain": "is_auto_join_domain",
    "cloud_init": "is_cloud_init",
    "config_azure": "config",
    "description": "description",
    "fips_enabled": "fips_enabled",
    "force_customization": "is_force_customization",
    "image_type": "image_type",
    "install_agent": "install_agent",
    "labels": "labels",
    "min_disk": "min_disk",  # minDisk, in bytes
    "min_ram": "min_ram",  # minRam, in bytes
    "name": "name",
    "os_type_id": "os_type",  # osType: a bare id, not an object
    "ssh_password": "ssh_password",
    "ssh_username": "ssh_username",
    "storage_provider_id": "storage_provider",  # storageProvider: {"id": ...}
    "sysprep": "is_sysprep",
    "tags": "tags",
    "tenant_ids": "accounts",  # a plain list of tenant ids
    "trial_version": "trial_version",
    "uefi": "uefi",
    "url": "url",
    "user_data": "user_data",
    "virtio_supported": "virtio_supported",
    "visibility": "visibility",
    "vm_tools_installed": "vm_tools_installed",
}

# Attribute -> field of the SDK's update request model
# (UpdateVirtualImageVirtualImageRequest). Only min_ram differs from the
# create: the update takes minRamGB in GB where the create takes minRam in
# bytes (the provider's create.go and update.go).
UPDATE_KEYS: Dict[str, str] = {name: "min_ram_gb" if name == "min_ram" else CREATE_KEYS[name] for name in UPDATABLE_FIELDS}

# Bound kinds check_constraints() enforces.
CONSTRAINT_KINDS = ("min", "max", "min_length", "max_length")


def check_constraints(params: Dict[str, Any], constraints: Dict[str, Dict[str, Any]]) -> List[str]:
    """Violations of the schema's CONSTRAINTS by the arguments that are set.

    Generic over the bound kinds the generator emits, so a regenerated schema
    with new bounds keeps being enforced; an unknown kind is reported rather
    than silently ignored.
    """
    problems: List[str] = []

    for name, rules in sorted(constraints.items()):
        value = params.get(name)

        if value is None:
            continue

        for kind, bound in rules.items():
            if kind == "min" and value < bound:
                problems.append("%s must be at least %s, got %s" % (name, bound, value))
            elif kind == "max" and value > bound:
                problems.append("%s must be at most %s, got %s" % (name, bound, value))
            elif kind == "min_length" and len(value) < bound:
                problems.append("%s must be at least %s long" % (name, bound))
            elif kind == "max_length" and len(value) > bound:
                problems.append("%s must be at most %s long" % (name, bound))
            elif kind not in CONSTRAINT_KINDS:
                problems.append("%s: the generated schema has an unsupported constraint %r" % (name, kind))

    return problems


def normalize_desired(desired: ImageModel) -> ImageModel:
    """Turn the empty string -- the clear's alias on a string -- into None and sort the tenant ids."""
    for name in CLEARABLE_STRINGS:
        if getattr(desired, name) == "":
            setattr(desired, name, None)

    if desired.description == "":
        desired.description = None

    if desired.tenant_ids is not None:
        desired.tenant_ids = sorted(set(desired.tenant_ids))

    return desired


def same_value(name: str, desired: Any, current: Any) -> bool:
    """Whether a desired attribute value matches the appliance's."""
    if name == "labels":
        # Morpheus may re-case labels.
        return sorted({v.casefold() for v in desired or []}) == sorted({v.casefold() for v in current or []})
    if name == "tenant_ids":
        return set(desired or []) == set(current or [])
    if name == "tags":
        return tag_set(desired) == tag_set(current)

    return desired == current


def tag_set(tags: Optional[List[Any]]) -> Set[Tuple[Any, Any]]:
    return {(t.name, t.value) for t in tags or []}


def tags_payload(tags: List[Any]) -> List[Dict[str, Any]]:
    return [{"name": t.name, "value": t.value} for t in tags]


def create_value(name: str, value: Any) -> Any:
    """The create-request value of an attribute."""
    if name in ("min_ram", "min_disk"):
        return value * GB
    if name == "storage_provider_id":
        return {"id": value}
    if name == "tags":
        return tags_payload(value)
    if name == "config_azure":
        return value.to_dict()

    return value


def update_value(name: str, value: Any) -> Any:
    """The update-request value of an attribute; None (a clear) stays an explicit null."""
    if value is None:
        return [] if name in LIST_FIELDS else None
    if name == "min_disk":
        return value * GB
    if name == "tags":
        return tags_payload(value)

    return value


def create_request(fields: Dict[str, Any]) -> sdk_models.AddVirtualImageRequest:
    """The typed create request for a set of create-model fields."""
    # Imported on use: MorpheusModule reports a missing SDK before any call.
    from openapi import models as request_models

    return request_models.AddVirtualImageRequest.model_validate({"virtual_image": fields})


def update_body(changes: Dict[str, Any], password: Optional[str]) -> Dict[str, Any]:
    """The PUT body (wire keys) for the changed attributes and an optional password re-send.

    Validated through the SDK's update model, then dumped with
    exclude_unset: the model's own serialiser emits its spec defaults
    (isCloudInit and installAgent false, visibility private, ...) for every
    field the request leaves out, which would reset them on each partial
    update. A field set to None still serialises as an explicit JSON null.
    """
    fields: Dict[str, Any] = {UPDATE_KEYS[name]: update_value(name, value) for name, value in changes.items()}

    if password is not None:
        fields["ssh_password"] = password

    from openapi import models as request_models

    model = request_models.UpdateVirtualImageVirtualImageRequest.model_validate(fields)

    return {"virtualImage": model.model_dump(mode="json", by_alias=True, exclude_unset=True)}


def image_from_api(api: sdk_models.GetVirtualImageVirtualImage, labels_as: Optional[List[str]] = None) -> ImageModel:
    """Map the SDK's virtual image model to the generated ImageModel, sizes in GB.

    Labels matching ``labels_as`` regardless of case are reported in that
    casing, as the provider does, so a re-cased label is stable.
    """
    os_type = unset_to_none(api.os_type)
    storage = unset_to_none(api.storage_provider)

    azure = azure_config(api.image_type, api.config)
    config_azure = schema.ImageConfigAzureModel(**azure) if azure is not None else None

    labels = list(api.labels or [])
    if labels_as:
        casing = {label.casefold(): label for label in labels_as}
        labels = [casing.get(label.casefold(), label) for label in labels]

    return ImageModel(
        id=api.id,
        name=api.name,
        description=unset_to_none(api.description),
        image_type=api.image_type,
        labels=labels,
        auto_join_domain=flag(api.is_auto_join_domain),
        cloud_init=flag(api.is_cloud_init),
        config_azure=config_azure,
        external_id=unset_to_none(api.external_id),
        fips_enabled=flag(api.fips_enabled),
        force_customization=flag(api.is_force_customization),
        install_agent=flag(api.install_agent),
        min_disk=bytes_to_gb(api.min_disk),
        min_ram=bytes_to_gb(api.min_ram),
        os_type_id=os_type.id if os_type is not None else None,
        owner_id=unset_to_none(api.owner_id),
        raw_size=unset_to_none(api.raw_size),
        ssh_username=unset_to_none(api.ssh_username),
        storage_provider_id=storage.id if storage is not None else None,
        sysprep=flag(api.is_sysprep),
        system_image=flag(api.system_image),
        tags=[schema.ImageTagsModel(name=t.name, value=t.value) for t in api.tags or []],
        tenant_ids=sorted(a.id for a in api.accounts or [] if a.id is not None),
        trial_version=flag(api.trial_version),
        uefi=flag(unset_to_none(api.uefi)),
        user_data=unset_to_none(api.user_data),
        virtio_supported=flag(api.virtio_supported),
        visibility=api.visibility,
        vm_tools_installed=flag(api.vm_tools_installed),
    )


def image_result(image: ImageModel) -> Dict[str, Any]:
    """The RETURN payload: every attribute the API reports, never the write-only ones."""
    data = image.to_dict(omit_none=False)

    for name in schema.WRITE_ONLY_FIELDS:
        data.pop(name, None)

    return data


class ImageManager:
    def __init__(self, module: MorpheusModule) -> None:
        self.module = module
        self.params = module.params

        # The schema's CONSTRAINTS (min_ram/min_disk >= 0, MORPH-11809): the
        # API accepts a negative size and the UI shows it as "N/A".
        problems = check_constraints(module.params, schema.CONSTRAINTS)
        if problems:
            module.fail_json(msg="; ".join(problems))

        if module.params.get("min_ram") == 0:
            module.fail_json(
                msg="min_ram cannot be 0: Morpheus ignores a zero minimum memory and answers a clear (null) "
                "with a server error; omit min_ram to leave it unchanged"
            )

        module.refuse_zero(CLEARABLE_INTS)
        self.desired = normalize_desired(ImageModel.from_dict(module.params))
        module.clear_lists(self.desired, CLEARABLE_LISTS)

    @property
    def library(self) -> Library:
        return self.module.sdk.library

    def is_set(self, name: str) -> bool:
        """True when the task's value for the argument is to be applied: a value, or a null on a clearable attribute."""
        return self.module.supplied(name, clearable=name in CLEARABLE)

    # -- lookup -------------------------------------------------------------

    def find(self) -> Optional[sdk_models.GetVirtualImageVirtualImage]:
        """Return the SDK model of the targeted image, or None."""
        if self.params.get("id") is not None:
            return self.find_by_id(self.params["id"])

        return self.find_by_name(self.params["name"])

    def find_by_id(self, image_id: int) -> Optional[sdk_models.GetVirtualImageVirtualImage]:
        try:
            response = self.library.get_virtual_image(virtual_image_id=image_id)
        except Exception as err:  # noqa: BLE001 - anything but a 404 is re-raised through api_call
            if self.module.is_not_found(err):
                return None

            with self.module.api_call("reading image %s" % image_id):
                raise

        return self.image_object(response, image_id)

    def get(self, image_id: int) -> sdk_models.GetVirtualImageVirtualImage:
        """Return the SDK model of an image that is known to exist."""
        with self.module.api_call("reading image %s" % image_id):
            response = self.library.get_virtual_image(virtual_image_id=image_id)

        return self.image_object(response, image_id)

    def image_object(self, response: sdk_models.GetVirtualImageResponse, image_id: int) -> sdk_models.GetVirtualImageVirtualImage:
        if response.virtual_image is None:
            self.module.fail_json(msg="reading image %s: the API returned no image object" % image_id)

        return response.virtual_image

    def find_by_name(self, name: str) -> Optional[sdk_models.GetVirtualImageVirtualImage]:
        # The API matches the name with a SQL ilike (case-insensitive, with
        # wildcards), so walk every page and keep the exact matches.
        #
        # filter_type is pinned rather than left to the generated default so
        # that the documented contract -- matching among the user-uploaded
        # images the caller can see -- lives here and not in the SDK. The
        # appliance falls back to exactly this (userUploaded == true) when the
        # parameter is omitted or unrecognised, and every image created
        # through this API is user-uploaded, so the pin can never hide the
        # module's own creations; what it prevents is an SDK regeneration
        # (after a spec default change) silently widening name matches to the
        # caller's synced images.
        matches: List[int] = []
        offset = 0

        while True:
            with self.module.api_call("looking up image %r" % name):
                response = self.library.list_virtual_images(name=name, filter_type="User", max=100, offset=offset)

            rows = response.virtual_images or []
            matches.extend(row.id for row in rows if row.name == name and row.id is not None)

            total = response.meta.total if response.meta is not None and response.meta.total is not None else 0
            offset += len(rows)

            if not rows or offset >= total:
                break

        if not matches:
            return None

        if len(matches) > 1:
            self.module.fail_json(msg="looking up image %r: %d images match; use id to select one" % (name, len(matches)), ids=matches)

        # The list entry is a summary; fetch the full object.
        return self.get(matches[0])

    # -- tenancy ------------------------------------------------------------

    def check_visibility_allowed(self, what: str) -> None:
        """Fail before changing anything when a sub-tenant asks for visibility=public (MORPH-16419).

        Morpheus silently stores "private" for them. Fails open, with a
        warning, when the caller's tenancy cannot be determined; the stored
        visibility is checked again after the change.
        """
        if self.desired.visibility != "public":
            return

        try:
            whoami = self.module.sdk.authentication.whoami()
        except Exception as err:  # noqa: BLE001 - an API failure fails open; anything else propagates
            if not self.module.is_api_error(err):
                raise

            self.module.warn("%s: could not determine whether the tenant is the master tenant (%s); visibility will be checked after the change" % (what, err))
            return

        # isMasterAccount is only serialised when true.
        if not unset_to_none(whoami.is_master_account):
            self.module.fail_json(
                msg="%s: visibility 'public' requires the master tenant; Morpheus silently stores 'private' for "
                "sub-tenant users. Set visibility: private or run as a master-tenant user" % what
            )

    def check_visibility_applied(self, what: str, current: ImageModel) -> None:
        if self.desired.visibility is not None and current.visibility != self.desired.visibility:
            self.module.fail_json(
                msg="%s: visibility %r was requested but Morpheus stored %r ('public' requires the master tenant)"
                % (what, self.desired.visibility, current.visibility),
                image=image_result(current),
            )

    # -- comparison ---------------------------------------------------------

    def refuse_immutable_changes(self, current: ImageModel, consequence: str) -> None:
        """Fail when the playbook sets an immutable attribute the existing image contradicts.

        On an update the mismatch is a change the API cannot apply; with
        state=absent it means the selector found a different image than the
        playbook describes, and the guard keeps that image from being deleted.
        ``consequence`` finishes the failure message for the caller's context.
        """
        for name in ("description", "image_type", "storage_provider_id"):
            if not self.is_set(name):
                continue

            want = getattr(self.desired, name)
            have = getattr(current, name)

            if want != have:
                self.module.fail_json(
                    msg="image %r: %s cannot be changed on an existing image (%r -> %r); %s" % (current.name, name, have, want, consequence),
                    image=image_result(current),
                )

        if self.desired.config_azure is None:
            return

        if current.image_type != "azure-reference":
            self.module.warn("config_azure applies to azure-reference images only; ignored for this %r image" % current.image_type)
            return

        if self.desired.config_azure != current.config_azure:
            self.module.fail_json(
                msg="image %r: config_azure cannot be changed on an existing image; %s" % (current.name, consequence),
                image=image_result(current),
            )

    def changes(self, current: ImageModel) -> Dict[str, Any]:
        """Updatable attributes the playbook sets to a value different from the appliance."""
        changed: Dict[str, Any] = {}

        for name in UPDATABLE_FIELDS:
            if not self.is_set(name):
                continue

            want = getattr(self.desired, name)

            if not same_value(name, want, getattr(current, name)):
                changed[name] = want

        return changed

    def password_update(self) -> Optional[str]:
        if self.params["update_password"] != "always":
            return None

        return self.desired.ssh_password

    def create_fields(self) -> Dict[str, Any]:
        """The create-model fields for the desired image."""
        d = self.desired
        fields: Dict[str, Any] = {}

        for name, key in CREATE_KEYS.items():
            value = getattr(d, name)

            if value is None or (name in LIST_FIELDS and value == []):
                continue

            if name == "config_azure" and d.image_type != "azure-reference":
                self.module.warn("config_azure applies to azure-reference images only; not sent for a %r image" % d.image_type)
                continue

            fields[key] = create_value(name, value)

        return fields

    # -- state handlers -----------------------------------------------------

    def ensure_present(self) -> Dict[str, Any]:
        api_image = self.find()

        if api_image is None:
            if self.params.get("id") is not None:
                self.module.fail_json(msg="image %s not found; omit id to create a new image" % self.params["id"])

            return self.create()

        current = image_from_api(api_image, self.desired.labels)
        what = "updating image %r" % current.name

        self.refuse_immutable_changes(current, "delete and recreate the image to change it")

        changes = self.changes(current)
        password = self.password_update()

        if not changes and password is None:
            return {"changed": False, "image": image_result(current)}

        if "visibility" in changes:
            self.check_visibility_allowed(what)

        # changes carries ImageTagsModel instances for tags, which from_dict
        # cannot take (it expects plain dicts); after.tags is set from the
        # models right below, so leave tags out of the merge.
        merged = {**current.to_dict(omit_none=False), **changes}
        merged.pop("tags", None)
        after = ImageModel.from_dict(merged)
        after.tags = self.desired.tags if "tags" in changes else current.tags
        after.config_azure = current.config_azure
        for name in LIST_FIELDS:
            if getattr(after, name) is None:
                setattr(after, name, [])

        before_result = image_result(current)
        after_result = image_result(after)

        if password is not None:
            before_result["ssh_password"] = "<unknown>"
            after_result["ssh_password"] = "<updated>"

        diff = {"before": before_result, "after": after_result}

        if self.module.check_mode:
            return {"changed": True, "image": image_result(after), "diff": diff}

        image_id = current.id

        if image_id is None:
            self.module.fail_json(msg="%s: the API returned an image without an id" % what)

        # Not update_virtual_image(): its request model fills its spec
        # defaults into every field the update leaves out (see update_body).
        with self.module.api_call(what):
            self.module.request_json("PUT", "/api/virtual-images/%d" % image_id, body=update_body(changes, password))

        updated = image_from_api(self.get(image_id), self.desired.labels)
        self.check_visibility_applied(what, updated)

        return {"changed": True, "image": image_result(updated), "diff": diff}

    def create(self) -> Dict[str, Any]:
        what = "creating image %r" % self.desired.name
        self.module.validate_create(self.desired.to_dict(), what)
        self.module.apply_create_defaults(self.desired)
        self.check_visibility_allowed(what)

        after = ImageModel.from_dict(self.desired.to_dict())
        for name in LIST_FIELDS:
            if getattr(after, name) is None:
                setattr(after, name, [])
        # What the read-back reports (image_from_api): the object for an
        # azure-reference image, its keys null when none were given; null
        # for any other type.
        if after.image_type != "azure-reference":
            after.config_azure = None
        elif after.config_azure is None:
            after.config_azure = schema.ImageConfigAzureModel()
        # url is create-only and the read-back never reports it; predict what
        # a real run returns (the documented RETURN carries it as null).
        after.url = None
        diff = {"before": None, "after": image_result(after)}

        if self.module.check_mode:
            return {"changed": True, "image": image_result(after), "diff": diff}

        request = create_request(self.create_fields())

        with self.module.api_call(what):
            response = self.library.add_virtual_image(request=request)

        created_id = response.virtual_image.id if response.virtual_image is not None else None

        if created_id is None:
            self.module.fail_json(msg="%s: the API returned no image id" % what, response=response.model_dump(mode="json"))

        created = image_from_api(self.wait_until_ready(created_id, what), self.desired.labels)
        self.check_visibility_applied(what, created)

        return {"changed": True, "image": image_result(created), "diff": {"before": None, "after": image_result(created)}}

    def poll(self, check: Callable[[], Tuple[bool, Any]]) -> Tuple[bool, Any]:
        """Call check() every POLL_INTERVAL seconds until it reports done or POLL_TIMEOUT passes."""
        deadline = time.monotonic() + POLL_TIMEOUT

        while True:
            done, value = check()

            if done or time.monotonic() >= deadline:
                return done, value

            time.sleep(POLL_INTERVAL)

    def wait_until_ready(self, image_id: int, what: str) -> sdk_models.GetVirtualImageVirtualImage:
        """Wait for a new image to become Active; on failure report its id so it can be removed."""

        def check() -> Tuple[bool, sdk_models.GetVirtualImageVirtualImage]:
            api = self.find_by_id(image_id)

            if api is None:
                self.module.fail_json(msg="%s: image %s disappeared while waiting for it to become Active" % (what, image_id), image={"id": image_id})

            status = api.status or ""

            if status in FAILED_STATUSES:
                self.module.fail_json(
                    msg="%s: image %s reached status %r; it was created with id %s, remove it before retrying" % (what, image_id, status, image_id),
                    image=image_result(image_from_api(api, self.desired.labels)),
                )

            return status in READY_STATUSES, api

        done, api = self.poll(check)

        if not done:
            self.module.fail_json(
                msg="%s: image %s did not become Active within %d minutes (status %r); it was created with id %s"
                % (what, image_id, POLL_TIMEOUT // 60, api.status, image_id),
                image=image_result(image_from_api(api, self.desired.labels)),
            )

        return api

    def ensure_absent(self) -> Dict[str, Any]:
        api_image = self.find()

        if api_image is None:
            return {"changed": False, "image": None}

        current = image_from_api(api_image, self.desired.labels)

        # The immutable attributes guard the delete, as the user and cloud
        # modules' tenant_id does: they can never legitimately differ, so a
        # mismatch means the selector found a different image than the
        # playbook describes, and deleting it would destroy an image the play
        # never named.
        self.refuse_immutable_changes(current, "it was not deleted")

        diff = {"before": image_result(current), "after": None}

        if self.module.check_mode:
            return {"changed": True, "image": image_result(current), "diff": diff}

        image_id = current.id

        if image_id is None:
            self.module.fail_json(msg="deleting image %r: the API returned an image without an id" % current.name)

        try:
            self.library.remove_virtual_image(virtual_image_id=image_id)
        except Exception as err:  # noqa: BLE001 - a 404 means it is already gone; anything else is reported
            if not self.module.is_not_found(err):
                with self.module.api_call("deleting image %s" % image_id):
                    raise

        # The appliance removes the image asynchronously.
        done, dummy = self.poll(lambda: (self.find_by_id(image_id) is None, None))

        if not done:
            self.module.fail_json(msg="deleting image %s: the appliance still returns it after %d minutes" % (image_id, POLL_TIMEOUT // 60))

        return {"changed": True, "image": image_result(current), "diff": diff}


def main() -> None:
    module = MorpheusModule(
        schema,
        extra_argument_spec={
            # A mode, not a secret: no_log is set explicitly so Ansible's
            # "*password*" heuristic does not warn.
            "update_password": {"type": "str", "choices": ["on_create", "always"], "default": "on_create", "no_log": False},
        },
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    manager = ImageManager(module)

    if module.params["state"] == "absent":
        result = manager.ensure_absent()
    else:
        result = manager.ensure_present()

    module.exit_json(**result)


if __name__ == "__main__":
    main()
