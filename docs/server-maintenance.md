# Local server health and verified configuration backups

These optional root-run maintenance units do not restart the VPN or control service, call VK, create calls, alter subscriptions, or upload data. They provide local health visibility and recovery material, not a throughput guarantee or an off-site disaster-recovery system.

## Health

`graphite-health.timer` runs approximately every minute. Checks cover both services, authenticated loopback APIs using the locally configured certificate trust anchors, the existing 1280-byte tunnel MTU, fresh VPN statistics, certificates valid for at least 30 days, free disk space, and a backup less than 36 hours old.

Only boolean check names and timestamps are stored in `/var/lib/graphite-maintenance/health.json`. Changes are recorded in the local system journal; external notifications are not configured. Failed checks return nonzero but do not automatically restart customer connections. Health checks never log request headers, bearer tokens, URLs containing subscriptions, or exception text.

## Backups

`graphite-backup.timer` runs daily at 04:15 server time with up to ten minutes of randomized delay. Seven successful archives are retained in `/var/backups/graphite`, a root-only 0700 directory. Archives are 0600 and contain credentials, so never publish, attach, or commit them. They are not independently encrypted; copy them off-site only to an owner-approved encrypted destination.

Included material: top-level WDTT and Graphite control configuration, keys and tokens, the server executable when present, control Python sources, relevant service units and overrides, maintenance and PMTU scripts, relevant network settings, and an IPv4 firewall snapshot. Volatile VPN statistics and nested historical backup folders are excluded. Required recovery inputs must exist; symlinked inputs are refused.

Every new archive is read back before publication. The verifier checks its member list, JSON syntax, required files, and every file's SHA-256 digest. Failed verification does not prune old successful archives. Atomic per-file source writes are respected, but this is not a coordinated transaction across all live configuration files. Retention only removes generated `graphite-config-*.tar.gz` archives in the managed directory.

## Installation

Review local paths and recovery requirements first. This layout expects the existing WDTT and Graphite services and their certificates/tokens.

```sh
install -d -m 0700 /var/lib/graphite-maintenance /var/backups/graphite
install -m 0755 scripts/graphite_maintenance.py /usr/local/sbin/graphite-maintenance
install -m 0644 scripts/graphite-health.service scripts/graphite-health.timer scripts/graphite-backup.service scripts/graphite-backup.timer /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/graphite-{health,backup}.{service,timer}
systemctl daemon-reload
systemctl start graphite-backup.service
systemctl start graphite-health.service
systemctl enable --now graphite-health.timer graphite-backup.timer
```

## Inspection and rollback

```sh
/usr/local/sbin/graphite-maintenance status
systemctl list-timers 'graphite-*' --all
journalctl -u graphite-health.service -u graphite-backup.service
/usr/local/sbin/graphite-maintenance verify /var/backups/graphite/CHOSEN_ARCHIVE.tar.gz
```

Disable the two timers and stop their maintenance services to suspend this feature. Do not disable the VPN, control, or PMTU service. Keep successful archives. On an existing installation, preserve previous files before installation and restore those copies if rolling back.

Do not unpack a recovery archive over a running production server as an unattended test. Verify it and restore into a private temporary directory first. Real recovery requires owner approval, reviewing the firewall snapshot, matching the server version, and planning any VPN interruption.

## Verification performed

- Ten new offline regression tests cover permissions, integrity/tamper detection, JSON validation, missing required inputs, retention, symlink rejection, exclusions, atomic health state, and fixed-loopback API trust handling.
- The complete local Python suite, including the separately staged broker fix, passed 217 tests.
- A live smoke check completed 24 authenticated local control requests with eight concurrent workers.
- A 30-file recovery archive was verified and restored into an isolated private temporary directory; production files were not replaced.

These checks are not Android-device tests, a VPN bandwidth benchmark, a greater-than-44-worker acceptance test, or a full server-loss recovery exercise.
