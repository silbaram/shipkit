# Phase 16 · Star and planet detail

[한국어](16_celestial_detail.md) · **English**

[Development plan](../development_plan.en.md) · [celestial body design standard](../../design_system/05_celestial.en.md)

2026-12-21 · Implemented from 16-1 to 16-22 and completed PC verification

The standard is `60ac6fb`'s basic sky and fighter test flight. At 1280×720, the gas planet is about 154px in diameter and 46px in moon. When the original image was changed to two spaceship resolutions, the brown broad side and circular spots remained. Build a structure that is read from the main street first.

| Phase | Task | How to check |
|---|---|---|
| 16-1 | celestial body design criteria and seed rules | Same seed regeneration, check the difference between different seeds |
| 16-2 | Color temperature and brightness of the background star, size | Nebula and star position preservation, fine rotation comparison |
| 16-3 | Photosphere, redness and corona of stars | Bright center of flight distance, close edge |
| 16-4 | Cloud Bands and Storms of Gas Planet | Make sure the band is connected around the storm. |
| 16-5 | Terrain and atmosphere of a terrestrial planet | Shallow seas, coastlines, clouds and shadows |
| 16-6 | the Moon ’s Basin | Border and Inner Contrast Direction, Size Distribution |
| 16-7 | Sphere rotation, Cloud movement, Distance-by-distance expression | Point Shift, Resize, Click Area, Existing Background Compatible |
| 16-8 | PC Integration tests | Before and after capture of the same composition, 100 ships benchmark, automatic inspection |
| 16-9 | celestial body Time and speed control | 0.5, 1, 2, and Spacebar stop. |
| 16-10 | rotation axial and moon orbit | Keep first draft, return original position after 20 minutes |
| 16-11 | Wind and Storm | Difference between the speed of the cloud and the center of the storm by seed and internal rotation |
| 16-12 | Star Activity | Make sure the photosphere flow and the height of the red fever varies with time. |
| 16-13 | Earth-like planets day and night | Nautical reflectors and coastal lights, make polar aurora from both sides |
| 16-14 | Gas Planetary Rings | Align with the equator, cover back and forth, and check both ends when approaching the shadow |
| 16-15 | asteroid belt | Display count by distance, batch reproduction, 100 ships measurement |
| 16-16 | Japanese and lunar | Turn on the shadow at the alignment point and compare the brightness of the string indicator |
| 16-17 | Celestial body access and tracking camera | Front deceleration, moving along the surface, directional switching and camera covering |
| 16-18 | Transitioning pixel art by distance | Pixel art is a stage changer. |
| 16-19 | Lighting of a spaceship | Direct sunlight, anti-shadows and shades, restore when background is off |
| 16-20 | Express Atmosphere | Check the blue light and oars, square boundary of the melee horizon |
| 16-21 | Asteroid Diversity | Individual rotations, shapes, and rock patterns fixed to the surface |
| 16-22 | Stabilization by background | PC Micro-rotation and stop screen measurement of three renderers |

