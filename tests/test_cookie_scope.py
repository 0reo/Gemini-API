"""Tests for issue #2: auth-status guard and cookie scope in the client.

`_parse_rpc_results` must not let a permission-denied reject from an arbitrary
RPC clobber a valid account status, and the `cookies` kwarg must populate the
jar with each entry's original scope instead of being silently dropped.
"""

from __future__ import annotations

import json
import time

from gemini_webapi import GeminiClient
from gemini_webapi.constants import GRPC, AccountStatus


def _batch_response(target_id: str, *, reject: int | None = None, body: str | None = None) -> str:
    """A batchexecute-style response: part[1]=rpc id, part[2]=body, part[5][0]=reject."""
    part = [None, target_id, body, None, None, [reject]]
    return ")]}'" + json.dumps([part])


def test_parse_rpc_guard_keeps_available_on_other_rpc_reject():
    """GET_USAGE_INFO rejecting with code 7 must not mark the account unauthenticated."""
    client = GeminiClient()
    client.account_status = AccountStatus.AVAILABLE

    parts = list(
        client._parse_rpc_results(
            _batch_response(GRPC.GET_USAGE_INFO, reject=7), GRPC.GET_USAGE_INFO
        )
    )

    assert parts == []
    assert client.account_status == AccountStatus.AVAILABLE


def test_parse_rpc_guard_clears_status_on_user_status_reject():
    """The user-status RPC itself rejecting with code 7 does mean unauthenticated."""
    client = GeminiClient()
    client.account_status = AccountStatus.AVAILABLE

    parts = list(
        client._parse_rpc_results(
            _batch_response(GRPC.GET_USER_STATUS, reject=7), GRPC.GET_USER_STATUS
        )
    )

    assert parts == []
    assert client.account_status == AccountStatus.UNAUTHENTICATED


def test_client_applies_scoped_cookies_kwarg():
    """Scoped entries keep host/path/secure; expired ones are skipped; the
    explicit 1PSID pair always wins for its own names."""
    entries = [
        {
            "name": "OSID",
            "value": "osid",
            "domain": "gemini.google.com",
            "path": "/app",
            "secure": False,
        },
        {"name": "SID", "value": "sid", "domain": ".google.com", "path": "/", "secure": True},
        {
            "name": "GONE",
            "value": "gone",
            "domain": ".google.com",
            "path": "/",
            "expires": time.time() - 10,
        },
        {
            "name": "__Secure-1PSID",
            "value": "override-me",
            "domain": ".google.com",
            "path": "/",
            "secure": True,
        },
    ]

    client = GeminiClient(secure_1psid="real-psid", secure_1psidts="real-ts", cookies=entries)

    jar = {c.name: c for c in client._cookies.jar}
    assert jar["OSID"].domain == "gemini.google.com"
    assert jar["OSID"].path == "/app"
    assert jar["OSID"].secure is False
    assert jar["SID"].domain == ".google.com"
    assert jar["SID"].secure is True
    assert "GONE" not in jar
    assert jar["__Secure-1PSID"].value == "real-psid"


def test_client_applies_flat_cookies_dict_with_default_scope():
    """The legacy name->value form (cli.py) lands on the default .google.com scope."""
    client = GeminiClient(cookies={"OSID": "osid"})

    jar = {c.name: c for c in client._cookies.jar}
    assert jar["OSID"].value == "osid"
    assert jar["OSID"].domain == ".google.com"
    assert jar["OSID"].path == "/"
    assert jar["OSID"].secure is True
