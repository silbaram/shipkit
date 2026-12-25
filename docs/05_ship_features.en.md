# 05 Ship features

[한국어](05_ship_features.md) · **English**

Each feature is described in terms of **what it does, how it works, where to find the code and what you can adjust**. See [Hull materials and rendering distance](guide/appearance.en.md), [Weapons and turrets](guide/weapons.en.md) and [Import 3D ships](guide/godot.en.md) for examples and measurements.

## Shape

### Hull and chamfers

- **What it does:** Extend the section back and forth in the middle box, and cut the long corners back and forth to an octagonal side of 45.
- **How it works:** Extend the end of the section (`sg.extrude_face`) to `scale`, `offset_z`, `rot_y`. `chamfer()` cuts the edges back and forth. The name of the new face is changed (as is the case with the law). No parts, lumps or decorations are placed on the sheared band and small pieces (`bare`) and thin wrinkled pieces (`thin`).
- **Where to find it:** `shipspec.build`, `geometry.hull.chamfer`
- **Value:** The `chamfer` of the hull file and the blueprint (if not 0.15~0.3, `0`, then the box). Look at section [03 Parts and recipes](03_parts_and_recipes.en.md).

### Surface details (greebles)

- **What it does:** Each side has a grid box, armature, antenna, cylinder, disc, sphere, window.
- **How it works:** Pick a different number from each address and select a type from the `style` table. Orders are made as `ORDER` (Engine → Armature → Grid →...). Don't stick balls on the bow, keep the end of the bow clean.
  - Armature (`add_plates`): Leave a border and divide it into 2~6 plates across the long side and raise it to a different height for each board. 22% is a dark vent, and some are small chunks of machine space.
  - From Vanguard frigate to battleship, if the central lower part is empty, place keel gloves and a rear maintenance cover that narrows to the rider. The fixed vertical launcher measures the actual outer and narrow sides of the deck, making perimeter gloves only when there's enough space in the four directions. Keep the base height and launcher.
  - The long side gloves under the turret are divided into four lines. A small maintenance cover is placed on the back in Vanguard and on the front in Corsair. Vanguard vents have a reinforcement plate between the two pairs. Maintain a wide outer shell and two-line vents in Sovereign.
  - Grid (`sg.add_grid_to_face`): Fix the original constructor and split its sides. The original was pushed up to four if neighbors buried the turret. Box height 0.02~0.07 (Original 0.025~0.15 It's it.
- [Armature placement and steps](../shipkit/geometry/armour.py) is made in `geometry.armour`, vents and normal outer plates are made in [`geometry.hull`](../shipkit/geometry/hull.py). The [`shipspec.build`](../shipkit/shipspec.py) secures the equipment and marking position first.
- **Value:** I have a recipe `style`.)`LOOKS`)

### Close-up detail (the trial `ultra`)

- **What:** machinery bays, turret armour, nozzle interiors, a cockpit, hatches, vents and thrusters built on top of the finished ship. The ship itself does not change.
- **It depends on the class:** carriers, freighters and battleships get armour plates all over the hull. The other seven classes keep their smooth hull and carry only a few props, because plates on a small ship come out small and read as brickwork. A class gets plates when the lowest value of its recipe's `size` is at least `closeup.PLATED_M` (28 m).
- **How:** the ship is built once more with round parts cut four times finer (three times on the smaller classes, `round`). Plates and props are sized in metres from the ship's length. Props are not ready-made model files: each is built on the spot for its place, the seed and the faction. Places with a marking keep a flat plate or stay empty, and the marking is laid on top again. Paint and wear (`--wear`) sit in the same places as on the `hi` ship, so they do not change as it moves away. A turret whose fittings would touch a neighbour as they turn goes without them.
- **Where:** [`geometry.ultra`](../shipkit/geometry/ultra.py) (shapes), [`closeup`](../shipkit/closeup.py) (adding the levels)
- **Value:** `geometry.ultra.STYLE` sets plate size, the mix of big and small plates (`mix`), gaps, bolts, wear and the number of props (`props`) per faction. Vanguard has wide plates, Corsair worn ones with wide gaps and many props, Sovereign large smooth ones and few props.

### Three factions (`look`)

Each ship has one action. [design_system/](../design_system/README.en.md) Follow the three concepts and use the value as the old name. `regular`, `outlaw` AQUA) `sovereign` It's added. The fraction is set first, and the part follows the recipe of that fraction (`"looks"`).

