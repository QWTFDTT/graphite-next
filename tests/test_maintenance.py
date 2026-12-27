"""Offline recovery tests; production configuration is never read or modified."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import stat
import tarfile
import tempfile
import unittest
from unittest import mock

SOURCE = Path(__file__).resolve().parents[1] / 'scripts/graphite_maintenance.py'
spec = importlib.util.spec_from_file_location('maintenance', SOURCE)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'root'
        self.backups = Path(self.temp.name) / 'backups'
        for relative in m.REQUIRED:
            p = self.root / relative
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('{}' if p.suffix == '.json' else 'synthetic-private-value')

    def test_backup_verifies_and_keeps_secrets_private(self):
        result = m.build_backup(self.root, self.backups, firewall='synthetic firewall')
        self.assertTrue(result['ok'])
        self.assertEqual(5, m.verify_archive(result['archive']))
        self.assertEqual(0o600, stat.S_IMODE(Path(result['archive']).stat().st_mode))
        self.assertEqual(0o700, stat.S_IMODE(self.backups.stat().st_mode))
        with tarfile.open(result['archive']) as archive:
            self.assertEqual(b'synthetic-private-value', archive.extractfile('etc/wdtt/main.password').read())
            self.assertEqual(b'synthetic firewall', archive.extractfile('recovery/iptables.rules').read())

    def test_retention_only_prunes_generated_backups(self):
        self.backups.mkdir()
        unrelated = self.backups / 'owner-keep.tar.gz'
        unrelated.write_text('keep')
        for _ in range(4):
            m.build_backup(self.root, self.backups, keep=2)
        self.assertEqual(2, len(list(self.backups.glob('graphite-config-*.tar.gz'))))
        self.assertEqual('keep', unrelated.read_text())

    def test_missing_required_input_does_not_prune_previous_backup(self):
        old = m.build_backup(self.root, self.backups)
        (self.root / m.REQUIRED[0]).unlink()
        with self.assertRaises(ValueError):
            m.build_backup(self.root, self.backups, keep=1)
        self.assertTrue(Path(old['archive']).exists())

    def test_live_stats_and_subdirectories_are_not_archived(self):
        (self.root / 'etc/wdtt/server.log').write_text('volatile data')
        nested = self.root / 'etc/wdtt/old-backups'
        nested.mkdir()
        (nested / 'unrelated').write_text('not configuration')
        result = m.build_backup(self.root, self.backups)
        with tarfile.open(result['archive']) as archive:
            self.assertNotIn('etc/wdtt/server.log', archive.getnames())
            self.assertFalse(any('old-backups' in name for name in archive.getnames()))

    def test_symlinked_recovery_input_is_rejected(self):
        target = self.root / m.REQUIRED[2]
        target.unlink()
        target.symlink_to('/etc/passwd')
        with self.assertRaises(ValueError):
            m.build_backup(self.root, self.backups)

    def test_invalid_json_is_rejected_before_publication(self):
        (self.root / m.REQUIRED[0]).write_text('broken JSON')
        with self.assertRaises(ValueError):
            m.build_backup(self.root, self.backups)
        self.assertEqual([], list(self.backups.glob('*.tar.gz')))
        self.assertEqual([], list(self.backups.glob('*.tmp')))

    def test_archive_tampering_is_detected(self):
        result = m.build_backup(self.root, self.backups)
        bad = Path(self.temp.name) / 'tampered.tar.gz'
        with tarfile.open(result['archive']) as src, tarfile.open(bad, 'w:gz') as dest:
            for member in src.getmembers():
                data = src.extractfile(member).read()
                if member.name == 'etc/wdtt/main.password':
                    data = b'changed'
                    member.size = len(data)
                dest.addfile(member, io.BytesIO(data))
        with self.assertRaisesRegex(ValueError, 'integrity'):
            m.verify_archive(bad)

    def test_atomic_status_is_private_and_has_no_partial_temp_files(self):
        path = Path(self.temp.name) / 'state/health.json'
        m.atomic_json(path, {'ok': True})
        m.atomic_json(path, {'ok': False})
        self.assertEqual({'ok': False}, json.loads(path.read_text()))
        self.assertEqual(0o600, stat.S_IMODE(path.stat().st_mode))
        self.assertEqual([path], list(path.parent.iterdir()))

    def test_no_credentials_in_backup_console_output(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            m.build_backup(self.root, self.backups)
        self.assertNotIn('synthetic-private-value', output.getvalue())

    def test_api_uses_fixed_loopback_and_local_trust_without_redirects(self):
        directory = self.root / 'etc/graphite-control'
        (directory / 'admin.crt').write_text('synthetic cert')
        response = mock.MagicMock()
        response.status = 200
        response.read.return_value = b'{"feature":"graphite-subscription-v1"}'
        opener = mock.MagicMock()
        opener.open.return_value.__enter__.return_value = response
        with mock.patch.object(m.ssl, 'create_default_context') as tls, mock.patch.object(m.urllib.request, 'build_opener', return_value=opener):
            self.assertTrue(m.api_ok(56002, directory))
            tls.assert_called_once_with(cafile=str(directory / 'admin.crt'))
            self.assertEqual('https://127.0.0.1:56002/admin/info', opener.open.call_args.args[0].full_url)
            self.assertEqual(3, opener.open.call_args.kwargs['timeout'])


if __name__ == '__main__':
    unittest.main()
