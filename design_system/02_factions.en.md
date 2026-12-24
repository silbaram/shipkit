# 02. Faction art direction · Vanguard, Corsair and Sovereign

[한국어](02_factions.md) · **English**

Each faction has its own **silhouettes, parts, colors, materials and markings**. This guide shows how to apply those choices to **all 10 ship classes**. Find the exact values in [tokens/palette.json](tokens/palette.json) and [tokens/silhouettes.json](tokens/silhouettes.json).

---

## Type 1 · Vanguard Stealth Navy (`vanguard` / `look: "regular"`)

> **"Frozen Elite Space Navy / Kalms Stealth Giant Gun"**

- Reference: [battleship BB -01 ](references/type1_vanguard_battleship.jpg) · [fighter 07](references/type1_vanguard_fighter.jpg)

### 1) Silhouette & Parts Grammar
- **Basic Symmetry:**Thorough**Left and Right Symmetry**. Knife stealth multilayer gloves with straight and acute slopes crossed.
- **Player (Bow):**A two-pronged**Fork Type Split Player (`hull_split_wedge`)** wraps a large central spinal railgun channel on either side. The fighter lands a rudder and a sensor between short twin-branch jockeys.
- **Bridge / Canopy:** **Low-slant glove bridge** (horizontal narrow window band) embedded in the hull back row. If the fighter is angled stealth canopy.
- **Fighter Support Group** · `arm_canted*` tilts forwards 17°, 20°, 23° next to the hull. From the top, you can see the background between the two supports, and the roots and ends must be connected. When you put a gun on the angled pod, you put two barrels and a cyan ring.
- **Abdominal (Ventral):** The battleship and cruiser balance the 3D up and down by placing thick gloved keel and lower pair of rail turrets under the spacecraft.
- **Engines at the stern** use **four angular ion thruster pods (`nacelle_louver`)** with rectangular cooling louvers and an icy cyan glow.

### 2) Surface · Color · Marking
- **Surface Density:** Box grid (`grid`) is completely forbidden. Clean, multi-layered armored plate (`plates`), machine compartment exposure `8%` or less.
- **Paint Ratio (60/25/10/ 5):**
  - Main Glove (60%): Slate Titanium `#465362` + Upper Slope Tactical Offwhite `#D2D8DF`
  - Lower part·Mechanical part (25%): Deep Charcoal `#222933` · Navy Gunmetal `#313944`
  - Point (10%): Instead of hitting the block **Thin straight crimson (`#C9383C`) or cobalt (`#2D7DD2`) tactical band**
  - emission(5%): Ice cyan(`#38E8FF`) railgun coil·engine glow + warm white window(`#FFF1D6`)
- **Markings:** Clean stencil fonts (`clean`), symmetrical fleet numbers (`BB-01`, `DD-42`, `07`), geometric star and seagull fleet statements.

---

## Type 2 · Iron Orbital Corsairs (`corsair` / `look: "outlaw"`)

> **"Pure Orbital Asymmetric Space Corsair Ignores Gravity"**

- Reference: [Hybrid Battleship OL -44 ](references/type2_corsair_battleship.jpg) · [Hybrid Fighter 44](references/type2_corsair_fighter.jpg)

### 1) Silhouette & Parts Grammar
- **Basic Symmetry:** **Asymmetric Orbital (left)** is a key identity. (The feeling of a spaceship modified from a space ship with no atmosphere)
  - **Right(`-Y`) — Medium size section:** Over the armament boom (`boom_ordnance`), the upper binocular turret, the lower rotary Gatling gun autocannon, and the multi-extended rocket and torpedo pod are inserted to emphasize the cool firepower.
  - **Left-hand side (`+Y`) — Orbital engineering section:**Expose**Metal Spherical Cryogenic Fuel Tank**, **Coppery Space Heat Sink**, and **Melt Amber Fusion Core** inside a steel truss bay (`bay_truss`) that has been partially removed from the outer glove.
- **Bridge / Canopy:**Excluding crude helicopter windows,**A low, dark spaceship, a visor-shaped canopy/mapped bridge.`canopy_visor`)** + red optical aiming pod.
- **Abdominal (Ventral):** Add a large twin-row abdominal follicle to the bottom of the athlete or the lower part of the main hull to hold the asymmetric weight even below.
- **Engine (Stern):** **Multi-circulation (round ring) Space fusion engine**, molten amber and orange engine glow.