| | Vanguard Navy `regular` (vanguard) | Corsair `outlaw` (corsair) | Sovereign `sovereign` |
|---|---|---|---|
| Silhouettes | Two-pronged bow (rail bow `prow_rail`), low and flat bridge, cobblestone engine compartment, forward-turned arm | Asymmetry: y) armament boom(`boom_*`, Left-Side(+y) Truss Engine Room(`bay_*`: Silvery low temperature sphere, copper heat sink, amber furnace), black visor bridge | White covers hull(`hull_sovereign_blade`), turquoise light groove bow(`prow_lance`), gilded panorama bridge, ring engine cylinder(`nacelle_halo`), fighter front prism pod |
| Nozzle(`LOOKS nozzle`) | Angled octagonal `square` | Thick Collar `ring` (two lines if more than 4) | GUMTE AND LIGHT COLLAR `halo` (Mid Dark Conical) |
| Color(`paint.FACTIONS`) | Slate side, light gray top, charcoal bottom | Dark graphite (side brightness 0.17), when shot color (brightness × 0.92, saturation × 0.85), padded plate 12% | Pearl white, obsidian base and shoulder seams (`cowl_seams`), champagne gold (`trim` material) |
| Finish (`paint.FINISH`: hull metallicity / roughness drainage, cockpit glass, teh) | Matte Titanium 0.2/1, Blue Glass | Forged Graphite 0.32/1, almost black visor glass, copper | Satin Ceramic 0.08/0.48, Amber Glass, Gold 0.85/ 0.24 |
| Light (Engine, Disc, No-Sim) | Ice Blue - green | Amber | Turks |
| Weapons | rail turret `rail_cannon`, vertical launcher `vls`, bow railgun | Autocannon Turret, Gatling gun `rotary`, Rocket Ford `rocket`, torpedoes | Gold ring upper laser turret,prism beam `prism_beam` |
| Decoration | Armature, Machine compartment 8%, Antenna·No sphere | Machine compartment 35%, upper·side·bottom 35% without decoration, more armature, cylinder instead of antenna | Machine compartment 4%, antenna·No bulb·No source |
| Mocha | 0.18~0.28 | 0.14~0.22 | 0.24~0.34 |
| Brightness difference on each side | 2.5% | 6.5% | 1.5% |
| Markings | Clean stencil, crimson·cobalt line(`str`) | Old letter, no number or whatever, shot mark 45%, orange shot`sla`) | Short numbers (SX -01), ring and wing sentences (`sovereign.0~3`), gold lines (`lin`), no warning stripes |

- **Faction Rate:** Recipe `"looks"` of `share` (all three without it) 1). The number seeded kth spacecraft is then taken in proportions (heavy round-robin: `_01` Vanguard, `_02` Corsair, `_03` Sovereign in the same ratio). For every ship class, you can select 3 and all three fractions will appear.
- **by faction recipe:** Overwrite the recipe key for every action like `"looks": {"outlaw": {"share": 1, "hull": [...], "nose": [...], ...}}`. The `"looks": ["regular"]` of the slot runs only on the faction's spacecraft (if not all). The action may overwrite the `must` (the `boom_` instead of the Corsair fighter arm). `bay_`).
- **Change Decoration`LOOKS swap`):** Change the type of decoration chosen by the action to something else (the random number is the same, the parts are not changed). When the antenna disappears, it becomes a window band. design_system Bans antenna towers and masts.
- **Obsidian seams (`cowl_seams`, Sovereign):** Select the oblique strip above the center of the chamfer (`bare`), and cut the horizontal corners of the two neighboring strips in the 40~60% digit (`SEAM`) twice, followed by the middle piece in the `hull_dark` (Sovereign is the base obsidian color). There's a black line that goes along the shoulder, and it looks like a seam with a white cover. When I painted the entire band, it became a wide black plate, and I switched to a seam. The band at the end of the bow and tail is just the outside.
- **Where to find it:** `geometry.blueprint.LOOKS`, `geometry.hull.cowl_seams`, `paint.FACTIONS`, `paint.FINISH`, `paint.TONE`, `paint.faction_colors`, `roles.look`, `roles.shares`, `roles.recipe_for`, `roles.marks`
- **Value:** The recipe `"looks"`, `build --look vanguard|corsair|sovereign` (also `regular` and `outlaw`), the blueprint `look` and `fleet.json`. `look` `faction`

### Asymmetric Corsair boom and engine room

