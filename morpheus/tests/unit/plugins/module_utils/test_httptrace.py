# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""API request/response tracing (module_utils/morpheus.py).

The switch has the Terraform provider's semantics (MORPHEUS_API_HTTPTRACE
set, to anything, turns tracing on; MORPHEUS_API_HTTPTRACE_SHOW_SECRETS needs
an affirmative value), and the recorder is the SDK's ``debug_logger``. The
recorder tests drive the real SDK over an ``httpx.MockTransport`` answering
one canned response each: they pin what the SDK tells its debug logger -- the
contract a regenerated SDK could change -- and that credentials are redacted
on the way into the result.
"""

from __future__ import annotations

import json
from typing import Callable

import httpx
import openapi
import pytest
from openapi import errors as sdk_errors
from openapi.utils.logger import Logger

from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import (
    HTTPTRACE_ENV,
    HTTPTRACE_PRETTY_ENV,
    HTTPTRACE_SHOW_SECRETS_ENV,
    REDACTED,
    HttpTraceRecorder,
    decode_bytes_repr,
    httptrace_enabled,
    httptrace_pretty,
    httptrace_show_secrets,
    pretty_json,
    redact,
)

BASE_URL = "https://morpheus.test"
TOKEN = "tok-SECRET-123"
PASSWORD = "hunter2"


class TestSwitch:
    def test_off_when_unset(self, monkeypatch):
        monkeypatch.delenv(HTTPTRACE_ENV, raising=False)

        assert httptrace_enabled() is False

    @pytest.mark.parametrize("value", ["1", "true", "", "false", "0", "off"])
    def test_on_whenever_set(self, monkeypatch, value):
        """Presence is the switch, as the provider's os.LookupEnv: even an empty or false value turns tracing on."""
        monkeypatch.setenv(HTTPTRACE_ENV, value)

        assert httptrace_enabled() is True

    @pytest.mark.parametrize("value", [None, "", " ", "0", "false", "FALSE", "no", "off"])
    def test_show_secrets_stays_off_without_an_affirmative_value(self, monkeypatch, value):
        if value is None:
            monkeypatch.delenv(HTTPTRACE_SHOW_SECRETS_ENV, raising=False)
        else:
            monkeypatch.setenv(HTTPTRACE_SHOW_SECRETS_ENV, value)

        assert httptrace_show_secrets() is False

    @pytest.mark.parametrize("value", ["1", "true", "True", "yes", "on", "anything"])
    def test_show_secrets_on(self, monkeypatch, value):
        monkeypatch.setenv(HTTPTRACE_SHOW_SECRETS_ENV, value)

        assert httptrace_show_secrets() is True

    def test_pretty_print_is_presence_based_like_the_trace_switch(self, monkeypatch):
        monkeypatch.delenv(HTTPTRACE_PRETTY_ENV, raising=False)
        assert httptrace_pretty() is False

        for value in ("1", "", "false"):
            monkeypatch.setenv(HTTPTRACE_PRETTY_ENV, value)
            assert httptrace_pretty() is True


