import pathlib,unittest,xml.etree.ElementTree as ET
R=pathlib.Path(__file__).resolve().parents[1];M=R/'app/src/main'
class NextIdentity(unittest.TestCase):
 def test_package(self):
  s=(R/'app/build.gradle.kts').read_text()
  for v in ['applicationId = "net.graphite.next"','versionName = "1.0.0"','versionCode = 1']:self.assertIn(v,s)
 def test_update_repository(self):
  self.assertIn('private const val GITHUB_REPO = "graphite-next"',(M/'java/com/wdtt/client/update/AppUpdate.kt').read_text())
  self.assertIn('/QWTFDTT/graphite-next/releases/download/',(M/'java/com/wdtt/client/GraphiteReleasePolicy.kt').read_text())
 def test_shortcuts(self):
  for e in ET.parse(M/'res/xml/shortcuts.xml').getroot().iter('intent'):self.assertEqual('net.graphite.next',e.get('{http://schemas.android.com/apk/res/android}targetPackage'))
 def test_provider(self):
  s=(M/'AndroidManifest.xml').read_text();self.assertIn('${applicationId}.fileprovider',s);self.assertIn('android:label="Graphite Next"',s);self.assertNotIn('net.qwdtt.client',s)
  tile=(M/'java/com/wdtt/client/QuickToggleTileService.kt').read_text()
  self.assertNotIn('startActivityAndCollapse(intent)',tile)
  self.assertIn('startActivityAndCollapse(pendingIntent)',tile)
  self.assertIn('pendingIntent.send()',tile)
  namespace='{http://schemas.android.com/apk/res/android}'
  for e in ET.parse(M/'AndroidManifest.xml').getroot().iter('data'):
   if e.get(namespace+'pathPattern') is not None:self.assertTrue(e.get(namespace+'host'))