- **What it does:** The Corsair spacecraft has a long boom with weapons on the right side and an open truss engine room on the left side (+y). It's not symmetry.
- **How it works:** Before symmetrical copying, both are made on the +y side (part type `boom`, `bay`; the +y side of the section is `occupied`, avoiding the marking, decorating, lamps, etc.). Symmetrical Copy Back `one_sided()` Remove the boom copy of +y and the engine room copy of y, and move the boom weapon socket and turret to y. The fire arc only copies the socket y > 0 into the mirror, so the boom weapon is one. The fleet.json still has the weapon, and the LOD does not assume symmetry.
  - Boom (`add_boom`): A long box that fell into two braces on the hull, narrowing the front. Put the weapon on top (`top`), bottom (`bottom`), and front (`front`).
  - Engine room (`add_bay`): Darken the side, erect pillars, ribs, X-beams, railings. Silver low temperature sphere (`spheres`), luminous furnace (`core`), and an oblique copper heat sink (back)`radiators`).
  - Corsair fighter (concept picture) `design_system/references/type2_corsair_fighter.jpg`): Boom(`boom_fighter` It's in the Hull.) `out` − 0.04 The front is a flat plate with a lower plate on top and a gloved forehead (on top of the weapon) `brow` There is. The 6 extension Gatling gun (`weapons.gatling`: motor pail, cover ring, open barrel six, fastening ring, open muzzle brake drum wrapped in muzzle; socket `rotary`, fixed), deep buried honeycomb rocket pod (`weapons.rocket_box`: 3×4 tube, dark front plate; socket `rocket`, fixed) on the bottom. Engine room(`bay_fighter`, `cage` + `armour` It's a long cage with a hull: a titanium column and a brace (X on the top of the open), a silver sphere in front, a large amber roost with a column-height bar behind it, and a copper board across the back. `roof`, `roof_len` Then we have the upper part of our back, and the lower part of our back. `ledge` And you and your great-great. `bay@<면>/armour`, hull color). Thick pipe casings attached under the jaws (`_rad_pod`, `hang`, `drop`, 0, `cowl`: part `bay@<면>/pod` hull color, copper pipe three along the outer top (`pipes`), copper sleeve two, deep dark inlets in the front cover and amber light on the bottom). If you have only `pod` and no `cage`, then it's a side-by-side bucket (Copper Loop `fins`), and the other Corsair spacecraft's cage (`bay_truss`, `armour`, etc.) is still there.
  - Miner's Drill Boom (`boom_drill`): Put a drill (`_drill`, 10, 2, tooth 7, pivot boom) at the front end of the boom instead of the weapon. The drill remains only y with the boom.
- **Balance:** One part shifts the center of gravity. The `check` fails when its center of mass exceeds the 12% (the asymmetric equilibrium limit of the `checks.ASYM_COM` design system 04) of the spacecraft's width at the center of gravity.`lopsided`). There's a lot of Corsair spaceships right now. 9.7% It's me.
- **Where to find it:** `geometry.outfitting.add_boom`, `add_bay`, `_rad_pod`, `one_sided`, `ASYM`, `checks.ASYM_COM`, `weapons.gatling`, `weapons.rocket_box`; Joonkyung `shipspec.add_sight` (Parts `lgt@sight`: the same material as the lens, `export.lamp_uv` in red), `tiers` in canopy `add_canopy` ·`frame`
- **Value:** Parts `boom_ordnance`, `boom_rotary`, `boom_turret`, `boom_torpedo`, `boom_drill`, `boom_fighter`, `bay_truss`, `bay_small`, `bay_reactor`, `bay_fighter`; The Hull Recipe `anchors` `boom`, `bay` (Corsair fighter: recipe) `looks.outlaw.anchors` Boom `base`, engine room `R0`. Hull `hull_corsair_fighter` moves boom to `F0`, engine room to `base`.

### Bow (`prow`)

- **What it does:** Vanguard battleships, cruisers' two-pronged rail bows (middle-row railguns), Sovereign's light home bows (`prism_beam`), and the fighter's small prong nose.
- **Where to find it:** `geometry.outfitting.add_prow`, Parts `prow_rail`, `prow_lance`, `prow_fighter`, `prow_needle`

### Connections on mission variants

When `--variant` is created, `shipspec.build` turns on `joints` for the parts in the series. The assembled parts change shape, and the material list and sockets are maintained.

| Parts | Standard to determine the shape |
|---|---|
| bridge | Place a dark seam and a tilted gear box on top of the window strip. Skip to bottom keel. |
| engine nacelle | It's narrowed in front of the nozzle, stretched out, and made a binding ring. Combine the lengths of the three sections to maintain the existing nozzle position. |
| Corsair Heatsink | Put two rows of transverse tubes that pass heat to both ends of the copper heat sink. |
| Reconnaissance and Exploration Sensors | Hold the pedestal as much as the deck slant and attach the support to both sides. The receiving plate, grid and optical lens distinguish the fraction. |
| Side Glove | Place a dark pedestal and a sloped border inside the board, and keep the gun thickness as a recipe. |

## Engines

- Divide the end of the stern and the end of both engines into squares. [`add_engine`](../shipkit/geometry/engines.py) digs a dark plate into the border of each square, and `add_nozzle` builds an outer shell, inner wall, and emission section on it. When the squares are elongated, the nozzles also increase to a maximum of 1.6 versus 1.
- The bright side (`exhaust_burn`) is a lump of each nozzle. So in [Export](../shipkit/export.py), the area of these sides is weighted, and we're going to put `socket_engine_*`. Heat discoloration and shade are left in the outer metal, and the light inside is not obscured by the shade.

