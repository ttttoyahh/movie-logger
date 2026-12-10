# Setup log

Fill in one table per server. Times are approximate (based on message timestamps);
the totals become the "setup effort" results.

## Self-hosted server (laptop VM)

Host laptop: MacBook Pro — chip: ______ — RAM: ______ GB — SSD
VM: Multipass, Ubuntu 24.04 LTS, 2 vCPU, 4 GB RAM, 20 GB disk
Network: Laptop VM; public HTTPS via Tailscale Funnel (https://selfhost.tail90c48a.ts.net)
Date: 2026-12-08

| # | Step | Start | End | Minutes | Problems / notes |
|---|------|-------|-----|---------|------------------|
| 1 | Install Multipass, create VM | 05:22 | ~05:25 | ~3 | |
| 2 | Install Docker in VM | ~05:25 | ~05:27 | ~2 | |
| 3 | Clone repo, create .env | 05:27 | 05:36 | ~9 | Repo was missing Day 2 files (.env.example); had to copy hidden files and push again |
| 4 | Start app + seed data | 05:36 | 05:37 | ~1 | Mistyped `compose` without `docker`. Postgres image pull 10.2 s, app build 21.5 s, seed OK |
| 5 | Public HTTPS (Tailscale Funnel) | 05:37 | 05:43 | ~6 | Had to enable Funnel in the Tailscale admin page on first use. No domain or Caddy needed |
| 6 | Backup + nightly cron | 05:43 | 05:46 | ~3 | First backup 0.75 s, 1.2 MB. Cron line didn't save via editor; added with one command |
|   | **Total** | 05:22 | 05:46 | **~24** | About 10 of those minutes were troubleshooting |

## Cloud VM

Provider / region: AWS EC2, us-east-2 (Ohio)
Instance type: c7i-flex.large (2 vCPU, 4 GiB RAM, x86_64) + 20 GiB gp3 disk
Price: ~$0.085/hr on-demand (~$62/month) + Elastic IP $0.005/hr + disk ~$1.60/month
Plan: AWS Free plan (credits); c7i-flex.large is Free plan eligible
Network: Elastic IP; HTTPS via Caddy + Let's Encrypt (https://cloudofthemoviesproj.duckdns.org)
Server time zone changed from UTC to America/Chicago to match the self-hosted VM
Date: 2026-12-08

| # | Step | Start | End | Minutes | Problems / notes |
|---|------|-------|-----|---------|------------------|
| 1 | Choose instance + launch VM | 05:55 | ~06:12 | ~17 | Free plan limits instance types; picked c7i-flex.large to match 2 vCPU / 4 GB |
| 2 | Elastic IP + SSH in | ~06:12 | 06:25 | ~13 | SSH timed out at first (wrong IP / firewall rule); fixed and connected |
| 3 | Install Docker | 06:25 | ~06:27 | ~2 | |
| 4 | Clone repo, .env, start app + seed | ~06:27 | ~06:30 | ~3 | Postgres pull 3.7 s, app build 9.8 s (VM: 10.2 s / 21.5 s) |
| 5 | DuckDNS domain + HTTPS (Caddy) | ~06:30 | ~06:35 | ~5 | First subdomain didn't exist (NXDOMAIN); used a new one and the cert worked |
| 6 | Backup + nightly cron | ~06:35 | 06:37 | ~2 | Backup 0.39 s, 1.2 MB (VM: 0.75 s) |
| 7 | Verify health + phone test | 06:37 | 06:40 | ~3 | /health OK locally and over HTTPS |
|   | **Total** | 05:55 | 06:40 | **~45** | About 15 min were troubleshooting (instance choice, SSH) |


## Uptime notes
- 2026-12-08 06:50: both monitors started
- (date/time): Mac closed/asleep, planned (self-hosted down)