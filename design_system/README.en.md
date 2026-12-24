# Shipkit 3D ship design system

[한국어](README.md) · **English**

This design system defines the **silhouettes, materials, weapons and technical requirements of all three factions**. Use it when modeling in Blender, generating ships with `shipkit` or working on the Godot combat prototype.

For backdrop colors and distance cues, see [Space backdrops and celestial bodies](05_celestial.en.md).

## The three factions at a glance

| Feature | Type 1 · Vanguard Stealth Navy | Type 2 · Iron Orbital Corsairs | Type 3 · Sovereign Aether |
|---|---|---|---|
| **Code / `look`** | `vanguard` (refined `regular`) | `corsair` (refined `outlaw`) | `sovereign` (third `look`) |
| **Concept** | Elite space navy, angular stealth capital ships and heavy guns | Asymmetric orbital pirate ships built around heavy weapons | Sleek, high-tech designs inspired by supercars and ace pilots |
| **Symmetry** | Symmetric, with a forked bow | **Asymmetric**, with heavy weapons to starboard and exposed machinery to port | Symmetric, with a split ceramic shell |
| **Palette** | Slate titanium, off-white, crimson stripe | Dark graphite, titanium, copper heat sinks, burnt orange | Ceramic pearl white, carbon obsidian, champagne gold |
| **Emission** | **Ice cyan** (`#38E8FF`) | **Molten amber orange** (`#FF8C1A`) | **Electric turquoise** (`#00F0D4`) |
| **Weapons** | Electromagnetic railguns and guided missiles (VLS) | Medium-caliber guns, rotary cannons, rockets and heavy torpedoes | Continuous prism beams, rapid pulse lasers and autonomous bits |
| **Combat role** | Long-range precision strikes and synchronized volleys | Dense kinetic fire and explosive bursts at close to medium range | Instant beam hits and precise tracking of maneuvering targets |

---

## Directory structure

```text
design_system/
├── README.md                    # Design system index
├── 01_principles.md             # 3D modeling principles, coordinate system, LOD and triangle budgets
├── 02_factions.md               # Art direction for three factions across ten classes
├── 03_weapons.md                # Weapon specifications, sockets, Godot effects and combat balance
├── 04_shipkit_blueprint.md      # Roadmap for Shipkit code, JSON and the Godot prototype
├── tokens/
│   ├── palette.json             # HEX, sRGB, Shipkit HLS [h,l,s] and PBR material tokens
│   ├── silhouettes.json         # Proportions, bevels, symmetry rules, dimensions and LOD budgets
│   └── weapons.json             # Weapon geometry, sockets, combat and VFX parameters
└── references/
    ├── README.md                # Reference images and hybrid design guidelines
    ├── type1_vanguard_battleship.jpg
    ├── type1_vanguard_fighter.jpg
    ├── type2_corsair_battleship.jpg
    ├── type2_corsair_fighter.jpg
    ├── type3_sovereign_battleship.jpg
    └── type3_sovereign_fighter.jpg
```

---

## Checklist for building 3D ships

Check these six points whenever you design a hull, part or ship.

1. **Zero gravity.** Check for thin delta wings, vertical tail fins, naval bridge towers, masts and empty undersides cut off at a waterline. Avoid these features in space ([01_principles.md](01_principles.en.md)).
2. **Faction silhouette.** At 48 px, distinguish the symmetric angular wedge of `vanguard`, the asymmetric orbital hull of `corsair` and the streamlined ring nacelles of `sovereign` ([02_factions.md](02_factions.en.md)).
3. **Colors and materials.** Use faction `hls` values and PBR roughness and metallic ranges from [tokens/palette.json](tokens/palette.json). Keep military olive green off `corsair` hulls.
4. **Weapon doctrine.** Match weapon families and turret housings to the faction. Check barrel pivots, firing arcs and socket names (`socket_<weapon>_N`) against [03_weapons.md](03_weapons.en.md).
5. **Scale cues.** Include 4 m panel tiles (`TILE_M = 4.0`), lit cabin windows on classes other than fighters, red port (+Y) and green starboard (-Y) lights, and faction stencils.
6. **Game performance.** Verify the `game` LOD0 triangle budget for the class in [tokens/silhouettes.json](tokens/silhouettes.json), three `MSFT_lod` levels (`0.5 / 0.25 / 0.12`) and the transition to a two-material `_FAR` mesh.

---

## Shipkit implementation status on 2026-12-20

