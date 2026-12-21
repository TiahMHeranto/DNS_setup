"""Display the proposed change and run sudo on the terminal's TTY."""

import json
import subprocess
import sys
from pathlib import Path


def describe(entry):
    status = "active" if entry["active"] else "paused"
    protocol = "HTTPS" if entry["ssl"] else "HTTP"
    return f"{entry['domain']} → 127.0.0.1:{entry['port']} ({status}, {protocol})"


def main():
    payload, receipt, helper = sys.argv[1:]
    request = json.loads(payload)
    action = request["action"]
    if action in {"edit", "delete"}:
        print(f"Current mapping: {describe(request['previous'])}")
    if action in {"add", "edit"}:
        print(f"Requested mapping: {describe(request)}")
    if action == "set-service":
        action = "starting DNS Setup" if request["enabled"] else "stopping DNS Setup"
        print("Saved domains will be kept.")
    print(f"Authorize {action} with your sudo password, or close this terminal to cancel.", flush=True)
    try:
        result = subprocess.run(
            ["/usr/bin/sudo", "-k", "--", helper, payload],
            stdout=subprocess.PIPE, text=True, check=False,
        )
        response = json.loads(result.stdout) if result.stdout else {
            "error": "Authorization was canceled or the host helper could not run."
        }
    except OSError as error:
        response = {"error": str(error)}
    Path(receipt).write_text(json.dumps(response))


if __name__ == "__main__":
    main()
