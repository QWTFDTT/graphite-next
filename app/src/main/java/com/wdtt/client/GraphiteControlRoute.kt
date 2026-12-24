package com.wdtt.client

import javax.net.SocketFactory

/** Direct control connections. TLS pinning remains enforced by each HTTPS client.
 * No deployment-specific destination rewriting: a retired relay must never receive
 * subscription, administration, TURN-credential or SSH-bridge requests.
 * A future relay requires an explicit, pinned endpoint policy, not an IP override.
 */
internal object GraphiteControlRoute {
    val socketFactory: SocketFactory = SocketFactory.getDefault()
}