Required faction parts are listed under `required_part_prefixes` in the [silhouette tokens](tokens/silhouettes.json). After adding a recipe variant, run `python shipkit.py check --per-role 30` to check 10 ships per faction in each class. Inspect the top and side views using the [modeling examples](02_factions.en.md) and [48 px comparison method](../plans/archive/11_design_refinement.en.md). The [weapon specifications](03_weapons.en.md) describe turret rotation limits and launch clearance for deck-mounted weapons.

The changes below implement this design system. See the [phase 10 rollout](../plans/archive/2026-12-19.en.md) and [faction geometry revisions](../plans/archive/2026-12-20.en.md) for their history. The [phase 11 comparison](../plans/archive/11_design_refinement.en.md) covers silhouette and turret checks. See the [user guide](../docs/guide/README.en.md) and [ship features](../docs/05_ship_features.en.md) for usage and implementation.

- **faction = `look`:** `regular`(vanguard), `outlaw`(corsair), `sovereign`. This is the `_01` Vanguard, `_02` Corsair and `_03` Sovereign. The recipe `"looks"` is used to determine the proportions and fractional hulls. `fleet.json`'s `faction` and `build --look` use the name of this design system (`vanguard`, `corsair`, `sovereign`).
- **Enabled:** faction palette and emission color, gold-te material(`trim`), Vanguard split player(`prow_rail`, `hull_split_*`), Rainscreen nacelle, Landfill bridge, Front tilt arm, Corsair right-side boom(`boom_*`), Left-hand truss bay(`bay_*`: cryogenic sphere, copper heat sink, amber furnace), visor bridge, rotating nozzle, Sovereign ceramic blade hull pramism Athlete (`prow_lance`)·Panorama bridge·Halo nacelle, by action turret housing and new weapons (`rail_cannon`, `rotary`, `rocket`, `vls`, `prism_beam`), action marking (line, four-wire, gold wire, Sovereign sentence), action finishing (`paint.FINISH`: Vanguard matte titanium, Corsair Forged Graphite,Sovereign Satin Ceramic Roughness 0.48, by action Cockpit Glass), Sovereign Shoulder Obsidian `cowl_seams` Covereign silos, gold bars, by faction mining (Vanguard hatch-covered ore casks, Corsair open-pass drill booms, Sovereign sealed storage and optical miners), Corsair fighters (combined concept illustration) `references/type2_corsair_fighter.jpg` Road: wide and flat arrowhead hull `hull_corsair_fighter` Heeled nose, two big engines of antiques, right-handed boom attached to the hull `boom_fighter` Gloves Muzzle brake Gatling gun, Honeycomb rocket pods, green lights, long trusses in the left side `bay_fighter` (front silver sphere, middle large amber furnace, back copper board, high solid mass red light, inner jaw) and thick pipe tubs under it, titanium tecanopy `canopy_visor` The red target. `sight_red` Two bunt orange belts behind the nose, white numbers on the top of the nose and a pair of navigation lights on all spacecraft (checklist) 5 A ship without any modifications is rebuilt. `check` `no nav lamps` Hold on, asymmetry. Balanced Test (`check` `lopsided` Tags: 12%), by ship class `game` LOD0 Triangular budget (recipe) `"tris"` Overboard spaceships re-build with different variations `check` `over budget`), prototype's faction weapon number, faction shot color (`shot_color_hex`), and weapon by weapon Figure (`vfx`: beam duration, prism white seams, railgun stems and muzzle rings, rocket fire, explosion size, missile tail color)·faction strike picker.
- **Not yet:** Sovereign autonomous bit (`drone_bay`: the kit doesn't have that socket), prototype 3 wave (only two fights, up to two actions on one side).
- **Tokens and other things:** vertex colors(`COLOR_0`) is a linear value, so if you use the sRGB number of `palette.json` as it is, it will float brightly. Vanguard looked as white as Sovereign, so he picked it darker as he saw the picture (brightness on the side 0.27, top) 0.44). Corsair lights (`emissive_main`) use the value of a linear conversion of the token color (in this case, a whiteish yellow in Godot). The copper (`thermal_copper`) and the bunt orange (`accent_orange`) are the same token number: if you change it linearly, it will look red and brown in Godot, and if you write it that way, it will look like copper and bunt orange. The cockpit glass (`pbr.canopy.tint_srgb`) is the same as Vanguard and Sovereign (Godot to blue glass, golden glass), while the Corsair is a linear value (it looks like a brown plate hatch and is a dark visor of the concept). The surface center of the asymmetrical Corsair is within 9.7% of the width (base 12% and `check` are resized per spacecraft). The bottom end of the triangle goal is only centuries: 24 out of 150 is lighter, and most 60~80 m battleships are 5~6 thousand. It's not a matter of performance, so just keep the top of the budget.
