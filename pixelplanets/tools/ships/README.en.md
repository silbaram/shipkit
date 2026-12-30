# Ship sprites (`shipkit.py pixel ships`)

[한국어](README.md) · **English**

Render a ship GLB from above, at an oblique angle, or on an isometric grid. For continuous rotation in real time, choose [game slices](#game-ready-slice-stacks).

```bash
GODOT=/path/to/godot python3 shipkit.py pixel ships out/game --out fleet
GODOT=/path/to/godot python3 shipkit.py pixel ships out/game --projection oblique --out fleet_oblique
```

Each ship has five output files.

- `name.png` holds the color frames. Frame `i` turns the bow from +X towards +Z by `i × 360° / directions` in the world plane.
- `name_normal.png` stores screen-space normals for 2D lighting. Green points up.
- `name_glow.png` marks self-lit areas such as engines and lamps in white.
- `name.json` stores cell size, scale and hardpoint positions. Frame zero uses `sockets_px`.
- `name.tscn` is the Godot scene. Keep the shader, scripts, JSON and notices together.

The exporter reuses existing scripts and shaders when their contents match. If a file with the same name contains different code, the exporter stops and leaves the file intact. Choose a new output folder to continue.

The following options control rendering.

| Option | Default | Meaning |
| --- | --- | --- |
| `--mpp` | 0.3 | Meters per pixel. Keep it constant to preserve the relative sizes of ships. |
| `--projection` | top | Choose `top`, `oblique`, `isometric` or `dimetric`. Use a separate folder for each projection. |
| `--directions` | 16 for top, 32 otherwise | Render 1 to 64 headings. |
| `--colors` | 16 | The number of colors used in one spaceship. All directions use the same palette. |
| `--no-outline` | | Do not draw a border line. |
| `--supersample` | 8 | Render at a larger size before shrinking each frame. Choose a factor from 1 to 16. |

Set `heading` in radians to select the nearest frame. Use `ship.to_global(ship.socket_position("socket_rotary_0"))` with a real socket name to find the muzzle. See the [projection math](../../../docs/06_output_format.en.md#2d-ship-sprite-sheets).

The [battle example](../../examples/battle/make.py) accepts any of the four sheet presets as its third argument.

## Compare projections

![One fighter in four Godot scenes, with the ground axes and camera angles marked](../../../docs/images/ship_projections.png)

Select **Isometric** for equal foreshortening along all three axes. Select **2:1 Pixel Isometric** for a tile twice as wide as it is tall, such as 64×32. Both cameras use 45° azimuth. At heading zero, +X points down-right and +Z down-left. The cyan dot follows the positive X axis and the gold dot marks positive Z.

```bash
python shipkit.py pixel ships out/game/fighter_02.glb --projection isometric --out out/iso
python shipkit.py pixel ships out/game/fighter_02.glb --projection dimetric --out out/tile
python pixelplanets/examples/projections/make.py out/game/fighter_02.glb out/ship-projections
```

The third command [builds a standalone comparison](../../examples/projections/make.py) in a new or empty folder. Open its `project.godot` with Godot 4 and press **F5**. Use **← / →** to turn, **S** to toggle sockets and **Home** to reset. To check every frame against the source GLB and its adjacent `fleet.json`, run `python tests/check_ship_projections.py out/game/fighter_02.glb out/ship-projections`.

The check compares the color, normal and glow maps in both tile presets against fresh renders of the GLB. It sets camera azimuth to 0° and turns the ship an extra 45°, equivalent to four frames on a 32-direction sheet.

The renderer skips LOD and collision meshes (`_LOD1`, `_LOD2`, `_FAR`, `-convcolonly`).

## Game-ready slice stacks

[ply2d Installation](../../README.en.md#free-rotation-and-game-sheets) Then run it in the repository root. GLB You can convert a fleet of one folder to the same scale. Specify the output as a new folder or an empty folder.

```powershell
& $py shipkit.py pixel stack-pack out/game --out out/pixel/stack_fleet --mpp 0.3
& $py pixelplanets/examples/battle/make.py out/game/fighter_02.glb out/battle_compare compare
& $env:GODOT --headless --path out/battle_compare --import
& $env:GODOT --path out/battle_compare
```

The first line creates a fleet to put into the game. Move the entire folder to place the spaceship scene. You can specify 9° with `ship.heading = deg_to_rad(9.0)`. When the light source is placed in `DirectionalLight2D`, the hull changes its contrast depending on the direction of rotation, and the emission of the engine is maintained. See also [Output format and socket](../../../docs/06_output_format.en.md#2d-ship-slice-stacks).

The remaining commands build a standalone [battle example](../../examples/battle/make.py). Pass a GLB or a fleet folder. Choose a sheet preset, `stack` for continuous rotation, or `compare` to switch between slices and a 32-direction oblique sheet with **Tab**.
