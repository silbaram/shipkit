# 06 Output formats

[한국어](06_output_format.md) · **English**

The manifest for a 3D fleet is `fleet.json`. For 2D ships it is `ships.json`. See [Creating pixel assets in Studio](11_studio_and_pixels.en.md) to produce both formats from the same GLB.

Keep `CREDITS.txt` with your release. In 2D ship results, `ship_origin` identifies the source tag when available. See [game distribution and licenses](13_licenses.en.md).

When you export a single sheet or slice stack from Studio, the game pack includes a `ships.json` index for that ship alone. Open the index to review the result after moving the pack. A new conversion still needs the original GLB.

It's a rule of thumb for Kit to hand over to the game. The game code depends on the name and value. When you switch, you also need to change the Godot add-on, example, prototype, and `verify`.

## Planet and star system output

| Production Orders | File and coordinates to keep |
|---|---|
| `pixel render` | Store PNG by size and JSON with frame and playback information. |
| `pixel bundle` | Move sheets, scenes, and playback scripts together. The original specification for editing is stored in `source.spec.json`. |
| `pixel backdrop` | It's a real-time 2D scene and a bunch of `planet_live.gd` and `Planets/`. |
| `pixel system` | [2D Edit File](../shipkit/pixels/orbits.py)'s `system.json` contains `centre` and `bodies`. The parents are `around`, the orbital radius is `orbit` (px), the cycle is `period` (seconds), and the starting angle is `phase` (degrees). Keep each celestial body folder and `system.tscn` together. |
| `proto`, `bench` | [3D Background Files](../backdrop/systems.py), `backdrop/system.json`, is the format 3, which contains `star` and `planets`. Distance and radius are m, orbital period is seconds. |

