# 01. Modeling standards and technical requirements for 3D ships

[한국어](01_principles.md) · **English**

These modeling rules help ships from all three factions look like **fully realized 3D vessels in the same universe** while preserving their distinct silhouettes. See [tokens/silhouettes.json](tokens/silhouettes.json) and [tokens/palette.json](tokens/palette.json) for the numeric values.

---

## 1. Global constraints

In previous tests and feedback, the elements were identified as "causes that don't look like spaceships or look crude." 3D All models are exempted from procedural creation.

| Prohibited Elements | Why? | What is the solution? |
|---|---|---|
| Thin plane tripod wings and vertical tail blades | Looks like an atmospheric fighter/passenger | Thick front tilt outrigger, cantilever armament/propellant, ring nacelle |
| Sea naval high bridge tower·Radar mast | Not as a ship, but as a battleship. | Low embedded glove bridge(Flush Bridge) · All-in-one visor with hull contour |
| Structure focused only on upper deck + flat bottom surface | A floating waterline triggers an illusion | Spaceship base keel (`ventral_keel`) + abdominal main follicle (`turret_belly`) to balance upper and lower 3D |
| Ground Forces Olive Green / Armored Car Rivets / Helipads | It looks like a ground-breaking drone. | Dark Graphite/Titanium/Copper Heat Sink + Astronaut Visor Type Canopy |
| Random high cube grid (eggboard) · huge color block highlighting color | It looks like a toy block. | Intended Multilayer Armature (`plates`), Exposure Truss/Core, Thin Lined Tactical Stripe |

---

## 2. Shape hierarchy · Big, medium and small

A good 3D ship reads at three scales, from the **silhouette** to the **functional assemblies** to the **small details that establish scale**.

1. **Primary massing (silhouette, 60–70% of the whole)**
   - If you move away from the 1080p screen, the **48px** or lower (`far_px = 48`) ship class and the fraction must be determined.
   - Instead of straight cubes, we use negative spaces like **Player (Split Prow)**, **Asymmetric boom on the left**, and **Surface Cowl + Cantilever Ring**.
2. **Secondary forms (functional assemblies, 20–30%)**
   - All protrusions must have a functional reason: spinal mains channels, exposed cryogenic tanks and heat sinks, large propulsion nozzle banks, hangar entrances, and landfill bridges.
   - Hull edges avoid right-angled boxes (`chamfer = 0`) and follow the by-faction chamfer/bevel rule.
3. **Tertiary details (scale cues, up to 10%)**
   - **Plated Scale Fixation:** `TILE_M = 4.0 m` (Texture 1 tile = 4 m). 6m Because the fighter and 75m battleships use the same size of the 4m plate, the larger the spaceship, the more naturally the giant will be delivered.
   - **Window and navigation lights:** A fighter (5~8m) only has to leave the cockpit canopy.`windows: false`). The corvette ideal imprints the actual size with 1m spacing cabin window emission(`WINDOWS = 4.0`) + left-side red/right-side green navigation lights(`LAMP_GLOW = 8.0`).
   - **Rest area (restaurant):** Do not cover the entire hull with an overhang, leaving a wide slant armature and marking area to be prepared.

---

## 3. Coordinate system and orientation

`shipkit` Blender Unified build coordinate system and Godot add-on (`godot/addons/shipkit/ship_import.gd`) conversion specification.

| Axis | Blender Build / GLB Original | Godot After Importing (`shipkit/forward = -Z`) | Notes |
|---|---|---|---|
| **The (forward)** | `+X` | `-Z` | All weapons, engines, and masking standards |
| **(Port/Left)** | `+Y` | `-X` | Red navigation lights, `corsair` Orbital Engineering Bay |
| **Starboard (right)** | `-Y` | `+X` | Abstract navigation lights, `corsair` heavy duty heavy duty boom |
| **(Up and Dorsal)** | `+Z` | `+Y` | Turret pivot (Yaw), `up = +1` |
| **The origin (Origin)** | The Surface Weighted Center`centre_of_surface`) | Same | Asymmetric hull also stays centered within the width of 12% |

---

## 4. Materials, shading and textures

Maximize the texture difference in 3 action while keeping `shipkit`'s shared texture + vertex colors(`COLOR_0`) + AO structure intact.

