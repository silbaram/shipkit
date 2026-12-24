# Phase 22 · PC review and progress

[한국어](22_pc_review.md) · **English**

2026-12-22 Completed · [Current plan](../development_plan.en.md) · [Phase 22 Modeling](22_ship_detail.en.md) · [Plan index](../README.en.md) · [Progress log](#progress-log)

After modeling, we looked at flight, combat directing, background, camera, and performance. Below are the most recent results. [First-use observations](../development_plan.en.md#first-use-observations) and [Device testing](../development_plan.en.md#device-tests) are managed by the current plan.

[Flight and engine glow.](#flight-and-engine-glow) · [Battle Directing and Sound Checker](#battle-directing-and-sound-checker) · [Space backdrop and light checker](#space-backdrop-and-light-checker) · [Camera and UI inspection](#camera-and-ui-inspection) · [Long-term combat and restart checks](#long-term-combat-and-restart-checks) · [Improved command and restart performance](#improved-command-and-restart-performance)

## Improved command and restart performance

2026-12-22 Completed · [Control Screen Measurement](../../tests/profile_command.gd) · [Reproduction Procedure](../../docs/09_quality.en.md#frame-time-at-the-start-of-fleet-command) · [Positivity Test](../../tests/check_visibility.gd)

**Battle Start and Memory** The 100 ships created the same [Light Shader](../../godot/examples/ship_lights.gd) individually. We shared one shader and separated the spaceship-specific material, brightness and socket data. PC to 50 vs. 50 Battles with each build in 15. The battle generation is the `_start()` call time and the restart number is the median of the 14 meeting except for the first run.

| Build | Number of shaders | Create your first battle | Create a restart | Restart to the first screen |
|---|---:|---:|---:|---:|
| Existing | 100 | 1,993ms | 596ms | 609ms |
| Share only shaders | 1 | 1,165ms | 32ms | 42ms |
| Final | 1 | 945ms | 37ms | 48ms |

Separately [Previous Inspection](#long-term-combat-and-restart-checks) Same 16 the Second Limited Battle 30 Repeated round. Returned to the menu each time in full view, close view, and command order. The first return → last return value for Windows process-only memory was the existing 888 → 1,070 MiB, the 880 → 889 MiB if shared only by shaders, and the 876 → 884 MiB in the final build. The last 10 in the final build was the 884.2~884.3 MiB. The final iteration was excluded from the functional inspection of the separate process and some parallel time comparisons. Both 30s had the same combat results and survival spacecraft status, and there were no orphan nodes.

**First Command** [Tactical Marker](../../godot/prototype/ui/contact_icons.gd) creates and reuses a ship class, Jinyoung, and selected status mesh once. [Spaceship Interval Calculation](../../godot/prototype/battle/formation.gd) reuses the coordinate differences of the surrounding 27 squares and does not create a temporary array for each blank. The 282 spaceship-specific push vector 22,527 was exactly the same as before the correction. The average running two calculations in the same battle scene was 0.68 → 0.28ms.

Godot 4.7.2In Radeon 8060 S, Forward+ 1280×720, we measured the 50 to 50 movement command with seed 7. Each build was run in 4 rotations and divided by 300 frames in combat 3.5~33.5 seconds. Except for one pair overlapping with another, it was measured again alone. The time below is the median of P95 aggregated in each of the 24 sections of each build.

| Indicators | Existing | Final |
|---|---:|---:|
| All Frames | 9.58ms | 7.36ms |
| Game Renewal | 3.27ms | 2.82ms |
| Spaceship Marks and Command Line Drawing | 2.49ms | 1.54ms |
| Average number of draw calls | 628 times | 577 times |
| 16.67ms Out | 256 / 7,200 | 0 / 7,200 |

It is difficult to expect the same speed difference in all environments. The icon edge pixel is a little different because the drawing style is different. The center of the marker and the selection coordinates were kept. Two forward+ resolutions and PC's Mobile Compatibility renderer confirmed marking color, center, individual brightness, selection and command. 25 Wins, losses, and losses in 25 vs. 50 vs. 50 automatic combat, survival spacecraft, number of launches, and damage were also consistent with the previous record.

Compare graphs, marker samples and CSV to local `out/command_perf/index.html`. The `out/command_perf/game/project.godot` is the 60 ships prototype used for this test.

## Long-term combat and restart checks

2026-12-22 PC Measurement · [Reproduction Procedure](../../docs/09_quality.en.md#extended-battles-and-return-to-menu) · [Repeated Battle Test](../../tests/profile_endurance.gd) · [Short-term comparison](../../tests/profile_battle.gd)

Godot 4.7.2I wrote Radeon 8060 S, Forward+ 1280×720, and Seed 7. Maintained sky and spaceship lighting, combat sound processing and used virtual audio devices. We turned off vertical sync and frame limits, and fought 1/60 seconds for each green frame.

**Before and after camera and UI change** Both builds have the same spacecraft and different backgrounds, only the camera and UI script 4. Before the correction → After → I ran in order and repeated every three scenes four times. Each scene was measured in 240 frames, except for the first 90 frame. Both 24 pairs matched the combat status and average draw calls count.

| 50 Teen 50 Scene | P95 median before change (range) | P95 median after change (range) |
|---|---:|---:|
| Full Watch | 9.04 (5.835~19.885) ms | 7.32 (5.904~18.503) ms |
| Close-up | 6.19 (4.660~15.412) ms | 5.47 (4.911~10.882) ms |
| Command | 7.40 (5.634~13.250) ms | 8.79 (5.967~23.069) ms |

The [previous measurements](#camera-and-ui-inspection) showed an increase in full spectator mode that was absent in this run. Both builds showed too much variation to attribute the difference to the camera changes alone.

**Battle 6** In the current build process, we did three scenes twice. Maintain a fixed point of view, watch 9 seconds, conduct 2 seconds, and then draw more 90 frames. Game time total 21 min 54 seconds, the actual elapsed time is about 3 min 28 seconds. The same scene was matched both times by a win-lose, an end point, and a survival spacecraft.

| Scene | 1 P95 First → The Last | 2 P95 First → The Last | 16.67ms Excess Frame |
|---|---:|---:|---:|
| Full Watch | 5.92 → 1.12ms | 10.20 → 1.21ms | 4 / 28,876 |
| Close-up | 6.64 → 3.92ms | 7.63 → 1.13ms | 1 / 28,876 |
| Command | 15.69 → 2.12ms | 11.35 → 2.31ms | 27 / 18,142 |

The first and last are the 15 seconds that filled the 900 frame. All the excess frames are off until the last short interval. In the second half of the battle, the number of remaining ships and draw calls decreases. Temporary delays from 160.5 seconds in the 1 round of the entire observation were not repeated at the same time as the 2 rounds. 75,894 Framed 16.67ms The Overflow 32 Middle Frame 27 Dog Command Screen 3.5~33.5 Driven in seconds.

Stop the battle at eight points. [Calculate the location of the information window](../../godot/prototype/ui/battle_hud.gd) 50 Sages 41 measured in groups. At two points in the 50 selection, the median of the average per group call was 0.043~0.044ms. This value excludes UI drawing and rendering. Due to lack of evidence to determine the cause of the delay, the game code and screen settings were retained.

**Menu Return and Memory** In addition to the completion test, a separate process repeated the 16 seconds limit battle 10 times per scene. Wanju 6 Session and Restart 30 Return to the menu for all sessions. Nodes 143 Dogs, orphan nodes 0 Dog, Resource 1,024 was a dog. The previous fleet, effects, and sample ships were all released, and there were no leak warnings when execution errors or shutdowns occurred.

| Measuring range | Godot Static memory first return → The Last | Windows-only memory first return → The Last | Maximum sample range of dedicated memory per battle |
|---|---:|---:|---:|
| Complete 6 | 96.26 → 97.44 MiB | 899.18 → 927.61 MiB | 1,141~1,155 MiB |
| Restart 30 | 95.95 → 98.39 MiB | 888.16 → 1,070.29 MiB | 1,132~1,160 MiB |

Although the dedicated memory was increased when the menu was returned, the maximum sample per last 10 meeting of the restart was in the 1,154~1,160 MiB range. Windows measured the process approximately every 0.17 seconds to select samples from each menu queue.

In a separate process, we completed 14 Seconds Limited Battle 15 times and turned on the actual menu renewal to observe more 30 seconds. The dedicated memory was about 1,061 MiB right after the menu return, and was the same in the next six samples in the 5 second interval. The number of nodes and orphan nodes kept 143 and 0. This result alone cannot determine whether memory leaks are present.

You can check the recursion graphs and memory in Local `out/endurance/index.html`. `comparison.csv`Compare, `windows.csv`, `memory.csv` before and after, by interval measurements and memory samples.

## Camera and UI inspection

2026-12-22 Finished · [Camera](../../godot/prototype/cam.gd) · [Spaceship Information Window](../../godot/prototype/ui/battle_hud.gd) · [Labeling Placement](../../godot/prototype/overlay.gd) · [Camera Scan](../../tests/check_camera.gd) · [HUD Check](../../tests/check_battle_hud.gd) · [Positivity Test](../../tests/check_visibility.gd)

If you followed one fighter and chose the entire fleet, the camera in the first frame went too far. By changing the tracking distance at a certain rate, we slowed down at the beginning and end of the transition and shifted the focus to the center of the fleet when there was room on the screen. The conversion takes 0.32~0.85 seconds, depending on the distance ratio. Maintain a wheel-defined relative magnification ratio, and move it directly to end the tracking at the current point.

With Seed 1, we stopped fighting 25 vs. 25 and switched from one fighter to an ally 25. Forward+ 1280×720 applied a fixed time interval to the camera. The numbers below are the maximum between two consecutive frames in each transition.

| Camera update interval | Before increasing distance → After | Front of the screen movement of the fighter. → After |
|---|---:|---:|
| 1/30 sec | 9.09 → 1.28 Spaceship | 130.7 → 17.3 Pixel |
| 1/60 sec | 5.03 → 1.13 Spaceship | 119.7 → 8.7 Pixel |
| 1/120 sec | 3.01 → 1.06 Spaceship | 102.8 → 4.4 Pixel |

After the modification, the camera distance was all 26.8m after 0.1 seconds starting to switch under three conditions. After 1 seconds, we reached the same sphere with 695.9m.

The Info pane moves to the empty corners of the lower corner, avoiding the selected spacecraft and its opponents. I've put the margins differently so that I don't repeat from side to side on the screen boundary. If both sides overlap with the target, some spacecraft may be hidden by keeping their current position. The number of dense markers and the wording of movement and attack are also placed to avoid the hull.

- In PC, we passed camera, combat HUD, distance reading, command inspection 4 types in Forward+ 1280×720, 1920×1080, Mobile and Compatibility 1280×720. Forward+ 1280×720 also passed integrated, surveillance, engine glow, and target testing. Passed Python unit inspection 125.
- In the local `out/camera_polish/index.html`, you can compare the approach to one and the retreat to the entire fleet by frame and see where the information window and the cluster markers are located.

Seed 7 [Check screen performance](../../tests/profile_battle.gd) 6 Dog Scenes Forward+ 1280×720 Before and After Each 5 Performed each time. Each scene measured an 240 frame, excluding the first 90 frame. The post-war spaceship status of the same round and the average number of draw calls were matched in every scene. The original figures are in local `out/camera_polish/profile.csv`.

| 50 Teen 50 Scene | P95 before frame time median → After | Full range of modifications | Range after modification |
|---|---:|---:|---:|
| Full Watch | 5.42 → 8.61ms | 5.26~11.14ms | 5.46~11.02ms |
| Close-up | 5.28 → 5.68ms | 4.82~8.94ms | 4.76~8.01ms |
| Command | 6.13 → 6.35ms | 5.67~11.22ms | 5.34~12.03ms |

P95 has increased the most in total. The P50 median of the same scene 4.41 → It was 4.53ms. Each run has a large deviation, so long-term verification checks the interval in which the slow frame is focused.

## Space backdrop and light checker

Completed 2026-12-22 · [Starlight shader](../../backdrop/skybox_faces.gdshader) · [Ship lighting](../../godot/prototype/main.gd) · [Backdrop and lighting checks](../../tests/check_backdrop.gd) · [Long-range visibility](../../tests/check_visibility.gd)

As the camera was turned, the dotted stars at the edges and boundaries of the sky image were rapidly darkened. We distributed the starlight according to the original Texel range, which corresponds to a pixel on the screen. The star selection of the same seed, distance-specific attenuation settings, and original images were maintained. Do not apply play filters to menus, viewing screens, or the sky used for reflectors.

| Samples tracked by the same coordinates in Forward+ | Sample Number | Decreased brightness 25% or higher, before modification | After Correction |
|---|---:|---:|---:|
| Front Near Field | 166 | 3 | 0 |
| Front Distance | 91 | 1 | 0 |
| Side | 149 | 1 | 0 |
| Sky Image Boundary | 189 | 39 | 0 |
| Sky Image Corner | 59 | 34 | 0 |
| Total | 654 | 78 | 0 |

In the central 640×400 of the basic star system, we selected the isolation point with a brightness greater than 100/255 before modification. 0.25 Pixels 1 Move the point to the pixel around each point 5×5 Maximum brightness tracked. After calibration, we also included 59, which is less than 100 from the beginning. This is a sample sum of five points.

In the shadow, the hidden direct sunlight is kept at 0 and the blue ambient light is reinforced. In the Vanguard fighter 01, we switched off the auxiliary light and compared the luminosity median of the hull. In Forward+, the lull brightness of the 100m distance was 17 → 47 in the shadow, 44 → 47 in the backlight, and 84 → 85 in the daytime. 300m Even in the shadows of the streets, the hulls and sternes are distinct from each other.

- Godot 4.7.2, Radeon 8060 S, 1280×720, passed the background, illumination and distance visibility tests in Forward+, Mobile, Compatibility. After modification, each new sample selected from each play screen will also have a large brightness reduction of 0 for all three renderers. The original sky that turned the filter off, 1 out of 1 483 in Compatibility, was darker than 25% or later.
- Unit inspection passed 125 and stellar, observation, engine glow, integration test. Real mobile devices and long-term play are a separate target.
- Seed 7 [Check screen performance](../../tests/profile_battle.gd) 6 Before and after each dog scene is modified 3 compared to each other. The ship's status and the average number of draw calls all matched. P95 Frame time median is 50 vs. 50 in close-up 14.58 → 13.47ms, 25 vs. 25 in command 10.35 It was 11.14ms. The run-by-run deviation is large, making the speed change difficult to predict.
- Compares a change in starlight and a hull in local `out/lighting_polish/index.html`. The test project is `out/lighting_polish/after/project.godot`. The original `proto/` has been maintained.

## Battle Directing and Sound Checker

2026-12-22 Completed · [Ballistic Display](../../godot/prototype/fx.gd) · [Hit effect](../../godot/prototype/battle/impact_effects.gd) · [Sound](../../godot/prototype/audio/combat_sounds.gd) · [Testing of targets](../../tests/check_impacts.gd) · [Sound Inspection](../../tests/check_sounds.gd)

Even if the fighter turns, the bullet's flashes and hits have occurred in the predicted position at launch. In Seed 1's 50 vs. 50 command screen, the combat starts about 22 seconds after the fighters and flashes recreated the scene of about 92m falling. Corrected the target's current position and the remaining flight time. The direction of the missed shot, the hit decision, the arrival time and the damage is intact.

| The target survived after hitting for the first 60 second | Before Correction | After Correction |
|---|---:|---:|
| Artillery·Gatling gun·railpo·railgun·Rocket Hit Total | 594 | 594 |
| The number of times a target effect starts outside the target's decision radius | 126 | 0 |
| Maximum distance between target center and effect | Radius of 22.16 spacecraft | Radius of 0.50 spacecraft |

Guns are divided into metal sparks, rail series into pyro-colored penetrating flashes, and rockets into short bursts. At the time of the attack, the main blast and burst begin together in the center of the hull.

The 45ms repeat limit of the same sound is maintained, but if the value that reflects the distance and priority is more than the 2 spacecraft of the previous sound, it can be immediately reproduced. After hitting 1,018m on the left side and then hitting 1/60 again on the right side 85m, both shots were played to make sure they could hear a near right side. In one frame, you can select only one sound and play up to 12 simultaneously.

- Godot 4.7.2The Radeon 8060 S's Forward+ 1280×720 · 1920×1080 and PC's Mobile Compatibility 1280×720 passed the target and sound inspection. Stereo output recorded with a virtual audio device. The actual speaker/headphone and mobile devices are subject to separate verification.
- Unit inspection 125 and Godot integrated·missile·Battle HUD ·Order·engine glow·Camera·Visibility test has been passed. Seed 7 vs. 25 vs. 25 vs. 50 vs. 50 is equal to 3 min 3 sec. 4 Minutes 11 Corsair won. Survival and shooting and damage statistics matched the previous revision.
- [Check screen performance](../../tests/profile_battle.gd) 6 Dog Scenes Forward+ 1280×720 Before and After Each 3 compared to each other. The ship's status and the average number of draw calls all matched. 50 The median of the P95 frame time of the vs. 50 close-up changed from 11.073ms to 11.345ms. The run-by-run deviation is large, keeping it as a long-term validation target.
- Play side-by-side with 36 frames on local `out/combat_polish/index.html`, and compare the recorded left and right hits with weapon-specific effects. The test project is `out/combat_polish/after/project.godot`. The original `proto/` has been maintained.

## Flight and engine glow.

2026-12-22 Completed · [Exercise Logs](../../godot/prototype/flight/engine_wake.gd) · [Sandblasting and Trajectory](../../godot/prototype/flight/propulsion.gd) · [Shader](../../godot/prototype/flight/propulsion.gdshader) · [Regression checking](../../tests/check_propulsion.gd)

As soon as the cruising fighter brakes, the long track is broken, and when it accelerates again, the flames are bright on the first screen. Adjusting the brightness and track length of the braking over game time 0.1 seconds, reducing the whiteness near the nozzle where the blasting and trajectory overlap. Turn off the lights immediately. Maximum speed, acceleration and steering remain the same.

| Measured in fixed operation | Before Correction | After Correction |
|---|---:|---:|
| Vanguard fighter 01 cruise → Braking first stage output | 0.700 → 0.153 | 0.700 → 0.605 |
| First stage output after 0.2 second braking | 0.142 → 0.728 | 0.142 → 0.255 |
| Maximum output change of one 4 ships | 0.603 | 0.158 |

The output is `power` of [Engine Glow Calculation](../../godot/prototype/flight/engine_wake.gd). After cruising all three action fighter 01, 02, 03 and Vanguard battleship 01, the braking and re-acceleration were carried out in steps 12, respectively. One step is 1/60 seconds. The flame remains within 24% of the hull length, and the trajectory within 55% of cruising 80% of acceleration 110%.

- Godot 4.7.2, Radeon 8060 S 60 ships's Engine Socket 297 I checked the dog. We have passed Forward+ 1280×720 · 1920×1080, PC in Mobile Compatibility 1280×720. The real mobile device is measurable.
- Unit inspection 125 and Godot integrated, camera, visual inspection has been passed. Seed 7's 25 vs. 25 and 50 vs. 50 both have the same Corsair victory as the previous 3 minutes and 3 seconds respectively. 4 Min 11 sec It's over, and the number of survivors and shooting and damage statistics matched.
- Play 156 frames side-by-side before and after modifications on local `out/flight_polish/index.html`. The position, speed, and direction of the Vanguard fighters matched each frame. The test project is `out/flight_polish/after/project.godot`. The original `proto/` has been maintained.

## Progress log

- 2026-12-22 · In [22-1](22_ship_detail.en.md#22-1--visual-audit-of-30-base-models), we reviewed five-way renders of the existing 10 ship class. `game`· We have completed the regeneration test of `hi` 60 and set the [The base model 30.](../samples/phase22_game.json) as a post-war comparison.
- 2026-12-22 · In [22-2](22_ship_detail.en.md#22-2--silhouettes-and-part-connections), we fixed the overlap of Corsair canopy and hull and trimmed Vanguard double support and Sovereign nacelle and cargo support. Corsair corvette modification, which changes the turret fire arc, was left for the 22-5 review.
- 2026-12-22 · In [22-3](22_ship_detail.en.md#22-3--armor-panels-and-structures), we trimmed keel and launcher perimeter gloves, side cover and vents. Dadan Nassel's engine socket order was also matched in two profiles.
- 2026-12-22 · Improved [22-4](22_ship_detail.en.md#22-4--nozzles-and-propulsion) by fraction nozzle cross-section and nearby engine glow. Vanguard destroyer also fixed the black line at the bottom of the stern.
- 2026-12-22 · In [22-5](22_ship_detail.en.md#22-5--turrets-barrels-and-launchers), Vanguard rail turret and vertical launcher, Corsair Gatling gun and hermetic shield·rocket launcher, Sovereign laser and prism beam.
- 2026-12-22 · In [22-6](22_ship_detail.en.md#22-6--materials-paint-wear-and-markings), we put a dark rim on Sovereign’s gold sentence and fixed the problem that it takes a hull panel line on the turret. For gaming and high quality, we have confirmed that 30 geometry, armament and socket are maintained, respectively.
- 2026-12-22 · Reduce base model similar candidates from 23 pairs to 15 pairs while maintaining the same seed in [22-7](22_ship_detail.en.md#22-7--faction-consistency-and-seed-variety). We also fixed the difference between side-hull number and profile-specific field measurement.
- 2026-12-22 · [22-8](22_ship_detail.en.md#22-8--integrated-review-in-the-game) to PC renderer 3 type of distance-by-hull switching and two-scale fleet battle were checked to complete the 22 stage.
- 2026-12-22 · Improved Sovereign wingtip nacelle and hull number in [Follow-up checkup](22_ship_detail.en.md#follow-up-review-of-distant-silhouettes-and-hull-numbers). Auto Battle 70 has a different multiplier change direction by scale, keeping the battle constant.
- 2026-12-22 · In [Flight and engine glow](#flight-and-engine-glow), the length of the flame has been maintained and the braking and re-acceleration have been refined.
- 2026-12-22 · In [Battle Directing and Sound](#battle-directing-and-sound-checker), the target's target is hit and slump position has been adjusted, improving the classification of weapon-specific flashes and near-noises.
- 2026-12-22 · Reduced starlight changes and improved visibility of spacecraft in the shadow of the planet when rotating from [Space backdrop and lighting](#space-backdrop-and-light-checker).
- 2026-12-22 · Reduced zoom and zoom when changing the target in [Cameras UI](#camera-and-ui-inspection), avoiding information windows and markers.
- 2026-12-22 · In [Long-term battles and restarts](#long-term-combat-and-restart-checks) 50 vs. 50 Battle 6 complete and short restart 30 scan. After the initial delay and return of command, the memory was targeted for subsequent confirmation.
- 2026-12-22 · Reusing equalization shaders and tactical markers in [Command Early and Restart](#improved-command-and-restart-performance) and reducing the temporary allocation of spaceship spacing calculations.
