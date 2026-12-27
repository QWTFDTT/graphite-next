package com.wdtt.client

import org.junit.Assert.*
import org.junit.Test

class GraphitePendingRetryBudgetTest {
    @Test fun manualConnectAcknowledgesEachOptionalGroupOnce() {
        val budget=GraphitePendingRetryBudget(true,10)
        assertFalse(budget.consume(0))
        for(group in 1..9){assertTrue(budget.consume(group));assertFalse(budget.consume(group))}
        assertFalse(budget.consume(10))
    }
    @Test fun backgroundPreparationNeverAcknowledgesUncertainCreation() {
        val budget=GraphitePendingRetryBudget(false,10)
        for(group in 0..10)assertFalse(budget.consume(group))
    }
    @Test fun anotherManualGestureReceivesANewBoundedBudget() {
        val first=GraphitePendingRetryBudget(true,4)
        assertTrue(first.consume(2));assertFalse(first.consume(2))
        assertTrue(GraphitePendingRetryBudget(true,4).consume(2))
    }
}
