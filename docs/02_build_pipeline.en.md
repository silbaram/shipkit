# 02 Build pipeline

[한국어](02_build_pipeline.md) · **English**

This guide traces a call to `python shipkit.py build` through to the exported GLB. Function names match the source so you can follow each step in the code.

## Start from Studio

Start [Studio](guide/README.en.md#build-a-ship-in-studio) with `python shipkit.py studio`. [commands/desktop.py](../shipkit/commands/desktop.py) starts Tk. [studio_ui.py](../shipkit/studio_ui.py) manages inputs and job state. [studio_views](../shipkit/studio_views/) provides the generation, comparison and [2D asset screens](11_studio_and_pixels.en.md). [studio.py](../shipkit/studio.py) gets the options from the class recipe’s `looks` and each faction’s `family.variants` and maps them to Korean labels. The base model omits `--variant`. Studio builds one ship at a time, so the list excludes `--variant all` and `--profile both`.

1. `Design.filename()` checks inputs against the [shared selection rules](../shipkit/catalog.py) and computes the filename. `reserve_folder()` reserves a new working directory.
2. `Build` uses the same Python interpreter to run `shipkit.py build --seed N --preview studio`. Every 100 ms, Tk polls for child process completion and reads render and verification progress from `build.log`. Canceling or closing the window stops the current child process.
3. Studio checks for exit code 0, a single ship in `fleet.json` with the expected filename, and both the GLB and blueprint. It replaces the last result and settings only after loading the preview PNG. A failed build displays the log path and cause.

### When I look at the saved spaceship again,

- [`studio.recent()`](../shipkit/studio.py) finds up to 20 ships by checking successful verification entries in `seed-*/build.log`, the single-ship manifest, blueprint and model in the selected directory. [Recent work](../shipkit/studio_results.py) separately stores up to 40 paths and merges unique 3D results into the list.
- The Regeneration command shares [Factory Tour](../shipkit/quality.py) and `catalog.rebuild_args()`. Studio uses `direct=True` to restore the input number except for the retry suffix of the final seed.
- The build renders the oblique [preview](../shipkit/rend.py) once. When a different view or a missing oblique PNG is needed, `Render` imports the GLB in a separate process. It keeps the main mesh and turrets visible and hides collision, LOD and far meshes. The bow points left in the top, side and underside views. Side and underside renders add a temporary keel light and remove it even on failure. A same-named image from another folder never replaces this result.
- The camera projects the hull on the screen and the apex of the attachment at each point in time, aiming at the center of the horizontal and vertical range. The basic shooting width of the orthogonal camera is 1.15, the longest axis in the hull. Extend the shooting width only when necessary to leave more than 2.5% of the screen width on each of the four sides.
- The [comparison](../shipkit/studio_compare.py) counts weapon sockets in `fleet.json` by type. It groups both blueprints’ `parts` by `at` to compare counts and settings, keeping multiple parts at the same mount. Actual-size comparison scales image widths using `shipkit_frame_m` in the [PNG metadata](../shipkit/preview_frame.py). Older images use `max(size_m) × 1.15`. Only newly rendered images use the updated framing.

### Manual Selection and Export

1. `--part` is only allowed when specifying `--seed` and a ship class. Check [Candidate List](03_parts_and_recipes.en.md#parts-you-can-select-manually) before creating the output folder. Balance tests are always on.
2. [balance.build_role()](../shipkit/balance.py) ends autoselection and retry. If manual selection is available, `edit_part()` replicates the confirmed blueprint and replaces only `use` of the selected place. Write the selection to `manual_part` and assemble it once more with the same final seed. The `wingtip` made by the tilt arm is also recalculated.
3. Check the ratio·navigation lights·firing arc·game triangle budget, armor configuration and essential features and apply [Bonding Inspection](../shipkit/assembly.py). The percentage exception allowed in auto-generated will only be kept in the same breach. Stop editing failure without changing to another seed.
4. [Export](../shipkit/studio_files.py) copies only the selected result and the output option if it is the same. If the quality or built-in options are different, create one in the temporary folder and re-read the GLB to inspect it. Copy the result to a new folder only when the blueprint is the same except for the closure bevel setting.

## Commands and output paths

| Selected | Inputs and results |
|---|---|
| `build` | The default is 10 ship class × input seed 3 `game` · `hi`. There is an 30 per profile. |
| `--seed N` | The number that starts with 0. If you skip the ship class, all the basic 10 ship classes will be processed. If you want one, specify it as `--roles fighter --seed 1 --profile game`. |
| `--variant all` | If you skip the ship class, you skip the frigate and the faction. Create an [All formats of this series](04_roles.en.md#available-ship-families) with a seed. |
| `--only fighter_02` | Update only part of the file name within the specified group range. `--seed` cannot be used with `--only` or `--per-role`. |

`--out` names the parent directory of the profile. Using `--out out/demo --profile game` writes the bundle to `out/demo/game`. Pass the folder containing `fleet.json` to `verify`, `quality` or `proto --pack`. [Output handling](../shipkit/commands/fleet.py) checks for invalid inputs and path conflicts before building both profiles.

## Overview

```
shipkit.py build
 ├ commands.fleet.prepare()                       Check classes, factions, variants, seeds and output paths via catalog
 └ commands.fleet.build_both()                    Run build() in separate Blender processes for game and hi
    └ export.export_fleet(out, profile, per_role, roles)
       └ For each class and number (cruiser_01 = seed 0, cruiser_02 = seed 1 ...)
          ├ balance.build_role(role, seed)       Select, build, measure and retry with a variation seed if needed
          │  ├ roles.ship_from_role()             Recipe → blueprint (spec)
          │  ├ shipspec.build(spec)              Blueprint → Blender mesh and paint
          │  ├ balance.measure / problems        Part proportion checks
          │  └ arcs.measure / problems           Available firing arcs for each weapon
          ├ export                               Bake bevels, separate turrets, AO, UVs, sockets, LOD, far mesh and collision
          ├ validation.mesh.validate_export_mesh Clean duplicate faces and edges, preserve unique faces
          ├ Blender glTF export                  GLB
          ├ glb.*                                MSFT_lod, off-scene nodes, packed colors and extracted textures
          └ <ship>.spec.json and fleet.json entry
       └ Write fleet.json. Only full builds remove unused ships and textures.
    └ checks.verify_dir(out)                     Reimport check (disable with --no-verify)
```

## 1. From recipe to specification (`roles.ship_from_role`)

Select the base model's hull, jockey, and equipment in order for `random.Random(f'{함종}|{씨앗}')`. The mission variant sets a common hull as a series and a seed, and selects the format-specific equipment and equipment settings as a separate random number.

1. Faction(`look`: `regular` Vanguard, `outlaw` Corsair, `sovereign` Sovereign) The number-k spacecraft will be given the same ratio of `looks` to `_01` Vanguard, `_02` Corsair and `_03` Sovereign. Then replace the recipe with the fraction (the fraction column of [`catalog.recipe_for`](../shipkit/catalog.py):`looks` is overwritten, and the slot is only that fraction).
2. In recipe `hull` and `nose`, select the hull and bow one by one.
3. Choose the number of engines (`engines` range), size (`size` range, meters). The color is faction palette.`paint.faction_colors`).
4. Highlighting color, marking is selected from **Other Random Water Flows**`{함종}|{씨앗}|accent`, `|marks`). So if you change the highlight color list or the marking, it's still there.
5. The name of the section that Hull and Bow create. Middle `base`, rear `R0`, `R1`..., front `F0`, `F1`....
6. Remove the name of the anchor. It's an order.
   - Kit default: `tip` = last section of bow
   - `anchors` of recipe: Yes) `"main": "F0"`
   - `anchors` in the hull file: If it's the same name, it wins. Example of `hull_hammer` `"main": "F3"`
