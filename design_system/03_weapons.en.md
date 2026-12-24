# 03. Faction weapons and visual effects

[한국어](03_weapons.md) · **English**

The three factions use **electromagnetic weapons, heavy projectiles and rockets, or optical beams**. Each has distinct **weapon families, turret profiles, projectile effects and combat matchups**. See [tokens/weapons.json](tokens/weapons.json) for numeric values.

---

## 1. Weapons by faction

| Item | TYPE 1 · Vanguard (`vanguard`) | TYPE 2 · Corsair (`corsair`) | TYPE 3 · Sovereign (`sovereign`) |
|---|---|---|---|
| **Weapons lineage**|**Electromagnetic Bullet / Induction Missiles**|**heavy torpedo, heavy torpedo**|**Precision Optical Beam · Pulse · Drone** |
| **Main weapons** | vertebral railgun · stealth rail turret · VLS missile · Autogaus | Mid-Circuit Binoculars · Rotary Gatling gun · Multiplexed Rockets · Heavy torpedo | Continuous Prism Beam · High Speed Tracking Pulse Laser · Autonomous Optical Bit |
| **Turret Molding** | Low and angled stealth tilt housing + long 2~3 extension rail barrel | Idle bolt fixed shield turret + defibrillator + exposure cartridge· 6 extension barrel | Rounded Ceramic White Dome + Champagne Gold Collar + Slit Emission |
| **Ballistic· FX color** | Ice Cyan `#38E8FF` + White High Speed Trajectory | Melt Amber `#FF8C1A` · Gold Grenade + Large Flame Explosion | Turquoise `#00F0D4` + White Core Irradiation |
| **Battle Strengths** | Ultra-long-range through-shoot / guided missile Japanese shooting | Heavy torpedo (heavy torpedo) | Shot speed 0 (instant) Ultra-precise hit · Mobile combat / Fighter interception |
| **Battle Weakness** | Slow speaker interval · Ultra-close turret turning burden | Slow speed·Large dispersion·Super long range sniper | Low penetrating force · Maintaining range and need for continuous investigation |

### The Rock-Paper-Scissors
- **TYPE 1 → TYPE 2 Forced:** Long-range railguns and VLS-guided missiles accumulate significant damage before `corsair` enters close-range.
- **TYPE 2 → TYPE 3 Forced:** The `sovereign`'s continuous beam thrusts into the roundabout and rocket ammunition and heavy torpedo.
- **TYPE 3 → TYPE 1 Forced:** Irradiation beam and high-speed turning turret intercept `vanguard`'s missile and fighter squadron and avoid the railgun frontal firing squadron.

---

## 2. 3D weapon models and sockets (`shipkit/weapons.py`)

All 3D weapons comply with the below geometric rules to ensure that the `shipkit`'s rotational turret and fire arc checks (`arcs.py`) and Godot auto-targeting (`turret_aim.gd`) remain in operation.

### 1) Rotating turret 3 single-degradation rule
The rotary weapon (`mount: "turret"`) is tagged as an 3 part (`face layer 'turret'`) in the mesh phase and separated by a separate node when exporting GLB.
- **Fixed ring (`0` — hull attribution):** The rotating pedestal ring attached to the hull face.
- **Turret Head (`head`, `2t+1` — Yaw Turns):** When mounted, the normal lines (`up`, Godot `+Y`) are rotated horizontally on the axis.
- **barrel (`gun`, `2t+2` — Pitch Boolean):** `head` As a child node, the local side axis (`pitch` pivot) is the base of the bottom and bottom booms.
- **Socket clearance principle:** The top end of all rotating parts is placed below the socket position (`cannon`:`0.85 r`, `laser`:`0.80 r`) to ensure that the fire arc ray (`arcs.py`) is not blocked by its own turret.

### 2) by action 3D Weapons Parts Molding Guide

#### Batch Inspection and Output

