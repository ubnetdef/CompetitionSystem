# Competition System

A containerized Flask rebuild of a competition scoring engine, team bank, and store. It is a clean implementation of the referenced workflows, not copied source code.

## Architecture

- **Flask** serves the Engine, Bank, Store, and Management areas with server-rendered pages and shared authentication.
- **PostgreSQL** stores accounts, competitions, scores, bank transactions, and store orders.
- **Scoring workers** poll PostgreSQL for due rounds and run service checks concurrently. Scale workers with Compose; each worker handles one round per competition at a time.
- **Caddy** is an optional reverse proxy that provisions TLS for the `engine`, `bank`, `store`, and `admin` subdomains.
- **Docker Compose** runs the web app, database, scoring workers, and optional proxy as separate services.

The web and scoring containers do not have Docker socket access. Challenge-container provisioning and arbitrary check plugins are not implemented.

## Install on a clean Ubuntu VM

The installer targets Ubuntu Server 24.04. It checks and installs missing Docker, Compose v2, and OpenSSL prerequisites; it does not install Python on the host. Application dependencies are built into the image.

```bash
git clone <repository-url>
cd CompetitionSystem
sudo bash scripts/setup.sh
```

Follow the prompts for the base domain and initial administrator. By default, the preview binds to `127.0.0.1:8080`; access it from your workstation through an SSH tunnel:

```bash
ssh -L 8080:127.0.0.1:8080 <your-vm>
```

Then open `http://127.0.0.1:8080`. Discord store notifications are optional; configure them later in **Management → Management Controls** or with `.env` fallback values.

For a reverse proxy on another host, run the setup script and set the web bind address to the VM interface the proxy can reach. Restrict that plain-HTTP port to the proxy with a firewall or network security rule; Docker-published ports may bypass UFW rules.

### Clean reinstall warning

`CLEAN_DOCKER_INSTALL=true` removes all containers, images, networks, volumes, and standard rootful Docker data/configuration from the VM, including resources used by other applications. Back up anything needed and do not use this on a shared Docker host.

```bash
sudo env CLEAN_DOCKER_INSTALL=true bash scripts/setup.sh
```

The script requires typing `WIPE ALL DOCKER DATA` to continue. It keeps the checkout and `.env`, so back them up or replace secrets if a fresh configuration is desired.

## Public deployment and updates

Point `engine`, `bank`, `store`, and `admin` DNS records at the VM. Set the cookie domain in `.env`, then start the public proxy. The installer enables secure session cookies by default; HSTS is sent only over HTTPS.

```dotenv
COOKIE_DOMAIN=.your-base-domain
```

```bash
sudo docker compose --profile public up -d --build --remove-orphans
```

Caddy manages certificates; the root domain is not served. To update an installed checkout, use `sudo bash scripts/update.sh`. The updater requires a clean, fast-forwardable checkout and an untracked `.env`, backs up PostgreSQL before migrations, preserves `.env` and Docker volumes, and verifies service health. Backups are retained under `~/competition-backups/updates`.

To move an existing installation, copy its `.env` and database backup to the VM. Run `sudo env DATABASE_IMPORT_ONLY=true bash scripts/setup.sh`, restore the database, then run `sudo bash scripts/setup.sh`.

To import a local Windows database, use `scripts/import_competition.ps1`. It transfers the database and required signing/encryption keys over SSH, backs up the target database and `.env`, and requires confirmation before replacement. The VM must already be installed and accessible through verified SSH host keys. Import backups are kept under `~/competition-backups/imports`.

For existing Engine mirrors using the old IP layout, run `sudo bash scripts/update_mirror_ip_layout.sh` from the project directory.

## First use

1. Sign in at `https://admin.<base-domain>` (or the private preview address).
2. Create team and staff accounts. There is no public registration or email dependency. **Disable** prevents sign-in; **Reset Password** lets an administrator or organizer set a replacement immediately; **Manage** changes usernames or removes accounts.
3. Use **Open Builder** to create a scoreboard: configure its details, device groups and IP templates, enroll teams, configure checks, and review.
4. Choose a lifecycle action: **Activate** publishes the board and starts scoring; **Deactivate** stops scoring and hides it; **Pause** stops scoring but keeps it public; **Remove** archives it. Archived boards are managed under **Management Controls → Archived boards**.
5. Add and publish store items. Purchases debit the team's simulated whole-dollar balance and remain pending until fulfilled or refunded.

