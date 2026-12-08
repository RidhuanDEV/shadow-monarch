# Single-VPS release path

For one server running Compose, systemd or PM2.

## What one server can promise

- A reload or a second instance behind the local proxy can make **application** releases nearly invisible.
- It cannot survive the host, its disk, its network or a reboot. Say this plainly; do not call it high availability.
- A breaking database change is not zero-downtime on any topology without expand-contract.

## Release

1. Build once (CI or a build step), tag with the commit. Do not build by hand on the server from a dirty tree.
2. Back up the database and confirm the backup file exists, has a plausible size and is copied off the host.
3. Run backward-compatible migrations.
4. Start the new version beside the old one (new Compose service or port, or `pm2 reload`), wait for readiness.
5. Switch the proxy upstream, test the configuration before reload.
6. Smoke the main user path. Watch errors and latency for an agreed window.
7. Keep the previous image and the previous proxy config until the window passes.

## Rollback

Point the proxy back to the previous version. Do not run a down migration under pressure; expand-contract keeps the old code working.

## Restore drill

A backup is unproven until restored. Restore into a throwaway database on another machine or container on a schedule, record duration (your real recovery time) and the newest row (your real data loss window). See `/shadow-resilience`.

## Never

No `--delete` syncs, no recursive removal of release folders in a script: move old releases aside and delete by hand.
