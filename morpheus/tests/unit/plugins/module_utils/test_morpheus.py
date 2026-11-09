# -*- coding: utf-8 -*-
# (C) Copyright 2026 Hewlett Packard Enterprise Development LP
# SPDX-License-Identifier: GPL-3.0-or-later

"""The error path shared by every module (module_utils/morpheus.py).

describe_sdk_error() turns what the SDK raises -- its per-operation errors,
the plain SDKError request_json() raises, a response its models rejected, an
httpx transport failure -- into the one-line description api_call() reports
(``<reason> (HTTP <status> from <METHOD> <path>)`` or ``<Exception>: <text>
(<METHOD> <url>); <hint>``) and the failing request. These tests pin that
shape, the hints, the redaction of the request, and that is_api_error() stays
narrow enough that a plain ValueError (a programming error) propagates. The
last ones pin poll(), the wait the asynchronous operations share.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

import httpx
import openapi
import pydantic
import pytest
from openapi import errors as sdk_errors
from openapi.basesdk import BaseSDK
from openapi.utils import template_url

from ansible_collections.hpe.morpheus.plugins.module_utils import morpheus as morpheus_utils
from ansible_collections.hpe.morpheus.plugins.module_utils.morpheus import (
    PROTOCOL_HINT,
    PROXY_HINT,
    REACHABILITY_HINT,
    REDACTED,
    TLS_HINT,
    MorpheusApiError,
    MorpheusModule,
    describe_sdk_error,
)

URL = "https://morpheus.test/api/zones/1"


def response(status: int, body: str, method: str = "GET", url: str = URL, request_body: Optional[bytes] = None) -> httpx.Response:
    """A response to a request, as httpx hands them to the SDK."""
    return httpx.Response(status, text=body, headers={"content-type": "application/json"}, request=httpx.Request(method, url, content=request_body))


def request_json_error(status: int, body: str, **request: Any) -> sdk_errors.SDKError:
    """An SDKError built exactly the way request_json() builds one for a 4XX/5XX."""
    http_res = response(status, body, **request)

    return sdk_errors.SDKError(http_res.reason_phrase or "HTTP %d" % status, http_res)


def transport_error(err: httpx.HTTPError, method: str = "GET", url: str = URL) -> httpx.HTTPError:
    """A transport failure with the request httpx attaches to it."""
    err.request = httpx.Request(method, url)

    return err


class TestHttpFailures:
    def test_a_morpheus_error_body_yields_msg_and_errors(self):
        body = {"success": False, "msg": "Enter your password", "errors": {"password": "Enter your password"}}
        err = request_json_error(400, json.dumps(body), method="POST", url="https://morpheus.test/api/zones")

        details = describe_sdk_error(err)

        assert details.message == "Enter your password"
        assert details.status_code == 400
        assert details.errors == {"password": "Enter your password"}
        assert details.method == "POST"
        assert details.url == "https://morpheus.test/api/zones"
        assert str(details) == "Enter your password (HTTP 400 from POST /api/zones)"

    def test_a_generated_operation_error(self):
        """The per-operation errors carry the parsed envelope as ``data``."""
        http_res = response(404, '{"success":false,"msg":"Cloud not found"}')
        err = sdk_errors.GetCloudsClientError(sdk_errors.GetCloudsClientErrorData.model_validate({"success": False, "msg": "Cloud not found"}), http_res)

        details = describe_sdk_error(err)

        assert str(details) == "Cloud not found (HTTP 404 from GET /api/zones/1)"
        assert details.body == '{"success":false,"msg":"Cloud not found"}'

    def test_a_generated_operation_errors_survive_the_typed_model(self):
        """The generated ``errors`` models declare no keys (the spec leaves the object free-form); the body is the source."""
        body = {"success": False, "msg": "Validation failed", "errors": {"username": "must be unique"}}
        err = sdk_errors.UpdateUserClientError(sdk_errors.UpdateUserClientErrorData.model_validate(body), response(400, json.dumps(body)))

        assert err.data.errors is not None and err.data.errors.model_dump() == {}  # what the typed model keeps
        assert describe_sdk_error(err).errors == {"username": "must be unique"}

    def test_validation_errors_without_a_message_describe_themselves(self):
        """Some endpoints answer a validation failure with ``errors`` only (the
        group update-zones endpoint, for an unknown cloud): the message is
        built from them, sorted by key, rather than falling back to the
        status text."""
        body = {"success": False, "errors": {"username": "must be unique", "email": "is not a valid email address"}}
        err = request_json_error(400, json.dumps(body), method="PUT", url="https://morpheus.test/api/users/100")

        details = describe_sdk_error(err)

        assert details.message == "email: is not a valid email address; username: must be unique"
        assert details.errors == {"email": "is not a valid email address", "username": "must be unique"}
        assert str(details) == "email: is not a valid email address; username: must be unique (HTTP 400 from PUT /api/users/100)"

    def test_errors_in_an_undocumented_shape_are_left_in_the_body(self):
        """``errors`` is documented as an object, and the generated error model
        cannot even parse anything else, so a list only ever arrives through
        the raw body -- where it is left alone (no ``errors`` reported, the
        status text as the message) rather than tripping the error handling
        itself."""
        raw = '{"success":false,"errors":["username must be unique"]}'
        err = sdk_errors.UpdateUserClientError(sdk_errors.UpdateUserClientErrorData.model_validate({"success": False}), response(400, raw))

        details = describe_sdk_error(err)

        assert details.errors is None
        assert details.message == "Bad Request"
        assert details.body == raw

    def test_the_oauth_error_envelope(self):
        """A bad login answers {"error", "error_description"}, which no generated model reads."""
        http_res = response(400, '{"error":"invalid_grant","error_description":"Bad credentials"}', method="POST", url="https://morpheus.test/oauth/token")
        err = sdk_errors.GetAccessTokenClientError(sdk_errors.GetAccessTokenClientErrorData.model_validate({}), http_res)

        assert str(describe_sdk_error(err)) == "Bad credentials (invalid_grant) (HTTP 400 from POST /oauth/token)"

    def test_a_non_json_error_body_falls_back_to_the_reason_phrase(self):
        """The body is kept apart in ``body``; the message never embeds an HTML page."""
        err = request_json_error(502, "<html>Bad Gateway</html>")

        details = describe_sdk_error(err)

        assert details.message == "Bad Gateway"
        assert str(details) == "Bad Gateway (HTTP 502 from GET /api/zones/1)"
        assert details.body == "<html>Bad Gateway</html>"
        assert details.errors is None

    def test_the_sdk_default_error_is_not_quoted(self):
        """SDKDefaultError's own message repeats status, content type and body."""
        err = sdk_errors.SDKDefaultError("Unexpected response received", response(503, "<html>Service Unavailable</html>"))

        assert str(describe_sdk_error(err)) == "Service Unavailable (HTTP 503 from GET /api/zones/1)"

    def test_an_unknown_status_without_a_reason_phrase(self):
        assert describe_sdk_error(request_json_error(599, "")).message == "HTTP 599"

    def test_a_response_the_sdk_models_rejected(self):
        """ResponseValidationError's message names the model and field; it is kept."""
        cause = ValueError("zone: Input should be an object")
        err = sdk_errors.ResponseValidationError("Response validation failed", response(200, '{"zone": "not an object"}'), cause)

        details = describe_sdk_error(err)

        assert details.status_code == 200
        assert str(details) == "Response validation failed: zone: Input should be an object (HTTP 200 from GET /api/zones/1)"

    def test_a_response_without_a_request(self):
        """Responses built by hand (the unit fixtures) carry no request; the description does without."""
        err = sdk_errors.SDKError("Unauthorized", httpx.Response(401, text='{"msg":"Unauthorized"}'))

        details = describe_sdk_error(err)

        assert details.method is None and details.url is None
        assert str(details) == "Unauthorized (HTTP 401)"

    def test_the_request_body_is_reported_and_redacted(self):
        sent = json.dumps({"user": {"username": "jdoe", "password": "Secret123!"}}).encode()
        err = request_json_error(400, '{"msg":"Validation failed"}', method="POST", url="https://morpheus.test/api/users", request_body=sent)

        details = describe_sdk_error(err)

        assert details.request_body == '{"user": {"username": "jdoe", "password": "%s"}}' % REDACTED
        assert "Secret123!" not in (details.request_body or "")
        assert describe_sdk_error(err, show_secrets=True).request_body == sent.decode()

    def test_the_response_body_is_redacted_but_errors_are_not(self):
        body = json.dumps({"success": False, "msg": "Validation failed", "errors": {"password": "Enter your password"}})
        err = request_json_error(400, body)

        details = describe_sdk_error(err)

        assert details.errors == {"password": "Enter your password"}
        assert details.body == json.dumps({"success": False, "msg": "Validation failed", "errors": {"password": REDACTED}})

    def test_show_secrets_follows_the_environment(self, monkeypatch):
        err = request_json_error(401, "{}", request_body=b"password=hunter2")

        monkeypatch.delenv("MORPHEUS_API_HTTPTRACE_SHOW_SECRETS", raising=False)
        assert describe_sdk_error(err).request_body == "password=" + REDACTED

        monkeypatch.setenv("MORPHEUS_API_HTTPTRACE_SHOW_SECRETS", "1")
        assert describe_sdk_error(err).request_body == "password=hunter2"

    def test_pretty_print_indents_the_bodies(self, monkeypatch):
        err = request_json_error(400, '{"success":false,"msg":"Validation failed"}', request_body=b'{"user":{"username":"jdoe","password":"pw"}}')

        details = describe_sdk_error(err, pretty=True)

        assert details.request_body == '{\n  "user": {\n    "username": "jdoe",\n    "password": "%s"\n  }\n}' % REDACTED
        assert details.body == '{\n  "success": false,\n  "msg": "Validation failed"\n}'
        assert details.message == "Validation failed"

        # The default follows MORPHEUS_API_HTTPTRACE_PRETTY_PRINT, by presence.
        monkeypatch.delenv("MORPHEUS_API_HTTPTRACE_PRETTY_PRINT", raising=False)
        assert describe_sdk_error(err).body == '{"success":false,"msg":"Validation failed"}'
        monkeypatch.setenv("MORPHEUS_API_HTTPTRACE_PRETTY_PRINT", "")
        assert describe_sdk_error(err).body == '{\n  "success": false,\n  "msg": "Validation failed"\n}'


