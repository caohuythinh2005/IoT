# Hardware: smart locker cabinet

| Directory | Contents |
|---|---|
| [`common/`](common/) | Shared cabinet architecture for every variant: construction rules, control column, components, wiring |
| [`configurator/`](configurator/) | The "Tủ Formex 3D" design tool and the preset parameters of each variant |
| [`variants/`](variants/) | One directory per cabinet variant: dimensions, cut list, BOM, renders |
| [`photos/`](photos/) | Photos of the physical build |

## Variants

| | [`demo-mini-1-ngan`](variants/demo-mini-1-ngan/) | [`tu-4-ngan`](variants/tu-4-ngan/) |
|---|---|---|
| Purpose | Demo build | Full design |
| Outer size (W × D × H) | 400 × 400 × 400 mm, no feet | 600 × 400 × 800 mm, 30 mm feet |
| Compartments | 1 × 1, inner 195 × 390 × 390 mm | 2 × 2, inner 195 × 362.5 × 385 mm |
| Control column | 190 mm clear width, 145 mm electrical bay | 150 mm clear width, 220 mm electrical bay |
| Formex body / door / back | 5 / 5 / 5 mm | 15 / 10 / 5 mm |
| Cut list | 10 panels, 9 types; one 5 mm sheet (39 % used) | 16 panels, 11 types; one sheet each of 15 mm (62 %), 10 mm (13 %), 5 mm (16 %) |

Sheet 1220 × 2440 mm, saw kerf 3 mm, edge trim 10 mm, door gap 2 mm per edge.

## Known issues

- The demo body is 5 mm, below the 15 mm needed to screw into panel edges: join it with corner brackets.
- The number of compartments comes from `config/cabinet.json` (1 to 4). Set it to match the variant before building the
  firmware and starting the backend.
- The built demo cabinet differs from the design: it uses an FC-51 parcel sensor instead of the E18-D80NK and has no UPS
  or battery. See [cabinet wiring](../docs/guides/cabinet-wiring.md).