- **[Share material slot](../shipkit/paint.py) Basic 8**
  1. `hull` — Main armature (by faction `metallic` · `roughness` quarter: `vanguard` matt titanium / `corsair` rough forged graphite / `sovereign` satin ceramic)
  2. `hull_lights` – Window emission (`hull_windows_emit`, intensity) `4.0`)
  3. `hull_dark` — Internal frame, truss, mechanical part, weapon base gunmetal
  4. `exhaust_burn` — engine nozzle internal emission (by action engine glow)
  5. `glow_disc` — railgun coil, reactor core, prism energy channel, induction light emission
  6. `canopy` — Cockpit/bridge glass (low roughness `0.05~0.10`, by fraction tint)
  7. `lights` — navigation lights dome lens + decal atlas(`decals.png`, glTF `BLEND`, intensity) `8.0`)
  8. `trim` — Used in Corsair's copper heat sink, silver cryogenic tank, and Sovereign's champagne gold trim. Vertex colors (`COLOR_0`) are used to distinguish parts, while the metallic and rigid Corsair `0.78/0.30` and Sovereign `0.85/0.24` are used.
- **The Smoothing Rule`smooth_round`):**
  - The base angled glove and bevel retain the **Flat/Shape Shading** (all smooths prohibited — causing contrast to occur when switching LOD).
  - Only the round parts (`#pod`, `#tank`, `#cryo` spherical tank, `lgt@` dome lens, `nac_ring@` circular engine) apply the **50° Ideal for Sharp Edge Maintenance + Smooth Shading**.
- **Decals rule:**
  - Place UV in the left and right symmetrically, so that both sides are read right from front to back.
  - Maintain LOD phased surface offset (`decal_lift`) to prevent depth buffer flickering (Z-fighting), excluding marking on `_FAR` mesh.

---

## 5. Game performance and LOD budgets

The performance budget targets **100 ships in a single fleet battle view** on Godot 4.6+.

| Item | `game` Profile (in-game) | `hi` Profile (Access/Marketing) |
|---|---|---|
| **Corner Bevel** | Main Hull(`hull` VGROUP) 1 Straight Bevel | 30° Exceed all corners 2 single round bevel |
| **Shared texture resolution** | 1024 Px (JPEG + Decal PNG) | 2048 Px (JPEG + Decal PNG) |
| **LOD The Stage`MSFT_lod`)** | LOD1 `50%` · LOD2 `25%` · LOD3 `12%` | Same |
| **far mesh (`_FAR`)**| Switch to screen 48px or lower,**Up to 2 material (2 draw call)** | Same |
| **The Collider`-convcolonly`)** | Simple convex shell 1 (Jolt Physics recommended) | Same |

### by ship class size and `game` LOD0 triangle budget

| ship class | Size(m) | Category | Window | Beacon Color | `game` LOD0 Triangular goals | `_FAR` Convert Distance (approx.) |
|---|---|---|---|---|---|---|
| `fighter` (Fighter) | 5 ~ 8 | Warships | Off | Red | 2,200 ~ 4,200 | 75 ~ 120 m |
| `corvette` (corvette) | 9 ~ 12 | Warships | Shh. | Red | 3,000 ~ 5,500 | 140 ~ 185 m |
| `frigate` (frigate) | 12 ~ 18 | Warships | Shh. | Red | 3,200 ~ 6,000 | 190 ~ 270 m |
| `destroyer` (destroyer) | 16 ~ 22 | Warships | Shh. | Red | 3,800 ~ 6,800 | 250 ~ 340 m |
| `cruiser` (Cruise) | 20 ~ 30 | Warships | Shh. | Red | 4,500 ~ 8,000 | 310 ~ 460 m |
| `carrier` (carrier) | 28 ~ 40 | Purpose | Shh. | Red | 4,800 ~ 8,500 | 430 ~ 610 m |
| `battleship` (battleship) | 60 ~ 80 | Purpose | Shh. | Red | 6,000 ~ 11,000 | 920 ~ 1,220 m |
| `transport` (Transportation Line) | 18 ~ 28 | Civilian ships | Shh. | Orange | 2,800 ~ 5,200 | 270 ~ 420 m |
| `miner` (miner) | 20 ~ 32 | Civilian ships | Shh. | Orange | 4,000 ~ 7,000 | 310 ~ 490 m |
| `freighter` (Large cargo ship) | 40 ~ 60 | Civilian ships | Shh. | Orange | 6,500 ~ 12,000 | 610 ~ 920 m |