class TestTransportFailures:
    def test_a_timeout_with_no_text(self):
        """httpx raises some timeouts with an empty message; the type, request and hint carry the description."""
        details = describe_sdk_error(transport_error(httpx.ReadTimeout("")), timeout=30)

        assert details.status_code is None
        assert details.exception == "ReadTimeout"
        assert str(details) == "ReadTimeout (GET %s); no response within the 30 second timeout; raise timeout if the appliance is slow" % URL

    def test_a_timeout_without_a_known_timeout(self):
        assert str(describe_sdk_error(transport_error(httpx.ReadTimeout("timed out")))) == (
            "ReadTimeout: timed out (GET %s); no response within the timeout; raise timeout if the appliance is slow" % URL
        )

    def test_a_refused_connection(self):
        err = transport_error(httpx.ConnectError("[Errno 61] Connection refused"), method="POST", url="https://morpheus.test/oauth/token")

        assert str(describe_sdk_error(err)) == "ConnectError: [Errno 61] Connection refused (POST https://morpheus.test/oauth/token); " + REACHABILITY_HINT

    def test_an_untrusted_certificate(self):
        text = "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010)"
        err = transport_error(httpx.ConnectError(text))

        details = describe_sdk_error(err)

        assert details.hint == TLS_HINT
        assert str(details).startswith("ConnectError: [SSL: CERTIFICATE_VERIFY_FAILED]")
        assert str(details).endswith(TLS_HINT)

    @pytest.mark.parametrize(
        ("err", "hint"),
        [
            (httpx.ConnectTimeout("timed out"), REACHABILITY_HINT),
            (httpx.UnsupportedProtocol("Request URL is missing an 'http://' or 'https://' protocol."), REACHABILITY_HINT),
            (httpx.WriteTimeout(""), "no response within the 5 second timeout; raise timeout if the appliance is slow"),
            (httpx.PoolTimeout(""), "no response within the 5 second timeout; raise timeout if the appliance is slow"),
            (httpx.ProxyError("407 Proxy Authentication Required"), PROXY_HINT),
            (httpx.RemoteProtocolError("Server disconnected without sending a response."), PROTOCOL_HINT),
            (httpx.ReadError(""), None),
        ],
    )
    def test_hints_by_exception_type(self, err, hint):
        assert describe_sdk_error(transport_error(err), timeout=5).hint == hint

    def test_a_failure_without_a_request(self):
        """An httpx error raised before a request existed has none attached."""
        details = describe_sdk_error(httpx.ConnectError("boom"))

        assert details.method is None
        assert str(details) == "ConnectError: boom; " + REACHABILITY_HINT

    def test_an_invalid_url(self):
        details = describe_sdk_error(httpx.InvalidURL("Invalid non-printable ASCII character in URL"))

        assert str(details) == "InvalidURL: Invalid non-printable ASCII character in URL; " + REACHABILITY_HINT

    def test_no_response(self):
        assert str(describe_sdk_error(sdk_errors.NoResponseError())) == "NoResponseError: No response received"

    def test_the_request_body_is_redacted(self):
        err = httpx.ReadTimeout("")
        err.request = httpx.Request("POST", "https://morpheus.test/oauth/token", content=b"grant_type=password&username=admin&password=hunter2")

        details = describe_sdk_error(err)

        assert details.request_body == "grant_type=password&username=admin&password=" + REDACTED

    def test_any_other_exception_is_described_by_its_text(self):
        details = describe_sdk_error(ValueError("a programming error"))

        assert str(details) == "a programming error"
        assert details.status_code is None and details.exception is None


