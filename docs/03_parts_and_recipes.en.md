# 03 Parts and recipes

[한국어](03_parts_and_recipes.md) · **English**

The kit stores its parts and recipes as JSON in two folders. Most ship changes and additions only require editing these files.

| Directory layout | What it does | Parable |
|---|---|---|
| [`shipkit/parts/`](../shipkit/parts/) | Hull·bow·arm·turret·bridge etc. parts JSON 192 | Lego Block |
| [`shipkit/roles/`](../shipkit/roles/) | Ship class recipe 10 to determine the position and probability of selection of parts | Purpose |

The name of the file is the name of the part or ship class. If the JSON is broken or missing the required space, it will tell you which file it is and stop.

## Parts

Part types are specified in JSON and `"kind"`. The hull and the bow look like without `kind` (if `spine` is present, hull and if `segments` is present, bow). Both without an `kind`.

### Hull (`hull_*`)

The ship's body. Extend the section (segment) back and forth in the middle box (`base`).

The [Aircraft Recipe](../shipkit/roles/fighter.json) is based on the base model. Common `hull` and `nose` are replaced by candidates for each faction. The actual number of candidates for assembly can be found in [The ship class](04_roles.en.md#overview).

```json
{"proportions": [1.1, 1.0, 0.72],
 "spine": {"front": [{"len": 1.0}, {"len": 0.9, "scale": [0.86, 0.88]}],
           "rear":  [{"len": 0.8}, {"len": 0.25, "scale": [1.35, 1.2]}, {"len": 0.9}, {"len": 0.25, "scale": [0.88, 0.88]}]},
 "anchors": {"second": "F1"}}
```

| Columns | Meaning. |
|---|---|
| `proportions` | `[길이, 너비, 높이]` ratio of middle box |
| `spine.front`, `spine.rear` | A forward-to-back section list. The front section is `F0`, `F1`..., and the back section is `R0`, `R1`... |
| `chamfer` | chamfer width (the ratio of cutting long corners). Each Spaceship 0.15~0.3. It is like a freighter’s side. 0.1~0.14 |
| `anchors` | Which section is named in this hull (below "place")? |

It's a section.

| Columns | Meaning. |
|---|---|
| `len` | Length |
| `scale` | `[너비, 높이]` magnification at the end. Smaller than 1, narrower, wider. |
| `continuous_chamfer` | In the short section where the width changes rapidly, the length direction is chamfered. Specify `true` when the forward and back chamfer overlaps, such as `F1` and `R1` in [Corsair battleship](../shipkit/parts/hull_anvil.json). The default is `false`. |
| `offset_z` | Move the end face up (+) or down (-) (rate on height × length) |
| `rot_y` | Bend the end side by the angle, and then grow in that direction from the next section (front section is + side nose is down) |
| `ribs` | `[수, 줄임]`Wrinkles |
| `extra` | The original constructor's addition |

`scale`, `offset_z`, `rot_y`, **Straight Section** is a flat section. Parts such as turrets, bridges, and arms are attached to straight sections only. Parts on the oblique side fall silent, so keep the section straight where the part will go up.

### Bow (`nose_*`)

This is a list of sections before the hull. It's like a hull section.

```json
{"segments": [{"len": 0.5, "scale": [0.6, 0.9]}, {"len": 0.45, "scale": [0.55, 0.6], "offset_z": -0.1}]}
```

The bow section also has an `F` number. If the previous section is 2, the bow section is `F2`, `F3`... The bow section does not contain any additional pods. The `nose_mount` is a short straight bow made by running the drill on a flat surface.

### Other parts

| The Type`kind`) | What it does | Main Cannes | Yes |
|---|---|---|---|
| (None) Arm | A structure that extends to the side. It's a new place. | `span` Length, wet back `sweep`, `cant_deg` forward angle (first if specified), through `twin` support, `chord` root and end width, `thick` Thickness, `name` end spot, `lift`, `sections` | `arm_canted`, `arm_sponson`, `arm_stub`, `mining_arm` |
| `fin` | Low mass on the back (not the tail) | Same as arm. | `keel_dorsal` |
| `nacelle` | engine nacelle. The back of the nozzle (symmetrically) | `radius`High, `length`, `pylon`, `pylon_chord`, `shift_x`, `plates` armature on long sides, `nozzles` nozzle Wed(1 Or `[가로, 줄]`), `sides: 8` eight angle kegs, `intake: "halo"` Golde Light Collar Inlet, `louver` Louver Band Number | `nacelle`, `nacelle_heavy`, `nacelle_louver`, `nacelle_halo`, `nacelle_prism` |
| `turret` | A gun above (or below) the hull | `weapon` (`cannon`, `laser`, `missile`, `railgun`, `rail_cannon`, `rotary`, `rocket`, `count` in a row The door. `barrels` barrel Wed, `size`, `face: "bottom"` Under the ship, `launcher: "torpedo"` or `"vls"`, `tubes`, `length`, `coils`Fixed, `fixed: true` rotating weapons (`cannon`, `laser`, `rail_cannon`, `rotary`) (Gatling gun under Corsair fighter boom) | `turret_dual`, `laser_turret`, `railgun`, `torpedo_tubes`, `turret_rail`, `turret_rotary`, `rocket_pod`, `vls_cells` |
| `tipgun` | A fixed weapon at the end of the arm | `weapon`, `drop` | `gun_cannon`, `gun_laser`, `missile_rail` |
| `bridge` | Bridge, command block, keel under the ship | `unit: "hull"` hull size standard, `foot` floor rate, `tiers` floor roll, `band` window band, `wings` band is pulled aside, `roof`Down, `shift_x`, `face: "bottom"`, `visor` Black glass(Corsair·Sovereign), `trim` roof rim cracked | `bridge_small`, `command_block`, `ventral_keel`, `bridge_flush`, `bridge_visor`, `bridge_panoramic`, `command_flush`, `command_visor`, `command_panoramic`, `bridge_cab_trim` |
| `canopy` | Fighter cockpit glass | `foot`Metal Te (thickness ratio) for each `height`, `shift_x`, `tiers` glass layer roll `[높이, 길이 배율, 너비 배율, 뒤로 물림]`, `frame` glass plate | `canopy`, `canopy_visor` (Corsair: Two layers of tethou dark glass) |
| `sight` | Red optical sighting under the bow (Corsair fighter, `tip`) | `lens` Large lens radius (hull size ratio) | `sight_red` |
| `belt` | Side Glove Band | `cover` Covering Rate, `depth`, `drop`, `slope` | `belt_plate`, `belt_heavy` |
| `sensor` | Reconnaissance Antennas and Support Units | `span` The width and `height` height are based on the hull height. Based on `array`, `regular` receivers have two rows, `outlaw` grid, and `sovereign` optical lens. `panels` can be plate or grid | `sensor_array` |
| `cargo` | Cargo. Let's pick an `shape`. | Box shelf (basic), `tank`, `ring`, `sphere`, ore tins with vertebrae `hopper`. `count`, `rows`, `cover`, `gap`, `sides`, `ends`, `ratio`, `wall`, `heap`, `rubble` etc. `hopper` to `sealed: true` Cotton ore pile instead of hatch cover (`hatches` hatch number, `cover_h` height) | `cargo_rack`, `cargo_tank_ring`, `cargo_sphere`, `ore_hopper`, `ore_hopper_sealed`, `ore_store_sealed` |
| `cargo` · `shape: cowl` | One sealed pod with a gold ring. | `rows: 1`, `cover`, `gap`, `rack` | `cargo_cowl` |
| `hangar` | The side hangar (Sovereign ship cantega gold) | `count` Number of squares, `rows`st floor, `taper` outer length ratio, `cover`, `plate`, `mouth`, `frame`, `depth` | `hangar_bays`, `hangar_bays3`, `hangar_split` |
| `deck` | Flight decks (runways, indicator lights, back-mounted blocks) | `cover`, `height`, `slope`, `runway`, `lights`, `hangar` | `deck_flight`, `deck_wide` |
| `drill` | Bow Drill | `size`Number of teeth, `length`, `tiers`, `teeth` | `drill_head`, `drill_long` |
| `cutter` | A small drill at the end of the mining arm. `beam: true` face drill instead of luminous lens emitter (Sovereign optical mining) | `radius`, `length`, `size`, `head`, `tiers`, `teeth`, `shift_x`, `beam` | `cutter_head`, `cutter_beam` |
| `prow` | action bow at the end of the bow: two-pronged rails (`style: "rail"`, middle railgun), light grooves (`"lance"`, prism beam), fighter noses (`"fighter"`) | `style`, `weapon`, `length`, `channel` Home Width, `slot`, `floor`, `taper` | `prow_rail`, `prow_lance`, `prow_fighter`, `prow_needle` |
| `boom` | Corsair right armament boom (one side only, 05 "Corsair boom and engine room") | `length`, `width`, `height`, `out` hull and flung distance, `shift_x`, `z`, `top`·`bottom`·`front` Weapons (`weapon`, `count`, `size`, `tubes` …), `drill` Drills at the front of the boom (`size`, `head`, `tiers`, `teeth`: Corsair) miner), `gatling` 6 extension fixed Gatling gun (`size`, `barrel`, `y`, `z`), `rockets` front Inside the Rocket Ford.`tubes` `[가로, 세로]`Embedded depth, `length`, `w`, `h`, `y`, `z`, `sunk` front and back, Ford length multiples: either Put a flat armature in front of the top of the `brow`. Armored forehead (boom height ratio) above the weapon, rightward navigation lights on the side outside the `lamp` boom (a few in the front length). If `out` is below 0.05, there's no support. | `boom_ordnance`, `boom_rotary`, `boom_turret`, `boom_torpedo`, `boom_drill`, `boom_fighter` (Gatling gun and rocket pod in front) |
| `bay` | Corsair left-side truss engine room (one side only) | `depth`, `spheres` low temperature sphere, `radiators` heat sink number, `core` luminous furnace (`core_r` radius, `core_h` height ratio), `bays` column count, `rise` Height Soaring Up, `roof` We Upper Copper Heatsink Wed(`roof_from` from two lines); `cage` `armour` If we put it together, we put it in a hull: Columns and brackets and top ribs are titanium, X-shaped braces on the open top, silver spheres on the front, a bar-height bar behind them, `roof` is a copper board that crosses the back `roof_len` length, and a piece of scrap higher than us behind us, below Outward jaws (`ledge` height ratio), thick sheets on top; `pod` heat resistant keg(`length`, `radius`, `out`, `shift_x`, `z`, `fins` Copper Collar Number, `pipes` Copper Number of pipes, `drop` under our base (if 0 is attached to the jaws without a brace), `cowl` ahead Deep inlet, copper sleeve, spread out with a few spaceships in the radius: `cage: true` hangs under us, or floats beside us; `lamp` navigation lights (with `armour`) to the left of the outside of the solid mass | `bay_truss`, `bay_small`, `bay_reactor`, `bay_fighter` (we, under the pipe tub) |

Most of the time, it’s about the number of holes. So the same parts are right for both small and large spacecraft. Turret size is determined by the size of its face and the height of the man hull before putting the parts on.

**The above parts in one section:** Bridges, turrets, decks, command blocks, cockpits, and drills stand only on one of the largest (or front) sides of that section. To put the command block and the turret into one block, divide the block into two straight sections.`hull_carrier_twin`, `hull_pusher`).

