# Phase 11 · Ship shapes and detail

[한국어](11_design_refinement.md) · **English**

**Status** 2026-12-20 Implemented and completed local verification · [Development plan](../development_plan.en.md) · [Step 12 Results](12_generator_expansion.en.md)

The goal is to have different seeded spacecraft appear to be the same action, but still have their own characteristics in the hull and equipment configuration. The first comparisons are carriers, transporters and large cargo ships.

## 1. Silhouettes and Seeds Variations · Priority

If two different fractions are paired in the same ship class, then each fraction combination has an 100 pair and each ship class has an 300 pair. The figures in the table are the sum of three combinations. within a fraction. 10 Two of the ships. 45 Compare the pair separately. If you combine two points in three ship classes, you have a total of 2,610.

| ship class | Orientation | the middle of the action. → After | maximum of action. → After | Decrease / Increase / Same |
|---|---|---|---|---|
| carrier | Top | 70.8% → 65.5% | 92.5% → 77.8% | 233 / 67 / 0 |
| carrier | Side | 63.0% → 58.4% | 87.5% → 83.3% | 203 / 97 / 0 |
| transport | Top | 77.1% → 70.9% | 87.7% → 86.8% | 219 / 81 / 0 |
| transport | Side | 73.3% → 70.9% | 94.2% → 88.6% | 180 / 120 / 0 |
| heavy freighter | Top | 54.0% → 55.3% | 95.0% → 72.8% | 138 / 161 / 1 |
| heavy freighter | Side | 67.2% → 65.8% | 95.5% → 83.4% | 166 / 134 / 0 |

- Vanguard and Sovereign's `carrier_16` and `carrier_27` have top views from 92.5% to 50.4%, and `transport_15` and `transport_16` have side from 94.2% Lowered to 60.5%. `freighter_15`· `freighter_28` is divided into tank section and engine section, top view 95.0% → 67.5%, side 95.5% → 77.5%.
- There's also **Close Combinations**. The median of the Vanguard and Corsair carriers is 62.2% → 71.0%. Corsair and Sovereign heavy cargo ships also increased their median top view to 52.2% → 54.9%. Check again when the next variant looks like Corsair’s high trajectories and spherical tanks in the same direction.
- I also saw the **Same as Faction.**. Vanguard Transporter 16 Burns 28 I have a hull, but I have a top view. 83.2% It was. Vanguard 19 and 28 have similar tank and engine positions, but with different turrets, so the top view is 99.4%. Of the same pair of action 405 pairs, the same pair of hull, radix, and parts specifications are 10 pairs.
- **7 ships with a different final seed**, carrier 08, transport 02, 17, 18, 27, large cargo ship 06See also 14. We've got all the same number of spacecraft. These seven are mixed with the effects of re-exaggeration.

- [x] Create three ship classes, each with 30 as the default rotation setting, to create a baseline sample of a total of 90. Each ship class has a Vanguard, Corsair, and Sovereign 10. Record file names, final seeds, hulls, jockeys, mounting positions and parts together when you compare.
- [x] **within the same fraction.** Compare the ratio of hull length and width, shoulder step, engine spacing and cargo placement. The parts are different in name, but the outer lines are the same, and they are the same, but they are different in proportion.
- [x] **between fractions.** Project the `_FAR` mesh with no color and no pattern orthogonal to the top and side. Set the long side 48px and the boundary center, and divide the minimum value of per-pixel share by the maximum value to find the overlap rate. Based on [Moulding Standard](../../design_system/02_factions.en.md), determine which pair is closest to the nearest and median pairs in each direction.
- [x] Replace [Ship recipes](../../shipkit/roles) and [Parts](../../shipkit/parts) with the most difficult pair. Recreates the same number and recursively marks the ship with a different seed.

| ship class | Features to maintain | first to compare. |
|---|---|---|
| carrier | Vanguard, Wide Deck, Corsair, Exposure Engine Room, Sovereign, Gold-Te 2 Single Silo | Hangar block height, lateral shortness, stern incision |
| transport | Vanguard, Angular Rack, Corsair, Exposure Cargo, Sovereign, Sealed Ford | Margins and stern shoulders between cargos from the top view |
| heavy freighter | Cargo and by-faction propulsion around the central spine | Cargo section, fixed loop spacing, connection of engine and cargo |

**Acceptance criteria** compares the change before and after at two points in the three ship classes, and records both the improved pair and the more similar pair. The overlap rate is used to find the comparison target. Do not use player identification or automatic dropout criteria.

## 2. Surface and connection · First

- [x] Place heat sinks in the propulsion, hatches where maintenance is needed, and armament armatures around. Excludes windows, navigation lights, hull number, hanger, and the side that can cover the firing path.
- [x] Extend the boundaries between the roots and ends of the engine support, the turret fixing ring, and the armature. Find floating parts and thin gaps to adjust the attachment surface and dimensions.
- [x] Vanguard is angled panel and louver, Corsair is structural and piping, and Sovereign maintains a smooth outer shell and narrow seams.

