# Pixel asset tests

[한국어](README.md) · **English**

Run these commands from the repository root. Set `$py` to the Python executable and `$env:GODOT` to the Godot 4 executable. See [Setup](../../README.en.md#setup). Tests that need a display use the actual renderer. On Linux without a display, prefix the command with `xvfb-run -a`.

## Studio and CLI integration tests

Tk requires an open environment and bpy, Godot 4, NumPy, and Pillow. [Integrated Inspection](../../../tests/check_studio_workflow.py) runs Studio in a separate working folder. Each scan leaves a file in `out/Studio 검증 …/` and displays the full path in the first line.

```powershell
& $py -m unittest discover -s tests
& $py tests/check_studio_workflow.py
```

1. Compare the top view of the 0 and 1 fighters and replace them left and right. Saves the settings for seed 0 and reopens Studio to check if the generated GLB matches.
2. Create a live backdrop that stops GLB's top view 16 direction, 32 direction sheet, star system of stars and planets, and 64 px and 4 frame sheet of the celestial body 12 type, and rotation. CLI Contrast the output with the file list and content. Excludes the input copy and log of Studio.
3. Restore four kinds of 2D results from a recent task without additional renders. In a new project that contains only the exported spacecraft and the star system, [Godot Check](studio_check.gd) checks the 90° direction of the spacecraft and the position of the planet moon. `STUDIO OK 122 positions` and the maximum error are displayed.
4. [Real-time planetary preview checking](preview_planet_check.gd) with real graphics. 120 Super·Stop· 120 Plays a second period. Contrast the rotation value and screen change after 30 second, and check the actual size, screen fit, time stop, and rewind. Leave `preview_120.png`, `preview_0.png`, and `preview_-120.png` in the working folder.
5. Create each new project with the same three results. The `example_*.png` and Preview PNG must match when the Studio is closed and re-rendered.

### Studio scenes and game updates

The check below requires an Studio verification folder created earlier and a combat example of the `compare` mode. Copy the example to a temporary folder. The old game does not change.

```powershell
$work = (Get-ChildItem out -Directory -Filter 'Studio 검증 *' | Sort-Object CreationTime -Descending | Select-Object -First 1).FullName
& $py tests/check_studio_scene.py $work out/battle_compare
```

[Scene Integration Inspection](../../../tests/check_studio_scene.py) uses [Godot Check](scene_check.gd) to check real-time 2 planets, star system, celestial body sheet, slice stack, and top view sheet. After placing the scene only once for the first time in the combat example copy, it will be re-run every time you recover to 1234 → 1235 → the same result → 1234. [Tab Comparison](stack_game_check.gd) briefly fixes the clock on additional planets when contrasting screens. Leave the capture in `게임 장면 …/` under the verification folder.

[Scene Unit Inspection](../../../tests/test_studio_scene.py) checks for failure to save settings without Godot, moving source, undoing preparation, external changes, writing failures during application, and recovery of the previous version.

Automated checking of button and file selection. [Real first use observation](../../../plans/24_studio_ux.en.md#first-use-observation-sheet) records the performance of the first person.

## Specification and conversion checks

```powershell
& $py -m unittest discover -s tests -p test_pixels.py
& $py shipkit.py pixel ships out/game --out out/pixel/fleet
& $py tests/check_pixel_pack.py out/game out/pixel/fleet
```

[Check spec](../../../tests/test_pixels.py) can run without installing a separate Godot. [Spaceship Inspection](../../../tests/check_pixel_pack.py) recalculates the model center and socket in GLB and verifies the size of the sheet, the truncated, blank, alpha of the normal map, and the emission range.

### Oblique coordinates and free rotation

Use the default 30 ships bundle and the top view sheet created above. Run the last command after [ply2d Installation](../../README.en.md#free-rotation-and-game-sheets). Specify a new scan folder.

```powershell
& $py shipkit.py pixel ships out/game --projection oblique --out out/pixel/oblique
& $py tests/check_pixel_pack.py out/game out/pixel/oblique
& $py tests/check_ship_views.py out/game out/pixel/fleet out/pixel/oblique out/ship_views --studio
```

The last check saves the original model and texture hash, center, socket, and orientation display angle to `samples.json`. Cache the cross-section of the representative 5 and shoot rotations and game sheet transitions. `profile.log` Each line has a method, scenario, rotation, time to the first screen (ms), frame interval median and 95 The percentile (s), draw calls median, and texture memory increments (bytes) are recorded.

[Studio Repeat Check](../../../tests/check_stack_stability.py) creates a top view·oblique sheet in the temporary folder and executes [Preview for inspection](stack_cycle_check.gd) through the actual working process. Make sure that the rotation angle continues with each 1°, and the timer, image, and finished work objects accumulate after the end of the task. Uses three alternate scales and saves a bundle of games every five times from the first session. The command below closes the preview automatically, so you don't have to operate it yourself.

```powershell
& $py tests/check_stack_stability.py out/game/fighter_02.glb --cycles 30
```

Make [Battle Example](../../examples/battle/make.sh) four-wire and take it from Godot once, then run `ships_check.gd` and `ship_light_check.gd`. Light inspection requires a renderer that can draw a screen.

```powershell
& $env:GODOT --headless --path $game -s (Resolve-Path pixelplanets/tools/tests/ships_check.gd)
& $env:GODOT --path $game --rendering-method gl_compatibility -s (Resolve-Path pixelplanets/tools/tests/ship_light_check.gd)
```

### Slice lighting and combat comparisons

`--studio` contrasts the slice stack files stored by Studio and CLI on paths with Hangul and spaces, and ensures that the oblique sheet and the display space are maintained before export. The command below examines the light direction and emission separately, and compares the socket position of the four-wire 32 direction with the slice stack created in the same GLB. The last check will double-tap **Tab** at the same point to see if the hull returns to the original pixel.

```powershell
& $env:GODOT --path pixelplanets --rendering-method gl_compatibility -s res://tools/tests/stack_light_check.gd
$game = 'out/battle_compare_30'
& $py pixelplanets/examples/battle/make.py out/game $game compare
& $env:GODOT --headless --path $game --import
& $env:GODOT --path $game --rendering-method gl_compatibility -s (Resolve-Path pixelplanets/tools/tests/stack_game_check.gd) -- (Resolve-Path out/ship_views)
& $env:GODOT --path $game --rendering-method gl_compatibility -s (Resolve-Path pixelplanets/tools/tests/stack_regions_check.gd)
& $env:GODOT --path $game --rendering-method gl_compatibility --disable-vsync -s (Resolve-Path pixelplanets/tools/tests/stack_fleet_check.gd)
```

The last two tests are run with a new exported default 30 ships bundle. `stack_regions_check.gd` moves with 1 · 2 · 4 to stop each ship from 27 angles 0.25· Draw with 0.5 · 0.83 · 1.2 · 1.73 · 2.49 spacecraft. When moving, add 0.31° to the angle and move the center between pixels. All of the 7,290 sheets must match the color and transparency of the split mesh with the original layered squares, and blank screens are treated as failures. The `stack_fleet_check.gd` rotates all three factions of the fighter aircraft up to 225~315° with an interval of 1° and checks the emission for each engine on the 1, 2 and 4 spacecraft. Scans the target color, semi-transparent, hidden, and pixel after recovery, and records the number of shared meshes, draw calls, and frame spacing of 50 and 100. Please see [Phase 28 Measurement Results](../../../plans/archive/28_refinement.en.md#fleet-performance).

`stack_regions_check.gd` opens the same textured scene together to see the number of apexes and scale changes in the scene. If the same replica in the settings continues to share the mesh and releases the last instance of another scale, the mesh must also be released.

The rotational stability of the preview is confirmed by the standard quality 0.3m/px fighter. The below checks to make sure that 0° and 360° match, and records the difference in opacity total for each 1°. Then shrink to the actual window, turn off the directional light from the dark background, and check the brightness of the nozzle. `RESOLVED` In the result, the three fighter totals are one stop 3 multiplier 2,184, three moving 8 multiplier 5,824, and the dark nozzles must be both 0.

```powershell
foreach ($name in 'fighter_01', 'fighter_02', 'fighter_03') {
    $cache = "out/ship_views/turn_$name-$([guid]::NewGuid())"
    & $py shipkit.py pixel stack "out/game/$name.glb" --out $cache --mpp 0.3
    if ($LASTEXITCODE) { throw "Failed to build $name" }
    $manifest = Get-ChildItem -LiteralPath $cache -Recurse -Filter stack.json | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    & $env:GODOT --path pixelplanets --rendering-method gl_compatibility --disable-vsync -s res://tools/tests/stack_turn_check.gd -- $manifest.FullName 0 $name
    if ($LASTEXITCODE) { throw "Failed to rotate $name" }
}
```

## Editor and frames

Use a new output folder. `editor_check.gd` checks switching between all 12 body types, changing and restoring colors, saving PNGs, GIFs and sprite sheets, canceling exports and setting the asteroid’s starting angle. It also checks that the editor preserves two existing credit files and reuses the new numbered notice on subsequent saves. Use the command below to validate the saved settings for each type in `editor-check.json`. `test_sheet.gd` generates a 32-cell sheet and 288 reference frames in the editor.

```powershell
$target = New-Item -ItemType Directory out/pixel/test -Force
$earth = (Resolve-Path pixelplanets/examples/system/earth.json).Path
& $env:GODOT --headless --path pixelplanets --import
& $env:GODOT --path pixelplanets -s res://tools/tests/editor_check.gd -- $target.FullName $earth
& $py shipkit.py pixel validate "$target/planet.spec.json"
foreach ($action in 'apply', 'cancel', 'close') {
    $folder = New-Item -ItemType Directory -Path (Join-Path $target.FullName "$action-$([guid]::NewGuid())")
    & $env:GODOT --path pixelplanets -s res://tools/tests/editor_check.gd -- $folder.FullName $earth --studio $action
    if ($LASTEXITCODE) { throw "Studio editor check failed ($action)" }
    if ($action -eq 'apply') { & $py shipkit.py pixel validate "$($folder.FullName)/studio-apply.json" }
}
@'
import json, sys, shipkit
from pathlib import Path
from pixels import spec

items = json.loads(Path(sys.argv[1]).read_text('utf8'))
assert {s['type'] for s in items} == set(spec.CATALOG)
for item in items:
    spec.check(item)
'@ | & $py - "$target/editor-check.json"
$ref = New-Item -ItemType Directory out/pixel/reference -Force
& $env:GODOT --path pixelplanets -s res://tools/tests/test_sheet.gd -- $ref.FullName $earth
& $py pixelplanets/tools/tests/match.py $ref.FullName
```

In the same environment, the matching number of the Earth-like examples increases in order 0, 9, and 18. The argument for `lit_test.gd` is at the beginning of the script. Compare 48 frames with light source moving by dividing the same sheet into normal map and Mass.

## Run in a new game

Set the root of the game created with [Battle Example](../../examples/battle/make.sh) to `$game`. In it, we put the `pixel system` star system in `systems/sol`, the Earth-like planet cluster in `planets/earth` and `planets/ringed`, and execute `--headless --import` first. Use the same name as the original example. External inspection scripts can be passed to an absolute path.

```powershell
& $env:GODOT --path $game --headless --import
& $env:GODOT --path $game --headless -s (Resolve-Path pixelplanets/tools/tests/ships_check.gd).Path
& $env:GODOT --path $game --fixed-fps 60 -s (Resolve-Path pixelplanets/tools/tests/bundle_check.gd).Path
```

- `ships_check.gd` opens all the scenes in `fleet/ships.json` and checks the rotation of the columns and socket coordinates in each direction.
- `bundle_check.gd` checks sheet playback and resolution by magnification. If you change the diameter from 60 to 75 while using the same sheet, the screen size will automatically be followed by a selection, and each will be checked while off.
- `system_check.gd` stores the star system orbital motion, `battle_check.gd` stores the live backdrop and spaceship flight 60. Both tests are written in the same `frames/`, so keep the results separate.
