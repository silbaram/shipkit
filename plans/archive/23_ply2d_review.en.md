# Comparing 2D ship rendering methods

[한국어](23_ply2d_review.md) · **English**

2026-12-23 · [Phase 23 Integration](23_pixelplanets.en.md) · [Phase 24 Plan](../24_studio_ux.en.md) · [Phase 25 Application Plan](25_ply2d.en.md) · [ply2d Repository](https://github.com/danielwh2/ply2d)

**The combat output maintains the original top view sheet, and the 32 orientation sheet taken from the original GLB is reviewed first when enhancing the stereoscopic feel.** In a hangar or Studio preview, which rotates slowly with the mouse and looks sideways, the continuous rotation of ply2d is useful. Both methods were only used in comparison. No new output mode or Node.js dependency was added to the product.

## Rotation and recognition

![Four results showing Corsair fighters of the same size](../samples/ply2d_turn.png)

Corsair `fighter_02`'s hull length is approximately 96px, the palette is in 32 color, and the image is enlarged to two spacecraft. The column is the requested angle, and the sheet shows the image closest to that angle. No extra game lighting and 2D engine effects were added.

| From above. | 9 degree input | Observation |
|---|---|---|
| Shipkit top view 16 direction | 0 Degree | Asymmetric barrel, hull paint and markings are clear. 22.5 also changes the image at intervals. |
| ply2d Godot Adapter | 9 Degree | Turn the 32 layer directly and see a very small rotation. On the dark side there is a line between the floors and the mains are on the other side. |
| ply2d CLI 16 Direction | 0 Degree | The lateral contrast and contours are softer, but when made into sheets, the continuous rotation disappears. |
| Shipkit Shooting Experiment 32 Direction | 11.25 Degree | Keep the main gun and marker in the direction, and the tank and side surface will be revealed. When stored in the same column size, the seat area is two spaceships in the 16 direction. |

The last row was shot with only a regular projection camera in the copy of [Existing Converter](../../pixelplanets/tools/ships/bake_ship.gd). Reduce the horizontal plane to the 0.68 spaceship. There were no truncated or empty spaces in the color sheet of the 32. It is not the result of a game that links the firing position to dynamic lighting.

## Direct GLB input

![All three action aircraft and Corsair cruisers.](../samples/ply2d_fleet.png)

The first line is the existing 0.3m/px output. From the second row, the original conversion to [ply2d 0.1.1](https://www.npmjs.com/package/ply2d/v/0.1.1), excluding crash meshes, built-in external textures to PNG, followed by the resolution and palette magnification. From the second to the fourth row, the longest axis was rounded to the existing scale and the color 16 was used. The fifth row is 96 Boxel and 32. Each row has a spaceship-specific display width for visual comparison. Everyone uses `--fill` and turns off the floor shadow.

- **Appearance** [GLB Loader](https://github.com/danielwh2/ply2d/blob/main/src/importers/glb.ts#L187-L279) also reads the child mesh of the scene. The Shipkit's impact shell was placed between the wings. In the case of the fighter 02, when the crash mesh was removed at the same resolution, the filled voxels were reduced from 2,191 to 1,384. Conventional converters filter crash mesh and far mesh.
- **Paint** Shipkit's game GLB refers to JPG and PNG as external files. The default import did not follow this path, so textures were built into the copy. The [Godot Adapter](https://github.com/danielwh2/ply2d/blob/main/adapters/godot/SpriteStack2D.gd#L118-L195) draws color sheets by layers. CLI does not automatically connect the normal and emission data.
- **Left and right launch.** · [Axis conversion of ply2d](https://github.com/danielwh2/ply2d/blob/main/src/importers/voxelize.ts#L90-L106) reverses the Z of the Y-axis. Existing Shipkit uses +Z below the screen. Before conversion, the coordinate system should be adjusted and the 3D socket preserved. On an oblique sheet, rotate in the direction you actually see it and project it up to its height. In the case of the tested fighter, the height can only be ignored, depending on the socket, up to about 7.2px.
- **Battleship Size** · Match `battleship_02` to 0.3m/px and it will be 245×107×74 Boxels. One layer of 74 followed by 18,130×107 PNG passed the import phase, but 16,384 limit error occurred when reading textures in Godot 4.7.2 Compatibility. In order to do this, you need to modify the adapter.

## Rotation cost for 50 ships

For Windows, Radeon 8060 S, Godot 4.7.2 Compatibility, 1380×880, and Vertical Synchronization. Each frame was given a different angle to the 50, prepared for the 120, and measured twice each 300 frame. The existing [Sprite2D](../../pixelplanets/tools/godot/ship_sprite.gd) is in the 16 direction, and the adapter is shadowed on the 32 layer. There are no starlight/warfare calculations.

| Method | Frame spacing median | 95 Centigrade | The median draw calls. | triangle count |
|---|---|---|---|---|
| Existing Sheet | 0.114~0.115ms | 0.159~0.209ms | 50 | 100 |
| ply2d Godot Adapter | 0.505~0.506ms | 0.581~0.596ms | 1 | 3,200 |

Even if the layers of the same sheet are tied together at once, the coordinate calculations and drawing of each layer remain. The value above is the time between the screen drawing and the completed signal. It is not possible to generalize with pure GPU duration, multiple ship classes mixed combat, and mobile device performance. The [Web renderer](https://github.com/danielwh2/ply2d#how-it-works) and Godot adapters are different.

## Checks before adoption

1. In combat, you can set the top view and one of the four projections to coordinate movement, aiming, muzzle, engine and picture. The top view sheet can still be loaded.
2. The four-wire candidate compares the directional socket with the projection value of the original GLB and checks the truncation, emission, and visibility in the 3 fraction 30 ships. 96px Look at the enlarged image and the actual fighter size 22~26px separately.
3. On the screen where continuous rotation is necessary, the 3D preview using the same source and the fixed stack method are compared and determined. If you include an external implementation, manage [MIT Notice](https://github.com/danielwh2/ply2d/blob/main/LICENSE) together.
