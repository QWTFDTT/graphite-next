package com.wdtt.client

/** Accessed only under GraphiteServerTurn's mutex. Does not alter provider cooldowns. */
internal class GraphitePendingRetryBudget(explicitConnect:Boolean,channels:Int) {
    init { require(channels in 1..10) }
    // Group zero is handled by the initial explicit fetch, never by background refresh.
    private val pending=if(explicitConnect)(1 until channels).toMutableSet() else mutableSetOf<Int>()
    fun consume(group:Int):Boolean=pending.remove(group)
}
