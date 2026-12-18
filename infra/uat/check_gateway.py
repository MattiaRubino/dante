"""Exercise private HTTP routing only. Cloudflare verifies real JWTs upstream."""

import json
import re
import time
from http.client import HTTPConnection

HOST = "uat.dantearc.com"


def check(
    path: str,
    expected: int,
    *,
    host: str = HOST,
    assertion: bool = True,
    cross_site: bool = False,
) -> bytes:
    headers = {"Host": host}
    if assertion:
        headers["Cf-Access-Jwt-Assertion"] = "internal-routing-test"
    client = HTTPConnection("gateway", 8080, timeout=5)
    try:
        if cross_site:
            headers.update(
                {
                    "Origin": "https://wrong.invalid",
                    "X-Dante-Client": "web",
                    "Sec-Fetch-Site": "cross-site",
                    "Content-Type": "application/json",
                }
            )
            client.request("POST", path, body=b"{}", headers=headers)
        else:
            client.request("GET", path, headers=headers)
        response = client.getresponse()
        if response.status != expected or "no-store" not in response.getheader("Cache-Control", ""):
            raise RuntimeError(f"Unexpected status or caching for {path}: {response.status}")
        if expected == 200 and (
            response.getheader("X-Frame-Options") != "DENY"
            or "frame-ancestors 'none'" not in response.getheader("Content-Security-Policy", "")
        ):
            raise RuntimeError(f"Missing framing protection for {path}")
        return response.read()
    finally:
        client.close()


for attempt in range(10):
    try:
        check("/", 403, assertion=False)
        break
    except OSError:
        if attempt == 9:
            raise
        time.sleep(1)

check("/", 404, host="wrong.invalid")
check("/api/v1/auth/session", 403, assertion=False)
if json.loads(check("/api/v1/auth/signin", 403, cross_site=True))["code"] != "security.csrf_failed":
    raise RuntimeError("Cross-site sign-in was not rejected by browser security")
check("/health/ready", 404)
check("/api/v1/unknown", 404)
check("/assets/missing.js", 404)
index = check("/", 200)
asset = re.search(rb'src="(/assets/[^"]+\.js)"', index)
if not asset or not check(asset[1].decode(), 200) or index != check("/home", 200):
    raise RuntimeError("Invalid SPA or missing entry bundle")
if json.loads(check("/api/v1/auth/session", 200)) != {"authenticated": False}:
    raise RuntimeError("Unexpected anonymous session")