Mobile performance and existing first-use observations continue to be managed by [Existing Checklist](../development_plan.en.md#device-tests).

## 16-17~16-22 Result

[Scene Inspection](../../tests/check_backdrop.gd) passed from the background to PC, Forward+ to Seed `eclipse-16` and the existing external background. The Python 53 test also passed. The following post-war comparisons used the same basic fleet and seed of the 16-16 and 16-22.

- **Close-up flight** · Earth-like planets above the surface 130m the U S Navy 70m 6 Moved vertically to the surface for seconds. It was on the inside of 290.12m. After the improvement, it slowed from 32.07m above the surface to 0.06m at a super-speed. You can move to the side, and when you come back, the limit is off. 3,800m When asked to zoom back through the planet, the camera stopped in front of a nearby surface. Landing damage was not included in the range of implementation.
- **Pixel art phase transition** If the Earth-like planet changes its screen diameter from 255.98px to 256.02px, the surface grid will change from 64 to 128. The absolute value of the pixel-specific brightness difference was averaged in the central 200×200 region of the screen at the same time. In Forward+, the standard 0~255 is reduced from 12.7354 to 0.0246. After the upgrade, Mobile was 0.0276 and Compatibility was 0.0261. The 16~512's six lattice steps and the external stop figure were retained.
- **Lighting and atmosphere** · The direct sunlight of the test flight follows the direction of the star seen from the spacecraft under control. One of the strongest celestial body reflectors is applied to the scene and the ambient light is calibrated to distinguish the hull from the shade. The horizontal line of the terrestrial planet appears blue and orange, depending on its atmospheric thickness and star orientation. Turning the background off or switching to Fleet Battle will return to the existing directional light.
- **asteroid belt** · [Dedicated Shader](../../backdrop/asteroid.gdshader) changes the contours, rotational axis and speed, and mineral pattern of each stone in one mesh. Place an 320 dog at once and omit very small stones in sight. The same stone was tracked in 0, 12 and 960 seconds.
- **Starlight** · Retraced the existing 477 positions of PC Compatibility in the following ways: 25% Darker stars have been reduced from 6 to 0, and all existing 477s have maintained their initial luminosity standards. Select the sample again on the new screen 483 The Dog 's 1 Dog 25% It's dark, and it's dimming. 10 It was. Forward+ has 0 of 394 and Mobile has 0 of 396. All three renderers remained stationary, with no change in brightness.
- **Battle Impact** · Seed 3, 25 vs. 25, Combat 8, Celestial body 2 in both editions 2 Min 58 sec Vanguard and Sovereign 6s survived. Both by ship class fire and damage, weapon-specific hit damage, and remaining spaceship status matched.

## 16-9~16-16 Result

- Added [Calculate common time](../../backdrop/sky_system.gd) and reduced the default rotation speed to half of 16-8. The rotation period is 210 seconds, the gas planet 320 seconds, the terrestrial planet 480 seconds, and the moon 1,200 seconds. In the game menu, adjust the celestial body speed separately. Set the celestial body time to 0 each time you start a battle or test flight.
- The center of the great storm was stored by seed, connecting the rotation inside the storm with the outer cloud band. Earth-like planets move in a cloud at an 384 second cycle. The light of the night covers the clouds and ice. Stars calculate the change in photosphere flow and redness at the same time.
- The closer the ring is to the planet, the faster the width of the screen takes up. We calculated the apparent size of the sphere, including the outer ring, so that both ends were not cut as close as possible. Place the asteroid 320s in large order and do not draw stones smaller than about 1.3 pixels. I'm not involved in clicks and conflicts.
- The moon is orbital motion every 20 minutes. In about 57.5 seconds, the star is aligned to the opposite side in 657.5 seconds. The shadow depends on the position and size of the celestial body at each point, even before and after alignment. [Game Scene Check](../../tests/check_backdrop.gd) compares the brightness of an indicator by turning off the shadow at the same time and position. When the camera is angled, it is measured around the point of the surface towards the light.
- Python test 53 has passed. PC's Forward+, Mobile+, Compatibility, and Forward+ examined other seed and existing external background. The celestial body has been checked to stop and resume, shift the point, uncheck when turning the background, position of the moon behind one wheel, and number of distance indications of the asteroid belt. The existing external picture remains stationary.
- Seed 3 executed 25 vs. 25 automatic combat at 8 speed. 16-8 and 16-16's win-lose, survival spacecraft, shooting and damage records matched. The 16-16's celestial body speed was set by the 2 spacecraft. Both editions left Vanguard and Sovereign 6 in the game time of 2 and 58.

## 16-1~16-8 Result

- [Create a surface](../../backdrop/surfaces.py) and [Render](../../backdrop/celestial.gdshader) are separated. The basic sky and the position of your celestial body were maintained. Change the distribution of terrain, clouds, storms, collision craters, and plasma with `--body-seed`. The basic data sheet 4 takes up about 5.3 MB.
- The gas planets reduced the repeated concentric center at the center of the storm and adjusted the surrounding band to bend inward. The star reduced the outer circumference of the 8 radius to the 5.2 spacecraft. Earth-like planets differ in the cycle of the clouds from the Earth, and moons calculate contrast around the periphery of the crater.
- [Godot Scene Inspection](../../tests/check_backdrop.gd) passed the base background, another seed `eclipse-16`, and an existing external group. Four celestial bodies identified the selected area by firing rays at the center and the 90% and 115% direction of the radius. I moved the camera to check the six phases of the 16~512px and the sky off and on. If you proceed for 12 seconds at a fixed point, the central 200×200 area of the new celestial body will be different, and the existing image will remain the same.
- 52 tests, including [Python Validation](../../tests/test_backdrop.py), and 30 ships tests were passed by ship class base model 3. The fighter, frigate, and miner's seed 1 were created with two profiles and brought back the 6. GLB·Blueprint and texture 26 matches the 15 step result in bytes.

## PC Measurement

### Comparison between 16-16 and 16-22

On Windows, Godot 4.7.2, Radeon 8060 S, Forward+ Vulkan, and 1280×720, we switched off vertical synchronization and MSAA, placing 100 in the same 30 class. It turned on the light, shadow, far mesh, background and used 1 seconds for each section and 4 seconds for measurement. The order of measurements is Benchmark 6 → 5 → 5 → 6, followed by 5 → 6 → 6 It's 5. Each of the four rounds, including all of the rounds, was arithmetically averaged, with an P95 average.

| Section | 16-16 Average ms | 16-22 Average ms | 16-16 P95 ms | 16-22 P95 ms | GPU Before and After MS | Draw calls before and after average |
|---|---:|---:|---:|---:|---|---|
| far | 0.745 | 0.830 | 1.095 | 1.218 | 0.298 → 0.303 | 166 → 166 |
| mid | 0.940 | 1.100 | 1.268 | 1.595 | 0.355 → 0.403 | 301.25 → 301.75 |
| near | 1.115 | 1.185 | 1.525 | 1.718 | 0.395 → 0.413 | 488.75 → 488.25 |
| inside | 0.945 | 0.970 | 1.240 | 1.320 | 0.348 → 0.360 | 403 → 402.5 |

The average frame time was increased by 0.025~0.160ms and P95 by 0.080~0.328ms. The medium-range averages ranged from 16-16 to 0.73~1.13ms and from 16-22 to 0.89~1.60ms. The average range of triangle count is about 75,219 out of 72,741. Fleet measurements include common rendering changes. The cost of access assistance and hull lighting for test flights is excluded from this figure.

### Comparison between 16-8 and 16-16

With Windows, Godot 4.7.2, Radeon 8060 S, Forward+ Vulkan, 1280×720, and MSAA turned off, 100 was deployed in the same 30 class. Light, shadow, and far mesh. Measure 1 seconds, measure 4 seconds. After adjusting the asteroid belt display range, it was measured in Benchmark 5 → 4 → 4 → 5 order. Two rounds of each board were averaged.

| Section | 16-8 Average ms | 16-16 Average ms | 16-8 P95 ms | 16-16 P95 ms | 16-16 GPU ms | Draw calls before and after average |
|---|---:|---:|---:|---:|---:|---|
| far | 0.605 | 0.570 | 0.830 | 0.780 | 0.270 | 165 → 166 |
| mid | 0.725 | 0.740 | 0.960 | 0.965 | 0.310 | 300 → 301 |
| near | 0.835 | 0.855 | 1.060 | 1.095 | 0.330 | 488.5 → 488 |
| inside | 0.765 | 0.760 | 0.980 | 0.965 | 0.320 | 403.5 → 403 |

The average difference 0.035 ~ +0.020ms, P95 Difference is 0.050 ~ +0.035ms It was. At a distance, the triangle count was increased from 16-8's 67,002 to a draft 78,522 that marked the entire asteroid. The small stones were dropped to an average of 72,762. The frame time has a reciprocal difference, making it difficult to apply this difference to other devices.

### Comparison of First Background and 16-8

Windows, Godot 4.7.2, Radeon 8060 S, Forward+ Vulkan, 1280×720, MSAA off with vertical synchronization. The same `game` 30 100 was positioned and cast into the shadow/fire/far mesh/background. Measure 1 seconds, measure 4 seconds. After the final starlight correction, the average of each round and P95 were alternated twice in the new and old order. The benchmark for `60ac6fb` is 3. It is a short measurement in PC and does not guarantee device-specific performance.

| Section | Previous Average ms | The current average ms | Previous P95 ms | Current P95 ms | Current GPU ms | Draw calls before and after average |
|---|---:|---:|---:|---:|---:|---|
| far | 0.600 | 0.625 | 0.935 | 0.955 | 0.275 | 165 → 165 |
| mid | 0.705 | 0.720 | 0.925 | 0.960 | 0.310 | 300 → 300 |
| near | 0.860 | 0.885 | 1.075 | 1.190 | 0.340 | 488.5 → 488.5 |
| inside | 0.730 | 0.750 | 0.920 | 0.965 | 0.320 | 403 → 403 |

The average frame time increased by 0.015~0.025ms over the interval. P95 The increase was the largest in near-field 0.115ms. During the initial adjustment, there is also a rotation with an average difference of up to 0.135ms, making it difficult to interpret small differences at a definite cost.

### Brightness of the background star

At the time of the flight, the spacecraft, dust and celestial body were hidden and the 640×400 region was examined. First Light 100/255 Select an abnormal and isolated point based on the screen center 0.25 Pixels 1 I turned the camera to pixels. The brightest pixels in the 5×5 around each point are tracked to a point that is more than 25% lower than the first. Depending on the renderer and calibration, the star above the standard is different, so the sample does not correspond one-to-one.

| PC Renderer | Previous | Current | The Current Brightness Decreased Central Value0~255) |
|---|---:|---:|---:|
| Forward+ | 0 / 401 | 0 / 394 | 13 |
| Mobile | Unmeasured | 0 / 396 | 13 |
| Compatibility | 125 / 320 | 6 / 477 | 11 |

The remaining brightness fluctuations in Compatibility are those that can also be found at different points and in mobile hands. The results of running the Mobile renderer on the PC are distinct from cell phone measurements.

## Redo

In the repository root, we ran Python with `bpy` and NumPy, Godot and 4.7.2. `out/game` is the basic 30 group. Other seeds use a separate folder with `proto` attached to `--body-seed eclipse-16`. Existing external images create a project with `--backdrop` and add `--legacy` after `--flight=fighter_01` in the Scan command.

```powershell
python -m unittest discover -s tests
python shipkit.py proto --pack out/game --out out/phase16/approach
godot --headless --import --path out/phase16/approach
$check = (Resolve-Path tests/check_backdrop.gd).Path
$pics = Join-Path $PWD 'out/phase16/approach_test'
godot --path out/phase16/approach --resolution 1280x720 --script $check -- --flight=fighter_01 "--capture-dir=$pics"
python shipkit.py bench --pack out/game --out out/phase16/approach_bench
godot --headless --import --path out/phase16/approach_bench
godot --path out/phase16/approach_bench --resolution 1280x720 --disable-vsync -- --auto --count=100 --seconds=4 --warmup=1 --sky=1
```
