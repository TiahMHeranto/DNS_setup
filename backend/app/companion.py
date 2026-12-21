"""Run on the workstation as the desktop user to authorize domain changes."""

import fcntl
import json
import os
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from .host_config import list_domains, normalize, requested_service, service_enabled, update_domains

RUNTIME = Path(__file__).resolve().parents[2] / ".runtime"
HELPER = "/usr/local/sbin/dns-setup-apply"
APPROVAL = threading.Lock()


def approve(request, terminal):
    if not APPROVAL.acquire(blocking=False):
        raise ValueError("A domain change is already awaiting approval.")
    try:
        # Validate before opening the password prompt. The root helper repeats
        # these checks under its host lock.
        if request["action"] == "set-service":
            if requested_service(request) == service_enabled():
                return list_domains()
        else:
            if not service_enabled():
                raise ValueError("Turn on the DNS service before updating domains.")
            update_domains(list_domains(), request)
        with tempfile.TemporaryDirectory(prefix="dns-setup-") as directory:
            receipt = Path(directory) / "result.json"
            subprocess.run(
                [
                    terminal, "-T", "DNS Setup authorization", "-e",
                    sys.executable, "-I", str(Path(__file__).with_name("prompt.py")),
                    json.dumps(request), str(receipt), HELPER,
                ],
                check=False,
            )
            if not receipt.exists():
                raise ValueError("Authorization window closed or could not open. Refresh to check the current mappings.")
            result = json.loads(receipt.read_text())
            if "error" in result:
                raise ValueError(result["error"])
        return list_domains()
    finally:
        APPROVAL.release()


class DomainRequest(socketserver.StreamRequestHandler):
    def dispatch(self, request):
        action = request["action"]
        if action == "list":
            return {"domains": list_domains()}
        if action not in {"add", "edit", "delete"}:
            raise ValueError("Unknown domain action.")
        if action in {"add", "edit"}:
            request["domain"], request["port"] = normalize(request["domain"], request["port"])
        return {"domains": approve(request, self.server.terminal)}

    def handle(self):
        self.request.settimeout(5)
        try:
            request = json.loads(self.rfile.readline(4096))
            result = self.dispatch(request)
        except (ValueError, OSError, KeyError, TypeError) as error:
            result = {"error": str(error)}
        try:
            self.wfile.write(json.dumps(result).encode() + b"\n")
        except (BrokenPipeError, ConnectionResetError):
            pass


class Companion(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True


class RoutingWorker:
    """Own the domain companion socket while the DNS service is enabled."""

    def __init__(self, path, terminal):
        self.path = path
        self.terminal = terminal
        self.server = None
        self.thread = None
        self.lock = threading.Lock()

    def sync(self):
        with self.lock:
            enabled = service_enabled()
            if enabled and self.server is None:
                self.path.unlink(missing_ok=True)
                self.server = Companion(str(self.path), DomainRequest)
                self.server.terminal = self.terminal
                self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
                self.thread.start()
            elif not enabled:
                self.stop()
            return enabled

    def stop(self):
        if self.server is not None:
            self.server.shutdown()
            self.thread.join()
            self.server.server_close()
            self.server = None
            self.thread = None
        self.path.unlink(missing_ok=True)


class ControlRequest(DomainRequest):
    def dispatch(self, request):
        action = request["action"]
        if action == "set-service":
            approve(request, self.server.terminal)
        elif action != "service-status":
            raise ValueError("Unknown service action.")
        enabled = self.server.worker.sync()
        return {"enabled": enabled, "domains": list_domains()}


def main():
    if os.geteuid() == 0:
        sys.exit("Start the companion as your desktop user.")
    terminal = shutil.which("xterm")
    if not terminal or not os.environ.get("DISPLAY"):
        sys.exit("Install xterm and run the companion from your graphical Linux session.")
    if not os.access(HELPER, os.X_OK):
        sys.exit("Install the host helper with bash scripts/install-host-helper.sh.")
    version = subprocess.run([HELPER, "--protocol-version"], capture_output=True, text=True)
    if version.returncode or version.stdout.strip() != "3":
        sys.exit("Update the host helper with bash scripts/install-host-helper.sh.")

    RUNTIME.mkdir(mode=0o700, exist_ok=True)
    RUNTIME.chmod(0o700)
    control_path = RUNTIME / "control.sock"
    with (RUNTIME / "companion.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("The DNS Setup companion is already running.")
        control_path.unlink(missing_ok=True)
        os.umask(0o077)
        worker = RoutingWorker(RUNTIME / "host.sock", terminal)
        try:
            with Companion(str(control_path), ControlRequest) as server:
                server.terminal = terminal
                server.worker = worker
                worker.sync()
                print("DNS Setup companion ready. Keep this terminal open.", flush=True)
                server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            with worker.lock:
                worker.stop()
            control_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