| nozzle | Structure visible from the stern |
|---|---|
| Vanguard `square` | The angled edge of the nozzle (`rim` Wear a hood on both sides. The dark walls and jaws inside cover the mission. |
| Corsair `ring` | At the end of a sloping cylinder, there are four sides of the clamp (`clamps`). If the nozzle at the end has an even number of 4's or more and a height of 30%'s or more, collect in two rows. |
| Sovereign `halo` | Inside the gilded `trim` there is a glowing funnel (`glow`), in the middle of which is a dark cone (`plug`) with a step difference. |
| Faction is uncertain. `bell` | The 12 glows only on the inside of the dark jaws with a funnel and throat. |

- **Engine Cylinder Options:** `nozzles` (1 or `[가로, 줄]`), `sides` (8 = octagonal barrel), `intake: "halo"` (golden frame in front, shiny rings, dark The `louver` is long. There are n dark scales on the face; instead of armatures).
- **Where to find it:** `geometry.engines.add_engine`, `add_nozzle`, `NOZZLE`, `NOZZLES`, `geometry.superstructure.add_nacelle`, `roles.expected_engines`
- **Value:** recipe `engines` (the number of nozzles at the back end). One engine nacelle adds one nozzle `nozzles` (symmetrical pair, double).

## Weapons

### Weapon types

| Weapons | Shape | Shh. | Code |
|---|---|---|---|
| `cannon` autocannon | Beveled Gloves Turret, Cylindrical Carriage, Round Barrel 1~3 pcs | Turret is | `weapons._cannon` |
| `laser` Laser | Both supports and cylindrical axes, capacitors, long barrels and condensing collars. Sovereign puts the emission lens inside the muzzle. | Turret is | `weapons._laser` |
| `missile` Missile | Deck vertical launcher / launcher box / torpedoes launcher(two long tubes) / fighter rail | Pinned | `weapons._vls`, `_missile`, `_torpedo` |
| `railgun` railgun | Long Rail Shiny Coils Between Two Lines | Pinned | `weapons._railgun` |
| `rail_cannon` rail turret (Vanguard) | Side glove wrapped in a swivel shaft, back block, two-line barrel 1~3 rails, shiny coils | Turret is | `weapons._rail_cannon` |
| `rotary` Gatling gun (Corsair) | Six guns in front of a cannon and a fixed ring. | Turret is | `weapons._rotary` |
| `rocket` Rocket Ford (Corsair) | The box on the footrest and the dark projectile grid inside.`tubes`) | Pinned | `weapons._rocket` |
| `missile` + `"launcher": "vls"` (Vanguard) | Arrange a single hatch lower than the border above the low glove block. | Pinned | `weapons._vls` |
| `prism_beam` prism beam (Sovereign) | The two gold guides of bow(`prow_lance`) and the emission section in between | Pinned | `geometry.outfitting.add_prow` |

Turret is up and down the hull, wide side of the pedestal towards the deck. The Sovereign wears a gold pedestal (`trim`), while the Corsair autocannon has a slanted shield plate and a fine gun inside, even when running on the protruding arm.

Part type `turret` is placed above the hull (or below the `"face": "bottom"`), and `tipgun` is placed at the end of the arm.

### Weapon mounting (`weapons.mount`)

- A line in the x-direction (on the face) `count` Stop it. You only run as fast as you can get in.
- The size of the face is set to **The height of the man h**. The order of the parts does not change the size.
- **Turret Thickness** specifies the final size and barrel length. Move the center back so that the end of the barrel and the back of the rotary plate are in one place and reduce the size if necessary. On the slopes, set the height of each turret separately and bury the underside of the base on the deck.
- The **Stand** is used for railguns and forward launch tubes that need to be cleared. Rotators and VLSs are attached directly to the deck.
- **Railgun Place:** If the turret stops in front of the unturned railgun, change the position of the two.`roles.fixed_forward`).

### Turrets

`clearance.py` rotates the head and barrel to each axis to find the angle that intersects the hull, back, bridge, and stationary neighbor turret. A fixed ring in the same turret can be removed from the test because the face property `turret` is equal to `-2(t+1)`. Place a margin of rotation from the front and record the firing direction and overlapping points on `arc`. The aiming example for Godot applies the same limit to changing and returning goals when there is a rotation limit.

