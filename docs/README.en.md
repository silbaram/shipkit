# Shipkit user and developer guides

[한국어](README.md) · **English**

Updated 2026-12-24 · [Shipkit](../README.en.md) · [Studio screen guide](12_studio_screen_guide.en.md) · [Development setup](10_dev_guide.en.md#environment) · [Development plan](../plans/development_plan.en.md) · [Verification by phase](../plans/README.en.md#completed-phases)

Start with [installation and your first ship](guide/README.en.md). Once Studio is running, use the [illustrated screen guide](12_studio_screen_guide.en.md) to find the controls.

## Find a guide by task

| Task | Steps |
|---|---|
| Build your first ship | [Install](guide/README.en.md#setup) → [Generate, save and restore](guide/README.en.md#quick-start) → [Compare four seeds](guide/README.en.md#preview-four-seeds) |
| Find a Studio control | [Screens](12_studio_screen_guide.en.md) → [Which Save button to use](12_studio_screen_guide.en.md#which-save-button-to-use) → [Apply to game](12_studio_screen_guide.en.md#apply-to-a-game) |
| Distribute a game | [Licenses and credits](13_licenses.en.md) → [Example ship credit](13_licenses.en.md#example-ship-credit) |
| Build and verify a fleet | [CLI examples](guide/cli.en.md#commands) → [Update a build](guide/cli.en.md#update-an-existing-bundle) → [Output files](guide/cli.en.md#output-files) |
| Compare factions and ship classes | [Three faction silhouettes](guide/ships.en.md#the-three-factions) → [Paint and markings](guide/appearance.en.md) → [Meshes by distance](guide/appearance.en.md#lod) |
| See what the seed changes | [Class differences](04_roles.en.md#base-model-variation-by-seed) → [Recipes](03_parts_and_recipes.en.md) → [Faction comparison](../plans/archive/29_fleet_review.en.md#before-and-after-by-ship-class) |
| Use a ship in both 3D and 2D | [Conversion walkthrough](11_studio_and_pixels.en.md#build-a-ship-and-convert-it-to-sprites-and-slices) → [Sheet and slice formats](06_output_format.en.md#2d-ship-sprite-sheets) → [2D checks](09_quality.en.md#studio-and-2d-checks) |
| Place planets and moons in 2D | [Example star system](11_studio_and_pixels.en.md#create-2d-planets-and-star-systems) → [Editor and CLI](../pixelplanets/README.en.md#edit-a-2d-star-system) |
| Build a 2D Godot game | [Arrange a scene](12_studio_screen_guide.en.md#2d-scene) → [Run a demo](12_studio_screen_guide.en.md#create-a-sample-game) → [Update an existing connection](12_studio_screen_guide.en.md#update-a-placed-scene) |
| Use 3D ships in Godot | [Install the add-on](guide/godot.en.md#import-into-godot) → [Weapon sockets and turrets](guide/weapons.en.md) → [Aiming example](guide/godot.en.md#aim-a-turret) |
| Try fleet battles and flight | [Fleet command](guide/prototype.en.md) → [Flight controls](guide/prototype.en.md#test-flight) → [Measure performance](guide/benchmark.en.md) |
| Adjust planet size and distance in 3D | [Change a planet or system](guide/space.en.md) → [Distance and parallax](08_godot_projects.en.md#distance-and-parallax-in-3d-star-systems) → [Shaders](../backdrop/README.en.md) → [Compare the same view](../plans/archive/30_planet_depth.en.md#compare-flight-screens) |
| Reopen work or move it to another PC | [Files to keep](11_studio_and_pixels.en.md#reopen-or-move-a-project) → [Studio settings](06_output_format.en.md#studio-settings-files) |
| Add parts and ship classes | [Recipes and dimensions](guide/customize.en.md) → [Balance checks](guide/customize.en.md#balance-checks) → [Code structure](10_dev_guide.en.md#code-structure) |

## Reference

| Document | Topics |
|---|---|
| [01 Overview](01_overview.en.md) | Project layout, generation steps and output profiles |
| [02 Build pipeline](02_build_pipeline.en.md) | Seeds, output folders, blueprint assembly, balance checks and GLB generation |
| [03 Parts and recipes](03_parts_and_recipes.en.md) | JSON rules, attachment points, dimension ranges and part swaps |
| [04 Ship classes](04_roles.en.md) | Sizes and equipment for ten classes, three factions and hull variants |
| [05 Ship features](05_ship_features.en.md) | Engines, weapons, turrets, firing arcs, paint, markings, LOD and collision |
| [06 Output formats](06_output_format.en.md) | 3D GLB and `fleet.json`, 2D `ships.json`, celestial bodies, star systems, Studio settings and blueprints |
| [07 Godot add-on and examples](07_godot.en.md) | GLB import, socket orientation, turret aiming and navigation lights |
| [08 Godot projects](08_godot_projects.en.md) | Benchmark and prototype setup, fleet command, flight, observation mode, 3D parallax and lighting |
| [09 Quality checks](09_quality.en.md) | Recipes, GLB verification, sheets, slices, 3D planets, fleet battles and performance |
| [10 Developer guide](10_dev_guide.en.md) | Dependencies by feature, code layout, tests and documentation maintenance |
| [11 Pixel assets in Studio](11_studio_and_pixels.en.md) | GLB to 2D conversion, planets and star systems, reopening work and troubleshooting |
| [12 Studio screen guide](12_studio_screen_guide.en.md) | Five tabs, recent projects, inputs and results, 2D scene layout, Godot integration and recovery |
| [13 Game distribution and licenses](13_licenses.en.md) | Exported notices, sample ship credits and third-party components |
| [14 Release notes](14_release.en.md) | Check the ZIP, install or update Shipkit, review requirements and known limitations |

## Suggested reading for developers

1. Start with [01 Overview](01_overview.en.md) for the big picture.
2. To customize ships, see [03 Parts and recipes](03_parts_and_recipes.en.md) and [04 Ship classes](04_roles.en.md).
3. To integrate ships into a game, see [06 Output formats](06_output_format.en.md) and [07 Godot add-on and examples](07_godot.en.md).
4. Before editing the code, read [10 Developer guide](10_dev_guide.en.md).

---

Translations use [Helsinki-NLP OPUS-MT](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-ko-en) for [both directions](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-ko). Studio screenshots show the Korean interface.