def test_morpheus_api_error_str_composition():
    assert str(MorpheusApiError("Unauthorized", status_code=401)) == "Unauthorized (HTTP 401)"
    with_request = MorpheusApiError("Unauthorized", status_code=401, method="GET", url="https://m.test/api/users?max=1")
    assert str(with_request) == "Unauthorized (HTTP 401 from GET /api/users)"
    assert str(MorpheusApiError("", exception="ReadTimeout", method="GET", url="https://m.test/")) == "ReadTimeout (GET https://m.test/)"
    assert str(MorpheusApiError("boom", exception="ConnectError", hint="check x")) == "ConnectError: boom; check x"
    assert str(MorpheusApiError("plain")) == "plain"
    assert MorpheusApiError("x", method="GET", url="https://m.test").path == "/"


@pytest.mark.parametrize(
    ("err", "expected"),
    [
        (request_json_error(400, "{}"), True),
        (httpx.ConnectError("boom"), True),
        (httpx.InvalidURL("bad"), True),
        (sdk_errors.NoResponseError(), True),
        (json.JSONDecodeError("bad", "doc", 0), True),
        (ValueError("a programming error"), False),
        (KeyError("nor this"), False),
    ],
)
def test_is_api_error(err, expected):
    assert MorpheusModule.is_api_error(err) is expected


