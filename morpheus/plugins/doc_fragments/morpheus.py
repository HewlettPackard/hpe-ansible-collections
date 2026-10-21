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
notes:
  - "A failed API call is reported as what the module was doing, the appliance's reason and
    the failing request, for example C(looking up user 'jdoe': Unauthorized) followed by
    C(HTTP 401 from GET /api/users) in parentheses; a failure before any response arrived
    names the exception, the request URL and what to check. The result carries
    RV(ignore:status_code), the appliance's validation RV(ignore:errors) and response
    RV(ignore:body) when there was a response, and the failing request as RV(ignore:api_request)
    (C(method), C(url) and C(body), credentials redacted)."
  - Set the E(MORPHEUS_API_HTTPTRACE) environment variable where the module runs
    (to any value, as for the Terraform provider) to record every API request and
    response the module makes. They are returned as RV(ignore:api_trace), a list of
    request and response dumps, shown with C(-v) and whenever the module fails; the
    dumps are multi-line, so use the yaml result format
    (E(ANSIBLE_CALLBACK_RESULT_FORMAT=yaml)) to read them as blocks.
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
