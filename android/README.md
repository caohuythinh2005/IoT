# Android app

Kotlin + Jetpack Compose client for shippers and administrators. It follows the web app in [`../web/`](../web):
same REST API and JWT login, same screens and rules, and the same language files
(`web/src/i18n/locales/*.json`, packaged into the APK as assets).

## Build and run (command line)

Needs `ANDROID_HOME` with platform 36, build-tools 36 and a JDK. Start the backend first (`../tools/stack.sh`).

```bash
emulator -avd locker -memory 2048     # in another terminal
./gradlew :app:installDebug
adb shell am start -n com.smartlocker.app/.MainActivity
./gradlew :app:testDebugUnitTest      # compartment recommendation and layout validation
```

Development accounts seeded by the backend: `admin` / `admin123`, `shipper` / `shipper123`.

The default API address is `http://10.0.2.2:8000/api/v1/` (the host, seen from the emulator). For another
address build with `-PapiBaseUrl=http://<host>:8000/api/v1/`; a real phone also needs the backend listening
on that network ([how](../docs/guides/local-development.md#phones-on-the-same-wi-fi)). Plain HTTP is allowed in debug builds only.

## Layout

```text
app/src/main/java/com/smartlocker/app/
  MainActivity.kt   session, navigation drawer, bottom bar, cabinet sheet
  data/             API, models, i18n, and the rules ported from web/src/lib (Logic.kt)
  ui/               Screens.kt (shipper), Admin.kt, Cabinet.kt, Components.kt
```

When `web/src/lib` or a web page changes its rules, change `data/Logic.kt` or the matching screen too.

## Not done yet

- USB provisioning (web: Web Serial). Use the web app or `firmware/tools/provision.py`.
- QR scanning, push notifications, recipient screens: the backend and web do not offer them.