7. Turn on the `slots` recipe. If the place is in this hull, then the probability of `chance` is one part in `pick` and put it there. If the place is listed, place the selected parts in each place. If you have an `set`, overwrite the part value. If the part has an `name` (e.g. `wingtip` in the arm), the name becomes a new place.
8. `fixed_forward`: Change the position of the railgun and prism beam that cannot be turned if the turret is blocked from above.
9. If you have [Size Range](03_parts_and_recipes.en.md) in the base model, the actual dimensions are recorded in `hold_layout` and `shape` after the machine selection is complete. Even if you adjust the dimension range, the random number order of pulling the equipment remains.

This excerpt shows the blueprint immediately after calling `ship_from_role("cruiser", 0)` during [recipe conversion](../shipkit/roles.py). Export writes the balanced result to [`<배>.spec.json`](06_output_format.en.md), where 배 stands for the ship name.

```json
{
  "seed": "cruiser-0", "role": "cruiser", "look": "regular",
  "hull": "hull_split_wedge", "nose": "nose_mount", "engines": 3, "size": 27.4,
  "shape": {"rear": 1.145, "engine_gap": 0.097, "front": 0.905}
}
```

## 2. From specification to mesh (`shipspec.build`)

The `geometry.blueprint.complete(spec)` Blueprint. Add sections of the hull and bow files, change the part name to the part value, and fill in the missing values (assembling, decorating, marking, etc.). Then `build` is built one after the other on a mesh.

