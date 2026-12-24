# 04 Ship classes

[한국어](04_roles.md) · **English**

Shipkit defines 10 classes (`shipkit/roles/*.json`), including 7 warships and 3 civilian ships. Generate as many ships per class as you need. Each belongs to one of [three factions](../design_system/README.en.md). **Vanguard Navy** (`regular`) uses slate stealth hulls, forked bows and railguns. **Corsair** (`outlaw`) uses asymmetric graphite pirate hulls with a starboard weapons boom and a port engine truss. **Sovereign** (`sovereign`) uses pearl white and gold, illuminated bow channels and ring engines. Each class cycles evenly through factions (`_01` Vanguard, `_02` Corsair, `_03` Sovereign and so on). Faction-specific hulls, bows and mounts are defined by the recipe `looks` and slot `looks` fields (see [03](03_parts_and_recipes.en.md)). The Corsair fighter follows the combined concept image (`design_system/references/type2_corsair_fighter.jpg`).

## Overview

| ship class | Size | engine nozzle | The Hull Type | Bow Type | Something That Must Be | The Vanguard Hull Number |
|---|---|---|---|---|---|---|
| fighter (fighter) | 5~8 m | 1~2 | 9 | 4 | Arm (Corsair: Boom and Heat Resistant Tub) | Two-digit numbers |
| corvette (corvette) | 9~12 m | 2~3 | 6 | 6 | bridge | K-123 |
| frigate (frigate) | 12~18 m | 2~3 | 8 | 5 | bridge | FF-123 |
| destroyer (destroyer) | 16~22 m | 2~3 | 4 | 4 | bridge | DD-123 |
| Cruiser (Cruiser) | 20~30 m | 3~4 | 8 | 6 | bridge | CR-123 |
| battleship (battleship) | 60~80 m | 3~4 | 8 | 4 | Command Block | BB-12 |
| carrier (carrier) | 28~40 m | 3~4 | 8 | 3 | Deck, Hangar, Command Block | CV-12 |
| Transport (Transport) | 18~28 m | 2~4 | 8 | 3 | Cargo | TX -1234 or TR -1234 |
| freighter (cargo ship) | 40~60 m | 4~6 | 4 | 3 | Cargo | HF -1234 or BX -1234 |
| miner (miner) | 20~32 m | 2~4 | 3 | 3 | Drill, Ore Tub | MN -1234 or OR -1234 |

hull and bow are the values of [`catalog.recipe_for()`](../shipkit/catalog.py), which apply the by-faction setting of the base model, and then subtract the duplicates from `hull` and `nose`. For weighting, you only need to do one part shared by two smaller parts and fraction. No rails or pods attached to `tip` are included in the number of bows.

The engine nozzle is at the end. Every pair of engine nacelle will have an 2 nozzle. The civilian set has the beacon orange (`"beacon": "amber"`) and the fighter has no room window (`"windows": false`, the cockpit glass).

In the table below, "place" is `at` of recipe, and it's a component that's attached to each fraction. The percentage is the probability that a part will be attached to it (if not 100%), and `×2` will appear as often. `—` is not the place where the fraction is used. The bull name is `hull_` and the bow name is `nose_`.

## Base model variation by seed

| ship class | Choose the equipment and then change. |
|---|---|
| fighter | With the front and back lengths, Vanguard changes arm lengths, forward angles, Corsair changes boom positions, and Sovereign changes arm lengths and slopes. |
| corvette·frigate | The support and engine intervals are different. The Corsair corvette does not have this dimension adjustment. |
| Destroyer and cruiser | Vanguard changes the front and back length, engine spacing, and Sovereign changes the stern and engine spacing. Sovereignization is changing. Corsair controls only the stern and engine spacing of the cruiser. |
| battleship | Vanguard and Sovereign differ in the ratio of the central section to the front and back positions of the engine nacelle. |
| carrier·Transporter·cargo ship·miner | Carriers have different dimensions: central section ratio, transport ship, cargo ship, cross section and loading part, and miner, drill, ore, and arm. |

