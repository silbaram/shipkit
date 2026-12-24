# 08 Benchmarks, game prototype and space backdrops

[한국어](08_godot_projects.md) · **English**

Use `bench` to measure frame time and `proto` for test flights and fleet battles. Both projects share 3D ship bundles and a [dynamic space backdrop](../backdrop/README.en.md). The [2D combat example](11_studio_and_pixels.en.md) uses top and oblique sheets and slice stacks in a separate Godot project under `pixelplanets/`.

## Project generation

`shipkit.py bench` and `shipkit.py proto` create project folders with [godot_project()](../shipkit/godot_pack/project.py). [ships.py](../shipkit/godot_pack/ships.py) prepares a bundle of spacecraft, [assets.py](../shipkit/godot_pack/assets.py) prepares a star system and background files.

```
godot/benchmark/  or  godot/prototype/        Source templates in the repository
   *.gd, *.tscn, project.godot, *.gdshader, *.gdshaderinc
        ↓ Copy
bench/  or  proto/                             Generated project, ignored by Git
   project.godot, *.tscn, *.gd                 Scenes and entry points
   battle/, flight/, ui/                       Prototype scripts and shaders
   ship_lights.gd, turret_aim.gd               Required scripts from godot/examples
   addons/shipkit/                             Enabled add-on
   backdrop/                                   Six sky faces, surface data, sprites and shaders
   ships/game/*.glb, fleet.json, textures/     Game-profile ship bundle
```

| Option | Meaning |
|---|---|
| `--out` | Project folder. Defaults to `bench` or `proto`. |
| `--per-role`, `--roles` | Number of ships per class and classes to build. By default, `bench` builds 3 per class and `proto` builds 6 (2 per faction), for 30 and 60 ships across all 10 classes. |
| `--pack FOLDER` | Copy an existing `game` pack. Ship selection options have no effect with `--pack`. |
| `--backdrop FOLDER` | Supply a custom backdrop such as the output of `backdrop/bodies_test.py`. |
| `--system-seed TEXT` | Set the star's color temperature and direction, planets, rings and moons. Can be combined with `--body-seed`. |
| `--body-seed TEXT` | Generate new surfaces and an asteroid belt in the default sky. Requires NumPy. Both seed options are incompatible with `--backdrop`. |
| `--renderer` | Defaults to `forward_plus` on desktop and `mobile` on mobile. Choose `forward_plus`, `mobile` or `gl_compatibility` to set both. |

### Choosing and refreshing the output folder

`proto` and `bench` each create a standalone Godot project. Start with a **new or empty folder**. Keep it outside existing games and avoid symbolic links, junctions and [protected source paths](../shipkit/godot_pack/project.py). Keep the `--pack` and `--backdrop` inputs outside `--out` too.

If an older `proto/` folder has no `.shipkit-project.json`, keep it intact. Run `python shipkit.py proto --pack out/game --out out/proto-32` and use `--path out/proto-32` in the Godot commands below. For the benchmark, use `bench --pack out/game --out out/bench-32`.

- **To refresh**, use the same command and output folder. The [installer](../shipkit/godot_pack/managed.py) checks the files listed in `.shipkit-project.json`. It stops and reports the path if you edited or deleted a managed file or a new file would overwrite one of yours.
- **Your additions stay in place**, including assets, scripts, the `.godot/` cache, `.uid` files and existing `.import` settings. Only previously managed files missing from the new build are removed.
- **Read-only inputs** are fine. If a file in the output folder needs replacing or removing and is read-only, the update stops.
- **If a build fails**, the temporary build leaves the existing project untouched. If applying files fails, Shipkit restores the previous files. If a local edit conflicts with recovery, Shipkit keeps that edit and restores the other files. Look for the previous version in the `.previous-…` folder shown in the error.
- **After an update**, a backup cleanup warning that says `update completed` means the new project is already in place. Check the folder named in the warning. You can skip rerunning the command.

Use an existing `out/game` pack for a test flight. Here `godot` refers to your Godot 4 executable.

```bash
python shipkit.py proto --pack out/game --out proto
godot --headless --path proto --import
godot --path proto -- --flight=fighter_01
godot --path proto -- --auto
```

