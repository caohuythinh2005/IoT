# Smart Locker documentation

Technical documentation for the Smart Locker system: an ESP32 parcel locker that shippers fill through
a web or Android app and recipients open with a one-time six-digit code on the locker keypad.

Start with the [introduction](overview/introduction.md), then [getting started](guides/getting-started.md).

## Overview

| Document | Contents |
|---|---|
| [Introduction](overview/introduction.md) | Problem, users, scope, feature summary, project status |
| [Requirements](overview/requirements.md) | Functional (FR1–FR7) and non-functional (NFR1–NFR5) requirements, verification, status |
| [Glossary](overview/glossary.md) | Terms used across the code and documents |

## Architecture

| Document | Contents |
|---|---|
| [System overview](architecture/system-overview.md) | Four-layer architecture, components, protocols, end-to-end flows |
| [Firmware](architecture/firmware.md) | Real-board ESP32 firmware: modules, scheduling, durability, limits; how `simulation/` reuses it |
| [Backend](architecture/backend.md) | FastAPI service structure, MQTT gateway, delivery outbox |
| [Web application](architecture/web.md) | React console: routes, roles, data fetching |
| [Data model](architecture/data-model.md) | The application and device databases, tables, shipment lifecycle |
| [Pickup authorization](architecture/pickup-authorization.md) | How pickup codes are issued, reserved, consumed and reconciled |
| [Exception handling](architecture/exception-handling.md) | What happens when a deposit, pickup or forced opening goes wrong |
| [Security](architecture/security.md) | Threat model, controls in place, gaps before production |
| [Decision records](architecture/decisions/README.md) | Architecture decisions and their rationale |

## Interfaces

| Document | Contents |
|---|---|
| [REST API](interfaces/rest-api.md) | HTTP endpoints, roles, request and response bodies, errors |
| [MQTT contract](../connectivity/contracts/mqtt-protocol.md) | Schema-v4 topics and messages between device and backend (source of truth) |
| [State machines](interfaces/state-machines.md) | Compartment states and shipment states |
| [Hardware interface](interfaces/hardware-interface.md) | ESP32 pin map, peripherals, power |

## Guides

| Document | Contents |
|---|---|
| [Getting started](guides/getting-started.md) | Prerequisites and first run on Linux and Windows |
| [Local development](guides/local-development.md) | Development targets, background stack, ports, logs |
| [End-to-end walkthrough](guides/end-to-end-walkthrough.md) | A full deposit and pickup with the host simulator, Swagger and Postman |
| [Wokwi simulation](guides/wokwi-simulation.md) | Running the ESP32 image in Wokwi against the local stack |
| [Cabinet wiring](guides/cabinet-wiring.md) | Wiring of the real cabinet, meter checks, pins to avoid |
| [Board bring-up](guides/board-bring-up.md) | Flashing, provisioning and checking the physical ESP32 board |
| [Configuration](guides/configuration.md) | Backend environment variables and device configuration |

## Operations

| Document | Contents |
|---|---|
| [Google Cloud deployment](operations/google-cloud.md) | Deploying, checking, updating and removing the backend on Cloud Run |
| [Deployment checklist](operations/deployment-checklist.md) | What must change between the development setup and a real deployment |
| [Data and migration](operations/data-and-migration.md) | Backups, resets, legacy data, operator reconciliation |
| [Troubleshooting](operations/troubleshooting.md) | Known issues and how to diagnose them |

## Testing

| Document | Contents |
|---|---|
| [Test suites](testing/test-suites.md) | Automated firmware, simulation and backend tests and what each covers |
| [Acceptance tests](testing/acceptance-tests.md) | Procedures to verify the non-functional requirements on hardware |

## Other material

- [`report/`](report/): midterm and final course reports and slides (LaTeX, Vietnamese).
- [`images/`](images/): photos and screenshots used by the root README.
- [`diagrams/`](diagrams/): diagram sources (Mermaid, SVG, PNG).
- [`../hardware/`](../hardware/README.md): cabinet design, cut lists and bills of materials.
- [`../firmware/`](../firmware/README.md) and [`../simulation/`](../simulation/README.md): component READMEs with build commands.
- [`../web/`](../web/README.md) and [`../android/`](../android/README.md): how to run the two applications.

## Writing documentation

- English, present tense, short sentences. One topic per page.
- Facts that live in code (ports, defaults, pin numbers) cite the file they come from, so readers can
  check them when the code changes.
- Diagrams use Mermaid in the Markdown file, or a source file in `diagrams/` next to the rendered image.
- Update the relevant page in the same pull request as the behaviour change.
