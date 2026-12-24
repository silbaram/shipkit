# 10 Developer guide

[한국어](10_dev_guide.md) · **English**

Follow these conventions and checks when changing or extending Shipkit.

## Environment

On Windows you can use the [setup script and task checks](guide/README.en.md#check-your-environment). For manual installation, run these commands in PowerShell from the repository root. Skip the first command if you already use `bpyenv`.

```powershell
py -3.13 -m venv bpyenv
$py = '.\bpyenv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
& $py shipkit.py doctor
& $py shipkit.py --help
& $py shipkit.py studio
```

| Task | Tools needed and how to check |
|---|---|
| Generate and verify 3D ships | Tested with Python 3.13 and `bpy` 5.3.1. Import `bpy` before `bmesh` when working on Blender meshes. |
| Studio | Check Tk with `& $py -m tkinter`. Generation and preview rendering run in separate processes. |
| Existing GLBs | `bench --pack`, `proto --pack` and 2D conversion of existing GLBs work without Blender. |
| Godot | Tested with 4.7.2 on PC. The [engine lookup](../shipkit/pixels/engine.py) uses `GODOT` if set and fails if that executable is missing. Otherwise it checks `godot4` and `godot` on PATH, then `out/tools/godot/Godot_v4*.exe`. |
| Planet normal maps and ship conversion | Use `& $py -m pip install -r requirements-2d.txt` to install without Blender. Regenerating 3D surfaces with `--body-seed` also uses NumPy. |
| New slices | Use Node.js 20 or later and ply2d 0.1.1. Run `npm.cmd install --prefix out/tools/ply2d --ignore-scripts --no-save ply2d@0.1.1` from the repository root. Playing the exported scene requires no Node.js installation. |

To select Godot, substitute its path in `$env:GODOT = 'C:\Tools\Godot.exe'`. In the same PowerShell window, check it with `& $py shipkit.py doctor --only planet` and launch `.\studio.cmd` so Studio inherits that setting.

Godot's `--headless` can be used to import or load the scene. When capturing real sheets and screens, you need a graphics device and a screen. See also [2D Asset tutorials](11_studio_and_pixels.en.md) and [3D Log in](08_godot_projects.en.md#project-generation).

## Design principles

- **Owner's rules:** "It's easy to build a ship, but keep it high quality."
  - `python shipkit.py build` It has to end with a line. New features are turned on by default and do not increase new options or hand jobs.
  - The content (ship class) is increased to JSON. Fix the code only if you need a shape that doesn't have an JSON, and the new value's base is the same as it is now.
  - Quality comes first than keeping the old look.
- **Payment Terms:** The export pipeline (LOD, texture, crash, socket, Godot add-on) is enough for now. Only fix bugs, test failures, real-world verification, or problems that get stuck in the game.
- **Owner's taste:** Thin triangulation wings, tail-wings, thin masts, sea warships (high towers, layered guns), too bright colors to avoid. The goal is to have an 100 on one screen on mobile and PC.
- The next step is to read and select [plans/development_plan.md](../plans/development_plan.en.md).

## Checks after a change

Use the command below for quick confirmation. Tests that require a Tk window to run on the desktop and see if there are skipped entries.

```powershell
& $py -m unittest discover -s tests
& $py shipkit.py check --per-role 3
```

| Modified Part | See also |
|---|---|
| Ship Class·Parts·Paint | Expand with `& $py shipkit.py check --per-role 15` and run [Compare fleets](../plans/archive/29_fleet_review.en.md#retest). |
| Profile·GLB | Create a profile-specific 30 with `& $py shipkit.py build --profile both --out out/dev-review` and check for [Compare both profiles](09_quality.en.md#compare-both-profiles). |
| Studio·Pixel production | Check the [Window·Transformation and Rerun](09_quality.en.md#studio-and-2d-checks). |
| Game of Celestial Body | Run [Real-time verification](09_quality.en.md#testing-in-godot) and [Parallax/Reflective Light Inspection](09_quality.en.md#planetary-depth-and-lighting). |

The comparison continues in the following order.

1. Before fixing it, write the same group of code (in another folder).
2. Fix it and rebuild it to match `fleet.json` (except `seconds`) and GLB. The same seed is the same ship, so you can see immediately if it's changed.
3. If you change the shape, pull out the picture with `--preview` to check the front and back side.
4. If you've changed your export or add-on, check the glTF Validator and Godot Import (Warning 0).

If you write the same code twice, GLB, blueprint, and texture should be the same byte. It's a bug ([09](09_quality.en.md)'s "deterministic").

## Coding conventions

### Random number

- All random values are generated from the named stream: `R.Random(f'{함종}|{씨앗}')`, highlighting `|accent`, fraction `|look` (numbered seeds are numbered, random), marking `|marks`, odd Spaceship `|wild`, Flashing Light `{씨앗}|lights`, Cargo `{씨앗}|cargo` · `|tank` ·`|ore`.
- Change the decoration of the fraction (`LOOKS swap`) only changes the type of **Behind** that generated the random number. So if you change the rules of fraction, the other random numbers on the same side are the same.
- The face-to-face decor is created from a stream divided by a face address (`addr`). So even if you add one part, the other side's decoration is exactly the same.
- If you need a new random value, create a new stream instead of pulling it out of the existing stream. If you pull another one out of the existing stream, all the values that follow will be pushed down and all the ships will be changed.
- I don't use Python `hash()` or the default `random`.

### Mesh Order

- Blender The order of elements left by the bmesh operation is based on the memory address. In places where order affects results (Decimate, convex shell, GLB), `canonical_order` and `orient_edges`.
- BMesh The `set` of the element does not rotate where the order is important. Write a list or `dict.fromkeys`.
- The normal on the side of the axis makes the element closer to 0 into 0 (`extrude_face` already does).

### Shape

- The section on which the part should be laid should be a straight box with a flat side and a top side. Or the part will quietly slip out (when engine nacelle falls out, `check` will catch up with the nozzle number).
- There is only one part (bridge, turret, deck, drill) on top of each section. If you need two, divide them into two straight sections.
- The turning piece of the turret is placed below the socket, making it y-symmetrical.
- Set `rot_y` to one section. They will be lowered to the right and lowered to the left.

### Files

- The entire build (without `--seed` and `--only`) is a whole group. Clear the unbuilt ship's kit name files (`<함종>_NN.glb`, `.spec.json`, `preview_<함종>_NN_*.png`) and unused textures. I don't touch other files.
- `--seed` writes to a separate folder. Check with [Numbering rules.](../shipkit/catalog.py) and [Reproduction/output protection test](../tests/test_seed.py).
- To change the creation screen, run `python -m unittest discover -s tests`, including [Studio Test](../tests/test_studio.py). If you don't have a Tkinter or screen connection, skip the window check. See first generation and error recovery, seed movement, fixed and point change, and open previous results on your desktop. When viewing a cached image, it checks whether the creation and render process does not start. `build` and `check` should work without GUI.
- [Seed Candidate Screen](../shipkit/studio_gallery.py) creates four consecutive `Design`s on the startup seed and executes an existing `Build` or `Render` one at a time. Check the results in `Studio.tick` and start the next candidate. Reuses only recent results, such as full output settings and task locations. Cancel, retry, close the window, preview missing, compare and replace left and right to see what you want to save and export.
- [Part editing and storage regression test](../tests/test_studio_files.py) checks automatic selection preservation, incorrect parts rejection, settings and restoration of existing blueprints, regeneration, and export of built-in and shared textures. Update the [Configuration Files](../shipkit/studio_files.py)'s `GENERATOR` identifier when the creation rule changes.
- `shipkit/textures/`'s PNG is a commit made with `make_textures.py`, `make_decals.py`. Turn it back on only when you change the texture: `python shipkit/textures/make_textures.py` (Python with bpy and numpy, about 40 seconds). We also build decal atlases together, and then we pick a single point (`hull.json`) to read from a distant spacecraft. Then turn on the `check` and build, and check the far-space transition in Godot (when one point changes, the far-space brightness may vary).

## Code structure

Find the source location in [Full Folder Map](01_overview.en.md), and see the action and connection points to change in the following table. The Python path in the table is `shipkit/`, and the game path is `godot/prototype/`.

| Task | Implementation and connection points | How to check |
|---|---|---|
| Commands and Selection Conditions | Interpret arguments in [commands/cli.py](../shipkit/commands/cli.py) and check output folders and ship selection in [commands/fleet.py](../shipkit/commands/fleet.py). The function to execute the external process is passed by the caller. | [Command and Project Assembly Testing](../tests/test_structure.py), [Seed Test](../tests/test_seed.py) |
| Blueprint and shape | Unplug the selected parts from `roles.py` from [geometry/blueprint.py](../shipkit/geometry/blueprint.py) and assemble them in order from [shipspec.build](../shipkit/shipspec.py). Common mesh operations are in `geometry/mesh.py` and random numbers are in `geometry/streams.py`. | `check` Then compare the `game` and `hi` groups of the same seed. |
| Design Verification | Use the rules of [validation/design.py](../shipkit/validation/design.py) in `assembly.py`, `balance.py`, and `checks.py`. The same rules apply when performing parts replacement tests. | `check`, `quality` and manual replacement test |
| Mesh Validation | Just before [validation/mesh.py](../shipkit/validation/mesh.py) exports GLB, check for duplicates and edges. The original and simplified mesh tolerances are outlined in [Factory Tour](09_quality.en.md#mesh-checks-before-export). | [Blender Check](../tests/test_export_mesh.py), [Godot Long Distance Conversion](../tests/check_far.gd) |
| Studio | Open the Tk in `commands/desktop.py`. Spaceship creation and selection are managed by `studio.py`, screen control by `studio_ui.py` and `studio_gallery.py`, and common widgets and pictures by [studio_views/](../shipkit/studio_views/). | [Test windows and galleries](../tests/test_studio.py) |
| Undo and Run Tasks | [Common Job Handling](../shipkit/studio_jobs.py) manages steps, elapsed time, logs, and subprocesses. On Windows, you register an actual interpreter for [The Job Object](../shipkit/studio_winjob.py), and on POSIX, you open a new session for each task. [Status and Recovery Button](../shipkit/studio_views/tasks.py) only reflects the response of the current execution. | [Check for actual process cancellation](../tests/test_studio_jobs.py), [Screen retry checking](../tests/test_studio.py) |
| Godot Project | Determine the original folder and the default quantity in `PROJECTS` of [godot_pack/project.py](../shipkit/godot_pack/project.py). `ships.py` and `assets.py` prepare space and space backdrops. | [Project Copy Test](../tests/test_structure.py) Bring the Godot to the table. |
| Pixel assets | The [Studio UI](../shipkit/studio_views/pixel.py) keeps ship and body inputs separate. The [job runner](../shipkit/pixels/jobs.py) calls the [commands](../shipkit/commands/pixel.py). [Sheet metadata](../shipkit/pixels/sprite_sheet.py) checks image paths and cell layout. [Engine calls](../shipkit/pixels/engine.py) and [2D star systems](../shipkit/pixels/systems.py) stay separate from the 3D game code. | [Tab switching](../tests/test_studio.py), [specification and boundary tests](../tests/test_pixels.py) |
| Celestial body compilation | [Colors and layers](../shipkit/studio_views/planet_palette.py) follows the list by type, and [Celestial Body Regeneration](../shipkit/studio_views/planet_preview.py) reads only images of the selected size. [Godot Editor](../pixelplanets/GUI/GUI.gd) only shows the Apply button when it is opened in Studio. Studio renews input when `studio-apply.json` passes through [Check spec](../shipkit/pixels/spec.py) in the working folder. | [Godot Check](../pixelplanets/tools/tests/README.en.md) |
| 2D star systems | The [editor](../shipkit/studio_views/system.py) and CLI share [orbit validation](../shipkit/pixels/orbits.py) and [save logic](../shipkit/pixels/systems.py). The [orbit preview](../shipkit/studio_views/orbit_preview.py) adds each relative offset to the parent’s position. [Build jobs](../shipkit/studio_system.py) render only changed bodies to a temporary folder and check for external edits just before saving. | [Godot orbit rules](../pixelplanets/tools/godot/orbit.gd), [CLI checks](../tests/test_pixels.py), [UI checks](../tests/test_studio.py) |
| Export Recent Tasks and 2D | [Recent Lists](../shipkit/studio_results.py) records results and GLB paths locally. [Select Results](../shipkit/studio_views/results.py) Check the actual file again. [Export Actions](../shipkit/studio_delivery.py) copies to a temporary folder according to [List of files by task](../shipkit/pixels/delivery.py), and only the successful group is moved to a new name. | [Restart and export check](../tests/test_studio_results.py), [Scan Screen](../tests/test_studio.py) |
| Spaceship orientation preview | Check the placement and image size of the columns in [Read the sheet](../shipkit/pixels/sprite_sheet.py) and calculate the socket coordinates in [Godot's rotation rules](../pixelplanets/tools/godot/ship_sprite.gd). The [Compare Screen](../shipkit/studio_views/ship_preview.py) will only show the display orientation of the 3D top view and show the current column cut from the 2D sheet. | [1· 10 · 16 direction, layer and socket inspection](../tests/test_studio.py) |
| Slice stack | [Original and Socket Validation](../shipkit/pixels/stack_source.py) [Section generation and cache](../shipkit/pixels/stack.py) to [Display Area](../shipkit/pixels/stack_geometry.py) to [Output for games](../shipkit/pixels/stack_pack.py). | [Repeat Conversion Check](../tests/check_stack_stability.py), [Check display area](../pixelplanets/tools/tests/stack_regions_check.gd) |
| 3D Celestial bodies | [Create a Batch](../backdrop/systems.py) and [The Orbital Motion](../backdrop/sky_system.gd) use the same coordinates. [Surface Shader](../backdrop/celestial.gdshader) takes the position and observation direction of each celestial body. | [Batch Inspection](../tests/test_backdrop.py), [Peripheral Inspection](../tests/check_planet_depth.gd) |
| Games | Manage scene and game status in `main.gd`. `ui/game_menu.gd` sends the start signal, and `battle/formation.gd` deploys the fleet with the generated function. | [Godot Roles by File](08_godot_projects.en.md), [Check for transitions](../tests/check_integration.gd) |

Reimporting `shipspec` from the component module can refer to a function that has not yet been initialized. The operations shared by the two parts are taken from the modules responsible for the operation. The gallery and main window share the [widgets.py](../shipkit/studio_views/widgets.py). [Dependent Direction Test](../tests/test_structure.py) checks whether geometry, validation, project assembly, and common screen modules load directly from the parent module that calls them.

### Change of prototype.

Edit the original `godot/prototype/` and create a pilot project in a separate folder with the following commands: If there are already bundles for the game, omit the first line and specify the corresponding folder in the second line of `--pack`. Scripts and shaders in subfolders are copied to the same path.

```sh
python shipkit.py build --profile game --out out/proto-review-pack
python shipkit.py proto --pack out/proto-review-pack/game --out out/proto-review
godot --headless --import --path out/proto-review
```

## Where to add features

| What you want to do | Where to Fix |
|---|---|
| New parts (kinds of) | `shipkit/parts/<이름>.json` One. Add a name to the recipe slot. |
| The new ship class | `shipkit/roles/<함종>.json`, `profiles.ROLES`, prototype `ship.gd` `ROLES` and `battle/formation.gd` `ROWS` `CIVIL` ([03](03_parts_and_recipes.en.md)) |
| New part type (no JSON shape) | `geometry/`'s corresponding parts module calls from `add_<종류>()`, `shipspec.build`, tag prefix, `paint.py` color if needed, `arcs` / `lights` / `marks` to skip |
| New weapon | [Weapon standards](../design_system/tokens/weapons.json), geometry and sockets in `weapons.py`, `export.expected_weapons`, and the prototype’s `ship.gd` tables `WEAPONS`, `LANDS`, `VFX` and firing logic |
| The new material | `paint.py` (If you add more material to the basic material 8 with trim, draw calls will be increased)`export.make_far`), `verify` |
| Output Format | `export.py`, `glb.py`, `checks.verify_dir`, add-ons and examples, [06](06_output_format.en.md) |
| Addon | `godot/addons/shipkit/*.gd`. Do not touch non-extras `shipkit` files. |

## Documentation

| Document | When to update |
|---|---|
| [Project home](../README.en.md) | Keep the main image, quick start commands and guide links current. |
| [User guides](README.en.md#find-a-guide-by-task) | Document installation, asset creation, game integration and controls in `docs/guide/`. Check the [Studio screen guide](12_studio_screen_guide.en.md) and screenshots whenever the UI changes. |
| `docs/` (Korean and English) | Update the guides after structural, format or feature changes. Game code depends on the contract in [06 Output formats](06_output_format.en.md). |
| `CLAUDE.md` (English original) | Maintain the code map, conventions and test notes in “Known / open”. |
| [Current development plan](../plans/development_plan.en.md) | When a phase ends or priorities change, record the date, decision and relevant commit in the progress log. |
| [Phase plans and history](../plans/README.en.md) | Track detailed progress in the phase document. Link archived records from the index. |

Explain current behavior in the user and developer guides. Record measurements in the [phase plans](../plans/README.en.md#completed-phases) with the device, renderer, sample and steps to reproduce. Use [archived samples](../plans/samples/) for screenshots linked from documentation. You can clean up local test output under `out/`.

Update the English and Korean editions together. Pair a Korean original with `.en.md` and an English original with `.ko.md`. Use the language switch at the top for the other edition. Keep body links and section anchors in the current language.

## Build a source release

1. Match `VERSION` and `RELEASE_DATE` in the [packaging script](../tests/package_release.py) to the filenames in both editions of the [release notes](14_release.en.md). Use Python 3.13 and a Git version that supports `git archive --mtime`.
2. Run `python tests/package_release.py` from a clean checkout of the intended commit. The script uses the Git index for the selected paths. Unstaged edits to tracked distribution files stop the build. Untracked files are excluded.
3. Find the ZIP and `.zip.sha256` in `out/releases/<version>/`. The script checks paths, Windows launcher line endings, required files, notices and links in both languages inside the archive. It preserves existing folders. For a repeat build use a fresh directory such as `--out out/recheck`.
4. Extract into a new folder and [build your first ship](guide/README.en.md#quick-start). Review the [game distribution checklist](13_licenses.en.md#before-releasing-a-game) for exported assets. The script and CI leave tagging and publication to the maintainer.

## Repository

```
shipkit.py                 CLI (studio, build, check, verify, quality, bench, proto, pixel)
shipkit/                   Kit (Python, part and recipe JSON, textures)
godot/addons/shipkit/      Godot add-on
godot/examples/            Turret aiming and light examples
godot/benchmark/           Benchmark template
godot/prototype/           Game prototype template
backdrop/                  3D space backdrop and celestial shaders
pixelplanets/              Godot project for 2D assets, examples and tests
design_system/             Part, faction and weapon design standards
tests/                     Python and Godot tests
plans/                     Development plans
docs/                      User and developer guides
out/, bench/, proto/       Generated output, ignored by Git
```

## Suggested first changes

1. `python shipkit.py build --profile game --roles cruiser --per-role 3 --preview --out out/cruiser-review` Select three cruisers to check the picture.
2. Change the `shipkit/roles/cruiser.json`'s `size` or slot probability (`chance`) and pull it out again.
3. Copy `shipkit/parts/turret_dual.json` to create a name and value-changing part, and add it to the slot of the cruiser recipe.
4. Make sure the recipe is kept with `python shipkit.py check --roles cruiser --per-role 15`.