| Workflow | Purpose | Function |
|---|---|---|
| 1 | Empty the scene (the material name is always the same) | `reset_scene` |
| 2 | In the middle box, extend section back and forth to make a hull`len`, `scale`, `offset_z`, `rot_y`, `ribs`) | `build` |
| 3 | Hull long edge chamfer (octagonal cross section). The cut-out band and the thin side are marked with `bare`/`thin`, so they don't carry parts. | `chamfer` |
| 4 | H the height of the man hull and the size U recover. The gun is H, the bridge and the glove are U, so the order of building the parts is not changing. | `build` |
| 5 | Parts building per seat: arm, engine nacelle, bridge, turret, cockpit, deck, drill, cutter, faction bow, Corsair boom and engine room, cargo. Gloves, cargo racks, hangars, they're on the side. | `add_wing`, `add_nacelle`, `add_bridge`, `weapons.mount`, `add_canopy`, `add_deck`, `add_drill`, `add_cutter`, `add_prow`, `add_boom`, `add_bay`, `add_hold`, `add_hopper`, `add_cargo`, `add_belt`, `add_hangar` |
| 6 | In addition, the probability of `pod_rate` of recipe is outside of the bow, slope, and part position. | `build` |
| 7 | Spot marking: Hull number and a flat surface where the sentence will go. There's no decoration on that side. | `plan_marks` |
| 8 | Decorations: grids, armatures, antennas, cylinders, discs, spheres, windows, engines. At each direction (up, side, bottom, front, back), change the proportion of the recipe to `style`, then faction (`LOOKS`: grid → armature, no antenna, nozzle shape). | `add_plates`, `add_engine`/`add_nozzle`, Original Generator Functions |
| 9 | Paste Marking: Number, Sentence | `add_marks` |
| 10 | navigation lights, beacons, taillights | `add_lights` |
| 11 | Small labels and dangerous stripes (avoiding the back) | `add_labels` |
| 12 | Symmetrical left and right: Bring the +Y to negative Y. The middle point is exactly y = 0. Corsair Boom and the engine room then remove one copy and move the boom weapon to -Y. | `cut_centre`, `symmetrize`, `recanon`, `one_sided` |
| 13 | Remove scattered points and edges, fixing the order of elements | `canonical_order`, `orient_edges` |
| 14 | Move the origin to the center of the exterior | `centre_of_surface` |
| 15 | Bevel modifier. Hull (game) or sharp edge (hi) depending on the board | `build` |
| 16 | Material 8 pieces and vertex lacquer (faction palette) | `paint.materials`, `paint.paint` |

Which part of each side is left in the integer property `addr`?`Tagger`). The name is either a hull section (`base`, `F0`, `R1`...) or a part name such as `tur@F0.top.0` (just turret on the top side of F 0), `brg@base.top.0` (bridge), `cgo@…#pod3` (cargo container). After the part name `@`, that part is the address `<이름>.<방향>.<번호>` on the side of the line. `top`, `bottom`, `side`, `front`, `rear`, `other`). Balance checks, pitches, lights, markings, and LOD all read this name.

Random numbers are created separately for each facet address (`geometry.streams.stream(seed, key)`). So if you add or subtract parts from one place, the decorations on the other side remain the same.

## 3. Balance checks and retries (`balance.build_role`)

After building a spaceship, do three things.