- **What it does:** A rotary weapon (autocannon, laser, rail turret, Gatling gun) is divided into fulcrum (hull), head (left-right) and barrel (upward). Guns and lenses move with barrels.
- **How it works:** When constructing the plane, write down the integer properties `turret`, head `2t+1`, and barrel `2t+2`. When exporting, `export.split_turrets` separates the head and barrel from the mesh at this value. The other side of the symmetrical turret. The node is `turret_<무기>_N` > `turret_<무기>_N_gun` > `socket_<무기>_N`.
- **Rules:** All turning pieces must be below the socket height (autocannon 0.85 r, laser 0.8 r). The light from the fire arc starts from the socket, and if it's inside the mesh, it's read to the 0. Pieces are made of y symmetry (turret under the spaceship flips to z).
- **LOD:** Without reducing it to Decimate, reduce the number of round faces to rebuild.`weapons.build_turret(t, d)`, `SIDES`). Step 1~3 reduces the number of faces → joins with a barrel → decreases further. Paints and shades from the original shape.`export.copy_paint`). If the triangle doesn't decrease, or if it's less than 12, subtract that step.
- **Where to find it:** `weapons.py`, `export.split_turrets`, `export.make_lods(..., meshes=)`

### Firing arcs (`arcs.py`)

VLS first examines the way out of the hatch, above or below the ship. The distance from the outside of the hull to the front is `launch_lift_m`. In that position, do a frontal test like a fixed weapon.

- **What it does:** Each weapon has a direction to shoot without being blocked by its own spaceship.
- **How it works:** On the socket, for every 5 degree (`STEP`) from the top to the 3 times the ship's length, make sure it fits the ship (BVH). Turret is one of the horizontal and 3 degrees, and if you open one of them, the direction is open. The fixed weapon checks the front and left and right 4 degrees. It does not prevent the back-to-back markings.`lamp_faces`). Divide the open direction into sections (`intervals`) and write the overlapping intervals to the rotation limit of the turret as `arc` and `free_deg`.
- **Angle:** 0 = front, +90 = left(Blender +Y), 180 = back. Subtract 180 from the back. `[100, 260]`).
- **Check:** The fixed weapon must have an 4 degree (`FIXED_CONE`) open front and left, and the turret must have an 90 degree (`MIN_TURRET`) or more open. Otherwise, it will be re-generated like a balance test.

## Paint

### Materials

The material is 8, and all spacecraft use the same material and texture. Each ship's different colors are in vertex colors.

| Materials | What it does | Features |
|---|---|---|
| `hull` | Painted Plate | Plate pattern, roughness, normal texture, metallicity 0.15 |
| `hull_lights` | Window | Window Texture, Emission Century 4 (`paint.WINDOWS`) |
| `hull_dark` | Dark panel, machine, inside nozzle | Metallurgical 0.3 |
| `exhaust_burn` | Engine Flame | Emission |
| `glow_disc` | emission Disc, Deck Inductance Lights | Emission |
| `canopy` | Cockpit Glass | Smoothness, color is faction-by-faction (top close table) |
| `lights` | Back lens and marking | decal atlas, alpha blend, etc. Lens emission intensity 8 (`paint.LAMP_GLOW`) |
| `trim` | Metal Te | Plate texture, metallic 0.8, roughness 0.3. Sovereign gold, Corsair copper heatsink and silver low temperature tungsten, `halo` nozzle Te. One more draw calls, and one more hull in the far mesh. |

Let's put the emission intensity in glTF `KHR_materials_emissive_strength`. material is the way the glTF export reads it.`paint._material`).

### Vertex paint (`paint.paint`)

- For each part, choose the color to paint: upper·side hull color, lower side darker, turret·gun·armband·cargo rack is light, and arm panel is very dark.
- Each side has a little bit of light.`TONE`).
- **Highlight:** One or two places per ship (`ZONES`: nose end, arm end, back lump, hump, bridge roof, engine nacelle front end). Reduce to recipe `accent_zones` and set it directly to blueprint `paint.accent`.
- **Cargo:** Each container has three colors, the vertebral circumference tank has one color for each ship, and the ore has two colors for `ORE`. The color list will be faction (`FACTIONS` `cargo`, `tanks`: Vanguard is gray·slate·blue gray·charcoal, Sovereign is pearl·silver·champagne gold·black) and without(Corsair) `CARGO`, `TANKS`.
- **Faction Hitting:** The top and top side are `upper`, the side is `hull`, the bottom is `belly`, the arms and armbands, etc. `metal`. The faction spaceship does not paint the highlighted area, but the emphasis is on marking (line, quadrant, gold line). `trim` Material Cotton Silver(Sovereign), Copper(Corsair heat sink `rad@`), Silver(Low temperature sphere) `#cryo`).
- **Marking Etc.:** The backrest is light, the lens is white (the color comes from the space of the Atlas indicated by UV), and the marking is set by `mark_colors`.

Adjust the metallization and roughing of the machine parts and canopies to the `paint.FINISH` to [by Faction Material](../design_system/tokens/palette.json). The Sovereign surrounds the thin, dark edges of the text only to ensure that the gold text is visible on the bright outer plates. The hull number is the obsidian, the side gold is the champagne gold.

