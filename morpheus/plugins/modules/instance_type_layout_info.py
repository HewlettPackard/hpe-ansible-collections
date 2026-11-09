#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: instance_type_layout_info
short_description: Look up a Morpheus instance type layout
version_added: 0.1.0
description:
  - Look up one instance type layout in HPE Morpheus by O(id), or by O(name)
    and optionally O(version), and return it.
  - Exactly one of O(id) or O(name) must be given; O(version) only narrows a
    lookup by O(name). Layout names are matched case-insensitively, as the
    API matches them.
  - Layout names repeat by design (one layout per version and provision type
    share a name). When several layouts share the name, the one with the
    highest display order (RV(instance_type_layout.sort_order)) is returned;
    use O(version) to narrow it, or O(id) to select one exactly.
  - The task fails when no layout matches.
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.instance_type_layout_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.instance_type_layout_info_gen)
    fragment and the RETURN block are generated from the Morpheus OpenAPI
    specification.
  - In check mode the lookup still runs, since it changes nothing.
  - The layout is returned as the API reports it on a read by id, whichever
    selector was used.
'''

EXAMPLES = r'''
- name: Look up the highest-ordered layout of a name
  hpe.morpheus.instance_type_layout_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Single HVM VM
  register: layout

- name: Look up one version of a layout
  hpe.morpheus.instance_type_layout_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    name: Single HVM VM
    version: "1.0"

- name: Look up a layout by id
  hpe.morpheus.instance_type_layout_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 1257