class TestRedact:
    def test_password_grant_form_body(self):
        body = "grant_type=password&scope=write&client_id=morph-api&username=admin&password=hunter%272"

        assert redact(body) == "grant_type=password&scope=write&client_id=morph-api&username=admin&password=" + REDACTED

    def test_token_response(self):
        body = '{"access_token":"abc","token_type":"bearer","expires_in":3600,"refresh_token":"def","scope":"write"}'

        redacted = redact(body)

        assert '"access_token":"%s"' % REDACTED in redacted
        assert '"refresh_token":"%s"' % REDACTED in redacted
        # Not a secret, and in every token response: stays readable.
        assert '"token_type":"bearer"' in redacted
        assert '"expires_in":3600' in redacted
        assert '"scope":"write"' in redacted

    def test_json_request_secrets_by_key_name(self):
        body = json.dumps(
            {
                "user": {"username": "jdoe", "password": 'p"w\\d', "linuxPassword": "lx", "passwordConfirmation": "pc"},
                "config": {"clientSecret": "s", "costingSecretKey": "k", "accessToken": "t", "privateKey": "pk", "cluster": "all"},
            }
        )

        redacted = redact(body)

        assert '"username": "jdoe"' in redacted and '"cluster": "all"' in redacted
        for key in ("password", "linuxPassword", "passwordConfirmation", "clientSecret", "costingSecretKey", "accessToken", "privateKey"):
            assert '"%s": "%s"' % (key, REDACTED) in redacted
        for secret in ('p\\"w', '"lx"', '"pc"', '"s"', '"k"', '"t"', '"pk"'):
            assert secret not in redacted

    def test_non_string_values_and_plain_text_are_untouched(self):
        body = '{"passwordExpired": false, "linuxKeyPairId": 5, "msg": "Cloud not found"}'

        assert redact(body) == body
        assert redact("<html>Bad Gateway</html>") == "<html>Bad Gateway</html>"

    def test_licence_key_posted_under_license(self):
        # The install body: the bare key "license" carries the licence key.
        assert redact('{"license": "cf0a11ceb951777041"}') == '{"license": "%s"}' % REDACTED
        assert redact('{"license":"cf0a11ce","installAction":"replace"}') == '{"license":"%s","installAction":"replace"}' % REDACTED
        # Exact, not a fragment: a provisioning licence's type stays readable,
        # and in the report "license" is an object, which is left alone.
        body = '{"license": {"keyId": "cf0a11ce", "licenseType": "windows"}, "licenseType": "windows"}'
        assert redact(body) == body

    def test_query_string_token(self):
        assert redact("https://m.test/api/zones?access_token=abc&max=1") == "https://m.test/api/zones?access_token=%s&max=1" % REDACTED


class TestPrettyJson:
    def test_indents_like_jq(self):
        compact = '{"zone":{"name":"caf\u00e9","labels":["a","b"],"config":{"n":1,"on":true,"nothing":null}}}'

        assert pretty_json(compact) == (
            "{\n"
            '  "zone": {\n'
            '    "name": "café",\n'
            '    "labels": [\n'
            '      "a",\n'
            '      "b"\n'
            "    ],\n"
            '    "config": {\n'
            '      "n": 1,\n'
            '      "on": true,\n'
            '      "nothing": null\n'
            "    }\n"
            "  }\n"
            "}"
        )

    def test_arrays_and_padded_json(self):
        assert pretty_json("  [1, 2]\n") == "[\n  1,\n  2\n]"
        assert pretty_json("{}") == "{}"

    @pytest.mark.parametrize(
        "text",
        ["", "GET", "grant_type=password&username=admin", "<html>Bad Gateway</html>", '{"unterminated": ', "[not json", "plain text {with} braces"],
    )
    def test_anything_else_is_unchanged(self, text):
        assert pretty_json(text) == text

    def test_redaction_applies_after_indenting(self):
        pretty = pretty_json('{"user":{"username":"jdoe","password":"Secret123!"}}')

        assert redact(pretty) == '{\n  "user": {\n    "username": "jdoe",\n    "password": "%s"\n  }\n}' % REDACTED


class TestDecodeBytesRepr:
    def test_decodes_a_bytes_repr(self):
        assert decode_bytes_repr(str(b'{"a": "caf\xc3\xa9"}')) == '{"a": "café"}'
        assert decode_bytes_repr(str(b"it's")) == "it's"

    @pytest.mark.parametrize("text", ["", "b'", '{"a": 1}', "b'unterminated", "<html>b'x'</html>"])
    def test_leaves_other_text_alone(self, text):
        assert decode_bytes_repr(text) == text


# -- the recorder, driven by the real SDK -----------------------------------