You can see the difference between base models in [Assembly dimension rules](03_parts_and_recipes.en.md) and [Similar to Faction.](../plans/archive/29_fleet_review.en.md#before-and-after-by-ship-class).

## Available ship families

The name in the table is **Family ID**, which is written in blueprint. In CLI's `--variant`, we'll put the **Type** in the description below. For example, `--roles fighter --look corsair --variant strike` is the `shrike` type of strike. If you skip the ship class, you can skip the frigate and faction to select Vanguard.

| ship class | Vanguard | Corsair | Sovereign |
|---|---|---|---|
| fighter | `dart` | `shrike` | `needle` |
| corvette | `picket` | `hound` | `warden` |
| frigate | `escort` | `raider` | `watch` |
| destroyer | `sentinel` | `privateer` | `lancer` |
| cruiser | `spearhead` | `corsair_line` | `radiance` |
| battleship | `bastion` | `siegebreaker` | `crown` |
| carrier | `citadel` | `hive` | `aurora` |
| transport | `shuttle` | `runner` | `courier` |
| heavy freighter | `convoy` | `caravan` | `ark` |
| miner | `quarry` | `excavator` | `prospector` |

- The fighter attaches a light fixed gun to the interceptor (`interceptor`). Strike (`strike`) is distinguished by Vanguard's missile rail and abdominal launcher, Corsair's rocket boom, and Sovereign's thick laser pod and lower fixed gun.
- The corvette's bodyguard (`escort`) has an abdominal defense gun and the superstructure (`patrol`) has a by-faction sensor. Vanguard frigate is also called `escort`. The corvette is made of `--roles corvette --variant escort`.
- The carrier's launcher (`launch`) uses a long ejection passage and a wide hanger. The maintenance (`service`) reduces the passage and divides the hanger by three. Under the hood, you'll have two-stage keel.
- The frigate, destroyer, cruiser, and battleship add one weapon socket every time you go from the initial (`early`) to the retrofit (`refit`) to the medium (`heavy`). The destroyer adheres to the armored band ban rules. Battleships maintain a divisional rider or asymmetric armament boom according to the action.
- `aa` splits a small turret in several directions. The missile `missile` carries heavy torpedo on Vanguard and Sovereign, vertical launcher, and Corsair. Reconnaissance (`recon`) puts a faction sensor in front of the bridge.
- The transporter attaches the top loader to the load type (`haul`) and the cylindrical tank to the feeder type (`fuel`). Large cargo ships are distinguished by a octagonal pod for loading and a cylinder bundle or spherical tank for refueling. Corsair leaves an old tank in both formats.
- The miner compares the long 4 drill of the excavated type (`bore`) with the high orebox and short 2 drill and sensor of the exploratory type (`survey`). Corsair keeps the auxiliary drill boom, while Vanguard and Sovereign keep the cutting arm.

## Warships

### fighter (fighter, 5~8 m)

A small, sharp ship. There are no bridges and turrets. Vanguard and Sovereign have weapons or engine nacelle at the end of their arms, while Corsair has armament booms and heat-resistant kegs attached to one side instead of their arms.

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| R0 | `arm_canted`×2, `arm_canted_long`, `arm_canted_short` | — | `arm_cantilever`×2, `arm_cantilever_wide`, `arm_cantilever_short` |
| bay | — | `bay_fighter` × 2, `bay_fighter_open` (left-hand truss, moved from hull to base) | — |
| boom | — | `boom_fighter` × 2, `boom_fighter_gatling`, `boom_fighter_rockets` (right armament boom, from hull to F 0) | — |
| wingtip | `gun_cannon`×2, `missile_rail`, `nacelle` | — | `nacelle_prism`×2, `gun_laser` |
| F0 | `canopy` | `canopy_visor`×2, `canopy_visor_long` | `canopy` |
| tip | `prow_fighter`×2, `prow_fighter_long`, `prow_fighter_blunt` | `sight_red` (Red line) | `prow_needle`×2, `prow_needle_short` |
| hull | split_interceptor×2, `_long`, `_wide` | corsair_fighter×2, `_long`, `_heavy` | ace_twin_needle×2, `_long`, `_wide` |
| bow | mount | chisel_fighter×2, `nose_chisel_short`, `nose_chisel_long` | mount |

I cut it down and made it smooth.`style`). Vanguard is a nose. `prow_fighter` And the forward-turned arm, Sovereign, is a needle nose and a prism pod that stretches forward. Corsair follows the concept figure `references/type2_corsair_fighter.jpg` (`44`) of design_system. Wide, flat arrow-pushing hull (`hull_corsair_fighter`: boom F 0, we're on the base), scuttled nose (`nose_chisel_fighter`), two heavy-duty, horizontally large engines (`engines` `[2, 2]`), a right-handed boom (6 long-lasting Gatling gun with a muzzle-brake drum on the front of the armory forehead) and an `rotary` (upper) Deeply embedded honeycomb rocket pods (`rocket`, lower inside), greens next to the upper front corner, and long truss cages (X-shaped braces on the upper open side, silver spheres in front, and large bars in the middle) amber nocturne, copper board on the back, red light on a chunk of dirt higher than ours, jaws on the bottom of the jaws, a thick pipe casket (copper tube and sleeve, amber inlet in front of the cover), a low, long dark glass canopy with titanium rims, a bunt orange under the nose (`sight_red`), a white number on the top of the nose and a side of the nose. What's really important is `boom_`, `bay_`, `sight_`. `looks.outlaw.must`). Boom and we were heavy, so the decorations were reduced. `style`, `rough` ·`machinery` 0.1).

