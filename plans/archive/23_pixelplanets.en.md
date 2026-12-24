# Phase 23 · Integrating the PixelPlanets tools

[한국어](23_pixelplanets.md) · **English**

2026-12-23 Completed · [Pre-review](23_pixelplanets_review.en.md) · [Current Plan](../development_plan.en.md)

[User guides](../../pixelplanets/README.en.md) · [Regression checking](../../pixelplanets/tools/tests/README.en.md)

## Goal

Create pixel celestial body, star system, spacecraft assets and Godot scenes in an environment that only checked out Shipkit. The original repository and history are preserved and the original version is recorded. Maintain the basic output of existing 3D production and combat.

| Phase | Development Scope | Acceptance criteria |
|---|---|---|
| 23-1 | Source, Dependency, License Transfer | Record original versions, components, and elevations, and eliminate duplicate execution paths. |
| 23-2 | Celestial body 12 species and shaders | Compare with the original render by the same specification. |
| 23-3 | anime, normal map, group and live backdrop | Check the frame, alpha, size and scene loading in the game. |
| 23-4 | Star System Edit | Add, modify, view, remove stars, planets, moons, and check the actual orbital motion. |
| 23-5 | GLB to 2D spacecraft | 10 ship class × 3 fraction × 16 check the paint, emission, socket and trim direction. |
| 23-6 | Studio Integration | In Studio, save and reopen the celestial body specification, and run the original editor and ship conversion. |
| 23-7 | Seeds, Settings, Export | CLI and Studio use the same specifications and tests. The seed and star system files of 2D and 3D are separated. |
| 23-8 | Integration tests | Without a separate PixelPlanets, we test examples and existing backgrounds, create spaceships, and validate Godot projects. |

## Implementation Results

- **23-1 23-2** · [Source 2f79024](https://github.com/silbaram/pixelplanets/tree/2f79024f9f441848da192aecc4d98db53777d408)'s 12 species have transferred scenes, shaders, original editors, GIF tools, text specification writing instructions, examples and tests. I recorded the [Sources and Notices](../../pixelplanets/README.en.md#credits). External project history and existing 3D background pictures were retained.
- **23-3 23-4** · Implemented multi-size sheets, normal map, Sprite2D bundle and live backdrop scenes. The background scene contained a shader folder and the cloud random number of the celestial body was separated from the game. 2D The star system supports orbital motion parent change, lookup, and moon removal. Prevents circular orbital motion, overwriting of 3D files and deletion of other work files.
- **23-5** · Read the paint and marking of the spacecraft in mesh-specific vertices and adjust the dark panels and small emission parts to remain on the pallet. Look at the top view. Does not reproduce the aiming status of the operation turret in real time.
- **23-6 23-7** · Can store and open the celestial body specification in [Studio Pixel Creation](../../shipkit/studio_views/pixel.py). You can re-create it with the settings exported from the editor, or convert the currently selected spacecraft or other GLBs. [Check spec](../../shipkit/pixels/spec.py) and [Command line](../../shipkit/commands/pixel.py). 2D The star system is provided by the `pixel system` command.
- **23-8** · Windows ran the editor, sheet, live backdrop, GLB conversion and the existing `bench` · `proto` without separate PixelPlanets checkout. The [fleet](../../backdrop/fleet_test.py) and [Celestial bodies](../../backdrop/bodies_test.py) tests also use local commands. See also [Test results](../../pixelplanets/README.en.md#test-results).

## The Boundaries to Maintain

The celestial body specification and the 2D star system maintain the original pixel unit and format. 3D For the background, apply the traditional metric distance and the orbital motion axis. Basic 3D production does not load additional packages of pixel creation or Godot editors. Mobile real-time verification and first user observations are left on the [Existing plans](../development_plan.en.md).

## Phase 24 Review

2026-12-23 It is based on Windows, Python 3.13 and Godot 4.7.2 OpenGL compatibility. [Reproduction Procedure](../../pixelplanets/tools/tests/README.en.md) and [Auto Scan](../../tests/test_pixels.py) are updated.

| Reproduced problem. | Edit and confirm |
|---|---|
| Temporary folder creation failure at the second size of the ring planet, reuse the ring mask of the first frame during rotation | For each size, a separate mask sheet was made and flat normals were applied only to the front ring of each column. 32· 64px and 48 · 96px combination, empty spaces in the last line, light source 48 frame moved. |
| Double-save the ring planet color in the editor and lose the size list and playback settings when changing the type | The palette shared the 6 color and the common settings were maintained. All 12 types were re-validated in Python for the values stored in the editor. PNG· GIF · Seat storage and cancellation, 32 compartment seat and standard 288 sheet have passed the contrast. |
| An asteroid with a different starting angle is output to the same image, and changing the diameter on the same sheet is not reflected | The rotation start value was preserved and the diameter changes were reflected. Outer-line distance calculations of asteroid normal maps contrasted with existing results and processed 2048px inputs. |
| Some files are updated or the previous preview is gone when the output fails | [Power Handling](../../shipkit/pixels/output.py) applied temporary folder by task and recovery by file. The second GLB failure, last file replacement failure, star system scene storage failure and user-edited specification protection were identified. In fact, Studio also confirmed the retention and re-run of previous results after failure. |
| Organized local add-ons and background files when re-installing projects | Clean only the managed background files and filter the wrong image path and input/output conflicts in advance. After adding the local files, `bench` and `proto` were updated to confirm their preservation. |
| 3D Compatibility Screen freezes in about 5.7 and 60.3 seconds during battle | The spacecraft and the firing effect were hidden separately, separating the replay intervals. The [Spacecraft Mesh](../../godot/prototype/battle/compatibility_warmup.gd) and [Effect of material](../../godot/prototype/fx.gd) are prepainted in the start frame. Same 50 Fix ships Battle 60fps The simulation, 4 the First Rapidly Conducted Sample 10 The longest frame except for the frame 755.6ms 8.6ms Reduced. Work is added to the initial load. In Forward+, this process is omitted. The results of the two Renderers' battles were the same. |

A full unit test 145 and a spacecraft specification test 150 were passed. The newly created `game` and `hi` tested each of the 30 ships and converted the `game` and 30 ships in the 480 direction. GLB The maximum position difference between sockets was less than 0.007px and passed Godot socket rotation inspection 6,864 cases. 3D Four Benchmarks and an 50 Automatic Battle have been completed.

The original PixelPlanets path and the working copy, except for the existing Godot cache, also checked the export and reproducibility to the Hangul path. The celestial body standard PNG 22 sheet matched byte. This verification is aimed at the operation on PC and general execution and storage error recovery. No power shut-off or forced shutdown recovery has been verified.
