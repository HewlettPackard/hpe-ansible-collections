#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: image_info
short_description: Look up a Morpheus virtual image
version_added: 0.1.0
description:
  - Look up one virtual image in HPE Morpheus by O(id) or by O(name) and
    return it.
  - Exactly one of O(id) or O(name) must be given. O(image_type) narrows a
    name lookup and requires O(name).
  - Image names are matched case-insensitively, as the API matches them
    (an exact, case-insensitive comparison; the SQL wildcards C(%) and C(_)
    in O(name) are passed through to the API). Image names are not unique;
    when several images share a name, give O(image_type) to tell them
    apart, or select one by O(id).
  - O(image_type) is matched exactly. The API treats some image types as
    aliases (V(vmware) also matches V(ovf) and V(vmdk), V(virtualbox) also
    matches V(vdi)); the module keeps only images of exactly the type given,
    as the Terraform data source does.
  - The task fails when no image matches, or when more than one image
    matches (the failure lists their C(ids); select one by O(id)).
  - A name lookup reads one page of matches (100); a wildcard or a name
    shared by more images than that fails the lookup and asks for O(id).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.image_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.image_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
  - The image is returned as the API reports it, except that C(min_ram) and
    C(min_disk) are converted from bytes to whole GB (C(raw_size) stays in
    bytes), C(config_azure) is reported for V(azure-reference) images only,
    the image's accounts are reported as C(tenants), and every boolean is
    reported as V(true) or V(false) — one the API leaves unset is V(false),
    as the Terraform provider reports it.
  - C(tenants) and C(tags) are reported to the master tenant and to the
    image's owner; for any other tenant the API leaves them out, and the
    module reports them empty.
  - A name lookup considers user-uploaded images only (the API's default
    C(filterType=User)), as the Terraform data source does; an image synced
    from a cloud, or a system image, is found by O(id).
'''

EXAMPLES = r'''
- name: Look up an image by name
  hpe.morpheus.image_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: alpine-3.22
  register: img

- name: Tell two images of the same name apart by type
  hpe.morpheus.image_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: alpine-3.22
    image_type: qcow2

- name: Look up an image by id
  hpe.morpheus.image_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 42
'''

RETURN = r'''
image:
  description:
    - The image object.
  returned: success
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
    console_keymap:
      description:
        - No description available.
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
        - Minimum required disk size in GB
      returned: success
      type: int
    min_ram:
      description:
        - Minimum required RAM in GB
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
        - Owner of the image
      returned: success
      type: int
    raw_size:
      description:
        - Size of image in bytes
      returned: success
      type: int
    ssh_key:
      description:
        - SSH Key
      returned: success
      type: str
    ssh_username:
      description:
        - SSH Username
      returned: success
      type: str
    status:
      description:
        - No description available.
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
    tenants:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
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
    trial_version:
      description:
        - Is Trial Version?
      returned: success
      type: bool
    uefi:
      description:
        - UEFI enabled?
      returned: success
      type: bool
    user_data:
      description:
        - Cloud-Init User Data, a bash script
      returned: success
      type: str
    user_defined:
      description:
        - Is defined by an user?
      returned: success
      type: bool
    user_uploaded:
      description:
        - Is uploaded by an user?
      returned: success
      type: bool
    virtio_supported:
      description:
        - VirtIO Drivers Loaded?
      returned: success
      type: bool
    visibility:
      description:
        - private or public
      returned: success
      type: str
    vm_tools_installed:
      description:
        - VM Tools Installed?
      returned: success
      type: bool
