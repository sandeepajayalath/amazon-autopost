"""One-time Pinterest connection. Run it yourself:

    python tools/connect_pinterest.py

It asks for your Pinterest app ID and secret (typing is hidden), opens Pinterest
so you can approve access, lets you pick or create a board, and saves everything
as GitHub secrets with the GitHub CLI. No key is printed or written to disk.
"""
import base64
import getpass
import http.server
import json
import os
import secrets
import shutil
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
import webbrowser

REPO = "sandeepajayalath/amazon-autopost"
REDIRECT = "http://localhost:8085/"
SCOPES = "boards:read,boards:write,pins:read,pins:write"
API = "https://api.pinterest.com/v5"


def gh_path():
    for p in (shutil.which("gh"), r"C:\Program Files\GitHub CLI\gh.exe"):
        if p and os.path.exists(p):
            return p
    sys.exit("GitHub CLI (gh) not found.")


def set_secret(gh, name, value):
    r = subprocess.run([gh, "secret", "set", name, "-R", REPO], input=value, text=True,
                       capture_output=True)
    if r.returncode:
        sys.exit(f"Could not save {name}: {r.stderr.strip()}")
    print(f"  saved {name}")


def request(method, url, token=None, basic=None, form=None, body=None):
    headers = {}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if basic:
        headers["Authorization"] = "Basic " + base64.b64encode(basic.encode()).decode()
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Pinterest error {e.code}: {e.read().decode()[:300]}")


def wait_for_code(state):
    result = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state", [""])[0] == state and "code" in q:
                result["code"] = q["code"][0]
                msg = "Pinterest connected. You can close this tab and go back to the terminal."
            else:
                result["error"] = q.get("error", ["no code returned"])[0]
                msg = "Something went wrong. Go back to the terminal."
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(f"<h2>{msg}</h2>".encode())

        def log_message(self, *a):
            pass

    server = http.server.HTTPServer(("localhost", 8085), Handler)
    t = threading.Thread(target=server.handle_request)
    t.start()
    t.join(timeout=300)
    server.server_close()
    if "code" not in result:
        sys.exit(f"Approval not received: {result.get('error', 'timed out')}")
    return result["code"]


def main():
    gh = gh_path()
    print("Pinterest connect for", REPO)
    app_id = input("Pinterest App ID: ").strip()
    app_secret = getpass.getpass("Pinterest App secret key (hidden): ").strip()
    if not app_id or not app_secret:
        sys.exit("App ID and secret are required.")

    state = secrets.token_urlsafe(16)
    url = "https://www.pinterest.com/oauth/?" + urllib.parse.urlencode({
        "client_id": app_id, "redirect_uri": REDIRECT, "response_type": "code",
        "scope": SCOPES, "state": state})
    print("\nOpening Pinterest in your browser. Click 'Give access'.")
    webbrowser.open(url)
    code = wait_for_code(state)

    tokens = request("POST", f"{API}/oauth/token", basic=f"{app_id}:{app_secret}",
                     form={"grant_type": "authorization_code", "code": code,
                           "redirect_uri": REDIRECT})
    access, refresh = tokens["access_token"], tokens.get("refresh_token")
    if not refresh:
        sys.exit("Pinterest did not return a refresh token.")

    boards = request("GET", f"{API}/boards?page_size=100", token=access).get("items", [])
    print("\nYour boards:")
    for i, b in enumerate(boards, 1):
        print(f"  {i}. {b['name']}")
    print(f"  {len(boards) + 1}. Create a new board")
    choice = input("Pick a number: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(boards):
        board = boards[int(choice) - 1]
    else:
        name = input("New board name [Amazon Finds]: ").strip() or "Amazon Finds"
        board = request("POST", f"{API}/boards", token=access,
                        body={"name": name, "description": "Home, tech and seasonal finds. #ad",
                              "privacy": "PUBLIC"})
    print(f"Using board: {board['name']}")

    print("\nSaving to GitHub secrets:")
    set_secret(gh, "PINTEREST_APP_ID", app_id)
    set_secret(gh, "PINTEREST_APP_SECRET", app_secret)
    set_secret(gh, "PINTEREST_REFRESH_TOKEN", refresh)
    set_secret(gh, "PINTEREST_BOARD_ID", board["id"])
    print("\nDONE: Pinterest is connected.")


if __name__ == "__main__":
    main()