The aircraft does not take the concept picture, but makes it feel like it's going to look different from seed to seed (2026-12-20, owner: "You don't make it look exactly the same as the Xi'an, you live the feeling"). The original parts of the concept (×2) appear most often in each seat, and the variations are mixed once.

- Vanguard: The Long Hull `_long` It's a long, short whistle.) `_wide` Long-tailed nose `prow_fighter_long` I'm a big nose. `_blunt` Long, worn back arm.) `arm_canted_long` Or a short, thick arm.`_short`).
- Corsair: Long, low-hull (`hull_corsair_fighter_long`) or thick, short-hull (`_heavy`), short- or long-heeled nose, long canopy (`canopy_visor_long`), one boom-thick Gatling gun (`boom_fighter_gatling`) or above a large rocket pod (`boom_fighter_rockets`), and the engine compartment is lined up without a pipeline.`bay_fighter_open`).
- (Sovereign: The Long Holl) `_long` It's a big bull.) `_wide` The short nose.) `prow_needle_short` A long, wide arm. `arm_cantilever_wide` A short arm that holds the pod close to the hull.`_short`).

The exactity of the action (Corsair’s right-wing boom, left-wing us, steering, belt, and antique engine, Vanguard’s prong nose and broken arm, Sovereign’s needle nose and prism pod, color and marking) remains the same. For each action, the 12 is made up of one or two variants: the 2~3 is the same as the concept, and the other is the hull, nose, arm, boom, we, and canopy.

### corvette (corvette, 9~12 m)

