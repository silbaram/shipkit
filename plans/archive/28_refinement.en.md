# Phase 28 · Ship generation and rotation quality

[한국어](28_refinement.md) · **English**

2026-12-23 Implementation and completion of PC inspection · [Plan index](../README.en.md) · [27 step by step screen and measurement](27_stack_polish.en.md)

Maintains existing seed and ship classes, quality selection and operation, 3D model, and top view/oblique sheet output protocol. Improves the creation result and repeat operation speed, and does not add new menus or ship classes.

## Steps and acceptance criteria

- [x] **28-1 Rotate** · Match Studio with the game's zooming scheme, and check the variation of the area seen when a small spacecraft rotates, matching barrel, 0° and 360°.
- [x] **28-2 Materials** · Adjusts the contrast between bright sheet metal overexposure and dark surface while maintaining by fraction paint. Test left and right illumination and emission independence.
- [x] **28-3 engine glow** · Rotate 3 fighter 225~315° to 1°. 1· 2 and 4 spacecraft inspect the center of each engine separately.
- [x] **28-4 Render** · Divide the floor with plenty of empty space to compare the area and the actual cost of GPU. Maintain existing scenes, sockets, transparency, and mesh sharing.
- [x] **28-5 Creation Time** · Reuse cross-sections of the same resolution when only changing scale. Checks for incorrect reuse and changes to existing output.
- [x] **28-6 Studio** · In the iterative task, keep the settings and selected orientation, and check the scale of the preview and export.
- [x] **28-7 Original Contrast** · Contrast external paint, left and right direction, center and socket in GLB and top view·slice stack of the same model.
- [x] **28-8 Integrated Inspection** · Compare all three fractions 30 ships, different seeds with the representative spaceship 5 ships, and proceed with the full unit inspection and actual Godot combat, 50 · 100 ships inspection.
- [x] **28-9 Moving, zooming** · Scans the small scale screen of the engine glow and 30 of the fighter that passes between pixels.
- [x] **28-10 Rendering Cost** · Reduce the overlap of the painted face while keeping the same screen, and re-measure the frame time of 50 and 100.
- [x] **28-11 Repeated Actions** · In Studio, rotate and switch sheets, repeat the export and check the end of the job, log, memory and scale cache.

## Rotation and material comparison

Same GLB, standard quality, 0.3m/px and 9° left light. [Combat view](../samples/phase28_battle.png) can also be checked.

| Stage 27 | Stage 28 |
|---|---|
|![Previously on Sovereign](../samples/phase28_sovereign_before.png) |![Improved Sovereign](../samples/phase28_sovereign.png) |
|![Prior to Corsair](../samples/phase27_standard.png) |![Corsair Improvement](../samples/phase28_corsair.png) |

[Studio Preview](../../pixelplanets/tools/ships/stack_view.gd) zooms into the 2 spaceship and onto the screen. Sprite sheets and markings retain their original resolution. Paused hulls are drawn again only when the settings change. If the display width or height of the hull buffer exceeds 2,048px, draw it to the 1 spaceship to limit its memory usage.

[Lighting](../../pixelplanets/tools/ships/stack_lit.gdshader) distinguishes the blue reflection from the shade at the bottom, depending on the orientation of the surface. On the bright exterior, we've reduced the diffuse light to show seams. Corsair’s metal reflections added a warm color. the Sovereign Fighters Comparison Screen 620×400 Space Zone RGB One of the channels. 255 The Reached Pixel 5,886 Dog 229 Reduced to dog. The lighting and the way it shrinks are the same thing.

[Rotate Inspection](../../pixelplanets/tools/tests/stack_turn_check.gd) rotates by 1° from the game's 1 spacecraft to 0~360° and adds up the pixel's opacity. We compared the area differences between adjacent angles. It also includes changes in shape depending on the actual angle, so it is used as an auxiliary indicator to determine rotational stability.

| fighter | Phase 27 Area Difference 95 Centigrade | Phase 28 Area Difference 95 Centigrade |
|---|---:|---:|
| Vanguard | 6.00px² | 2.76px² |
| Corsair | 4.00px² | 2.51px² |
| Sovereign | 5.00px² | 2.25px² |

