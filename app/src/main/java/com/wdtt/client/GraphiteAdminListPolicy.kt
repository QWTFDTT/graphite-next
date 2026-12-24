package com.wdtt.client

/** An unavailable list is never evidence that a server has no users. */
internal fun graphiteShowEmptyUsers(loaded:Boolean,loading:Boolean,failed:Boolean,count:Int):Boolean =
    loaded && !loading && !failed && count == 0
