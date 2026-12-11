#!/usr/bin/env python3
"""Finish the GitHub publish for the dsh-vercel bundle.

Waits for the device grant the user approves in a browser, creates the public
repository, enables Pages for it, and pushes main over SSH.
"""
import json
import os
import pathlib
import subprocess
import time
import urllib.error
import urllib.request

CLIENT_ID = "Iv1.b507a08c87ecfe98"
DEVICE_FILE = pathlib.Path(os.environ.get("GH_DEVICE_FILE", "/tmp/ghdevice2.json"))
REPO_NAME = "dsh-vercel"
REPO_DIR = pathlib.Path("/home/ubuntu/dsh_workspace/dsh-vercel-repo")
TOKEN_PATH = pathlib.Path("/home/ubuntu/.config/gh/hosts.yml")
RAW_TOKEN_PATH = pathlib.Path("/home/ubuntu/.github-token")

device = json.loads(DEVICE_FILE.read_text())
deadline = time.time() + device.get("expires_in", 900)
token = None
attempt = 0

print(f"waiting for approval of {device['user_code']} …", flush=True)
while time.time() < deadline:
    attempt += 1
    body = urllib.parse.urlencode(
        {
            "client_id": CLIENT_ID,
            "device_code": device["device_code"],
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        }
    ).encode()
    req = urllib.request.Request(
        "https://github.com/login/oauth/access_token",
        data=body,
        headers={"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read())
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"[{attempt}] network error: {exc}", flush=True)
        time.sleep(device.get("interval", 5))
        continue
    if payload.get("access_token"):
        token = payload["access_token"]
        print(f"[{attempt}] authorized as {payload.get('user', 'unknown')}", flush=True)
        break
    print(f"[{attempt}] {payload.get('error')}", flush=True)
    time.sleep(device.get("interval", 5))

if not token:
    raise SystemExit("device grant expired or was denied")

req_probe = urllib.request.Request(
    "https://api.github.com/user",
    headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "dsh-vercel-publish"},
)
with urllib.request.urlopen(req_probe, timeout=120) as probe:
    granted = probe.headers.get("x-oauth-scopes", "")
print("granted scopes:", granted or "(none)", flush=True)
RAW_TOKEN_PATH.write_text(token + "\n")
RAW_TOKEN_PATH.chmod(0o600)
TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
TOKEN_PATH.write_text(
    "github.com:\n"
    f"    oauth_token: {token}\n"
    "    user: yuyaxiong\n"
    "    git_protocol: ssh\n"
)
TOKEN_PATH.chmod(0o600)
print("token stored", flush=True)


def api(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "dsh-vercel-publish",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode()
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode() or "{}")


status, repo = api(
    "POST",
    "/user/repos",
    {
        "name": REPO_NAME,
        "private": False,
        "description": "Vercel MCP connection for DeepSeek Harness: mounts @deepseek-ai/dsh-mcp-client against https://mcp.vercel.com with a bearer token from VERCEL_TOKEN.",
        "has_issues": True,
        "has_wiki": False,
        "auto_init": False,
    },
)
if status == 422:
    status, repo = api("GET", f"/repos/yuyaxiong/{REPO_NAME}")
    print(f"repo already exists ({status})", flush=True)
elif status not in (200, 201):
    print(f"repo creation failed: {status} {repo}", flush=True)
    raise SystemExit(1)
else:
    print(f"repo created: {repo.get('html_url')}", flush=True)

status, pages = api("PUT", f"/repos/yuyaxiong/{REPO_NAME}/pages", {"build_type": "workflow"})
if status not in (200, 201, 204, 409, 422):
    status, pages = api("POST", f"/repos/yuyaxiong/{REPO_NAME}/pages", {"source": {"branch": "main", "path": "/"}})
print(f"pages: {status} {json.dumps(pages)[:200]}", flush=True)

subprocess.run(["git", "remote", "remove", "origin"], cwd=REPO_DIR, capture_output=True)
subprocess.run(
    ["git", "remote", "add", "origin", "git@github.com:yuyaxiong/dsh-vercel.git"], cwd=REPO_DIR, check=True
)
push = subprocess.run(
    ["git", "push", "-u", "origin", "main"], cwd=REPO_DIR, capture_output=True, text=True
)
print(push.stdout[-800:], flush=True)
if push.returncode != 0:
    print(push.stderr[-800:], flush=True)
    raise SystemExit(push.returncode)
print("pushed main", flush=True)