All three spacecraft match 0° and 360°. Fixed a decrease in brightness on 227° and 313° when viewed from Sovereign as 4 spacecraft. After expanding the inspection range to the actual Studio window, the 187 out of 728 on the 1 spacecraft was below the brightness standard. The bright spot in the internal buffer was dispersed to adjacent pixels during the shrinking process.

A small spaceship aligns the center of the auxiliary light with the center of the pixel on the final screen. The socket and launch position remain the same. Turn off the directional light and make sure that the brightest channel in the nozzle-centric 3×3 area exceeds 0.53. 8 nozzle × 91 angle × 3 magnification, [Game Scenes](../../pixelplanets/tools/tests/stack_fleet_check.gd) and [Preview after zooming](../../pixelplanets/tools/tests/stack_turn_check.gd) each passed 2,184 cases. Left and right lights and emission independence 8 were also passed.

### Movement and zoom

0.5· From 1 · 1.2 · 1.44 · 1.728 · 2 · 2.48832 · 4 spacecraft Spinning simultaneously. Spaceship Central City Pixel Imam Moved. The brightness drop that was not seen in the stop test was reproduced in Vanguard 226° · 311°, Corsair 233°, and Sovereign 315°. The processing to fit one pixel on the final screen was maintained to the magnification of the auxiliary light. The threshold on the move has been reduced to **5,824 out of 4 cases 0 cases**. I have passed the 2,184 stop test.

## Fleet performance

[Calculate Display Area](../../shipkit/pixels/stack_geometry.py) excludes areas that are obscured from all horizontal rotation angles. Check if the two sides of each floor are hidden directly above the top. If less than an 1.5 voxel per pixel, divide the empty space into smaller pieces. On a small ship, put weights on the side that reduces the number of squares.

Windows · Radeon 8060 S · Godot 4.7.2 Compatibility · 1920×1080 · 2 spacecraft · Unsynchronized vertically. 28-8 and 28-10 are running on the same device. This is the frame spacing measured 2 times for each 300 frame after preheating the 120 frame. [Measurement Code](../../pixelplanets/tools/tests/stack_fleet_check.gd) does not include the background and combat logic.

| Standard Quality | 28-8 Median | 28-10 Median | 28-10 95 Centigrade | draw calls |
|---|---:|---:|---:|---:|
| Mixed 50 ships | 1.223~1.265ms | 0.942~0.943ms | 1.370~1.401ms | 50 |
| Mixed 100 ships | 2.119~2.215ms | 1.733~1.778ms | 2.268~2.269ms | 100 |
| Battleship 50 | 3.760~4.365ms | 2.806~2.876ms | 3.443~3.477ms | 50 |
| Battleship 100 | 8.175~8.193ms | 5.234~5.351ms | 5.798~5.992ms | 100 |

On the average of the two rounds, the 100 ships frame time was reduced from about 19% in the mix to about 35% in the battleship. Compared to the entire square by layer, 30's drawing area has been reduced by 60.42%. 28-8 The total of the 30 scene files was increased from 169,621 byte to 231,280 byte, with the contrast split squares stretched from 5,142 to 8,426. The color and surface of PNG 60 are intact.

The initial 2 spacecraft inspection differed in whether the configuration pixel 240 was opaque. With the addition of 1 and 4 spacecraft inspections, the 1 spacecraft Corsair battleship's 0° has also lost an internal pixel. When shaders interpolate the UVs of each square separately, they were asked to pick different texture pixels at the border.

All squares reverse the same layer coordinates in the screen pixel and read colors and surfaces in the same position. On the 0.25's Corsair fighter plane 313.31° on the move, a pixel of color was changed to reflect the screen resolution on the width overlapping square edges when zoomed out. [Contrast with original mesh](../../pixelplanets/tools/tests/stack_regions_check.gd) One stop 2,430 and move 4,860, the color and transparency of the total **7,290 Chapter** all matched. Mobile device performance needs to be checked separately.

## Generation and usability

- [Cache](../../shipkit/pixels/stack.py) reuses a cross-section when the original and external paint, quality, fraction, and actual voxel resolution are the same. Saves independent files at scale. Existing caches in step 27 will be copied to a separate folder. If the split criteria of the Phase 28 cache are different, the two images will be retained and only the display area information will be updated.
- Corsair Fighters Standard Quality 0.3 → 0.15m/px Esperanza 144×101×48 Same. 3 was the median, 0.15m/px was the new generation 577ms, and the cross-section reuse 19ms. The newly created result and two images and the configuration file matched. The resolution-changing boundaries and broken caches were included in the reproducibility check.
- [Studio](../../shipkit/studio_views/pixel.py) preserves the top view and the number of diagonals in the same operation. After closing in 9°, the oblique sheet displays 11.25°, and reopening restores 9°. If you select a different column, it starts in the selected direction. The wrong scale is notified before asking for a save location.

