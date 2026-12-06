#!/usr/bin/env python3
"""Mint a Google access token from GOOGLE_SERVICE_ACCOUNT_JSON (env) via JWT bearer flow."""
import json, os, time, urllib.request, urllib.parse, sys
import jwt

def get_token(scopes):
    raw = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not raw:
        raise SystemExit("GOOGLE_SERVICE_ACCOUNT_JSON not set")
    sa = json.loads(raw)
    now = int(time.time())
    claims = {
        "iss": sa["client_email"],
        "scope": " ".join(scopes),
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now,
        "exp": now + 3600,
    }
    assertion = jwt.encode(claims, sa["private_key"], algorithm="RS256")
    data = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": assertion,
    }).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["access_token"], sa["client_email"]

def api(token, url, method="GET", body=None):
    headers = {"Authorization": f"Bearer {token}"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw=r.read()
            if not raw: return r.status, {}
            return r.status, json.loads(raw)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:2000]

if __name__ == "__main__":
    t, email = get_token(["https://www.googleapis.com/auth/spreadsheets.readonly"])
    print("service account:", email)
    print("token ok, len", len(t))
