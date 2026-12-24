package com.wdtt.client
import org.junit.Assert.*
import org.junit.Test
class GraphiteAdminErrorsTest {
 @Test fun quotaCodeExplainsUserLimit(){val s=graphiteAdminMutationError(409,"USER_LIMIT_REACHED:100");assertTrue(s.contains("100 пользователей"));assertTrue(s.contains("Отвязка устройств"))}
 @Test fun legacyQuotaIsSupported(){assertTrue(graphiteAdminMutationError(409,"password limit reached (max 10)").contains("10 пользователей"))}
 @Test fun arbitraryPrivateResponseIsNeverDisplayed(){val secret="private-password-and-subscription";assertFalse(graphiteAdminMutationError(409,secret).contains(secret));assertFalse(graphiteAdminMutationError(500,secret).contains(secret))}
 @Test fun authFailureIsActionable(){assertTrue(graphiteAdminMutationError(401,null).contains("права администратора"))}
 @Test fun unknownConflictNeverClaimsSuccessOrRetries(){val s=graphiteAdminMutationError(409,null);assertTrue(s.contains("409"));assertTrue(s.contains("автоматически не выполняется"))}
}