- name: Use the layout and its instance type together
  ansible.builtin.debug:
    msg: "instance type {{ layout.instance_type_layout.instance_type.id }}, layout {{ layout.instance_type_layout.id }}"
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.instance_type_layout_info_gen.RETURN_DOC (a unit test keeps them in
# step). ansible-doc only reads string literals, so it cannot be referenced
# from the schema.
RETURN = r'''
instance_type_layout:
  description:
    - The instance_type_layout object.
  returned: success
  type: dict
  contains:
    code:
      description:
        - Optional code for use with policies
      returned: success
      type: str
    description:
      description:
        - The description of the instance layout
      returned: success
      type: str
    id:
      description:
        - Morpheus ID of the instance layout
      returned: success
      type: int
    instance_type:
      description:
        - >-
          The instance type this layout belongs to. A layout is always one instance type's, so
          resolving a layout by name resolves the type with it: pass `instance_type.id` as
          `instance_type_id` and `id` as `layout_id` on `hpe_morpheus_instance` and the two cannot
          be mismatched.
      returned: success
      type: dict
      contains:
        code:
          description:
            - Code of the layout's instance type, e.g. `mvm` for HVM
          returned: success
          type: str
        id:
          description:
            - Morpheus ID of the layout's instance type
          returned: success
          type: int
        name:
          description:
            - Name of the layout's instance type
          returned: success
          type: str
    name:
      description:
        - The name of the Morpheus instance layout. Must not be empty.
      returned: success
      type: str
    sort_order:
      description:
        - Display order of the layout higher to lower
      returned: success
      type: int
    version:
      description:
        - The version of the instance layout
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, List, Optional

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import read
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import instance_type_layout_info_gen as schema

if TYPE_CHECKING:
    # Type checking only (annotations are not evaluated at runtime): lets
    # pyright verify every SDK attribute used below against the generated
    # models.
    from openapi import models as sdk_models
    from openapi.library import Library

InstanceTypeLayoutModel = schema.InstanceTypeLayoutModel
InstanceTypeLayoutInstanceTypeModel = schema.InstanceTypeLayoutInstanceTypeModel

NOUN = "instance type layout"

# The page of a name lookup. The API sorts only within the page it has
# already cut in a fixed order (account, instance type, provision type,
# name, version), so the first entry is the highest display order only when
# every same-name layout is on the page; and the API has no version filter,
# so the version is kept here over that same page. Hence one large page for
# every name lookup, and the guard in lookup() when more match than fit.
# (The provider raises its page to 5000 only when a version is given.)
PAGE_SIZE = 5000


def nullable_str(value: Any) -> Optional[str]:
    """Map the SDK's Unset marker and the empty string to None: both mean "no value"."""
    value = unset_to_none(value)

    return None if value in (None, "") else value


def instance_type_layout_from_api(layout: sdk_models.GetLayoutInstanceTypeLayout) -> InstanceTypeLayoutModel:
    """Map the SDK's layout response model to the generated InstanceTypeLayoutModel."""
    instance_type = unset_to_none(layout.instance_type)

    return InstanceTypeLayoutModel(
        id=unset_to_none(layout.id),
        name=unset_to_none(layout.name),
        code=nullable_str(layout.code),
        description=nullable_str(layout.description),
        version=nullable_str(layout.instance_version),
        sort_order=unset_to_none(layout.sort_order),
        instance_type=None if instance_type is None else InstanceTypeLayoutInstanceTypeModel(
            id=unset_to_none(instance_type.id),
            name=unset_to_none(instance_type.name),
            code=nullable_str(instance_type.code),
        ),
    )


def select_layout(
    entries: List[sdk_models.ListLayoutsInstanceTypeLayout], name: str, version: Optional[str]
) -> Optional[sdk_models.ListLayoutsInstanceTypeLayout]:
    """The provider's rule, with the collection's case-insensitive name match, over a list
    already sorted by sortOrder descending.

    Keep the entries named ``name`` (case-insensitively), and with
    ``version`` given those whose instanceVersion equals it; the first left
    has the highest display order. None when nothing is left.
    """
    wanted = name.casefold()
    for entry in entries:
        if (entry.name or "").casefold() != wanted:
            continue
        if version is not None and entry.instance_version != version:
            continue
        return entry

    return None


def lookup(module: MorpheusModule) -> sdk_models.GetLayoutInstanceTypeLayout:
    library: Library = module.sdk.library

    def get(layout_id: int) -> Optional[sdk_models.GetLayoutInstanceTypeLayout]:
        return library.get_layout(id=layout_id).instance_type_layout

    layout_id = module.params.get("id")
    if layout_id is not None:
        return read(module, NOUN, layout_id, get)

    name: Optional[str] = module.params.get("name")
    version: Optional[str] = module.params.get("version")
    if name is None or not name.strip():
        # A blank name matches nothing; refuse it before any call.
        module.fail_json(msg="name must not be empty")

    selector = "name %r" % name if version is None else "name %r and version %r" % (name, version)

    # Not find_one: layout names repeat by design (one per version and
    # provision type), so several matches are normal and select rather than
    # fail. As the provider's data source does: list by name sorted by
    # sortOrder descending, keep the version when given (the API has no
    # version filter), and take the first -- the highest display order. It
    # is then re-read by id. Unlike the provider, which keeps only the exact
    # spelling, the name is matched case-insensitively here, as the API's
    # name filter and the collection's other lookups match it.
    with module.api_call("looking up %s %s" % (NOUN, selector)):
        response = library.list_layouts(name=name, sort="sortOrder", direction="desc", max=PAGE_SIZE)

    entries = response.instance_type_layouts or []
    meta = unset_to_none(response.meta)
    total = unset_to_none(meta.total) if meta is not None else None

    # The version is filtered here, not by the API, so a match past the page
    # would be reported as not found: say what happened instead, as find_one
    # does for its page.
    if total is not None and total > len(entries):
        module.fail_json(msg="looking up %s %s: %d layouts match the name, more than one page; use id to select one" % (NOUN, selector, total))

    match = select_layout(entries, name, version)
    if match is None or match.id is None:
        module.fail_json(msg="no %s found with %s" % (NOUN, selector))

    return read(module, NOUN, match.id, get)


def main() -> None:
    module = MorpheusModule(
        schema,
        # The specs only declare conflicts; the provider's "id or name" is a
        # Read-time error, so the requirement is added here.
        required_one_of=[["id", "name"]],
        supports_check_mode=True,
    )

    layout = instance_type_layout_from_api(lookup(module))

    module.exit_json(changed=False, instance_type_layout=layout.to_dict(omit_none=False))


if __name__ == "__main__":
    main()
