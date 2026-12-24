import io,json,pathlib,sys,unittest,urllib.error
from unittest.mock import patch
R=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'app/src/main/assets'))
import graphite_gateway as gateway
class QuotaGatewayTests(unittest.TestCase):
 def simulate(self,body,status=409):
  error=urllib.error.HTTPError('https://127.0.0.1:56004/admin/passwords',status,'conflict',{},io.BytesIO(json.dumps({'error':body}).encode()))
  with patch.object(gateway.ssl,'create_default_context') as ctx,patch.object(gateway.pathlib.Path,'read_text',return_value='test-token'),patch.object(gateway.urllib.request,'build_opener') as factory:
   factory.return_value.open.side_effect=error
   with self.assertRaises(gateway.ApiError) as caught:gateway.native_https('POST','/admin/passwords',{'label':'test'})
   return caught.exception
 def test_limit_is_safely_forwarded(self):
  e=self.simulate('password limit reached (max 100)');self.assertEqual(409,e.status);self.assertEqual('USER_LIMIT_REACHED:100',e.message)
 def test_private_details_are_not_reflected(self):
  e=self.simulate('secret-subscription-token');self.assertNotIn('secret-subscription-token',e.message)
 def test_unrecognized_limits_are_not_reflected(self):
  self.assertEqual('Native administration rejected operation',self.simulate('password limit reached (max password=private)').message)
 def test_device_reset_requires_confirmation_and_never_deletes_users(self):
  s=(R/'app/src/main/java/com/wdtt/client/GraphiteAdminUi.kt').read_text()
  self.assertIn('pendingUnbind',s);self.assertIn('ссылки', (R/'RELEASE-NOTES-1.0.1.md').read_text())
  chunk=s.split('suspend fun unbindDevices',1)[1].split('fun subscriptionLink',1)[0]
  self.assertIn('AdminApiClient.unbindDevice',chunk)
  for forbidden in ('deletePassword','deactivatePassword','activatePassword'):self.assertNotIn(forbidden,chunk)
 def test_capacity_preflight_precedes_call_creation(self):
  s=(R/'app/src/main/java/com/wdtt/client/GraphiteAdminUi.kt').read_text()
  self.assertLess(s.index('if(entry==null)GraphiteAdminApi.ensureCapacity(server)'),s.index('GraphiteServerVkAdmin.createCalls(server,calls.toInt()-existing.size)'))
