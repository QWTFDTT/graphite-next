package com.wdtt.client
import org.junit.Assert.*
import org.junit.Test
class GraphiteAdminListPolicyTest {
 @Test fun onlySuccessfulEmptyLoadShowsEmpty(){assertTrue(graphiteShowEmptyUsers(true,false,false,0))}
 @Test fun failedInitialLoadIsNotEmpty(){assertFalse(graphiteShowEmptyUsers(false,false,true,0))}
 @Test fun failedRefreshIsNotEmpty(){assertFalse(graphiteShowEmptyUsers(true,false,true,0))}
 @Test fun loadingIsNotEmpty(){assertFalse(graphiteShowEmptyUsers(true,true,false,0))}
 @Test fun initialStateIsNotEmpty(){assertFalse(graphiteShowEmptyUsers(false,false,false,0))}
 @Test fun populatedListIsNotEmpty(){assertFalse(graphiteShowEmptyUsers(true,false,false,1))}
}
