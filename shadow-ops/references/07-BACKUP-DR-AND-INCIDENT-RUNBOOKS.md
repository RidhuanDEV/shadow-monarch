# 07 — Encrypted Offsite Database Backups, Disaster Recovery & Incident Runbooks

---

## 1. Encrypted offsite database backup (`backup-db.sh`)

PostgreSQL (`pg_dump -Fc`) or MySQL (`mysqldump --single-transaction`), encrypted in a pipe with `age`, uploaded with `rclone`, read back from the remote and compared, and only then pruned locally. The dump never touches disk in plaintext.

- `AGE_RECIPIENT` is a public key. Keep the private key off the database host and outside the backup bucket.
- Database passwords come from `PGPASSFILE` or a MySQL option file (mode `600`), not from the command line.
- `REMOTE` is an rclone path, for example `offsite:db-backups/app`. Use credentials that can write but not delete.

```bash
#!/usr/bin/env bash
set -euo pipefail
umask 077

: "${DB_ENGINE:?postgres or mysql}" "${DB_NAME:?}" "${AGE_RECIPIENT:?}" "${REMOTE:?}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/database}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
[[ "$DB_NAME" =~ ^[A-Za-z0-9_-]+$ ]] || { echo "CRITICAL: unsafe DB_NAME" >&2; exit 2; }
[[ "$RETENTION_DAYS" =~ ^[1-9][0-9]*$ ]] || { echo "CRITICAL: bad RETENTION_DAYS" >&2; exit 2; }

dump() {
  case "$DB_ENGINE" in
    postgres) pg_dump -h "${DB_HOST:-127.0.0.1}" -p "${DB_PORT:-5432}" -U "${DB_USER:-postgres}" -w -Fc --no-owner --no-acl "$DB_NAME" ;;
    mysql) mysqldump --defaults-extra-file="${MYSQL_OPTION_FILE:?}" --single-transaction --routines --triggers --events "$DB_NAME" ;;
    *) echo "CRITICAL: unknown DB_ENGINE $DB_ENGINE" >&2; return 2 ;;
  esac
}

mkdir -p "$BACKUP_DIR"
cd "$BACKUP_DIR"
FILE="${DB_NAME}_$(date -u +%Y%m%dT%H%M%SZ).${DB_ENGINE}.age"
trap 'rm -f "$FILE.partial"' EXIT

dump | age -r "$AGE_RECIPIENT" > "$FILE.partial"
[ -s "$FILE.partial" ] || { echo "CRITICAL: empty backup" >&2; exit 1; }
mv "$FILE.partial" "$FILE"
sha256sum "$FILE" > "$FILE.sha256"

rclone copyto --immutable "$FILE" "$REMOTE/$FILE"
rclone copyto --immutable "$FILE.sha256" "$REMOTE/$FILE.sha256"
LOCAL_SUM="$(cut -d' ' -f1 < "$FILE.sha256")"
REMOTE_SUM="$(rclone cat "$REMOTE/$FILE" | sha256sum | cut -d' ' -f1)"
[ "$LOCAL_SUM" = "$REMOTE_SUM" ] || { echo "CRITICAL: offsite copy differs" >&2; exit 1; }

find "$BACKUP_DIR" -maxdepth 1 -type f \( -name "${DB_NAME}_*.age" -o -name "${DB_NAME}_*.age.sha256" \) \
  -mtime +"$RETENTION_DAYS" -delete
echo "BACKUP_OK $FILE"
```

**What this does not prove.** A matching checksum shows the encrypted file arrived, not that it restores. On a separate restore host, at least monthly:

```bash
rclone copy "$REMOTE" . --include "$FILE" --include "$FILE.sha256"
sha256sum -c "$FILE.sha256"
age -d -i "$AGE_IDENTITY_FILE" "$FILE" | pg_restore --list > /dev/null   # decrypts and reads the archive index
```

Then restore into an isolated database and record RPO/RTO with `/shadow-resilience`. Remote retention, object lock (WORM) and alerts on a missing `BACKUP_OK` are configured at the storage provider and scheduler; this script does not set them.

---

## 2. Production Incident Triage Runbook (7-Layer Diagnostic Order)

When a production outage or latency spike occurs, inspect in strict layer order **before restarting or mutating anything**:

| Layer | Diagnostic Command (Linux VPS / Docker) | What to Check |
| :--- | :--- | :--- |
| **1. Disk & Inodes** | `df -h && df -i` | Is disk or inode usage at `100%`? (Docker logs, `/tmp`, or WAL files often fill disk and crash DB/Nginx). |
| **2. Memory & OOM** | `free -m && dmesg -T \| grep -iE "oom\|killed"` | Did the Linux kernel OOM-killer terminate `postgres`, `mysqld`, or `node`? |
| **3. Process / Container** | `docker ps -a` / `systemctl status app` / `pm2 status` | Is the container in a `Restarting` crash loop? Check exit code (`137` = OOM/SIGKILL, `1` = app crash). |
| **4. Reverse Proxy / SSL** | `sudo nginx -t && sudo tail -n 50 /var/log/nginx/error.log` | `502 Bad Gateway` (app down/wrong port), `504 Gateway Timeout` (slow DB query), or expired TLS cert? |
| **5. Application Logs** | `docker compose logs --tail=100 api` | Look for unhandled exceptions, missing env vars, or failed migrations. |
| **6. DB & Connections** | `SELECT state, count(*) FROM pg_stat_activity GROUP BY 1;` | Are connections maxed out (`idle in transaction` leak) or blocked on locks? |
| **7. External Dependencies** | `curl -Iv https://thirdparty.api` | Is a third-party gateway timing out without a hard timeout/circuit breaker? |