Two `system.json`s with the same name are not compatible with each other. 3D Command `--backdrop` requires [3D Background Grouped](08_godot_projects.en.md#project-generation).

## 2D ship sprite sheets

Each [ship sheet](../pixelplanets/tools/ships/README.en.md) includes color, normal and glow PNGs, a JSON file and a Godot scene. Keep the scripts, shader, notices and `ships.json` with the scenes. Include `*.json` in Godot’s non-resource export filter.

| CLI preset | Elevation | Azimuth | Squash | Default directions |
| --- | ---: | ---: | ---: | ---: |
| `top` | 90° | 0° | 1 | 16 |
| `oblique` | 42.844° | 0° | 0.68 | 32 |
| `isometric` | 35.264° | 45° | 1/√3 | 32 |
| `dimetric` | 30° | 45° | 0.5 | 32 |

An absent `projection` means `top`. Both tile presets add `elevation_deg` and `azimuth_deg` to the ship JSON and the index. Elevation is measured above the XZ plane. Camera azimuth starts at +Z and turns toward +X. At frame zero the bow points along +X. On the tile grid this projects down-right, with +Z down-left. The diamond width divided by its height is √3 for isometric and 2 for dimetric.

- Frame `i` turns the ship from +X toward +Z by `i × 360° / directions`. For tilted sheets, subtract `center_m` from the GLB point, then rotate the XZ pair by this heading plus camera azimuth. Divide `(X, squash × Z − √(1 − squash²) × Y)` by `metres_per_pixel` to get screen pixels from the cell center.
- `sockets_px` describes frame zero. For tilted sheets use `sockets_by_frame_px[i][name]` for each visible frame. At an exact half-step the clockwise frame wins. The legacy top view rotates the first frame’s offsets.
- Set `heading` in world radians. Use `project_vector()` for ground movement, `aim_at()` for screen targets, `fire_vector()` for the visible bow and `socket_position()` for hardpoints. The tile scenes use `ship_iso.gd` alongside `ship_sprite.gd`. Copy both.

## 2D ship slice stacks

[`pixel stack-pack`](../pixelplanets/tools/ships/README.en.md#game-ready-slice-stacks) creates `이름.tscn`, `이름_slices.png`, and `이름_surface.png`. Common files are `stack_sprite.gd`, `stack_lit.gdshader`, `ships.json`, and `ply2d-LICENSE.txt`. Deploy your licenses together.

- The scene root is `CanvasGroup`, which inherits from `Node2D`. `stack_data` contains voxels size and placement, layer-by-layer boundaries, scale, original center, socket coordinates, quality (`quality`), fraction (`faction`), and original identification (`source_id`). Use current `heading` for projections such as oblique sheet. `socket_position()`, `aim_at()`, `fire_vector()`, and `project_vector()` call the oblique sheet the same way.
- The new GLB writes a fraction to the `extras.shipkit_faction` of the null node. The existing Shipkit spacecraft uses the `.spec.json` `look` next to it. For non-informed external models, neutral material is applied. The `source_id` in the new sheet counts as the content of JSON, binaries, and external textures in GLB.
- Use `self_modulate` for target colors and fades. In the same Atlas, spaceships with placement, display area, center, socket and scale share a mesh. The angle and color are independent. If you write `stack_data` differently for each scene, copy and modify `stack_data` of that instance to `duplicate(true)` before adding it to the tree. 26-Stage Bundles can still be used between existing files. When you switch to a new version, export scenes, scripts, and shaders together.
- Two PNGs fill up from the bottom. `slices` and color and opacity, `surface` RGB It has a surface direction. The alpha values for the surface are blank 0, material 32, 64, 96, 128, and emission 255. Avoid lossy compression.
- `stack_data.regions` is a list of squares to draw on each floor. Each rectangle is the pixel coordinates `[왼쪽, 위, 오른쪽, 아래]` of that layer, excluding the right and bottom boundaries. Calculated based on fixed `squash` and all horizontal rotation angles. The empty list is skipped. If no `regions` is present in the previous scene, draw a floor-by-floor `bounds`. When changing the camera's tilt directly, re-calculate the display range or remove `regions`.
- The shader `resolve_scale` of the basic scene is 1. [Battle Example](../pixelplanets/examples/battle/battle.gd) and [Free Spin Preview](../pixelplanets/tools/ships/stack_view.gd) render only the spacecraft horizontally and vertically as 2 spacecraft and set this value to 2 when shrinking. The bright center of the small nozzle allows it to assemble in one pixel of the final screen and does not change the actual socket coordinates.
- The combat example reads `ships.json` to `projection: "stack"`, `metres_per_pixel`, and a list of scenes. The new slice stack and the sheets that can see the original also record `source_id` for each item in `ships[]`. **Tab** For comparison, use only spacecraft that match the scale, scene name, and identifier. Previous groups with no identifiers on both sides contrast only with scale and scene names.
- When Sheet PNG overwrites the outer texture of one of the input GLB, the conversion stops. Switch the output folder to run it again.
- Godot Specify `*.json` for the inclusion filter in the example when deploying. Sole scenes operate without production caches (`stack.json`, `slices.png`, `surface.png`) or GLB.

## Bundle directory

```
out/game/
  fighter_01.glb             Model (mesh, LOD, far mesh, collision, sockets and turrets)
  fighter_01.spec.json       Ship blueprint
  ...
  fleet.json                 Bundle manifest with one entry per ship
  textures/                  Shared textures referenced by GLBs. The count depends on the build.
    hull_base_f6d238.jpg     Name plus six characters of the content hash
    decals_774676.png        Marking atlas in PNG for transparency
    ...
  preview_fighter_01_persp.png   Only with --preview
```

GLB points to the texture as the `textures/...` relative path. So when we move the GLB, we move the `textures/` into the same place. The end of the file name is a hash of the contents, so the same texture is a single file, no matter how many files are used. If you draw `--embed-textures`, GLB will have textures (`fleet.json` of `textures_embedded: true`) and `textures/` will not be used.

If you write `--seed N` and omit `--out`, the selected profile folder will appear under `out/studio/seed-<N>/`. `--profile both` makes both `game/` and `hi/`. The number of folders attached to the loop is irrelevant to the seed.

[Studio](guide/README.en.md#build-a-ship-in-studio) will only create one selected profile. The `build.log` right below the task folder is the diagnostic history of the task and leaves it outside the profile folder. `--preview` stores the 300×300 PNG and `--preview studio` transparent background 480×480 PNG at the same point of time. They both use `preview_<배 이름>_persp.png`. Same with the GLB list.

Additional requested angles are stored in the same profile folder in `preview_<배 이름>_top.png` (top view), `_side.png` (side), and `_bottom.png` (replication). Each file is 480×480 transparent PNG. The render history remains in `render.log` in the working folder. To find your recent results back on the creation screen, keep the `seed-번호` working folder and `build.log` together.

## Coordinates and units

| | Blender (Kit not included) | glTF Files | Godot (Addon Basic) |
|---|---|---|---|
| Units | Meters | Meters | Meters |
| Front | +X | +X | **-Z** |
| Top | +Z | +Y | +Y |
| Left | +Y | -Z | -X |

If you don't have add-ons, Godot is also ahead of you. Choose `-Z` (default), `+Z`, and `+X` (non-return) as add-ons import options `shipkit/forward`.

The origin is the outer area of the weight center. The symmetrical spacecraft is exactly y = 0. Corsair(`look: "outlaw"` The spaceship that has a boom or engine room in the middle of the ship is different from the one on the left, so the origin point is slightly off the middle line and the boom weapon is right. Blender There is only one in Y (no mirror).

## GLB node hierarchy

```
cruiser_01                       Main mesh (extras: shipkit, lod_error_m, far_node, far_m)
├ cruiser_01-convcolonly         Convex hull imported as a Godot collision shape
├ socket_engine_0 … N            Engine socket per nozzle
├ socket_light_0 … N             Light socket (extras: light, color, size_m, blink)
├ socket_missile_0 …             Fixed weapon socket (extras: weapon, mount, up, free_deg, arc)
└ turret_cannon_0                Turret head with yaw (extras: socket, weapon, up)
  └ turret_cannon_0_gun          Barrel with elevation (extras: lod_error_m …)
    └ socket_cannon_0            Turret weapon socket

Outside the scene (referenced only via MSFT_lod)
  cruiser_01_LOD1 … LOD3         Hull LODs
  turret_cannon_0_gun_LOD1 …     Turret component LODs
  cruiser_01_FAR                 Far mesh with the same transform as the hull
  cruiser_01_FAR_LOD1 …          Far mesh LODs
```

LOD Nodes and distant spacecraft nodes are outside the scene, so only the body can see the tools that don't know this extension. Nodes outside the scene have the same transformation as the body.

## Node extras

### Spaceship Body

| Key | Value | Meaning. |
|---|---|---|
| `shipkit` | `1` | Spaceship created by Kit (form 1: meter, front +X). Godot The add-on will only run files with this mark and check your hand |
| `lod_error_m` | `[0.0267, 0.0596, 0.2278]` | LOD1 to 3 is the farthest distance from the original shape, meters. Every step. `ultra` has two more close-up levels in front, so LOD1 to 5. Parts inside nozzles and cockpits are left out of its errors |
| `MSFT_screencoverage` | `[0.0624, 0.0125, 0.0009, 0.0]` | Hint for another engine: The aspect ratio at 1080 p where the error at that stage is 1 pixels. The last 0 is missing. |
| `far_node` | `"fighter_01_FAR"` | far mesh node name |
| `far_m` | `123.81` | Distance to distant spacecraft, meters |

Extension: `MSFT_lod: {"ids": [LOD 노드 번호…]}`.

### Weapon socket `socket_<무기>_N`

Each weapon type is numbered from 0 (`socket_cannon_0`, `socket_cannon_1`, `socket_laser_0`...).

| Key | Value | Meaning. |
|---|---|---|
| `weapon` | `cannon`, `laser`, `missile`, `railgun`, `rail_cannon`, `rotary`, `rocket`, `prism_beam` | Types of weapons. It can be a turtle. `cannon`, `laser`, `rail_cannon`, `rotary`. The rest is always fixed. |
| `mount` | `turret`, `fixed` | It's a turret, just a frontal shot. Don't just look at the type, check this value: autocannon and laser of the fighter, Gatling gun (`rotary`) and rocket pod (`rocket`) on the front of the Corsair fighter boom are `fixed`. |
| `up` | `1`, `-1` | It depends on the ship, it depends on the ship. |
| `launcher` | `vls`, `torpedo` | Select items. Both types use `socket_missile_N` and `weapon=missile`. If not, do it the old way. |
| `launch_lift_m` | `0.78331` | I have an VLS. Move `up × launch_lift_m` meters along the top axis of the ship from the hatch, then head forward. |
| `free_deg` | `325` | The sum of the angles you can shoot |
| `arc` | `[20.0, 340.0]` | The range to shoot `[시작, 끝, 시작, 끝, …]` (unfolded list), Diagram. 0 = front, +90 = left, 180 = back. The back-cold range is written as 180.`[20, 340]`) |
| `traverse` | `[-120.0, 120.0]` | It's an `[최소, 최대]` angle that attaches only to the turret with a rotation limit. You can go beyond 0° and 180°. There's no value to the old group and no limit. |

It's the front of the socket. Blender· glTF is +X on the socket, Godot is `-basis.z` on the Addon base. Turret's `arc` and `traverse` are angled by the hull on the rotation axis. For example, the limit is ± 120° the Day of Judgment +110° − 110° Pass the front to change the aiming. The local rotation limit of the abdominal turret changes the sign and changes both ends.

### Turret head `turret_<무기>_N`

| Key | Meaning. |
|---|---|
| `socket` | The socket name of this turret |
| `weapon` | Type of weapon |
| `up` | 1 Above the spaceship, below the -1 (the turret is a frontal axis, and the 180 is flipped over) |

The turret head rotates around its local up axis (Blender +Z, glTF +Y, Godot `rotation.y`). The barrel `_gun` elevates around its local side axis (Blender Y, glTF X, Godot `rotation.x`). Heads and barrels with LODs carry `lod_error_m`, `MSFT_screencoverage` and `MSFT_lod` on their nodes.

### Light socket `socket_light_N`

| Key | Value | Meaning. |
|---|---|---|
| `light` | `nav`, `stern`, `beacon`, `strobe` | Back Type |
| `color` | `[1.0, 0.08, 0.05]` | The ColorsRGB) |
| `size_m` | `0.08` | Lens size, meter |
| `blink` | `[1.5, 0.05, 1.49]` | Blinking light only: `[주기, 켜진 시간, 시작 시각]` second |

The front of the socket is lit by the back.

### Engine socket `socket_engine_N`

There are no extras. Front of socket (Blender +X) → It's the direction in which this fire is blowing. One for each nozzle.

### Far mesh node `<배>_FAR`

If you have LOD steps on a distant spacecraft, you have `lod_error_m`, `MSFT_screencoverage`, and `MSFT_lod`.

## Materials

| Materials | glTF | Notes |
|---|---|---|
| `hull`, `hull_dark` | Opaque | Panel, roughness and normal textures. Corsair uses `hull_base_worn` for worn panels and `hull_lights_base_worn` for `hull_lights`. The metallic and roughness multipliers for `hull` vary by faction (`paint.FINISH`). Vanguard matte titanium uses 0.2 / 1, Corsair forged graphite 0.32 / 1 and Sovereign satin ceramic 0.08 / 0.48. |
| `hull_lights`, `exhaust_burn`, `glow_disc` | Opaque, Emission | `KHR_materials_emissive_strength`. `hull_lights` is the same as `hull`. |
| `canopy` | Opaque (`alphaMode: BLEND` on `ultra` fighters) | A spaceship with a cockpit. Each glass is faction (Vanguard blue, Corsair almost black visor, Sovereign amber) |
| `lights` | `alphaMode: BLEND`, emission | Marker Lenses`decals.png`). Corsair fighter's nose under the red sighting lens is also this material, but it's not a back, so there's no `socket_light_N`. |
| `trim` | Opaque, metallic 0.78~0.85 | Metal Te: Sovereign gold te (with cante, optical miner lens te), Corsair copper heat sink and low temperature sphere, `halo` nozzle te (plate texture) |

Each ship uses only its own material (no `hull_lights` for a fighter without a window, and no `trim` for a spacecraft with its parts).

All meshes have vertex colors `COLOR_0` (RGBA, normalized bytes), multiplied by the base color. The color of the spacecraft goes into this value only, and the material and texture are the same for all spacecraft. I don't put tangen in it (make it when the engine gets it).

## `fleet.json`

It's a list of items for each ship in the bundle. Ship class order, then file name order.

| Key | Yes | Meaning. |
|---|---|---|
| `file` | `"cruiser_01.glb"` | GLB File Name |
| `role` | `"cruiser"` | ship class |
| `seed` | `"cruiser-0r1"` | Final Generation Seed. After the ship class, add the input seed and retry to `r1`, `r2`, etc. So when we do it again, we just use the integers that we type like `--seed 0`. |
| `family`, `family_seed`, `variant` | `"escort"`, `0`, `"recon"` | The name of the series, starting with 0, and in individual formats. |
| `manual_part` | `"arm_canted_short"` | The name of the part selected by the user. Auto-select when omitted |
| `wear` | `true` | Record only when wearing. |
| `look` | `"outlaw"` | faction: `regular` Vanguard Navy(vanguard), `outlaw` Corsair(corsair), `sovereign` Sovereign |
| `faction` | `"corsair"` | faction names of design systems (`vanguard`, `corsair`, `sovereign`; blueprints without fractions) `null`). It's the same thing as `look`. |
| `length_m`, `size_m` | `21.8`, `[21.8, 10.99, 4.59]` | Length, size `[x, y, z]` (Blender axes, meters). `length_m` and `size_m[0]` are the battlefields of the impactor, including the barrel in the static position. Except for the marking distance from the surface. |
| `parts` | `["bridge_ridge", "turret_dual", "turret_dual", "arm_sponson", …]` | Wrote Part Name |
| `paint` | `{"hull": [0.604, 0.247, 0.127], "accent": [0.052, 0.518, 0.78], "zones": []}` | hull color, highlighting color (HLS), highlighted color (faction ship empty list: highlighting as marking) |
| `tris` | `{"LOD0": 8146, "LOD1": 4086, …, "COL": 396}` | Triangle count (with the exception of turret), collision |
| `lod_error_m` | `[0.0611, 0.1346, 0.4276]` | Step-by-step error |
| `turrets` | Bottom | Turning Turret List |
| `weapons` | Bottom | List of weapons |
| `weapons_asked` | `4` | The number of weapons that recipe wishes for |
| `lights` | Bottom | List of lights |
| `markings` | Bottom | Markings |
| `sockets` | `{"engine": 6, "weapon": 4, "light": 7}` | Number of sockets |
| `expected_engines` | `6` | Number of nozzles to have |
| `far` | Bottom | Far mesh |
| `textures`, `textures_embedded` | `["textures/hull_base_f6d238.jpg", …]`, `false` | Texture files you write |
| `balance` | `{"wild": false, "tries": 2, "bad": [], "blocked": [], "heavy": [], "unlit": []}` | Balance check: Odd ship, how many times it passed, misplaced, unshootable weapon, over budget (`"6288 tris > 6000"`), no navigation lights (`"no nav lamps"`; both 8 times remain the same) |
| `mb`, `seconds` | `1.4`, `6.2` | GLB Size (MB), the amount of time it took to create (in seconds) |

