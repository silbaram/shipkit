# Phase 27 · Slice quality and usability in games

[한국어](27_stack_polish.md) · **English**

2026-12-23 Implementation and completion of PC inspection · [Plan index](../README.en.md) · [Stage 26](26_stack.en.md) · [Studio Usage](../../pixelplanets/README.en.md#free-rotation-and-game-sheets) · [Test Reproduction](../../pixelplanets/tools/tests/README.en.md#slice-lighting-and-combat-comparisons)

**Place the same ship in the game with the size and paint that you saw in the preview.** Maintains the existing top view 16 direction and diagonal 32 direction. The basic quality is standard.

## Implementation sequence

- [x] **27-1 · Error correction** — Save [Original Identification](../../shipkit/pixels/stack_source.py) on a new sheet. Reconnect the renamed GLB, and block comparisons if the same name changes the original or external paint. The scale selected by [Studio](../../shipkit/studio_views/pixel.py) is used in the preview and export, and the Result button opens the folder you just saved. The entire section was synthesized, applying the target color and transparency only once, and enhancing the emission of the small engine.
- [x] **27-2 · Check game size**— Select a window to match the game magnification from [Free Spins](../../pixelplanets/tools/ships/stack_view.gd) to**1·2·4**and**F**. **R**is the automatic rotation,**B**is the background, and**Space** is the switching between the linked top view·oblique sheet and slice stack. Sheets of different scales also fit the same actual length.
- [x] **27-3 · Quality Selection** — Added lightweight, standard, high quality, and exhibition settings to [Converter](../../shipkit/pixels/stack.py). The cache format 3 is separated by source, quality, scale, and by fraction. The quality changed in the preview is also used for exporting slice stacks for games.
- [x] **27-4 · faction material** — The [Shader](../../pixelplanets/tools/ships/stack_lit.gdshader) applies cold metal and wide reflections to the Vanguard, a warm paint and amber engine to Corsair, and a pearlwhite and gold trim to the Sovereign. The new GLB contains action information. The previous Shipkit spacecraft reads the blueprint next to it and uses neutral material without any information.
- [x] **27-5 · Fleet Performance** — [Game Scenes](../../pixelplanets/tools/ships/stack_sprite.gd) shares the same Atlas mesh. Rotations and colors remain per ship, only adding synthetic work when the color or transparency changes.
- [x] **27-6 · Regression check** — Studio and CLI export, existing sheet compatibility, game 30 and 50 · 100 load, and real-world screen inspection are completed.

## Quality comparison

The Corsair `fighter_02` is the same size as the 9°. The file size in the image below is the sum of the two colors and surface PNGs you put into the game. The length of the game is set by all four 0.3m/px Medicine 25px Purpose

| Light weight · 32 floor · 66,038 B | Standard · 48 Floor · 140,445 B |
|---|---|
|![Lightweight](../samples/phase27_low.png) |![Standard](../samples/phase27_standard.png) |
| High quality · 63 floor · 241,403 B | Exhibition use · 84 floor · 510,930 B |
|![High quality](../samples/phase27_high.png) |![Exhibitions](../samples/phase27_showcase.png) |

For display, you can see the fine lines of the emblem and barrel above the fuselage. See also [View of the battleship in the 1 spaceship on a planetary background.](../samples/phase27_game_scale.png) and [Real Battle Comparison Screen](../samples/phase27_battle.png).

## PC Test Results

- Passed the full unit test 196. The 3D verification of the all three action fighter 3s was passed, and the action was retained in the game scene even if the GLBs with the texture were moved to a different name.
- The original match was in the 30 top view and new oblique sheet total 90. The previous sheet contrasts the socket relative position, so there is a limit to distinguishing between different paints that do not have a socket or have the same layout.
- Studio matched CLI with high quality and 7 files exported after selecting 0.15m/px. The existing oblique sheet and selections were retained, and the resulting buttons opened a new slice stack folder.
- Passed [The 8 light.](../../pixelplanets/tools/tests/stack_light_check.gd) and [30 Socket coordinates of the ships 13,728 Gun](../../pixelplanets/tools/tests/stack_game_check.gd). The maximum difference between an oblique sheet is within 0.00011px. Switch twice at the same point, and then the hull matches.
- The 3 aircraft was rotated up to 225~315° by 1°, and the 1 and 2 spacecraft were able to see the engine's surroundings. All 546s have bright pixels. I checked the translucency on the 2,052 hull pixel, and if it was completely hidden, it was 0, which again matched the original image.

## Phases 25–27 review and fixes

- In [Sheet Conversion](../../shipkit/pixels/ships.py), check the files that the entire input model refers to first. One output PNG preserves the original even if it overlaps the external texture of the other. Damaged GLB displays an error before conversion.
- In [Slice Stack Cache](../../shipkit/pixels/stack.py), both PNGs verify metadata such as scale, quality, sockets, and layer-by-layer boundaries. The previous cache is re-created.
- [Original Contrast](../../shipkit/pixels/stack_source.py) executes even with cache. If you have a linked sheet, the Studio and CLI game export also checks the file and socket coordinates of all four-wire directions.
- In [Battle Comparison](../../pixelplanets/examples/battle/battle.gd), contrast the original identifier for the new group. We tested each with a different spacecraft of the same name, a wrong identifier, a damaged list, and a group with only one identifier. When there was no matching ship, they all turned off the comparison and kept the slice stack battle.

After modification, the entire unit passed 199 test. I contrasted the existing top view and post-correction oblique sheet 120 with the GLB of the 30. The Studio and CLI export results were 7 matches. In the new project, the maximum error of one socket 13,728 was less than 0.00011px, and the difference between the post-fix combat screen taken at the same time and the two restored screens in **Tab** was 0. The lighting 8 case, engine 546 frame and 50 · 100 ships inspection also passed.

## Fleet performance

Windows · Radeon 8060 S · Godot 4.7.2 Compatibility · Deactivate Vertical Synchronization. [Measurement Code](../../pixelplanets/tools/tests/stack_fleet_check.gd) places a standard quality game scene in the 1920×1080 buffer as an 2 spacecraft and rotates under one directional light. This is the frame spacing measured twice for each 300 frame after 120 frame preparation.

| Configuration | Number of meshes after sharing | Median | 95 Centigrade | draw calls |
|---|---:|---:|---:|---:|
| 30 mixed 50 ships | 30 | 1.485~1.503ms | 1.884~2.052ms | 50 |
| 30 mixed 100 ships | 30 | 2.468~2.484ms | 2.982~3.055ms | 100 |
| Battleship One Type 50 ships | 1 | 5.790~6.232ms | 6.516~6.693ms | 50 |
| Battleship One Type 100 ships | 1 | 11.856~11.878ms | 12.551~12.694ms | 100 |

The median of the mixed 100 ships was 3.137~3.197ms, and the draw calls were 200. There was no pixel difference in the battle examples of the same time after applying conditional synthesis. In a separate preview check, such as step 26, the median of the mixed 50 ships was 0.682~0.731ms. This value and the table above differ in magnification and light source conditions. Battle logic, background and mobile device performance are not included in the above measurements.