def test_is_api_error_accepts_pydantic_validation():
    class Model(pydantic.BaseModel):
        n: int

    with pytest.raises(pydantic.ValidationError) as caught:
        Model(n="not a number")  # type: ignore[arg-type]

    assert MorpheusModule.is_api_error(caught.value) is True


@pytest.mark.parametrize(
    "err, transient",
    [
        pytest.param(request_json_error(503, "{}"), True, id="503"),
        pytest.param(request_json_error(502, "<html>Bad Gateway</html>"), True, id="502-proxy"),
        pytest.param(request_json_error(500, "{}"), True, id="500"),
        pytest.param(request_json_error(429, "{}"), True, id="429"),
        pytest.param(sdk_errors.NoResponseError(), True, id="no-response"),
        pytest.param(transport_error(httpx.ConnectError("connection refused")), True, id="connect"),
        pytest.param(transport_error(httpx.ReadError("connection reset")), True, id="read"),
        pytest.param(transport_error(httpx.ReadTimeout("timed out")), True, id="timeout"),
        pytest.param(transport_error(httpx.RemoteProtocolError("server disconnected")), True, id="remote-protocol"),
        pytest.param(request_json_error(403, "{}"), False, id="403"),
        pytest.param(request_json_error(404, "{}"), False, id="404"),
        pytest.param(httpx.InvalidURL("no scheme"), False, id="bad-url"),
        # Transport errors too, but ones a retry would only repeat.
        pytest.param(transport_error(httpx.UnsupportedProtocol("Request URL has an unsupported protocol 'ftp://'")), False, id="bad-scheme"),
        pytest.param(transport_error(httpx.LocalProtocolError("illegal header")), False, id="local-protocol"),
        pytest.param(transport_error(httpx.ProxyError("407 Proxy Authentication Required")), False, id="proxy"),
        pytest.param(ValueError("a bug"), False, id="not-an-api-error"),
    ],
)
def test_is_transient(err: Exception, transient: bool):
    """What a wait retries: no answer at all, or a 429 or 5xx (the appliance
    busy or restarting, or a proxy in front of it). Anything else would only
    repeat."""
    assert MorpheusModule.is_transient(err) is transient


# -- request_json(), driven by the real SDK over a mock transport -------------