### Wear (`--wear`)

`paint.weather` trims corners and changes vertex colors before burning shades. Follow the edge of the nozzle up to four times, weakening the heat discoloration, and paint some panels around the dark rim with replaced colors. Wear only where two of the corners of the small side are convex. The neighboring two sides choose the same wear position as the seed and corner number, while the replacement panel chooses the seed, part, and cotton number.

Only paint on hulls and dark metal surfaces. Hull numbers and sentences, bands, windows, navigation lights and engine emission surfaces are not painted directly. It does not add texture and material, defaults to Off.

### Ambient occlusion (`paint.occlusion`)

When you export, shoot the beam with the Fibonacci 32 at each vertex, darken it as much as it is blocked in 6% (`export.AO_RADIUS`) of the ship's length, times vertex colors. Hull bends without a turret head (there is no wacky shadow on its head), and the head and barrel take the hull as a cover. Mark does not cover the plate.

### Textures

- Texture 7: Plated (`hull_base`), Window base (`hull_lights_base`), Roughness/Metal (`hull_mr`), Normal (`hull_normal`), Window light (`hull_windows_emit`), Marking Atlas (`decals`, PNG), and emission (`decals_emit`). The Corsair spacecraft uses the old one (`hull_base_worn`, `hull_lights_base_worn`, `paint.FINISH`, `worn`) instead of the plate and window, and the Corsair is in 9.
- Both `shipkit/textures/make_textures.py` and `make_decals.py` were created and the results were put into storage. Turn it back only when you change the texture.
- **Board Layout`layout`):** Each row of windows (1 m), the length of the plates 0.4~2 m (each row has a different starting point, the seams are crossed), the 30% is one more horizontally outside the window bar (0.36~0.64 of the lines), and the 20% is a small pile. In half the plate, one of the hatches, air intakes, bolt rows, maintenance covers, and grinding seams (not on the window band). 4096 Draw height in px(1 px = 1 mm)(Home width 12 mm, Depth 3 mm, Plate 18% 1.2 mm) Create a normal map and reduce it to 2048 px. The plate brightness is 0.955~1 (10% is the grounded plate 0.885~0.925), and the average 0.82 (the rough and aura normal of the old texture is as good as the 8% darkens the ship). 2026-12 Previously, the plates had different brightness along the normal map of the original generator, so the large spaceship looked like a brick.
- **The Old Board`worn`):** When slotting on the same plate layout, the bird is a seam·Stains that flowed down from the vent, stains, peeling, scratching, grinding plate edge 6% (When and when a large ship's 1 m is read like a brick.
- **One plate of a distant spacecraft:** The plain side of the far mesh is to read a point in the window texture (`hull.json`, `far_uv`, `export.FAR_UV`). In both window textures, `make_textures.py` picks a flat, average brightness and roughness close to 0.6 (`FAR_ROUGH`). The roughness is low (glare). Godot The distant spacecraft looked darker than the nearest spacecraft. 0.51 I'm sorry. 5/255).
- A texture sheet covers 4 m (`export.TILE_M`). The bigger the boat, the bigger the plate, the bigger it feels.
- The turret base, swivel and barrel are selected from the same texture as `uvbox.plain_panel`, without any seams. The plate boundaries across the small parts disappear and the surrounding decks remain the size of the plates.
- **UV mapping** uses box projection (`uvbox.box_uv`), axial wrapping for round tanks (`export.round_uv`), the corresponding color cell in the atlas for light lenses (`lamp_uv`), a panoramic strip for bridge windows (`paint.WINDOW_ROW`) and individual glyph cells for markings (`decal_uv`).

### Smooth surfaces

Hull is flat shading. Only the round cargo (`#pod`, `#tank`) and the back (`lgt@`) are painted smooth, and the sharper edges than the 50 degrees are angled.`export.smooth_round`).

## Windows and lights

### Windows

If there are no windows left in the visor-attached spaceship, `ensure_windows` will find the outside side in a broad order and put on the window material. If not on the other side, dress in the same place.

A thin side panel can hold only the dark areas between windows, even if you're wearing a window material. `export.lit_windows` reads the emission texture with UV inside the window triangle. Without a bright spot, the `lamp_uv` will match the center of the widest window face on both sides with a lit view window. Keep the actual size of the tile.

- A window texture (4 m) has four window rows for every 1 m (usually round, long view window, narrow), and lights up or off in each room (about 75% on, `make_textures.windows`).
- The decorative type `lights` is a window material with a flat surface and a bridge window band. Replacing the recipe `"windows": false` side with a hull plate.

### Navigation lights (`geometry.lights.add_lights`)

