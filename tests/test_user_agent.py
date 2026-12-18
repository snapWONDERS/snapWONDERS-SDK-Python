"""The SDK names itself in User-Agent so the service can tell its calls apart (#832)."""

import httpx

import snapwonders
from snapwonders._http import HttpTransport, build_user_agent


def test_default_user_agent_names_the_sdk_and_version():
    ua = build_user_agent()
    assert ua.startswith(f"snapwonders-python/{snapwonders.__version__} ")
    assert "python-httpx/" in ua


def test_app_prefix_goes_first():
    assert build_user_agent("my-app/2.0").startswith("my-app/2.0 snapwonders-python/")


def test_every_request_carries_it():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["ua"] = request.headers.get("User-Agent")
        seen["key"] = request.headers.get("X-Api-Key")
        return httpx.Response(200, json={"ok": True})

    t = HttpTransport("sw_x", user_agent="probe/1")
    t._client = httpx.Client(base_url=t.base_url, transport=httpx.MockTransport(handler), headers=t._client.headers)
    t.request("GET", "/api/status")
    assert seen["ua"].startswith("probe/1 snapwonders-python/")
    assert seen["key"] == "sw_x"
