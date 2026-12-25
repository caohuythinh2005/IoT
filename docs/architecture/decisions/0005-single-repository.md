# 0005. One repository with one directory per component

- Status: Accepted
- Date: 2026-12

## Context

Firmware and backend are tightly coupled: the MQTT contract is implemented in both, and the backend's
end-to-end test runs the compiled C firmware simulator. Web and Android depend on the backend only
through REST. The team is small and everyone works on every part.

## Decision

Keep one repository with top-level directories `firmware/`, `backend/`, `web/`, `android/`,
`connectivity/`, `hardware/`, `docs/` and `tools/`. Use short-lived branches named
`<component>/<topic>` and merge to `main` through pull requests.

## Consequences

- A contract change lands in one pull request with both implementations and the tests.
- One `tools/dev.sh test` checks the whole system.
- If a component grows independent (for example the Android app), it can be extracted with
  `git subtree split -P <directory>` keeping its history.
