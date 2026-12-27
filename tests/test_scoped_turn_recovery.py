import pathlib,unittest
R=pathlib.Path(__file__).resolve().parents[1]
class ScopedTURNRecovery(unittest.TestCase):
 def test_optional_groups_receive_a_consumable_manual_retry_not_blanket_permission(self):
  s=(R/'app/src/main/java/com/wdtt/client/GraphiteServerTurn.kt').read_text()
  self.assertIn('GraphitePendingRetryBudget(explicit,desired)',s)
  self.assertIn('guestPendingRetryBudget.consume(index)',s)
  self.assertIn('GraphiteTeams.fetch(context,profile,explicitRetry,index)',s)
 def test_background_budget_and_primary_group_are_excluded(self):
  s=(R/'app/src/main/java/com/wdtt/client/GraphitePendingRetryBudget.kt').read_text()
  self.assertIn('if(explicitConnect)(1 until channels)',s)
  self.assertIn('pending.remove(group)',s)
 def test_android_errors_are_scoped_and_old_process_cannot_write_to_new_process(self):
  s=(R/'app/src/main/java/com/wdtt/client/tunnel/TunnelManager.kt').read_text()
  self.assertIn('TURN_CREDS|error:$hash|UNAVAILABLE',s)
  self.assertIn('expectedProcess != null && proc !== expectedProcess',s)
  self.assertIn('writeGoCommand(line, expectedProcess)',s)
  self.assertNotIn('TURN_CREDS|error:cancelled',s)
 def test_native_error_routing_has_per_link_state(self):
  s=(R/'go_client/vk_account.go').read_text()
  self.assertIn('turnCredsFailures[link]',s)
  self.assertIn('accountFailureAfter(link, failureSequence)',s)
