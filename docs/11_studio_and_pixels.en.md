# 11 Creating pixel assets in Studio

[한국어](11_studio_and_pixels.md) · **English**

[Documentation](README.en.md) · [Requirements by feature](10_dev_guide.en.md#environment) · [Studio screen guide](12_studio_screen_guide.en.md) · [Pixel asset guide](../pixelplanets/README.en.md#work-in-studio) · [Output formats](06_output_format.en.md)

To use a ship in both 3D and 2D, start by checking the selected GLB in Studio. Conversion reads the geometry and sockets from that file, so you can reuse the ship you built. You can also build planets and systems independently.

## Inspect results in Studio

- **Convert to 2D** on a 3D result uses the selected ship. Returning to the **2D Convert** tab also preserves any external GLB you chose.
- Select **Planets → Live backdrop → Build backdrop → Preview ↗** to see the planet in motion. See [controls and placement](../pixelplanets/README.en.md#preview-a-planet-in-godot). The [preview job](../shipkit/studio_game.py) runs the [game files](../shipkit/pixels/delivery.py) with a [preview screen](../pixelplanets/tools/godot/preview_planet.gd) in a temporary project.
- If you edit the inputs for a celestial body or sheet, Studio flags the difference from the last result. After a cancellation or failure, choose **Select previous** to reuse the last successful output. Reopening a result in **Recent** (`Ctrl+O`) restores its inputs too.

## Move assets from Studio into a game

| Task | Steps | What to check |
|---|---|---|
| Start with one planet | In **Planets**, create a live backdrop with `Terran Wet`, seed 1234, diameter 256 px and period 120 s. Select **Apply to game… → New example → Run**. | Reopen the [new project’s](../pixelplanets/README.en.md#run-a-standalone-example) `project.godot` in Godot 4 and press F5. |
| Place a ship in front of a planet | Click **Add to scene** for both results. Press `Ctrl+5`, select the ship and click **Forward**, then **Save → Preview ↗**. | Compare the same layout [in the editor](images/studio_layout.png) and [in Godot](images/studio_game.png). |
| Connect to the combat example | Under **Link existing game**, choose the example’s `project.godot` and click **First connection**. In Godot, place the generated `main.tscn` under `Battle` after `Planet` and save. | Try (180, 140). The default planet rotates once every 90 seconds and the new planet every 120 seconds. In the `compare` example, press Tab to switch ships. |
| Replace an asset in place | Rebuild with seed 1235, click **Replace existing connection → Apply changes** and reopen the game. | [Undo last update](../pixelplanets/README.en.md#connect-to-a-game-and-roll-back-changes) restores 1234. Position and user files stay intact. |

[Saving a scene](../shipkit/studio_scene.py) keeps references to assets, so keep the source folders too. [Applying to a game](../shipkit/studio_publish.py) copies the runtime files. Only the new demo’s `preview.tscn` includes automatic framing and ship lighting. In an existing game, ships use light mask 2 and starlight in a composite system uses mask 4. If the game lacks a directional light, add a `DirectionalLight2D` in Godot and set `range_item_cull_mask` to 2.

## Choose an output format

| Goal | Command | Game assets |
|---|---|---|
| 3D ship with moving turrets | `build` | GLB, shared textures and a `fleet.json` manifest |
| Top-down 2D ship | `pixel ships` | Top-view sheet and scene with 16 directions by default |
| 2D ship with visible sides | `pixel ships --projection oblique` | Oblique sheet and scene with 32 directions by default |
| Isometric tiles | `pixel ships --projection isometric` | 35.264° elevation, 45° azimuth, 32 directions |
| 2:1 pixel tiles | `pixel ships --projection dimetric` | 30° elevation, 45° azimuth, 32 directions |
| Ship that rotates continuously between headings | `pixel stack-pack` | Scene rendered from stacked cross sections, plus color and surface atlases |
| Rotating 2D body | `pixel bundle` or `pixel backdrop` | Scene playing per-size sheets or a live shader scene |
| Orbiting 2D planets and moons | `pixel system` | Per-body folders and `system.tscn` |
| 3D celestial bodies with distance and parallax in flight | [`proto` or `bench`](08_godot_projects.en.md#distance-and-parallax-in-3d-star-systems) | Generated project’s `backdrop/` folder |

Sheets and slices capture the turret pose at conversion time. Place weapon effects using the [game sockets](06_output_format.en.md#2d-ship-sprite-sheets). Use `pixel stack` to preview and cache the ship. Use `pixel stack-pack` to export it to another game.

## Build a ship and convert it to sprites and slices

Open PowerShell at the repository root. After [setting up the tools](10_dev_guide.en.md#environment), run the examples in order in the same window. `$work` points to a new working folder for each run.

```powershell
$py = '.\bpyenv\Scripts\python.exe'
$work = "out/example-$(Get-Date -Format yyyyMMdd-HHmmss)"
& $py shipkit.py build --profile game --roles fighter --seed 1 --out "$work/model"
& $py shipkit.py verify "$work/model/game"

$glb = "$work/model/game/fighter_02.glb"
& $py shipkit.py pixel ships $glb --projection oblique --mpp 0.3 --out "$work/oblique"
$sheet = "$work/oblique/fighter_02.json"
& $py shipkit.py pixel stack-pack $glb --sheet $sheet --quality standard --mpp 0.3 --cache "$work/cache" --out "$work/stack"
```

With the default faction assignment, seed 1 gives you the Corsair fighter `fighter_02`. Compare the [blueprint](06_output_format.en.md#배specjson) with the GLB. For an existing model, make sure `$glb` and `$sheet` refer to the same ship. Keep the relative path to `textures/` for shared textures.

- `--mpp 0.3` means 0.3 m per screen pixel. Smaller values make the ship appear larger. `--quality` sets the voxel resolution and color count. See [four quality levels and rotation controls](../pixelplanets/README.en.md#free-rotation-and-game-sheets).
- For a single ship, `--sheet` checks the source and sockets against the sheet. The game output directory must be empty. Keep it and the cache outside each other’s directory trees. Copy `stack/` to the game.
- In the window opened below, press **Space** to compare the sheet and slices. Toggle sockets with **S**, lighting with **L** and automatic rotation with **R**. In this example, 9° maps to the 11.25° frame on the 32-direction oblique sheet.

```powershell
& $py shipkit.py pixel stack $glb --out "$work/cache" --sheet $sheet --quality standard --mpp 0.3 --angle 9 --view
```

## Create 2D planets and star systems

This example adds Earth and the Moon from existing specifications. It runs independently of the ship example.

```powershell
$py = '.\bpyenv\Scripts\python.exe'
$src = 'pixelplanets/examples/system'
$system = "out/system-$(Get-Date -Format yyyyMMdd-HHmmss)"
& $py shipkit.py pixel catalog
& $py shipkit.py pixel validate "$src/earth.json"
& $py shipkit.py pixel system new $system "$src/sun.json" sun
& $py shipkit.py pixel system add $system "$src/earth.json" earth --orbit 200 --period 10
& $py shipkit.py pixel system add $system "$src/moon.json" moon --around earth --orbit 45 --period 2.5
& $py shipkit.py pixel system show $system
```

Choose a `Star` or `Black Hole` as the center. Use `show` to check that Earth orbits the Sun at 200 px every 10 seconds and the Moon orbits Earth at 45 px every 2.5 seconds. Omitting `--around` when adding a body makes the central body its parent. [Orbit validation](../shipkit/pixels/orbits.py) rejects duplicate names, missing parents and cycles. Move or delete moons before removing their parent planet.

Generate 3D backdrops separately. Set the [3D ship seed](02_build_pipeline.en.md#commands-and-output-paths), `seed` in a 2D body specification, `--system-seed` for the 3D layout and `--body-seed` for surfaces independently.

## Reopen or move a project

| Asset | How to keep editing |
|---|---|
| 3D ship | A `.shipkit.json` file restores the input settings. To move a finished Studio result, keep the entire `seed-번호/` folder, including `build.log`, the profile folder and textures. Open `fleet.json`. |
| Ship sheet | Open the JSON or scene with the same name as the sheet. Playback works without the GLB. To change direction count or make slices, click **Relink source GLB** and locate the moved file. |
| Celestial sheet or live backdrop | Keep the `source.spec.json` saved by Studio. For CLI builds, keep the specification file used in the command to edit colors and layers later. |
| 2D star system | Move the editable `system.json` with the body subfolders. A [game export](../pixelplanets/README.en.md#recent-work-and-game-bundles) omits some editing files. |

**Save settings** records the current inputs. **Export game pack** uses the last result you opened or built successfully. If you move a folder, use **Recent → Locate moved result** to set its new path. [Recent work](../shipkit/studio_results.py) stores up to 40 paths in `out/studio/recent.json`. Keep the actual files separately.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Failed or canceled job | Check `build.log` for generation, `render.log` for camera angle renders and `pixel.log` for [pixel jobs](../shipkit/pixels/jobs.py). For rotation and slices, look in `out/pixel/stack_logs/`. Logs are cleaned up after successful completion. |
| Ships with the same name cannot be compared | [Source matching](../shipkit/pixels/stack_source.py) checks the contents of the GLB and its external images. **Tab** in the [battle demo](../pixelplanets/examples/battle/battle.gd) also checks scene names and scale. |
| Changing the scale takes a long time | [Cache validation](../shipkit/pixels/stack.py) compares the source, faction, quality and actual voxel resolution. Generating new slices requires Node.js and ply2d. |
| Parts disappear while rotating | Check [bounds calculation](../shipkit/pixels/stack_geometry.py), [game scene export](../shipkit/pixels/stack_pack.py) and [Godot rendering](../pixelplanets/tools/ships/stack_sprite.gd), in order. Use the [rotation and bounds check](../pixelplanets/tools/tests/README.en.md) to compare against the source. |
