# Phase 25 · Integrating ply2d and creating 2.5D ships

[한국어](25_ply2d.md) · **English**

> This document is the result of Phase 25. The game's continuous rotation and slice stack lights were added in [Stage 26](26_stack.en.md).

2026-12-23 Planning · Implementation of 25-1~25-7 and completion of PC inspection · [Test Results](#pc-test-results) · [Plan index](../README.en.md) · [Stage 24 Studio](../24_studio_ux.en.md) · [Conversion Experiments and Measurement Results](23_ply2d_review.en.md)

**Rotate the same spacecraft at the desired angle in Studio, and display a side and height on the battle screen.** Maintain the asymmetrical armament position with the by-faction paint, and in any direction the projectile and engine glow must start at that part.

## Application Scope

| Purpose | How to Create | Actions visible to the user |
|---|---|---|
| Existing 2D games | [Shipkit top view sheet](../../pixelplanets/tools/ships/README.en.md) | Use the default 16 orientation and existing files as they are. Keeps the result of commands that don't give options. |
| Studio Spaceship Preview | Create a height-specific cross section with [ply2d](https://github.com/danielwh2/ply2d) and overdraw it in Godot. | Drag the selected one to view the side from an angle that is not on the sheet, as in 9. |
| 2.5 D Battle Output | [Shipkit Converter](../../pixelplanets/tools/ships/bake_ship.gd) shoots the same GLB in a quadrant. | Move the 32-direction sheet and normal map, emission map, and orientation socket to the game. |

The second row of [Compare Angles](../samples/ply2d_turn.png) is the standard for continuous rotation, and the fourth row is the standard for oblique sheet. Solve the crash mesh incorporation, missing paint and left and right reversals identified by [by Faction](../samples/ply2d_fleet.png) first. The four-wire experiment only identified the picture, and game coordinates and dynamic lighting validation are included in step 25.

In step 24, we implemented comparison, playback, storage and error recovery of existing sheets. Step 25 connected two expressions to [24-3 Spaceship Comparison](../24_studio_ux.en.md#24-3--compare-3d-ships-with-2d-sprites) and [24-6 Save and reopen](../24_studio_ux.en.md#24-6--save-and-reopen-results). 3D Generate rules, change of shape according to the seed, 3D combat and turret independent rotations are excluded from the range of change.

## Implementation sequence

| Phase | Task | Acceptance criteria |
|---|---|---|
| 25-1 | Fixing input samples and coordinates | In the same GLB, you can contrast the position of the hull·armament·socket·paint. |
| 25-2 | ply2d Convert Connections | The asymmetric structure and color of all three action fighters are preserved. |
| 25-3 | Godot Continuous rotation | If you turn at any angle, the center will not shake, and a large sheet of battleship will also be opened. |
| 25-4 | The Oblique Sheet | The color, normal and emission sheets in the 32 direction fit the same space. |
| 25-5 | Socket and Game Coordinates | In all directions, the gun and engine position match the projection calculated independently. |
| 25-6 | Studio and Export | Check the difference between preview and actual output and reopen the saved task. |
| 25-7 | Regression check and application judgment | Test the existing 480 direction and 960 direction of the line and record the performance, usage, and pharmaceuticals. |

### 25-1 · Fix input samples and coordinates

- [x] `game` Select `fighter_01`, `fighter_02`, `fighter_03`, `cruiser_02`, `battleship_02` from the bundle. Record GLB and external textures, faction, seed, scale, model-centric and 3D sockets.
- [x] Create top view criteria with [Existing Converter](../../shipkit/pixels/ships.py) and [Independent Inspection](../../tests/check_pixel_pack.py). Direction 0 is the right side of the screen, positive angle is the clockwise direction, +Z of the model is below the screen from the top view.
- [x] Compare 0° · 9° · 22.5° · 45° · 90° at the original size 22~26px and about 96px magnification outputs. The sheet distinguishes between the typed angle and the actual displayed space.

**First Argument Inspection** · Corsair `fighter_02`'s 0 should also be on the same page as the original on the screen with long barrels and `socket_rotary_0`. When turning back to 90, the barrel and socket must move together. We filter out samples that are deliberately left and right.

### 25-2 · Integrate ply2d conversion

- [x] Writes selected installation methods and versions based on the `ply2d@0.1.1` used for comparison. The Node.js and package required for the conversion are checked only when requesting this feature. Game execution and existing creation/sheet creation do not require additional installation.
- [x] Preserves the original and excludes crash mesh, far mesh and duplicate LOD from the work copy. Turret and equipped weapons remain. Read external JPG · PNG to reflect the base and vertex colors, and let the missing files know with the path.
- [x] Consider [Coordinate conversion of ply2d](https://github.com/danielwh2/ply2d/blob/main/src/importers/voxelize.ts#L90-L106) and correct the left-hand side only once. Uses the same criteria for height-specific cross-sections, rotation centers and original sockets.
- [x] Reuse the [Power Handling](../../shipkit/pixels/output.py). Contains [MIT Notice](https://github.com/danielwh2/ply2d/blob/main/LICENSE) for external code distribution and preserves original and final success results when conversion failure/cancellation.

### 25-3 · Continuous rotation in Godot

- [x] Use [Godot Adapter](https://github.com/danielwh2/ply2d/blob/main/adapters/godot/SpriteStack2D.gd) to build a cross section from the bottom. Adjust the center and height of the rotation and drag the bottom shadow from the space backdrop. Moving from 0° to 9° will actually change the picture and should be the same as it was in 360°.
- [x] Splits a battleship specimen that was horizontal 18,130px into multiple lines or chapters. Record the pages and squares of each section and do not exceed the texture limit of the target device. Checks the first and last section, where the line changes.
- [x] Compare bright and dark backgrounds with stripes, crevices, and flickering during rotation, the amber color of Corsair and the white paint of Sovereign. The emission and normal information that the default adapter does not read will show whether it is actually applied.

### 25-4 · Oblique sheets for combat

- [x] Add a choice to [CLI](../../shipkit/commands/pixel.py) to distinguish the top view from the four lines. The line uses the horizontal aspect ratio 0.68 in the 32 direction and the screen vertical direction as the first comparison. Disconnect the top view from the four-wire output folder.
- [x] Project the width and height of the rotated model together to determine the size and center of the column that will be used in all directions. The thin gun, protruding tank and wingtip should not be cut or centered in each direction.
- [x] Contrast the color, normal, and emission sheet column order with the transparency area. Under the shift light source, check if the light side does not flip and the emission of propulsion and navigation lights does not leak out of the hull.

### 25-5 · Sockets and game coordinates

- [x] Model 3D Sockets **actually green.** Turn first and then project onto the camera. When you drop the height, the 96px fighter puts a sample with a maximum of approximately 7.2px errors into the regression test.
- [x] Save project information and directional sockets to the quadrant output. [Godot Spaceship Script](../../pixelplanets/tools/godot/ship_sprite.gd) reads the coordinates of the displayed columns and treats the previous files with the existing `sockets_px` rotation rules.
- [x] In [2D Examples](../../pixelplanets/examples/battle/battle.gd), the position of movement, aiming and firing is aligned with the same projection criteria. The 0° and 360° boundaries, the counterclockwise, the point of launch at the middle angle of the two spaces must not change one space first.
- [x] Compares the entire socket with screen coordinates calculated separately from the original GLB. The difference in coordinates before and after the rounding is aimed at less than 0.01px, and we also check the discrepancy on the actual picture separately.

### 25-6 · Studio and export

- [x] [Studio](../../shipkit/studio_views/pixel.py) distinguishes between **Free Spin Preview**and**Check the gaming sheet**. Switch with the same spaceship, seed, and orientation, and display the number of directions and the size of the columns on the actual game output.
- [x] GLB ·Texture ·Conversion setting selected, re-use the cross section. Do not reconvert during drag. Even without the ply2d, you need to be able to open and export existing sheets.
- [x] Save the projection method, scale, and number of directions, and restore them in the Hangul/Blank path. Only the games folder except the preview cache will be moved to the new Godot project.

### 25-7 · Regression tests and adoption decision

| Check | Purpose |
|---|---|
| Existing Features | Full unit inspection, ship specification 150 gun, `game` · `hi` each 30 ships, pass 30 ships × 16 direction and 12 type celestial body verification. |
| Power Supply | 10 ship class × 3 action × 32 direction, empty space·Cutting·Left and right reverse·No socket missing. The CLI and Studio outputs of the same settings match. |
| Continuous rotation | The 5 360 also checks rotation and battleship cross section split, repeat execution, dependency omissions and cancellations. A ship class with a low rotation quality is recorded along with the basis. |
| Performance | Recreate [Conventional 50 ships measurement](23_ply2d_review.en.md#rotation-cost-for-50-ships) and measure 50 with one preview and multiple ship classes. Compares first loading, frame time median and 95 percentile, memory, and seat capacity. Mobile reality is displayed separately. |
| Takeover | [User guides](../../pixelplanets/README.en.md) and [Mobile Site](../../docs/06_output_format.en.md) record the results of installation, coordinates, compatibility, limitations and comparisons. Leave the existing top view output as default until validation. |

## PC Test Results

I left 2026-12-23 with [Record of input of representative 5](../samples/phase25_ships.json) and [Test Procedures](../../pixelplanets/tools/tests/README.en.md#oblique-coordinates-and-free-rotation). The game is based on the top view 16 direction and you can select the four-wire 32 direction. ply2d is used for one free spin.

| Item | Check result |
|---|---|
| Coordinates and sizes | We compared the top view and line at the 24.7 · 25 · 22px and 96px expansion outputs of the base fighter 3. Corsair barrels and sockets were on the same side, and intentionally overturned sections failed inspection. |
| Free Spins | 5 ships All 0° 360° IEQA 9° The picture is different. The 245×107×74 section of the battleship opens with 6 column 13 row, 1,470×1, 391px. The phenomenon where the inner paint looked like a dot between the layers was reduced to the front of the cross. The small markings and grinding barrels of the battleship can be grouped according to the number of voxels. |
| Battle Sheet | In the top view 480 direction and in the dead line 960 direction, there was no emission except blank space, crop, normal alpha mismatch, and Hull. The maximum axial error of a four-wire socket calculated by GLB is 0.000106px. Godot identified 6,864 and 13,728 sockets respectively. |
| Lights and Flight | We moved the light source from the four ships to the up, down, left and right. The contrast-oriented 25,305 was matched and there was no change in brightness in the emission 8,264. We shot [Battle Example](../samples/phase25_battle.png) in two projections, each with an 60 frame. |
| Studio | The top view and the 9 files each matched CLI. We reopened the results in the Hangul/Blank Path and only moved the game files. After cancellation, we checked the original, previous cache and re-run. |
| Regression | Unit inspection 191 case, spacecraft specification 150 case, high quality GLB 30 ships, celestial body 12 case, star system position 122 case passed. Mobile realism and real first-time user observation are separate. |

In the same 9° request, [Free Spins](../samples/phase25_rotation.png) is represented as 9°, and [Game Sheet](../samples/phase25_sheet.png) uses the 11.25° space. The latter is a screen that turns on the socket and expands the base fighter size.

### Purpose

Windows · Radeon 8060 S · Godot 4.7.2 Compatibility · 1380×880 · Deactivate Vertical Synchronization. [Measurement Scripts](../../pixelplanets/tools/tests/ship_profile.gd) to 120 frames are prepared and measured twice for each 300 frame. The frame spacing is the time between the drawing completion signals. The first screen starts by reading the scene or cache, until the first drawing, and excludes GLB conversion time.

| Method | Configuration | The first ms | Medium ms | 95 Centigrade ms |
|---|---|---:|---:|---:|
| Top 16 | One ship. | 178~195 | 0.159~0.163 | 0.289~0.347 |
| Oblique 32 | One ship. | 178~185 | 0.142~0.144 | 0.203~0.236 |
| ply2d | One ship. | 309 Run / Rerun 2.6 | 0.137~0.167 | 0.295~0.306 |
| Top 16 | Same fighter as the 50. | 192~198 | 0.178~0.180 | 0.265~0.347 |
| Oblique 32 | Same fighter as the 50. | 197~207 | 0.175~0.186 | 0.298~0.341 |
| ply2d | Same fighter as the 50. | 11~12 | 1.171~1.206 | 1.279~1.799 |
| Top 16 | Representative 5 ships × 10 | 967~993 | 0.210 | 0.355~0.370 |
| Oblique 32 | Representative 5 ships × 10 | 994~1,012 | 0.211~0.213 | 0.323~0.328 |
| ply2d | Representative 5 ships × 10 | 33 | 1.335~1.340 | 1.539~1.555 |

Mixed 50 texture memory increases were top view 21.1 MiB, quadrant 42.2 MiB, and cross section 13.5 MiB. The sum of PNG in 5 is 653,290 · 1,335,891 · 130,083 bytes, respectively. One side only uses color, and both sheets also include normal/emission. These measurements do not include combat calculations or planetary background.