def request_json_module(seen: List[httpx.Request]) -> MorpheusModule:
    """A MorpheusModule whose SDK is real but answers from a MockTransport recording each request.

    request_json() only reaches the module through ``sdk``, so the module is
    built without AnsibleModule's argument parsing.
    """

    def respond(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"instances": []})

    transport = httpx.MockTransport(respond)
    module = object.__new__(MorpheusModule)
    module._sdk = openapi.SDK(  # pylint: disable=protected-access
        server_url="https://morpheus.test",
        bearer_auth="t",
        client=httpx.Client(transport=transport),
        async_client=httpx.AsyncClient(transport=transport),
        timeout_ms=30000,
    )

    return module


def test_request_json_query_reaches_the_wire():
    """The SDK passes params={} to httpx 0.28, which replaces a query written into the path:
    request_json() must carry ``query`` through url_override instead."""
    seen: List[httpx.Request] = []
    module = request_json_module(seen)

    module.request_json("GET", "/api/instances", query={"name": "web_01", "max": 100, "offset": 0, "labels": ["a", "b"]})

    assert seen[0].url.path == "/api/instances"
    assert seen[0].url.params.get("name") == "web_01"
    assert seen[0].url.params.get("max") == "100"
    assert seen[0].url.params.get_list("labels") == ["a", "b"]
    assert seen[0].headers["authorization"] == "Bearer t"


def test_request_json_query_pairs_are_percent_encoded_in_the_order_given():
    """A query given as (key, value) pairs goes out in that order, percent-encoded:
    option_source_value_info relies on it, as Morpheus rejects raw brackets in
    ``config[<key>]`` and some sources read their parameters in order."""
    seen: List[httpx.Request] = []
    module = request_json_module(seen)

    module.request_json("GET", "/api/options/zonePools", query=[("config[zoneId]", "1"), ("phrase", "a b"), ("zoneId", "1")])

    assert seen[0].url.raw_path == b"/api/options/zonePools?config%5BzoneId%5D=1&phrase=a+b&zoneId=1"


@pytest.mark.parametrize("query", [None, {}, []], ids=["omitted", "empty-mapping", "empty-pairs"])
def test_request_json_without_a_query_sends_the_bare_path(query):
    seen: List[httpx.Request] = []
    module = request_json_module(seen)

    module.request_json("GET", "/api/options/zonePools", query=query)

    assert seen[0].url.raw_path == b"/api/options/zonePools"


@pytest.mark.parametrize("options", [{"server_url": "https://morpheus.test/"}, {"server_url": "https://morpheus.test"}, {}], ids=["slash", "bare", "default"])
def test_request_json_base_url_is_the_one_the_generated_operations_use(options):
    """request_json() builds the server URL from the SDK's public configuration
    (get_server_details() + template_url); it must equal what the private
    BaseSDK._get_url(None, None) of the generated operations gives, with an
    explicit server_url (as the module always passes) and with the SDK's
    templated default server."""
    # Mocked clients, as everywhere else here: an SDK left to build its own
    # httpx clients sets up TLS, which can abort a forked test worker on macOS.
    transport = httpx.MockTransport(lambda request: httpx.Response(200))
    sdk = openapi.SDK(client=httpx.Client(transport=transport), async_client=httpx.AsyncClient(transport=transport), **options)
    server_url, variables = sdk.sdk_configuration.get_server_details()
    generated = BaseSDK(sdk.sdk_configuration, parent_ref=sdk)._get_url(None, None)  # pylint: disable=protected-access

    assert template_url(server_url, variables) == generated


class TestPoll:
    """poll(), the wait behind the asynchronous creates and deletes: it stops
    as soon as the check is done, and never waits past the deadline."""

    def test_stops_as_soon_as_the_check_is_done(self, monkeypatch: pytest.MonkeyPatch):
        sleeps: List[float] = []
        monkeypatch.setattr(morpheus_utils.time, "sleep", sleeps.append)
        answers = iter([(False, "provisioning"), (False, "provisioning"), (True, "ok")])

        assert MorpheusModule.poll(float("inf"), 5, lambda: next(answers)) == (True, "ok")
        assert sleeps == [5, 5]

    def test_the_last_wait_ends_on_the_deadline(self, monkeypatch: pytest.MonkeyPatch):
        clock = [100.0]
        sleeps: List[float] = []
        checks: List[float] = []

        def sleep(seconds: float) -> None:
            sleeps.append(seconds)
            clock[0] += seconds

        def check() -> Tuple[bool, float]:
            checks.append(clock[0])
            return False, clock[0]

        monkeypatch.setattr(morpheus_utils.time, "monotonic", lambda: clock[0])
        monkeypatch.setattr(morpheus_utils.time, "sleep", sleep)

        assert MorpheusModule.poll(112.0, 5, check) == (False, 112.0)
        assert sleeps == [5, 5, 2]
        assert checks == [100.0, 105.0, 110.0, 112.0]


