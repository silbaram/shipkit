# 04. Phase 10 · Implementing the three faction designs

[한국어](04_shipkit_blueprint.md) · **English**

This phase 10 plan records the original proposals and target values for introducing three faction designs. See [implementation status](README.en.md) for completed and outstanding items, and the [current development plan](../plans/development_plan.en.md) for next steps.

---

## Implementation milestones

### Phase 1. Colors, materials and a third `look` with minimal code changes
- **`shipkit/paint.py`:**
  - `design_system/tokens/palette.json` based on `regular` (vanguard) · `outlaw` (corsair) pallet refine and 3th `look: "sovereign"` added.
  - High-metal trim slot on common material `trim_metal` (Metallic) `0.80`, Rough `0.26`) 1 Add a dog → vertex colors(`COLOR_0` Al - Qa’im `corsair` Copper Heat Sinks / Spherical Tanks `sovereign` Shared champagne gold trim.
  - Low roughness for `sovereign` (ceramic pearlwhite) Quarter or `hull_mr` roughness scaling.
  - `outlaw` In the patch list (`PATCH`), remove the surface group olive/tough pink induced color → Dark graphite·brushed titanium·burnt orange line.
- **`shipkit/roles.py` & `shipkit.py`:**
  - `build --look regular|outlaw|sovereign` Support.
  - Introduces the `"looks"` weight of recipe (e.g. `{"regular": 0.34, "outlaw": 0.33, "sovereign": 0.33}`) (unspecified, `"outlaw"` compatible).
- **`shipkit/textures/make_decals.py`:**
  - Add **Thin Straight Tactics StripeTYPE 1)**and**Rough SlashTYPE 2)** decal cells instead of a chunk highlight.

### Phase 2. Signature hulls and parts for each faction (JSON and `shipspec.py`)
- **TYPE 1 (`vanguard`) New Parts:**
  - Split Double Swipe (`hull_split_wedge.json` + `prow_rail.json`).
  - Front Officer Double Support `arm_canted*.json` the Coarse Propulsion Ford`nacelle_louver.json`).
  - Landfill stealth bridge(`bridge_flush.json`).
- **TYPE 2 (`corsair`) Asymmetric Orbital Parts:**
  - Introduce **Asymmetric slot support (`side: "+y" | "-y"`)** to `shipspec.py` — Build asymmetric parts after `symmetrize`, or place dedicated parts on the left (`+y`)/right (`-y`) each and limit the `centre_of_surface` deviation to within 12% of the width.
  - Left-Side Exposure Truss Bay + Spherical Cryogenic Tank + Copper Heat Sink + Steel Window Melt Amber Reactor Parts(`bay_truss`).
  - Right-handed heavyweight extension boom(`boom_ordnance`) + round engine bundle + visor canopy(`canopy_visor`).
- **TYPE 3 (`sovereign`) Hi-Tech Parts:**
  - Split Ceramic Exterior + Central Turquoise Energy Channel`hull_sovereign_blade`, `hull_ace_twin_needle`).
  - All-in-one panoramic visor bridge (`bridge_panoramic`) + cantilever ring (inverted) nacelle (including `nacelle_halo` and `smooth_round` targets).

### Phase 3. Faction weapons and Godot combat effects
- **`shipkit/weapons.py`:**
  - `look`-star turret housing style (stealth angled housing / heavy armor shield+relief/ceramic dome+gold collar) branch.
  - Add a new weapon geometry:
    - `_rotary` (6 Extension Rotary Gatling gun + perforation heat resistant cover, LOD2 to 3 single cylinder)
    - `_rocket` (Layered, multi-extended, unleaded rocket pod)
    - `shipspec.add_prow` (Split player energy concentration channel)
    - `_vls` (Released Vertical/Garden-Induced Missile Cell)
  - Socket specifications (`socket_<weapon>_N`, `extras.weapon`) remain as they are, so no modifications to the Godot add-on (`ship_import.gd`) are required.
- **`godot/prototype/ship.gd` & `fx.gd`:**
  - `WEAPONS` Add `rail_cannon`, `rotary`, `rocket`, and `prism_beam` to the table. heavy torpedo and VLS add `launcher` to the `missile` socket. [Token](tokens/weapons.json)'s heavy torpedo·VLS dedicated combat numbers are a future adjustment target.
  - `COLORS` expands to 3 faction support (Xian `#38E8FF` / Amber `#FF8C1A` / Turquoise `#00F0D4`), supports 3 parsing or selective faction confrontation.
  - `fx.gd` `Streaks` + `Glows` MultiMesh 2 Dog(Drowcall) 2 The dog kept. `beam` Duration Differences(`0.55s` Prism beam vs. `0.12s` pulse Laser) and `rocket` scattering · `torpedo` large shock wave applied.

---

## Acceptance criteria for each milestone

At the end of each Phase, you must pass all of the 4 below to move on to the next step.

1. `python shipkit.py check --per-role 15` — Ex-ship class **100% Passed** (including fire arc, nozzle, balance test, and asymmetrical hull center deviation).
2. `python shipkit.py build --profile both --out out` — `game`/`hi` build and `verify` pass + double build **Same byte (recurrent)**.
3. **Check the visual comparison sheet:** Blender With Cycles Render(`--preview`), 3 faction × main ship class(fighter, destroyer, cruiser, battleship) and 48px distance silhouette are placed side by side to confirm owner.
4. **Godot 4.6+ Import and Battle Verification:** New Import Warning `0`, LOD ·Shadow mesh step matching, `_FAR` Check the conversion, `proto --auto` 3 Renderer Error `0`.