| etc. | Places | Color | Blink |
|---|---|---|---|
| `nav` Links to navigation lights | The outermost side of the ship (including the end of the arm and the end of the engine nacelle) | Left (+Y) Red, right green | Always on |
| `strobe` Glitter | left and right navigation lights One place per place (socket only) | White | 1.5 every second. 0.05 sec |
| `stern` Taillight | Behind the middle line | White | Always on |
| `beacon` Beacon | The highest point on the middle line, the lowest place under the spacecraft | Red (Mind Line Orange) | 1.2 every 0.12 seconds, half-cycled up and down |

- **Find a place:** Shoot the beams from the grid of lens size intervals to find the surface (even if the armature is covered). Only hang on the hull parts (except turrets, guns, and cargo), away from the edge of the cotton, empty in front, and not swept by turrets (`fits`). The navigation lights check the middle of the sides (points placed on the side with the same light in the middle of the perimeter box) if no light touches them (`centres`: Corsair right-wing boom will cover the side). If not, the balance check will be rebuilt with a different variant (`unlit`) and `check` will fail with `no nav lamps` (Design System Checklist). 5). The only parts attached to one side are the navigation lights (part key `"lamp"`: `boom_fighter` is green on the side outside the boom, and `bay_fighter` is red on the wall behind us). In the back of the concept picture, the Corsair fighter has a boom, a Gatling gun, and we cover both sides and we find them by the middle row. This is not a symmetrical copy (`nav1`, file). `nav`).
- **Shape:** Dome lens on the octagonal light base, about 46 triangle in one etc.(`_lamp`). The lens is 1.2% (8~35 cm, `LAMP`).
- **Sockets:** `socket_light_N` for each light (front = side mirrored). The starting point of the blinking light is set in the seed so that the fleet does not blink at once.`export.lights_of`, `BLINK`).
- **Value:** recipe·blueprint `lights`(off),`beacon`(`"amber"`)

## Markings

Leave the null number and faction field empty first. The propulsion's heat sink, the armament's side, the central hatching window and the equipment's side, and then dig inside the hull. It's only attached when there's the right side for every spaceship. Then attach the navigation lights to the hatch's two-digit maintenance number, the engine nacelle, and the warning line in the compartment, and the bridge's unit statement. Check if the marker is in the middle.

Corsair fighters look from the flat side in front of the canopy, and if you're short, look at the sloped base. If both sides of the symmetrical hull are obscured by hangars, put the number on the center top. Sovereign also includes an engine nacelle and a glove band on the side where you can reduce the size of the sentence and place a gold line on a small plate.

