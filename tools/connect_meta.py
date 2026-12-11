"""One-time Facebook Page (+ Instagram) connection. Run it yourself:

    python tools/connect_meta.py

You paste three things (secrets are hidden while you type):
  1. the Meta app secret  (developers.facebook.com > your app > App settings > Basic)
  2. a user access token  (Graph API Explorer > "Copy Token")
It turns the short token into a never-expiring Page token, finds the Instagram
account linked to the Page, and saves FB_PAGE_ID, FB_PAGE_TOKEN and IG_USER_ID as
GitHub secrets. No token is printed or written to disk. Run it again after linking
Instagram to the Page.
"""
import getpass
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO = "sandeepajayalath/amazon-autopost"
APP_ID = "1629405702275346"
PAGE_ID = "1506841285847805"          # Vitalux Easy Solution
GRAPH = "https://graph.facebook.com/v23.0"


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


def get(path, **params):
    url = f"{GRAPH}/{path}?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        msg = json.loads(e.read() or b"{}").get("error", {}).get("message", "")
        sys.exit(f"Facebook error {e.code} on {path.split('?')[0]}: {msg}")


def main():
    gh = gh_path()
    print(f"Meta connect for {REPO} (Page {PAGE_ID})")
    secret = getpass.getpass("Meta app secret (hidden): ").strip()
    user_token = getpass.getpass("User access token from Graph API Explorer (hidden): ").strip()
    if not secret or not user_token:
        sys.exit("Both values are required.")

    long_user = get("oauth/access_token", grant_type="fb_exchange_token", client_id=APP_ID,
                    client_secret=secret, fb_exchange_token=user_token)["access_token"]
    page = get(PAGE_ID, fields="name,access_token,instagram_business_account{id,username}",
               access_token=long_user)
    page_token = page.get("access_token")
    if not page_token:
        sys.exit("No Page token returned. Make sure you approved this Page in the Facebook pop-up.")

    info = get("debug_token", input_token=page_token, access_token=f"{APP_ID}|{secret}")["data"]
    expires = "never" if not info.get("expires_at") else "at a set time (not ideal)"
    print(f"Page: {page['name']}  (token expires: {expires})")

    print("\nSaving to GitHub secrets:")
    set_secret(gh, "FB_PAGE_ID", PAGE_ID)
    set_secret(gh, "FB_PAGE_TOKEN", page_token)
    ig = page.get("instagram_business_account")
    if ig:
        set_secret(gh, "IG_USER_ID", ig["id"])
        print(f"Instagram linked: @{ig.get('username')}")
    else:
        print("No Instagram linked to this Page yet: Instagram is skipped for now.")
    print("\nDONE: Facebook is connected.")


if __name__ == "__main__":
    main()