Close the test flight window and run the last command to watch an automated battle. To open the menu, load `proto/project.godot` in Godot and press F5. After editing the original backdrop or templates, rerun the install command to refresh the generated project.

## Benchmark (`godot/benchmark`)

When you launch a spaceship 100, how many frames are there on the device? The target devices are mobile and PC.

| Files | Purpose |
|---|---|
| `bench.tscn`, `bench.gd` | Menus (English, coded without font files), fleet layout, camera path, recovery, result table |
| `project.godot` | Add-on, Mobile Texture Compression (ETC2 / ASTC) |
| `backdrop/` | Basic space backdrop (seed `shipkit-1`, basic approx. 7.3 MiB, star system) |

**Tag:** Alternate `ships/game`'s ship type (4~5 for each 100 type) and scatter the seed to a few floors on a fixed grid. Same ship every time. First, we scan the four sections, precompile the shaders, and then refresh each section with 1.5 and 8 seconds.

| Section | Camera |
|---|---|
| far | 1,200 m from the edge of the fleet (all remote boats) |
| mid | 300 m |
| near | 100 m |
| inside | Flying between fleet floors (spaceship 20~130 m) |

**Result:** `fps`, `ms_avg`, `ms_med`, `ms_p95`, `ms_p99`, `ms_worst`, `gpu_ms`, `cpu_ms`, `draws`, `tris`, `objects` (per frame). The frame time is equal to `Time.get_ticks_usec` (not soft `delta`). At the beginning, it says Device, GPU, renderer, screen, vertical sync, load time, video memory, MSAA, background on. Copy the results to `user://shipkit_bench.txt`. The first line of `shipkit benchmark 12` is the format board.

