# Phase 14 · Silhouette variation by seed and new ship families

[한국어](14_silhouettes_and_families.md) · **English**

2026-12-20 Plan · Implemented 2026-12-21 and completed PC verification · [Development plan](../development_plan.en.md) · [Validate the remaining threads](../development_plan.en.md#device-tests) · [13-6 Test Results](13_family_and_detail.en.md#13-6--automated-generation-quality-checks) · [Factory Tour](../samples/phase13_sample.json)

**The goal is to change the seed in the same ship class of the same faction so that the difference between hull and equipment placement is visible.** If you change the mission variant to the same series seed, the common hull must be maintained, and the configuration of the equipment representing the mission must be different.

**base model 300 The actual shape of the ships. 0 Pair, Review Candidate 55 Sleek 51 Reduced by two.** In the 90, the 7 pair became the 2 pair. The [10 Ship Class](../../docs/04_roles.en.md#available-ship-families) series includes fighter aircraft, corvettes and carriers. Check [Integrated Results](#14-6--integration-tests-and-records) for the scope of the scan and any remaining issues.

## Work Order

| Workflow | Task | What you can verify when you're done |
|---|---|---|
| 14-1 | Get a comparison sample of basic 10 ship classes | List of pre-change 300 distributions and reproducible candidates |
| 14-2 | Improved the loading structure of large cargo and transport ships | Different cargo compartments, sterns and supports in the same action/equipment |
| 14-3 | Aircraft and aircraft by action mission variant | Compact 6 series, 12 type combination |
| 14-4 | Carrier's Deck and Mission Variant | Carrier 3 series, 6 type combination. Total 10 ship class 30 series |
| 14-5 | Thorret Deep inspection around the rotation limit | Reproduction and determination of interference between existing sample angles |
| 14-6 | Integrated Inspection and Godot Verification | Silhouette change, reproducibility, aiming, material and remaining problems |

The local comparison diagram is `out/phase14/index.html`. You can switch between new mission variant, before and after the cargo compartment, by ship class top pairs, and inspection records. 48 pixel top view, side, four-wire render 116, mounting position and setting, blueprint and GLB are stored together. `out/` is a local product, and by comparison JSON is managed with this document.

## 14-1 · Capture baseline samples

- [x] Recreate [Original 90 ships](../samples/phase13_sample.json) with the same file number. Check if the existing 7 pair, new 0 pair, and unlock 0 pair are reproduced on carrier, transport, and large cargo ships. If the difference is different, set it up from the final seed.
- [x] The remaining 7 ship classes are stored as separate 210 classes. If you combine the two groups, by ship class 30 ships, by action is 10 ships per ship class. The same ship class compares the total 4,350 pairs.
- [x] In both groups, the median, P95, maximum, candidate and actual duplicate of the top view and sides are recorded as by action. It also separates the different fractions. Archive candidate 7 pairs and by ship class top pairs of 48 pixel contours, four-wire renders, and mounting lists.
- [x] Review an additional 210 `snapshot.json` and keep it as `plans/samples/phase14_other_before.json`. Record the date of measurement, the generator version, and the Blender version. Existing reference files and GLB are not overwritten.

**Purpose** is 2026-12-21 Blender 5.3.1. The pre-change work tree was on top of `5267994` and included an 13-6 implementation. I copied the `shipkit.py`, `shipkit/` source and parts, `silhouettes.json` separately. SHA -256, which combines relative path and file contents by path, is `dcac27e90ec87931f15581ca7d243b8527883740a75125c330b39ace26df5b36`. Except for the cache file.

| Sample | Before Change | After the change | Maintenance · Release · New |
|---|---|---|---|
| Carrier·Transporter·Large cargo ship 90 ships, 1,305 pair | [7 Pair](../samples/phase13_sample.json) | [2 Pair](../samples/phase14_sample.json) | 1 · 6 · 1 |
| Remaining 7 ship class 210 ships, 3,045 pair | [48 Pair](../samples/phase14_other_before.json) | [49 Pair](../samples/phase14_other.json) | 48 · 0 · 1 |

When 90 ships was regenerated, it was still 7, unlocked, and a new 0 pair compared to 13-6. The base file `stats` is the number of pairs, the top view median·P95 ·Max, the lateral median·P95 ·Max. For each ship class, we counted by fraction 45 pairs, the same fraction total 135 pairs, and the other fraction total 300 pairs separately.

Before the change, the pairs with the highest minimum overlap across both views were fighters 05·11, corvettes 04·19, frigates 07·28, destroyers 05·23, cruisers 08·26, transports 05·14, miners 01·25, carriers 03·09, battleships 09·27 and heavy freighters 19·28.

`rad@R0.side.1 +Y` junction was broken in Corsair miner 08 · 14 · 23 · 26 of additional samples. We connected all four ships with a supply and recovery rail on the [Nuclear Reactor Parts](../../shipkit/parts/bay_reactor.json). With this change, the lateral overlap rate of miner 17 and 20 became 90.047%, remaining a new candidate. These two have different turret and glove configurations.

This is **Commands performed in the pre-change version**. When rescanning with the current code, output it to a separate folder, as shown in 14-6 below.

```powershell
$root = 'out/phase14/before'
$other = 'fighter,corvette,frigate,destroyer,cruiser,battleship,miner'
python shipkit.py build --profile game --roles carrier,transport,freighter --per-role 30 --out "$root/shapes"
python shipkit.py quality "$root/shapes/game" --baseline plans/samples/phase13_sample.json --out "$root/review_shapes"
python shipkit.py build --profile game --roles $other --per-role 30 --out "$root/other"
python shipkit.py quality "$root/other/game" --out "$root/review_other"
```

## 14-2 · Vary cargo holds and sterns

[13-6, 7 Pairs](../samples/phase13_sample.json) is a base model. The following dimensions were adjusted based on the commonality identified in the mounting specifications at the time. The number of the table is for re-examination only and does not enter into the creation rule.

| faction·ship class | Number to compare | Common | Adjusted Parts |
|---|---|---|---|
| Sovereign Heavy Cargo Ship | 12·21, 12·30, 21·30 | Front and back `cargo_spindle` with long hull and halo engine, equipment matching 100% | Maintains a fine vessel 8, adjusts the length of the front and back bundles, the length of the central spine exposed, and the spacing of the engine supports |
| Vanguard Large Cargo Ship | 19·28 | Two bundles of tank collars in the same long hull, only at 19 time defense turret | Maintains 6 containers and adjusts the block and stern armored step-by-step of the bundle |
| Corsair Transporter | 05·14 | Repeat the tank and top stack on three sections of `hull_pusher` | Maintains engine room and adjusts upper loading height and exposure frame length |
| Sovereign Transporter | 06·27, 12·27 | Repeat for three closed pods on the `hull_transport_arc` | Maintains hermetic shell and adjusts the gap between the ford's front and back length, end tilt, and ford |

- [x] It starts with the basic recipe of [freighter](../../shipkit/roles/freighter.json) and [transport](../../shipkit/roles/transport.json). Each structure uses a separate random number flow to ensure that the cargo can adjustment does not change the order of armor or paint selection.
- [x] 48 pixel top view · Make sure to see changes on the side. In the proximity screen, check the contact of the ring and tank, the junction of the rack and pod, the clearance in front of the nozzle and the gun.
- [x] **Improvement Goals** has fewer candidates than the current 7 pair in the same 90 configuration, and the two private ship classes of the same action top view and side P95 do not deteriorate respectively. Record new, maintained, released pairs and retryed seeded spacecraft together. If the numbers are confusing, look at the post-war images and leave a reason to adopt.
- [x] Compare the existing load type and emergency type with the same series seed. When only the loading structure needs to be changed, the rider/main propulsion part will be changed or modified when the equipment is missing.

**Purpose** is the base of each ship class 135 pair of the same fraction. The unit is %.

| ship class | View the top P95 → After | Side P95 → After |
|---|---|---|
| heavy freighter | 89.972 → 88.725 | 89.796 → 86.830 |
| transport | 91.433 → 90.685 | 89.035 → 88.960 |

- Only the heavy freighter pair 12·30 remained. Pairs 12·21, 21·30 and 19·28 and transport pairs 05·14, 06·27 and 12·27 dropped out. Transport pair 03·06 joined the list. The two remaining pairs each have 100% matching equipment.
- By action, the top view P95 of Vanguard's large cargo ship increased to 0.600% p and the side of Corsair's large cargo and transport ships increased to 0.018% p and 0.386% p respectively. On the large cargo ship 19 and 28, the difference between the two tank bundles and the length of the central vertebrae was shown, and the transporter 05 and 14 differed in height of the upper loading and lateral vessel. The four indicators of both ship classes and the bonding test were considered together.
- The base model’s [cargo dimensions](../../docs/03_parts_and_recipes.en.md#base-model-cargo-dimensions-hold_ranges) are chosen after equipment selection. Balance retries changed heavy freighter 03 from `2r1 → 2r2` and transports 05, 17 and 29 from `4r2 → 4r1`, `16r1 → 16` and `28r2 → 28` respectively. The other 296 ships kept their final seeds, weapon types and order, and hull numbers.

## 14-3 · Fighters and corvettes

All three actions by ship class have been added. The same ship class·faction·sequence seed shares the rider, the hull ratio, the propulsion unit and the hull number. Apply [Existing Inspections](../../shipkit/checks.py) to keep a common arm and nacelle when changing the format.

| ship class | First Format | Second type | Features to maintain |
|---|---|---|---|
| [fighter](../../shipkit/roles/fighter.json) | Interceptive type `interceptor` · Light fixing gun and narrow bottom | Strike type `strike` · Thick armament pod and undercarriage mount | Vanguard, Split Rider and Tilt Arm, Corsair, Right-Side Boom and Left-Side Engine Room, Sovereign, Advance Support and Needle Type Rider |
| [corvette](../../shipkit/roles/corvette.json) | Escort `escort` · Proximity Defense Armament | Ultra-tall `patrol` · Around bridge with low detection equipment and wide field of view | Vanguard landfill bridge and side arm, Corsair visor and rotary boom, Soovereign panorama bridge and laser |

- [x] By faction, a seed is first created and then expanded to three. Check two ship classes × all three fractions × two formats × three seed, total 36 pieces.
- [x] There are no bridge turret windows on the aircraft. Corvette checks bridge and essential armament, junction of sensor base, muzzle field of view.
- [x] Compare the two forms of the same seed in color. The difference between the type of equipment and the mounting position should be checked in one of the actual shape and top view and side. Rework if only the color or Hull number has changed.

## 14-4 · Mission-specific carrier decks and hangars

- [x] [carrier](../../shipkit/roles/carrier.json) was added with a detachable (`launch`) and a maintenance (`service`). The retractable type is divided into an open hanger, a long-running outlet, and a maintenance type into a sectional maintenance bay and a thick undercarriage. Aircraft operations or repair AI are not included in this range.
- [x] Vanguard's wide shoulders and side gloves, Corsair's asymmetrical truss, Soovereign's narrowing stern and keep split hangers. Check the view of the deck, storage, and command blocks together with the upper and lower defense guns.
- [x] All three actions × two formats × three seed, Review top view, side view, and abdomen in a total of 18. Based on the comparison of the top view maximum overlap rate 85.0% between the pairs of 0 candidates and the fraction of the base carrier 30. While the two types share the same hull, make sure they are distinct from the deck and abdomen.

14-3~4 supports **30 series, 108 combinations per seed** by adding a combination of 9 series and 18 formats. [List of ship classes](../../docs/04_roles.en.md#available-ship-families) and [by Faction Design](../../design_system/02_factions.en.md).

| Lateral Overlap Rate Between Types of 3 Seeds | Vanguard | Corsair | Sovereign |
|---|---|---|---|
| Interceptor / Strike | 62.7~69.6% | 82.2~86.1% | 80.5~98.8% |
| | 67.0~71.1% | 56.8~64.0% | 57.5~61.6% |
| | 56.6~60.8% | 65.0~74.8% | 58.2~62.4% |

Both 54 and mission variant 27 pairs differed in mounting specifications and projection configuration. Sovereign fighter battalion raised a pod and mounted a lower laser. Seed 0 should be side-by-side 98.8% overlapping the top view and the abdomen together. Other seed-to-seed candidates also have Vanguard 4 pair, Corsair 2 pair, and Sovereign 8 pair remaining. This figure is separate from the base model 300 ships tally. Primary Carrier 30 ships 's 0 The top view between pairs and fractions. 84.957% Same.

## 14-5 · Check interference near rotation limits

- [x] Maintain 5° and 15° spacings on the left and right side of [Existing Inspections](../../shipkit/motion.py), and additionally inspect the intermediate angle only near the range and rotational limit where the barrel is approaching. First, the separate scan records the run time and additional contacts found.
- [x] Former Corsair archived locally `frigate_02` − 45° ·− 145° After contact and correction 45° ·− 125° Compare the deviations. To run without the previous GLB, place an example on the [Regression Test](../../tests/test_quality.py) that only touches between the contact and non-contact samples.
- [x] Abdomen Turret, two barrels that return to both sides, contains a rotation limit that crosses the 180° boundary. Leaves two failed sockets, an angle, and a reproducible command. Adjust the rotation limit only if the actual contact is confirmed and re-test the existing minimum fire arc and Godot aiming.
- [x] Detect all existing interference cases and ensure no interference from the modified sample to be confirmed by further inspection. Specify the inspection intervals and limits in the results. The angle sample alone does not determine the safety of the entire continuous rotation.

**Purpose** Existing 13-6 Before Correction 210 ships's Turret 406 Both ways in pairs conventional interference 38 Pair detected. 14-1 300 and 13-6 390 Turret 1,368 pairs combined with the 90 series after modification 0 in 5.762 seconds. Precision Inspection 15.176 Seconds 7 Gunn. This is an 1 measurement that has been read and inspected by the local exported GLB.

Corsair `frigate_02` `socket_rotary_0` `socket_rotary_1` Sang-ha 0° Previous Links 45° ·− 145° the Crossing Triangle 20 pair, after 13-6 modification − 45° ·− 125° the Day of Judgment 0 A pair. Below is an additional barrel contact. The angle is left/up and down order, and the unit is degree.

| Sample | First socket and angle | Second Socket and Angle | Modified socket number and final rotation range |
|---|---|---|---|
| Sovereign frigate 06 | `socket_laser_0` −32.5/0 | `socket_laser_1` −150/22.5 | 1, −140~140 |
| Sovereign frigate 15 | `socket_laser_0` −37.5/0 | `socket_laser_1` −140/22.5 | 1, −130~130 |
| Sovereign frigate 27 | `socket_laser_0` −37.5/0 | `socket_laser_1` −140/15 | 1, −130~130 |
| Sovereign destroyer 12 | `socket_laser_1` −35/0 | `socket_laser_2` −130/7.5 | 2, −120~120 |
| Sovereign destroyer 21 | `socket_laser_0` 17.5/0 | `socket_laser_1` 160/0 | 1, −155~150 |
| Vanguard Battleship Medium Armament 03 | `socket_rail_cannon_1` −130/15 | `socket_rail_cannon_3` −42.5/7.5 | 1, −120~125 |
| The Sovereign Battleship Medium Armament 03 | `socket_laser_0` −30/0 | `socket_laser_3` −145/7.5 | 3, −135~135 |

If the two turrets can be reached, the position is further examined with a maximum of 2.5° left and a maximum of 7.5° up and down. Contains limits and mid-angles, and does not limit overlapping boundary boxes without triangular crossings. The inspection of the hull and single turret keeps 5° · 15°. There is no guarantee of the entire sequence. After modification, the interference detected in the 1,064 pairs of the primary 300 and the 315 pairs of the family 108 is 0.

If the previous GLB is local, you can use the command below to reproduce the failure before revision. The current part and other older GLBs identify the `collision` item separately from the joint and shape determination.

```powershell
python shipkit.py quality out/phase14/before/other/game --also out/phase13/audit/vanguard/game out/phase13/audit/sovereign/game --out out/phase14/repro_contacts
```

## 14-6 · Integration tests and records

| Destination | Verification Content |
|---|---|
| base model | `check --per-role 30` to 300 ships test. Rebuild two groups of 14-1 to `out/phase14/after` and run `quality` on each previous basis |
| mission variant | 10 ship class specified by fraction `--variant all --per-role 2 --wear` check. The target is 216. Keep the format order and file number of the existing 7 ship class |
| Output and reproducibility | Build and bring back one base 30 and one seed 108 as `game` and `hi`. action·New by ship class More than one 1 representative contrasts with `--rebuild` in two profiles |
| Godot | Get a basic and ancillary 138 for your new project and check the material, hull number, turret limit, aiming in the fire arc and return to the still position. |
| Notes | `python -m unittest discover -s tests` Run. This document and [Progress log](11_14_plan.en.md#progress-log) reflect the remaining issues with the number of checks, the number of failures, the change of candidates, the post-war image, and execution commands. |

- [x] The geometry of [Factory Tour](../../docs/09_quality.en.md#generation-quality-report) must be redundant, missing required features, failure to join, detected interference, and the reproducibility difference of 0. Other formats of the same series fall out of the similarity distribution, thus performing a separate format-specific comparison of 14-3~4.
- [x] [by faction Essential Parts and Triangle Budget](../../design_system/tokens/silhouettes.json)Keep the [Mobile Site](../../docs/06_output_format.en.md). Existing configuration 90% · Equipment 70% does not change the standard or automatically re-unplug similar spacecraft.
- [] The [Mobile 100 and GLES3 markings](12_generator_expansion.en.md#device-tests) is equipped. Without the device, it leaves unmetered status and required conditions. PC Results and stars count.

### Integrated Inspection Results

| Item | 2026-12-21 Result |
|---|---|
| base model | 300/300 Pass. Balanced test retry 96 times, allowable specific type 2 ships, less than the requested amount of weaponry spaceship 24 ships, and less than the triangular target lower 40 ships. Budget Overrun 0 ships |
| wear mission variant | by action 72 through 216/216. Equipment missing 0 ships. Keep the format order and file number of the existing 7 ship class |
| Export and Reimport | A total of 276 scans with two profiles of the basic 30 and the family 108. Image duplication·Adhesive·Required features·turret interference failure 0 cases |
| Reproducibility | Build two repeating profiles for each base model 30. GLB ·blueprint·Texture 69 matches per profile in bytes. The series matches the 18/18 by faction `fighter_02,corvette_02,carrier_02` by reproducing it separately from both profiles. The list excludes `seconds`. |
| Profile-to-profile differences | 138's length, sock, and rotation limit are the same. The Turret 20 of the 19 was different from the `arc` · `free_deg` in the muzzle light test after chamfering. Both profiles have passed the minimum 90° condition. Use the specifications of the profile for each model. |
| Godot 4.7.2 PC Headless | In the new project, check the material·marking of the game 138 and the turret 297. Rotate limit 67, aiming within the fire arc 2,154, stop position return check error 0. |
| Regression checking | Passed unit test 14. Includes flat junction, mounting dimension priority, transmission variant and difference between seeds, top and back mid-angle contact and non-contact, 180° boundary |
| Validation Remaining | Mobile 100 and GLES3 markings are not available. PC Except for the results. The next molding review priority is the basic frigate 19 pair, the miner 10 pair, and the Sovereign fighter side. |

### Redo

The command below uses a new output path to preserve the sample before and after the locale. After the generator change, you can compare based on `phase14_sample.json` and `phase14_other.json`. 14-1 To reproduce contrast changes, use the previous criteria below.

```powershell
$root = 'out/phase14_repeat'
$roles = 'fighter,corvette,frigate,destroyer,cruiser,transport,miner,carrier,battleship,freighter'
$other = 'fighter,corvette,frigate,destroyer,cruiser,battleship,miner'
python -m unittest discover -s tests
python shipkit.py build --per-role 3 --out "$root/base"
python shipkit.py quality "$root/base/game" --also "$root/base/hi" --rebuild all --out "$root/review_base"
python shipkit.py check --per-role 30 --contacts "$root/contacts.csv"
python shipkit.py build --profile game --roles carrier,transport,freighter --per-role 30 --out "$root/shapes"
python shipkit.py build --profile game --roles $other --per-role 30 --out "$root/other"
python shipkit.py quality "$root/shapes/game" --baseline plans/samples/phase13_sample.json --out "$root/review_shapes"
python shipkit.py quality "$root/other/game" --baseline plans/samples/phase14_other_before.json --out "$root/review_other"
python shipkit.py bench --pack "$root/base/game" --out "$root/bench"
foreach ($look in 'vanguard','corsair','sovereign') {
    python shipkit.py check --roles $roles --look $look --variant all --per-role 2 --wear
    python shipkit.py build --profile game --roles fighter,corvette,carrier --look $look --variant all --per-role 3 --out "$root/pilot/$look"
    python shipkit.py quality "$root/pilot/$look/game" --out "$root/pilot/$look/review_game"
    python shipkit.py build --roles $roles --look $look --variant all --per-role 1 --out "$root/family/$look"
    python shipkit.py quality "$root/family/$look/game" --also "$root/family/$look/hi" --rebuild fighter_02,corvette_02,carrier_02 --out "$root/review_$look"
    Copy-Item -LiteralPath "$root/family/$look/game" -Destination "$root/bench/ships/$look" -Recurse
}
godot --headless --path "$root/bench" --import
godot --headless --path "$root/bench" --script res://check_paint.gd -- res://ships/game res://ships/vanguard res://ships/corsair res://ships/sovereign
godot --headless --path "$root/bench" --script res://check_aim.gd -- res://ships/game res://ships/vanguard res://ships/corsair res://ships/sovereign
```