### 2) Surface · Color · Marking
- **Surface Density:**Discard the crude eggboard cube lattice (`grid`) and create a density (`machinery 35%`) with functional machine details called**Structure Truss·Pipe·Old tank·Heat sink**.
- **Paint Ratio (60/20/12/8) — Ground Forces Olive Green Absolute Ban:**
  - Main Hull(60%): Aerosurface Dark Graphite `#373D47` · Dark Forge Iron `#23272E`
  - Exposure Space Equipment (20%): Brushed Titanium `#8A94A0` · Spherical Tank Silver `#B4BCC6` · **Copper Heat Sink `#B97C40`**
  - Point (12%): **Burnt Orange (`#E46024`) Slash Warpaint** + understated patch (`12%`, pastel-free) roughly diagonally on a player or glove
  - emission(8%): **Melt Amber(`#FF8C1A`) / Core Gold(`#FFB84D`)** reactor·engine glow + warm cabin window
- **Markings:** **White (Kill Tallies)**, claws and skeleton sentences, warning stripes, scraped and stripped stencils (`worn`), `OL-44`, etc., just below the hull number.`15%`).

---

## Type 3 · Sovereign Aether (`sovereign` / `look: "sovereign"`)

> **"Supercars, streamlined exterior, white and gold protagonists, high-tech Ace fleet"**

- Reference: [the SX -01 ](references/type3_sovereign_battleship.jpg) · [Ace Fighter 01](references/type3_sovereign_fighter.jpg)

### 1) Silhouette & Parts Grammar
- **Basic Symmetry:**Alyssa**Left and right symmetrical double layer structure**. The outer smooth ceramic white exterior coat is cracked, and the inner carbon obsidian and champagne gold inner frame is slightly exposed.
- **Player (Bow):**The battleship flows long with the**Turquoise Energy Acceleration Channel**in the center of the smooth split blade player. The fighter bears a precision autocannon inside the sharp**Twin Needle Split Rider(`hull_ace_twin_needle`)**.
- **Bridge / Canopy:**The**All-in-one Obsidian Panorama Visor bridge (`bridge_panoramic`)**, which melts into the hull curve without a step, is a dark gold tint landfill canopy.
- **Side & nacelle:**The battleship and cruiser**Ring plasma drive nacelle (`nacelle_halo`)**floated as cantilever on both sides of the hull.**Forward Cantilever Plasma Pods`nacelle_prism`)**.
- **Engine (Stern):** Geometry ring/shevron vector propeller with turquoise inside.

### 2) Surface · Color · Marking
- **Surface Density:**High-precision minimalism (`machinery 4%`, `grid` completely banned) instead of spare parts.**Wide surface/multibevel + deep sonic intake slit + emission line** It's a luxury.
- **Paint Ratio (65/20/10/ 5):**
  - External Cowl (65%): Satin **Ceramic Pearl White `#EDF1F6`** (Low Roughness `0.22~0.34`, Super Car Paint Feeling) + Silver Shade `#CFD6E0`
  - Internal frame/replication (20%): matte **Carbon Optics `#181D26`**
  - Metal trim (10%): **Champagne Gold `#D4AF63`** (high metallicity) precisely placed on turret rims, joints, and boundary lines `0.85`)
  - emission(5%): **Electric Turquoise `#00F0D4`** energy slit·ring engine glow + cold white precision window(`#E6F7FF`)