def canned(responder: Callable[[httpx.Request], httpx.Response], recorder: HttpTraceRecorder, token: str = TOKEN) -> openapi.SDK:
    """A real SDK whose transport answers with ``responder`` and whose debug logger is ``recorder``."""
    transport = httpx.MockTransport(responder)

    return openapi.SDK(
        server_url=BASE_URL,
        bearer_auth=token,
        client=httpx.Client(transport=transport),
        async_client=httpx.AsyncClient(transport=transport),
        debug_logger=recorder,
    )


def token_response(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"access_token": TOKEN, "token_type": "bearer", "expires_in": 3600, "scope": "write"})


def grant(sdk: openapi.SDK) -> None:
    sdk.authentication.get_access_token(
        request={"grant_type": "password", "scope": "write", "client_id": "morph-api", "username": "admin", "password": PASSWORD}
    )


class TestRecorder:
    def test_one_entry_per_request_and_response(self):
        recorder = HttpTraceRecorder()
        sdk = canned(lambda request: httpx.Response(200, json={"zones": [], "meta": {"size": 0, "total": 0, "offset": 0, "max": 25}}), recorder)

        sdk.clouds.list_clouds(name="hvm-lab", max=100)

        request, response = recorder.entries
        assert request.startswith("Request:\nMethod: GET\nURL: https://morpheus.test/api/zones?")
        assert "name=hvm-lab" in request and "max=100" in request
        assert "Body: \n" in request or request.endswith("Body: ")
        assert response.startswith("Response:\nStatus Code: 200\nURL: https://morpheus.test/api/zones?")
        assert response.endswith('Body: {"zones":[],"meta":{"size":0,"total":0,"offset":0,"max":25}}')

    def test_redacts_the_bearer_token_header(self):
        recorder = HttpTraceRecorder()
        sdk = canned(lambda request: httpx.Response(200, json={"zones": []}), recorder)

        sdk.clouds.list_clouds(max=1)

        request = recorder.entries[0]
        assert "'authorization': '%s'" % REDACTED in request
        assert TOKEN not in request
        # Other headers stay readable, as a plain mapping.
        assert "'accept': 'application/json'" in request
        assert "'user-agent': 'speakeasy-sdk/python" in request

    def test_redacts_the_password_grant(self):
        recorder = HttpTraceRecorder()

        grant(canned(token_response, recorder))

        request, response = recorder.entries
        # The form body is decoded from its bytes repr and the password masked.
        assert "\nBody: " in request and "Body: b'" not in request
        assert "username=admin" in request and "grant_type=password" in request
        assert "password=%s" % REDACTED in request
        assert PASSWORD not in request
        # The issued token is masked in the response.
        assert '"access_token":"%s"' % REDACTED in response
        assert TOKEN not in response
        assert '"token_type":' in response

    def test_show_secrets_records_everything_in_clear(self):
        recorder = HttpTraceRecorder(show_secrets=True)
        sdk = canned(token_response, recorder)

        grant(sdk)
        sdk.clouds.list_clouds(max=1)
        request, response, authenticated = recorder.entries[:3]

        assert "password=%s" % PASSWORD in request
        assert '"access_token":"%s"' % TOKEN in response
        assert "'authorization': 'Bearer %s'" % TOKEN in authenticated

    def test_json_request_body_is_decoded_and_redacted(self):
        recorder = HttpTraceRecorder()
        sdk = canned(lambda request: httpx.Response(200, json={"success": True, "user": {"id": 1}}), recorder)

        sdk.users.add_user(body={"user": {"username": "jdoe", "email": "j@example.com", "password": PASSWORD, "roles": [{"id": 3}]}})

        request = recorder.entries[0]
        assert "Request:\nMethod: POST\nURL: https://morpheus.test/api/users" in request
        assert '"username":"jdoe"' in request
        assert '"password":"%s"' % REDACTED in request
        assert PASSWORD not in request

    def test_error_responses_are_recorded_before_the_sdk_raises(self):
        recorder = HttpTraceRecorder()
        sdk = canned(lambda request: httpx.Response(404, json={"success": False, "msg": "Cloud not found"}), recorder)

        with pytest.raises(sdk_errors.SDKError):
            sdk.clouds.get_clouds(id=1)

        assert len(recorder.entries) == 2
        assert recorder.entries[1].startswith("Response:\nStatus Code: 404\n")
        assert '"msg":"Cloud not found"' in recorder.entries[1]

    def test_transport_failures_are_recorded_with_the_exception(self):
        recorder = HttpTraceRecorder()

        def refuse(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("[Errno 61] Connection refused")

        sdk = canned(refuse, recorder)

        with pytest.raises(httpx.ConnectError):
            sdk.clouds.list_clouds(max=1)

        request, failure = recorder.entries
        assert request.startswith("Request:\nMethod: GET\n")
        assert failure == "Request Exception\nhttpx.ConnectError: [Errno 61] Connection refused"

    def test_pretty_indents_bodies_and_lists_headers(self):
        recorder = HttpTraceRecorder(pretty=True)
        sdk = canned(lambda request: httpx.Response(400, json={"success": False, "msg": "Validation failed", "errors": {"email": "bad"}}), recorder)

        with pytest.raises(sdk_errors.SDKError):
            sdk.users.add_user(body={"user": {"username": "jdoe", "email": "x", "password": PASSWORD, "roles": [{"id": 3}]}})

        request, response = recorder.entries
        # Headers one per line, the body indented on its own lines, nothing trailing.
        assert "\nHeaders:\n  host: morpheus.test\n" in request
        assert "\n  authorization: %s\n" % REDACTED in request
        assert '\nBody:\n{\n  "user": {\n    "username": "jdoe",' in request
        assert '\n    "password": "%s",' % REDACTED in request
        assert PASSWORD not in request
        assert not any(line != line.rstrip() for line in request.split("\n"))
        assert response.endswith('Body:\n{\n  "success": false,\n  "msg": "Validation failed",\n  "errors": {\n    "email": "bad"\n  }\n}')

    def test_pretty_leaves_non_json_bodies_on_the_body_line(self):
        """The form-encoded token request and an empty body are not JSON: they stay inline, redacted as before."""
        recorder = HttpTraceRecorder(pretty=True)
        sdk = canned(token_response, recorder)

        grant(sdk)
        sdk.clouds.list_clouds(max=1)

        token_request, token_response_entry, listing = recorder.entries[:3]
        assert "\nBody: scope=write&username=admin&password=%s&" % REDACTED in token_request
        assert '\nBody:\n{\n  "access_token": "%s",' % REDACTED in token_response_entry
        assert listing.endswith("\nBody:")

    def test_default_output_is_the_compact_form(self):
        """Without the flag nothing changes: one-line header dict, body on the Body: line."""
        recorder = HttpTraceRecorder()
        sdk = canned(lambda request: httpx.Response(200, json={"zones": []}), recorder)

        sdk.clouds.list_clouds(max=1)

        request, response = recorder.entries
        assert "\nHeaders: {'host': 'morpheus.test', " in request
        assert response.endswith('\nBody: {"zones":[]}')

    def test_a_logger_message_without_arguments(self):
        """The SDK also logs plain messages ("Raising no response SDK error"); they must not be %-formatted."""
        recorder = HttpTraceRecorder()

        recorder.debug("Raising no response SDK error")
        recorder.debug("100% plain")

        assert recorder.entries == ["Raising no response SDK error", "100% plain"]


def test_recorder_satisfies_the_sdk_logger_protocol():
    """The SDK types its debug logger as a Protocol with a debug(msg, *args, **kwargs) method; pyright checks the assignment."""
    logger: Logger = HttpTraceRecorder()

    logger.debug("Request:\nMethod: %s", "GET")

    assert isinstance(logger, HttpTraceRecorder)
    assert logger.entries == ["Request:\nMethod: GET"]
