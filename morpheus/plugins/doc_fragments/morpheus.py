# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations


class ModuleDocFragment:
    # Connection and authentication options shared by every hpe.morpheus
    # module. Keep in step with AUTH_ARGUMENT_SPEC in module_utils/morpheus.py.
    DOCUMENTATION = r'''
options:
  api_url:
    description:
      - URL of the Morpheus appliance, for example V(https://morpheus.example.com).
      - Falls back to the E(MORPHEUS_API_URL) environment variable.
    type: str
    required: true
  api_token:
    description:
      - Morpheus access token used as a bearer token.
      - Mutually exclusive with O(api_username) and O(api_password).
      - Falls back to the E(MORPHEUS_API_TOKEN) environment variable.
    type: str
  api_username:
    description:
      - Morpheus username. A token is obtained with the OAuth password grant.
      - Requires O(api_password).
      - Falls back to the E(MORPHEUS_API_USERNAME) environment variable.
    type: str
  api_password:
    description:
      - Morpheus password for O(api_username).
      - Falls back to the E(MORPHEUS_API_PASSWORD) environment variable.
    type: str
  api_tenant_subdomain:
    description:
      - Tenant subdomain for sub-tenant logins with O(api_username); the login name
        is sent as C(subdomain\username).
      - Requires O(api_username); mutually exclusive with O(api_token).
      - Falls back to the E(MORPHEUS_API_TENANT_SUBDOMAIN) environment variable.
    type: str
  validate_certs:
    description:
      - Whether to verify the appliance TLS certificate.
      - Falls back to the E(MORPHEUS_API_VALIDATE_CERTS) environment variable.
    type: bool
    default: true
  timeout:
    description:
      - HTTP timeout in seconds for each API request.
    type: int
    default: 30
requirements:
  - python >= 3.10
  - openapi (the Morpheus Python SDK shipped under C(plugins/module_utils/sdk) in this collection)
  - httpx
  - pydantic >= 2
'''
