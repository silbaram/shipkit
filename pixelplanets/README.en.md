# Create pixel assets with Shipkit

[한국어](README.md) · **English**

Create 2D planets, star systems and top-down ships inside Shipkit. PixelPlanets is included. You can still [build 3D ships](../docs/guide/README.en.md#quick-start) and use the default backdrops in `proto` and `bench`.

## Setup

- On Windows, run these commands in PowerShell from the repository root. Rendering requires **Godot 4 and graphics hardware**. Studio looks for Godot using the `GODOT` environment variable, PATH, `godot4`, `godot` and local `out/tools/godot/Godot_v4*.exe` files. On Linux without a display, use `xvfb-run`. Use `--headless` for resource imports and scene loading checks.
- Normal maps and ship conversion require NumPy and Pillow. The planet editor, standard sheets, specification checks and live backdrop scene generation work without either package. You can convert an existing GLB without Blender.
- Tested with Python 3.13, Godot 4.7.2 using OpenGL Compatibility, NumPy 2.5.5 and Pillow 13.

```powershell
$py = ".\bpyenv\Scripts\python.exe"
# Set the executable path if Godot is missing from PATH.
$env:GODOT = "C:\Tools\Godot\Godot_v4.7.2-stable_win64.exe"
& $py -m pip install numpy Pillow
& $py shipkit.py studio
```

## Work in Studio

On the [Studio screen guide](../docs/12_studio_screen_guide.en.md), you can see the button position and [How to select previous results after input change](../docs/12_studio_screen_guide.en.md#disabled-buttons-after-an-edit) by tab in real-time.

Studio **3D model**(`Ctrl+1`),**2D conversion**(`Ctrl+2`),**Celestial bodies**(from the top)`Ctrl+3`),**2D star system**(`Ctrl+4`), Select **2D scene** (`Ctrl+5`). Shortcuts work even when the window is small. When you're done, you can switch the screen. The Blender or Godot will not run on conversion alone. In the same window, keep input, selected spaceship, fixed spaceship and on-screen results.

**Recent work**opens with `Ctrl+O`. Pick up and down and open with `Enter` or close with `Esc`. If you change the input, you'll see the last result and change notice on the right.**Rebuild**Or update to**Reconvert**. Press **Use previous result** to view or export existing results while retaining input. Changing the input again will clear the selection.

### Create a celestial body

1. Press the **Celestial bodies**. You can also use it before you build a spaceship.
2. Select a type and seed, press the color box in **Colors and layers**, or enter an `#rrggbb` value. Select the layer to display and press **Apply**. If you change the type, it starts with a new kind of default color and layer.
3. In **Sprite sheets**, specify size, frame count, line count and FPS and press **Create a group**. For example, if you type `32, 64` on the ring planet `Gas giant 2`, one column will create two sheets, 96 px and 192 px. Stars, galaxies, and black holes cannot make a normal map.
4. Under Preview, select a size and press **Play**·**Pause**or**Previous**·**Next**. You can also click on the image to use the space bar and the left and right arrow keys. Skip the blanks in the last line. The displayed FPS is the value of the completed result.
5. In **Live backdrop**, specify a diameter and rotation period and press **Create live backdrop**. The diameter is 16~4096 px, and the period is in seconds. If 0 is stopped and negative, reverse.

**Advanced editor**can adjust the rotation axis, dithering and light source position. If you specify multiple sizes, edit the largest value.**Apply to Studio**will return the settings only. If you close the**Cancel**or window, the existing input is retained. PNG·If you export the sheet·GIF, you can view the image and `planet.spec.json` with**Open Editor File**. Press **Apply to Studio** to reflect the settings even after exporting.

**Save settings**and**Open settings**use the celestial body specification JSON, such as CLI. Saves the settings for the selected output method. When you switch the output mode during editing, you leave input on the other side. Select `source.spec.json` to restore the input of the groups created in Studio. When playing the finished sheet, select**Recent work → Open another result file** to `planet.json`.

### Preview a planet in Godot

Make **Celestial bodies → Live backdrop**to `Terran Wet`, seed 1234, diameter 256 px, period 120 seconds. Press**Preview ↗** on the right to view [Rotating Planets](../plans/samples/phase31_turn.png) in a separate Godot window. Godot If 4 is not found, select Executable. No need for a star game project or spaceship.

- Stop or resume rotation with **Space**. Results with a period of 0 are still static.
- **1**is the original pixel size, and**F** is the screen customization including rings and halo.
- **Esc**Return to Studio to close the window. You can use Studio's**_Other Organiser** while you're ready.

Previews are executed in a temporary project. If you like the results, press **Apply to game…**on the same screen. Use**Export game bundle** to get only files to place directly. This method creates a new folder each time and does not renew existing connections.

### Run a standalone example

1. On a planet, ship sheet or saved star system, choose **Apply to game… → Create new example**. For slices, start with **Export game slices → Use slices**.
2. Select the parent folder outside the existing game. Check the path and file list you want to create and press **Create a new example**. If `ShipkitGame` is present, a new name like `ShipkitGame-2` will be given.
3. Press the **Run**. Next, open `project.godot` in the location identified by **Open Project Folder** in Godot 4 and press F 5. The first scene is `preview.tscn`. If you move the entire project folder, it runs without the original GLB or Studio.

### Arrange assets in a 2D scene

- Click **Add to scene** on the result or **2D scene → Add asset**. For top or oblique views, select the ship’s JSON. For slices, select one ship from the game bundle’s `ships.json`. You can reopen these results under **Recent work**.
- In [Batch Screen](../plans/samples/phase31_layout.png), drag or type the center X·Y and press **Input Reflection**. The top-left corner (0, 0) is the top-right corner of the list. Switch between **Placement list**and**Properties** in a narrow window.
- Leave the same result multiple times with **Duplicate**and replace only one selected with**Replace**. A real-time planet can change its diameter/rotation period per configuration and revert to **Use original values**. The direction of the spacecraft is 0° on the right and increases clockwise. Replacement between sheet and slice stack is possible at the same source and scale.
- **Save**records the placement and origin location of JSON for editing. Keep the original folder too. If you have moved the folder, look for the same result with**Open → Relink**. Select **Replace**to use a different seed. Orbital motion is edited and saved in**2D star system**.
- [Real size, lighting and movement.](../plans/samples/phase31_game.png) is checked by **Preview ↗**. **Apply to game…** uses the current batch and does not automatically save JSON for editing.

### Connect to a game and roll back changes

1. Select **Apply to game… → Connect to existing game** and choose the game’s `project.godot`. Check the project name, path and file list, then click **Connect for the first time**.
2. Check `res://shipkit/<ID>/main.tscn` with **Copy Scene Path**. In Godot, place the scene as an instance under your desired parent and save it in order of location. The single asset is the center, and the edited scene is the upper left origin. **File reflected** After that, run the game and check the mark. The start scene and project settings are maintained.
3. Generate a new seed, choose the same project and click **Replace existing connection → Apply changes**. Studio skips writes when the result is unchanged. To keep the current scene and create another, choose **Add separately**.
4. Press **Revert previous application... → Confirm Revert**on the same connection to recover. It restores one previous version and retains what it is editing on Studio. If you are in conflict with a manually modified administrative file, check the path and use**Add separately**.

The connection record and recovery copy are located in Shipkit's `out/studio/connections/`. If you move the game or delete this history, you will not be able to renew the existing connection automatically. The project contains only newly created scenes and executable files.

### Convert a ship to 2D

1. Create one in **3D model**or open the ship in left**Recent Results**. If you are comparing two, the right ship is selected. Press **Swap sides** to use the left ship.
2. If you press **Convert to 2D**below the result, the ship is selected for conversion. The top**2D conversion**tab maintains the external GLB you specified earlier. GLB Check the file name, action, seed, and hull number. Spaceships without a hull number show the model name. If only seed input is changed, it will be displayed as**Unborn** and the selected spaceship will be converted as it is.
3. Press **Select external GLB**to write another file. External files are retained even when you switch screens. Press**Use selected ship** to return to the currently selected spaceship in Studio.
4. In **Game sheet**, select the top view (default 16 direction) or the diagonal (default 32 direction). Set the number of directions and length per pixel, then press **Convert ship**. The finished sheet is moved to **Export sheet bundle**. Keep the original GLB and referenced `textures/` together.

### Free rotation and game sheets

**Free rotation ↗**Or prepare Node.js 20 or later and [ply2d 0.1.1](https://github.com/danielwh2/ply2d) when you create the first cross section with**Export game slices**. Install the following command from the repository root: You don't need top view, four-wire production, saved sheet playback, or Node.js to run the game.

```powershell
npm.cmd install --prefix out/tools/ply2d --ignore-scripts --no-save ply2d@0.1.1
& $py shipkit.py pixel ships out/game/fighter_02.glb --projection oblique --out out/pixel/oblique
& $py shipkit.py pixel stack out/game/fighter_02.glb --view --angle 9 --quality high --mpp 0.3 --sheet out/pixel/oblique/fighter_02.json
& $py shipkit.py pixel stack-pack out/game/fighter_02.glb --quality high --mpp 0.3 --sheet out/pixel/oblique/fighter_02.json --out out/pixel/stack_fighter
```

Select GLB on the Studio's ship conversion screen, then specify **slice stack quality**and**m / px**. Turn to **Standard**first, and if the barrel or hull number is blurry when zooming in, switch to high quality or for exhibition. Quality determines how tightly the surface is stored. The actual size of the game is controlled by**m / px**.

| Studio | CLI `--quality` | Longest Axis | Maximum Color Count | Recommended Uses |
|---|---|---:|---:|---|
| Lightweight | `low` | 96~144 Boxels | 48 | Remote Fleet |
| Standard | `standard` | 144~256 Boxels | 96 | Normal play, default |
| High quality | `high` | 192~256 Boxels | 160 | Player spaceship and close-up screen |
| Exhibitions | `showcase` | 256 Boxels | 224 | Enjoy the view and enlargement |

| Free Rotation Manipulation | Actions |
|---|---|
| Drag, → **R** | Drag or move each 1°. Start or stop 24° auto-rotation per second with R. If you turn it yourself, the auto-rotation stops. |
| **1**, **2**, **4**, Wheel, **F** | The 1 is the size of the game before the camera zooms in. Zooms in to 2 and 4 and adjusts to the wheel. F matches the window at the current angle. |
| **Space** | Alternate the linked sheet and slice stack from the same angle. In 9°, the 11.25° column is displayed in the 32 direction. |
| **L**, **B**, **S** | Toggle left light, right light, color, dark background, light background, and socket display respectively. |
| **Home**, **Esc** | The Home restores its initial direction and magnification. When closed with Esc, the sheet in Studio shows the nearest column to the last angle. |

If you create a line with the top view with the same GLB, find and compare the two sheets in the most recent task. In CLI, you can specify `--sheet` twice. See also Slice stack. The selected scale is drawn based on the actual length, even if it differs from the sheet. The new sheet identifies the original with the file content and external textures. The previous sheet contrasts the relative position of the socket, so if you want to distinguish between models that only paint in the same batch, recreate the sheet.

To use continuous rotations in the game, select Original GLB from Studio, check **m / px**, and press **Export game slices**. A new subfolder will be created at the selected location. The direction of the seat does not apply. Copy the entire folder into the Godot project and place `.tscn`. [Battle Example](tools/ships/README.en.md#game-ready-slice-stacks) to **Tab** can be compared with oblique sheets.

If you change the direction of the top view and line in Studio, you will remember the two values separately during the operation. When you close the free spins, the sheet moves to the nearest column. Even if you change the quality or scale on the same ship or re-create the sheet, the exact angle is retained. If you pass or play the sheet directly, the angle of the displayed space will take precedence. The other spacecraft starts with the 0°.

Keep an external JPG · PNG in the same folder or under it as GLB. Reuse the cross-section of `out/pixel/stack_cache/` if the model, external texture, fraction, and scale are the same and the actual voxel resolution is the same. The size of the previous result does not change because the scale-by-files are stored separately. The cache is excluded from the game bundle and can be re-generated if deleted. [ply2d License](tools/ships/ply2d-LICENSE.txt)

Opening free rotation on Studio does not create a separate working folder in the sheet folder. If the free spins and game slice stack export is successful, the task log is cleared. Logs of failed or cancelled operations remain in `out/pixel/stack_logs/`. To apply rendering improvements to an existing game, resend the slice stack bundle to the new folder.

Studio checks the source and socket location even when exporting the currently connected sheet. When you export one from CLI, you can add `--sheet` to `stack-pack` as shown in the example above. The scale of the sheet and the export scale may be different. The old cache without integrity information is recreated once for the first time, so Node.js and ply2d are required.

### Compare the 3D top view with the 2D sheet

**2D conversion**compares the selected one. The comparison spacecraft fixed on the**3D model** remains intact.

| What to check | Studio Controls |
|---|---|
| Hull and paint | On the left is the 3D top view. Use an existing image, and render only once with **Creating a Top View** if not. The direction of the original top view file does not change. If the external GLB does not have a top view image, only the 2D sheet will be displayed. |
| Direction and rotation | **Previous**· Move one space to **Next**or press**Play**·**Stop**. If you click on the picture to the right, you can also use the left and right arrow keys. Direction 0 is on the right and increases clockwise. If only one direction is created, the Play button is disabled. |
| Pixel Size | View the full **Custom**or check the original pixel with**1×**. You can zoom in up to **16×**, and the images that are off the screen move by dragging. |
| Lighting and mounting positions | **Color**· Switch to **Normal**·**Emission**. When **Sockets** is turned on, the position of the weapon, engine, and light is color-coded. Place your mouse over the dot to see its name. |

Directional, magnification, and layer switching do not run Blender or Godot. When you change the GLB you want to convert, the **Previous Results** appears on the existing comparison screen. When you convert a new ship, the top view and the sheet change together. See also [Sheet and Socket Coordinate Rules](tools/ships/README.en.md).

### Recent work and game bundles

In the top **Recent work**, check the job type, name, seed, or source GLB and save path and open the result. Tasks that are not listed open with **Open another result file**. If you have moved an existing working folder, select the task from the list and specify the file for the new location with **Locate moved result**.

| Task | File Results to Select | Check when reopening |
|---|---|---|
| 3D model | `game/fleet.json` Or `hi/fleet.json` | Moves the entire `seed-번호/` folder with verification log `build.log` together. |
| 2D ship | JSON or scene in the name of the spacecraft | Check the orientation and layer even if the original GLB is not present. Writes a new source path to the same sheet with **Relink source GLB**. **Select external GLB** replaces the next conversion target. |
| celestial body seat | `planet.json` Or scene. | Plays sheet information and even PNG. To restore the original color and layer, keep the `source.spec.json` in the same folder. |
| Live backdrop | `planet.tscn` | Read about the type of scene, seed, diameter, and cycle. `source.spec.json` is required to restore the entire input. |
| 2D star system | `system.json` Or `system.tscn` | Keep the entire editing folder. Subfolders and original settings for each celestial body are also required. |

**Save settings**writes the current input to JSON.**Open result folder**displays the last result or created file in Explorer.**Export game bundle** copies the game's required scenes, sheets, scripts, shaders and licenses based on the final result. Does not include original GLB, Studio recording, logging, or editing celestial body specifications. 2D `system.json` for editing in the star system also remains only in the working folder. Sole seats without scenes can be played on Studio.

Specify a parent folder within the game project. If you have the same name, create a new folder in order of `-2` and `-3`. Open `.tscn` from the exported folder in Godot. 3D The spacecraft uses an existing **Export one ship**.

The path to a recently opened or finished task is recorded up to 40 in the local `out/studio/recent.json`. 3D Existing validation results for the default folder are also displayed in the list. Unsaved input disappears when Studio is closed.

### Cancel and retry

Studio saves the results of the ship transformation and the creation of the celestial body in a new folder under `out/pixel/` by default. You can change the parent folder with **Choose output folder**. The current step and elapsed time are displayed in the upper right corner of the task. If you enter three sizes, `천체 렌더 중 2/3` means that you are dealing with a second size.

- Press **_Other Organiser**to exit only the Godot associated with the task. Closing Studio terminates the running operation in the same way. The settings you want to keep in the detail editor are**Apply to Studio**and then**Save settings**.
- If you fail or cancel, **Details**checks for errors and history of execution. Modify the size, file, storage location, etc. and press**Retry** to start the same operation as the current input.
- **Open result folder** opens the last successful result. Records of failed or cancelled tasks and some files may remain in separate folders. Keep previous results and previews even if the editor is closed without saving.

Re-exporting from CLI with the same name renews the existing output. Separate input specifications and output metadata. In particular, if the input file of `editor` and the output folder of `planet.spec.json` are identical, it will stop before execution. Use different names when placing live scenes, sprite sheets, and spaceship scenes in one folder.

## Command line

Update the scene to `pixel bundle` when changing the size, frame layout, or FPS or normal map configuration of an existing bundle. `pixel render` updates only sheets that are compatible with existing scenes with the same name. If the name overlaps with the image used by other sheets, use a new name or a separate output folder.

```powershell
$examples = "pixelplanets/examples"
& $py shipkit.py pixel catalog
& $py shipkit.py pixel catalog "Islands"
& $py shipkit.py pixel ramp "#c8553d" 4
& $py shipkit.py pixel validate "$examples/system/earth.json"
& $py shipkit.py pixel editor "$examples/system/earth.json" --out out/pixel/editor
& $py shipkit.py pixel render "$examples/text-to-spec/02.json" out/pixel/islands.png
& $py shipkit.py pixel bundle "$examples/system/earth.json" out/pixel/earth
& $py shipkit.py pixel backdrop "$examples/battle/planet.json" out/pixel/live Planet --turn 90
& $py shipkit.py pixel ships out/game --out out/pixel/fleet --directions 16 --mpp 0.3
```

**Specifications** [How to move an article to a specification](text-to-spec.en.md), [List of colors and layers](../shipkit/pixels/planet_catalog.json), [Example 8 pcs](examples/text-to-spec/prompts.json) See also Natural language examples are guidelines for creating specifications. The command line is typed JSON. Earth-shaped wet/dry, island, atmospheric-free celestial body, two types of gas planets, ice and lava terrain, asteroids, black holes, galaxies and stars are supported.

**Seed** is the `seed` field in a 2D body spec. New sessions in the Studio planet tab and standalone editor use `"extended_seed": true`. Seeds 1–999 keep their existing terrain. Zero, negative values and values above 999 use the full seed. Try 21, 1021 and 2021 for three different landscapes. Repeating a seed with the same settings reproduces its terrain.

Older JSON and CLI inputs with `extended_seed` absent or set to `false` keep their original mapping. Terrain can then repeat every 1,000 seeds. Clouds use the full seed in both modes. Live scenes and sheet metadata record the chosen mode. Ship `--seed`, sky `--system-seed` and `--body-seed`, and 2D planet seeds are independent.

| Output | Use in Games |
|---|---|
| `render` | Write frame, column size, playback speed, and size-specific filenames to JSON with the same name as PNG. The size list is sorted in small order. |
| `bundle` | Copy the output folder to the Godot game and place `.tscn`. `Sprite2D` plays the sheet and changes it to match the camera magnification. |
| `backdrop` | Move scenes and `planet_live.gd`, `Planets/` together. The rotation period is in seconds. If `--turn` is specified, it takes precedence over the specification's `turn_seconds`. If both are omitted, 120 seconds and 0 stops. 3D The game command `--backdrop` uses [Separate Background Format](../backdrop/README.en.md). |
| `ships` | See also [Spaceship Conversion Options](tools/ships/README.en.md). Prints redrawn colors, normals, emission sheets and sockets JSON and Sprite2D scenes per direction. Turret is fixed. |
| `stack` | Create a single section and batch in the cache. Open a window with `--view` and specify the cache parent folder with `--out`. |
| `stack-pack` | GLB Create Godot scenes for continuous rotation in a file or folder. Specify a new folder for `--out` and a separate cache folder for `--cache`. |
| `system` | `system.json` is for editing and `system.tscn` is for execution. Place the moon with the planets around the stars or black holes. 3D Separate the background folder. |

## Edit a 2D star system

### Start in Studio

1. Press **2D star system**to**New**and set the center celestial body. Select either**Default Stars**or**Basic Black Hole**, or **Currently using Celestial Body**to get settings for the celestial body screen. Name it and select a dedicated folder with**Save new system**.
2. Select the center celestial body from the list and press **Add body**. [Earth Examples](examples/system/earth.json) is standard. Enter radius 200 px, period 10 seconds, then press **Save new body**.
3. Select Earth from the list and press **Add body**to enter [Month Example](examples/system/moon.json). Orbital motion Check if the target is Earth and save in radius 45 px, period 2.5 seconds. If you empty the diameter, use the body diameter of the smallest sheet. To change the appearance, press**Select Configuration File**or**Currently using Celestial Body** before saving.
4. Press **Orbital motion replay**to see the movement. Phase 0° is to the right, and the positive cycle is clockwise. If the period is 0, the relative position is fixed for the parent, and if negative, it is reversed.**Reset** rotates the time to 0 seconds. Previews are diagrams that show orbital and size relationships. The actual sheets and lights are checked by opening Godot to `system.tscn`.
5. Select the Earth and change the radius. The center of orbital motion of the moon is also moved. **Save changes**reuses an existing sheet if only its orbit has changed.**Cancel Change** returns the last value you saved.

On the next run, select the star system in **Recent work**or open the 2D star system folder with `system.json` in**Open folder**. Even if you edit with CLI, reopen the folder to read the changes. 3D The star system folder, a duplicate name with case only, cannot be used by the parent himself or his moon in orbit. Checks the gap in size, including rings and lights, so you can save even if there are overlap warnings.

**Delete** removes the selected celestial body's settings along with the sheet/scene. A celestial body with a moon must first move or remove the moon to another parent. The file itself is added.

When editing the same star system on both sides of Studio and CLI, finish saving from one side first. If changes you save on the other end of the rendering are found, abort the operation. **Open folder** Or, use `pixel system show` to check for the latest status and re-apply the changes.

### Build the same system with the CLI

In the new folder, run the following example: To look up an already created star system, specify that folder in `$d` and run only the last line.

```powershell
$d = "out/pixel/sol"
$s = "pixelplanets/examples/system"
& $py shipkit.py pixel system new $d "$s/sun.json" sun
& $py shipkit.py pixel system add $d "$s/earth.json" earth --orbit 200 --period 10
& $py shipkit.py pixel system add $d "$s/moon.json" moon --orbit 45 --around earth --period 2.5
& $py shipkit.py pixel system show $d
```

Running `add` with the same name changes the specification and orbital motion radius. If the parent, period, phase, and diameter are omitted, the previous value is retained. The radius and diameter are pixels, the period is seconds, and the phase is degrees. If the period is 0, stop and reverse if negative. With `system remove $d moon`, we can subtract the moon first and then remove the mother planet. The original and unrelated files remain.

If you have edited your `earth.spec.json` stored in the celestial body folder, you must reflect your modifications before overwriting it with other specifications or removing the celestial body. For example, you can reapply the specifications you save with `& $py shipkit.py pixel system add $d "$d/earth/earth.spec.json" earth --orbit 200`. When you change the size and normal map settings, it also cleans up old sheets that you no longer use.

See [Star system](examples/system/make.sh) and [2D Combat](tools/ships/README.en.md#game-ready-slice-stacks) for the full example, and [Log in](tools/tests/README.en.md) for regression tests. The shell example runs on the repository root.

## Credits

- [silbaram/pixelplanets 2f79024](https://github.com/silbaram/pixelplanets/tree/2f79024f9f441848da192aecc4d98db53777d408)'s production capability. The original project history is kept in that repository. Scenes, GUI, shaders, Godot scripts and examples are in this folder. The Python tools were split into [shipkit/pixels](../shipkit/pixels) and [CLI](../shipkit/commands/pixel.py).
- Keep the [Deep-Fold MIT notice](LICENSE), the [GIF](addons/gdgifexporter/LICENSE) and [LZW](addons/gdgifexporter/gif-lzw/LICENSE) notices from Igor Santarek and the [Silkscreen Expanded font license](Silkscreen-OFL.txt) by Jason Kottke with the files they cover.
- Check `CREDITS.txt` in each game pack, along with [game distribution and licenses](../docs/13_licenses.en.md) and [background sources](../backdrop/LICENSES.md).

## Test results

In [24-7 Integration tests](../plans/24_studio_ux.en.md#24-7--integration-tests-and-first-use-observations), we compared Studio and CLI's 139 spacecraft, the star system, and the celestial body 12 species, and the live backdrop files. The results of the same input all matched, and we identified a sheet in the 30 ships 480 direction and a Godot socket rotation 6,864 case. [How to reproduce inspections](tools/tests/README.en.md#studio-and-cli-integration-tests) also includes a process that requires a real renderer.

[Phase 23](../plans/archive/23_pixelplanets.en.md) was verified on a Windows PC on 2026-12-23. The results below are from the initial integration. See the [code review and 145 regression tests](../plans/archive/23_pixelplanets.en.md#phase-24-review) for subsequent fixes.

| Destination | Result |
|---|---|
| 12 each 64 pixels·4 frames, seed 21 and existing background examples 6 | Matches PNG 22 sheets and bytes rendered in the same Godot version when pre-reviewed |
| Editor | 12 type conversion and color change·Restore, PNG · GIF ·Seat·Save settings. Comparison of 32 and 288 base frames of earth-shaped sheets with maximum average error 0 |
| Lights and Scenes | Normal map usage/unused 48 sheets, 48 → 96 pixel sheet replacement according to magnification rate, Planet·moon orbital motion and live backdrop battle check each 60 frame |
| 10 ship class x 3 faction, 0.3m/px | No empty spaces and truncated in the 480 direction. GLB Socket and max position difference less than 0.007px. Godot passes through the socket rotation 6,864 |
| Studio and Independent | Check the celestial body, spaceship, real-time scene and restore settings in the Hangul output path. Reruns from a folder other than the original check-out and the existing Godot cache |
| Existing Creation Path | Unit Test 136, ship class Test 150, game·hi Pass 30 ships verification each. 3 action fighter repeat build matches except for the time it takes for both profiles |
| 3D Linkage | Fleet·celestial body background test and observation mode boundary inspection of basic·pixel background |

The byte comparison with the original is limited to the environment with less fixed specifications above. Color differences in other background pictures saved in the past have been left on [Pre-review](../plans/archive/23_pixelplanets_review.en.md). The old picture has not been replaced.
