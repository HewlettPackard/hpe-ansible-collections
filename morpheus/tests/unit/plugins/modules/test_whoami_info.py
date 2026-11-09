# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""Consistency and API-quirk tests for the whoami_info lookup module.

The lookup itself is covered by the integration target
(tests/integration/targets/whoami_info/) against a live appliance. What is
here: the module against its generated schema, and the response shapes the
module codes around (a whoami without a user; isMasterAccount left out of the
response, which the view does for a sub-tenant user; booleans left out or
written as null).
"""

from __future__ import annotations

import pytest

from ansible_collections.hpe.morpheus.plugins.module_utils.schemas import whoami_info_gen
from ansible_collections.hpe.morpheus.plugins.modules import whoami_info as whoami_info_module
from ansible_collections.hpe.morpheus.tests.unit import payloads


def test_return_doc_matches_generated_schema():
    assert whoami_info_module.RETURN.strip() == whoami_info_gen.RETURN_DOC.strip()


def test_every_computed_field_is_returned():
    """A regenerated schema with a new attribute fails here until it is mapped.

    The payload sets every attribute, so an unmapped one stays None and is dropped.
    """
    mapped = whoami_info_module.whoami_from_api(payloads.whoami(build_version="8.0.0")).to_dict(omit_none=True)

    assert set(whoami_info_gen.COMPUTED_FIELDS) == set(mapped)


def test_missing_user_fails(sdk, run_module):
    """The data source's "user object missing from whoami response"."""
    sdk.authentication.whoami.return_value = payloads.whoami(user=None)

    result = run_module(whoami_info_module.main, {})

    assert result["failed"]
    assert "user object missing from whoami response" in result["msg"]


def test_absent_is_master_account_is_false():
    """The whoami view writes isMasterAccount only when true: a sub-tenant user's response has no key."""
    response = payloads.whoami(isMasterAccount=payloads.ABSENT)
    assert "is_master_account" not in response.model_fields_set  # left out of the response, not null

    assert whoami_info_module.whoami_from_api(response).is_master_account is False
    assert whoami_info_module.whoami_from_api(payloads.whoami()).is_master_account is True


BOOLEANS = ["account_expired", "account_locked", "enabled", "is_master_account", "is_using_2fa", "password_expired", "receive_notifications"]
USER_BOOLEANS = ["accountExpired", "accountLocked", "enabled", "isUsing2FA", "passwordExpired", "receiveNotifications"]


@pytest.mark.parametrize("unset", [payloads.ABSENT, None], ids=["key-left-out", "null"])
def test_booleans_are_true_or_false_never_null(unset):
    """A boolean the API leaves out of the response, or writes as null, is false, as
    the provider reports it (no nullable booleans). Both shapes occur: the whoami
    view leaves a false isMasterAccount out, the user template writes nulls."""
    user = dict(payloads.WHOAMI_USER, **{name: unset for name in USER_BOOLEANS})
    mapped = whoami_info_module.whoami_from_api(payloads.whoami(isMasterAccount=unset, user=user)).to_dict(omit_none=False)

    assert {name: mapped[name] for name in BOOLEANS} == {name: False for name in BOOLEANS}
    assert set(BOOLEANS) == {name for name in whoami_info_gen.COMPUTED_FIELDS if isinstance(mapped[name], bool)}