- **Factory Tour** (`balance.measure`): The thickness, length, bottom, top and side of each part of the hull. The default limit is engine nacelle thick 0.6, hump below 0.5, above 0.6, next 1.0, and change to recipe `balance`.
- **Firing arcs** (`arcs.measure`): For each weapon, shoot a beam at an 5 degree interval to measure the angle that doesn't block the hull. The fixed weapon must have the front left and right 4 degrees open, and the turning gun must have the 90 degrees open or more.
- **Triangle Budget** (`balance.game_tris`): The LOD0 triangle of the `game` pack (hull, turret, marking) must not exceed the second value of the recipe `"tris"` (the end of the design system `game_lod0_tris_target`). Whatever profile you create, click `game`.

[Balance checks](../shipkit/balance.py) The First Time `3r1` ~ `3r7` Maximum of the same retry 8 Evaluate a dog's request. Faction and marking retain the value of the first seed. `wild_rate` (default 0.1) is only applicable to part ratio exceptions. Check the fire arc/navigation lights. If all else fails, reassemble the least problematic candidates and write down the remaining problems in `fleet.json`'s `balance`.

## 4. Finishing and export (`export.export_fleet`)

| Workflow | Purpose |
|---|---|
| 1 | Trim corners Bake modifiers in the mesh and reorder elements |
| 2 | Just paint the round parts (cargo tank, etc.) smooth, and leave the rest on the angle.`smooth_round`) |
| 3 | Turn the turret off, head (left) and barrel (up and down) to each mesh.`split_turrets`) |
| 4 | Bake the ambient light shield (AO) into two 32 rays and multiply it by vertex colors. Turret (Hull`paint.occlusion`) |
| 5 | UV: 4 One texture per m (`box_uv` The round tank is wrapped around the perimeter. `round_uv` The back lens and the bridge window band. `lamp_uv` (), Marking Characters`decal_uv`) |
| 6 | Scale in meters, node extras `shipkit: 1` |
| 7 | Socket: Engine (nozzle), weapon (turret `turret_<무기>_N` > `_gun` > Socket), etc. |
| 8 | "Batang Mesh" without marking, to decimate the LOD 3 step and meter the error.`make_lods`, `lod_error`) |
| 9 | the LOD0 Marker`decal_lift`) |
| 10 | Turret's head and barrel's LOD: Reduce the number of faces (don't cut it down)`weapons.build_turret`) |
| 11 | far mesh: a mesh with a hull + turret, with material 2. These Stages (`make_far`) |
| 12 | Leave the markings visible for every LOD step.`mark_lods`) |
| 13 | Collision: convex shell made of foundation mesh and points of in situ turret (`<배>-convcolonly`) |
| 14 | Blender glTF Export (Tanzanti intentionally: when the file grows to 50% and the engine imports it) |
| 15 | GLB Rewrite (`glb.py`): Out of the scene for a distant spacecraft (`off_scene`), LOD nodes to `MSFT_lod` (`lods_to_msft`), vertex colors RGBA Bytes (`colors_to_bytes`), drawing to `textures/`, `images_out`) |
| 16 | `fleet.json` Write items and `<배>.spec.json` |

Without `--seed` and `--only`, the folder would be a group of ships created this time. Delete the uncreated kit name file (`<함종>_NN.glb`, etc.) and any non-vessel textures. `--only` re-builds the spaceship and merges it into `fleet.json` and erases nothing.

[Select rule](../shipkit/catalog.py)'s `builds` assigns the same file number to the batch generation and `--seed N`. If you do, you will only get the number for the Nth seed. `--only` reverses the seed and format at the specified file number, so the large seed's sole reproduction does not traverse the preceding number.

`--seed` sets the working folder once and passes the same path to both profiles. The specified location checks for collisions between the two profiles before executing and creates only a new profile folder when actually writing. It does not execute the whole cleanup and merging existing lists.

## 5. Reimport and verify (`checks.verify_dir`)

Reread exported GLB one by one and check in line with `fleet.json`. See triangle count, LOD steps and errors, sockets, turret nodes, distant spacecraft, marking, texture hash, vertex colors and more. The full list is in [09 Inspection and Quality](09_quality.en.md).

## Measure build time

`fleet.json`'s `seconds`'s are different for every spaceship. This value is excluded from [Crystalline Inspection](09_quality.en.md#determinism-across-builds-with-the-same-seed). Use the same profile and seed when comparing full time and also match preview and recheck options. `--profile both` creates two profiles in sequence in a separate process.
