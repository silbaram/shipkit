# Ship sprites (`shipkit.py pixel ships`)

[한국어](README.md) · **English**

Render a 3D ship (GLB) from above or at an angle to create a pixel sprite sheet. For continuous rotation in real time, choose [game slices](#game-ready-slice-stacks).

```bash
GODOT=/path/to/godot python3 shipkit.py pixel ships out/game --out fleet
GODOT=/path/to/godot python3 shipkit.py pixel ships out/game --projection oblique --out fleet_oblique
```

From each ship:

- `이름.png`: Green sheet in each direction. The column i is clockwise from the right side of the screen, facing the i × 360 /direction (equivalent to rotation in Godot 2D).
- `이름_normal.png`: normal map (green = above). 2D When the light is on, the sun is shining.
- `이름_glow.png`Engines, like lights, shining themselves (white). It remains bright in the dark.
- `이름.json`: Column size, length and width (pixels), socket position (pixels) `sockets_px`, Directions 0 value in the middle of the ship).
- `이름.tscn`: Drag-and-drop Godot scene. Use `ship_sprite.gd` and `ship_lit.gdshader` in the folder.

Settings:

| Options | Default | Meaning. |
| --- | --- | --- |
| `--mpp` | 0.3 | How many meters is 1 pixels? Write the same value on every ship, and the size difference remains. The 0.3 and 6m fighters are approximately 22 pixels, while the 44m battleships are approximately 147 pixels. |
| `--projection` | top | The top view is `top` and the line is `oblique`. Separate the two projecting output folders. |
| `--directions` | Top View 16, Private 32 | Number of orientations to draw on sheet (1..64). I miss each direction. |
| `--colors` | 16 | The number of colors used in one spaceship. All directions use the same palette. |
| `--no-outline` | | Do not draw a border line. |
| `--supersample` | 8 | Largely drawn, then reduced drainage (1..16). |

In the game, changing the `heading` (radian) changes it to a nearby space. The launcher looks like an `ship.to_global(ship.socket_position("socket_rotary_0"))` with a real socket name. The `turn_point()` used in the old top view sheet does not reflect height. See also [Projection Terms](../../../docs/06_output_format.en.md#2d-ship-sprite-sheets).

Specifies the projection scheme as the third argument in the combat example. For example, `pixelplanets/examples/battle/make.sh out/game out/battle_oblique oblique` puts its four-ship fleet into the new Godot project.

LOD and crash meshes (`_LOD1`, `_LOD2`, `_FAR`, `-convcolonly`) skip and draw only the body.

## Game-ready slice stacks

[ply2d Installation](../../README.en.md#free-rotation-and-game-sheets) Then run it in the repository root. GLB You can convert a fleet of one folder to the same scale. Specify the output as a new folder or an empty folder.

```powershell
& $py shipkit.py pixel stack-pack out/game --out out/pixel/stack_fleet --mpp 0.3
& $py pixelplanets/examples/battle/make.py out/game/fighter_02.glb out/battle_compare compare
& $env:GODOT --headless --path out/battle_compare --import
& $env:GODOT --path out/battle_compare
```

The first line creates a fleet to put into the game. Move the entire folder to place the spaceship scene. You can specify 9° with `ship.heading = deg_to_rad(9.0)`. When the light source is placed in `DirectionalLight2D`, the hull changes its contrast depending on the direction of rotation, and the emission of the engine is maintained. See also [Output format and socket](../../../docs/06_output_format.en.md#2d-ship-slice-stacks).

The other three lines create an independent [Battle Example](../../examples/battle/make.py). Change the slice stack of the same ship with the **Tab** and the 32 direction sheet. To view multiple ship classes, insert `out/game` instead of GLB. The last argument is one of the `top` (default), `oblique`, `stack` continuous rotation, and `compare` switching two expressions. In a shell, you can run `make.sh` with the same argument.
