# Building on a low-memory host

Keep the Android tests, release lint, shrinking and all ABI checks enabled. On a 2 GB host, run Gradle phases in separate JVMs so Kotlin compiler caches are released before lint and R8. Keep SDK, Go and Gradle build caches; delete only already-extracted distribution downloads if disk cleanup is needed.

Suggested phases:

```sh
./gradlew --no-daemon :app:testDebugUnitTest
./gradlew --no-daemon -Dorg.gradle.jvmargs="-Xmx1408m -XX:MaxMetaspaceSize=384m -XX:+UseParallelGC -XX:ActiveProcessorCount=2" :app:lintRelease
./gradlew --no-daemon -Dorg.gradle.jvmargs="-Xmx1536m -XX:MaxMetaspaceSize=384m -XX:+UseParallelGC -XX:ActiveProcessorCount=2" :app:assembleRelease
```

A small swap allocation may be necessary. If building on a live VPN host, apply process-level CPU/memory limits or schedule an explicitly approved outage; never remove keys, profiles, credentials or backups to make space. APK signing must use the existing owner key outside the source tree.
