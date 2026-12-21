"""Apply a single local-domain change on the Linux host."""

import argparse
import fcntl
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from uuid import UUID, uuid4

HOSTS = Path("/etc/hosts")
NGINX = Path("/etc/nginx/conf.d/local-domains.conf")
DATA = Path("/var/lib/dns-setup")
STATE = DATA / "domains.json"
JOURNAL = DATA / "transaction.json"
BEGIN = "# BEGIN DNS Setup"
END = "# END DNS Setup"
NGINX_HEADER = "# Managed by DNS Setup\n"
PROBE_HOST = "dns-setup-probe.invalid"
REVISION = re.compile(r"add_header X-DNS-Setup-Revision ([a-f0-9]{32}) always;")
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
BLOCK = re.compile(rf"(?m)^{BEGIN}\n.*?^{END}(?:\n|$)", re.DOTALL)


def read(path):
    try:
        return path.read_bytes().decode("utf-8", errors="surrogateescape")
    except FileNotFoundError:
        return None


def write(path, content):
    """Replace a file atomically, preserving its permissions and ownership."""
    if content is None:
        path.unlink(missing_ok=True)
    else:
        metadata = path.stat() if path.exists() else None
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            try:
                temp.write(content.encode("utf-8", errors="surrogateescape"))
                temp.flush()
                if metadata:
                    os.fchown(temp.fileno(), metadata.st_uid, metadata.st_gid)
                    os.fchmod(temp.fileno(), stat.S_IMODE(metadata.st_mode))
                else:
                    os.fchmod(temp.fileno(), 0o644)
                os.fsync(temp.fileno())
                os.replace(temp.name, path)
            finally:
                Path(temp.name).unlink(missing_ok=True)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def normalize(domain, port):
    if not isinstance(domain, str):
        raise ValueError("Enter a valid domain name.")
    domain = domain.strip().lower()
    labels = domain.split(".")
    if (
        len(domain) > 253 or len(labels) < 2 or labels[-1].isdigit()
        or not all(LABEL.fullmatch(label) for label in labels)
        or labels[-1] == "localhost"
        or domain == PROBE_HOST
    ):
        raise ValueError("Enter a valid domain name, such as mydns1.test.")
    if type(port) is not int or not 1 <= port <= 65535 or port in {80, 8071}:
        raise ValueError("Enter a port from 1 to 65535 other than 80 or 8071.")
    return domain, port


def list_domains():
    return json.loads(read(STATE) or "[]")


def service_enabled():
    return json.loads(read(DATA / "service.json") or "true")


def requested_service(request):
    enabled = request.get("enabled")
    if type(enabled) is not bool:
        raise ValueError("The DNS service must be on or off.")
    return enabled


def ensure_readable_directory(path):
    # The companion uses a private umask for its Unix socket. The desktop
    # user still needs to traverse these root-owned directories.
    path.mkdir(mode=0o755, exist_ok=True)
    path.chmod(0o755)


def mapping_values(entry):
    """Return editable fields, with defaults for mappings from older installs."""
    return {
        "domain": entry["domain"],
        "port": entry["port"],
        "active": entry.get("active", True),
        "ssl": entry.get("ssl", False),
    }


