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
      - Morpheus username. The module obtains a token with the OAuth password grant.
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
      - Tenant subdomain for sub-tenant logins with O(api_username).
        The module sends the login name as C(subdomain\username).
      - Requires O(api_username). Cannot be used with O(api_token).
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
notes:
  - "If an API call fails, the module reports the operation, the appliance's reason
    and the request. For example, C(looking up user 'jdoe': Unauthorized) is followed
    by C(HTTP 401 from GET /api/users) in parentheses. If no response arrived, the
    message names the exception, the request URL and what to check."
  - When the API responds, the failure result includes RV(ignore:status_code),
    validation RV(ignore:errors) and the response RV(ignore:body). The failed request
    is returned as RV(ignore:api_request), with C(method), C(url) and C(body).
    Credentials are redacted.
  - Set the E(MORPHEUS_API_HTTPTRACE) environment variable where the module runs
    to any value to record every API request and response. The module returns them
    as RV(ignore:api_trace). Ansible shows traces on failure; use C(-v) to show them
    for successful tasks too. Use E(ANSIBLE_CALLBACK_RESULT_FORMAT=yaml) for readable
    multi-line output. See the collection README for tracing examples.
    Authorization headers, cookies, passwords and tokens are redacted from both
    RV(ignore:api_trace) and RV(ignore:api_request) unless
    E(MORPHEUS_API_HTTPTRACE_SHOW_SECRETS) is also set to a true value.
    E(MORPHEUS_API_HTTPTRACE_PRETTY_PRINT) (set to any value) indents the JSON bodies
    in both and lists the traced headers one per line.
requirements:
  - python >= 3.10
  - openapi (the Morpheus Python SDK shipped under C(plugins/module_utils/sdk) in this collection)
  - httpx
  - pydantic >= 2
'''
