# Scoped credential failures and explicit optional-channel recovery

This patch addresses two independent client-side recovery bugs visible directly in the public source. It does not change the VPN server, cryptography, authentication, provider quotas, device binding, or provider rate limits.

## Failures belong to a link

Previously, any Android credential failure wrote an unscoped `TURN_CREDS|error:cancelled`. The native receiver placed an empty payload on one global channel, so an unrelated waiting link could consume the cancellation and exit. New host replies include the failed link. Native failures are versioned per link; successful delivery clears the matching failure. Legacy unscoped cancellation remains supported for compatibility. Android replies use the existing stdin mutex and are tied to the process that requested them, including across reconnects.

An offline regression deterministically demonstrates the bug: while link B waits, a synthetic error for A previously cancelled B. With the patch, B remains waiting and subsequently receives its own synthetic credentials. The regression passed twenty consecutive local executions after failing on the previous implementation. The local host lacks a C compiler, so the race detector was not run locally; the existing PR native CI requests race tests.

## A manual Connect covers optional groups too

The first guest group already received the explicit-connect flag. Every optional group was always fetched as background, so an old uncertain creation in an optional group could remain blocked despite a later manual Connect. A new manual preparation now grants one consumable acknowledgement per optional group. Group zero remains handled by initial preparation. Background preparation receives no acknowledgement budget, and ordinary refresh cannot replenish it. The provider still enforces its one-minute minimum uncertain-write wait and refuses automatic replay of ambiguous creation.

Three JVM unit tests cover the acknowledgement budget, and Python wiring checks cover integration. The full local Python suite passed after updating the previous wiring expectation to the bounded explicit-retry path. A read-only Android PR workflow requests JVM tests, lint and unsigned compilation; it does not publish releases, use a signing key, or modify the main branch.

## Deployment limit

Both Android host code and native client code must be included in a new APK signed with the existing application key. A server restart cannot deploy these client fixes. This source patch is not a ready Android release and does not demonstrate any particular simultaneous worker count or real-phone acceptance result.