class TestApplianceVersion:
    """parse_appliance_version() and version_at_least(), behind
    require_appliance_version(): the rows the provider's gate_test.go checks
    its own gate against, and what counts as no version at all (the gate
    fails open on those)."""

    @pytest.mark.parametrize(
        ("text", "parsed"),
        [
            ("8.0.10", (8, 0, 10)),
            ("9.0.2.18", (9, 0, 2, 18)),
            ("8.0.10-rc1", (8, 0, 10)),
            ("8.0.10+build.7", (8, 0, 10)),
            (" 8.0.10 ", (8, 0, 10)),
            ("v8.0.10", (8, 0, 10)),
        ],
    )
    def test_parses_the_numeric_segments(self, text: str, parsed: Tuple[int, ...]):
        assert morpheus_utils.parse_appliance_version(text) == parsed

    @pytest.mark.parametrize("text", [None, "", "9", "dev", "unknown", 9, {"buildVersion": "9.0.1"}])
    def test_anything_without_two_numeric_segments_is_no_version(self, text: Any):
        assert morpheus_utils.parse_appliance_version(text) is None

    @pytest.mark.parametrize("version", ["8.0.8", "8.0.9", "8.0.9.4", "7.0.4", "8.0.1"])
    def test_blocks_below_the_minimum(self, version: str):
        assert not morpheus_utils.version_at_least(morpheus_utils.parse_appliance_version(version) or (), (8, 0, 10))

    @pytest.mark.parametrize("version", ["8.0.10", "8.0.10.1", "8.0.11", "8.1.0", "9.0.2.18", "8.0.10-rc1", " 8.0.10 ", "8.0.100"])
    def test_allows_at_or_above_the_minimum(self, version: str):
        assert morpheus_utils.version_at_least(morpheus_utils.parse_appliance_version(version) or (), (8, 0, 10))

    def test_a_missing_segment_counts_as_zero(self):
        assert morpheus_utils.version_at_least((8, 0, 10), (8, 0, 10, 0))
        assert not morpheus_utils.version_at_least((8, 0, 10), (8, 0, 10, 1))


class Failed(Exception):
    """fail_json() called: the module would have exited with these arguments."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(kwargs.get("msg"))
        self.kwargs = kwargs


def api_call_failure(explain: Any = None) -> Dict[str, Any]:
    """The arguments api_call() hands fail_json() for one API failure, with ``explain`` if given."""
    module = object.__new__(MorpheusModule)
    module.params = {}

    def fail_json(**kwargs: Any) -> None:
        raise Failed(**kwargs)

    module.fail_json = fail_json  # type: ignore[method-assign]
    body = '{"success":false,"errors":{"networkInterfaces":"Invalid network"}}'
    err = request_json_error(400, body, method="POST", url="https://morpheus.test/api/instances")

    with pytest.raises(Failed) as failed:
        with module.api_call("creating instance", explain=explain):
            raise err

    return failed.value.kwargs


def test_api_call_explain_appends_a_hint_and_never_replaces_the_error():
    """The shared api_call() hook the instance module's "Invalid network" explanation uses."""
    plain = api_call_failure()["msg"]
    assert plain.startswith("creating instance: ")

    seen: List[Exception] = []

    def explain(err: Exception) -> str:
        seen.append(err)
        return "Network 7 belongs to another resource pool."

    assert api_call_failure(explain)["msg"] == plain + "\n\nNetwork 7 belongs to another resource pool."
    assert seen and seen[0].__class__.__name__ == "SDKError"  # it receives the API error itself

    # Nothing to add, or an explanation that itself fails: the API's error stands alone.
    assert api_call_failure(lambda err: "")["msg"] == plain

    def broken(err: Exception) -> str:
        raise RuntimeError("lookup failed")

    failure = api_call_failure(broken)
    assert failure["msg"] == plain
    assert failure["status_code"] == 400