- **Markings** is a Perl white holl, with a Hull number as [Carbon Obsidian Ink](tokens/palette.json) (`ink_dark_hls`). Geometry ring and wing emblem and side gold wire keep champagne gold. Put a thin, dark edge on the text to distinguish it from a bright outer surface. Warning stripes are not used.
- **The Hull Number.** Check for prefixes and ends at the right and left sides of 12°. The corvette/destroyer/battleship first looks for the hull panel that is read from three directions and examines the outer nacelle. If there is no suitable side, the position and size are adjusted within the existing panel. See also [Generator Placement Rules](../docs/05_ship_features.en.md#markings).
- To reduce **Reflexes of marking**, Sovereign's lamp and marking common materials use roughness 0.85. Lamp emission strength and metal trim remain intact.
- **The wingtip propulsion of the destroyer** should leave a gap between the hull and nacelle at the front. Sovereign’s short supporter leans towards the player and puts the ring nacelle in front of him. Vanguard maintains a straight support pole and a lubber nacelle that stretches backwards. Even when the color fades at a distance, the relationship between the central nozzle and the front and back of both nozzles should be comparable.

---

## Faction variants for all ten ship classes

### Features to leave for each variant

In [Silhouette Token](tokens/silhouettes.json), in `required_part_prefixes`, for each action and ship class, write the first part name that must be left. `check` finds at least one part that fits each item. For example, the `nacelle_louver` in the Vanguard battleship is always attached, and the number and location of the turret may vary. `preferred_existing_hulls` is recommended. The actual draw target and frequency are determined in [Ship recipes](../shipkit/roles).

1. **Long Distance** Compare all three fractions of the same ship class with long side 48px, respectively. First, look at the outline and empty space. Make sure that the feature has not disappeared from the other direction after growing the difference in one direction.
2. **Mid-distance** · Check the margin between the angled louver of Vanguard, the gap between the left and right mass of Corsair, and the ring inside of Sovereign and the hull. Cargo ships are distinguished by the cargo cross-section and the fixed way.
3. **Near Field** · Hull number, sentence, and fraction band should not be hidden under the instrument. The number of Corsair fighters is placed on the jockey in front of the canopy. A spaceship with a sideful hangar places a hull number on the central top. Sovereign separates sentences from gold lines even if they are small. Other than the fighter, the cabin window must remain next to the visor or in the hull.\n\nManual editing of the base model is limited to the Vanguard fighter's slant arm and the central drill of all three actions miner. Putting the same seed side by side with the auto-selection result, the fighter makes sure that the arm’s end weapon is connected to the new arm, while the miner maintains the auxiliary arm, boom, and ore. In [Game Inspection](../docs/09_quality.en.md#variants-and-wear), we check the hull color and the marking material, and in renders, we read the hull number and the sentence directly.

### Criteria for distinguishing series and missions

In the same ship class·faction, the same line seed shares hull, rider, length and propulsion. The battleship distinguishes between the equipment on the deck and the gloves, while the civilian ship distinguishes between the load and the work equipment. Check [List of categories](../docs/04_roles.en.md#available-ship-families) and [Compare the same number](../plans/archive/13_family_and_detail.en.md) together.

| faction | the Battleship Rescue | anti-aircraft, missile and reconnaissance | Civilian loading and working. |
|---|---|---|---|
| Vanguard | Low bridge, louver engine and angled outer panel | Distributed turret, vertical hatch, two rows of flatbed receivers | Specification Rack and octagonal ford, covert orebox and cutting arm |
| Corsair | One side armament boom and exposed mechanical device | Rotary turret, protruding heavy torpedo, quadrant grid and both antennas | Spherical tank and exposure piping, auxiliary drill boom |
| Sovereign | Back panorama bridge, halo engine and sleek outer panel | Lasers, two rows of landfill launchers, and a gold-plated optical lens | Sealed Ford and Grinding Tank Bundles, Optical Cutting Arm |

[Aircraft·corvette·carrier](../plans/archive/14_silhouettes_and_families.en.md#14-3--fighters-and-corvettes) in the same series seed is compared to the top view and the sideless contours, and the carrier to the abdomen. You should see the difference between hull number and paint.

| faction | Fighter Interceptor → Blitz | Corvette Escort → Ultra-tall | Carrier Launches → Maintenance Type |
|---|---|---|---|
| Vanguard | Fixation of Tilt Arm Ends → Missile Rails and Sub-launchers | To maintain the buried bridge and to defend the abdomen → Flat Panel Sensor | Keep wide shoulders and side gloves and long passageways → 3 Khan Bay and Thick Keel |
| Corsair | the Gatling gun boom → Big Rocket Boom | Keep the rotary boom and additional turret → Grid Antenna | Open hanger next to asymmetric truss → Split bay with short walkways |
| Sovereign | Grinding Laser of the Advance Support End → Large pods and abdominal lasers down the supports | Panorama bridge and abdominal laser → Optical Sensors | Keep the stern narrowed and the 2 compartment hanger → 3 Khan Bay and Lower Keel |

The basic recipe for carrier, transport, and large cargo ships is to adjust the length, width, and height of the central part independently. Vanguard large cargo ships are equipped with standard vessels 6 and gloves, while Sovereign sees the gap between the 8 bundle and the halo engine. Corsair transporters compare the length of the frame with the height of the upper loading, and the slope and break of the Sovereign transporter ford. If you change the dimensions of each position, the tank should not float out of the ring or the pod should stop the nozzle and the puzzle.

### Variant range of base frigate and miner

- Frigate changes the ratio of a player to a stern. Vanguard·Sovereign, which has a wide stern of Vanguard engine support, arm adjusts the length of arm and the post-war position. Corsair maintains the asymmetry of the left ventricle and right armament boom.
- The miner changes the exposure length of the central drill and the height/thickness of the ore barrel. Vanguard's drill arm and Sovereign's optical cutting arm are left and right symmetrical. Corsair moves the right-hand side drill back and forth.
- The dimensions are placed in [Ship recipes](../docs/03_parts_and_recipes.en.md). When you only change missions in the same series, you keep a common hull.

### Vanguard frigate to replace.

The `escort` for comparison maintains a low bridge, a wide, single-seater stern, and a left and right propellant with a louver. In the same seed, the rider and the hull number are also fixed. The [Six Formats](../docs/04_roles.en.md#vanguard-frigates) distinguishes itself from the front deck and the side gloves.

| Format to compare | See you from a distance first. | Differences to check up close |
|---|---|---|
| Early life → Renovation Type → Medium Armament | Expanded with upper and lower armament and long side gloves in short turret columns | Turret 1 · 2 · 3, Gloves 0 · 1 · 3 |
| anti-aircraft, anti-missile, reconnaissance | Small turret lined decks, low and flat launchers, upstream horizontal antennas | Lower armor, firing tube cell array, two rows of receivers |

### Selective wear

`--wear`'s by-faction intensity is Corsair 1.0, Vanguard 0.60, and Sovereign 0.32. Corsair see copper heat discoloration and maintenance traces, Vanguard see fine gray color panels, and Sovereign see pale blue discoloration as standard. Prefers the readability of the hull number, letter, band and emission surface. Check [Processing Order](../docs/05_ship_features.en.md#wear---wear) and [Test Results](../plans/archive/12_generator_expansion.en.md) together.

### by ship class.

The carrier maintains Vanguard’s wide shoulders and stepways, Corsair’s high locomotive, Sovereign’s sloping stern and low leadage blocks. Between the pods of the transport ship, there is enough gap to show the spine from above. Larger cargo ships make sure that the cross-section and engine supports look different even when the number of cargo compartments is the same. In [Phase 11 Sample](../plans/archive/11_design_refinement.en.md), check together the pairs that are most similar to the medians in each direction.

| ship class | TYPE 1 · Vanguard (`vanguard`) | TYPE 2 · Corsair (`corsair`) | TYPE 3 · Sovereign (`sovereign`) |
|---|---|---|---|
| **fighter** (`fighter`) | Double-tailed jockey + front tilt double strut armament pod | Asymmetric right-handed rotary/rocket + left-handed copper heat dissipation·core + visor | Twin Needle Split Rider + Forward Cantilever Ford + Gold Canopy |
| **corvette** (`corvette`) | Angled Wedge Hull + Upper 2 Extension Railfoor + Side Small Ford | Hammerhead/Gunboat + Asymmetric Rotary Ford + Exposure Piping | Blade Type (`hull_blade`) Pearl White Hull + Landfill Visor + High Speed Laser |
| **frigate** (`frigate`) | Wide Stern + Louver Engine + Low VLS Cell | Spinal Hull + Left-Side Small Spherical Tank + Right-Side Turret | Narrow Blade Hull + Long Armed Plunging Ring Propelled Ford + Pulse Turret |
| **destroyer** (`destroyer`) | Blade-shaped elongated stealth hull + in-flight VLS missile + 2 extension rail | Asymmetrical Sheetbarrel Hull + External Heavy Torpedo 4 Extension + Rotary Bumper | A sleek appearance (`hull_knife`) + high-speed tracking laser turret |
| **cruiser** (`cruiser`) | Split wedge player (small spine rail) + side heat resistant nacelle 2 machine | Right side heavy duty boom + left side truss / heat resistant bay + abdominal middle turret | rhombus/window split exterior + side ring nacelle + prism beam |
| **battleship**(`battleship`) |**BB-01**Double Sided Large Spine Railgun + 4 Extension Angular Thruster |**OL-44**Right-side heavy machinery boom + left-side spherical tank/Copper heat dissipation/Amber Core |**SX-01** Supercar Split Prismatic Lance + Large Ring Plasma Nasal |
| **carrier** (`carrier`) | Wide airframe + side glove hangar | Asymmetric Silo + Exposure Truss | Shoulder with both ends narrowed + gold-plated 2 single hanger |
| **transport** (`transport`) | Stacked racks with grids for angled containers | Multi-color cargo module bonded to exposed steel frame | Sealed fords and metal joints with narrow back and forth |
| **miner** (`miner`) | Trimmed Titanium Drill Arm + Sealed Ore Hopper + Orange Beacon | Asymmetric giant drilling arm + exposure reactor·copper heat sink + heavy armor hopper | Precision Optical Mining Beam Arm (Drilling Replacement/Auxiliary) + Ceramic Sealed Storage Locker |
| **heavy freighter** (`freighter`) | Fixing hex container or tank 6 in the ring | Sphere Cryogenic Tank + Exposure Steel Structure Spine + Aging Room | Grinding pressure vessel fixed 8 dog to the ring + ring propeller with two sides |
