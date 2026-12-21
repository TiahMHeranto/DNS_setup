# Local Domain Setup

TiahM Domain Console routes workstation-local development names to services running on IPv4 loopback. Follow the [workstation setup guide](README.md#set-up-the-workstation) to install and run the app.

## Architecture

- A Docker Nginx gateway exposes the Next.js dashboard and FastAPI on `127.0.0.1:8071` by default. Domain mutations require a local dashboard origin.
- FastAPI uses separate Unix sockets for service control and domain changes inside the private `.runtime` directory. The mount is read-only in the backend container. The desktop controller and companion open xterm and invoke the root-owned helper with `sudo -k`, so sudo handles the password in the terminal.
- The service toggle persists in `/var/lib/dns-setup/service.json`. Turning it off removes the managed routes and closes the domain companion socket. The desktop controller stays available on its own socket for status and reactivation. Turning the service back on reapplies enabled routes from saved state before reopening the domain socket.
- The helper serializes writes, preserves entries outside its managed `/etc/hosts` block, and manages `/etc/nginx/conf.d/local-domains.conf`. It validates Nginx configuration before reload and waits for the new revision before committing applied state to `/var/lib/dns-setup/domains.json`. A failed change restores the previous hosts file, proxy configuration, and state. A later authorized operation recovers an interrupted transaction.
- An active route gets a hosts entry and a loopback Nginx virtual host. A paused route keeps its configuration in state. Routes with SSL enabled use a host-specific self-signed certificate and redirect HTTP to HTTPS. Their upstreams still speak HTTP. Saved mappings from older versions default to active with SSL off.
- The console reports configured domains, active routes, active SSL routes, and distinct upstream ports in use. Search and filtering affect the table, while the summary covers all configured routes.

## API

| Route | Behavior |
| --- | --- |
| `GET /api/health` | Check FastAPI readiness. |
| `GET /api/service` | Read the service state and saved domains. |
| `PUT /api/service` | Apply the requested `enabled` state after sudo authorization. |
| `GET /api/domains` | List applied mappings including `active` and `ssl` state. |
| `POST /api/domains` | Add a hostname and port, with optional `active` and `ssl` flags. |
| `PATCH /api/domains/{id}` | Update the hostname, port, active state, or SSL setting. |
| `DELETE /api/domains/{id}` | Remove the mapping and its active route. |
