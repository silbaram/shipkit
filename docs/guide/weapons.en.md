# Weapon sockets and turret control

[한국어](weapons.md) · **English**

[Shipkit](../../README.en.md) · [User guides](../README.en.md#find-a-guide-by-task) · [Studio screen guide](../12_studio_screen_guide.en.md)

Use the weapon data in `fleet.json` to find each turret node and check its firing arc. See the [Godot turret aiming example](godot.en.md#aim-a-turret).

[Type of weapon](#weapons) · [turret](#turrets) · [Firing arcs](#firing-arcs)

## Weapons

There are eight types of weapons. Everybody shoot at the front (+X). The other four are Faction weapons.

| Weapons | Shape | Parts |
| --- | --- | --- |
| cannon (autocannon) | Round base, front and side beveled gloves turret, front cylindrical carriage, round barrel 1~3(bold sleeve, fine barrel, muzzle degasser) | `turret_main`, `turret_main_twin`, `turret_dual`, `turret_belly`, For Fighters `gun_cannon`, `chin_gun` |
| Laser (Laser) | Round pedestal (Sovereign is a gold ring), flat plate and both supports, in between cylindrical and rear capacitors, one long barrel, shiny rings and ends | `laser_turret`, `laser_turret_belly`, For fighter `gun_laser` |
| Missile (missile) | A box of launchers lined up, a fighter with a missile on his arm's end rail. | `missile_pod`, Long tube two torpedo launcher `torpedo_tubes` (`"launcher": "torpedo"`, Corsair), low armored block above hatch grid `vls_cells` (`"launcher": "vls"`, Vanguard), for fighter `missile_rail` |
| railgun (railgun) | Long rail two rows, shining coils in between. Vanguard cruisers·battleship is one in a split bow house | `railgun`, bow `prow_rail` |
| rail_cannon (rail turret, Vanguard) | Angled low turret and back block, rail two-line barrel 1~3, shiny coil | `turret_rail`, `turret_rail_dual`, `turret_rail_belly` |
| rotary (Gatling gun, Corsair) | Square Turret, Rear Sided Ammo Drum, Six Barrel Bunch And Cover | `turret_rotary`, `turret_rotary_belly`, Boom `boom_rotary` |
| Rocket (Rocket Ford, Corsair) | footrest upper box, short tube grid in front | `rocket_pod`, Boom `boom_ordnance` |
| prism_beam (prism beam, Sovereign) | The middle socket of the light groove bow | bow `prow_lance` |

- The above and below weapons are `"kind": "turret"`, the weapons at the end of the fighter arm are `"kind": "tipgun"`, and the `"weapon"` sets this type.
- The Vanguard is a rail turret, vertical launcher, bow railgun, and the Corsair is an autocannon turret, 2 extension 3 extension main gun, a rocket, a missile, and a torpedo. For every ship class, the weapon seat is in the [docs/04_roles.md](../04_roles.en.md) ship class table by action. Transport and large cargo ships have one defense turret above the engine. 50%, Corsair Transporter 70% A minor is an overhead defense turret. 30~35% A carrier is a defense-turret.
- The railgun and prism beams do not rotate, so if you have a turret blocking the front of the railgun, replace it and place it in front.
- Turn the turret head and the barrel to make contact with the hull, and turn the neighbor turret independently to find the angle where the two barrels meet. Set the fire arc(`arc`) within the rotational limit (`traverse`), and if the base position is blocked or the fire arc is insufficient, create a different configuration.
- A vertical launcher is attached to the deck without a pedestal. The vertical departure distance and firing method are in [weapon socket](../06_output_format.en.md). Both VLS and torpedo use `socket_missile_N` and are separated by `launcher`.
- Reduce the number of weapons in the short section. The size is determined by the size of the face and the height of the man hull before attaching the parts. So if you change the order of parts in recipe, or add parts in front, the weapon size remains the same.
- All weapons are real weapons with sockets. There are no socket-less decorative guns.
- `check` wanted a weapon, but failed to hit a single ship. I want you to know that there are tens of thousands of spaceships that are smaller than you want.
- `verify` verifies that the socket name of GLB is the same as the number of engines in `fleet.json`, the list of `weapons`, and the list of `lights`.

### Turrets

A rotating weapon (autocannon, rail turret, Gatling gun) is divided into three pieces, allowing you to turn the turret and raise the barrel in the game. Railguns, missiles, rockets, and prism beams are stuck in the hull.

```
fighter_03                     Ship hull mesh
└ turret_cannon_0              Turret head, turns horizontally on its base
  └ turret_cannon_0_gun        Barrel, moves vertically in the turret head
    └ socket_cannon_0          Firing point, follows the head and barrel
```

- **Tag:** The round base remains in the hull mesh. The head (autocannon is the home of the turret, the laser is the plate and the support) rotates on the base, and the piece of the barrel is heard inside the head.
- **Aiming in Godot with the add-on.** Rotate the head about its local up axis (`basis.y`) using `rotation.y`, with positive angles turning left. Elevate the barrel about its local right axis (`basis.x`) using `rotation.x`, with positive angles pointing up. The socket’s firing direction, `-basis.z`, follows both rotations. Other engines can use the glTF axes directly, +Y for the head and X for the barrel.
- **Spaceship Under Turret:** It's flipped over. So at the same value, we're going in reverse of the turret on the ship: `rotation.y` + is on the right side of the ship, `rotation.x` + is on the far side (below). You can see it as `up` of the head node extras (upper 1, lower -1).
- **Search:** Head node extras have `socket` (its socket name), `weapon`, and `up`. It's also written in `turrets` and `weapons[].turret` of `fleet.json`.
- The **Firing arcs** is measured by the angle `arc` of the spacecraft seen in the turret rotation axis. If you want to change the direction of the target, keep the rotation limit `traverse`.
- **Shade:** The shade of the hull (AO) is baked without a head, so there is no shadow left when the head turns. The head and the barrel are shaded by the hull. The collision shell encloses the shape of the turret when it looks at the front.
- **LOD:** Barrels are not reduced to Decimate, but they are remade using the same weapon code to reduce the number of rounds. So even from a distance, the barrel does not appear to be flattened, but remains a pillar, and the barrel disappears when the turret turns. The step is to reduce the number of faces in the original shape → rounded pieces (8 face → 6 face) → barrel combined into one column (4 face) → 3 face. The hi board subtracts the rounded corners from the first step. Paints and shades are painted in their original shape. Like a hull, each step measures the distance (`lod_error_m`) away from the original shape, and the engine picks a step for that value. Subtract steps that do not decrease or are less than one 12 (box), so the box, autocannon, does not have an LOD head. Like a laser head, the piece that the kit doesn't step on makes itself LOD when the Godot comes in.
- **triangle count:** The game version is 96~208 up close and 32~92 far away. 92). The battleships (battleship_02, Turret) are reduced from 912 to 240, and the hi version is reduced from 6576 to 288. A flat side cut in half at the mirror stage is reattached into one, so it's closer and smaller than before.
- **`verify`:** Make sure that the head, barrel, and socket are in this order, and that the triangle count is the same as `fleet.json`.

### Firing arcs

Each time you build a spaceship, you shoot light at the 5 level in the field of arms, so that it doesn't get stuck in your own spaceship.`shipkit/arcs.py`).

Make sure the rotator moves the head and barrel. If there is a direction to hit the hull or the stationary neighbor turret, write the range from front to `traverse` to `[최소, 최대]`. If there is no rotation limit, omit it. Godot The aiming example moves within this limit, and only informs the Turret in `arc` of the goal.

- **Angle:** from above. 0 = front (+X), +90 = left(Blender +Y; -X in Godot, -Z if not), -90 = right, 180 = back.
- **`mount`:** The `turret` is a rotating turret (hull up and down autocannon, laser, rail turret, Gatling gun) and the `fixed` is a front-facing weapon (railgun, missile, rocket, prism beam, bow weapon, fighter arm end weapon).
- **`arc`:** This is a list of ranges you can shoot. GLB In extras, the number is `[시작, 끝, 시작, 끝, ...]`, and in `fleet.json`, it is `[[시작, 끝], ...]`. The back-cold range is written as 180. `[100, 260]`). Without any blockage, `[-180, 180]`.
- **`free_deg`:** The sum of the angles you can shoot. The fixed weapon is 8 when the front ± 4 degree is empty.
- **`up`:** The 1 is a single weapon on top, and the -1 is a single weapon under the spacecraft.
- **Check:** If the front of the fixed weapon is blocked or the turret does not turn to the 90 degree, the spacecraft is recreated (in the same way as the equilibrium test).

They actually shoot in the game. The game will look at this value and determine where the turret can turn and when the fixed weapon will shoot.
