# 01 Overview

[한국어](01_overview.md) · **English**

## What Shipkit does

Shipkit generates game-ready ships from a class, faction and seed. Use the same 3D model to create sprites for 2D games. Compare ships in [Studio](11_studio_and_pixels.en.md) or build several classes at once from the [command line](guide/cli.en.md#commands). You can also generate planets and star systems for 2D games and 3D flight.

Each 3D bundle includes the following.

- Three levels of detail (`MSFT_lod`) and a lightweight far mesh for distant ships
- A convex collision shape
- Engine, weapon and light sockets, including weapon type and firing arc for each weapon
- Turret nodes that turn left and right
- Vertex paint, shared textures, illuminated windows, navigation lights, hull numbers and faction emblems

Shipkit builds on the [SpaceshipGenerator](https://github.com/a1studmuffin/SpaceshipGenerator) Blender add-on. The original project stopped development after testing on Blender 2.77a. Shipkit updated the script for Blender 5.3 (`shipkit/spaceship_generator.py`) and added class recipes, repeatable seeds and game exports.

## Components

| Component | Location | Purpose |
|---|---|---|
| **Kit** (Python) | `shipkit.py`, `shipkit/` | Assembles parts according to recipes and writes GLB models and metadata using Blender’s Python module (`bpy`). |
| **Studio** | [studio_ui.py](../shipkit/studio_ui.py), [studio_views/](../shipkit/studio_views/) | Compares 3D candidates, converts ships to 2D, edits planets and systems, reopens results and exports game assets in one window. |
| **Pixel tools** | [pixels/](../shipkit/pixels/), [pixelplanets/](../pixelplanets/) | Creates 12 types of celestial bodies, 2D star systems, top and oblique sprite sheets from GLBs, and slice stacks for continuous rotation. |
| **Godot add-on** | `godot/addons/shipkit/` | Restores LOD, forward direction, collision, far meshes and marking materials on GLB import. |
| **Godot examples** | `godot/examples/` | Scripts for turret aiming (`turret_aim.gd`) and blinking navigation lights (`ship_lights.gd`) to adapt for your game. |
| **Godot projects** | `godot/benchmark/`, `godot/prototype/` | The CLI packages ships and the add-on into a runnable benchmark for measuring frame time on your hardware or a fleet combat prototype. |
| **3D Space backdrop** | [backdrop/](../backdrop/README.en.md) | Create a surface map of the sky and the celestial body, and draw rotation, orbital motion, food, air, and rings to match the 3D position and gaze of the celestial body in the game. |

The game will read the sockets of GLB, `extras`, and `fleet.json` to handle aiming, firing, and moving. 2D Pass a sheet or slice stack and a projected socket to the game. [2D star system](../pixelplanets/README.en.md#edit-a-2d-star-system) and [3D Background](08_godot_projects.en.md#distance-and-parallax-in-3d-star-systems) are different file types and coordinate systems.

## How a ship is built

```
Parts (shipkit/parts/*.json)      Hulls, bows, turrets, bridges, nacelles, armor and cargo
   ↓ Recipes select parts
Class recipes (shipkit/roles/*.json)   Assembly rules for each ship class
   ↓ Choose by seed (class name and number) → blueprint (spec)
   ↓ Python drives Blender to model, finish and export the ship
Ship (out/game/cruiser_01.glb ...) + blueprint (cruiser_01.spec.json) + manifest (fleet.json)
```

- **Parts** is just an JSON. For example, `laser_turret.json` is `{"kind": "turret", "weapon": "laser", "count": 2, "size": 1.2}`. What makes the shape real is the code for `shipkit/geometry/` and `shipkit/weapons.py`.
- **Ship recipes** sets the size, hull and bow candidates, the monthly part candidates and the probabilities, colors, and marking rules per place.
- **Seed** the base model. 0 Let's start. The input for `cruiser_01` is 0, and `cruiser_02` is 1. If you retry the balance test, the final seed will have an `r1`-like suffix. `--variant all` is a sequence of numbers in a single seed. When reproducing, combine ship class·faction·formal·parts·output options with code and tool version.
- **blueprint(spec)** is the result of recipe. It contains which bows and which parts are attached to which whistles. It's stored as `<배>.spec.json` every spaceship.

The details are in [02 Build pipeline](02_build_pipeline.en.md).

## Changes from the original generator

| | Source SpaceshipGenerator | shipkit |
|---|---|---|
| Select a spaceship | Random every time | Select ship class and action and reproduce the variation with seed |
| Shape | Box Hull + Random Decoration | dozens of hull, turret·bridge·engine nacelle·cargo·drill-like parts |
| Output | Blender Scene | GLB for games and metadata, 2D sheet and slice stack made from selected GLB |
| Check | None | recipe·balance·firing arc check, re-read check, same seed = same file |
| Game Engine | None | Godot Add-ons and examples, benchmarks, game prototypes |

## Directory map

```
shipkit.py                  Entry point for studio, build, check, verify, quality, bench, proto and pixel
shipkit/
  commands/                 CLI, per-profile processes and Studio startup
  godot_pack/               Install project templates, ships and space backdrops
  spaceship_generator.py    Original generator adapted for Blender 5.3, face extrusion, grilles and antennas
  catalog.py                Read recipes, classes, factions and variants without Blender, resolve seeds and filenames
  studio.py                 Single ship settings, recent results, build and render processes, result checks
  studio_files.py           Read and save settings, load blueprints and export a selected ship
  studio_compare.py         Weapon counts, per-mount differences and comparison scale
  studio_ui.py              Studio inputs and job state
  studio_gallery.py         Compare four seed candidates
  studio_views/             Ship and planet editors, previews, comparison, history and exports
  studio_jobs.py            Background jobs, status and cancellation
  studio_results.py         Recent result history and validation
  studio_delivery.py        Export 2D results for games
  pixels/                   Body and star system specs, GLB conversion, slice stacks and bundles
  roles.py                  Recipe → blueprint (spec), seeded hull, bow, parts, color, look and markings
  shipspec.py               Assembly order from blueprint to mesh
  geometry/                 Blueprint resolution, random streams, mesh operations and part geometry
  validation/               Design rules for assembly and quality checks
  weapons.py                Gun, laser, missile, torpedo and railgun geometry, turret LOD
  arcs.py                   Ray tests for firing angles clear of the hull
  balance.py                Retry oversized parts, obstructed weapons or excess triangles with a new variation seed
  paint.py                  8 base materials including trim, vertex colors, ambient occlusion (AO) and marking colors
  closeup.py                Adds the ultra profile's two close-up levels in front of the hi ship (shapes in geometry/ultra.py)
  export.py                 Edge finishing, turret separation, UVs, sockets, LOD, far mesh, collision and GLB export
  glb.py                    GLB rewriting for MSFT_lod, off-scene nodes, color packing and texture extraction
  checks.py                 Recipe checks (check) and reimport verification (verify)
  profiles.py               Output profiles (game, hi and the trial ultra) and default class list
  uvbox.py, rend.py         Box UV projection and previews
  parts/                    Part JSON files
  roles/                    Class recipe JSON files
  textures/                 Shared textures and generators (make_textures.py, make_decals.py)
godot/
  addons/shipkit/           Godot add-on
  examples/                 Turret aiming and light examples
  benchmark/                Benchmark template with default backdrop/
  prototype/                Game prototype template
    battle/                 Fleet composition and placement
    flight/                 Flight effects and audio
    ui/                     Menus, instruments, results and shared labels
backdrop/                   3D sky, body placement, surfaces, shaders and test scripts
pixelplanets/               2D shaders, editor, ship rendering and battle examples
design_system/              Shape, paint and weapon standards and tokens by faction
tests/                      Python unit tests and Godot project checks
docs/                       User and developer documentation
```

The output folder that the command creates is not in the repository.`.gitignore`).

| Directory layout | Create command | Description |
|---|---|---|
| `out/game`, `out/hi` | `build` | Spaceship GLB, `spec.json`, `fleet.json`, `textures/` |
| `out/studio/seed-*/` | Studio Or `build --seed N` | The working folder of the selected number. Use the same seed again to create a new folder. |
| `out/pixel/` | Pixel Creation | Example output position of sheets and scenes, section cache and task log for free rotation |
| `bench/` | `bench` | Benchmark Godot Project with Spaceships |
| `proto/` | `proto` | Game prototype Godot project (with spaceship) |

## Required tools

- 3D We used Python 3.13 and `bpy` 5.3.1 to create and retest GLB. Do not load Blender when installing existing groups with `bench --pack` or `proto --pack`.
- Godot Add-ons and examples were initially verified in 4.6.3, and recent 3D backgrounds and 2D transformations were confirmed in 4.7.2 in PC. See [Add-ons](07_godot.en.md) for code linking LOD and far mesh in the game.
- Studio requires Tk, ship seats with NumPy and Pillow, and new slice stacks with Node.js 20 or higher and ply2d 0.1.1. Check the [Preparation and installation by function](10_dev_guide.en.md#environment) first.

## Two output profiles

Spaceships are the same. It is located in `shipkit/profiles.py`.

| Edition | Trim Corners | Textures | Uses |
|---|---|---|---|
| `game` | Only the large corners of the hull are straight once | 1024 px | Not game. |
| `hi` | Round all edges sharper than 30 degrees in two steps | 2048 px | Close-up painting. |

Both profiles use LOD ratios `[.5, .25, .12]` (50%, 25% and 12% of the LOD0 triangles). The far mesh takes over at the distance where the ship is 48 px long on screen.

### The trial `ultra` profile

For looking at a few ships very closely on a PC. It is still a trial, so `--profile both` leaves it out and you choose it yourself.

```
python shipkit.py build --profile ultra --only fighter_01,battleship_01 --roles fighter,battleship --out out
```

- **The ship is the same.** The same seed gives the hull, parts, sockets, turrets, collision mesh and far-mesh distance of `hi`. Two close-up levels go in front of the `hi` ship.
- **What every class gets:** machinery in the recesses, turret armour, nozzles, barrels and lamps three to four times rounder, a glass canopy and cockpit on fighters, and 4096 px textures.
- **What depends on the class:** there is one name, and the class decides by itself. There is nothing more to choose.

| Class | Hull | LOD0 triangles (with turrets) | GLB |
|---|---|---|---|
| Fighter, corvette, frigate, destroyer, transport, cruiser, miner | A smooth hull with a few hatches, vents, service boxes and attitude thrusters | 22k to 78k | 2.6 to 10.3 MB |
| Carrier, freighter, battleship | Armour plates with real gaps all over the hull | 58k to 245k | 6.7 to 24.9 MB |

- **How it was measured:** 30 ships, one per class and faction. The textures lie outside the GLBs and are not counted. With four batches running at once a ship took 10 to 75 seconds. Frame rates on a real graphics card have not been measured yet.
- **First run:** the 4096 px textures are drawn once into `shipkit/textures/4096/` (about 80 seconds). They are drawn again by themselves when the texture generator (`make_textures.py`) changes. That folder stays out of the repository.
- **Studio:** the blueprint (`.spec.json`) of an `ultra` ship opens at high quality (`hi`). Use the command above to build it as `ultra` again.