It's a small battleship between a fighter and a frigate. It is a low and long bridge. The high bridge looked like a chimney and made it low.

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| R0 | `bridge_flush`<br>`arm_canted`, `arm_sponson` | `bridge_visor`<br>`arm_block`, `arm_sponson`, `arm_drop` 90% | `bridge_panoramic`<br>`arm_cantilever` 90% |
| F0 | `turret_rail_dual`×2, `vls_cells` | `turret_rotary`, `turret_dual`, `missile_pod`, `rocket_pod` | `laser_turret` |
| wingtip | `nacelle`×2, `gun_cannon`, `missile_rail` | `gun_cannon`×2, `missile_rail`, `nacelle`×2 | `nacelle_prism`×2, `gun_laser` |
| F1 | — | `chin_gun` 30% | — |
| R1 | — | `keel_dorsal` 25% | — |
| boom | — | `boom_rotary` | — |
| hull | cutter, stepped | hammerhead, gunboat, brick | blade, cutter |
| bow | wedge, chisel, prow | wedge, snub, blunt, prow, chisel | needle, wedge, chisel |

### frigate (frigate, 12~18 m)

It's a basic small warship. The length of the base model's front body and sterne is determined by each seed. Vanguard and Sovereign change the length of the arm and the slope before and after, while Corsair changes the gap between the right-wing armament boom. Like Vanguard's wide stern, if you're running an engine without an arm, change the base length.

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| R0 | `bridge_flush` | `bridge_visor` | `bridge_panoramic` |
| F0 | `turret_rail_dual`, `turret_rail` | `turret_dual`, `turret_rotary`, `missile_pod`, `rocket_pod` | `laser_turret` |
| base | `vls_cells` | — | — |
| boom | — | `boom_turret` | — |
| bay | — | `bay_small` | — |
| R1 | `arm_sponson` | — | `arm_sponson_swept`, `arm_sponson_long` |
| wingtip | `nacelle_louver` | — | `nacelle_halo` |
| stern | `nacelle_louver` (`hull_broadstern` Bay, next to the tail: that hull doesn't have R 1) | — | — |
| hull | broadstern, stepped, wide | spine, hook, ribbed | blade, knife |
| bow | blunt, needle, prow, wedge, chisel | blunt, needle, prow, wedge, chisel | needle, wedge, chisel |

#### Vanguard frigates

Choose `escort` as the `--variant`. On `hull_escort`'s R 0, on the lower bridge, on R 2, on the left and right, put the vertical launcher 6 cells in the center. The main engine 3 and the nozzle 8 of engine Nacelle are common.

| Type | Equipment and Location | Select by seed |
|---|---|---|
| Early life `early` | F 0 rail turret 1 | barrel 1 or 2 |
| Renovation Type `refit` | F 0 rail turret 2, F 1 | Length and height covered by armature |
| Medium Armament `heavy` | F 0 ·F 1 upper and F 0 lower rail turret, F 1 ·F 0 ·Central heavy armor | Glove Thickness |
| Archduchess `aa` | F 0 to 2, F 1 and R 2 at the bottom, each 1, total 4 | F 0 barrel 1 or 2 for each turret |
| Missile type `missile` | F 0 ·F 1 added vertical launcher, F 0 rail turret at the bottom | F 0 8 cell or 12 cell with full 23 cell or 27 cell |
| Recon `recon` | F 0 horizontal antenna and F 1 defense turret | Number of antenna widths and one line of receivers |

The launcher uses a single weapon socket. The reconnaissance antenna is an external part, and we haven't added any extra detection logic or combat AI.

### destroyer (destroyer, 16~22 m)

A sharp attack between frigates and cruisers. Run the engine nacelle directly on the `drive` or at the end of a short arm. The probability of leaving is Vanguard, Corsair 30% and Sovereign 20%.

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| bridge | `bridge_flush` | `bridge_visor`, `bridge_low` | `bridge_panoramic` |
| fore | `turret_rail_dual` | `turret_dual`×2, `turret_rotary` | `laser_turret` |
| second | `vls_cells` | `torpedo_tubes` | `laser_turret` 80% |
| aft | `turret_rail_dual` 85% | `turret_dual`, `turret_rotary` 85% | `laser_turret` 85% |
| belly | `turret_rail_belly` 30% | `turret_belly` 30% | — |
| drive | `nacelle_louver`×2, `arm_stub` 70% | `nacelle`×2, `arm_stub` 70% | `nacelle_halo`×2, `arm_stub` 80% |
| wingtip | `nacelle_louver` | `nacelle` | `nacelle_halo` |
| boom | — | `boom_torpedo` | — |
| hull | destroyer, knife, forecastle | rapier, destroyer | knife, rapier |
| bow | needle, wedge, chisel, prow | needle, wedge, chisel, prow | needle, wedge, chisel, prow |

Hull family: destroyer, rapier, forecastle, knife. The back of a thin hull looks like a mast and doesn't run. I don’t have a big engine nacelle on the front end.`accent_zones`).

### Cruiser (Cruiser, 20~30 m)

It is a medium-sized warship with turret and side arm·engine nacelle.

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| bridge | `bridge_flush` | `bridge_visor`, `bridge_ridge` | `bridge_panoramic` |
| fore | `turret_rail_dual`, `turret_rail` | `turret_main_twin`, `turret_dual` | `laser_turret` |
| second | `vls_cells` 55% | `turret_rotary`, `missile_pod`, `torpedo_tubes` 55% | — |
| belly | `turret_rail_belly` 40% | `turret_main_belly` 80% | `laser_turret_belly` 40% |
| aft | `turret_rail_dual` 80% | `turret_dual`×2, `turret_rotary` 80% | `laser_turret` 80% |
| flank | `belt_plate` 50% | `belt_plate` 50% | — |
| boom | — | `boom_ordnance` | — |
| bay | — | `bay_truss` | — |
| tip | `prow_rail` | — | `prow_lance`×2, `prow_lance_long`, `prow_lance_short` |
| drive | `arm_sponson` | — | `arm_sponson`×2, `arm_sponson_swept`, `arm_sponson_long` |
| wingtip | `nacelle_louver` | — | `nacelle_halo` |
| hull | split_wedge, split_arrow | twinblock, hook, citadel | sovereign_blade×2, `_long`, `_broad` |
| bow | mount | prow, wedge, stepped, needle, chisel | mount |

Vanguard and Sovereign cruisers have rail and light home bows on their hulls (split_wedge, split_arrow, sovereign_blade), such as battleships. Sovereign is the same as Hull. 2026-12-20 I've written down the concept parts twice, like a fighter, and added a variant: a long hull. `hull_sovereign_blade_long` There was a large, hull.) `_broad` long, light home bow() `prow_lance_long` and a short one). `_short` The back of the arm.) `arm_sponson_swept` and long arms.)`_long`). Arm end engine nacelle recipe `set` determines this size.

### battleship (battleship, 60~80 m)

It's the largest ship in the fleet (I grew it from 2026-12-19 to 30~45 m; I changed only the `size` of the recipe, and the shape and weapon remained the same). Rather than look like a battleship in the ocean, we built a low command block, a keel under a ship, a gun under a ship, and a side glove band instead of a turret with a high tower, sail, and layer. Hull is a wedge (arrow), a vertebrate (hammer, drive), and a broad, low head (anvil).

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| bridge | `command_flush` | `command_visor`×2, `command_ridge` | `command_panoramic` |
| keel | `ventral_keel` 80% | `ventral_keel` 80% | `ventral_keel` 80% |
| main | `turret_rail`, `turret_rail_dual`<br>`turret_rail_belly` 70% | `turret_main`, `turret_main_twin`×2<br>`turret_main_belly` 70% | `laser_turret`<br>`laser_turret_belly` 50% |
| second | `turret_rail_dual`, `vls_cells` | `turret_main_twin`, `turret_dual`, `turret_rotary`<br>`turret_belly` 50% | `laser_turret` |
| third | `turret_rail_dual`, `vls_cells`, `turret_rail` 85% | `turret_main_twin`, `turret_rotary`, `turret_dual` 85% | `laser_turret` 85% |
| flank | `belt_plate`, `belt_heavy` 85% | `belt_plate`, `belt_heavy` 85% | `belt_plate` 40% |
| tip | `prow_rail` | — | `prow_lance`×2, `prow_lance_long`, `prow_lance_short` |
| drive | `nacelle_louver` | — | `nacelle_halo`×2, `nacelle_halo_out`, `nacelle_halo_aft` |
| boom | — | `boom_ordnance` | — |
| bay | — | `bay_truss` | — |
| hull | split_wedge, split_arrow | hammer, drive, anvil | sovereign_blade×2, `_long`, `_broad` |
| bow | mount | prow, stepped, blunt | mount |

In short sections, the turret is larger, and there is often only one door instead of two (see "Fewer Weapons than Asked" in the test). not a failure). The decorations use armatures instead of box grids and antennas.

