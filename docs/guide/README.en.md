# Install Shipkit and build your first ship

[한국어](README.md) · **English**

[Shipkit](../../README.en.md) · [User guides](../README.en.md#find-a-guide-by-task) · [Studio screen guide](../12_studio_screen_guide.en.md)

Run the commands from the project folder. If you already have a virtual environment, skip to [Quick start](#quick-start). You can also start with [planets and moons](#pixel-planets-and-2d-ships) before building a ship.

[Setup](#setup) · [Compare seeds](#compare-seeds) · [Parts and settings](#change-parts-and-save-settings) · [Command line](cli.en.md)

## Setup

### Install on Windows

If you downloaded the release ZIP, [check the file](../14_release.en.md#check-the-download) and extract everything into a new folder. First setup needs internet access. To move the installation later, run setup in a fresh copy at the new location and reconnect your work.

Use **64-bit Python 3.13** with Tcl/Tk. In the project folder, run [setup.cmd](../../setup.cmd) once and then open [studio.cmd](../../studio.cmd). Double-click the files or use PowerShell.

```powershell
.\setup.cmd
.\studio.cmd
```

- **Existing GLBs and planets only** — use `.\setup.cmd --2d` to install NumPy and Pillow. Run `.\setup.cmd` later to add Blender’s Python module `bpy` 5.3.1.
- **Already have `bpyenv`?** Start with `.\studio.cmd`. Setup reuses that virtual environment and adjusts package versions to match the requirements. It stops if the folder contains an incompatible environment or an ordinary directory.
- Setup uses `ensurepip` if the virtual environment is missing pip. If `pip check` reports conflicts, keep your current work and install into a new folder.
- Install Godot and the slice tools separately as needed for the tasks below.

### Check your environment

```powershell
.\bpyenv\Scripts\python.exe shipkit.py doctor
.\bpyenv\Scripts\python.exe shipkit.py doctor --only studio ships
```

The first command checks every tool. The second checks the tools needed to convert an existing GLB to a sprite sheet in Studio. Neither command installs packages.

| `--only` value | Task | Required tools |
|---|---|---|
| `studio` | Open Studio | Tkinter and a desktop display |
| `build` | Generate a 3D ship | bpy, NumPy |
| `images` | Process images | NumPy, Pillow |
| `ships` | Convert a GLB to top-down or oblique sprites | NumPy, Pillow, Godot 4 |
| `planet` | Edit and render planets | Godot 4. Include `images` for normal maps |
| `stack` | Create new slices | NumPy, Pillow, Node.js 20 or later, ply2d 0.1.1 |

- **Still seeing `[FAIL]` after installation?** Check the Python path on the first line. If you used the system interpreter, look for a command to retry with the project’s existing `bpyenv`.
- **For 2D-only setups**, run `doctor --only studio images`. The default check covers `studio build images` and reports a failure if `bpy` is missing.
- **Exit codes** are 0 for success and 1 for a missing required tool. `[OPTIONAL]` entries leave the default exit code unchanged. With `--only`, a missing tool required by any selected task causes exit code 1.

### Requirements for 2D assets and playback

See [Godot paths and ply2d setup](../10_dev_guide.en.md#environment). Free rotation and game previews require Godot 4. To test rendering on your graphics hardware after checking the tools, run a [Studio example](../11_studio_and_pixels.en.md).

### Manual setup

Use [requirements.txt](../../requirements.txt) for the full Python environment or [requirements-2d.txt](../../requirements-2d.txt) for 2D work. See the [manual Windows commands](../10_dev_guide.en.md#environment). On systems that use a `bin` directory, run the following commands.

```sh
python3.13 -m venv bpyenv
bpyenv/bin/python -m pip install -r requirements.txt
bpyenv/bin/python shipkit.py doctor
```

## Quick start

Use the **[Studio screen guide](../12_studio_screen_guide.en.md)** to find controls in all five tabs and [add assets to a game](../12_studio_screen_guide.en.md#apply-to-a-game) with screenshots.

On Windows, open `studio.cmd` or run the following command. Complete [Setup](#setup) first if you don’t have a virtual environment yet.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py studio
```

If the [first launch guide](../12_studio_screen_guide.en.md#first-launch-and-tool-checks) opens, choose **Open 3D model** (3D 모델 열기). Press `F2` to return to the guide and check tools later.

1. Click **Build one ship** (한 척 만들기). After verification, Studio shows a fighter generated with seed 0 and its output folder.
2. Select **Pin for comparison → Next → Top** (비교할 배 고정 → 다음 → 상면). Wait for the build and render to finish. Seed 0 appears on the left and seed 1 on the right.
3. To keep the **ship on the right**, click **Save settings** (설정 저장) and save the `.shipkit.json` file. To keep the ship on the left, click **Swap sides** (좌우 교체) before saving.
4. Close Studio, run the same command again, click **Open settings** (설정 열기), choose the saved file and click **Build one ship**. With the same environment you get the same model in a new folder. To reopen an existing model directly, choose **Recent work** (최근 작업) → **3D model** → **Open selected result**.
5. Click **Export one ship** (한 척 내보내기) and select the game profile. With the default settings, copy the `.glb`, `textures/` and `fleet.json` together.

**Save settings** records the inputs on the left. **Export one ship** saves the last model you built or selected. After editing the settings, click **Build one ship** to update the preview.

**Recent work** lists 3D and 2D results even after you reopen Studio. If you moved a folder, select **Locate moved result** and point to the result file in its new location. For a 3D model, move the entire `seed-번호/` folder (where 번호 is the seed number) and select either `game/fleet.json` or `hi/fleet.json` inside it.

The top right shows the current step and elapsed time. After a cancellation or failure, check the log under **Details**, adjust the inputs and click **Retry**. The last successful result stays available. Closing Studio stops the current job and its renderer.

**To keep editing** when you close the window, click **Cancel** if the 2D scene asks whether to save, or **No** if the 2D star system asks whether to discard changes.

[Preview four seeds](#preview-four-seeds) · [Change parts and save settings](#change-parts-and-save-settings) · [Build one ship from the command line](cli.en.md#build-a-ship-from-a-seed) · [Integration test results](../../plans/15_generator_usability.en.md#15-6-test-results)

![A pinned reference ship on the left and a fighter generated with seed 1 on the right](../../plans/samples/studio_3d.png)

## Build a ship in Studio

With the virtual environment active, you can also launch Studio with this command.

```sh
python shipkit.py studio
```

1. With default settings, **Build one ship** creates a standard Vanguard Navy fighter with seed 0. After verification, check the oblique preview and the selected GLB name.
2. Click **Open output folder** (결과 폴더 열기). The first run puts `fighter_01.glb`, a blueprint, textures, a manifest and a preview in `out/studio/seed-0/game/`. Rebuilding the same seed creates a new folder.
3. Keep the class and faction fixed and change only the **seed**. The **base model** generates the hull and equipment together. **Family variants** share the hull for a seed and change equipment by mission. If a new class or faction does not support the chosen variant, Studio returns to the base model and explains why.

Frigate seeds vary the proportions of the bow and stern and the space between engines. Miners vary the exposed drill length, ore bin height and placement of cutting arms or booms. For Sovereign fighters, compare **Interceptor** and **Strike** variants with the same seed in **Side** view. The strike fighter carries its wingtip laser pods lower.

Under **More settings** (추가 설정), choose high quality (`hi`), wear, embedded GLB textures and the parent folder. Studio creates a new `seed-번호/` folder under it. Each candidate has its own working folder.

After a cancellation or error, Studio still shows the last verified ship. **Restore settings** reloads its inputs. The failed job’s folder may retain `build.log` and partial files. **Recent results** excludes those jobs. While a new camera angle renders, both previews remain visible. A ship without that view uses its oblique preview. Duplicate render and export log names get numbered suffixes.

Studio needs Python’s Tkinter and a desktop display. To build with the same defaults without opening a window, run the command below.

```sh
python shipkit.py build --roles fighter --look vanguard --seed 0 --profile game --preview studio
```

### Preview four seeds

1. Pick a class, faction and variant, then click **Preview four seeds** (씨앗 4개 보기). Enter 8 to see seeds 8, 9, 10 and 11. Studio keeps your part choices, wear, quality and texture settings.
2. Compare the four oblique views, lengths, widths and weapon counts. Each ship fits its own cell. **Previous four** and **Next four** move through the seed range.
3. Select a ship and click **Open selection**, or select two ships in order and click **Compare two ships**. The first stays pinned on the left and the second opens on the right. Click a selected cell again to clear it. A third selection replaces the second.
4. Click **Swap sides** to put the ship you want on the right. The inputs and **Export one ship** target change with it. Select **Actual size** to compare ships at the same scale.

Studio reuses recent results with matching settings. If only the oblique preview is missing, it renders that view from the GLB. Other candidates build in sequence, so high quality takes longer. **Cancel generation** lets you select finished ships. **Retry** processes only the remaining candidates. **Close** returns to the previous screen and keeps all completed files.

### Compare seeds

1. Build a ship with seed 0 and click **Pin for comparison**. The reference stays on the left.
2. Click **Next** twice to compare against seed 2. **Previous** returns to 1. **Random** chooses a new seed. The class, faction, variant and output settings stay fixed. Studio opens a matching recent result when available and builds one otherwise. **Build one ship** always uses a new working folder.
3. Select **Oblique**, **Top**, **Side** or **Underside** to see both ships from the same angle. Studio renders missing views from the GLB and frames the whole ship, including protruding barrels and turrets. **Compare shapes** fits each ship to its panel. **Actual size** uses the recorded camera width to match the scales.
4. Compare length and weapon count. **Details** shows changes in length, width, height and parts at each mount. Use **Compare dimensions** when the parts match. Try keeping the seed and switching between interceptor and strike variants.
5. **Recent results** reopens up to 20 ships. Studio checks the default location at startup. For other locations, choose the previous parent folder in **More settings → Select folder**. Closing Studio clears the comparison pin.

**Copy command**, **Blueprint** and **Open output folder** below the preview apply to the selected ship. Running the copied command builds a ship with the same input seed and settings in a new folder.

### Change parts and save settings

1. Build a **Vanguard Navy → Fighter → Base model** with seed 0 and click **Pin for comparison**.
2. Under **Select part**, choose **Short canted arm** and click **Build one ship**. The seed and armament stay the same. Equipment moves to the ends of the new arms. Choose **Top → Actual size** to compare widths.
3. To reset, choose **Restore automatic selection → Build one ship**. The pinned ship and its files stay intact.

| Replaceable part on a base model | Faction | Options |
|---|---|---|
| Fighter’s canted arm | Vanguard Navy | Short, standard, long |
| Miner’s drill | All three | Standard, long shaft |

Family variants use the parts specified for that mission. If a replacement fails a joint, firing arc or triangle count check, Studio explains the problem and keeps the previous result.

**Save settings** writes the inputs on the left to a `.shipkit.json` file. Later, select that file under **Open settings** and click **Build one ship**. An existing `.spec.json` blueprint can also restore the seed and generation options. The current output folder stays selected.

**Export one ship** uses the selected result on the right. After editing settings, click **Build one ship** first. Choose the game (`game`) or high-quality (`hi`) profile and a parent folder. Studio writes the model, blueprint and `fleet.json` to a new `seed-번호/프로필/` folder. By default, copy the GLB with `textures/`. With **Embed textures in GLB**, the GLB alone contains the textured model.

You can also select parts on the command line. Omit `--part` for automatic selection.

```sh
python shipkit.py build --roles fighter --look vanguard --seed 0 --part arm_canted_short --profile game --preview studio
python shipkit.py build --roles miner --look corsair --seed 1 --part drill_long --profile hi --embed-textures
```

## Pixel planets and 2D ships

[Ship conversion](../12_studio_screen_guide.en.md#2d-conversion) · [Planet editor](../12_studio_screen_guide.en.md#celestial-bodies) · [Star systems and scene layout](../12_studio_screen_guide.en.md#2d-star-system)

Switch between **3D model** (`Ctrl+1`), **2D conversion** (`Ctrl+2`), **Celestial bodies** (`Ctrl+3`), **2D star system** (`Ctrl+4`) and **2D scene** (`Ctrl+5`). Each tab keeps its inputs and results while Studio stays open.

- In **2D conversion**, check the hull number and GLB. Under **Game sheet**, choose the default 16-direction top view or 32-direction oblique view and click **Convert ship**. During comparison, the right ship is the target. Changing the seed field alone keeps the same target. Use **Select external GLB** to load another file or **Use selected ship** to return.
- In **Free rotation ↗**, press **1** for game scale and **R** for automatic rotation. Press **B** to toggle the planet backdrop or **Space** to compare a sheet for the same ship. **Export game slices** saves a rotating Godot scene with your chosen [quality and scale](../../pixelplanets/README.en.md#free-rotation-and-game-sheets) in a separate folder.
- In **Compare one ship**, check the 3D top view on the left against the 2D sheet on the right. Click **Generate top view** if needed. Click **Play** to rotate and inspect **Normal**, **Emission** and **Sockets**. Switching directions or layers reuses the sheet.
- In **Celestial bodies**, edit the seeds, colors and layers of 12 types independently of ships. Enter `32, 64` under **Sprite sheets**, click **Build bundle** and switch between the two sizes. For **Live backdrop**, set the diameter and rotation period. **Apply to Studio** in the **Advanced editor** transfers settings without saving a PNG or GIF.
- In **2D star system**, pick a star or black hole and click **Save new system**. Select the center in the list, then **Add body** and **Save addition** to create a planet. Select the planet and repeat for a moon. Check motion with **Play orbits** and click **Save changes** after editing the orbit.
- In **[2D scene](../12_studio_screen_guide.en.md#2d-scene)**, arrange ships and planets together. Choose **Add to scene** on each result, set the positions and order, then **Save**. Keep the scene JSON and source folders together for future edits.

Converted ships and celestial bodies go into new folders under `out/pixel/` by default. A 2D star system keeps using the folder you chose at the start. After restarting Studio, open the **2D star system** under **Recent work** and check that each moon appears under the intended planet.

Under **Apply to game…**, [create a demo or connect to an existing game](../12_studio_screen_guide.en.md#apply-to-a-game). **Open output folder** shows the working files. To copy just the runtime files to a new folder, choose **Export sheet bundle** or **Export game bundle**. Keep the original working folder with `system.json` to continue editing a system.

You can reopen a 2D sheet without its original GLB. To convert it again, click **Reconnect original GLB**. See [which files to open and what each export includes](../../pixelplanets/README.en.md#recent-work-and-game-bundles).

Shipkit includes PixelPlanets. Rendering requires Godot 4. Normal maps and ship conversion require NumPy and Pillow. See [installation and creation](../../pixelplanets/README.en.md) for 2D star system editing, live backdrops and CLI examples.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py pixel catalog
.\bpyenv\Scripts\python.exe shipkit.py pixel bundle pixelplanets/examples/system/earth.json out/pixel/earth
```

## Next steps

- [Import 3D ships into Godot](godot.en.md) or [try fleet command and flight](prototype.en.md)
- [Apply a 2D scene to a new or existing game](../12_studio_screen_guide.en.md#apply-to-a-game)
- [Build multiple ship classes from the command line](cli.en.md) or [compare classes and factions](ships.en.md)
