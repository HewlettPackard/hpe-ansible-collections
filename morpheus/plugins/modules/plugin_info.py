#!/usr/bin/python
# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

DOCUMENTATION = r'''
---
module: plugin_info
short_description: Look up an installed Morpheus plugin
version_added: 0.1.0
description:
  - Look up one installed plugin in HPE Morpheus by O(id) or by O(code) and
    return it.
  - Exactly one of O(id) or O(code) must be given. Plugin codes are matched
    case-insensitively, as the API matches them.
  - The task fails when no plugin matches, and when several do (the failure
    lists their C(ids); select one by O(id)).
  - Nothing is ever changed, so the task always reports C(changed=false).
author:
  - Hewlett Packard Enterprise (@HPE)
extends_documentation_fragment:
  - hpe.morpheus.morpheus
  - hpe.morpheus.plugin_info_gen
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: none
notes:
  - The option documentation in the C(hpe.morpheus.plugin_info_gen) fragment
    and the RETURN block are generated from the Morpheus OpenAPI specification.
  - In check mode the lookup still runs, since it changes nothing.
  - The plugin is reported exactly as M(hpe.morpheus.plugin) reports it.
    RV(plugin.config) is returned as the API sends it, with the plugin's own
    keys and raw values (booleans stored as C(on)/C(off) stay strings);
    secret settings arrive masked (C(************)) and the C(<key>Hash)
    companion the API adds next to each is left out. RV(plugin.providers) is
    ordered by type, then name. Every boolean is C(true) or C(false), never
    null. RV(plugin.is_prepackaged) is reliable only on appliances after
    9.0.1 - earlier ones do not report whether a plugin shipped with the
    appliance, so it reads C(false) for every plugin there.
  - A code lookup reads one page of 100 matches; more fail the task, asking
    for O(id).
'''

EXAMPLES = r'''
- name: Look up a plugin by code
  hpe.morpheus.plugin_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    code: morpheus-infoblox-plugin
  register: infoblox

- name: Look up a plugin by id
  hpe.morpheus.plugin_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    id: 12

- name: Tolerate a plugin that is not installed
  hpe.morpheus.plugin_info:
    api_url: https://morpheus.example.com
    api_token: "{{ morpheus_token }}"
    code: maybe-installed
  register: maybe
  failed_when: false
'''

# Generated from the Morpheus OpenAPI specification; identical to
# schemas.plugin_info_gen.RETURN_DOC (a unit test keeps them in step).
# ansible-doc only reads string literals, so it cannot be referenced from the
# schema.
RETURN = r'''
plugin:
  description:
    - The plugin object.
  returned: success
  type: dict
  contains:
    author:
      description:
        - The author reported by the plugin.
      returned: success
      type: str
    code:
      description:
        - >-
          Unique code of the plugin (as reported by the plugin, for example
          `morpheus-infoblox-plugin`).
      returned: success
      type: str
    config:
      description:
        - Plugin configuration values keyed by the plugin's option type field names.
      returned: success
      type: raw
    date_created:
      description:
        - The date and time the plugin was installed.
      returned: success
      type: str
    description:
      description:
        - The description reported by the plugin.
      returned: success
      type: str
    enabled:
      description:
        - Whether the plugin is enabled.
      returned: success
      type: bool
    has_valid_update:
      description:
        - >-
          Whether a newer compatible version was found on the plugin exchange by the last update
          check.
      returned: success
      type: bool
    id:
      description:
        - Morpheus ID of the plugin
      returned: success
      type: int
    is_prepackaged:
      description:
        - Indicates whether the plugin is prepackaged and bundled with the appliance.
      returned: success
      type: bool
    issue_tracker_url:
      description:
        - The URL of the plugin's issue tracker.
      returned: success
      type: str
    last_updated:
      description:
        - The date and time the plugin was last updated.
      returned: success
      type: str
    name:
      description:
        - The display name reported by the plugin.
      returned: success
      type: str
    providers:
      description:
        - The capabilities (providers) contributed by the plugin.
      returned: success
      type: list
      elements: dict
      contains:
        name:
          description:
            - The display name of the provider.
          returned: success
          type: str
        type:
          description:
            - The provider type, for example `Cloud`, `IPAM` or `Task`.
          returned: success
          type: str
    source_code_location_url:
      description:
        - The URL of the plugin's source code.
      returned: success
      type: str
    status:
      description:
        - The lifecycle status of the plugin, one of `installing`, `updating`, `loaded` or `error`.
      returned: success
      type: str
    status_message:
      description:
        - Details of the last load failure when the status is `error`.
      returned: success
      type: str
    valid:
      description:
        - Whether the plugin descriptor was valid and the plugin class could be loaded.
      returned: success
      type: bool
    version:
      description:
        - The version of the installed plugin jar.
      returned: success
      type: str
    website_url:
      description:
        - The plugin's website URL.
      returned: success
      type: str
'''

from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, unset_to_none
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_lookup import find_one
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus_plugin import plugin_attributes
from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import plugin_info_gen as schema

if TYPE_CHECKING:
    from openapi import models as sdk_models
    from openapi.plugins import Plugins

# GET /api/plugins/{id} is read as JSON rather than through get_plugin, as the
# plugin module reads it: the specification types the plugin's config as an
# object without properties, so the generated model (GetPluginConfig) drops
# every config key.
PLUGIN_PATH = "/api/plugins/%d"


def plugin_from_api(api: Dict[str, Any]) -> Dict[str, Any]:
    """The RETURN payload: the attributes the plugin module reports too (morpheus_plugin)."""
    return plugin_attributes(api)


def lookup(module: MorpheusModule) -> Dict[str, Any]:
    plugins: Plugins = module.sdk.plugins

    def get(plugin_id: int) -> Optional[Dict[str, Any]]:
        # A 404 raises the SDKError module.is_not_found() recognises, so
        # find_one/read fail with "no plugin found with id N".
        body = module.request_json("GET", PLUGIN_PATH % plugin_id)

        plugin = body.get("plugin") if isinstance(body, dict) else None

        return plugin if isinstance(plugin, dict) else None

    def search(code: str, page: int) -> Tuple[List[sdk_models.ListPluginsPlugin], Optional[int]]:
        response = plugins.list_plugins(code=code, max=page)
        meta = unset_to_none(response.meta)

        return response.plugins or [], unset_to_none(meta.total) if meta is not None else None

    # The lookup key is the plugin's code, not its name. /api/plugins filters
    # code through the API filters (dataViewService.applyApiFilters), which
    # match case-insensitively; the appliance registers one plugin per code
    # (an upload of an installed code updates it), so a collision is not
    # expected, but would fail with the candidates' ids.
    return find_one(
        module,
        "plugin",
        "plugins",
        module.params.get("id"),
        module.params.get("code"),
        get=get,
        search=search,
        id_of=lambda entry: unset_to_none(entry.id),
        name_of=lambda entry: unset_to_none(entry.code),
        key="code",
    )


def main() -> None:
    module = MorpheusModule(
        schema,
        required_one_of=[["id", "code"]],
        supports_check_mode=True,
    )

    module.exit_json(changed=False, plugin=plugin_from_api(lookup(module)))


if __name__ == "__main__":
    main()