'''

from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_image import azure_config, bytes_to_gb
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import image_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.library import Library

ImageModel = schema.ImageModel


def image_from_api(api: sdk_models.GetVirtualImageVirtualImage) -> ImageModel:
    """Map the SDK's virtual image to the generated ImageModel, as the data source's parseAsData does.

    Sizes in GB (rounded down) from the API's bytes, raw_size stays in bytes,
    config_azure for azure-reference images only, the accounts as tenants.
    """
    os_type = unset_to_none(api.os_type)
    storage = unset_to_none(api.storage_provider)

    azure = azure_config(api.image_type, api.config)
    config_azure = schema.ImageConfigAzureModel(**azure) if azure is not None else None

    return ImageModel(
        auto_join_domain=flag(api.is_auto_join_domain),
        cloud_init=flag(api.is_cloud_init),
        config_azure=config_azure,
        console_keymap=unset_to_none(api.console_keymap),
        description=unset_to_none(api.description),
        external_id=unset_to_none(api.external_id),
        fips_enabled=flag(api.fips_enabled),
        force_customization=flag(api.is_force_customization),
        id=api.id,
        image_type=api.image_type,
        install_agent=flag(api.install_agent),
        labels=list(api.labels or []),
        min_disk=bytes_to_gb(api.min_disk),
        min_ram=bytes_to_gb(api.min_ram),
        name=api.name,
        os_type_id=os_type.id if os_type is not None else None,
        owner_id=unset_to_none(api.owner_id),
        raw_size=unset_to_none(api.raw_size),
        ssh_key=unset_to_none(api.ssh_key),
        ssh_username=unset_to_none(api.ssh_username),
        status=api.status,
        storage_provider_id=storage.id if storage is not None else None,
        sysprep=flag(api.is_sysprep),
        system_image=flag(api.system_image),
        tags=[schema.ImageTagsModel(name=t.name, value=t.value) for t in api.tags or []],
        tenants=[schema.ImageTenantsModel(id=a.id, name=a.name) for a in api.accounts or []],
        trial_version=flag(api.trial_version),
        uefi=flag(unset_to_none(api.uefi)),
        user_data=unset_to_none(api.user_data),
        user_defined=flag(api.user_defined),
        user_uploaded=flag(api.user_uploaded),
        virtio_supported=flag(api.virtio_supported),
        visibility=api.visibility,
        vm_tools_installed=flag(api.vm_tools_installed),
    )


def exact_type(entries: List[Any], total: Optional[int], image_type: Optional[str]) -> Tuple[List[Any], Optional[int]]:
    """Keep only the entries of exactly ``image_type``, adjusting the server's total.

    Server-side some types are aliases (vmware also matches ovf and vmdk,
    virtualbox also matches vdi); the data source narrows the result to the
    exact type so that image_type stays usable as a tie-breaker. The total
    drops by the entries removed, so the one-page guard in find_one fires
    exactly when the server had more matches than one page.
    """
    if image_type is None:
        return entries, total

    kept = [entry for entry in entries if entry.image_type == image_type]

    if total is not None:
        total -= len(entries) - len(kept)

    return kept, total


def lookup(module: MorpheusModule) -> sdk_models.GetVirtualImageVirtualImage:
    library: Library = module.sdk.library
    image_type: Optional[str] = module.params.get("image_type")

    def get(image_id: int) -> Optional[sdk_models.GetVirtualImageVirtualImage]:
        return library.get_virtual_image(virtual_image_id=image_id).virtual_image

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListVirtualImagesVirtualImage], Optional[int]]:
        # filterType=User is the SDK's (and the API's) default: the data
        # source sends no filterType, so it sees the same images.
        response = library.list_virtual_images(
            name=name,
            max=page,
            filter_type="User",
            image_type=[image_type] if image_type is not None else None,
        )
        meta = unset_to_none(response.meta)
        entries = list(response.virtual_images or [])

        return exact_type(entries, unset_to_none(meta.total) if meta is not None else None, image_type)

    # The API filters the name with an exact, case-insensitive match (an
    # ilike with the value as given, so a % or _ in the name acts as a SQL
    # wildcard), which is how find_one() matches every lookup's name too.
    # Image names are not unique, so same-name images occur and fail with
    # their ids (image_type is the tie-breaker); a wildcard can match more
    # than one page, and the lookup then asks for the id.
    return find_one(
        module,
        "image",
        "images",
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

    image = image_from_api(lookup(module))

    module.exit_json(changed=False, image=image.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
