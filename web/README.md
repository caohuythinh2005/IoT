# Smart Locker web

Web console for the Smart Locker backend (`../backend`, FastAPI). Vite + React 18 + TypeScript,
React Router, TanStack Query. It talks to the backend over HTTP only; it never touches the
device, MQTT or firmware.

## Run

```bash
cd web
cp .env.example .env     # optional; default API is http://127.0.0.1:8000/api/v1
npm install
npm run dev              # http://localhost:5173
npm run i18n:check       # every language file has the same keys (also run by build/typecheck)
```

## Languages

All UI text is in `src/i18n/locales/<code>.json` with semantic keys (`nav.shipments`). Add a language by
copying `vi.json`, translating the values and registering it in `src/i18n/languages.json`.

Open **http://localhost:5173** (not `127.0.0.1`): the backend CORS allow-list is exactly
`http://localhost:3000` and `http://localhost:5173`. Start the backend first (see
`../backend/README.md`). Demo accounts: `shipper/shipper123`, `admin/admin123`.

## Who does what

| Role | Pages |
|---|---|
| any signed-in user | `/` overview, cabinet drawing in the sidebar |
| shipper, admin | `/deposit` (item recognition and compartment suggestion), `/shipments` |
| admin | `/admin/cabinet` (layout), `/admin/connection` (status and USB provisioning), `/admin/logs`, force-open in the sidebar |

Design details (cabinet drawing, recognition, compartment choice, provisioning, languages):
[`docs/architecture/web.md`](../docs/architecture/web.md).

The recipient has **no web UI**: the pickup code is emailed after the device confirms the parcel
is inside, and the recipient types it on the locker keypad (`POST /packages/verify-otp` always
returns 409 by design).

## Backend behaviours the UI is built around

- **Deposit is asynchronous.** `POST /packages/deposit` returns 202 with `slot_id`, `shipment_id`,
  `command_id` and `state: pending`. There is no OTP and no "door opened" in the response, so
  `DepositPage` follows the shipment (`/packages/active`) and the device result
  (`/packages/commands/{id}`) by polling.
- **No push channel.** Lockers/shipments poll every 3 s, admin pages every 10 s (`src/hooks/queries.ts`).
- **Command accepted ≠ physically done.** Force-open only reports that the device accepted the command;
  the compartment state changes when telemetry arrives.
- **Shipment states:** `pending → ready → reserved → opening → completed`, plus `cancelled` and `fault`.
  `/packages/active` hides completed/cancelled; `fault` stays visible and needs operator reconciliation.
- **Locker states:** `UNKNOWN` (no telemetry yet), `EMPTY`, `DEPOSITING`, `OCCUPIED`, `PICKING_UP`,
  `EXPIRED`, `ADMIN_OPEN`, `FAULT`.
- **Deposit errors:** 422 (email missing/invalid, unknown `slot_id`), 409 (compartment not free in a live snapshot),
  503 (broker down, or delivery uncertain — do not blindly retry).
- **Datetimes:** device fields (`last_update`, `expires_at`) are epoch seconds; admin fields
  (`last_heartbeat`, log `timestamp`) are naive-UTC ISO strings (`lib/labels.ts` handles both).

## Layout

```text
src/
  api/          types.ts (mirrors backend schemas) · client.ts (fetch, token, ApiError, 401 hook) · endpoints.ts
  auth/         AuthContext (login/logout/session restore) · RequireRole (route guard)
  hooks/        queries.ts — all TanStack Query hooks and polling intervals
  i18n/         languages.json · locales/<code>.json (every UI string) · core.ts · I18nProvider
  lib/          cabinet.ts · items.ts · vision.ts · serial.ts · labels.ts (state tones, dates)
  components/   AppShell, CabinetView, CabinetContext, SlotDetail, PageHeader, Icon, Badge, ErrorNote
  features/     ItemRecognizer
  pages/        Login, Overview, Deposit, Shipments, CabinetSetup, Connection, AdminLogs
  App.tsx       routes · main.tsx providers · styles.css
```

## Known gaps (backend limits, not frontend ones)

- `GET /lockers` needs no login, so locker state is readable by anyone who can reach the API.
- `/packages/active` returns every shipper's shipments, not only the caller's.
- No shipment history (completed/cancelled are hidden), no user management and no admin
  endpoint to reconcile `fault` shipments. These would need backend work first.
- The JWT lives in `localStorage` for simplicity; it lasts one day and there is no refresh endpoint.
- One configured device (`smart-locker-01`, at most 4 compartments); the UI has no device selector.
- Item sizes from a photo are typical values for the recognised class, not measurements.
- Recognition downloads the COCO-SSD weights from Google's model storage the first time (needs internet).