The revolver adjusts the radius and center to ensure that the barrel end and rear swivel in one place. On the sloping deck, fill the base with the height of the pivot position. The back of the laser barrel should not penetrate the deck even when listening to 75°.

Save the firing arc with a muzzle beam and rotate the head and barrel with the actual rotation axis. First, examine the hull and other turrets of the base position. Next, the Turret independently combines the accepted positions of the two groups. Left 5° Thickness and rotation range, both ends·middle, upper and lower 0~75° 15° Check with interval. The abdominal turret lifts the barrel down.

If the operating range of the two groups can overlap, divide each interval in half and recheck it with the maximum 2.5° and the upper and lower 7.5° intervals. The range beyond 180° also divides within the rotation limit and then converts the angle. The bounding box is used only to select a position to compare, and only limits rotation if the actual triangle intersects. It does not guarantee continuous operation between samples.

When the two turrets are in contact, reduce the rotation limit (`traverse`) on the side that is more backward from the front and re-set the fire arc(`arc`) within it. If there is a lack of firing arc or interference from the front, re-unplug the batch. [Quality Report](../docs/09_quality.en.md#generation-quality-report) checks both sockets and angles in the output source mesh. Continuous movement between specimens is not guaranteed.

Below are the weapons design goals. The prototype retains `weapon=missile` in [GLB Sockets fleet.json](../docs/06_output_format.en.md) and selects performance and effects in `launcher`. Apply `heavy_torpedo.stats` of [Weapon Tokens](tokens/weapons.json) to heavy torpedo. The VLS and regular missiles maintain their existing prototype levels.

| Prototype firing method | Basic Damage | Reload | Speed | Base Range | Max Turnaround Rate | Rider Standard Launch Half-angle |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary MissilesVLS | 60 | 6 sec | 170 m/s | 1,000 m | 2.4 rad/s | 60° |
| heavy torpedo | 120 | 8.5 sec | 135 m/s | 920 m | 1.1 rad/s | 45° |

Damage and distance are affected by the size of the spacecraft. Fleet Battle also applies by ship class combat correction. You can check the measurement method on [Prototype Combat Test](../docs/08_godot_projects.en.md#missiles-and-combat-contributions).

#### Armament placement of mission variant

The Phase 13’s initial, improved, and heavy armament type increases the weapon socket one by one per step. The turret divides the small turrets in the upper and lower parts. The missile type applies the existing `vls` protocol to Vanguard's multiple launchers and Sovereign's narrow columns, while Corsair uses the forward-fired `torpedo`. Corsair destroyer moves the additional launcher down the hull to avoid the front launcher. The reconnaissance sensor is a molding component. It doesn't affect detection distance or combat AI.

#### TYPE 1 (`vanguard`) — Electromagnetic Rails & VLS
- **`spinal_railgun` (`weapon: "railgun"`, `fixed`):** In the interlaced player central channel, extend the parallel rail 2 line, and in the meantime place the Xi'an emission coil (`glow_disc`) 4~6 stage as is.
- **`rail_turret` (`weapon: "rail_cannon"`, `turret`):** Long 2~3 extension rail barrel with low wedged stealth housing + recoil sleeve. Thin cyan emission strip 1 line on the barrel side.
- **`vls_missile`** · Decks are `weapon: "missile"`, `mount: "fixed"` and `launcher: "vls"`. Attach the hatch grids low without the pedestal, raise the vertical breakaway distance by `launch_lift_m` and proceed to the front. The fighter pod is frontal firing.
- **`auto_gauss` (`weapon: "cannon"`, `fixed`):** Fighter Outrigger Ford a neat twin-row barrel embedded on the front.

#### TYPE 2 (`corsair`) — Heavy torpedo, heavy torpedo
- **`heavy_ballistic_turret` (`weapon: "cannon"`, `turret`):** Right-wing heavyweight boom and mounting in the abdomen. Thick recoil cylinder + large slotted muzzle brake + thick slant glove shield.
- **`rotary_autocannon` (`weapon: "rotary"`, `turret` Or `fixed`):** 6 extended dark titanium barrel bundle + perforation heat resistant cover + rear drum canister. In LOD2 to 3, 6 simplifies to a single cylinder (`SIDES['joined']`) to prevent triangular explosion.
- **`rocket_salvo_pod` (`weapon: "rocket"`, `fixed`):** An 2-layered angled open multi-extension rocket launcher (bullet silhouette inside the muzzle) on the side of the boom.
- **`heavy_torpedo`** `weapon: "missile"`, `mount: "fixed"` and `launcher: "torpedo"`. Fasten the projectile to a band and display warheads larger than missiles. Draw an 2.2 spaceship explosion once when hit. Even in the same Corsair spacecraft, regular missiles draw flashes and explosions once each.

#### TYPE 3 (`sovereign`) — prism beam·pulse·bit
- **`prism_lance_beam` (`weapon: "prism_beam"`, `fixed`):** A champagne gold reflective pin is wrapped around the sides along the center groove of the split player, and the turquoise emission clustered slit on the floor is extended.
- **`pulse_laser_turret` (`weapon: "laser"`, `turret`):** Smooth Pearlwhite curved housing + champagne gold base collar + twin emitter with turquoise integrated ring.
- **`rapid_pulse_pod` (`weapon: "laser"`, `fixed`):** High-soldier optical launcher in the cantilever pod internal slit.
- **`autonomous_bits` (`weapon: "drone_bay"`, `fixed`):** Carrier·battleship hull side buried injection slit (for 2-stage gameplay expansion).

---

## 3. Combat and visual effects in Godot (`godot/prototype/fx.gd`)

Currently, `fx.gd` minimizes the frame cost even in combat of 100, drawing all bullets, rays, missiles and explosions throughout the battlefield as **`Streaks` + `Glows` MultiMesh 2 (Drowcall 2)**. 3 vs. weapon systems are also implemented with **Extra Drewcall 0 pcs**.

| weapon socket (`extras.weapon`) | `fx.gd` Invocation Method | Visual Rendering Point |
|---|---|---|
| `railgun` (TYPE 1) | `bolt(..., speed=1800, len=38, w=0.36, col=#38E8FF)` | Ultra-fast Xi'an-White Long Trail + Launch Ball Ring Flash (`glow` kind) 0) |
| `rail_cannon` (TYPE 1) | `bolt(..., speed=900, len=16, w=0.28, col=#38E8FF)` | Sharp Xi'an High Speed Bullet |
| `missile` (TYPE 1) | `missile(..., col=#BAE6FD)` × 3 Foot Japanese Shooting | Curve-inductive trajectories flying side/up in the hull |
| `cannon` (TYPE 2) | `bolt(..., speed=460, len=9, w=0.45, col=#FF8C1A)` | Thick orange shell + enlarged fire blast when hit (`1.4x`) |
| `rotary` (TYPE 2) | `bolt(..., speed=520, len=5.5, w=0.26, col=#FFB84D)` | `0.14s` Ultra-fast Speakers Yellow Bullet Rain (Feeling the Bullet) |
| `rocket` (TYPE 2) | `bolt(..., speed=310, len=6.5, w=0.42, col=#FB923C)` × 6 foot scattering | Unleaded Rocket Japanese Shooting + Multiple Continual Explosions |
| `launcher=torpedo` (TYPE 2) | `missile` · Size 0.65 × Magnification | Amber Tandu Glow + Large Shockwave at Hit`2.2x`) |
| `prism_beam` (TYPE 3) | `beam(..., dur=0.55, w=0.65, col=#00F0D4)` | 0.55 Ultra-thin Turquoise-White continuous beam to cut space |
| `laser` (TYPE 3) | `beam(..., dur=0.10~0.14, w=0.18~0.22, col=#00F0D4)` | Light, sharp, turquoise, instant pulse beams |
