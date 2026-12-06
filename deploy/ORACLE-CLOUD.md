# Oracle Cloud ARM64 deployment

This runbook uses an OCI Ampere A1 instance running Ubuntu Server 24.04 LTS on ARM64. Nginx serves HTTPS, Gunicorn listens on a Unix socket, and PostgreSQL runs on the same instance. Use the existing [release runbook](README.md) for the approved release and GitHub publication sequence.

## Provision the instance and network

- In the OCI home region, select an Always Free-eligible `VM.Standard.A1.Flex` shape and the Ubuntu 24.04 ARM64 image. Verify available capacity, the current compute and storage allowances, and the total allocation across your tenancy before provisioning. Use a stable public IPv4 address and a public subnet with an internet gateway and an appropriate route. Confirm the instance’s SSH host key before connecting.
- Allow inbound TCP 22 only from your administration IP or through your approved bastion. Allow inbound TCP 80 and 443 for web traffic. Apply these rules in the OCI network security group and host firewall. Review security lists as well because a wider rule there can still permit traffic. Enable equivalent IPv6 rules only when using IPv6. Keep the current SSH session open and verify a second session before tightening host rules.
- Keep ports 5432 and 8000 closed to the internet. PostgreSQL uses the local Unix socket, and Gunicorn only listens on `/run/bibak/gunicorn.sock`. Keep break-glass console access available. Verify outbound DNS, HTTPS, system updates, and SMTP submission on TCP 587. OCI restricts outbound TCP 25 by default for applicable tenancies.

[OCI Always Free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) · [OCI compute security](https://docs.oracle.com/en-us/iaas/Content/Security/Reference/compute_security.htm) · [OCI outbound SMTP policy](https://docs.oracle.com/en-us/iaas/releasenotes/changes/f7e95770-9844-43db-916c-6ccbaf2cfe24/)

## Install services and prepare storage

After deployment approval, verify `dpkg --print-architecture` reports `arm64`, then install the Ubuntu packages.

```sh
sudo apt update
sudo apt install python3.12 python3.12-venv postgresql-16 postgresql-client-16 nginx certbot
```

Create a dedicated `bibak` service account without a login shell. Keep the reviewed application checkout at `/srv/bibak/app` and install dependencies into a Python 3.12 virtual environment at `/srv/bibak/venv`. Verify the environment on ARM64 using `python -m pip check` after installation. Gunicorn is installed from the pinned requirements.

Provision persistent storage for PostgreSQL data and uploads independently of application release directories. If using an attached OCI block volume for uploads, mount it by UUID at `/srv/bibak/media`, verify an actual mount after reboot, and set the mounted directory to `0700` with ownership by `bibak`. Add `RequiresMountsFor=/srv/bibak/media` in the service’s `[Unit]` section via a systemd drop-in when media is on a dedicated mount. Make `/srv/bibak/staticfiles` writable by the release account and readable by nginx. Keep `/media/` behind Django’s authorization route.

## Configure PostgreSQL and the application

Use PostgreSQL 16 from Ubuntu 24.04. When the database is on the same instance, configure PostgreSQL to use the local socket and disable TCP listening if it has no other consumers. In `pg_hba.conf`, keep administrative peer authentication and place a database- and role-specific `local` rule using `scram-sha-256` before any broader local rule. Use `\password` in an interactive administrative `psql` session to set secrets. Use a schema-owning migration role and a runtime role with only the database, schema, table and sequence privileges needed for normal requests. Configure default object privileges for the migration role or grant equivalent access after migrations.

Copy [the production environment example](production.env.example) to the restricted `/etc/bibak/production.env`. For this same-host setup, set `DB_HOST=/var/run/postgresql`, set `DB_SSLMODE=disable` for the local Unix socket, and omit `DB_SSLROOTCERT`. For any remote database, use the provider’s TLS configuration with certificate and hostname verification. Supply the new production signing key, the dedicated runtime DB credentials, and the new SMTP credential via the restricted environment file or an approved secret store. Use the console email backend for staging smoke tests. Use Gmail submission on TCP 587 with STARTTLS only after approved delivery testing.

Install [the systemd unit](bibak.service). Run deployment checks, migration planning, approved migrations using the migration role, and static collection as described in the [release runbook](README.md#release-sequence). The service reads its runtime credentials from the restricted environment file.

## Connect Porkbun DNS and issue HTTPS certificates

In the authoritative DNS zone, set the apex A record to the instance’s public IPv4 address and point `www` to the same address via an A record or a CNAME to the apex. Keep existing MX, TXT, and other unrelated records. Remove or replace obsolete web records during the approved cutover. Publish AAAA records only after IPv6 routing, firewall, and service reachability have been verified. Check authoritative DNS and public resolution before requesting certificates. [Porkbun DNS instructions](https://kb.porkbun.com/article/68-how-to-edit-dns-records)

1. Create the root-owned `/var/lib/letsencrypt` webroot with read and traverse permissions for nginx. Enable only the [HTTP bootstrap include](nginx-acme.conf) for these hostnames. Check nginx configuration before reloading.
2. Request both names with `sudo certbot certonly --webroot -w /var/lib/letsencrypt --cert-name bibakgenclik.org -d bibakgenclik.org -d www.bibakgenclik.org`. HTTP-01 requires public port 80. [Let’s Encrypt challenge types](https://letsencrypt.org/docs/challenge-types/)
3. Replace the bootstrap include with [the production nginx configuration](nginx.conf). Remove conflicting default virtual hosts through the normal host configuration workflow. Verify syntax, then reload. The production include keeps the ACME webroot reachable over port 80 and redirects other HTTP requests to HTTPS.
4. Check both names, the certificate chain, HTTP redirects, login and admin access, and the protected media route. Configure a Certbot deploy hook to validate and reload nginx after renewal, and run `certbot renew --dry-run`.

## Backups and recovery

Schedule protected PostgreSQL logical dumps using `pg_dump --format=custom`, plus backups of the private media volume. Store encrypted copies with restricted access outside the instance and use a retention schedule appropriate to the records. A disk snapshot alone does not replace a coordinated database and media backup. Verify a restore in staging and keep a documented way to rebuild the service, especially because OCI can reclaim idle Always Free compute. Review backup quota and costs before enabling scheduled volume backups. Never store database exports, media backups, or production environment files in Git.