### Repeated jobs and caching

- Free rotation does not create a working directory in the sheet storage folder. Free spins and slice stack export the diagnostic logs of each task `out/pixel/stack_logs/` Imprint Studio After reading the results, just clean up the log. The cancellation/failure log remains after the retry. I don't want to delete the old log.
- In the [Repeat Check](../../tests/check_stack_stability.py), we created the top view and oblique sheet of Corsair fighters, then alternately applied the 0.30 · 0.15 · 0.45m/px. Godot Open the window 30 times, switch sheets each time, rotate them by 1°, and close them. The game has also been released 6. Each time it ended, there was no completed task, process object, or success log left.
- Both 3 and 30 were Tk images 5 and standby timer 0. On Windows running, Studio's dedicated memory and handle were measured about 278 every 0.35 seconds. The dedicated memory was the 27.21~27.36 MiB and the handle was the 227~229. The graphics memory of the separate process Godot is excluded from this number.
- Even if we increased the scale cache of the same model from 1 to 61, both PNGs were the same and the original settings remained. The 10 median was 5.0 → 7.3ms, and 5.9 → 26.1ms until it was confirmed that there was no other resolution cache. The latter loops candidates within the same model, so that the scale is longer. Node.js Except for the transition time.

## Code review fixes

- The first mesh was reused for battleships with different split information and scale because [Scene Mesh Share](../../pixelplanets/tools/ships/stack_sprite.gd) uses the same texture. Fixed an issue where the bounding box width of the scene, which was changed to two spaceships, stayed in 275.47px and turned to 550.94px. Use weak references to prevent textures from catching the finished mesh.
- If the exit code in [Free Spins](../../shipkit/pixels/stack.py) is 0 but the last angle is missing or the number is invalid, it will be treated as a failure. Studio maintains the existing angle and leaves a diagnostic log and retry button.
- If the original scale does not match the voxel density of the old cache, it will not be reused even if it coincides with the new scale. Excludes incomplete settings that record only one value in length and resolution.
- We unified the JSON field sequence of newly created caches and upgraded caches. CEO Message 5 ships. 0.3 · 0.300001 · 0.15m/px Convert configuration files, two images, license file total 60 Matched by the byte with the result the dog created. In 0.15m/px, the change in resolution and the battleship have re-calculated the cross-section.

## Integration review

- Passed 207 full unit inspection. In the first implementation of the Phase 28, we also passed the ship class specification 150, the `game` and `hi` build of the additional seed fighter 3, and the 6 to bring back.
- In the Phase 27 cache, the initial operation was sometimes a scale change. If you switch to 0.15m/px without opening the existing 0.3m/px, it will be reused without calling Node.js. Ignore the cache if the number of layers in the area and square coordinates, resolutions and density do not match.
- Keep the exact angle when converting the same GLB to the first sheet or changing the number of directions. 37.25° to 16 direction is 2, and 32 direction is 3. If you go directly to the next column and return, it opens with the angle of the corresponding column.
- PC has seen the transition of lighting, Sovereign fighter preview, and 30 ships combat with Compatibility, Mobile, and Forward+. All three renderers have passed socket contrast and screen restoration checks. Used for testing. CLI Re-exported Game Files 94 The dogs all agreed.
- In the 30 and 3 fighter jets, contrasted GLB with the top view·oblique sheet 66 gun and slice stack socket. The existing 30's color and surface PNG 60's were matched by steps 27 and byte units.
- The conversion of the representative 5 ships, the angle preview, the direction of the Corsair barrel, and the matching of the Studio · CLI export 7 files was confirmed. The 30 socket 13,728 gun for combat comparison is less than the maximum error 0.00011px, and switching to **Tab** twice restores the original screen.
- [How to run the scan](../../pixelplanets/tools/tests/README.en.md#slice-lighting-and-combat-comparisons) · [Output Format](../../docs/06_output_format.en.md) · [Studio Usage](../../pixelplanets/README.en.md#free-rotation-and-game-sheets)
