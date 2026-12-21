# TiahM Domain Console

TiahM Domain Console maps development hostnames such as `mydns1.test` to services running on this Linux workstation. For example, `http://mydns1.test` can open an app listening on `127.0.0.1:8060`. The dashboard can switch the DNS service on or off and supports adding, editing, deleting, pausing, and resuming individual routes, plus local HTTPS, search, status filters, and sorting.

Host Nginx serves the routes and forwards HTTP and WebSockets to your local apps. A desktop companion opens a fresh sudo prompt for each change to `/etc/hosts` or Nginx. The dashboard and API run in Docker Compose.

## Set up the workstation

Use a graphical Ubuntu or Debian Linux session on the same machine as Docker and your development apps. xterm requires X11 or XWayland. Use a local account whose sudo policy requires a password.

### 1. Install Docker and Compose

If Docker already works for your account, skip the installation and check both commands:

```sh
docker info
docker compose version
```

On a fresh Ubuntu 24.04 workstation, you can use the [Ubuntu Docker packages](https://packages.ubuntu.com/noble-updates/docker-compose-v2):

```sh
sudo apt update
sudo apt install docker.io docker-compose-v2
sudo systemctl enable --now docker
```

For other supported releases, see the [Docker Engine guide for Ubuntu](https://docs.docker.com/engine/install/ubuntu/) or the [Docker Engine guide for Debian](https://docs.docker.com/engine/install/debian/). If your local Docker Engine denies access to the socket, you can run the Compose commands in this guide with `sudo`. Run the companion itself as your desktop user.

### 2. Install Nginx, xterm, and the host helper

In a terminal at the repository root:

```sh
sudo apt update
sudo apt install nginx xterm python3 openssl curl
sudo nginx -t
sudo systemctl enable --now nginx
bash scripts/install-host-helper.sh
```

Host Nginx must include `/etc/nginx/conf.d/*.conf` and have access to loopback port 80. Routes with SSL enabled also need loopback port 443.

### 3. Start the desktop companion

Run this from the repository root in a desktop terminal and keep it open:

```sh
bash scripts/start-companion.sh
```

Wait for **DNS Setup companion ready**. It creates the private `.runtime` directory and the sockets the API uses for service control and domain changes.

### 4. Start the dashboard

Open another terminal at the repository root:

```sh
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:8071/api/health
```

Open [TiahM Domain Console](http://127.0.0.1:8071). The health endpoint should return `{"status":"ok"}`.

## Turn DNS service on or off

Use the **DNS service** switch next to **Add domain**. Authorize either change in the xterm sudo prompt. Switching off removes the managed hosts entries and Nginx routes and stops the domain companion. Saved domains, individual pause settings, and certificates remain available. Switching back on restores the enabled routes and restarts the companion.

Keep the desktop terminal running while the service is off. Its lightweight controller listens for the next toggle, and Docker keeps serving the dashboard. The on/off setting persists across restarts. The toggle manages this project's routes in host Nginx, so unrelated sites can continue using the same Nginx service.

## Manage domains

1. Start your development app. For a quick test, run `python3 -m http.server 8060 --bind 127.0.0.1 --directory frontend/public` from the repository root in another terminal.
2. Click **Add domain**, enter `mydns1.test` and port `8060`, and submit. Enter your sudo password in the xterm window. Close the window before authenticating to cancel the change.
3. Click the URL in the domain row, or run `curl -i http://mydns1.test/`. Nginx handles the standard HTTP port and forwards to port 8060 on loopback.
4. Use **Edit** to change the domain or port and **Delete** to remove the route. Click its **Active** or **Paused** status to pause or resume routing. A paused mapping keeps its settings while its managed hosts entry and Nginx route are removed.
5. Search by domain or port, filter active and paused entries, or sort by date, name, and port.

Use `.test` names for local development. Adding a public hostname can override that site on this machine. Ports 80 and 8071 are reserved for routing and the dashboard. Port 443 must also be free of active upstream targets when SSL is enabled.

### Enable local HTTPS

Turn on the **SSL** switch for an active domain and approve the sudo prompt. Nginx redirects that domain's HTTP URL to HTTPS and continues to forward traffic to the app's HTTP port.

The helper generates a self-signed certificate per hostname. To verify HTTPS from the terminal, trust just that host certificate for the request:

```sh
curl --cacert /var/lib/dns-setup/certificates/mydns1.test/cert.pem https://mydns1.test/
```

For browser use, add the hostname's public `cert.pem` through your browser's certificate trust settings if it supports trusting a self-signed leaf certificate. Otherwise, use the HTTP route with SSL switched off for browser workflows. The certificate and private key are kept on the workstation so they can be reused when the route is re-enabled.

## Troubleshoot, update, and stop

| Symptom | What to do |
| --- | --- |
| Cannot reach the host companion | Install the host packages and helper, then run `bash scripts/start-companion.sh` in a graphical desktop terminal and click **Refresh**. |
| Permission denied for `/var/lib/dns-setup/domains.json` | Run `bash scripts/install-host-helper.sh` again to repair the state directory permissions, then click **Refresh**. |
| Docker reports a missing `.runtime` bind source | Start the companion first. To start only the dashboard before the companion, run `mkdir -p -m 700 .runtime`, then rerun Compose. |
| Dashboard port 8071 is already in use | Run `DNS_SETUP_PORT=8072 docker compose up -d --build --wait` and open `http://127.0.0.1:8072`. |
| An app returns 502 | Check the upstream directly with `curl -i http://127.0.0.1:8060/`. A containerized app must publish that port on the host. |
| An active name resolves incorrectly | Run `getent hosts mydns1.test`. It should report `127.0.0.1`. Confirm the mapping is active and check for a conflicting hosts entry or Nginx virtual host. |

After updating the repository, reinstall the helper, stop the previous companion with **Ctrl+C**, and start it again. Then rebuild the dashboard:

```sh
bash scripts/install-host-helper.sh
bash scripts/start-companion.sh
```

```sh
docker compose up -d --build --wait
```

To take the routes offline, turn off **DNS service** and wait for the dashboard to confirm. To shut down the dashboard and controller afterward, run `docker compose down` and press **Ctrl+C** in the companion terminal. If you shut down the dashboard while the service is on, the applied routes keep working.

See [the project description](project_description.md) for the architecture and API.

Copyright © TiahM