Sovereign battleships, like cruisers, mix hull(`_long`, `_broad`) and light groove bow(`_long`, `_short`) variants, while old objects engine nacelle mix far-flung (`nacelle_halo_out`: long props) and backward bites (`nacelle_halo_aft`). `set`). The long hull was initially tapered (width 1.15) and the engine nacelle crossed the hull cross-sectional 0.7 spacecraft and was frequently redrawn from the balance check, leaving the width the same as the original hull and only increasing in length.

### carrier (carrier, 28~40 m)

Invisibly like a carrier in the ocean, instead of a deck that covers the side-by-side bridge and the entire spaceship, we made the runway and the hangar blocks in the front section, the side hangars, the low command blocks in the middle.

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| deck | `deck_flight`, `deck_wide` | `deck_flight`, `deck_wide` | `deck_flight`, `deck_wide` |
| bays | `hangar_bays`, `hangar_bays3` | `hangar_bays`, `hangar_bays3` | `hangar_split` (2-stage hanger with gilt) |
| command | `command_flush` | `command_visor`, `command_ridge` | `command_panoramic` |
| keel | `ventral_keel` 50% | `ventral_keel` 50% | `ventral_keel` 50% |
| aft | `turret_rail_dual` 80% | `turret_rotary` 80% | `laser_turret` 80% |
| guns | `turret_rail_belly` 50% | `turret_rotary_belly` 50% | `laser_turret_belly` 50% |
| bay | — | `bay_truss` | — |
| hull | carrier_wedge, carrier_stepped, carrier_bastion | carrier_twin, carrier_long, carrier_rig | carrier_arc, carrier_saber |
| bow | blunt, prow, stepped | blunt, prow, stepped | blunt, prow, stepped |

