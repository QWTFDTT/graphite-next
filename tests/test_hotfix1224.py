import pathlib,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
JAVA=ROOT/'app/src/main/java/com/wdtt/client'
class Hotfix1224Tests(unittest.TestCase):
 def test_retired_relay_is_absent_from_runtime(self):
  for path in JAVA.rglob('*.kt'):
   self.assertNotIn('31.76.39.127',path.read_text(),str(path))
 def test_direct_factory_keeps_tls_call_sites(self):
  self.assertIn('SocketFactory.getDefault()', (JAVA/'GraphiteControlRoute.kt').read_text())
  self.assertIn('socketFactory(GraphiteControlRoute.socketFactory)',(JAVA/'GraphiteSubscription.kt').read_text())
  self.assertNotIn('setSocketFactory',(JAVA/'GraphiteAdminBridge.kt').read_text())
 def test_empty_state_requires_success(self):
  self.assertIn('loaded && !loading && !failed && count == 0',(JAVA/'GraphiteAdminListPolicy.kt').read_text())
 def test_legacy_relay_preference_is_removed(self):
  self.assertIn('remove("control_relay_1220")',(JAVA/'GraphiteSubscription.kt').read_text())
 def test_upgrade_identity(self):
  text=(ROOT/'app/build.gradle.kts').read_text()
  for expected in ['applicationId = "net.graphite.next"','versionCode = 1','versionName = "1.0.0"']:self.assertIn(expected,text)
