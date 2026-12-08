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

## Cloud VM (Day 3)

Provider / region:
Instance type: (vCPU, RAM, disk) — price per hour:
Network: Public IP; HTTPS via Caddy + Let's Encrypt

| # | Step | Start | End | Minutes | Problems / notes |
|---|------|-------|-----|---------|------------------|
| 1 | Create VM + firewall / security group | | | | |
| 2 | SSH in, install Docker | | | | |
| 3 | Clone repo, create .env | | | | |
| 4 | Start app + seed data | | | | |
| 5 | Domain / DNS record | | | | |
| 6 | HTTPS working (Caddy) | | | | |
| 7 | Backup + nightly cron | | | | |
|   | **Total** | | | | |