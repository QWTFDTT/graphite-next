#!/usr/bin/env python3
"""Root-only local health snapshots and verified, bounded Graphite backups.
No VPN restarts, VK API calls, remote uploads, or credential logging.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import ssl
import stat
import subprocess
import tarfile
import tempfile
import time
import urllib.request

STATE = Path('/var/lib/graphite-maintenance')
BACKUPS = Path('/var/backups/graphite')
REQUIRED = ('etc/wdtt/passwords.json', 'etc/wdtt/wg-keys.dat',
            'etc/wdtt/main.password', 'etc/graphite-control/admin.token')
OPTIONAL = ('usr/local/bin/wdtt-server', 'usr/local/sbin/graphite-pmtu',
            'usr/local/sbin/graphite-maintenance',
            'etc/systemd/system/wdtt.service',
            'etc/systemd/system/graphite-control.service',
            'etc/systemd/system/graphite-pmtu.service',
            'etc/systemd/system/graphite-health.service',
            'etc/systemd/system/graphite-health.timer',
            'etc/systemd/system/graphite-backup.service',
            'etc/systemd/system/graphite-backup.timer',
            'etc/sysctl.d/99-wdtt.conf', 'etc/sysctl.d/99-graphite-pmtu.conf')


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.state-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'w') as output:
            json.dump(value, output, sort_keys=True)
            output.flush()
            os.fsync(output.fileno())
        os.replace(name, path)
        dfd = os.open(str(path.parent), os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def verify_archive(path):
    with tarfile.open(path, 'r:gz') as archive:
        members = archive.getmembers()
        names = [m.name for m in members]
        if len(names) != len(set(names)) or 'MANIFEST.json' not in names:
            raise ValueError('Invalid archive manifest')
        manifest = json.load(archive.extractfile('MANIFEST.json'))
        if set(names) != set(manifest['files']) | {'MANIFEST.json'}:
            raise ValueError('Archive membership mismatch')
        for member in members:
            name = Path(member.name)
            if not member.isfile() or name.is_absolute() or '..' in name.parts:
                raise ValueError('Unsafe archive member')
            if member.name == 'MANIFEST.json':
                continue
            digest = hashlib.sha256()
            with archive.extractfile(member) as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b''):
                    digest.update(chunk)
            if digest.hexdigest() != manifest['files'][member.name]:
                raise ValueError('Archive integrity check failed')
        for required in REQUIRED:
            if required not in manifest['files']:
                raise ValueError('Required recovery file missing')
        for member in members:
            if member.name.endswith('.json') and member.name != 'MANIFEST.json':
                json.load(archive.extractfile(member))
    return len(manifest['files'])


def build_backup(root=Path('/'), directory=BACKUPS, keep=7, firewall=None):
    root, directory = Path(root), Path(directory)
    if keep < 1:
        raise ValueError('Retention must be positive')
    paths = set(OPTIONAL) | set(REQUIRED)
    for folder in ('etc/wdtt', 'etc/graphite-control', 'usr/local/lib/graphite-control'):
        parent = root / folder
        if parent.is_symlink():
            raise ValueError('Refusing symlinked configuration directory')
        if parent.exists():
            paths.update(str(p.relative_to(root)) for p in parent.iterdir()
                         if not p.is_dir() and not p.name.endswith('.log'))
    for unit in ('wdtt', 'graphite-control', 'graphite-pmtu'):
        folder = root / ('etc/systemd/system/' + unit + '.service.d')
        if folder.is_symlink():
            raise ValueError('Refusing symlinked drop-in directory')
        if folder.exists():
            paths.update(str(p.relative_to(root)) for p in folder.glob('*.conf'))
    content, modes = {}, {}
    for relative in sorted(paths):
        path = root / relative
        if path.is_symlink():
            raise ValueError('Refusing symlinked recovery file')
        if not path.exists():
            if relative in REQUIRED:
                raise ValueError('Required recovery file missing')
            continue
        if not path.is_file() or path.stat().st_size > 32 * 1024 * 1024:
            raise ValueError('Invalid recovery file')
        content[relative] = path.read_bytes()
        modes[relative] = stat.S_IMODE(path.stat().st_mode)
    if firewall is not None:
        content['recovery/iptables.rules'] = firewall.encode()
        modes['recovery/iptables.rules'] = 0o600
    manifest = {'version': 1, 'createdAt': int(time.time()),
                'files': {k: hashlib.sha256(v).hexdigest() for k, v in content.items()}}
    content['MANIFEST.json'] = json.dumps(manifest, sort_keys=True).encode()
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    if directory.is_symlink():
        raise ValueError('Refusing symlinked backup directory')
    directory.chmod(0o700)
    fd, temporary = tempfile.mkstemp(prefix='.graphite-', suffix='.tmp', dir=str(directory))
    os.close(fd)
    try:
        with tarfile.open(temporary, 'w:gz') as archive:
            for name, data in sorted(content.items()):
                member = tarfile.TarInfo(name)
                member.size, member.mode = len(data), modes.get(name, 0o600)
                member.uid = member.gid = 0
                member.mtime = int(time.time())
                archive.addfile(member, io.BytesIO(data))
        with open(temporary, 'rb') as archive:
            os.fsync(archive.fileno())
        count = verify_archive(temporary)
        stamp = datetime.datetime.utcnow().strftime('%Y%m%dT%H%M%S%fZ')
        final = directory / ('graphite-config-' + stamp + '.tar.gz')
        os.replace(temporary, final)
        dfd = os.open(str(directory), os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
        generated = sorted((p for p in directory.glob('graphite-config-*.tar.gz')
                            if p.is_file() and not p.is_symlink()), reverse=True)
        for old in generated[keep:]:
            old.unlink()
        return {'ok': True, 'createdAt': int(time.time()), 'fileCount': count,
                'archive': str(final), 'size': final.stat().st_size}
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def api_ok(port, directory):
    directory = Path(directory)
    context = ssl.create_default_context(cafile=str(directory / 'admin.crt'))
    # Fixed loopback address; verify the exact locally configured trust anchor.
    context.check_hostname = False
    token = (directory / 'admin.token').read_text().strip()
    request = urllib.request.Request('https://127.0.0.1:%d/admin/info' % port,
                                     headers={'Authorization': 'Bearer ' + token})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=context), NoRedirect())
    with opener.open(request, timeout=3) as response:
        value = json.loads(response.read(65537))
        return response.status == 200 and value.get('feature') == 'graphite-subscription-v1'


def health(state=STATE):
    checks = {}
    def probe(name, action):
        try:
            checks[name] = bool(action())
        except Exception:
            checks[name] = False
    for service in ('wdtt', 'graphite-control'):
        probe(service + '_active', lambda service=service: subprocess.run(
            ['systemctl', 'is-active', '--quiet', service], timeout=3).returncode == 0)
    probe('vpn_interface', lambda: Path('/sys/class/net/wdtt0/mtu').read_text().strip() == '1280')
    probe('vpn_stats_fresh', lambda: time.time() - Path('/etc/wdtt/server.log').stat().st_mtime < 45)
    probe('native_api', lambda: api_ok(56004, '/etc/wdtt'))
    probe('control_api', lambda: api_ok(56002, '/etc/graphite-control'))
    for label, directory in [('native', '/etc/wdtt'), ('control', '/etc/graphite-control')]:
        probe(label + '_certificate', lambda directory=directory: subprocess.run(
            ['openssl', 'x509', '-in', directory + '/admin.crt', '-noout', '-checkend', '2592000'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3).returncode == 0)
    probe('backup_fresh', lambda: time.time() - json.loads(
        (Path(state) / 'last-backup.json').read_text())['createdAt'] < 36 * 3600)
    probe('disk_space', lambda: os.statvfs('/').f_bavail * os.statvfs('/').f_frsize > 1024 ** 3)
    snapshot = {'checkedAt': int(time.time()), 'ok': all(checks.values()), 'checks': checks}
    try:
        previous = json.loads((Path(state) / 'health.json').read_text())
    except (OSError, ValueError):
        previous = {}
    atomic_json(Path(state) / 'health.json', snapshot)
    failed = sorted(k for k, v in checks.items() if not v)
    if previous.get('checks') != checks:
        print('Graphite health: ' + ('OK' if not failed else 'FAILED ' + ','.join(failed)))
    return snapshot['ok']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['health', 'backup', 'status', 'verify'])
    parser.add_argument('archive', nargs='?')
    args = parser.parse_args()
    os.umask(0o077)
    if args.action == 'backup':
        firewall = subprocess.check_output(['iptables-save'], text=True, timeout=5)
        result = build_backup(firewall=firewall)
        atomic_json(STATE / 'last-backup.json', result)
        print('Graphite backup verified: %d files' % result['fileCount'])
    elif args.action == 'health':
        return 0 if health() else 1
    elif args.action == 'status':
        print((STATE / 'health.json').read_text())
    elif args.action == 'verify':
        if not args.archive:
            parser.error('archive path is required')
        print('Verified recovery files:', verify_archive(args.archive))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception:
        # Never log exceptions containing URLs, tokens, file data or request headers.
        print('Graphite maintenance failed; inspect local configuration and permissions.')
        raise SystemExit(1)