## Civilian ships

### Transport (Transport, 18~28 m)

It's a medium-sized civilian ship with container racks and tanks.

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| crew | `bridge_cab` | `bridge_cab` | `bridge_cab_trim` |
| hold | `cargo_rack`×2, `cargo_rack_tall`<br>`cargo_deck` 60% | `cargo_rack`×2, `cargo_rack_tall`, `cargo_tanks`<br>`cargo_deck` 60% | `cargo_cowl` |
| aft | `turret_rail_dual` 50% | `turret_rotary` 70% | `laser_turret` 50% |
| bay | — | `bay_small` (R2) | — |
| hull | freighter, hauler, van | barge, pusher, tug | transport_skiff, transport_arc |
| bow | blunt, snub, stepped | blunt, snub, stepped | blunt, snub, stepped |

Paint each container separately (three colors per spaceship).

### freighter (cargo ship, 40~60 m)

It's the largest civilian. It's a cockpit block, a fine vertebrae, with an 2~4 cargo module and a large engine unit. The cargo is a vertebral ring, a round container ring, and a spherical tank (the stack of boxes looks like a "ship carrying a wooden box" and we changed it).

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| crew | `bridge_cab` | `bridge_cab` | `bridge_cab_trim` |
| hold | `cargo_pod_ring`×2, `cargo_tank_ring` | `cargo_sphere`×2, `cargo_sphere_pair` | `cargo_spindle`, `cargo_tank_ring8` |
| drive | `nacelle_louver` 60%<br>`turret_rail_dual` 50%<br>`belt_heavy`, `belt_plate` 70% | `bay_reactor`<br>`turret_rotary` 50%<br>`belt_heavy`, `belt_plate` 70% | `nacelle_halo`<br>`laser_turret` 50% |
| hull | bulk, bulk_long, bulk4 | bulk, bulk_long, bulk4 | bulk_stream, bulk4, bulk_long |
| bow | blunt, snub, stepped | blunt, snub, stepped | blunt, snub, stepped |

