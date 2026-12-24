# Phase 21 · Combat in the sample game

[한국어](21_combat_experience.md) · **English**

2026-12-22 Update · [The whole plan.](../development_plan.en.md) · [Step by step table](../README.en.md)

## Goal

The [Stage 20](20_ship_visibility.en.md) makes it easy to find distant spacecraft. This time, it improves the process of selecting a ship, issuing orders, and then seeing the results. The standard version is `c3747a5`. The battle calculations of spaceship generators and GLB formats, existing prototype production commands, and fixed time intervals are maintained.

## Implementation sequence

| Phase | Scope | Acceptance criteria | Status |
|---|---|---|---|
| 21-1 | Battle HUD and Spaceship Details | It distinguishes between fleet power and time, one state and armament, and several orders. Checks for deselecting, killing, restarting, and switching screens. | Complete |
| 21-2 | [Select, move, attack command display](#21-2--selection-movement-and-attack-markers) | It distinguishes between the selection range, the arrival location by size, the travel path, and the target of the attack indicated. If you cancel the command or lose the target, the mark disappears. | Complete |
| 21-3 | [Shooting/Shocking](#21-3--impacts-and-ship-destruction) | It is generally divided into explosions, explosions and explosions. Checks for redundant explosions and excessive flashes of long distances. | Complete |
| 21-4 | [engine glow·Acceleration·Flying trajectory](#21-4--engine-glow-acceleration-and-flight-trails) | Use engine sockets and real motor status. Stop, turn, and long-distance switching, no images left from the lights off. | Complete |
| 21-5 | [Battle Camera and Tracking](#21-5--battle-camera-and-tracking) | Select the spacecraft and follow the engagement zone and return to manual operation. Check when the target is hit and when it is switched on. | Complete |
| 21-6 | [Inorganic sound and distance attenuation](#21-6--weapon-audio-and-distance-attenuation) | The shooting, the shooting. Adjust the volume according to the distance of the camera and the number of simultaneous playbacks, and check for mute, pause, and restart. | Complete |
| 21-7 | [Integrated validation and performance optimization](#21-7--integration-tests-and-performance-tuning) | 25 25 vs. 50 vs. 50, conduct, control and test flights. The battle results for the same seed, comparing frame time and draw calls before and after, and distinguishing between missing and unverified items. | Complete |

Tactical AI, direct control transitions during combat, missions and fleet formation are the subject of follow-up. In the Phase 21, it is based on the existing command system and combat balance.

## 21-1 · Battle HUD and ship details

- At the top are two-sided fractions, the number of current and initial spacecraft, the number of armament spacecraft, and the time elapsed and the speed and time stop. If there is a civilian Armament, it is counted as a combatable spaceship.
- Select one to see the ship class, its members and spacecraft identifiers, the hull endurance, speed, command, target distance, maximum range and reload status per weapon. Heavy torpedo, vertical launch missiles, and ordinary missiles.
- If you select multiple ships, the number of ships by ship class, combined endurance and armament, will be converted to the number of ships by order. If not selected, hover your mouse over the ship to check its status.
- Clear the center of the battlefield and click, drag, and right click to the original spacecraft coordinates. Observation, test flight, observation, results and previous selection information must not be left in the menu.
- In 1280×720 and 1920×1080, check for single and multiple selections, non-armament spacecraft, loss of targets, F 3 statistics, and restarts. Auto-combat results are contrasted with the same group and seed in step 20.

### Implementation Results

[Calculate Battle Status](../../godot/prototype/ui/battle_status.gd) reads the spacecraft's armament and launcher type, time remaining to reload, actual speed and target. It divides the total of the current duration of the entire selected spacecraft into the maximum duration. The range is the longest in and out of the range, and the number of weapons ready is the number that has ended the reload. If the target is hit, pause until the next command update to fall out of the attack count.

[Combat HUD](../../godot/prototype/ui/battle_hud.gd) separated the current and selection information, and cleared the bottom control guide to show a post-heating spacecraft. If you have a choice, move the mouse to keep that choice. Targets that are avoided by the Biarmament line are marked as nearby enemies. It is only possible to keep the test flight running. [Fleet Marker](../../godot/prototype/overlay.gd) places the quantity away from the panel position.

### PC Test results

2026-12-22 · Godot 4.7.2 · Windows · AMD Radeon 8060S

- The [Battle HUD Scan](../../tests/check_battle_hud.gd) confirmed the 25 vs. 25 command and the restart of the 50 vs. 50 observation in the 60 ships and 30 ships groups. Forward+ examined the actual storage image size of 1280×720 and 1920×1080, panel layout, and overlap with F 3 statistics. PC Mobile and Compatibility 1280×720 tests have also been passed.
- Test flight, observation, menu, command, observation, results and replay with the [Integrated Inspection](../../tests/check_integration.gd). Apart from [How to redo](../../docs/09_quality.en.md#testing-in-godot), this local capture is in `out/phase21_1/installed_forward_plus_1920x1080/check_battle_hud/`.
- The basic 60-ships bundle, seed 7, 16-speed, and automatic combat with the sky and lights off was won by Corsair in 210 seconds, such as the 20 stage. Remnant spacecraft, with the exception of runtime and frame performance, lost, weapon-specific fire and damage records matched.
- Python tests 85 and ship class tests 150 have been passed. The game and hi each re-build and import 30 ships. The list of fleets except for the two groups of GLB ·blueprint · reference textures and creation time was the same as before. Mobile performance and long combat performance were not included in this validation.

## 21-2 · Selection, movement and attack markers

2026-12-22 · [Show Commands](../../godot/prototype/ui/order_guides.gd) · [Input and Display Inspection](../../tests/check_orders.gd)

- Show all allies and confirmable spinal cords in the blue selection box. When adding Shift, remove duplicates and press Esc while dragging to keep the previous selection.
- Moves are marked with a mint dotted line, direction arrow and destination circle. Use real command coordinates that reflect large compression, altitude, and battlefield boundaries. When only one movement command is shown, the remaining straight lines are also displayed.
- Any enemy directing an attack will display a red line, a aiming ring, and the number of selected spacecraft being instructed to attack the target. We do not count the bearmament line and auto aiming.
- In the 50 ships battle check, endurance bars and movement lines overlap, showing up to 12 movement lines and up to 6 attack lines per target. All arrivals are maintained. If you select more than one 12, a small marking endurance bar will appear on the damaged and moused spacecraft.
- H-stop, command replacement, arrival, and attack are reflected in real time. When unchecked, only the mark is hidden and the existing command is retained. Keep combat calculations and test flight aiming.

### 21-2 Test results

| Check | Check result |
|---|---|
| Input and Selection | In the group of 30 and 60, reverse drag, Shift addition and release, redundancy exclusion and Esc cancellation were passed. |
| Move and attack. | The image shows whether a circle is drawn at the target coordinates of the fighter 8. When the H stopped after a focused attack, the red ring disappeared even if the auto aiming remained. |
| The Great Battle | 50 Great 50 50 After the ships moves, one of them arrives, one of them sinks, and the destination to be displayed is 49 Dog. 48 Reduced dog. |
| PC Screen | Godot 4.7.2 passed command display checks for Forward+ 1280×720 · 1920×1080, PC Mobile and Compatibility 1280×720. No real cell phones were tested. |
| Regression | Python tests 85, HUD, screen transitions, and long-range identification tests have been passed. The seed 7 automatic battle was won by Corsair in 210 seconds, such as the 21-1, which matched losses and weapon-specific tallies. |

It can be re-tested with [Reproduction command](../../docs/09_quality.en.md#testing-in-godot). The 1080p local screen is located in `out/phase21_2/installed_forward_plus_1920x1080/check_orders/`.

## 21-3 · Impacts and ship destruction

2026-12-22 · [Target and Fragmentation Processing](../../godot/prototype/battle/impact_effects.gd) · [Scan Screen](../../tests/check_impacts.gd) · [Missile Inspection](../../tests/check_missiles.gd)

- The surviving spacecraft displays short flashes and debris from the target point. A single shot is used only once. Less than 14m does not have a follow-up explosion, and 14m and above are spread twice, while 40m and above are spread out four times to the player and the stern.
- Fragment follows the speed of the spacecraft and moves in 3D space. Normal targets added up to 256 simultaneous debris, and the upper limit, including the kills, was set to 512. Use the same MultiMesh as the projectile, except in hits and statistics.
- The explosion expands and cools over game time. When the projection size is small, it reduces brightness and detail. After the battle, the last explosion and debris disappear without determining the remaining damage.

### 21-3 Test results

Godot 4.7.2PC Forward+, 1280×720, seed 1, and basic 60 bundles of combatships were measured at the 1,800m distance. After hiding the spacecraft markers, the luminance increase of the pixels brighter than before the attack was added to the central 80×80 pixel. It is a screen comparison of a particular scene, not the actual amount of light or the average of the entire battle.

| Scene | 21-2 | 21-3 |
|---|---:|---:|
| After hitting the shell 8 foot in the same position, the 4 frame (about 0.067 seconds) | 0.57 | 0.55 |
| 18 Frame after Kills (0.30 Seconds) | 573.19 | 33.99 |

In the 30 and 60 bundles, the targets, strikes, missiles, results and restarts were examined. PC In Forward+ 720 p·1080 p, PC Mobile·Compatibility 720 p, screen inspection has been passed. 25 simultaneous attack, pause, target regeneration, Python test 85, and the existing HUD command/visibility test were also passed. The Corsair victory, 210 seconds, loss and weapon-specific tally of the seed 7 automatic battle was the same as 21-2. Mobile performance and extended performance measurements remain.

[Reproduction command](../../docs/09_quality.en.md#testing-in-godot) · A local comparison screen containing 8 scenes before and after the change is opened in `out/phase21_3/compare.html`.

## 21-4 · Engine glow, acceleration and flight trails

2026-12-22 · [Exercise Logs](../../godot/prototype/flight/engine_wake.gd) · [engine glow](../../godot/prototype/flight/propulsion.gd) · [Shader](../../godot/prototype/flight/propulsion.gdshader) · [Scan Screen](../../tests/check_propulsion.gd)

- Draws a blasting light in the color by faction to the position and direction of all engine sockets. There is no diameter information on the socket, and the width was estimated by the hull length and nozzle spacing.
- They are bright and long, and they pass fast. In the test flight, the celestial body uses a real forward speed that has been aided by access. In combat, it is not included in the propulsion of movement between spacecraft.
- The nozzle flame is limited to within 24% of the hull length. The outer nozzle draws up to two recent 0.4 second paths: 55% in straight-hull length, 80% in acceleration, and 110% in dashing. When turning, the section matches both edges and decreases the overlap light in the rear front. When in doubt, stay away from the light source.
- If it does, the long track is cleared. Stop, backward, slump, and turn off the light, and the engine glow disappears. During a pause, the time of the route does not flow. Both combat and test flights maintain existing by ship class speed and acceleration levels.

### 21-4 Test results

| Check | Check result |
|---|---|
| Nozzles and Paths | The basic 60 socket 297 and 30 socket 156 of the bundle were inspected for position and orientation. by fraction The color, acceleration and cruising changes in brightness, turning connections, distance transitions and resetting paths due to position changes were identified. |
| Length adjustment | Reduced the trajectory from about 8m fighter to the longest 28m cruiser at 70m /s to about 4.4m. In the scene of the acceleration, cruise and rapid turn, the actual drawn section lengths were added together for each nozzle. |
| Game Screen | Godot The PC Forward+ 1280×720, 1920×1080, PC Mobile, Compatibility 1280×720 test passed on 4.7.2. 50 I also checked the 50 movement, the strike, and the restart to turn off the lights. |
| Regression checks | All 85 Python tests and the visibility, HUD, command, impact, missile and integration checks passed. In an automated 25 vs. 25 battle at 16× speed with seed 7, Corsair won at 210 seconds with lights both on and off, matching 21-3. Losses, shots and damage by weapon matched too. |

[Reproduction command](../../docs/09_quality.en.md#testing-in-godot) · The local post-war comparison screen is in `out/phase21_4/compare.html`. Mobile performance and long-term combat performance are left as separate verification targets.

## 21-5 · Battle camera and tracking

2026-12-22 · [Tracking Targets and Landscapes](../../godot/prototype/battle/tracking.gd) · [Camera Manipulation](../../godot/prototype/cam.gd) · [Combat HUD](../../godot/prototype/ui/battle_hud.gd) · [Operation and Screen Inspection](../../tests/check_camera.gd)

- F moves to the selection position once. Continue to follow a T or a platoon and press again to stop at the current moment. If the choice is changed, switch to a new direction and follow the remaining spacecraft when some of them are sunk.
- C shows the selected spaceship and its opponent. If there is no choice, first look for pairs of engagements within the range, and then select the closest armament spacecraft from both sides before engagement. If an opponent is hit, follow the reference ship, and if the reference ship is hit, untrace at that location.
- During zooming and rotation, keep track. Move keys and screen edge move to untrace and return to manual operation. On the command screen, the spaceship size and left field margins are reflected to capture the squadron and engagement trajectory.
- You can see the two ships following each other. If you do it yourself, auto-observation will stop and V will restart from the full point of view. If the target is hit during an automatic close-up, it will return to the entire battlefield. T·C·V operation of the test flight is the same as existing.

### 21-5 Test results

| Check | Check result |
|---|---|
| Command and Observance | In the 30 and 60 bundles, we identified the 4 Squadron, the 25 Squadron, the attack-target change and kill, the manual return, the 50 vs. 50 observation and the result, menu and test flight transition. |
| PC Screen | Godot 4.7.2 passed Forward+ 1280×720 · 1920×1080, PC Mobile and Compatibility 1280×720 inspection. The battleship markings were modified to overlap with the detail panel and the scope of the markings was checked. |
| Regression checking | Python 85 and Battle HUD command, attack, engine glow, and integration tests were passed. The seed 7, 16 speed, and 25 vs. 25 auto-battles were won by Corsair in 210 seconds, such as 21-4 when the lights were turned on and off, and the loss and weapon-specific shooting and damage tallies were matched. |

[Reproduction command](../../docs/09_quality.en.md#testing-in-godot) · Local screen 8 of the default example is located in `out/phase21_5/installed_forward_plus_1280x720/check_camera/`. Mobile performance and extended performance measurements remain.

## 21-6 · Weapon audio and distance attenuation

2026-12-22 · [Sound source synthesis](../../godot/prototype/audio/weapon_bank.gd) · [Space Sound and Regeneration Management](../../godot/prototype/audio/combat_sounds.gd) · [Check audio output](../../tests/check_sounds.gd)

- Use gun position in manual and automatic shooting of command, control, and test flights. It distinguishes sounds of artillery, Gatling gun, rail gun, railgun, laser, prism beam, rocket, ordinary missile, vertical launch missile, heavy torpedo.
- One of the metal collisions, canals, energy bombardments, and heavy torpedo explosions on the surviving spacecraft, and one of the sinks that reflected the size of the hull on the sinking spacecraft.
- It divides left and right depending on the direction of the camera and reflects the distance and the number of sounds simultaneously during playback. The same sound overlaps the same frame only once and plays up to 12. Prioritize the launch sounds of the ship under attack and control.
- Play with M and empty the pending sound and keep the mute state in the next edition. Pause and close observation preserve the regeneration position. `--sound=0` initially mutes, and `--auto` does not make a mixer.

### 21-6 Test results

| Check | Check result |
|---|---|
| Streets and directions | Godot It was recorded on 4.7.2's virtual audio device. The maximum amplitude was reduced from 0.197 to 0.054 when the distance from 45° to the right of the camera was increased from about 85m to 849m. On the other side, the energy of the left channel was greater. |
| Play Simultaneously | The same set of 100's combined. 50 A maximum of 12 were played in the vs. 50 engagements, and silence was confirmed after mute, pause, re-release, and menu return. |
| Regression checking | 30, 60, 10, Python, 85, HUD, command, camera, target, missile, engine glow, vision, integration tests were passed. The seed 7 automatic battle was won by Corsair in 210 seconds, such as 21-5, and the loss and weapon-specific tally matched. |

[Reproduction command](../../docs/09_quality.en.md#testing-in-godot) Opening `out/phase21_6/listen.html` locally allows you to listen to individual effects and combat recordings. PC The device has been verified as a virtual device and the actual speaker/headphone and mobile device need to be checked separately.

## 21-7 · Integration tests and performance tuning

2026-12-22 · [Performance Measurement Script](../../tests/profile_battle.gd) · [Reproduction command](../../docs/09_quality.en.md#combat-performance-comparison) · [Destination Inspection](../../tests/check_orders.gd) · [Dense Mark Inspection](../../tests/check_visibility.gd)

When you give a move command to the 50, you find a spot that will not overlap with each frame arrival ring 50 and the number of ships. [Arrival ring and dense markers](../../godot/prototype/ui/marker_textures.gd) uses common textures. [Show Corners](../../godot/prototype/overlay.gd) draws 8 lines at a time for each spacecraft. [Label Placement](../../godot/prototype/ui/contact_groups.gd) calculates the margins only once per candidate and passes to the next candidate in the first clash. Your arrival location, number of command paths, range of ship selection and battle calculations are intact.

### PC Performance Comparison

Godot 4.7.2The AMD Radeon 8060 S, Forward+ 1280×720, used virtual audio devices to de-sync vertically, turn on the background/light and sound. The same 60 file and seed 7 alternately ran the 20 steps `c3747a5`, 21-6, and 21-7. Command is the movement of the entire fleet, observation is the fixed point in the center of the battlefield, and test flight is a full-time automatic firing. After preheating the 90 frame for each scene, the 240 frame was measured.

Table is **Frame time median / P95 (ms) / Average number of draw calls per frame**. Each value is the median of the 3 measurement that changed the order of execution.

| Scene | Stage 20 | 21-6 | 21-7 |
|---|---:|---:|---:|
| Command 25 25 | 3.14 / 4.98 / 504 | 5.56 / 8.88 / 641 | 3.26 / 6.86 / 510 |
| Command 50 50 | 10.03 / 13.16 / 814 | 17.11 / 21.57 / 1,030 | 6.05 / 8.37 / 755 |
| Observation 25 25 | 4.64 / 7.00 / 335 | 4.11 / 6.49 / 373 | 2.96 / 4.43 / 350 |
| Observation 50 50 | 7.66 / 10.78 / 582 | 9.81 / 13.37 / 620 | 6.19 / 9.57 / 565 |
| Full-length central close-up 50 unit 50 | 4.59 / 6.37 / 350 | 6.17 / 8.68 / 388 | 5.68 / 9.80 / 385 |
| Test flight | 1.69 / 2.02 / 197 | 1.76 / 2.14 / 198 | 1.81 / 2.07 / 198 |

21-6 In contrast, the draw calls of the 50 to 50 command decreased by about 27%. The command screen medians varied from 21-6 to 14.53~18.80ms to 21-7 to 5.59~9.78ms. Proximity observation increased by P95, and the test flight had the same number of draw calls. Since the battle is a short one-step comparison of each frame, it is not interpreted as a long-play FPS.

### 21-7 Test results

- At the end of the six scenes of the three versions, the values of the aircraft, position, force, launch, and damage of the living spacecraft were the same. In the 50's movement command, we inspected the destination on an unhindered screen on HUD and checked the color of the points of the selected spacecraft with the dense allies and enemies in the projection position.
- Separate auto-battles continued to the end with seed 7, 16 speed, background off, and light on. 25 25 vs. 210 sec. Corsair 3 ships, 50 vs. 50 vs. 269 sec. 2 ships Survived and won. The three versions matched win-loss, time, loss, and weapon-specific shooting and damage statistics.
- Python 85 has passed. In the 60 group, the battle HUD · command·shoot·engine glow·camera·sound·missile·visibility·far mesh·observation boundary·integrated inspection 12 was passed. 30 In the bell group, command, seer, sound, far mesh, integrated inspection 5 Passed the dog.
- In the basic `proto/`, PC Forward+·Mobile·Compatibility 1280×720 was checked for command, character, and screen transitions. Forward+ 1920×1080 further confirms command and visibility. The performance of the 100 ships on mobile devices, the GLES3 Hull number and sentence, and the listening to the actual speaker/headphone need to be verified separately.
- The local comparison screen is `out/phase21_7/compare.html`, and the measurement value of 54 is `out/phase21_7/measurements.csv`.
