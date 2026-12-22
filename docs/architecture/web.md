# Web application

React 18 + TypeScript console in `web/`, built with Vite. It talks to the backend over HTTP only and
never touches MQTT. The one exception to "no device access" is USB provisioning, which goes from the
browser straight to the board over Web Serial and never through the backend.

## Screen layout

Every signed-in page has a left sidebar with the navigation and a live drawing of the cabinet: the
compartments placed as they are built (from `GET /cabinet`), coloured by state, with the control column
(LCD, keypad) on its side. Clicking a compartment shows its telemetry and, for admins, force-open. Pages
can mark compartments in the drawing; the deposit page uses this to show which ones fit an item.

## Routes and roles

| Route | Page | Roles |
|---|---|---|
| `/login` | Sign in | Public |
| `/` | Overview: counters, compartments, recent shipments | Any signed-in user |
| `/deposit` | Recognise the item, suggest a compartment, request the deposit and follow it | Shipper, admin |
| `/shipments` | Active shipments, searchable | Shipper, admin |
| `/admin/cabinet` | Cabinet layout editor with presets from `hardware/variants/` | Admin |
| `/admin/connection` | Server ↔ broker ↔ cabinet status, device details, USB provisioning | Admin |
| `/admin/logs` | System logs | Admin |

The recipient has no web interface: the code arrives by email and is typed on the keypad.

## Item recognition and compartment choice

1. The shipper uploads a photo, uses the camera, or picks a parcel preset.
2. COCO-SSD (TensorFlow.js, `lib/vision.ts`) runs in the browser. TensorFlow and the model are loaded
   only on first use; the model weights (~5 MB) are downloaded from Google's model storage the first
   time and then cached by the browser. Photos never leave the browser.
3. The recognised class maps to a typical packed size (`lib/items.ts`). A photo cannot give real
   dimensions, so the size fields stay editable and the shipper confirms them. People and animals are
   refused.
4. `lib/cabinet.ts` checks every compartment: the item fits if its sorted dimensions are each at most
   the compartment's minus 10 mm clearance (or, if kept upright, height against height and the base
   against width × depth). Among free compartments that fit, the smallest by volume wins, keeping large
   compartments for large parcels. The shipper can click another fitting compartment.
5. The chosen compartment is sent as `slot_id`; the backend re-checks it against the live snapshot.

## USB provisioning

`lib/serial.ts` sends the same line as `firmware/tools/provision.py`
(`{"type":"provision","config":{…}}` at 115200 baud) and waits for `PROVISION OK` or
`PROVISION ERROR`. It needs desktop Chrome or Edge (Web Serial) and a secure context
(`localhost` or HTTPS). Wi-Fi and MQTT passwords stay in component state only.

## Internationalisation

- Every UI string lives in a language file: `src/i18n/locales/<code>.json`, registered in
  `src/i18n/languages.json` (Vietnamese is the default and fallback).
- Keys are semantic, e.g. `nav.shipments` → "Đơn đang xử lý" / "Active shipments"; never a sentence
  in another language. Placeholders use `{name}`.
- `vi.json` defines the set of keys and their TypeScript type, so `t("…")` with an unknown key fails
  to compile. `npm run i18n:check` (part of `build` and `typecheck`) fails when another file misses
  or adds keys, changes placeholders, or is not registered.
- Non-default languages are separate chunks loaded when selected; the choice is kept in
  `localStorage`. Dates follow the selected language.
- Data typed by users (cabinet name) and backend error messages are shown as they are.

To add a language: copy `vi.json` to `<code>.json`, translate the values, add an entry to
`languages.json`, run `npm run i18n:check`.

## Structure

```text
web/src/
  api/          types.ts (mirrors backend schemas), client.ts (fetch, token, ApiError, 401), endpoints.ts
  auth/         AuthContext (login, logout, session restore), RequireRole (route guard)
  hooks/        queries.ts: every TanStack Query hook and polling interval
  i18n/         languages.json, locales/*.json, core.ts (load, translate), I18nProvider (useT, LanguageSwitch)
  lib/          cabinet.ts (fit and choice), items.ts (typical sizes), vision.ts (COCO-SSD),
                serial.ts (Web Serial provisioning), labels.ts (state tones, date formatting)
  components/   AppShell (sidebar), CabinetView, CabinetContext, SlotDetail, PageHeader, Icon, Badge, ErrorNote
  features/     ItemRecognizer
  pages/        Login, Overview, Deposit, Shipments, CabinetSetup, Connection, AdminLogs
```

## Data fetching

- All server state goes through the TanStack Query hooks in `src/hooks/queries.ts`.
- There is no push channel yet. Compartments and shipments poll every 3 s, connection every 5 s, other
  admin pages every 10 s, and a command result polls until it is no longer `unknown_or_pending`.
- Deposit is asynchronous: the response is `202 pending` without a code, so the deposit page follows the
  shipment and the command result.
- A 401 response clears the session and returns to `/login`.
- Device timestamps (`last_update`, `expires_at`) are epoch seconds; admin timestamps (`last_heartbeat`,
  log `timestamp`) are naive UTC ISO strings. `lib/labels.ts` formats both.

## Configuration

`VITE_API_BASE_URL` (see `web/.env.example`), default `http://127.0.0.1:8000/api/v1`. Open the app at
`http://localhost:5173`: the backend CORS allow-list contains only `http://localhost:5173` and
`http://localhost:3000`.

## Planned

Replace polling with WebSocket or Server-Sent Events.
