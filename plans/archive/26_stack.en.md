# Phase 26 · Improving ply2d slices

[한국어](26_stack.md) · **English**

> This document is a measurement at the time of step 26. Currently, check out [Quality Settings and Game Scene Inspection](27_stack_polish.en.md) in step 27.

2026-12-23 Implementation and completion of PC inspection · [Plan index](../README.en.md) · [Stage 25](25_ply2d.en.md) · [Studio Usage](../../pixelplanets/README.en.md#free-rotation-and-game-sheets) · [Applying Games](../../pixelplanets/tools/ships/README.en.md#game-ready-slice-stacks)

**You can rotate the selected spaceship in Studio at any angle in the game.** The existing top view 16 direction and the line 32 direction are provided as is, and the default is top view. 3D The spacecraft and the 3D combat prototype were excluded from the scope of this change.

## Implementation Results

- [x] **26-1 · Cross-section and surface information** — Long axis of [Converter](../../shipkit/pixels/voxelize.mjs) is 144~256 voxel, pallet is up to 96 color. Stores normal, material, and self emission in the same location as the color of each layer. [Cache](../../shipkit/pixels/stack.py) is a format 2 and will be re-created if the file falls or hashes change.
- [x] **26-2 · Rotating and lighting**â€” [Godot Scene](../../pixelplanets/tools/ships/stack_sprite.gd) creates a mesh with no transparent margins by layer, and [Shader](../../pixelplanets/tools/ships/stack_lit.gdshader) rotates the position and surface orientation at the angle. We used two sides on one floor to reduce the side gap. You can change the light source to**L** in the preview.
- [x] **26-3 · Exporting for games**— [Studio](../../shipkit/studio_views/pixel.py)'s**Export game slices** and [CLI](../../shipkit/pixels/stack_pack.py)'s `pixel stack-pack` produce the same scene. You don't need the original GLB, cache, or Node.js in your game by putting projections and sockets in each scene. [Grouped](../../docs/06_output_format.en.md#2d-ship-slice-stacks)
- [x] **26-4 · Comparison of Battles**— [Battle Example](../../pixelplanets/examples/battle/make.py)'s `stack` mode uses slice stack only. `compare` The mode places the same ship in the same time and path. Switch to**Tab** to compare the rider, engine glow, and launch point. Only the slice stack spacecraft is drawn horizontally and vertically with the 2 spacecraft, then shrunk, and the lights are not applied twice when composited.
- [x] **26-5 · Regression and performance checking** — Recorded [Checking procedure](../../pixelplanets/tools/tests/README.en.md#oblique-coordinates-and-free-rotation) and below measurements.

## Capture Comparison

| Corsair Fighter 9° | The stern and engine 270° |
|---|---|
|![The cockpit with barrel at 9 degree](../samples/phase26_rotation.png) |![Two engines in the back.](../samples/phase26_engines.png) |

Compare with the [The same 9° screen as in step 25](../samples/phase25_rotation.png). Smaller letters and moving parts than voxels are still omitted.

| Slice stack | 32 direction |
|---|---|
|![Battle Start 1.8 slice stack](../samples/phase26_battle.png) |![The same oblique sheet.](../samples/phase26_oblique.png) |

## PC Test Results

- Passed the full unit test 194. In the path that contains Hangul and spaces, the Studio and CLI files were matched by 7, and the existing sheet and playback position were retained.
- 3 fraction 30 ships, 972 layer color and surface information occupy the same voxel. Of the filled voxels 2,947,998, the emission is 21,070. [Lighting Inspection](../../pixelplanets/tools/tests/stack_light_check.gd) passes through four 8 combinations of four directions and two light sources.
- In [Battle Inspection](../../pixelplanets/tools/tests/stack_game_check.gd), the 30 ships was contrasted with the socket coordinate 13,728 in the 32 direction of the oblique sheet. The maximum difference is within 0.00011px. This is the difference between the two projections and does not include the distance to the voxel surface. The example shows the 6 ships, and switching twice at the same time matches the pixels in the checked hull area.
- I created a new top view, slice stack, and comparison project in Python and ran it on Godot. If you re-create it in the same folder, it stops to protect your existing files.

### Purpose

Windows · Radeon 8060 S · Godot 4.7.2 Compatibility · 1380×880 · Deactivate Vertical Synchronization. [Measurement Code](../../pixelplanets/tools/tests/ship_profile.gd) places the representative 5 ships 10 times each. After preparing the 120 frame, the 300 frame was measured twice.

| Method | Frame spacing median | 95 Centigrade | Texture memory increase | 5 ships PNG Total |
|---|---:|---:|---:|---:|
| Top view of 16 | 0.153~0.175ms | 0.290~0.344ms | 21.1MiB | 653,290B |
| 32 direction | 0.196~0.235ms | 0.463~0.526ms | 42.2MiB | 1,335,891B |
| [25 Step Section](25_ply2d.en.md#purpose) | 1.335~1.340ms | 1.539~1.555ms | 13.5MiB | 130,083B |
| 26 stage slice stack | 0.671~0.675ms | 1.021~1.041ms | 41.3MiB | 579,978B |

The median of the slice stack has been reduced by about half over the Phase 25. On the other hand, the resolution and surface information have also increased texture memory usage. Each ship rotates separately, so the 50's draw calls are 50. This measurement is the cost of rotation at the preview scale. Excluding combat logic, background, light source and combat 2 spacecraft buffer. Mobile device performance has not been measured.