Administrators have full access. Organizers manage competitions, accounts, and store operations; bank operators manage bank and store workflows; teams use their own bank, store, scoreboard, and team-check pages. The **Management** navigation label does not change access controls.

## Scoring and service checks

Supported checks are HTTP/HTTPS, DNS, ICMP ping, SSH authentication, HTTPS WinRM authentication, read-only LDAPS search, MySQL health, and read-only FTPS. A score-check template runs against each enrolled team's matching device-group host. Workers use PostgreSQL row locks to avoid duplicate round claims; abandoned rounds are marked failed after heartbeats expire.

SSH, WinRM, LDAP, MySQL, and FTPS credentials are encrypted at rest with `CHECK_CREDENTIAL_KEY`. Back up this key securely with `.env`; losing it makes saved check credentials unreadable. SSH host-key verification and WinRM TLS certificate validation are enabled by default. Standard checks do not run remote commands, execute arbitrary SQL, or write files.

Collapsed **Legacy compatibility** options can enable old behaviors, including plaintext credential transport, administrator-configured SSH/WinRM commands, user-configured SQL, and FTP writes. Use only on isolated competition networks.

Team-check credentials are distinct from UBNETDEF login passwords. Teams can update only their own allowed check fields; username changes remain organizer-controlled unless explicitly unlocked. Organizers and administrators can also hide teams from public standings, award reasoned bonus points, or reset scores. Adjustments are audited; bank transactions and check history remain unchanged.

## Bank, store, and notifications

All balances, prices, payouts, and rewards use whole US dollars. Bank operators and administrators can credit or debit teams, set balances, configure per-check uptime rewards, and review ledger activity. Clearing transactions requires a review step; linked store orders are refunded and limited stock is restored.

Store purchase notices can be sent to Discord. Configure an HTTPS webhook and numeric role ID in **Management → Management Controls**. The webhook URL is encrypted in the database with `CHECK_CREDENTIAL_KEY` and is not shown again after saving. The test-message action does not save unsaved settings. `.env` variables `DISCORD_STORE_WEBHOOK_URL` and `DISCORD_STORE_ROLE_ID` are optional fallbacks. Notification failures do not undo purchases.

## Operations

```bash
sudo docker compose ps
sudo docker compose logs -f web scoring-worker
sudo docker compose logs -f proxy
sudo docker compose up -d --scale scoring-worker=3 scoring-worker
```

`SCORING_THREADS` sets concurrent probes per worker (1–64; default 64). `SCORING_TICK_SECONDS` sets the worker poll interval (5–300 seconds; default 5). Competition intervals are 15–3,600 seconds. Keep worker replicas and thread counts within VM capacity.

Create the first administrator later, if needed:

```bash
sudo docker compose exec web flask --app app:create_app bootstrap-admin
```

## Development and tests

Create `.env` from `.env.example` and replace its placeholders with unique random values (`SECRET_KEY` and `CHECK_CREDENTIAL_KEY` must be 64 hexadecimal characters; `POSTGRES_PASSWORD` must be at least 48). The setup script generates these values automatically and refuses placeholders or undersized values. `SESSION_COOKIE_SECURE` is enabled by default; disable it only for trusted local HTTP testing. Then start the local stack:

```bash
docker compose up --build
```

The first run applies database migrations; no test data or default users are seeded. Redis is not required.

Run platform tests in the application image:

```bash
docker compose build web
docker compose run --rm --no-deps -v "$PWD:/workspace:ro" --entrypoint python web \
  -m unittest discover -s /workspace/tests -p "test_platform.py"
```

Setup and update script integration tests run in disposable Ubuntu 24.04 containers:

```bash
docker run --rm -v "$PWD:/workspace:ro" ubuntu:24.04 bash /workspace/tests/test_setup.sh
docker run --rm -v "$PWD:/workspace:ro" ubuntu:24.04 bash /workspace/tests/test_update.sh
```
