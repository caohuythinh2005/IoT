#!/usr/bin/env python3
"""Sign in to the backend and print the access token, valid for one day.

    TOKEN=$(python3 tools/get_token.py shipper)
    curl "$API/lockers" -H "Authorization: Bearer $TOKEN"

The password is asked for, or read from standard input when that is not a terminal. The API address is
--api, else VITE_API_BASE_URL in web/.env.local, else the local backend.
"""
import argparse
import getpass
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[1] / "web" / ".env.local"
LOCAL_API = "http://127.0.0.1:8000/api/v1"


def default_api() -> str:
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "VITE_API_BASE_URL" and value.strip():
                return value.strip()
    return LOCAL_API


def sign_in(api: str, username: str, password: str) -> str:
    request = urllib.request.Request(api.rstrip("/") + "/auth/login", method="POST",
                                     data=json.dumps({"username": username, "password": password}).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)["access_token"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("username", help="for example shipper or admin")
    parser.add_argument("--api", default=default_api(), help="API base URL, ending in /api/v1")
    args = parser.parse_args()
    # Messages go to stderr so that only the token can be captured.
    print(f"API: {args.api}", file=sys.stderr)
    if sys.stdin.isatty():
        password = getpass.getpass(f"Password for {args.username}: ")
    else:
        password = sys.stdin.readline().rstrip("\r\n")
    try:
        print(sign_in(args.api, args.username, password))
    except urllib.error.HTTPError as error:
        print("Wrong username or password" if error.code == 401 else f"The API answered {error.code}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Cannot reach the API: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
