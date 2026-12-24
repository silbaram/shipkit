# Edit parts and ship recipes

[한국어](customize.md) · **English**

[Shipkit](../../README.en.md) · [User guides](../README.en.md#find-a-guide-by-task) · [Studio screen guide](../12_studio_screen_guide.en.md)

Use [part selection in Studio](README.en.md#change-parts-and-save-settings) to compare stock parts. This guide covers adding new parts and changing the defaults for a class.

[Add Parts](#add-parts-and-ship-classes) · [Ship Class Size](#resize-a-ship-class) · [Balance checks](#balance-checks) · [Folder Structure](#directory-layout)

## How ships are built

```
Parts (shipkit/parts/*.json)      Hulls, bows, turrets, bridges, nacelles, armor and cargo
   ↓ Recipes select parts
Class recipes (shipkit/roles/*.json)   Assembly rules for each ship class
   ↓ Choose by seed (class name and number), then build in Blender using Python
Finished ships (out/game/cruiser_01.glb, cruiser_02.glb ...)
```

- **Parts** is a Lego block. One file has only one part, and it's worth it. For example, `turret_dual.json` is `{"kind": "turret", "count": 2, "barrels": 2, "size": 1.45, "weapon": "cannon"}` (two four turrets with two barrels). What really makes the shape is `shipkit/`'s Python code.
- The **Ship recipes** is a manual. One for each ship class, now 10: fighter (fighter), corvette (corvette), frigate (frigate), destroyer (destroyer), cruiser, battleship, carrier (carrier) and private transport (flight), fighter (miner) The recipe says size, hull and bow candidates, month-to-month part candidates and probability fractions. For example, the cruiser recipe is "20~30 m, the Corsair is a hull 3 one in front, the 2 extension or 2 extension turret, the second one is an 55% chance of Gatling gun, missile or torpedo, and the Vanguard is a rail turret on a two-pronged rail bow...". "One of these" is different from the usual explanation.
- The **Completed spacecraft.** is a recipe-built spacecraft. There's a lot of spaceships in one recipe.`cruiser_01`, `cruiser_02`,...). Each number has a different seed, so the sizes, hulls, turrets, colors, and fractions (Vanguard Navy, Corsair, Sovereign, [The three factions](ships.en.md#the-three-factions)) are different. In the same version and in the same settings, the same seed makes the same ship. Keep your exported models and textures in order to use the old spacecraft after the creation rule changes. The original SpaceshipGenerator came out every time it was created, and this kit holds the missing moon to the seed and recipes to form a ship class.
- If pulled, each spacecraft will have a GLB (model) and an `spec.json` (blueprint of that spacecraft: what parts were attached to which sections), and each group will have an `fleet.json` (ship class, fraction, size, bitter parts, list of weapons).[Output files](cli.en.md#output-files)).
- Select ship class(`--roles`), seed number(`--per-role`), fraction(`--look`), format(`--variant`), and wear(`--wear`) from the command. The equipment and location are determined by the recipe of `shipkit/roles/`. Add new parts to `shipkit/parts/` and check them out with `check`.
- Kit makes spaceships and weapon seats. Each muzzle has a socket (such as `socket_laser_0`), a weapon type and an angle to shoot at. When to shoot and how to look (light streak, damage, range) is decided by the game.[Weapons](weapons.en.md#weapons), [The game prototype](prototype.en.md#game-prototype-and-fleet-command)).

## Add parts and ship classes

- Part: You can put one JSON in `shipkit/parts/`. The JSON and `"kind"`, `turret`, `tipgun`, `fin`, `nacelle`, `bridge`, `belt`, `canopy`, `cargo`, `hangar`, `deck`, `drill`, `cutter`Arm, if not: side-stretched structure, code inner name is wing). Hull is a file with `proportions`, `spine` and `segments` in the nose, and is called by the file name in the `hull` and `nose` columns of the recipe. The section is set to `len` (length) and the selection value: `scale` is the `[너비, 높이]` magnification at the end (previously, the height was dropped, so the height was always the same. fixed).  `offset_z` moves the end face up (+) or down (-) (the ratio of height × length), `rot_y` bends the end face down to the angle, and grows in that direction from the next section (the front section bends down the nose to the front section, the back section lifts up the + tail, `hull_hook`), and `ribs` folds the `[수, 줄임]`. `scale` There is no straight section between the side and the top. The engine is attached to the wide, flat end (before, if you had three ships of height, the bottom end would be thin and there would be no engine). fixed). If you give a Hull file an `"chamfer"`, that Hull's chamfer width is defined. 15~30%). If you give your arm an `"name"`, that name (for example, `wingtip`) will be the place to put the other parts. Give the engine nacelle an `"plates": true` around the armature on four long sides.`nacelle_heavy`). It's easiest to copy similar parts files and change the numbers.
  - `bridge` (bridge, tower): `foot` (bottom size for face), `shift_x` (front and back position), `tiers` (layer list: `[높이, 줄임]` or `[높이, 길이 줄임, 너비 줄임, 뒤로 물림, 턱]`, jaws left around the next layer flattened ratio or `[길이, 너비, 앞으로 옮김]`, `band` (window bar height), `wings`, `roof`, `mast`, `[높이, 굵기]`, `"face": "bottom"`. `ventral_keel`). If `"unit": "hull"` is the same height as the top hull size unit, so the ratio is the same for any hull.
  - `belt` (Side Gloves): `cover` (`[길이, 높이]` for the side), `drop` (Down), `depth` (Freshness, Man-hull size) and `slope` (Remaining Height Ratio for the outer surface). Always use the other side first.
  - `cargo` (Cargo Rack): `cover` (About the side. `[길이, 가로]`), `rows` (Single number setting), `ratio` (Container length height only), `gap` (between gaps), `depth` (Frozen, only for height), `rack` (mill thickness), `shape` (`box` container, `tank` tank), `"face": "top"` (upside, none). Line numbers are set to the section length. The side is like gloves at the end.
  - `cargo`'s `"shape": "ring"` (tank or tub around the spine): it surrounds the whole section. `count` (Tank number of dunes, 6), `sides` (One side can be changed, if not rounded, 6 (This is a hex tap), `gap` (between tanks), `ratio` (The path is straight, the path is straight.) `ends` (The end of both. `[길이, 줄임]`), `cover` (the ratio for the section length), `ring` (fixed loop `[폭, 두께]`, spinal height unit, no side of 0). `"shape": "sphere"` is a spherical tank: `radius` (radius to the spinal height), and if the cargo compartment is long, sew two. The cargo compartment should be a straight box, and there is no other decoration on the outside of that section.
  - For a `cargo` part with `"shape": "hopper"` (an ore bin on `"face": "top"`), `cover` specifies the footprint relative to the top face (`[길이, 가로]`, length and width). `wall` gives height relative to bin width. `flare` scales the opening. `rubble` sets the ore grid’s half-width in cells. `heap` gives pile height above the lid relative to bin height. `mounds` counts low humps on the pile (default 3).
  - `drill` (bow drill): Attached to the front of `tip` (the last section of the nose). `size` (coarse radii, ratio for the front half), `length` (head-length magnification), `tiers` (conical singular number), `teeth` (the number of teeth per singular).
  - `cutter` (miner arm end cutting drill): `"name"` on the arm is attached to the position (miner is attached to `cutter`). `radius` (Tin Radius, Arm End Surface Size Unit), `length` (Tin Length), `shift_x` (Transfer Forward), `size` (Head Radius, Ratio for Tin), `head` (Head Length Magnification), `tiers` (Conical Single Number), `teeth` (Single Number of teeth), `sides` (double-sided number, base 8), `rows` (single number with side tooth line, base 0).
  - `hangar` (Inlet of silos): `count` (Canton), `cover` (`[길이, 높이]` for the side), `plate` (Inlet plate thickness, man-hull size unit), `frame` (Inlet circumference te thickness), `depth` (inlet depth, proportion to column height, not exceeding 70% to the middle of the hull).
  - `deck` (flying plate): `cover` (`[길이, 너비]` for top face), `height` (plate height, in the size of the top hull), `slope` (the remaining width on top), `runway` (the width of the runway) Ratio), `lights` (one-sided inductive light number), `hangar` (`[갑판 길이에 대한 격납고 길이, 높이, 입구 너비 비율]`).
- ship class: set the number of hulls, noses, engines, sizes (meters), and places to attach (`slots`) in the recipe of `shipkit/roles/`. The place is named for the hull section (center `base`, rear `R0`, `R1`..., front `F0`, `F1`... including the nose), the name that was created by the arm, or a place named. `tip` is always the last section of the nose (although the numbers are different for whistle and nose). The named place is written by default to the `anchors` in the recipe (e.g. `"main": "F0"`, `"flank": ["F0", "base", "R0"]`), and the hull with a different section layout is returned to the self-section with the `anchors` in the hull file (e.g. `hull_hammer` is `"main": "F3"`, the front head). The `anchors` in the hull file can also be named as a section (`hull_boom`'s `"F0": "F3"`: the front of the cockpit), and the empty list is empty (`hull_broadstern`'s `"R1": []`: no arms in front of the large engine). So one recipe is right for many different hulls. The top part (bridge, turret, deck, command) is one for each section, so if you want to put the command and the turret in one block, divide the block into two straight sections.`hull_carrier_twin`, `hull_pusher`). The section in which the part goes up should be a straight section with a flat side and top. Skip the selected hull and the missing spots on the nose. If you give a list, like the `"at": ["F0", "base", "R0"]`, you'll get one-time components on every spot (gloves next to the battleship). You can change the size or number of parts to fit that ship class with `set` per seat (e.g. carrier turret `"set": {"count": 1}`, the number of weapons that recipe wants is this value).
- The recipe must have `must`, `pod_rate`, `size`, `hull`, `nose`, `engines`, `slots`. I do.`looks`, `accent_zones`, `style`, `windows`, `lights`, `beacon`, `marks`, `anchors` are not required. The color is not recipe, but action.[Paint](appearance.en.md#paint)).  Like `"looks": {"outlaw": {"share": 1, "hull": [...]}}`, overwrite the recipe key for each action, and write `"looks": ["regular"]` in the slot to only the ship of that action. If it is missing or JSON is broken, it will tell you which file it is and stop.
- After you add a new part or recipe, make sure the recipe is protected with `check`.

### Resize a ship class

The recipe of the repository is the default for the kit. If you have a specific size for the game, you just need to fix `shipkit/roles/<함종>.json`'s `size`. I don't touch the code.

```json
"size": [60, 80]
```

- The two numbers are the length range of the ship class. Each ship generates a length inside of it, depending on the seed. If you want all the ships to be the same length, you can use two numbers, like `[70, 70]`.
- The entire ship is either larger or smaller at that length. The shape, the parts, the number of weapons, the triangle count is pretty much the same, and the same seed looks the same. No other ship class has changed.
- Windows, plates, lights are metric. So the bigger the ship, the more windows you see, and the bigger the difference in size.
- The distance to the far mesh (`far_m`) and the LOD error are recalculated to match the new size.

After repair, rebuild the ship. The GLB is not going to change.

```
python shipkit.py check --per-role 15      # Confirm all 150 ships pass
python shipkit.py build --profile both --out out
```

- If you change the size a lot, the `check` can take a percentage of weapons or parts. Then reduce the range, or check the ship class's part size (`slots` of `size`) together.
- If you only accept the GLB created, you can't fix the recipe, so multiply the scale in the game engine. The window and the light grow together.
- Example: Battleship grew from 2026-12-19 to `[30, 45]` to `[60, 80]`. Only the battleship changed, and the other ship class remained the same.

## Balance checks

Every time you build a spaceship, the parts match the hull. If you exceed the limit, that ship will be re-generated into another combination (up to 8 times).

| Parts | Purpose | Default Limit |
| --- | --- | --- |
| engine nacelle (nacelle) | It is thick hull. | 0.6 |
| added (Pod) | Hull Down Sagging Degree (based on Hull Height) | 0.5 |
| added (Pod) | The height of the hole (hull) | 0.6 |
| added (Pod) | Side-by-side (hull half-width) | 1.0 |

- The default limit is in `shipkit/balance.py`, and you can change it to `"balance"` in ship class recipe. The battleship solved the engine nacelle limit with 0.7 and narrowed it to 0.3. It does not stick to the nose section (it sticks out like a crossbeam).
- Leave the `"wild_rate"` (default 0.1) of recipe above the limit. We're going to have an 10 and an 1 and some weird spaceships.
- And then the triangle. If the triangle in Game Pack LOD0 exceeds the design system's by ship class budget (the second value of recipe `"tris"`, e.g. frigate 6,000), the ship will also be recreated. I don’t want to go over a bad boat.
- The navigation lights (red left, green right pair) are also recreated by a spacecraft without a moon spot (design system checklist) 5). There was a Corsair destroyer without navigation lights.
- The `balance` entries in `fleet.json` indicate the number of re-generated, unusual spacecraft, unbalanced (`bad`), unshootable weapons (`blocked`), over-budget triangles (`heavy`), and navigation lights without a spot (`unlit`).
- Use `build --no-balance` to turn off the test and unroll it.

## Directory layout

When modifying features, look for tests to check with your files in [Code structure of the development guide](../10_dev_guide.en.md#code-structure).

```
shipkit.py                 CLI entry point
shipkit/
  commands/                Parse commands, run builds and launch Studio
  godot_pack/              Install templates, ships and backdrops in the Godot project
  studio_views/            Shared Studio widgets, ship previews, 2D conversion and planet editor
  profiles.py              Game and hi profile settings
  export.py                Export GLB bundles with LODs, far meshes, collision, sockets and baked shading
  paint.py                 Materials, vertex colors, accents and shading
  glb.py                   Write MSFT_lod, move far nodes off scene, pack colors and extract textures to textures/
  checks.py                Class and reimport checks
  balance.py               Balance checks and retry logic
  weapons.py               Weapon geometry and sockets
  arcs.py                  Measure firing arcs for each weapon
  clearance.py             Move the turret head and barrel to find rotation limits
  silhouettes.py           Compare FAR silhouettes across two game packs and export HTML and CSV
  shipspec.py              Assemble meshes from blueprints
  geometry/                Resolve blueprints, seeded random streams, hulls and part shapes
  validation/              Design rules for assembly and quality checks, pre-export mesh checks
  roles.py                 Ship class recipes → blueprints
  uvbox.py, rend.py        UV mapping and preview images
  preview_frame.py         Read PNG framing width and choose a default scale for older images
  spaceship_generator.py   Original generator ported to Blender 5.3
  textures/                Normals, panels, roughness and windows (make_textures.py), marking atlas (make_decals.py)
  parts/, roles/           Parts and class recipes
godot/addons/shipkit/      Godot add-on for LODs, forward direction (-Z), collision and far meshes
godot/examples/            Turret aiming and light flare examples
godot/benchmark/           shipkit.py bench copies the scene, backdrop, add-on, lights and ships into bench/
godot/prototype/           shipkit.py proto copies the battle prototype, add-on, both examples, backdrop and ships into proto/
plans/                     Development priorities and sequence
docs/                      User and developer guides
pixelplanets/              12 types of pixel bodies, Godot editor, examples and shaders
shipkit/pixels/            2D specifications, sheet, star system and ship conversion
backdrop/                  Sky, seeded surfaces and rotation, PixelPlanets compatibility and tests (backdrop/README.md)
```
