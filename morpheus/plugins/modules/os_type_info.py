#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: os_type_info
short_description: Look up a Morpheus OS type
version_added: 0.1.0
description:
  - Look up one OS type in HPE Morpheus by O(id) or by O(name) and return it.
  - Exactly one of O(id) or O(name) must be given. OS type names are matched
    case-insensitively, as the API matches them.
  - A tenant may own an OS type with the same name as a system one. The task
    then fails listing their C(ids); select one by O(id).
  - The task fails when no OS type matches.
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.os_type_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.os_type_info_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - In check mode the lookup still runs, since it changes nothing.
  - RV(os_type.owner) is the name of the owning tenant (C(System) for the
    OS types the appliance seeds), whichever form the API reports it in.
  - RV(os_type.install_agent) is always C(true) or C(false), never null.
'''

EXAMPLES = r'''
- name: Look up an OS type by name
  hpe.morpheus.os_type_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: debian 12 64-bit
  register: debian

- name: Look up an OS type by id
  hpe.morpheus.os_type_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 1

- name: Show the code of the OS type found above
  ansible.builtin.debug:
    msg: "{{ debian.os_type.code }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.os_type_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
os_type:
  description:
    - The os_type object.
  returned: success
  type: dict
  contains:
    bit_count:
      description:
        - The architecture bit count (e.g. 32 or 64)
      returned: success
      type: int
    category:
      description:
        - The category of the OS type
      returned: success
      type: str
    cloud_init_version:
      description:
        - The version of CloudInit being used
      returned: success
      type: str
    code:
      description:
        - The code Morpheus uses as an internal identifier
      returned: success
      type: str
    description:
      description:
        - The description of the OS type
      returned: success
      type: str
    id:
      description:
        - Morpheus ID of the OS type
      returned: success
      type: int
    images:
      description:
        - No description available.
      returned: success
      type: list
      elements: dict
      contains:
        cloud_id:
          description:
            - No description available.
          returned: success
          type: int
        cloud_type_id:
          description:
            - No description available.
          returned: success
          type: int
        id:
          description:
            - No description available.
          returned: success
          type: int
        provision_type_id:
          description:
            - No description available.
          returned: success
          type: int
        tenant_id:
          description:
            - No description available.
          returned: success
          type: int
        virtual_image_id:
          description:
            - No description available.
          returned: success
          type: int
        virtual_image_name:
          description:
            - No description available.
          returned: success
          type: str
    install_agent:
      description:
        - Whether to install the Morpheus agent on provisioned instances
      returned: success
      type: bool
    name:
      description:
        - The name of the OS type. Must not be empty.
      returned: success
      type: str
    os_codename:
      description:
        - The codename of the OS type
      returned: success
      type: str
    os_family:
      description:
        - The family of the OS type
      returned: success
      type: str
    os_name:
      description:
        - The OS name of the OS type
      returned: success
      type: str
    os_version:
      description:
        - The OS version of the OS type
      returned: success
      type: str
    owner:
      description:
        - The owner of the OS type
      returned: success
      type: str
    platform:
      description:
        - The platform of the OS type (e.g. linux, windows)
      returned: success
      type: str
    vendor:
      description:
        - The vendor of the OS type
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_convert import flag
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import os_type_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.library import Library

OsTypeModel = schema.OsTypeModel
OsTypeImagesModel = schema.OsTypeImagesModel


def owner_name(owner: Any) -> Optional[str]:
    """The owning tenant's name: the API reports the owner as a name or as an {id, name} object."""
    owner = unset_to_none(owner)

    if owner is None or isinstance(owner, str):
        return owner

    return unset_to_none(owner.name)


def image_from_api(image: sdk_models.GetOsTypeImage) -> OsTypeImagesModel:
    return OsTypeImagesModel(
        id=unset_to_none(image.id),
        virtual_image_id=unset_to_none(image.virtual_image_id),
        virtual_image_name=unset_to_none(image.virtual_image_name),
        tenant_id=unset_to_none(image.account),
        provision_type_id=unset_to_none(image.provision_type),
        cloud_type_id=unset_to_none(image.compute_zone_type),
        cloud_id=unset_to_none(image.zone),
    )


def os_type_from_api(os_type: sdk_models.GetOsTypeOsType) -> OsTypeModel:
    """Map the SDK's OS type response model to the generated OsTypeModel."""
    images = unset_to_none(os_type.images) or []

    return OsTypeModel(
        id=unset_to_none(os_type.id),
        name=unset_to_none(os_type.name),
        code=unset_to_none(os_type.code),
        description=unset_to_none(os_type.description),
        platform=unset_to_none(os_type.platform),
        owner=owner_name(os_type.owner),
        category=unset_to_none(os_type.category),
        vendor=unset_to_none(os_type.vendor),
        os_name=unset_to_none(os_type.os_name),
        os_version=unset_to_none(os_type.os_version),
        os_codename=unset_to_none(os_type.os_codename),
        os_family=unset_to_none(os_type.os_family),
        bit_count=unset_to_none(os_type.bit_count),
        cloud_init_version=unset_to_none(os_type.cloud_init_version),
        install_agent=flag(os_type.install_agent),
        # No images is an empty list, as the provider reports an empty set.
        images=sorted((image_from_api(image) for image in images), key=lambda image: image.id or 0),
    )


def lookup(module: MorpheusModule) -> sdk_models.GetOsTypeOsType:
    library: Library = module.sdk.library

    def get(os_type_id: int) -> Optional[sdk_models.GetOsTypeOsType]:
        return library.get_os_type(id=os_type_id).os_type

    def search(name: str, page: int) -> Tuple[List[sdk_models.ListOsTypesOsType], Optional[int]]:
        # The API turns ?name= into its phrase search (an ilike substring
        # match on the name), so other OS types whose names contain this one
        # come back too; find_one's match selects. In an ilike, `_` and `%`
        # are wildcards: a name built of them (the provider's not-found test
        # uses `______`) can match more than a page, and then find_one's
        # one-page guard is the failure that fires ("more than one page; use
        # id"), not "no os type found". OS types visible to a
        # tenant are the system ones plus its own and public ones, so a
        # tenant's OS type may share a system one's name: that fails with
        # both ids.
        response = library.list_os_types(name=name, max=page)
        meta = unset_to_none(response.meta)

        return response.os_types or [], unset_to_none(meta.total) if meta is not None else None

    return find_one(
        module,
        "os type",
        "os types",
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

    os_type = os_type_from_api(lookup(module))

    module.exit_json(changed=False, os_type=os_type.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