- **What it does:** Hull number, sentence, small stencil label, warning stripe.
- **Positioning (`plan_marks`):**Pick an**Before.** number and a flat side to which the sentence will go, and leave that side without any decoration. The number is on the side of the hull (front first), if not engine nacelle·armband·side side. The sentence is above the arm, or the hull, or the engine nacelle. Entering within a circle.) `_fit` Shoot all the lights down there.) `_clear` Check it out.
- **Tag:** Numbers and sentences are placed on the back and back (`add_marks`), labels and stripes on the back (`add_labels`). One letter, one sentence, one square from the board.`_decal`). Put the Atlas space number (or line number) in the plane integer property `decal`, and `decal_uv` expands UV to that space when exporting. I'm going to rewrite it so that the other side of the symmetrical text is read right in front of it.
- **Price:** 24 bit depth Based on the side 0.05 m close to the buffer, the LOD1 will not overspend the plate until the change in distance.2 mm ~ Length of the spacecraft 0.3%, `decal_lift`, `DECAL_*`).
- **LOD In step:** Markings with more than 2 pixels at a changing distance are also placed at that stage. Shoot the light back on the reduced hull surface. A marking that would have to float more than 4 pixels, or has no surface under it, is left out from that level on (`mark_lods`, `MARK_LOD`). Narrow seams between the armour plates of `ultra` are left out when the height is measured. There is no mark on the far mesh.
- **Color** is defined by [`paint.mark_colors`](../shipkit/paint.py). Vanguard is writing bright letters in the dark hull, dark letters in the light hull. Corsair is one of the yellow, green, red, and white colors. If the HLS brightness of the hull is greater than 0.5, use the number [Optical Ink](../design_system/tokens/palette.json) (`ink_dark_hls`). The dark hull retains the existing ink. Emblem and shoot marks on the same board are drawn separately from the negative lines because `decal` is positive. The hatch's maintenance number also retains its original color.
- Let's make sure that **The Hull Number** is blocking the light from [Batch Stage](../shipkit/geometry/markings.py). In the Vanguard base model, if you have `shape`, `cant_deg` or `engine_shift`, consider the sentences you want to print on the same board.
- **Sovereign corvette·destroyer·battleship** first looks for the side with a hull number on the front and right side of 12°. Look at Hull first, and then look at Nassel and the side equipment. The corvette and battleships are designed to be 68% or higher, while the player's handless destroyer prefers 45% or higher. [Covereign Marking](../design_system/tokens/palette.json) increases the roughness of the material shared with the lamp to 0.85, reducing the reflection of the bright side.
- **Sovereign hull numbers** move to the nearest free space on the same panel when obstructed. Reduce the fitted size in 5% steps, stopping at the larger of 60% of the fitted size or 45% of the design size. Ships with `engine_gap` or `engine_shift` use half the search spacing and 2.5% padding down to 45% of the design size. Keep the original position if no free space is available. Apply the offset after fixing vertex order and the hull origin.
- **Faction Highlighting (`marks.accent`):** Vanguard is a thin red cobalt line (`str`) across the bow, Corsair is a orange four-wire (`sla`), and Sovereign is a gold line along the side.`lin`). Decals such as markings `mrk@str` It's back.
- **The Corsair Fighter Band`marks.accent` `"band"`, `add_band`):**Instead of a dead line decal, paint two broad bunt orange bands that wrap around the bow (concept picture). Stirred**Behind** The two sides of the hull are separated by a flat surface. `at` · `width` The ratio of the length to the hull part face alone: subtracting the Gatling gun from the nose; `tilt` − 20° (from above), In between, write the integer property `band` = 1, and then `paint` will highlight that side (the ship doesn't even have an old addition `patch`). Before the decorations were cut, each piece was decorated with three triangles. Attributes are created at the beginning of construction (the later BMesh-side attributes have been invalidated on all Python-bound sides, so the number and sentence are gone). `band` Delete properties when exported. If the number is `"number_at": "top"`, it's white in the middle of the nose (it's read in front, like `44`: the top mark is read from the back, but this number is half circled and the `export.decal_uv` is read), and the sentence is sideways. Show Shots `tally`, recipe `marks.tally` If the number is on the top, it is attached to the side of the nose, not next to the number. `tally`, Parts `mrk@tally`).
- **Value:** recipe `marks`, blueprint `marks` (no `false` sides)

## LOD

- **What it does:** Mesh that reduces the hull to 50%, 25%, 12% in the LOD0 triangle Phase 3 (`<배>_LOD1` to `_LOD3`).
- **How it works:** Reduce the base mesh without marking to Blender Decimate (symmetrically). At each stage, the farthest distance (meters) from the original spacecraft is measured at the center of the vertex, at the center of the corner, and at the center of the plane.`lod_error`). Errors must be increased at each step (Godot requires different values).
- **GLB to:** LOD The nodes are placed outside the scene and listed in `MSFT_lod` of the console node. Extras `lod_error_m` `MSFT_screencoverage` (1080 Error in p 1 Pixels, the last one. 0 Write it down.
- **Value:** `profiles.py` to `lods` (no `[]` side LOD). 12% If you cut it down, the thin part of your arm will collapse.

## Far mesh

- **What it does:** A mesh that combines the entire spaceship (hull + resting turret) into two materials. `<배>_FAR`. Draw a distant spacecraft with draw calls 2.
- **Price:** The longest side of the spacecraft is 1080 px, and the distance from the 75 screen to 48 px(`far_px`) `far_m`.
- **Shape:** For every hull and turret piece, you pick the roughest step at that distance that the error is smaller than the 1 pixel.`make_far`, `merged`). Even the LOD stages of a distant spacecraft are created in the same way for each of the rougher stages of the hull. And if you reduce the mesh back to the Decimate, it changes its face direction, and the contrast starts to pop up and it does this.
- **Materials:** A ship with a window (if LOD0 has a window face: the thin window strip of a lower bridge may disappear in a rough phase) is an `hull_lights` (the window face remains the window, the rest of the window texture is an empty version of an `FAR_UV`). `hull`. The `trim` is the first material. Engine light/emission disc/light lens is `exhaust_burn`.
- **GLB to:** Out of the scene, body extras `far_node`, `far_m`.
- **Value:** `profiles.py` of `far_px` (without 0). Godot The add-on's import option, `shipkit/far_distance`, is multiplied by distance.

## Collision

- **What it does:** A convex shell that envelops the ship.`<배>-convcolonly`). Godot looks at the end of the name, `-convcolonly`, and gets it in collision shape.
- **How it works:** Only the base mesh and resting turret points are used to make the convex shell (the surface of the spaceship is not left inside, so the mesh validation of the export is quiet). UVA triangle without material.

## Origin and coordinates

- The units are meters, the front is +X, and the top is +Z(Blender). glTFIn Godot, Blender + Y is -Z.
- The origin is the outer center (wide weighted average, `centre_of_surface`). The left-hand symmetrical plane is exactly the same as y = 0.