Even if you share a hull, Vanguard is divided into six-tie containers, Corsair is divided into an exposed spherical tank, and Sovereign is divided into eight-tie containers and two-side propellers. Depending on the seed, the number and length of the cargo, the rider and the defense armament change.

### miner (miner, 20~32 m)

Bow drills, ore barrels, mining arms (Corsair's drill boom). Each action has a different method of mining (the doctrine of design_system/02): Vanguard is a hatched ore-passing arm end drill (a fixed industrial line), Corsair is an open deep ore-passing right-wing drill boom (a rough line), and Sovereign is a sealed storage and arm-end optical miner (a light lens, no drill teeth).

The base model has different exposure lengths even if you use the same drill. The ore can unify the height and back-and-forth spacing within a spaceship, changing the length and slope of the cutting arm, and the front and rear positions of the Corsair boom.

| Places | Vanguard `regular` | Corsair `outlaw` | Sovereign `sovereign` |
|---|---|---|---|
| tip | `drill_head`×2, `drill_long` | `drill_head`×2, `drill_long` | `drill_head`×2, `drill_long` |
| hold | `ore_hopper_sealed` | `ore_hopper_deep` | `ore_store_sealed` |
| crew | `bridge_cab` | `bridge_cab` | `bridge_cab_trim` |
| drive | `nacelle_louver` 35%<br>`belt_heavy`, `belt_plate` 40% | `nacelle_heavy` 35%<br>`belt_heavy`, `belt_plate` 40% | `nacelle_halo` 50% |
| guard | `turret_rail_dual` 35% | `turret_rotary`, `turret_dual` 35% | `laser_turret` 30% |
| head | `mining_arm` | `boom_drill` (Right boom, drill at the end) | `mining_arm` |
| cutter | `cutter_head` | — | `cutter_beam` |
| bay | — | `bay_reactor` | — |
| hull | miner, rig | dredge, miner | miner, rig |
| bow | mount, snub, blunt | mount, snub, blunt | mount, snub, blunt |

Hull series: miner, dredge (high back tower, straight forward block), rig (wide head on short stem). Bow runs the drill on a flat surface and uses `nose_mount`. The color is a faction palette (the old mustard, rusty brown ship class color is gone).

## Design principles

It’s a ship class and a good idea. I also like the new ship class.

- **I don't use airplane wings and tail blades.** A thin triangular wing doesn't fit into a spaceship. On the side is a thick arm (`arm_*`, thickness 0.75~0.95, almost no wetness).
- **It doesn’t look like a ship in the ocean.** Avoid high towers, masts, layered turrets, side-by-side bridges, and decks that cover the entire ship. The antenna looks like a mast.
- **Don't be too ambivalent.** The action palette is colored and the highlight is a line of markings (red, cobalt, orange, gold). The color of the cargo was also chosen calmly according to the faction.
- **Follow the rules of action.** Vanguard is a rail and missile, Corsair is a gun, rocket and torpedo, and Sovereign is a laser and a prism beam (design_system/03_weapons.md). Like Corsair’s boom and engine room, faction unique parts are left on that fraction slot.
- **The same ship class in many different ways.** Each ship class has a number of hulls, so that the shape you see above is not confused with the other ship classes.
