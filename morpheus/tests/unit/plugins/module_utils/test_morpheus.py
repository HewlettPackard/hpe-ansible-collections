# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""The error path shared by every module (module_utils/morpheus.py).

request_json() raises ``SDKError("HTTP <code>", response)`` for a 4XX/5XX;
these tests pin that this shape carries the appliance's ``msg``/``errors``
through describe_sdk_error(), and that is_api_error() stays narrow enough
that a plain ValueError (a programming error) propagates.
"""

from __future__ import annotations

import json
from typing import Any, cast

import httpx
import pydantic
import pytest
from openapi import errors as sdk_errors

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import MorpheusModule, describe_sdk_error


def request_json_error(status: int, body: str) -> sdk_errors.SDKError:
    """An SDKError built exactly the way request_json() builds one."""
    response = httpx.Response(status, text=body, headers={"content-type": "application/json"})

    return sdk_errors.SDKError("HTTP %d" % status, response)


def test_a_morpheus_error_body_yields_msg_and_errors():
    err = request_json_error(400, json.dumps({"success": False, "msg": "Enter your password", "errors": {"password": "Enter your password"}}))

    details = describe_sdk_error(err)

    assert details.message == "Enter your password"
    assert details.status_code == 400
    assert details.errors == {"password": "Enter your password"}


def test_a_non_json_error_body_falls_back_to_the_status_message():
    err = request_json_error(502, "<html>Bad Gateway</html>")

    details = describe_sdk_error(err)

    assert details.message == "HTTP 502"
    assert details.status_code == 502
    assert details.errors is None


@pytest.mark.parametrize(
    ("err", "expected"),
    [
        (request_json_error(400, "{}"), True),
        (httpx.ConnectError("boom"), True),
        (json.JSONDecodeError("bad", "doc", 0), True),
        (ValueError("a programming error"), False),
        (KeyError("nor this"), False),
    ],
)
def test_is_api_error(err, expected):
    assert MorpheusModule.is_api_error(cast(Any, None), err) is expected


def test_is_api_error_accepts_pydantic_validation():
    class Model(pydantic.BaseModel):
        n: int

    with pytest.raises(pydantic.ValidationError) as caught:
        Model(n=cast(Any, "not a number"))

    assert MorpheusModule.is_api_error(cast(Any, None), caught.value) is True
