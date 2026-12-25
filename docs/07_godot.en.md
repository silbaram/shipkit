# 07 Godot add-on and examples

[한국어](07_godot.md) · **English**

This guide covers **3D GLB import**. The [Shipkit add-on](../godot/addons/shipkit/) restores `MSFT_lod` and the off-scene far mesh, then sets up the forward axis and collision nodes for use in a game. Initial tests ran on Godot 4.6.3. Tests on 4.7.2 covered hull vertex colors and the fleet view.

## Files

| Files | Purpose |
|---|---|
| `plugin.cfg`, `plugin.gd` | Editor plugin. Register the two below, get the spaceship and turn on the mipmap of the shared textures. |
| `msft_lod_gltf.gd` | `GLTFDocumentExtension`. When reading glTF, leave LOD meshes and far meshes of `MSFT_lod` in node metadata (`_msft_lod`, `_shipkit_far`) without discarding them. It runs on all glTF's, but it only leaves metadata on nodes that have LOD steps or extras `far_node`. |
| `ship_import.gd` | `EditorScenePostImportPlugin`. Forward-turning, LOD-stepping, collision-moving, marking material, distant spacecraft nodes |

## Installation

1. `godot/addons/shipkit` Copy the folder below `addons/` of the game project.
2. Keep the relative path of the shared GLB and `textures/` folders and copy them to the project. GLB, created with `--embed-textures`, contains textures. Add `fleet.json` to your fleet list.
3. Project Settings → Turn on "shipkit" in the plugin.
4. If you have imported GLB before turning on the add-on, select it from the filesystem window and reimport it.

[`bench` `proto`](08_godot_projects.en.md) installs add-ons and models together. Open your project in the editor or import it into `godot --headless --path proto --import` for the first time. If you have replaced the add-on in an existing project, you will need to reimport the already imported GLB to reflect the change.

## Importing 2D scenes

