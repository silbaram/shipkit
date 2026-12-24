# Use 3D ships in Godot

[한국어](godot.md) · **English**

[Shipkit](../../README.en.md) · [User guides](../README.en.md#find-a-guide-by-task) · [Studio screen guide](../12_studio_screen_guide.en.md)

Import a GLB into an existing 3D game and connect turret aiming and navigation lights. For 2D scenes, use [Apply to game in Studio](../12_studio_screen_guide.en.md#apply-to-a-game).

[Import](#import-into-godot) · [turret](#aim-a-turret) · [Lights](#add-lights) · [Collision](#collisions-rigidbody3d) · [Add-on Structure](../07_godot.en.md)

## Import into Godot

Godot Addon `godot/addons/shipkit` with me. Godot I checked with 4.6.3.

1. `godot/addons/shipkit` Copy the folder below `addons/` of the game project. The bundles of spacecraft put the GLB and `textures/` folders together into the project.
2. Project Settings → Turn on "shipkit" in the plugin.
3. If you have imported GLB before turning on the add-on, select it from the filesystem window and reimport it.

Adonis does things when he gets there. The front-facing, collision, and marking material is only used on the ship the kit has made (GLB with `shipkit` in the original node extras) and does not touch other glTF files. Without add-ons, it's the same thing: front +X, socket orientation `basis.x`, collision `StaticBody3D`, LOD is Godot, far mesh is not used (outside the scene), and marking material is deeply pre-passed[Markings](appearance.en.md#markings)).

- **Front direction:** Turn the ship to the front (-Z) of Godot. Mesh, LOD mesh, crash shape, sockets turned together, the imported spacecraft is front -Z, upper +Y, right +X. The direction in which the socket is firing or flushing is `-basis.z` of the socket. The weapon socket checks the front (-Z) and the engine socket checks the back (+Z). The angle of the fire arc is `Basis(Vector3.UP, deg_to_rad(각도)) * Vector3.FORWARD`. You can also pick `shipkit/forward` to `+Z` (in front of the glTF model), Godot to `MODEL_FRONT` or `+X` (as exported). The socket directions are `+basis.z` and `basis.x` respectively.
- **Collision:** If left unattended, an `StaticBody3D` will appear below the body mesh. If you replace the import dock's Root Type with a physical body such as `RigidBody3D`, `CharacterBody3D`, and `Area3D` and bring it back, the add-on moves the crash shape (`CollisionShape3D`) directly below the root and clears `StaticBody3D`. And the root is the body of the ship, so it's just moving and bumping. To do it all at once, change the Root Type in Project Settings → Import Defaults → Scene. Physical values such as weight are determined in the game. The physics engine is recommended by Jolt.[Bump](#collisions-rigidbody3d)).
- **LOD:** The kit's LOD mesh is put into the LOD phase of that spaceship mesh. Write it down.
- **Remote Vessel:** Place the far mesh right next to the original spacecraft with `MeshInstance3D` `<배>_FAR` and `visibility_range_begin` `far_m`. The `visibility_parent` of the original spacecraft node is this node, so if it's closer than that distance, it's just drawing the original spacecraft and its turret, and far mesh. The distance is stocked up to the center of the ship, and you can leave 5% of the distance (`visibility_range_begin_margin`) unblinking from the boundary: from the 1.05 when it goes away and from the 0.95 when it comes. The far mesh also has an LOD step and a shadow mesh. The `shipkit/far_distance` (default 1.0) of the import dock is the value of that distance, and 0 does not make a far mesh. On the 720 pixel screen, the spaceship is about 32 pixels when it changes. To change during the game, fix `visibility_range_begin` on the `<배>_FAR` node. The hidden nodes of the original spacecraft (sockets, turrets, collisions) can move and write as they are.
- **Markings:** The material (`lights`) of the marking and the back lens is the alpha blend at glTF, and the Godot takes this material to the deep sunpath (`TRANSPARENCY_ALPHA_DEPTH_PRE_PASS`). Then each ship gets one more draw calls, and a little marking on the board casts a shadow. The add-on turns this material into an alpha blend (`TRANSPARENCY_ALPHA`), and it's the first thing that's transparent.`render_priority` -128). The markings are always on an opaque hull, so there is nothing to shine backwards, and the transparent in front of it (such as a flare of fire) is drawn behind it. I don’t touch the user-replaced material.
- **Textures:** The ships will use the files of `textures/` together, and the Godot will also import textures only once per file (even if it doesn't have an add-on). The Godot just takes the textured file without a mipmap and turns on the mipmap when the editor draws it in 3D, and the add-on turns on the mipmap and brings it back right after the ship. It's the same way that Godot gets textures from GLB. The user does not touch the hand-tap texture (turn off the mipmap and turn off the 3D detection). The `--embed-textures`-generated spacecraft pulls out textures from each spacecraft as Godot normally does (with mipmap on).

**Anti-aliasing:** The staircase of the ship contours is reduced in the game project settings. I can't wait for the GLB add-on. Project Settings → Rendering → Anti Aliasing → Quality → Replace MSAA 3D with 2 x or 4 x`rendering/anti_aliasing/quality/msaa_3d`). All three renders. FXAA The same screen space only exists for Forward+ and Mobile, and compatibility is only MSAA. The MSAA only smooths the border. The edges of the marking letters are determined by the alpha of the material, since the compatibility of Godot 4.6.3 does not draw alpha to coverage ("Do nothing for now" in the source), and the kit draws the marking with an alpha blend. The cost of the MSAA varies from device to device, so try again with Benchmark's MSAA option.[Benchmark](benchmark.en.md#benchmark)).

A preview of the Advanced Import Settings shows +X in front of the add-on because it is before the touch. I think what you’re really looking for is an add-on.

Godot I checked the game version of 9 on 4.6.3. the Space Shuttle -90 It's like a spaceship and a screen brought back without add-ons. 2~4 Other pixels out of the million pixels 5~45 Dog, just the edges). The normal map and the normal map. The ship that brought the Root Type to `RigidBody3D` will crash into the ground and stop. When you launch an 9, only 5 of the textures are in memory (45 for each spaceship). The textures were taken out from each ship, and the picture was the same as a pixel.

## LOD

The Godot can't read the `MSFT_lod`, so if it's imported without an add-on, it's just the console and the LOD mesh is discarded. Godot When you bring it yourself. LOD Although, of course, the triangle 77~85% the Hull surface (`hull` The material is almost reduced. I can't (fighter_01 and frigate_01 don't have a hull LOD, battleship_02 up to 67%). The hull has a flat shading and a box UV, so the vertices are split at each edge, and Godot is re-attached only when the normal is inside 20° and UV is the same. If half of the hull is left in a non-movable corner, and no more than 25% is dropped in one step, then Godot discards that step.

With the add-on, the LOD mesh of the kit enters the LOD phase of the spacecraft mesh. Each node is an `MeshInstance3D`, and each material has its own steps. If a material is completely lost at some stage, the material will not be drawn at that stage (previously, by drawing a piece of the preceding step, the marking or lens of the preceding step could be left on the lowered hull). LOD, which Godot created itself, is going to change that. Godot moves to the next level when the error is smaller than 1 pixels on the screen. If you grow the project configuration `rendering/mesh_lod/lod_change/threshold_pixels` (default 1.0), it will decrease earlier.

Godot 4.6.3I looked at the 1280×720 screen. fighter_01 Onscreen 70 Triangle until pixel width 3,252 The dog, and 35 Pixels 806 Dog. 18 Pixels 392 Just a dog. battleship_02 121 Pixel Width 3,624 The Dog 's 1,804 Just a dog. If you look closely at the reduced level, the back is below 0.2% on the spacecraft screen.

The shadow and depth are represented by a shadow mesh with only the position of Godot. The renderer picks a step from the mesh it saw and draws it out of the shadow mesh, so the add-on also re-creates the shadow mesh into the kit's step. The old add-on left the Godot's shadow mesh (the Godot magnetic step, not so often) intact, and the Godot died the moment it drew the spacecraft's shadow to a distant level when it turned the shadow on the Compatibility renderer. Bring the old add-on back.

## Display a fleet

Godot 4.6.3 Game Board 80 ships (before switching to all three fractions): ship class 10 Imam 8 ships, regular. 46 ships and the Outlaw 34 I'll show you ships. I looked at the camera from 2,500 m to 25 m. Since there is no GPU in this container, you can only trust llvmpipe draw calls and triangle count. The number of frames must be measured on the actual device.[Benchmark](benchmark.en.md#benchmark)).

- **Import:** No error/warning (80 ships 13 sec). All of the 984's are equal to the number of LOD steps in the shadow mesh.
- **draw calls:** Each ship is made of material, one for turret head and one for barrel, the fighter 5~8, corvette 6~11, frigate 6~12, destroyer 12~19, cruiser 12~20, transport 5~9, It's a miner 5~8, a carrier 6~11, a battleship 14~21, and a large cargo ship 5~8. There are 2 spaceships out of the distance that turn into far meshes, 160s if all 80s are far apart, and 223s at 606m (except for 1280×720, shadow).
- **Triangle:** When LOD is turned on (off), 2,000~2,500 m to 5 million 6 thousand (9 million 5 thousand), 606 m to 5 only 5 thousand (11 million 5 thousand), 236 m to 2 million 4 thousand (6 million 5 thousand), 147 m to 2 million 3 thousand(3 million 8 thousand), 92 m to 9 thousand 6 Bag It's a dog (1 million 2 thousand 6 hundred). 57 In m, they're both 7~8's. The far mesh is both.
- **Tag:** If the LOD is on and the string screen is on, then within 64 m, the spaceship pixel will be less than 1% (36 m) 0.13%, 25 m 0%). 72~103 In m 3% (Backwards. 100 the carrier's back, window, and stillness, 147 In m 8% A few pixel distant spacecraft. 11~27% elsewhere, dispersed. 1 There were no pixels, no windows, no backs, no bumps. The first LOD (1920×1080) of each spacecraft is different from the 5~10% (by ship class) of the spacecraft's pixels: destroyer 6.3%, miner 8.1%).

Two sets of 80's, two 160's, turned on the far mesh and retread the draw calls (the 1280×720 screen, up to the sun shadow 3,000 m, distance from the camera to the center of the ship cluster). 1,500 They are all distant ships.

| Renderer | Remote spaceship off (1,500 m) | Remote Spacecraft 1,500 m | 700 m | 400 m | 150 m |
|---|---|---|---|---|---|
| Compatibility (including mobile, web, GLES3, shadow) | 4,624 | 960 | 1,362 | 2,236 | 4,595 |
| Mobile (Vulkan, the shadow can be almost the same separately) | 796 | 160 | 166 | 232 | 330 |
| Forward+ (Vulkan) | 992 | 176 | 217 | 306 | 563 |

The shadow of Forward+ is 1,824 → 392 at 1,500 m. Mobile and Forward+ draw a spaceship using the same mesh at a time (80 x 2 suits) with fewer numbers. If the spacecraft is all different, it's closer to the compatibility. Triangle count is almost the same when turned on or off (from 11 to 13 million). All three Renderers turned without error. 64 ships (8 The first two tests of the ship class are compatibility. 3,870 → 768 The dog, mobile 612 → 128, Forward+ 707, and 144. The spaceship has increased.

If the original spacecraft and far mesh are drawn in 1920×1080 at a changing distance (80 ships × two directions, the spacecraft is 48 pixels wide on the screen, 120~400 pixels) then another pixel (brighter than the car 24/255 pixels) is the spacecraft. It's the 2.9% of pixels, and the largest is 9.7% (the 18 pixel of frigate, 186 pixels). Scattered 1~2 pixels (marking, back lens color, cockpit glass, one line of edge). After leaving the markings in the LOD phase, the small markings (2~4 pixels) disappeared at the moment of turning into a distant spacecraft rather than the first LOD, slightly larger than the previous 64 ships test (2.0%) (with the same spacecraft, the distant 124 images remain on the 128). Before we could save the window to a distant spaceship, the window was turned off at the moment of change, and the median value was 5.1%, the largest being 32% (frigate). The spaceship that turned the turret is more rigid as the turret rests. 48 Battleship in ships Test 5~11%).

## Aim a turret

`godot/examples/turret_aim.gd` turns the turret toward its target. Shooting is a game, and this script turns the turret around and tells you which socket is aiming for the target.

1. Put an `Node` under the imported spaceship scene and paste this script.
2. Give `target` a target node, or call `aim_at(위치)` in your code. The `aim_at(null)` turns back to the rear.
3. You can shoot from the socket that `sockets_on_target()` returns. The target is in `tolerance` (1 degrees) and it's the turret socket in the fire arc.

- Head turns to `rotation.y` and barrels to `rotation.x`. Rotational speed (`yaw_speed` 90 degrees per second, `pitch_speed` 60 degrees per second) and barrel angle (`min_pitch` 0 degrees ~ `max_pitch` You can change the 75. Turret moves under the spacecraft in the same code.
- If the target is outside the Turret's fire arc (`arc`), the Turret returns to the front. Firing arcs are horizontal. So even if the turret on the spacecraft turns towards the target below the hull, if the barrel doesn't go down that much, it won't be in the `sockets_on_target()`.
- The socket is above the barrel axes, so if you take the barrel, the socket will run along with it. The example calculates to this height, so that the firing line from the socket passes through the target.
- Front of import (`shipkit/forward` the " New Year " `forward` Fits: +Z `(0, 0, 1)`, +X-side `(1, 0, 0)`.
- Test: 80 The Ship Class 10 The Turret 159 As a dog, you've got a target in any direction from a ship that's turned around. 8,948 I pointed. The 0.0004 was the most out of target. The target 592 out of the fire arc was all back to the front. Root Type `RigidBody3D` The first ship to be loaded with +Z and +X. 36 It was like the ships test.

## Add lights

`godot/examples/ship_lights.gd` is an example of a flare on a light socket. It's not an add-on, it's a script that's supposed to be fixed.

1. Under the root of the imported spacecraft scene, put an `Node3D` next to the spacecraft node and paste this script. When you put it under a spacecraft node, it hides together when it turns into a far mesh, and the light goes off from a distance.
2. That's it. Read the socket once and draw a single `MultiMesh` of the plane (one draw calls per spaceship).

- Flares are squares that look at the camera, and they're drawn on the screen. In the middle is white, and around it is a glow that goes off in the back color. If you turn on the glow of `WorldEnvironment`, it will spread further.
- Blinking is calculated by the shader as `TIME` and `blink` of the socket, so the script doesn't have to be framed every time.
- Onscreen `min_px` (3 It doesn't get smaller than a pixel, so even distant spacecraft can see the light. The back of the hull is obscured by the hull, while the left and right navigation lights and taillights are blurred when the back is opposite.
- Changeable values: Type size (`size_by_kind`, Lens size multiples: navigation lights 5, tail light 5, beacon 6, flash light 8), Brightness (`energy` 3), `min_px`, ON and OFF`lights_on`). If you change the front direction of the import (`shipkit/forward`), you can also change `forward`.
- Test (Godot 4.6.3, Compatibility): All 8s are painted error-free, and draw calls are increased one by one per ship. 30 When I measured the 240 frame with fps, the taillights were always on, and the beacons and flashing lights were blinking.

## Collisions (RigidBody3D)

I hit the ship that brought the Root Type to `RigidBody3D` with zero gravity, without deceleration (first ship class 6 48 ships, back ship class 8 64 ships, ship class 10 80 ships).

- **Use a physics engine with Jolt:** Project Settings → Physics → 3D the Physics Engine `Jolt Physics` Change. Godot The default value of 4.6.3 (GodotPhysics3D) is sometimes not able to make contact with the large convex shells, so it will be dug for a few ticks without being pushed. Two battleships in front. 25 M over s. 5.5 I slipped and slipped. In any direction. 120 the Blitzkrieg 1.5 More than m's. 1~2 It's time. Even if the Godot turns into a convex shell made of mesh (2, the deepest 6.2 m), it's not the kit shell. Jolt 0 The most (deepest) 0.8 m) and the same ship class, carrier and battleship, fighter and carrier face to face 25 M per s 0.8 Stopping or slipping in m. 64 Jolt 0 The most (deepest) 0.7 m), GodotPhysics3D 0 The most (deepest) 1.5 It was m. The 80 ships (including the destroyer and miner) is Jolt 0 (the deepest 1.1 m), GodotPhysics3D 0 (the deepest 0.8 m), and the destroyer, the miner, and the cargo ship. 18 The Two - Sided 25 M/s at Jolt 0.8 Stopped or slipped inside m.
- **Price:** `RigidBody3D` Its weight is 1 kg, which is the same as battleship and fighter. `mass` is determined by the game (in the test, we used a ton of 10% in the volume of the box wrapped around the ship).
- **Quick Ship:** The fighters are thin (0.8~1.6 m) so that when they meet each other, they can pass each other from 75~150 m/s (2.5~5 m per tick). In the back and forth, there were no pairs from Jolt to 300 m/s. The fast spacecraft turns on the `continuous_cd` (blocked from Jolt to 150 m/s). The faster you do it, the more physical ticks (`physics/common/physics_ticks_per_second`).
- **Cost:** 0.5 ms(Jolt) per frame, in the scene where the 48 ships collides (15 seconds, contact 250~330 times) 1.6 ms(GodotPhysics3D) (based on this container CPU). 64 ships (contact 440~580 If it is 0.5 ms(Jolt), 3.0 ms(GodotPhysics3D It's me. 80 ships (contact 900~1,020 If it is 0.4~0.65 ms(Jolt), 3.0 ms(GodotPhysics3D It's me. The collision is one convex shell per spacecraft (point 50~253). There's no spaceship that bounces out or is in position, and there's no spaceship that's superimposed.

## Limitations

Godot I've seen the game 9 on 4.6.3. `shipkit` Turn the add-on on or off, turn the Root Type into a physical body, and enter without error or warning. material(vertex colors paint, emission intensity, normal map, metallicity and pasting), sharing texture, tangent (Godot is created when importing), collision convex shell (`ConvexPolygonShape3D`), socket value (`get_meta("extras")`) are read correctly.

Godot The 4 did not read the Draco compression and did not use it on purpose.

Khronos Official Site glTF Default grouping for inspectors 60 Dog GLB (game, hi 30 None of them are wrong. Tangent didn't put it on purpose. If you put it in, the file will grow to about 50%, and you create it yourself when the game engine loads it. So there's still a tangent warning from the inspector. The LOD mesh and far mesh outside the scene are "unused nodes", the `MSFT_lod` is "extensions unknown by the inspector", and the outer texture is known as "write URI in GLB", which is a guide, not an error or a warning.
