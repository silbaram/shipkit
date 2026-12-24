# Flight and fleet command in Godot

[한국어](prototype.md) · **English**

[Shipkit](../../README.en.md) · [User guides](../README.en.md#find-a-guide-by-task) · [Studio screen guide](../12_studio_screen_guide.en.md)

After generating the project, choose fleet battle or test flight on the start screen. Each mode has a different set of controls, listed below.

[Create a project](#game-prototype-and-fleet-command) · [Fleet controls](#fleet-controls) · [Test flight](#test-flight) · [3D Star system](space.en.md)

## Game prototype and fleet command

[Phase 21 Battle Screen and Performance Comparison](../../plans/archive/21_combat_experience.en.md#21-7--integration-tests-and-performance-tuning) · [Measure directly in the same scene](../09_quality.en.md#combat-performance-comparison)

It's a little fleet battle to use Kit's spaceship as a game. 8 step). The kit and add-ons were left alone, and only a few scripts of `godot/prototype/` were created for the game to do (move, shoot, damage, effect, camera, command). It's a test to see if what the kit delivers to the game (size, weapon socket and fire arc, turret nodes, lights, LOD, far mesh) is actually usable.

> If an older `proto/` folder has no `.shipkit-project.json`, add `--out out/proto-32` to the generation command and use `--path out/proto-32` in Godot. See [how refreshes protect your files](../08_godot_projects.en.md#choosing-and-refreshing-the-output-folder).

```
python shipkit.py proto                                   # Create proto/ with scene, add-on, aiming and lighting examples, backdrop and 60 game ships (6 per class, two per faction)
python shipkit.py proto --pack out/game                   # Reuse a pack without bpy
python shipkit.py proto --renderer gl_compatibility       # Use the Compatibility renderer
```

Godot Open `proto/project.godot` with 4.6 (take the spaceship when you first open it, and press F 5 about 10 seconds). Choose action (who fights who), battle size (small version 25 vs. 25, big version 50 vs. 50), antialiasing, light, sun shadow, space backdrop and press "Start the Battle". If you turn on "Watch", the computer will take both sides, and the camera will move around the battlefield. The text on the screen (menu, help, information) is Hangul (there is no Hangul on the Godot base font, so you can borrow a Windows font). The output of the command line `--auto` is in English to match the measurement record.

**Rules:** I'm Vanguard and Sovereign, and my computer is Corsair. You can change from "faction" in the menu to Vanguard versus Corsair, Sovereign versus Corsair, Vanguard versus Sovereign, Corsair versus Vanguard versus Sovereign (command line) `--player=vanguard,sovereign --enemy=corsair`). The ship is divided by the fraction (look) of `fleet.json` (the ship class without that fraction borrows the other one). The bullet is the faction color of the shot ship: Vanguard sky blue, Corsair orange, Sovereign green (the weapon color of the design system). The Vanguard railgun is a long beam of light and a muzzle of light, the Corsair is a thick shell, a amber Gatling gun granary, a rocket that flies three feet, a large explosion of torpedoes, and the Sovereign is a short pulse laser and a thick prism beam with a white heart (0.55 seconds). It’s like painting and avoiding. One small fleet is the battleship 1, carrier 1, cruiser 2, destroyer 3, frigate 4, corvette. 4, Fighter 8, Civilian 2 (Inside It's a transport ship, a freighter, a computer, a miner and a transport ship, and it's twice the size of a big plate. The two fleets start facing each other from a distance of 700 m from the center. There's not a single armada left (if there's any civilian lines left). The game will be played after 10.

![On the fleet command screen, check the power of two factions and the formation of a spaceship.](../../plans/samples/phase29_fleet.png)

### Fleet controls

| Input | Purpose |
|---|---|
| Left click, drag | Select a spaceship (Shift: plus, Ctrl+A: all) |
| Right click | Enemy Spaceships Above: Attack / Empty: Build a large and move to there |
| H, F, Esc | Stop command, move to the selection position once, select and untrace |
| T | Turn on/off tracking of one selected item or squadron |
| C | Track and untrace the two spaceships together. |
| W A S D, arrow, screen edge | Untrace and move the camera |
| Q E, middle button drag, wheel | Turn, tilt, and zoom the camera |
| M | Turn on/off sound in command, control, and test flights |
| Space, + -, F3 | Pause, Game Speed (0.25~4x), Statistics (fps, draw calls, triangles) |

### Combat camera

- Select the fighter and press **T** to follow the ship as the camera approaches. If you pick multiple, the distance changes to the size. Zoom in with the wheel or turn to Q·E and the middle button to keep track.
- Press **C** to capture the selected spaceship and its opponent on one screen. If you don't have a choice, find the two spacecraft engaged within the range, and show them the closest armament spacecraft to both before engagement. If they are caught, follow the survivors. If all the spacecraft you're tracking is hit, you stay at the end.
- In **Log in**, you can click on either ship to follow it or watch the engagement with C. If you control the camera, it stops automatically. Press **V** to alternate between the entire battlefield and its proximity. Both fleets continue to be controlled by computers.

### Combat audio

- Guns, Gatling guns, railguns, lasers and prism beams are different. It's got rockets, regular missiles, vertical launch missiles, heavy torpedo. The vertical launch missile comes out first, and then the engine fires.
- When you move the camera closer to the ship, the launch sound of the ship and its surroundings become clear. The direction of the sound is changed by the camera. At the end of the day, it's just one stroke.
- You can see the sound at the top of the battle screen. If you turn it off, you'll go back to the menu, but if you start a new battle, it's still turned off. To turn it off, start with `godot --path proto -- --sound=0`. On the viewing screen, M continues to be used for map switching. `--auto` is always silent.

### Read the battle HUD

- The number on either side of the top is the number of remaining spacecraft and the first spacecraft to appear. The number of **armament**s that decide to win also includes civilian lines with weapons. In the middle, there is a battle time and a speeding or pause.
- If you put your mouse on the ship without picking anything, the information on the ship floats to the bottom left. If you pick an ally, you can move the mouse and keep seeing its endurance, speed, command, target and armament.
- The **the Crossroads**is the most advanced weapon.**Ready / whole.** is the number of weapons and mounts that have been reloaded. In real life, you have to have a weapon-specific range and aiming direction.
- If you choose several, you can see the quantity by ship class formation and waiting, moving, and attacking orders. The hull ratio is the sum of the remaining durations of the selected ships divided by the maximum duration. In the view, you'll see the top and the camera status.

### Selection and order markers

| Display Screen | How to read |
|---|---|
| Blue Selection Box | Show the ship and the spinal cord in advance while you drag. Shift is the number of spacecraft you've already picked. Press and hold down the previous choice. |
| Mint dotted and circle | Right-click on the empty spaceship to show the direction of movement of each ship and the location of its arrival in a large spaceship. If there's one spaceship on the move, it's a long way to its destination. |
| Red line and aiming ring | Right click on an enemy and the number of spacecraft instructed to attack that target floats. There are no rings for enemies that aim at themselves. |

When you stop with H, the command mark disappears. When Esc is unchecked, the ship continues to execute its existing commands. If you select it again, you will see an in progress command. In the larger fleet, we reduce the travel path to up to 12, and the attack ship to up to 6 per target. The arrival circle and the attacking spinal cord are the same.

## Test flight

![Earth-like planets, moons, and rings from behind fighter jets.](../../plans/samples/phase30_opening.png)

Make sure you drive a single spaceship without combat. Select your ship from the **Test flight**list at the bottom of the menu and press**Flight**. Ship class and by-faction. The camera follows behind the ship, and the ship uses its speed, rotation, and acceleration (fighter 70 m/s, battleship 15 m/s). If you turn on "The target ship", the Corsair spacecraft three (corvette, frigate, cruiser) will stop in front. If it's broken, it'll come back in 4 seconds.

Shoot it yourself. Press the left mouse button (or Ctrl) while shooting. Turrets return to where the mouse points (in 70°, fire arcs per second only) and shoot when they fit into 8°. The fixed weapon is shot towards the bow, and the mouse is in the cone of the weapon (Po/Rail Turret 20°, Gatling gun 22°, Rocket 32°, Prism beam 12°, Railgun 8°, and Missile 60°), and then it is knocked out. It's the first enemy ship on its way to the center of the line. When you put the mouse on the enemy ship, the aiming ring is red, and you aim for it. The green cross is where the bow is pointing. Every time I shoot, the screen shakes a little (railgun is the biggest), and I hear shooting, hitting, and explosions. Sound is coded without files. You can see the number of weapons loaded with "weapons" in the information above. Press G to turn it into an automatic shot.

If the target is outside the screen, the red arrow on the edge points the direction. Because there is nothing passing through the universe, it seems to have stopped flying, so we put cosmic dust around the spaceship to make it visible (maximum speed of 2.5 m stripe, draw calls 1). The key is read on the keyboard and W A S D is eaten while typing in Hangul.

| Input | Purpose |
|---|---|
| W S (up and down arrow) | Throttle Up/Down (as long as you press, back to 30%) |
| X | Stop (Throttle) 0) |
| A D (arrow left) | Turning |
| R F | Rise/Down |
| N B | Switch to the next/previous spaceship. Return to the menu and the last ship will be selected. |
| C, Shift+C | Next·Previous celestial body tracking |
| O | [Close-up](../08_godot_projects.en.md#celestial-body-observation) Open. Open the star system map with M during observation. |
| Left mouse or Ctrl (pressing) | Fire. |
| Mouse | Aim for the enemy ship, then aim for it. |
| Right click on enemy ship, T | Select the target (press T again to move the next nearest ship; the missile will follow) |
| G | Manual Shooting / Automatic Shooting Change |
| M | Turn the sound on/off |
| Middle button drag, V, wheel | Look around, look back, zoom in |
| Space, + -, F3, Esc | Pause, Game Speed, Statistics, Menu |

Far away from the camera, the small background stars are darker, and the light of the engine is enhanced in the stern. In a test flight, when my ship gets smaller, the blue brackets appear. The celestial body observation mode and menus return to the original starlight.

A small ship, a fighter, a corvette, looks like a cube, a rhombus with a battleship and a carrier in the middle, and a circle with a civilian line. If the same side icon is dense, leave a dot for each ship and mark it like an `×25`. `3/8` means that we chose 3 out of 8. The white spot is the chosen ship. For individual selections or attack commands, click the actual position of the spacecraft marked with a dot. If you pick one or raise your mouse, you'll see brackets and health bars.

## Ship data and combat effects

Spaceship size (message box), weapons (`socket_<무기>_N` and its extras: weapon type, turret or fixed, fire arc), turret head size (damage is that big), turret node (`turret_aim.gd` actually turns the turret visible near the camera), and light (`ship_lights.gd`), far mesh distance. Ship class (role) and fraction (look) are read from `fleet.json`. Follow `design_system/tokens/weapons.json` for damage, load, and range from the action weapon (rail turret, Gatling gun, rocket, prism beam). Health is in ship class gloves × length2, speed and turning are in ship class table. The big ship will circle and shoot from a distance (the 0.8 with the shortest gun range), and the fighter and corvette will run and shoot.

**Fleet Battle Balance** is a ship class. Armamented spacecraft deal expected damage per second during engagement, and all spacecraft hit their health by ship class averages in both camps. We've compiled an automatic combat measurement standard for the [Weapons-specific contribution and testing methods](../08_godot_projects.en.md#missiles-and-combat-contributions).

**heavy torpedo** flies slower than normal missiles and has a narrower turning width, but has twice the basic damage of 120. Reload is 8.5 second, default range is 920m. Works with existing GLB `launcher=torpedo` sockets. The VLS and regular missiles retain their capabilities.

### Engine glow and flight trails

- Pressing the W on a test flight will brighten up the beam as you accelerate, and calm down as you reach full speed. When turning to A or D, up to two lines of light are bent along the path of the outer nozzle. If you slow down to X or reverse to S, the long trajectory disappears.
- The same thing works in combat. When you look at the fleet from a distance, the long trajectory and the beams disappear one after another, leaving the old stern. Turn off the lights or run `--lights=0` to turn off the engine glow and trajectory.

### Impacts and destruction

- The shells are short sparks, lasers and prism beams leave blue flashes. Missiles and heavy torpedo explode at the right spot.
- When it is hit, it starts to explode in the center of the hull, and debris scatters at the speed of the ship. A large spaceship has a follow-up explosion towards the player and the stern. Last Strike's damage effect is replaced by a kill effect.
- As you move away, the small debris and explosions decrease in brightness. The projectiles and debris are drawn in one MultiMesh, flashes and explosions in another MultiMesh.

## Launch from the command line

The first time you take a spaceship with `godot --headless --import --path proto`, `godot --path proto -- --auto` prints out the result (win, left ship, by ship class fire and damage, frame and draw calls). The results are also stored in `user://shipkit_proto.txt`. You can add `--player=vanguard --enemy=corsair` (factions on both sides) and `--size=large --speed=2 --seed=3 --limit=600 --lights=0 --shadows=0 --sky=0 --msaa=4 --out=결과.txt --shots=폴더` (save images for each camera scene). The name of the result is faction (`Vanguard+Sovereign`, `Corsair`). The `--flight=fighter_01` begins its test flight directly into the spacecraft. `--auto` When we are together, the ship flies by itself. 8 Every second, we switch to the next spaceship. `--limit` seconds (default) 40 It ends after seconds.) `--shots` Take a picture of each ship. The same seed is the same regardless of renderer, frame rate, game speed, and camera position (the game goes to the 1/60 second fixed phase, and the po always counts in place). Turret is just a picture that goes around the camera.

## Sample combat measurements

After switching to all three fractions (2026-12-19), all three renderers in the measuring environment (no GPU, software rendering, 1280×720, ship class with 6, 60, small edition, 8 speed, seed 3) were all rotated to the end and there were no script errors. The three renderers and the headless run were the same (the fleet won 3:03 and left with 6). Mobile was the same version, but the first two stopped at the first loading (25, 15 minutes). I would draw a spaceship one by one, fill up the shader cache, and circle it to the end (this was only in the labapipe of the measuring environment at the time, as seen in the benchmarks). The first time I got a new project, it was 21 seconds, and the warning was 0. In the re-built bundle after a few Corsair spaceships were changed in design reviews, the three renderers and headless were the same (the fleet beat 2:39 and left with 5 ships), the script error 0, the import 15, and the warning 0. This time, the mobile didn’t stop at the first load. After a new Corsair fighter was created and the navigation lights were fixed (on the same day), the fleet won 2:26 and left with 6 (all four runs have the same editions, script error 0, import 14 seconds, warning 0, no Mobile stops). before changing the class. 4 Squirrel 40 bell bundles, 2 All three of them have the same headless head. 2:47 Win. 8 I was and brought. 14 It was seconds. The frame values are meaningless here, so just keep in mind the draw calls and triangles per frame (average / when most) (if the speed is different, the camera stays the same, so it's hard to keep two groups of numbers in place):

| Grouped | Edition | Renderer | draw calls | Triangle |
|---|---|---|---|---|
| Corsair fighter back (60, 8X) | Small plate (50 ships) | Compatibility | 180 / 320 | 3.4 only / 5.5 only |
| Corsair Fighter Behind | Small Plate | Mobile | 91 / 180 | 3.4 only / 5.5 only |
| Corsair Fighter Behind | Small Plate | Forward+ | 173 / 266 | 3.3 only / 5.5 only |
| Behind the design review (60 type, 8 speed) | Small plate (50 ships) | Compatibility | 167 / 313 | 3.0 only / 5.7 only |
| Behind the Design Review | Small Plate | Mobile | 90 / 177 | 3.1 only / 5.6 only |
| Behind the Design Review | Small Plate | Forward+ | 173 / 280 | 3.2 only / 5.6 only |
| all three factions (60 Bells, 8 (Schedule) | Small plate (50 ships) | Compatibility | 137 / 315 | 2.8 only / 6.0 only |
| The three factions | Small Plate | Mobile | 70 / 179 | 2.7 only / 6.0 only |
| The three factions | Small Plate | Forward+ | 128 / 277 | 2.7 only / 6.0 only |
| faction before (40, 2 times) | Small plate (50 ships) | Compatibility | 155 / 414 | 4.3 only / 12.2 only |
| Faction is | Small Plate | Mobile | 71 / 199 | 4.0 only / 10.4 only |
| Faction is | Small Plate | Forward+ | 155 / 620 | 4.4 only / 12.2 only |
| Faction is | Large plate (100 ships) | Compatibility | 234 / 724 | 6.4 only / 20.2 only |

Most of the time, the camera is attached to the ship (the nearest spacecraft is a fine LOD stage, turret, light, shadow). The effect (cannon, laser, missile, explosion) is a bunch of draw calls 2.
