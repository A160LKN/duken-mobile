# Duken — a shop mobile app and its testing

[![License: MIT](https://img.shields.io/badge/license-MIT-3d5f8a)](LICENSE)

[RU](README.md)

A native Android app (Kotlin, Jetpack Compose) — a client for the [shop-api](https://github.com/A160LKN/shop-api) API —
and the full mobile QA cycle around it: test plan, checklists, Appium automation, bug reports, CI on an emulator.

The focus is on what the web does not have: screen rotation, process death in the background, network loss mid-payment,
the system Back button, Android 13+ permissions, links from other apps, TalkBack, large font.

## About

- **Purpose:** A native Android shop client and its mobile QA.
- **Problem it solves:** Catch bugs the web never sees: screen rotation, process death in the background, network loss mid-payment, permissions, accessibility.
- **Who it is for:** Mobile QA engineers and Android developers.
- **Status:** Complete; CI on an Android emulator.

## Results

| Level | Tool | Tests | Result |
| --- | --- | --- | --- |
| Unit (JVM) | JUnit, MockWebServer | 21 | ✅ all pass |
| Device-free checks | pytest: translations, placeholders, network security config, release without test hooks | 88 | ✅ |
| E2E on an emulator | Appium 4 + UiAutomator2, Python, pytest, Page Object, Allure | 81 | ✅ |
| No-code smoke | Maestro 2.12 | 2 scenarios | ✅ |

Pixel 6 emulator, Android 15 (API 35). A full E2E run takes about 8 minutes.

**Stability, honestly.** Four full local runs after the fixes: three passed completely
(the last one 169/169); in one, a single test failed — not on an assertion: the UiAutomator2 service on the emulator did not
respond for 240 seconds. On its own the test passes consistently (3 of 3), and the failure did not recur in the next two full runs.
The cause was not established — the Appium log was at `warn` level then; it is now `info` so the next occurrence can be analysed.
There are deliberately no automatic reruns of failed tests.

**CI.** Green from the fifth run: build, E2E 169/169 on the emulator, smoke against the real shop-api 3/3.
What happened before that:

| Run | Result | Finding |
| --- | --- | --- |
| 1 | E2E 165/167, smoke 1/3 | a slow x86 emulator exposed BUG-010 (the keyboard covers the promo code) and BUG-011 |
| 2 | E2E 138/168, smoke 3/3 | the UiAutomator2 service crashed mid-run — 29 tests in a cascade; session recovery added |
| 3 | all 80 on-device tests failed, smoke 0/3 | on a cold emulator the system Pixel Launcher hung and its dialog covered the app |
| 4 | E2E 167/168, smoke 2/3 | the smoke test found BUG-012 — a regression from the BUG-005 fix |
| 5 | ✅ all green | |

## Defects found

12 bug reports in [docs/qa/bug-reports](docs/qa/bug-reports/README.md) (in Russian): steps, expected and actual, evidence
(screenshot, request log, stack trace), cause, fix, regression test.

- **Nine were found by the automated tests** — none of them was planted: six in the first emulator runs, three in CI. Among them:
  - the HTTP client retried `POST /pay` by itself after a dropped connection; with a lost response the customer would have
    seen an error while the money was charged (Critical);
  - every `duken://` link opened a second copy of the app on top of the first;
  - TalkBack did not announce the number of items in the cart — Material 3 removed the badge from the accessibility tree;
  - after sorting, the list jumped to the end — `LazyColumn` held on to the item by its key;
  - the keyboard covered the promo code field and the "Place order" button — edge-to-edge mode without an inset for the keyboard;
  - the fix for the silent payment retry also disabled the safe read retry: after 5 seconds of inactivity the cart
    said "no internet" because uvicorn had closed the keep-alive connection. Found by the smoke test against the real shop-api.
- **Three were planted in version 1.0 on purpose** — the most common mobile app bugs, to show that the tests catch them:
  the promo code disappears on rotation, a crash at payment after process death, Back after payment is a trap.
  The first version of the test missed one of them; the test was strengthened, as described in the report.

## How the tests work

- **A stub server** [stub-server](stub-server/server.py) reproduces the shop-api contract using only the Python standard library.
  A test switches failures on itself: a 500/503 response, a delay, a dropped connection before and after processing (`drop_after` —
  the server charged, the response is lost), an expired token, a stock change. The CI smoke test runs against the real shop-api in Docker.
- **A clean app for every test:** `pm clear`, stub reset, logcat cleared. The customer is created through the API.
- **Sign-in through a test hook** of the debug build (`--es test_token`) rather than through the UI in every test; the sign-in UI is tested separately.
  The release build has no hooks — a static test checks that.
- **Locators are `resource-id`s from Compose `testTag`s** (`testTagsAsResourceId`), no XPath by text.
  Popup menus are a separate Compose root and get the flag separately.
- **The device is driven through adb:** airplane mode with waiting for the actual network state, `am kill` in the background (the way the
  system frees memory), orientation, font size, dark theme, app language, granting and revoking permissions.
- **An app crash fails the test** even if the assertions passed: a fixture reads the logcat `crash` buffer.
- **Artifacts on failure:** screenshot, UI tree and logcat attached to Allure.

| Suite | What it checks |
| --- | --- |
| [test_auth](tests/suites/test_auth.py) | sign-up, sign-in, email normalisation, server errors, session after restart, expired token |
| [test_catalog](tests/suites/test_catalog.py) | debounced search, categories, sorting, stock, cart badge |
| [test_checkout](tests/suites/test_checkout.py) | cart, promo codes, payment, bank decline, gateway timeout, double tap, orders |
| [test_lifecycle](tests/suites/test_lifecycle.py) | rotation, landscape, background, process death on the catalogue, sign-in and payment |
| [test_network](tests/suites/test_network.py) | airplane mode, 500, dropped connection, slow response, lost payment response |
| [test_deeplinks](tests/suites/test_deeplinks.py) | links: app open, closed, before sign-in, wrong id, app copies, Back |
| [test_permissions](tests/suites/test_permissions.py) | the system notification dialog: allow, deny, already granted |
| [test_ui_quality](tests/suites/test_ui_quality.py) | TalkBack labels, 48 dp touch targets, 200 % font, dark theme, Kazakh language |

## Documentation (in Russian)

- [Test plan](docs/qa/test-plan.md) — mobile platform risks, levels, environments, criteria
- Checklists: [lifecycle](docs/qa/checklists/lifecycle.md), [network](docs/qa/checklists/network.md),
  [device and UI](docs/qa/checklists/device-and-ui.md) — marked as automated or checked by hand

## Running

Requires JDK 17, the Android SDK with an emulator, Node.js and Python 3.

```bash
npm install && npm run appium:driver          # Appium 4 and the UiAutomator2 driver — in the project, not global
./scripts/run-local.sh                        # emulator, build, API stub, Appium, all tests
./scripts/run-local.sh -m smoke               # only the main purchase path
./gradlew testDebugUnitTest                   # unit tests
maestro test maestro/                         # Maestro smoke (needs the emulator and python3 stub-server/server.py)
```

The `duken_api35` emulator is created once:
`avdmanager create avd -n duken_api35 -k "system-images;android-35;google_apis;arm64-v8a" -d pixel_6`.

## CI

[GitHub Actions](.github/workflows/ci.yml): build, unit tests, lint and debug/release APKs → E2E on an Android 15
emulator (x86_64 + KVM) with the stub → smoke against the real shop-api in Docker Compose.

## Versions and releases

Versions follow [Semantic Versioning](https://semver.org/); the source of truth is `versionName`/`versionCode` in
[app/build.gradle.kts](app/build.gradle.kts). History is in [CHANGELOG.md](CHANGELOG.md) (in Russian), release rules
are in [CONTRIBUTING.md](CONTRIBUTING.md) (in Russian). [Releases](https://github.com/A160LKN/duken-mobile/releases)
with the release APK are created by [release.yml](.github/workflows/release.yml) when `main` gets a new version.
The version number in the app's profile links to its release page.

## App stack

Kotlin 2.1 · Jetpack Compose (Material 3) · Navigation Compose · ViewModel + SavedStateHandle · Room (cart) ·
DataStore (session) · Retrofit + OkHttp + kotlinx.serialization · minSdk 26, targetSdk 35 · Russian and Kazakh UI.

## Out of scope

iOS · real payments · server push · tablets and foldables · upgrade-over-old-version testing
(the app has a single database schema version — nothing to migrate).

## Authorship and license

© 2026 Aibol Kazbayev. The source code is available under the MIT License ([LICENSE](LICENSE)): you may use, modify and distribute it provided the copyright notice is kept. The project name and visual identity are not licensed.

Questions and suggestions — [aibolkazbayev@gmail.com](mailto:aibolkazbayev@gmail.com) · [LinkedIn](https://www.linkedin.com/in/aibolkazbayev/). Vulnerabilities — see the [security policy](https://github.com/A160LKN/.github/blob/main/SECURITY.md).