**Command Line Options** (`--` Back: `--auto --count=100 --lights=1 --shadows=1 --far=1 --sky=1 --msaa=0 --seconds=8 --warmup=1.5 --out=파일 --shots=폴더`.

- `--far=0` turns off and compares the distant spacecraft (clearing the `visibility_parent` of the spaceship and clearing the `_FAR`).
- `--sky=0` turns off the space backdrop.
- [PC 100 ships](../plans/archive/12_generator_expansion.en.md#device-tests) measured the same 30 species repeatedly on Radeon 8060 S. The `--shots` that stores the screen is only turned on for a separate run. The compatibility and mobile GLES3 of PC are tested separately.

## Game prototype (`godot/prototype`)

Support test flight command, observation of celestial body. The game uses the size of the bundle, weapons socket and fire arc, turret nodes, lights, LOD and far mesh. See also [Prototype manipulation and rules](guide/prototype.en.md#game-prototype-and-fleet-command).

| Files | Purpose |
|---|---|
| `main.gd`, `main.tscn` | Scene transitions, game time (fixed levels), commands, wins and losses, autoplay and camera tours |
| `battle/formation.gd` | Fleet configuration, seed-by-seed deployment and balance of teams |
| `flight/dust.gd`, `flight/dust.gdshader` | Dust Effect of Test Flight |
| [`audio/weapon_bank.gd`](../godot/prototype/audio/weapon_bank.gd) | Weapon launcher 10 type, hit 5 type and sink synthesis |
| [`audio/combat_sounds.gd`](../godot/prototype/audio/combat_sounds.gd) | Space acoustics in combat and test flight, distance attenuation and simultaneous playback management |
| [`flight/engine_wake.gd`](../godot/prototype/flight/engine_wake.gd) | Engine socket position and axis, actual speed and acceleration and recent flight path |
| [`flight/propulsion.gd`](../godot/prototype/flight/propulsion.gd), [Shader](../godot/prototype/flight/propulsion.gdshader) | Draw engine glow and curve trajectory by nozzle in battle and test flight |
| `ui/game_menu.gd`, `ui/panels.gd` | Flight and combat start selection and results screen |
| `ui/hud.gd`, `ui/labels.gd` | Test flight dashboard, F 3 statistics, on-screen operation instructions and common Hangul names |
| [`ui/battle_status.gd`](../godot/prototype/ui/battle_status.gd) | Calculate armament number, aggregate endurance, command, target distance and reload status from a live and selected spacecraft |
| [`ui/battle_hud.gd`](../godot/prototype/ui/battle_hud.gd) | Battlegrounds, ship details and optional fleet indications. Inputs are passed through and densely marked quantities are provided to avoid area `overlay.gd` |
| `ship.gd` | Spaceship One: ship class table (speed, turning, gloves, action), weapon table, movement, target selection, shooting, damage |
| `fx.gd` | Management of two MultiMeshs for shells, lasers, missiles, and trajectories |
| [`battle/impact_effects.gd`](../godot/prototype/battle/impact_effects.gd) | Choose Basic Attacks and Kills, Schedule Subsequent Explosions, Manage 3D Fragment Life and Count |
| [`battle/glow.gdshader`](../godot/prototype/battle/glow.gdshader), [`battle/streak.gdshader`](../godot/prototype/battle/streak.gdshader) | Mark the trajectory of the target flash, flame and shock waves, projectiles and debris in accordance with the projection size |
| `cam.gd` | Strategy camera (focus, direction, tilt, distance), tracking camera of test flight and shooting flicker |
| [`battle/tracking.gd`](../godot/prototype/battle/tracking.gd) | Spaceship, fleet, and engagement tracking Calculate distance to target and screen, manual operation and automatic monitoring switch |
| `observatory.gd` | celestial body list, proximity observation camera, star system map and preview time control |
| `overlay.gd` | Icon mark, control ship brackets, health bar, command mark, and target arrow when the projection radius is less than 10 screen units |
| `ui/contact_groups.gd` | Check location and screen boundaries for the same conveniences, clustered markers |
| [`ui/order_guides.gd`](../godot/prototype/ui/order_guides.gd) | Drag range and number of selections, actual destination and travel path, direct attack target and ship number display |

**Command Marks and Battle Calculations**

- `main.gd`'s `box_selection()` picks its allies with the same projection coordinates at the moment of the drag and the button. Press Shift to merge existing selections and exclude duplicates.
- `ship.gd` sets an `goal` that reflects the altitude and the battlefield boundary. `order_guides.gd` reads the current command of each selected spacecraft. The travel dotted line is the destination direction and the actual navigation, including turning and turning, may vary. Attacks bind only the living targets that you command.
- Choose up to 12 forwards and 6 forwards per target. When the choice exceeds the 12, a small, fully marked endurance bar is hidden. A damaged or mouse-lifted spacecraft displays a endurance map. Command phrases and dense marker quantities avoid the boom, F 3 statistics, and the hull on the screen. If you don't have room for quantity, leave a dot.
- The information box is basically at the bottom left. If the selected ship is hidden, move to the right. If you choose one, you'll also look at the target you're tracking or direct attack, and if you don't have a choice, you'll use your mouse to pick up the spaceship. To avoid frequent windows from the perimeter, leave room for 6 pixels on the current side and 28 pixels on the other side. If both sides are full, maintain your current position.

**Distant spaceship classification**

- The test flight makes the camera distance 120~650m, and the fleet battle darkens the small spot stars across 350~1,600m. This distance is the distance between the camera and the focus. The [Sky Shader](../backdrop/skybox_faces.gdshader) keeps the view screen, menu and spaceship light. The external background where `stellar_color` is turned off should be displayed.
- When you rotate the camera, you distribute the starlight to the surrounding pixels according to the range of the sky covered by a pixel. Check up to 3×3 original Texels so that the stars don't disappear from the corners of the sky. Determines the original position as if you were leaving a star.
- In a dynamic star system, a little blue light is mixed in the ambient light to leave a Hull contour in the backlight. As you enter the planet's shadow during the test flight, you gradually reinforce the ambient light as the direct sunlight decreases. The direct sunlight of a fully obscured star is 0, and the planetary reflectivity and engine glow are calculated separately.
- [Add lights](../godot/examples/ship_lights.gd)'s `engine_tint` is essentially transparent. The prototype delivers a fraction color when the light is turned on, adding an engine socket to the same MultiMesh. When you look at the stern, the light of a small spacecraft's engine is enhanced and it disappears from the front. When the radius of the steering ship is less than the 18 unit, the brackets appear outside the hull.
- The default screen is 1280×720, and the marker is UI coordinates. It's a small marker of the same convenience, which connects neighbors with spaces less than the 13 screen. `×N` is the whole group, `M/N` is the M of the group. If you don't have a lot of space, leave a point. Selective attacks use the original spacecraft position.

**Read in the kit:**

- `fleet.json`Ship class (`role`) and Faction (`look`). You can choose from "faction" in the menu (`MATCHUPS`: Vanguard, Sovereign vs Corsair (default), Vanguard vs Corsair, Sovereign vs Corsair, Vanguard vs Sovereign, Corsair vs Vanguard and Sovereign) or `--player=vanguard,sovereign --enemy=corsair` (`regular` and `outlaw`). If you have two actions on one side, change them.`side_looks`, `_of_looks`). A ship class without a fraction borrows another ship. The name of the result is faction (`Vanguard+Sovereign`, `Corsair`), and the screen is `이지스·소버린`, `커세어`.
- Spaceship size: mesh box. Health = `HP_PER_M2` (1.6) × ship class gloves × length 2.
- The `launcher` of the missile socket determines the performance and effectiveness of manual and automatic firing. `vls` draws an injection trajectory of `launch_lift_m` from the hatch and then flies to the front of the ship. `torpedo` launches a large warhead forward. Conventional sockets that don't have a launch method use regular missiles.
- The weapon connects to the `socket_<무기>_N` node with extras (`weapon`, `mount`, `arc`, `traverse`) when there is a rotation limit. Turret damage is affected by head size, fixed weapon damage is affected by the length of the spacecraft. `prism_beam` is a laser-like ray, and `rail_cannon`, `rotary`, and `rocket` are the shells.
- Turret Node: Only the Turret that `turret_aim.gd` looks close to the camera (in `far_m` × 1.15) is actually turned (it is only a picture).
- The shots are set to `SHOT` and `VFX` of [Battle Settings](../godot/prototype/ship.gd). The shots are Vanguard Sky Blue, Corsair Orange and Sovereign Blue, and if one action is on either side, it's a camp color. The railgun depicts the light ring of 38m stem and muzzle, the Corsair gun blasts the 1.4 spacecraft with the bold bullet, the Gatling gun with amber lightbulbs, and the rocket with two flares and an 1.6 spacecraft explosion. Bullets do not cause damage. The laser turret is 0.14 second, the fixed laser is 0.1 second, and the prism beam is seen as a thick beam with a white core for 0.55 seconds.
- Light: `ship_lights.gd`.

**Same seed = same board:** The game goes to the 1/60-second fixed stage (`STEP`), using only random numbers with seed. The gun is always calculated from the socket position (`_muzzle`) where the ship was built, and the muzzle shown on the screen is used only for drawing. So the same seed, regardless of renderer, frame rate, game speed, or camera, is the same result (see the three renderers and headless).

The **Fit Both Sides** is the [Fleet Deployment](../godot/prototype/battle/formation.gd)'s `even_sides`. Measure the expected damage per second of an armament ship and the health of each ship by an average of the same ship class.

On the **Test flight**, select a spaceship from the menu and press fly or start directly with `--flight=배`. `ship.gd`'s `piloted` is a direct-control spacecraft, `dummy`'s a stop target, and `manual`'s a manual shot. You can see the screen shakes when shooting with space dust, and you can hear weapons like Fleet Battle. The text on the screen is Korean and the `--auto` results are English.

### Combat audio

Both manual and automatic firing pass the world coordinates and `weapon_group` of the muzzle at the actual launch time. The white seams of the prism beam do not add up. The surviving spacecraft on `ship.damage` will play a weapon-matched hit, while the sinking spacecraft will play a lower and longer sink once.

| Weapons | Hits |
|---|---|
| The Gatling Gun | Metal Collision |
| Railpo·railgun | Penetrating |
| Laser Prism Beam | Energy Strike |
| rockets, general missiles, vertical launch missiles | General Explosions |
| heavy torpedo | Heavy torpedo explosion |

At the first play, we created a mono sample of 22,050 Hz 16 bit with a separate random number generator. The `AudioStreamPlayer3D` divides the camera depending on the direction of the camera and uses the volume and reference distance of the `LEVEL` to update the attenuation during playback. It decreases about 3 dB from the reference distance and shrinks faster from 1,700m, disappearing from 3,200m.

The same sound that comes in the same frame, you multiply the distance attenuation times the priority weight, and you pick the largest one. 45ms Repetition can be restricted for a while, but if the new value is more than the 2 spaceship of the previous value, you can play it right away. It's the same weapon hit close to the camera right after the launch of a distant spacecraft. Simultaneous playback is up to 12. If you can't afford it, give priority to the launch and kill of a spaceship that you control, starting with a distant sound or ending. If the total volume exceeds 1, lower it together.

M clears all play and pending sounds. Pause with Space or open the observation screen to keep the playback position, and go back to the menu to organize the remaining sounds. If you start with `--sound=0`, you can switch back to M. `--auto` skips both sound synthesis and reproduction.

### Combat camera

On the command screen, F moves the focus only once, and T continues to follow the current selection. C can be used in both command and observation. If you have multiple ships of your choice, pick the one that has the shortest target distance. If you don't have a choice, both fleets will find a target ship within range. If you haven't found your enemy yet, show us your nearest armament ship. In this process, we do not change the target or command of the spacecraft.

If you start tracking or change the target, move the point of view for 0.32~0.85 seconds, depending on the ratio between the current distance and the target distance. When you step back from one fighter to the entire fleet, there's room on the screen, and your focus shifts to the center of the fleet. During tracking, the camera also follows the distance each frame center point actually travels.

If you look at multiple, find the camera direction and angle of view, the size and depth of each ship, and the distance required by the left margin of command HUD. The wheel-controlled magnification rate is maintained even when the size changes. If you move the point of view yourself or the last target disappears, you end up tracking at that point in time during the transition.

The automatic tour of the observation takes you to full screen and close-up scenes. If you change the point of view directly during the tour, the auto-tuning stops, and if you press V, it restarts the entire battlefield. If the spacecraft that was filming close-up during an automated circuit is sunk, it will return to full screen. Command line `--auto` uses the existing automatic circuitry.

### Engine Glow and Flight Trajectories

When the ship is loaded, the `socket_engine_*` position and direction of the ejection are stored on the basis of the spacecraft. The GLB has no nozzle diameter and estimates the width of the light at the hull length and neighboring socket intervals. Color uses the same faction color as conventional sterne lights. In combat, we use the forward component of the spacecraft's forward speed, and in test flights, we use the forward component of the speed with the celestial body access aid. by ship class Adjust brightness and spray length based on maximum speed and acceleration.

Strong braking causes the trajectory to shorten to the nozzle and disappear within 0.1 seconds. During the advance, we have a weak beam of light, and when we accelerate again, we're going to have a limit on the brightness of braking over the same period of time. [Exercise Logs](../godot/prototype/flight/engine_wake.gd) and `BRAKE_RESPONSE` are game time. When you pause, the brightness stops. When the light is turned off, the beams and trajectories are turned off immediately.

The nozzle flame is limited to 24% within the hull length. The track is straight cruising from the nozzle to the length. 55% Maximum acceleration. 80% Maximum of emergency turnaround. 110% I can see it. This ratio is controlled by `flight/propulsion.gd`'s `JET_LIMIT`, `CRUISE_LIMIT`, `BOOST_LIMIT` and `TURN_LIMIT`.

If you look at the stern from close up, the [engine glow shader](../godot/prototype/flight/propulsion.gdshader) reduces the width and brightness of the central light. When the emission effect is 10~32 pixels wide, it can be gradually applied to distinguish between Sovereign's light ring and Vanguard's 4 sphere nozzle. If you look closely, you will see the direction of the spray, and if you move away, the existing taillight will follow.

30 times per second, record the positions and positions of the last 12 spacecraft. Find up to two past positions in the outer nozzle as world coordinates, and adjust the length of the last section so that light disappears along the actual travel distance. If the screen's hull length is below 40, clear the trajectory, and if it's below 22, omit the spraying light. The two criteria are the viewport logical pixels. The entire fleet shares one MultiMesh and draws up to two 2,048s in combination with the nozzle emission division, blasting, and trajectory sections.

### Missiles and Combat Contributions

I have a basic number for each [Weapons Design](../design_system/03_weapons.en.md) method. Heavy torpedo uses basic damage 120, reload 8.5 seconds, speed 135m /s, base range 920m, rotation rate 1.1 rad/s, and rider-based left and right 45°. AI only fires within firing angles and range. If you aim out of range with a manual shot, heavy torpedo does not automatically track the target.

Squirrel `ship.damage` I'm just adding to the amount of stamina I have left. [`fx.impact`](../godot/prototype/fx.gd) Just page me. If the ship survives, a regular missile and an VLS explode with a single flash, while a heavy torpedo draws an 2.2 explosion. When hit, only the strike effect is applied. It doesn't have the same exhausting effect.

The weapon·Gatling gun·rail gun·railgun·rocket is hit at launch and the arrival time is set. The target's current position and remaining flight time are used to calibrate the trajectory drawn on the screen. When you arrive, within half of the target radius, you'll start with a target effect and a hit. Missing bullets and decorative rockets remain in their original orientation.

Ordinary bullets are metallic sparks, rails are short, slender turquoise flashes, lasers and prism beams leave turquoise flashes. The rocket leaves a small flame for 0.34 seconds. At the time of the stroke, the rupture is in the center of the hull, such as the main explosion.

Shards are excluded from the number of projectiles and hit calculations. The location of the debris is determined by its creation position, speed, and game time. We use missile avoidance, spacecraft behavior, and an independent random number generator. Once the combat results are confirmed, stop the decision and the clock, and only the remaining explosions and debris will be destroyed. You can see the distance measurement conditions in [21-3 Test results](../plans/archive/21_combat_experience.en.md#21-3--impacts-and-ship-destruction).

`LANDS` is actually one of the damage you can do during engagement. Stack each weapon's engagement time (`w.up`) while the target distance is less than 1.2 of the spacecraft's maximum range. Divide the actual damage of the same weapon/mount method by the sum of `피해량 ÷ 재장전 시간 × 교전 시간`. Aiming, range, avoidance, and over-shoot damage are all affected.

Once the prototype of the faction spacecraft is imported into Godot, it is inspected at the project root. [Check Sockets](../tests/check_missiles.gd) uses a group of all common·VLS ·heavy torpedo. [Battle Measures](../tests/profile_combat.gd) Mixed Fleet Battle and by Faction 3 each dog. 6 the Dog Seeds `COMBAT` Behind JSON Print. `--first-seed` is the starting value of the combat random number and does not change the design seed of the spacecraft.

```sh
godot --headless --path proto --script "$PWD/tests/check_missiles.gd" -- --sky=0 --lights=0
godot --headless --path proto --script "$PWD/tests/profile_combat.gd" -- --sky=0 --lights=0 --first-seed=1 --rounds=6
```

**Command Line Options** (`--` Backwards: `--flight=배` (test flight; `--auto` will fly on its own and end in `--limit` seconds), `--player=세력,… --enemy=세력,…` (both sides of the action: `vanguard`, `corsair`, `sovereign`), `--auto --size=small|large --speed=2 --seed=3 --limit=600 --lights=0 --shadows=0 --sky=0 --msaa=4 --out=파일 --shots=폴더`. The result (win side, remaining spacecraft, by ship class fire and damage, weaponized share, draw calls) remains in `user://shipkit_proto.txt`.

**Celestial body speed** specifies the start screen or `--sky-speed=0`, `0.5`, `1`, `2`. It's an 1. Set the battle course. When you pause with the space bar, rotation and orbital motion, weather and star activity also stop. If you turn off the sky or use an existing stop plot group, the speed selection is disabled.

**Planetary orbital motion** is on the base. If turned off, the planet stays in its starting position. Rotation, moon orbital motion, shadow, weather and asteroid belt keep moving along the celestial body clock. Run `godot --path proto -- --planet-orbits=0` on the command line. This option is disabled for existing projects without a static background or planetary orbit.

The **Lightning** is turned on. It can only be seen around storms of Earth-like and marine planets and storms of gas planets. If you uncheck the Start screen or start with `godot --path proto -- --lightning=0`, clouds, sandstorms and aurora continue to move. If the space backdrop is turned off or there are no planets with lightning, this option is disabled. Once selected, the value is retained even if the background is turned off in the same execution.

### Flight and Fleet Battle

If you change the **N**or**B**during a test flight and return to the**Esc**menu, the last spacecraft is selected. The**Log in**can be turned on and controlled directly on the test flight. Return to the menu and press**Battle Begins** to take charge of both ships.

**Do it again** begins the battle with the same seed. The previous flight time, the time at which the spaceship was calculated and the camera status do not lead to new battles. You can see how [Integrated Inspection](../plans/archive/18_planet_terrain.en.md#18-9--full-integration-tests) compares battles of the same conditions.

### Celestial body observation

When you press **C**on a test flight, it tracks the planet and its moon from star to star. Select the previous celestial body with**Shift+C**. The screen shows the celestial body type, the distance to the surface, the color temperature of the star and the period of the planet in orbital motion. Return to **V** or drag the middle mouse button to unobstruct. Flight directions and maneuvers are the same during observation.

Press **O** in the test flight to stop the ship and show the celestial body that it is tracking. If there are no trace targets, open the last observed celestial body and show the first planet at first. If you turn off space backdrop, static background, automatic flight, and flyt battle will not open close-up.

[Star system](../backdrop/sky_system.gd) records the type of parent planet and the number starting with 1 in the sequence of `moons` arrays on each planet. [Show Name](../godot/prototype/ui/labels.gd) uses this information, so we can also pick a spherical moon that doesn't compute the shadow. If you don’t have all the parent planet information and numbers, mark it as ‘moon’. The details of the celestial body do not display rotation orbital period.

If the horizontal or vertical size of the viewing screen is 0, keep the last camera position and preview time. Once the window size has been restored, place the celestial body on the right side of the list based on the new height. [Monitor screen boundaries](../tests/check_observation_edges.gd) checks moon selection, window resizing, map and flight return.

| Controls | What you can do in close observation |
|---|---|
| List click, **←**·**→**, **Shift+C**·**C** | Select the previous and next celestial body. Moons are classified by type and number under the parent planet. |
| **M**| Switch between the star system map and the proximity screen. On the map, click the star, planet or name tag. Turn off the orbital motion and hide the orbital line.**M** turns on the sound. |
| Drag to left or center button, wheel | Turn the point or control the distance. You can also use it while you're still standing. |
| **Low**·**Night**·**Polar**, **R**| Check the moon on the side of light, on the dark side, and on the rotation axis. Initialize a point in time with**R**. |
| **Space**,double speed button, **Reset** | Stop and replay the preview, or return to the observation start time. The proximity screen is up to 60 times, the map is up to 3,600 times, and I remember the two times separately. |
| **H** | Hide or re-mark lists, name tags, orbital lines and operating instructions. |
| **V**·**O**·**Esc** | Return to the time you started observing, the time of flight, the target being tracked, and the pause. |

The preview starts on the 1. If the flight is paused or the celestial body speed is 0, it is still open. Turn the lights off for a while. The proximity screen shows only the selected celestial body, but retains the shadow that other celestial bodies cast.

### Close-up flight

From the center of the piloting ship to the celestial body surface, it's the largest **32 m, 1.4 spacecraft on the battlefield, celestial body radius 2%**. It's 36 meters when it comes to basic Earth-like planets. You can keep flying sideways because it only reduces the speed towards the surface. The tracking camera also stops in front of the surface, and when the view is clear, it goes back to its original zoom distance.

In a test flight, the [`sky_system.gd`](../backdrop/sky_system.gd) calculates direct sunlight and reflected light based on the position of the spacecraft. The apparent area of the surrounding planets and moons, the ratio of light to color, all in one auxiliary light. At the day and night boundaries, the light is tilted towards the bright hemisphere. Fleet battle and benchmark orientation keep existing settings.

## Distance and parallax in 3D star systems

This is the basic configuration for [`systems.py`](../backdrop/systems.py). Distance is the starting point, and only moon is the center of the parent planet.

| Celestial bodies | Street | Radius | Departure Screen |
|---|---:|---:|---|
| Star | 150 km | 6 km | Right behind the ship. |
| Earth-like planets | 12 km | 1.8 km | Bottom Left |
| Moon | Approx. 3.17 km | 350 m | Planetary right. |
| Gas Planet | 55 km | 5 km | Top Right |

If you specify a seed, such as `--system-seed mist`, the placement, type and orbit of the moon with the 2~5 planets are determined. The nearest of the first two planets is larger and lower, and the left and right positions are dependent on the seed. You can just change the `--body-seed` to reshape the surface in the same batch. The parallax is generated by the 3D position and camera projection. When the camera moved 500 m sideways in the basic arrangement, the Earth's [1280×720 Screen](../plans/archive/30_planet_depth.en.md#compare-flight-screens) moved about 30px and the gas planet about 6.6px.

[`celestial.gdshader`](../backdrop/celestial.gdshader) calculates the location where the sun and the gaze meet the cloud layer. The cloud layers are at the height of 0.9% and 1.2%, respectively, of the radius of Earth and the ocean planets. As you get closer, you'll see mountains and coastlines, and the color of the horizon changes with the distance through the atmosphere. The rings are both up and down on the equator, so you can see them on the side. The terrain is shaded, and we use spherical surfaces to decelerate access.

## Space backdrop (`backdrop/`)

[Background Tools](../backdrop/README.en.md) creates the sky and celestial body surfaces and draws them in pixels in the 3D scene. You can test the layout and lighting separately in your own Godot project.

| Files | Purpose |
|---|---|
| `space3d.py` | The sky generator that moved space -3 d. the Seed One 6 Cotton PNG `params.json` (Sun direction·color). `--colors space` (default, owner pusses), `raw`, `muted`, `mono` |
| `render_faces.gd`, `space3d.gdshader` | Draw the sky as Godot (with space3d.py) |
| `skybox_faces.gdshader` | 6 Shaders in the sky |
| `pixelate_sky.py`, `skybox_faces_px.gdshader` | Pixel Sky (Experimental, the base is a smooth sky) |
| `systems.py`Created, Created `backdrop/system.json` | It records star and planet configuration, moon type, orbit, and terrain file names, and is shared by `proto` and `bench`. [Stage 18](../plans/archive/18_planet_terrain.en.md) See also |
| `sky_system.gd` | Game and benchmark share celestial body time, moon orbital motion and expression positioning, test flight approach slowdown and lighting |
| `asteroid.gdshader` | Orbital motion speed of three orbits, individual rotation, rock, metal, ice surface and impact crater |
| `belt.gdshaderinc`, `belt_dust.gdshader` | Applying planet-induced shades and antishadowing to asteroids and dust together |
| `sky_body.gd` | Squares aligned to the contour of the sphere, optional `Area3D`, distance-by-pixel art size, inclined rotation axis, and distance-by-asteroid belt indication |
| `surfaces.py`, `celestial.gdshader` | The surface data created by the seed is projected onto the sphere per pixel to represent terrain, wind and light. |
| `stellar.gdshaderinc`, `prominence.gdshader` | Calculate sunspots and measles fixed on the surface at the same time and location, and brighten the corona around the eruption |
| `weather.gdshaderinc` | Calculate storm and cloud shadows, lightning, sandstorms and aurora with surface seed and celestial body vision |
| `bodies_test.py`, `bodies_shot.gd` | Create a celestial body sprite (16~512 px) with PixelPlanets and test it with the fleet |
| `fleet_test.py`, `fleet_shot.gd`, `fleet.gd` | Test to launch a kit fleet over the sky (`fleet.gd` is a fleet-deployed common) |
| `nebula_test.py` | Test to contrast the seed × color mode with panorama |
| `ship_shot.gd`, `pp_shot.gd` | Secondary script to invoke GLB at runtime |

Benchmarks and prototypes share the sky and celestial body of `godot/benchmark/backdrop/`. The 6 side of the sky uses VRAM high-definition compression (BPTC / ASTC 4×4), and the surface data is lossless and mipmap. The original PixelPlanets group picks the size-by-size picture as before. See also [Celestial body creation and rendering](../backdrop/README.en.md#default-planet-surfaces).
