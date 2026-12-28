"""Use the running production stack the way a new user would, through HTTPS and email.

The other tests run inside Django. This one covers what they cannot: the image, Gunicorn,
Caddy, the worker and the mail server. See test.env for how to start the stack.
"""

import http.client
import json
import os
import re
import ssl
import time
import urllib.request
from urllib.parse import parse_qsl, urlsplit
from uuid import uuid4

MAILPIT = f"http://127.0.0.1:{os.environ.get('MAIL_PORT', '8025')}/api/v1"
TLS = ssl._create_unverified_context()  # Caddy signs certificates for localhost itself
PASSWORD = "correct-horse-battery"


def call(method, path, body=None, token=None):
    connection = http.client.HTTPSConnection("localhost", context=TLS, timeout=15)
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    connection.request(method, path, json.dumps(body) if body is not None else None, headers)
    response = connection.getresponse()
    content = response.read()
    is_json = "json" in response.headers.get("Content-Type", "")
    return response.status, json.loads(content) if is_json else content


def expect(status, method, path, body=None, token=None):
    actual, data = call(method, path, body, token)
    assert actual == status, f"{method} {path}: expected {status}, got {actual}: {data}"
    print(f"ok  {status} {method} {path}")
    return data


def wait_for(description, attempt, seconds=60):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if result := attempt():
                return result
        except OSError:
            pass  # not listening yet
        time.sleep(0.5)
    raise SystemExit(f"Gave up waiting for {description}")


def emailed_link(address):
    """Return the uid and token from the newest message to this address."""

    def find():
        with urllib.request.urlopen(f"{MAILPIT}/search?query=to:{address}") as response:
            messages = json.load(response)["messages"]
        if not messages:
            return None
        with urllib.request.urlopen(f"{MAILPIT}/message/{messages[0]['ID']}") as response:
            text = json.load(response)["Text"]
        return dict(parse_qsl(urlsplit(re.search(r"https://\S+", text).group()).query))

    return wait_for("the email", find)


def main():
    wait_for("the app", lambda: call("GET", "/api/v1/articles/")[0] == 200)

    for path in ("/metrics", "/health/ready/", "/api/docs/"):
        expect(404, "GET", path)
    login_page = expect(200, "GET", "/admin/login/")
    expect(200, "GET", re.search(rb'href="(/static/[^"]+\.css)"', login_page).group(1).decode())

    account = {"email": f"{uuid4().hex}@example.com", "password": PASSWORD}
    expect(202, "POST", "/api/v1/auth/register/", account)
    expect(403, "POST", "/api/v1/auth/login/", account)  # not verified yet
    expect(204, "POST", "/api/v1/auth/email/verify/", emailed_link(account["email"]))
    tokens = expect(200, "POST", "/api/v1/auth/login/", account)

    article = {"title": "Hello", "body": "World"}
    created = expect(201, "POST", "/api/v1/articles/", article, tokens["access"])
    path = f"/api/v1/articles/{created['id']}/"
    expect(404, "GET", path)  # a draft
    expect(200, "POST", f"{path}publish/", token=tokens["access"])
    expect(200, "GET", path)

    refresh = {"refresh": tokens["refresh"]}
    expect(200, "POST", "/api/v1/auth/refresh/", refresh)
    expect(401, "POST", "/api/v1/auth/refresh/", refresh)  # works only once

    wrong = {**account, "password": "wrong"}
    statuses = [call("POST", "/api/v1/auth/login/", wrong)[0] for _ in range(5)]
    assert statuses == [401, 401, 401, 401, 429], statuses
    print("ok  locked out after 5 wrong passwords")


if __name__ == "__main__":
    main()