[Sheet and slice stack](06_output_format.en.md#2d-ship-sprite-sheets) copies the entire gaming folder and deploys the `.tscn` of the spaceship. This path does not use the 3D import add-on. Include the JSON that the scene reads in the `*.json` in the export filter and maintain the license that came with it. You can find the files you need in [Game bundles and original archives](11_studio_and_pixels.en.md#reopen-or-move-a-project).

## Import options

Pick a GLB and change it from the import dock (you can leave it different for each spaceship).

| Options | Value | Meaning. |
|---|---|---|
| `shipkit/forward` | `-Z (Godot forward)` Basic, `+Z (glTF model front)`, `+X (as exported)` | Where to turn in front of the ship |
| `shipkit/far_distance` | 0~4, Basic 1.0 | Multiply by the distance (`far_m`) to a distant spaceship. 0 doesn't make distant spacecraft nodes. |
| Root Type (Godot default option) | `Node3D` Basic, `RigidBody3D`, `CharacterBody3D`, `Area3D`... | If you pick a physical body, the add-on will move the collision shape directly below the root. |

Set up a project to apply to all spacecraft at once → Import Defaults (Defaults) → Change the scene.

## What happens during import

```
Read GLB ─ msft_lod_gltf.gd stores LOD and far meshes as metadata
  ↓
_pre_process (ship_import.gd) for Shipkit models only
  Rotate the mesh, LODs, far mesh, collision points and node transforms about +Y
  ↓
Godot handles -convcolonly → StaticBody3D, shadow meshes and native LODs
  ↓
_post_process (ship_import.gd)
  LOD — use the kit meshes as LOD levels and rebuild the shadow mesh with matching levels
  Collision — for a physics root, move CollisionShape3D under it and remove StaticBody3D
  Markings — set the lights material to TRANSPARENCY_ALPHA and use the highest render_priority
  Far mesh — place <ship>_FAR MeshInstance3D beside the ship and set the distance
  ↓
plugin.gd after import — enable mipmaps and reimport the textures/ files used by this ship
```

Forward, collision, marking, and distant spacecraft are only for ships that are built by the kit (GLB with `shipkit` in the original node extras). LOD Put it in any file with `MSFT_lod`.

### Front direction

If base (`-Z`), the ship is -Z, +Y, and +X on the right. The socket is also turned around, and the direction of firing or flushing is `-basis.z` of the socket. The weapon socket checks the front (-Z) and the engine socket checks the back (+Z).

| `shipkit/forward` | Front of the ship. | The direction in which the socket shoots | `forward` |
|---|---|---|---|
| `-Z` (Default) | -Z | `-basis.z` | `Vector3(0, 0, -1)` |
| `+Z` | +Z (`MODEL_FRONT`) | `+basis.z` | `Vector3(0, 0, 1)` |
| `+X` | +X (as exported) | `+basis.x` | `Vector3(1, 0, 0)` |

The angle of the fire arc (0 = front, +90 = left) is `Basis(Vector3.UP, deg_to_rad(각도)) * Vector3.FORWARD`, which is the direction of the spacecraft base (when it is the default `-Z`).

### LOD

The kit's LOD mesh enters the LOD phase of the spacecraft's mesh. Each node is an `MeshInstance3D`, and each material has a phase. Godot moves to the next step when the error (`lod_error_m`) is smaller than the 1 pixel on the screen. If you grow the project configuration `rendering/mesh_lod/lod_change/threshold_pixels` (default 1.0), it will decrease earlier.

- At some stage, when a material is completely gone, it doesn't draw that material (put in an empty triangle).
- Godot With only a shorter index list than the surface itself, the kit receives only steps. `lights` Surface LOD0 Make it smaller.
- The shadow meshes are reworked in the same way. If you leave the shadow mesh created by Godot alone, the Compatibility renderer dies when it draws a distant shadow.
- The turret head and barrel each have an LOD.

Without the add-on, Godot creates LOD itself, which rarely reduces the hull (triangle 77~85%) because of the angled face and the box UV.

### Remote Spacecraft

`<배>_FAR` `MeshInstance3D` is created by the same transformation next to the spacecraft node.

- `visibility_range_begin` = `far_m` x `shipkit/far_distance`, free(`visibility_range_begin_margin`) 5%. When it's far away, it's the 1.05 spacecraft, and when it's coming, it's the 0.95 spacecraft.
- The `visibility_parent` of the spacecraft node is `<배>_FAR`, so it's close enough to the spacecraft and all its turrets, just a distant one. The nodes of the hidden spacecraft (sockets, turrets, collisions) can move and write.
- To change the distance during the game, fix `<배>_FAR`'s `visibility_range_begin`.
- The far mesh also has an LOD step and a shadow mesh. Shadow Layer GI settings follow the spacecraft.
- The material uses the same name material of the spacecraft mesh. Draw calls are 2's per ship.

### Hull color and marking material

Godot Some of the `hull` material in 4.7.2 did not multiply by the base color even after reading GLB's `COLOR_0`, so Hull looked white. The add-on turns on `vertex_color_use_as_albedo` of the built-in `hull` material with vertex colors. Please refresh the add-on for your existing project and bring back that GLB. You don't have to recreate the ship. You can use the [Imported material inspection](09_quality.en.md#variants-and-wear) to see if it actually works.

glTF's alpha blend material, Godot's deep sun pass (`TRANSPARENCY_ALPHA_DEPTH_PRE_PASS`). Then each ship gets one more draw calls, and a little marking on the board casts a shadow. The add-on normally replaces `lights` material with alpha (`TRANSPARENCY_ALPHA`) and sets `render_priority` to the front (-128). The see-through `canopy` glass of an `ultra` fighter also gets plain alpha: otherwise the glass casts a shadow and the cockpit goes dark. I don't touch the user-replaced material.

### Texture Mipmap

Ships use the same file in `textures/` together and upload the Godot texture only once per file. Just because the image file is imported without a mipmap, the `plugin.gd` takes the ship and turns on its texture mipmap and brings it back. The user does not touch the texture.

## Imported scenes

```
<root>                       Root Type (default Node3D)
├ cruiser_01                 MeshInstance3D with LODs, visibility_parent = cruiser_01_FAR
│ ├ (StaticBody3D            Generated from -convcolonly for a Node3D root
│ │   └ CollisionShape3D)
│ ├ socket_engine_0 …        Node3D
│ ├ socket_light_0 …
│ ├ socket_missile_0 …       Fixed weapon
│ └ turret_cannon_0          MeshInstance3D for the turret head (yaw with rotation.y)
│   └ turret_cannon_0_gun    MeshInstance3D for the barrel (elevation with rotation.x)
│     └ socket_cannon_0
├ cruiser_01_FAR             MeshInstance3D for the far mesh
└ CollisionShape3D           For a physics body root, replacing StaticBody3D
```

glTF extras of nodes are read by `get_meta("extras")`.

```gdscript
# Find all weapon sockets in the ship scene
func weapon_sockets(root: Node) -> Array:
	var out := []
	for n in root.find_children("socket_*", "", true, false):
		var x = n.get_meta("extras") if n.has_meta("extras") else {}
		if x.has("weapon"):
			out.append(n)   # x.weapon, x.mount, x.up, x.free_deg, x.arc
	return out

# Firing position and direction (default shipkit/forward)
var from: Vector3 = socket.global_position
var dir: Vector3 = -socket.global_transform.basis.z
```

`arc` is an open list for `[시작, 끝, 시작, 끝, …]`. It's in [06 Output formats](06_output_format.en.md).

## Physics

- If you bring the Root Type to `RigidBody3D`, the spacecraft will soon be a physical body. Its collision shape is one convex shell (dot 50~253).
- **The physics engine recommends Jolt.** (Project Settings → Physics → 3D → Physics Engine). Godot 4.6.3 The default (GodotPhysics3D) is a few ticks, because it sometimes prevents large convex shells from making contact points. It's not a kit shell, it's a Godot-side problem (it's the same shell that Godot made).
- The default weight is 1 kg, so we set the `mass` in the game.
- Thin fighters can pass each other as fast as they can. `continuous_cd` Turn on (Jolt) 150 I stopped at m/s.
- In the scene where the 80 chuckle hits (15 seconds), it was 0.4~0.65 ms(Jolt) per frame, and 3.0 ms(GodotPhysics3D) per frame.

## Anti-aliasing

The stairwell of the ship outline is reduced to Game Project Settings `rendering/anti_aliasing/quality/msaa_3d` (2 x, 4 x). All three renders. There is no FXAA in the Compatibility and no alpha cover (4.6.3) kit to draw the marking with an alpha blend.

## Importing without the add-on

| | Add-ons available | No add-ons |
|---|---|---|
| Front | -Z (optional) | +X |
| Socket direction | `-basis.z` | `basis.x` |
| LOD | Kit LOD | Godot is made by LOD (hulls rarely decrease) |
| Remote Spacecraft | `<배>_FAR` | Not in (outside the scene) |
| Collision | Move to Root Type. | `StaticBody3D` |
| Marking material | Usually alpha, no shadow. | Deep Sunpath (+1 draw calls) |
| Texture Mipmap | Instantly on | On when the editor draws on 3D |

## Limitations

- A preview of the Advanced Import Settings shows +X in front of the add-on because it is before the touch.
- When you move nodes in the import script, you need to empty the owner first to get a "owner inconsistent" warning (the addon does this).
- In the headless (SceneTree) script, the root goes into the tree after `_initialize`, and we do `await process_frame` first.

## Example scripts (`godot/examples`)

It's not part of the add-on, it's a script that the game is supposed to fix. The prototype (`godot/prototype`) uses both.

### `turret_aim.gd`: Turret aiming

Put an `Node` under the scene of the ship. Find the turret (extras of the `turret_*` node) and tell us which socket is targeted. Shooting is a game.

| Exported Value | Default | Meaning. |
|---|---|---|
| `ship` | Parent Nodes | Spaceship Node |
| `target` | None | Target Node |
| `yaw_speed`, `pitch_speed` | 90, 60 | degrees per second |
| `min_pitch`, `max_pitch` | 0, 75 | Barrel angle range |
| `tolerance` | 1 | In this case, it is spring. |
| `forward` | `(0, 0, -1)` | Fits to import's `shipkit/forward` |

- `aim_at(위치)`: Target point. Get back to the `aim_at(null)`.
- `sockets_on_target() -> Array[Node3D]`: The socket of the turret that is aimed at the target and not the fire arc.
- When the target is outside the fire arc (`arc`), the turret rests head-on. The target is the firing line that exits the socket by calculating the barrel height.
- Tests: Turret 159, 8,948, 0.0004, which is the most out of reach.

### `ship_lights.gd`: Light Flare

Place the `Node3D` next to the spacecraft node (under the root of the spaceship scene). When you put it under a spacecraft node, it hides together when it turns into a distant spaceship. Read the light socket once and draw one `MultiMesh` (draw calls 1) per ship.

| Exported Value | Default | Meaning. |
|---|---|---|
| `ship` | Find node with extras `shipkit` under parent | Spaceship Node |
| `size_by_kind` | nav 5, stern 5, beacon 6, strobe 8 | Multiple lens sizes |
| `energy` | 3 | Brightness |
| `min_px` | 3 | Not smaller than this on screen |
| `forward` | `(0, 0, -1)` | Fits to import's `shipkit/forward` |
| `lights_on` | true | Turn it on and off |

- The blinking shader calculates `TIME` and `blink` of the socket, so the script doesn't have to be framed every time.
- I'm going to draw a square that looks at the camera as an add-on mix. The navigation lights and taillights are blurred on the opposite side, and the back of the hull is obscured.