def update_domains(domains, request):
    action = request["action"]
    if action == "add":
        entry = {
            "id": str(uuid4()),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    elif action in {"edit", "delete"}:
        domain_id = str(UUID(request["id"]))
        entry = next((item for item in domains if item["id"] == domain_id), None)
        if entry is None:
            raise ValueError("The domain no longer exists.")
        if mapping_values(entry) != request.get("previous"):
            raise ValueError("The mapping changed. Refresh and try again.")
        if action == "delete":
            return [item for item in domains if item["id"] != domain_id]
    else:
        raise ValueError("Unknown domain action.")

    domain, port = normalize(request["domain"], request["port"])
    active, ssl = request.get("active", True), request.get("ssl", False)
    if type(active) is not bool or type(ssl) is not bool:
        raise ValueError("Active and SSL must be on or off.")
    if any(item["domain"] == domain and item["id"] != entry["id"] for item in domains):
        raise ValueError(f"{domain} is already configured.")
    updated = {**entry, "domain": domain, "port": port, "active": active, "ssl": ssl}
    if action == "add":
        domains = [updated, *domains]
    else:
        domains = [updated if item["id"] == entry["id"] else item for item in domains]
    active_domains = [item for item in domains if item.get("active", True)]
    if any(item.get("ssl", False) for item in active_domains) and any(
        item["port"] == 443 for item in active_domains
    ):
        raise ValueError("SSL uses port 443 on the host. Move or pause any route targeting port 443 first.")
    return domains


def render_hosts(current, domains):
    if current is None:
        raise ValueError("/etc/hosts is missing.")
    matches = list(BLOCK.finditer(current))
    lines = current.splitlines()
    if lines.count(BEGIN) != len(matches) or lines.count(END) != len(matches) or len(matches) > 1:
        raise ValueError("The DNS Setup block in /etc/hosts is malformed.")
    unmanaged = BLOCK.sub("", current)
    existing = {
        name.rstrip(".").lower()
        for line in unmanaged.splitlines()
        for name in line.partition("#")[0].split()[1:]
    }
    for item in domains:
        if item["domain"] in existing:
            raise ValueError(f'{item["domain"]} already exists in /etc/hosts.')
    if not domains:
        return unmanaged
    entries = "".join(f'127.0.0.1\t{item["domain"]}\n' for item in domains)
    block = f"{BEGIN}\n{entries}{END}\n"
    if matches:
        return BLOCK.sub(lambda _: block, current)
    separator = "\n" if current and not current.endswith("\n") else ""
    return current + separator + block


def openssl(*args):
    result = subprocess.run(
        ["/usr/bin/openssl", *args], capture_output=True, text=True,
        timeout=15, check=False,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "OpenSSL command failed.")


def ensure_certificate(domain):
    """Issue a self-signed certificate whose only DNS identity is this domain."""
    parent = DATA / "certificates"
    ensure_readable_directory(parent)
    directory = parent / domain
    ensure_readable_directory(directory)
    key = directory / "key.pem"
    certificate = directory / "cert.pem"
    if key.is_file() and certificate.is_file():
        try:
            openssl("x509", "-in", str(certificate), "-noout", "-checkend", "86400")
            return
        except RuntimeError:
            pass
    with tempfile.TemporaryDirectory(dir=directory) as staging:
        temporary_key = Path(staging) / "key.pem"
        if not key.is_file():
            openssl(
                "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048",
                "-out", str(temporary_key),
            )
            temporary_key.chmod(0o600)
            os.replace(temporary_key, key)
        temporary_cert = Path(staging) / "cert.pem"
        openssl(
            "req", "-new", "-x509", "-sha256", "-days", "365", "-key", str(key),
            "-subj", "/CN=DNS Setup local development",
            "-addext", f"subjectAltName=DNS:{domain}",
            "-addext", "basicConstraints=critical,CA:FALSE",
            "-addext", "extendedKeyUsage=serverAuth",
            "-out", str(temporary_cert),
        )
        temporary_cert.chmod(0o644)
        os.replace(temporary_cert, certificate)


def render_nginx(domains):
    if not domains:
        return None
    config = NGINX_HEADER + f"""
map $http_upgrade $dns_setup_connection {{
    default upgrade;
    '' close;
}}

server {{
    listen 127.0.0.1:80 default_server;
    server_name {PROBE_HOST};
    add_header X-DNS-Setup-Revision {uuid4().hex} always;
    return 404;
}}
"""
    if any(item.get("ssl", False) for item in domains):
        config += """
server {
    listen 127.0.0.1:443 ssl default_server;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_reject_handshake on;
}
"""
    for item in domains:
        tls = ""
        if item.get("ssl", False):
            directory = DATA / "certificates" / item["domain"]
            tls = f"""    listen 127.0.0.1:443 ssl;
    ssl_certificate {directory / "cert.pem"};
    ssl_certificate_key {directory / "key.pem"};
    if ($scheme = http) {{ return 308 https://{item["domain"]}$request_uri; }}
"""
        config += f"""
server {{
    listen 127.0.0.1:80;
{tls}    server_name {item["domain"]};
    location / {{
        proxy_pass http://127.0.0.1:{item["port"]};
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $dns_setup_connection;
    }}
}}
"""
    return config


def nginx(*args):
    result = subprocess.run(
        ["/usr/sbin/nginx", *args], capture_output=True, text=True,
        timeout=15, check=False,
    )
    if result.returncode or "conflicting server name" in result.stderr:
        raise RuntimeError(result.stderr.strip() or "Nginx command failed.")
    return result.stdout


def check_nginx(domains):
    config = nginx("-T")
    if not domains:
        return
    own_config = f"# configuration file {NGINX}:"
    if own_config not in config:
        raise ValueError(f"Nginx must include {NGINX}.")
    names = {item["domain"] for item in domains}
    for section in re.split(r"(?m)(?=^# configuration file )", config):
        if section.startswith(own_config + "\n"):
            continue
        uncommented = re.sub(r"(?m)#.*$", "", section)
        for directive in re.findall(r"\bserver_name\s+([^;]+);", uncommented):
            configured = {name.strip("'\"").lstrip(".").lower() for name in directive.split()}
            conflicts = names & configured
            if conflicts:
                raise ValueError(f"{', '.join(sorted(conflicts))} already exists in Nginx.")


def reload_nginx(config, previous):
    nginx("-s", "reload")
    # Nginx acknowledges the signal before its workers load the new config.
    # Wait for the loopback listener to serve the expected revision.
    revision = REVISION.search(config or "")
    old_revision = REVISION.search(previous or "")
    if not revision and not old_revision:
        return
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        connection = HTTPConnection("127.0.0.1", timeout=0.5)
        try:
            connection.request("HEAD", "/", headers={"Host": PROBE_HOST})
            header = connection.getresponse().getheader("X-DNS-Setup-Revision")
            if header == (revision[1] if revision else None):
                return
        except ConnectionRefusedError:
            if revision is None:
                return
        except (OSError, HTTPException):
            pass
        finally:
            connection.close()
        time.sleep(0.1)
    raise RuntimeError("Nginx did not load the expected DNS Setup configuration.")


def restore(snapshot, reload_needed):
    replaced = read(NGINX)
    for path in (NGINX, HOSTS, STATE, DATA / "service.json"):
        if str(path) not in snapshot:
            continue
        previous = snapshot[str(path)]
        if read(path) != previous:
            write(path, previous)
    if reload_needed:
        nginx("-t")
        reload_nginx(snapshot[str(NGINX)], replaced)
    write(JOURNAL, None)


def apply(request):
    ensure_readable_directory(DATA)
    with (DATA / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        interrupted = read(JOURNAL)
        if interrupted:
            restore(json.loads(interrupted), reload_needed=True)

        domains = list_domains()
        enabled = service_enabled()
        toggle = request["action"] == "set-service"
        if toggle:
            requested = requested_service(request)
            if requested == enabled:
                return domains
            enabled = requested
        else:
            if not enabled:
                raise ValueError("Turn on the DNS service before updating domains.")
            domains = update_domains(domains, request)

        service_file = DATA / "service.json"
        snapshot = {str(path): read(path) for path in (NGINX, HOSTS, STATE, service_file)}
        previous_nginx = snapshot[str(NGINX)]
        if previous_nginx is not None and not previous_nginx.startswith(NGINX_HEADER):
            raise ValueError(f"{NGINX} already exists and is not managed by DNS Setup.")
        active_domains = [item for item in domains if enabled and item.get("active", True)]
        hosts = render_hosts(snapshot[str(HOSTS)], active_domains)
        for item in active_domains:
            if item.get("ssl", False):
                ensure_certificate(item["domain"])
        config = render_nginx(active_domains)
        write(JOURNAL, json.dumps(snapshot))
        reload_needed = False
        try:
            write(NGINX, config)
            check_nginx(active_domains)
            write(HOSTS, hosts)
            reload_needed = True
            reload_nginx(config, previous_nginx)
            if toggle:
                write(service_file, json.dumps(enabled) + "\n")
            else:
                write(STATE, json.dumps(domains, indent=2) + "\n")
            write(JOURNAL, None)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            restore(snapshot, reload_needed)
            raise
    return domains


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol-version", action="version", version="3")
    parser.add_argument("request", help="JSON containing the approved domain change")
    args = parser.parse_args()
    if os.geteuid() != 0:
        sys.exit("Run the installed helper with sudo.")
    try:
        domains = apply(json.loads(args.request))
    except (ValueError, OSError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(json.dumps({"error": str(error)}))
        sys.exit(1)
    print(json.dumps({"domains": domains}))


if __name__ == "__main__":
    main()
