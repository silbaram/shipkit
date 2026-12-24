# Phase 20 · Ship visibility at a distance

[한국어](20_ship_visibility.md) · **English**

**2026-12-21 · 20-1~20-5 implementation and PC verification completed** · [The whole plan.](../development_plan.en.md) · [Step by step table](../README.en.md)

| Commit implementation | Scope | Main changes |
|---|---|---|
| `d620bc8` | 20-1, 20-2 | Select a small spot and adjust the brightness according to the camera distance |
| `abc43f9` | 20-3 | Add the by-faction auxiliary light to the stern engine socket and modify the calculation of size based on screen axes reversal |
| `12650f5` | 20-3~20-5 | Improve the markings of steering ships and dense fleets, and add a regress test for visibility |

## Objectives and Comparison

The test flight and fleet battle were compared based on the `6b6cbcb`'s basic star system and the combat seed 1. The goal was to quickly distinguish the position of the spacecraft from the Pia, and to maintain the nebulae, the main stars and planets in close flight. Spaceship creation, lighting direction, combat figures and command coordinates remained intact.

- In 1280×720 and `fighter_01`, in the rear 300m, the difference from the background is 9×4 pixels. Spaceship Center 92×92 Pixels have a bright spot 17 There was a dog. The marking radius. 8.6 Existing 7 Bigger than. Turn off the far mesh and measure the same size.
- 25 In the 25 Fleet Battle, if the camera was bitten from the 1,400m focus, the 22 ships out of the 25 was less than the 8 screen unit with different enemy markers and center spacing. It is necessary to cut the stars and overlap them separately.

## Implementation sequence

| Phase | Task | What to check |
|---|---|---|
| 20-1 | Adjust the brightness difference to approximately 75%, leaving about half of the small spot on the background | The position of the stars does not change depending on the time, and the nebular and major stars and skylights are maintained. |
| 20-2 | The farther the camera is, the more attenuated the spot stars are. | The zoom transition is smooth and does not mix when turning off the observation menu or background. |
| 20-3 | Distant emission of actual engine position and small spacecraft identification reinforcement | Protect the stern direction and light options and do not cover the steering ship with marks. |
| 20-4 | A dense fleet of markings | Choose between enemy and ally, select targets, and attack targets, and choose and command from the actual position of the spacecraft. |
| 20-5 | Basic prototype renewal and integration validation | At the same time, compare before and after adjustments and verify the existing generators, observation screens, and combat restarts. |

## How to test

The test flights are 100 · 300 · 600m, and the fleet battle is 350 · 700 · 1,400m to 1280×720. 1920×1080 Confirmed. The distance to the camera's focus and the distance to the star. Only the background of the front and rear screen is measured separately to count the brightness of 100/255 or higher and the connection area of 1~12 pixels. 1080 p corrects the area in the same sphere. The number of points is a background congestion chart indicator and the actual user discovery rate needs to be verified separately.

## Application Results

- **20-1** · Select a brighter, neutral color isolation point at [Sky Shader](../../backdrop/skybox_faces.gdshader) and leave about half of the original Texel coordinates. Select before interpolation, so that the same point is not re-imposed with the screen movement. Keep original PNG and a cube map for ambient lighting.
- **20-2** · [Camera distance handling](../../godot/prototype/main.gd) gently lowers the brightness coefficient from 0.75 to 0.55 from Test Flight 120~650m and Tactical Screen 350~1,600m. In menus and celestial body observations, unfilter. The background that does not use the star color effect during the external background also retains the existing display.
- **20-3** The [Australasia](../../godot/examples/ship_lights.gd) uses an engine socket and an existing light MultiMesh. Fixed a pixel-size calculation of the Y-axis reversing the renderer. The control spacecraft will appear in brackets on the outer edge of the 18 when the radius of the plane is lowered, and the center of the spacecraft will be visible.
- **20-4** · [Tactical Marker](../../godot/prototype/overlay.gd) indicates a spacecraft with a radius less than 10. [Bind the neighbors on the same side](../../godot/prototype/ui/contact_groups.gd) Draw individual location points and total quantity. 1,400m's enemy 25 is represented by points and `×25`. If you place a mouse on one of them or direct an attack, the quantity remains. If you select multiple, the selection and the total number are displayed together.
- **20-5** · Maintained separate work files with existing spacecraft and updated local default `proto` script and shader 6. In the 30 ships separate bundle and the 60 ships basic prototype, test flight, observation and return, and fleet battle restart were checked.

## PC Test results

Godot 4.7.2 In Forward+, we measured the background's bright spot. The test flight is 92×92 pixels around the center of the spacecraft, and the tactical screen is based on 720 p in the horizontal band of the 310~609 row. Since the measurement range of the two scenes is different, compare the before and after of the same row.

| Scene | by 720P → After | by 1080P → After |
|---|---:|---:|
| Test flight 100m | 17 → 7 | 20 → 8 |
| Test flight 300m | 17 → 7 | 20 → 6 |
| Test flight 600m | 17 → 3 | 20 → 4 |
| fleet battle 350m | 858 → 315 | 1,003 → 376 |
| fleet battle 700m | 858 → 296 | 1,003 → 346 |
| fleet battle 1,400m | 858 → 178 | 1,003 → 225 |

720 p test flight 300m, with the exception of UI, increased the range of 20/255 and light from 9×4 to 13×7 pixels, which differed over the background and RGB one channel. The [Positivity Test](../../tests/check_visibility.gd) is an engine-assisted light that allows the blue channel to identify pixels that are brighter than 0.08. There were forward+ 40, 0, PC mobile 40, 0, and compatibility 18 and 0. You can run the same test with [Reproduction command](../../docs/09_quality.en.md#testing-in-godot).

Python tests 85 and ship class tests 150 have passed. The game and hi each passed the re-import of 30, and the fleet list, with the exception of GLB ·blueprint and reference textures, matched the existing bundle. Long-range 60s, missiles and observational perimeter tests were also passed. The Corsair victory, 210 seconds, and weapon-specific tally of the Seed 7 automatic battle were the same as the 19 stage record.

The local post-war comparison screen opens in `out/phase20/compare.html`. `out/visibility_review/` with 19 stage capture and `out/phase20/` with 20 stage capture. Mobile performance and user discovery rates were not measured.