**Acceptance criteria** is a close-up screen at the same time, showing the joining and function of parts, and maintaining the far-off outline and by ship class triangle budget.

## 3. Turret rotation and marking · First

- [x] Run [Rotate Interference Inspection](../../shipkit/clearance.py) with [Muzzle Light Inspection](../../shipkit/arcs.py). Move the head and barrel with the actual pivot to find contact with the hull, bridge, and neighbor turret. Includes basic posture, fire arc boundary, middle angle, and upper and lower aiming.
- [x] Tested with `battleship_01`, `cruiser_03`, and `frigate_02`. Except for the intended bindings in the same turret. If it crashes, the file name, two parts, left and right angles are left and right, and the same position is checked again.
- [x] **Markings** first obtains the existing null number and fraction statement and places the maintenance number, warning line, and bag symbol on the blank side. Invert left and right, cut the plate boundary, check for missing and shadow when switching to LOD.

**Acceptance criteria** resolves the interference that is reproduced at the angle of inspection, and the specified Hull number and sentence are read from near-field. Specify the angle range and unchecked position in the results.

## Test Results

| Check | Confirmed content |
|---|---|
| hull and surface | The carrier's tilted deck was fitted with a back height and angle, and reinforced both the propeller support and the turret support. Default 30 Heat sink in the ships 24 Where, Hatch. 11 Where, next to the armament additional armatures 1 Placed. Existing gloves parts are separate. |
| Markings | Default 30 The Hull Number 30 Dog, requested week sentences 27 Dog, extra troops sentence 21 Dog, maintenance number 11 Dog is attached. I checked FF -382 of `frigate_01` from left to right. In the LOD 360 stage of the 90 for comparison with the basic 30, the number of markings did not increase with the distance, and in the FAR they were all missing. In the Godot, the basic 30 marking material came into the alpha mix without shadowing. |
| Turn Interference | One Turret to the left. 5° Intervals, Allowable intervals Both ends and middle, upper and lower 0~75° 15° Check with interval. Of the 300, we recorded 4,259 in contact with 138's 307's armament and limited its direction. The basic 30 ships did not cross in the 72,112 position after the restriction. There's also a closer test applied to the three below. |
| Reproduction Cases | `battleship_01` and `cruiser_03` are barrels, bridge and `frigate_02` are barrels. All three are left and right in the second barrel of the weapon list. 180° High, sir. 0° Resurrected. After restriction, left and right 1°, upper and lower 5°, each 16,704, 20,400, and 16,336 positions were checked again. |
| Godot 4.7.2 | Headless running Forward+, Mobile, and Compatibility settings respectively. Of the 57 turrets, there was a rotation limit on the 27. For each setting, the maximum error of 351 is less than 0.00001°. `carrier_02` − 155° Fixed Pivot Point, which was swayed from the boundary. The 25 vs. 25 Auto Battle of Seed 3 is over. |

The rotation inspection was conducted with the neighboring turret in the assembly mesh at the base position. It does not include continuous motion between sample angles or any combination of multiple turrets moving at the same time. Running headless left it on [Device testing](12_generator_expansion.en.md#device-tests) because it cannot judge the depth flicker, shadow, and 100 ships performance of the actual GPU.

## Reproduction and verification

Run `bpy` on the storage root with Python installed. The first command is executed only once with the **Before molding modification** code. If you overwrite the previous group, you will compare the same code. Before the modification, `freighter_19` failed to re-import to the FAR emission plane, but the contours remained and the 90 ships were all comparable. After fixing to skip the reduction phase where the emission was lost, both the old combination and the new 90 ships were passed.

```powershell
python shipkit.py build --roles carrier,transport,freighter --per-role 30 --profile game --out out/phase11_before
# After the geometry changes, generate the same sample in a separate folder.
python shipkit.py build --roles carrier,transport,freighter --per-role 30 --profile game --out out/phase11_after
python shipkit/silhouettes.py out/phase11_before/game out/phase11_after/game out/phase11
python shipkit.py check --per-role 30 --contacts out/phase11/contacts.csv
python shipkit.py build --profile both --out out/phase11_a
python shipkit.py build --profile both --out out/phase11_b
```

In `out/phase11/index.html`, you can see the pair representing by fraction, and you can click on the name of the spacecraft to see how it looks before and after the same number. `ships.json` is the part, mounting position and seed, `pairs.csv` is the extension of all pairs, `summary.csv` is the representative pair by fraction combination, and `masks.npz` is the share of 48px. `contacts.csv` is the position that was reached before the limit.

- [x] Two passes were passed for 300 ships generation checks and re-importing the default 30 ships from both profiles. Of each profile 70 file, GLB, specifications, textures, etc., have the same 69 in bytes, and `fleet.json` has only different `seconds`.
- [x] Import according to [Godot Log in](../../docs/09_quality.en.md), aim, and confirm the battle. Only the actual judgment is recorded in [Device tests](12_generator_expansion.en.md#device-tests).