**Tag:** Glove belts, cargo shelves, hangars, ore bins are built later. Since the arm and engine nacelle grow sideways, the arm has no place in the first use. If your arm or engine nacelle has already written, you don't wear gloves on the oblique.

## Ship recipes

```json
{"name": "fighter",
 "size": [5, 8],
 "shape_ranges": {"front": [0.84, 1.24], "rear": [0.82, 1.24]},
 "tris": [2200, 4200],
 "hull": ["hull_fighter", "hull_slim", "hull_brick", "hull_dart", "hull_delta", "hull_boom"],
 "nose": ["nose_needle", "nose_wedge", "nose_snub"],
 "engines": [1, 2],
 "slots": [
   {"at": "F0", "pick": ["canopy_visor", "canopy_visor", "canopy_visor_long"], "chance": 1.0, "looks": ["outlaw"]},
   {"at": "boom", "pick": ["boom_fighter", "boom_fighter", "boom_fighter_gatling", "boom_fighter_rockets"],
    "chance": 1.0, "looks": ["outlaw"]},
   {"at": "bay", "pick": ["bay_fighter", "bay_fighter", "bay_fighter_open"], "chance": 1.0, "looks": ["outlaw"]},
   {"at": "tip", "pick": ["sight_red"], "chance": 1.0, "looks": ["outlaw"]},
   {"at": "tip", "pick": ["prow_fighter", "prow_fighter", "prow_fighter_long", "prow_fighter_blunt"], "chance": 1.0,
    "looks": ["regular"]},
   {"at": "R0", "pick": ["arm_canted", "arm_canted", "arm_canted_long", "arm_canted_short"], "chance": 1.0,
    "looks": ["regular"]},
   {"at": "wingtip", "pick": ["gun_cannon", "gun_cannon", "missile_rail", "nacelle"], "chance": 1.0,
    "set": {"radius": 0.15, "length": 1.1, "pylon": 0.08, "pylon_chord": 0.4}, "looks": ["regular"]},
   {"at": "tip", "pick": ["prow_needle", "prow_needle", "prow_needle_short"], "chance": 1.0, "looks": ["sovereign"]},
   {"at": "R0", "pick": ["arm_cantilever", "arm_cantilever", "arm_cantilever_wide", "arm_cantilever_short"],
    "chance": 1.0, "looks": ["sovereign"]},
   {"at": "wingtip", "pick": ["nacelle_prism", "nacelle_prism", "gun_laser"], "chance": 1.0, "looks": ["sovereign"]}],
 "pod_rate": 0.0,
 "must": {"has": ["arm_"], "not": ["bridge_", "turret_"]},
 "windows": false,
 "marks": {"digits": 2, "emblems": [1, 7], "side_emblem": 0, "labels": 0.12},
 "looks": {"regular": {"hull": ["hull_split_interceptor", "hull_split_interceptor", "hull_split_interceptor_long",
                                 "hull_split_interceptor_wide"], "nose": ["nose_mount"], "shape_ranges": {"span": [0.88, 1.19], "cant_deg": [-4, 6]}},
           "outlaw": {"hull": ["hull_corsair_fighter", "hull_corsair_fighter", "hull_corsair_fighter_long",
                               "hull_corsair_fighter_heavy"],
                      "nose": ["nose_chisel_fighter", "nose_chisel_fighter", "nose_chisel_short", "nose_chisel_long"],
                      "anchors": {"boom": "base", "bay": "R0"}, "engines": [2, 2], "beacon": "amber",
                      "must": {"has": ["boom_", "bay_", "sight_"], "not": ["bridge_", "turret_"]},
                      "marks": {"labels": 0.12, "digits": 2, "number_at": "top", "accent": "band", "tally": 0.8,
                                "band": {"at": [0.24, 0.36], "width": 0.08, "tilt": -20}},
                      "shape_ranges": {"boom_shift": [-0.14, 0.17]}, "rough": 0.1, "machinery": 0.1},
           "sovereign": {"hull": ["hull_ace_twin_needle", "hull_ace_twin_needle", "hull_ace_twin_needle_long",
                                  "hull_ace_twin_needle_wide"], "nose": ["nose_mount"],
                         "shape_ranges": {"span": [0.82, 1.24], "sweep": [-0.2, 0.2]}}}}
```