Every `seconds` is different. The rest is always the same code.

The above selection field also goes into `<배>.spec.json`. The GLB node and socket protocol are the same. In `--variant all`, the number varies depending on [Number of formats by series](04_roles.en.md#available-ship-families). The frigate, destroyer, cruiser, and battleship files are 01~06 seed 0, 07~12 seed 1. Fighters, corvettes, carriers and civilian ships are 01~02, seed 0, and 03~04, seed 1. If you just draw one format, then 01 and 02 are seed 0 and 1 respectively. When combining multiple groups, check `role`, `faction`, `family`, `family_seed`, and `variant` together. The same type of seed also shares a hull number. `--only` specifies the file number of the current setting. Lists with empty lists and out-of-range numbers will be rejected before the output of both profiles can be started. `--wear` does not change the number.

If you specify `--seed N`, the file number is the same as the batch generation. The base model and the single format are `N + 1` and `--variant all` is `N × 함종별 형식 수 + 형식 순번`. Let's start with 1. The input seed is available in file number and format, so it doesn't add a separate field.

Some basic and large cargo ships only store the [`hold_layout`](03_parts_and_recipes.en.md#base-model-cargo-dimensions-hold_ranges) in blueprint. The key is `부품명@장착위치` and the value is the actual dimension to apply to that position. Existing blueprints without this field use the dimensions on the parts and mounting specifications.

In the blueprint that changed the hull ratio, `proportions` in the central section. This is the unit before assembly and the completion length is `fleet.json` to `length_m`. The fixed `chamfer` in the series can also be written to the blueprint or the value of the hull part. Sensors and civilian work equipment did not add separate game sockets.

The muzzle field of view is calculated from the surface where the chamfer of the profile is applied. `game` and `hi`, made from the same seed, can also vary by `arc` and `free_deg` near the boundary. Use `fleet.json` in the same folder as your model. In both profiles, contrast the design, weapon socket and mechanical rotation limit (`traverse`), and check each model's fixed-fountain front and turret angle separately with [Check Profile Comparison](09_quality.en.md#compare-both-profiles).

### `weapons[]`

```json
{"socket": "socket_cannon_0", "type": "cannon", "mount": "turret", "up": 1, "turret": "turret_cannon_0",
 "arc": [[-165, 165]], "free_deg": 335, "forward_clear": true}
```

`arc` is a list of `[[시작, 끝], …]` pairs, unlike GLB extras. `traverse` is a pair of sockets. The `forward_clear` is open. There is no `turret`.

Interference between 13-6 and two turrets at the same time is reflected in `traverse`. The existing file format is the same. The angle of the previously created group needs to be rebuilt. [Quality Report](09_quality.en.md#generation-quality-report) is stored separately outside the group.

If it is `type: "missile"`, you can have optional `launcher` and `launch_lift_m`, such as sockets. `vls`'s `forward_clear` should have both a vertical departure and the forward path behind it open. The socket itself is in the hatch.

### `turrets[]`

```json
{"node": "turret_cannon_0", "gun": "turret_cannon_0_gun", "socket": "socket_cannon_0", "tris": 152,
 "lod_tris": {"head": [], "gun": [92, 36, 28]}, "lod_error_m": {"head": [], "gun": [0.0285, 0.0663, 0.0664]}}
```

`tris` is the head and barrel of LOD0. A single piece of box, like an autocannon head, does not have an LOD.

### `lights[]`

```json
{"socket": "socket_light_3", "light": "beacon", "color": "red", "size_m": 0.08, "blink": [1.2, 0.12, 0.87]}
```

`color` is the name (`red`, `green`, `white`, `amber`). GLB Extras have an RGB value.

### `markings`

`built` can also contain a two-digit maintenance number (`svc`) on the blank side and a unit sentence (`unit`) on the bridge. The unit's sentence is a small repetition of the ship's faction statement. `num` and `emb` count only the existing main hull number and statement.

```json
{"number": "33", "emblem": "navy.1", "style": "clean", "built": {"num": 1, "emb": 1, "lbl": 1},
 "tris": 16, "offset_m": 0.002, "items": 5, "lods": [[5, 16, 0.0046], [4, 12, 0.0145], [0, 0, 0.0]]}
```

`built` is the number attached (`num` number, `emb` sentence, and `tally` shot indicator (separately on the side of the nose when the number is on the top: Corsair fighter; the shot indicator on the side is on `num`), `lbl` Label, `haz` warning stripe, action highlighting `str` Vanguard row, `sla` Corsair Shooter, `lin` Sovereign `emblem`, `navy.0` to `7`, `outlaw.0` to `5`, `sovereign.0` to `3` or `null`, `items` is marked. Number of groups (line number) One), `lods` is `[남은 묶음, 삼각형, 가장 높이 띄운 거리]` for every LOD step.

### `far`

```json
{"node": "fighter_01_FAR", "distance_m": 123.81, "px": 48, "tris": 492, "error_m": 0.0596,
 "lod_tris": [247], "lod_error_m": [0.2278]}
```

## Studio settings files

`.shipkit.json` stores `format` (`shipkit.studio`), `schema` (1), `generator_version`, `bpy_version` and the generation input. `role`, `faction`, `variant`, `seed` (integer before retry), `profile`, `wear`, `embed_textures`, the `manual_part` Input. The mission variant of the auto-selection part and base model is `null`, respectively. If the screen matches the creation result, the missing file is checked by including the used part name in `required_parts`. Does not include storage paths.

[Open settings](../shipkit/studio_files.py) will not notify you of unsupported file formats or parts that are missing. The difference between the generator or the bpy version will be shown before application. Blueprint `miner-1r1` Input Seeds 1 Except for the bee-bells, as in the other hand. `fleet.json` Check whether the texture is built-in. Unverified options use game-specific and shared textures as defaults after the instructions.

## `<배>.spec.json`

The placeholder 배 represents the ship name. This is `fighter_02.spec.json` from the [single-ship conversion walkthrough](11_studio_and_pixels.en.md#build-a-ship-and-convert-it-to-sprites-and-slices), generated with `--roles fighter --seed 1 --profile game`. With the same code and parts, `shipspec.build(spec)` reconstructs the geometry.

```json
{
  "seed": "fighter-1",
  "role": "fighter",
  "hull": "hull_corsair_fighter_heavy",
  "nose": "nose_chisel_short",
  "engines": 2,
  "pod_rate": 0,
  "symmetry_y": true,
  "parts": [
    {"use":"canopy_visor_long","at":"F0"},
    {"use":"boom_fighter","at":"F0"},
    {"use":"bay_fighter","at":"base"},
    {"use":"sight_red","at":"F2"}
  ],
  "colors": {
    "hull": [0.604,0.17,0.127],
    "belly": [0.606,0.11,0.136],
    "metal": [0.591,0.3,0.1],
    "copper": [0.083,0.49,0.49],
    "silver": [0.593,0.74,0.136],
    "accent": [0.052,0.518,0.78],
    "glow": [0.042,0.505]
  },
  "size": 7.5,
  "look": "outlaw",
  "marks": {
    "style": "worn",
    "number": "81",
    "emblem": "outlaw.2",
    "side_emblem": false,
    "tally": true,
    "labels": 0.12,
    "hazard": 0.15,
    "accent": "band",
    "number_at": "top",
    "band": {"at":[0.24,0.36],"width":0.08,"tilt":-20}
  },
  "style": {
    "top": [["none",0.75],["grid",0.25]],
    "side": [["none",0.7],["grid",0.3]],
    "bottom": [["none",0.8],["grid",0.2]],
    "front": [["none",1]]
  },
  "windows": false,
  "beacon": "amber",
  "rough": 0.1,
  "machinery": 0.1,
  "shape": {"front":0.935,"rear":1.023,"boom_shift":0.036},
  "bevel_segments": 1,
  "bevel_limit": "VGROUP"
}
```

`colors` is a fraction palette (`paint.FACTIONS`: `hull` side, `upper` top, `belly` bottom, `metal` weapon and armored band, Sovereign `trim` Gold, Corsair `copper`, `silver`).  `marks.accent` stands for action highlighting (`stripes`, `slash`, `line`).

The base model `shape` is [Assembly dimension according to ship class and faction](03_parts_and_recipes.en.md). The front and rear length of the fighter, the boom position, the drill length of the miner, the engine position of the battleship. The loading dimensions by position of the transport and cargo ships are recorded separately in `hold_layout`. The `.shipkit.json` stores the input seed and the selected part.

`parts[].at` is an anchored section. In the example above, `boom` is placed in `F0` according to the anchor configuration of the hull. Like the `wingtip`, the anchors made by the parts remain. The missing value is [`geometry.blueprint.complete()`](../shipkit/geometry/blueprint.py). When you open the blueprint in Studio, you restore the creation input and use Python's [`shipspec.build()`](../shipkit/shipspec.py) to assemble the specifications as they are.