[Faction of choice](../shipkit/catalog.py) is the ratio of `looks` to `share`. The by fraction item overwrites a common item, and `shape_ranges` follows the merge rule below. If the slot does not have an `looks`, apply to all factions, and only use the factions in that list. Color is defined in `paint.FACTIONS`.

- If you write the same name twice on the list, it will be picked up as often. The fighter wrote the shape of the concept picture (original parts such as `hull_corsair_fighter` and `prow_fighter`) twice, the most frequently occurring, and the length, width, arm, and arm were written down once in a different variant (04 "fighter").
- The base model skips the missing positions in the hull and bow. A mission variant is an error if it is missing.
- If the spot is listed (`["F0", "base", "R0"]`), place the component once chosen (gloves next to the battleship).
- Each slot has a random number in the order it is written. So if you insert a slot or change the order, the ship class will be different.
- `"tris"` is the `[목표 아래 끝, 예산]` of the `game` LOD0 triangle (split the `game_lod0_tris_target` of the design system `tokens/silhouettes.json`). Over-budget spaceships are restructured with a different variant of balance check, while `check` fails over spaceships and only knows how to make them lighter than the bottom end. If you add the heavy parts, you'll have to rebuild the spaceship.
- `"rough"`, `"machinery"` changes the roughness of the faction (probability of creating one more non-decimal side) and the machine chunk ratio (`geometry.blueprint.LOOKS`) between the plates only to this ship class. Corsair fighters are both 0.1s (Corsair Base 0.35: Boom and we're already over budget because we're heavy).
- `"marks"` `"number_at": "top"` The number is in the middle of the bow top (the white number for the spacecraft with a band read in front), `"accent": "band"` Instead of the Corsair-emphasis dead line, paint a wide band that wraps around the bow. `"band"`: `at` A list of hull length ratios from the tip of the nose to the middle of the band (with the exception of the gun in front of the nose). `width` hull length ratio, `tilt` Tilt: + is back up, is forward). `"tally"` is the probability that the Corsair spacecraft will be shot (default 0.45), and if the number is on the top, the shot will be placed on the side of the nose. All three use Corsair fighters (`type2_corsair_fighter`'s white `44`, two bunt orange belts, and a shot down on the side of the nose). Corsair's Hull `hull_corsair_fighter` will boom with its `anchors`, F-0, and we will be on the base (overwrite Recife's `boom` and `bay`).

### Base model cargo dimensions (`hold_ranges`)

The `looks.<세력>.hold_ranges` of transport and large cargo ships has a dimension range by part. For example, `"cargo_spindle": {"cover": [0.63, 0.99], "gap": [0.05, 0.14]}` sets the length and spacing of the front and back groups, respectively. The shelves that receive the ratio of the two axes write down the two pairs in the range `cover`.

After selecting the equipment, use a separate random number for seeding, parts, mounting locations and dimensions. The result is written as `cargo_spindle@F0` in Blueprint `hold_layout`. Overwrite parts by their default, their dimensions, and the mounting specifications directly when assembling. It does not apply to mission variants. The equipment match continues to compare only `parts`, so we don't count the difference between the devices.

### Hull and equipment ranges (`shape_ranges`)

The fighter, frigate, cruiser, miner, and Vanguard, Sovereign, corvette, destroyer, and battleship pick up the equipment, and select each dimension as an independent random number, `shape.<이름>`, and store it in the `shape` of the blueprint. This does not apply to mission variants and old blueprints that do not have this field. The direct value of `parts` is preferred.

by fraction `looks.<세력>.shape_ranges` adds the dimensions of the fraction to the common dimensions of the ship class. The same principle applies to the action setting. For example, Vanguard destroyer adds `rear` and `engine_gap` to `front`. If you specify an empty object `{}` like Corsair destroyer, it does not apply to the common dimensions. `proportion_ranges` uses the entire by-faction list, so specifying `[]` as the Corsair cruiser maintains the basic ratio of the central section. You can see the same seed change in [by ship class.](../plans/archive/29_fleet_review.en.md#before-and-after-by-ship-class).

| Dimensions | How to use for assembly |
|---|---|
| `front`, `rear` | The length of the front and back sections, including the rider, is the scaling factor. Keep the middle section and the mounting position name. |
| `span`, `sweep` | The length of the support belt and the cutting arm is an increase of the magnification and the amount of backbiting. The increments are the length of the roots, and the negative moves forward. |
| `cant_deg`, `lift` | Vanguard Fighters 4° ~ +6° Plus, Vanguard corvette's dual supports ± max 6° Plus. Sovereign corvette adjusts the end height in the ± 10% range of support length. |
| `engine_gap` | Hull is an assembly unit that adds directly to the base support length of a single engine. The engine spacing at the end of the arm is determined only by the arm length. |
| `engine_shift` | Add a single nacelle `shift_x` directly to the hull. The positive moves to the player. The Vanguard battleship is a ± 0.24, the Sovereign battleship is a ± 0.18 assembly unit. |
| `boom_gap`, `boom_shift` | It's an increase in the ratio of the gap between the bull and the boom. The amount of travel is based on the length. |
| `drill`, `wall`, `cover` | Multiply the length of the drill, the height of the ore wall, and the length of the barrel. When you replace the drill, the scale is the same and the base length of each part is different. |

The `tipgun.drop` of the Sovereign Strike type is specified directly on the mission equipment. Ford Dimensions Unit `h` of 0.62, down, down, as far as the 0.14 at the end of the arm. The pedestal hangs at the end of the arm and inside the pod, and the firing position of the muzzle moves with Ford.

### Families and variants (`family`)

Each [Ship recipes](../shipkit/roles)'s `looks.<세력>.family` is applied when specifying `--variant`. `id` is the family name, `hull` and `engines` are the common hulls and main engines. Subtract `variants[형식]` from common `slots`. The file number of `all` is determined by the small order of the format, so attach the new format to the back. If you use a mounting position that does not exist in the series, it is an error.

`proportion_ranges` contains the scaling range of the central section length, width and height in `[[최소, 최대], …]` order. If there is a value in the series, first and foremost, use the ship class setting. The actual three values, calculated as separate random numbers, are written in `proportions` in blueprint. The remaining section length of the hull is maintained, so the ratio of the center to the front and back is changed. When you retry a balance test, the series' cross-section and chamfer values remain the same.

The default value for `chance` is 1. Let's use common settings for `set` and put a bunch of matching settings in `options`. For example, the Reconnaissance type uses an 6 for a wide antenna and an 4 for a narrow antenna. Riders and lengths are series seed, and equipment settings are fixed in series seed and format. This value is maintained even when it's re-imposed in the balance test.

### Named attachment points (`anchors`)

Each section is different. So, instead of the section number, recipe places parts on names like `main`, `second`, and `drive`, and it's set in three places to which section. It wins to come back.

1. Kit default: `tip` = last section of bow
2. `anchors` of recipe: Yes) Battleship `{"main": "F0", "second": "F1", "third": "R0", "drive": "R1", "flank": ["F0", "base", "R0", "R1"]}`
3. `anchors` in the hull file: e.g. `hull_hammer` `"main": "F3"` (the main cover on the front head)

You can do two more with `anchors` in the hull file.
- Rename the section itself: `hull_boom`'s `"F0": "F3"` puts the lunar cockpit on `F0`'s front chunk `F3`.
- Empty the empty list: `hull_broadstern`'s `"R1": []` does not have an arm in front of the large engine.

So one recipe is right for many different hulls.

## Parts you can select manually

[Common Choice Rules](../shipkit/catalog.py)'s `part_choices()` is in the `pick` of the faction slots below and returns only the actual part file. Display duplicate entries for weighting only once. The mission variant and the rest of the ship class use automatic selection.

| ship class | faction | Location | `--part` Value |
|---|---|---|---|
| The base model | Vanguard | `R0` | `arm_canted_short`, `arm_canted`, `arm_canted_long` |
| miner base model | All | `tip` | `drill_head`, `drill_long` |

`tip` merges the number of front sections of each hull and the rider into the actual last `F` section. In the blueprint at the end of the auto-generation, the replica is repaired only when exactly one part matches that location and the candidate name. Recipe and original part files are retained.

## Adding new parts and recipes

### New parts

1. Copy a similar part file and save it to `shipkit/parts/<이름>.json`.
2. Change the price.
3. Put the name in the `pick` list of recipe to write.

### New ship classes

1. Copy the most similar recipe and save it as `shipkit/roles/<이름>.json`. The kit can be directly read into the `roles` folder and created with `--roles <이름>` just by inserting the file.
2. If you want to be picked up when doing `build` without options, add the name to `shipkit/profiles.py`'s `ROLES`.
3. In addition to the `godot/prototype/ship.gd` ship class table and the `battle/formation.gd` fleet configuration, it can be used in the game prototype.

### New shapes

Like drills, tank rings, the currently missing shape has to add a function to `shipkit/geometry/`'s corresponding component module (the weapon is `weapons.py`) and call that `kind` from `shipspec.build`. Follow the rules of [10 Developer guide](10_dev_guide.en.md) (face tags, random flow, mesh order).

### Checks after adding a part or class

```bash
python shipkit.py check --per-role 15
```

If you have a basic 10 ship class, check the `must`, engine nozzle number, balance, fire arc and triangle budget for the total 150. When creating an image, select a different output folder than the existing group.

```bash
python shipkit.py build --profile game --roles fighter --per-role 8 --preview --out out/recipe-review
```

If you fix the recipe, the **The ship class has the same number.** ship class remains the same. If you don't have to change the ship you've already put in the game, compare `fleet.json` before and after fixing it.
