# Phase 13 · Ship families and design variety

[한국어](13_family_and_detail.md) · **English**

[Development plan](../development_plan.en.md) · [12 Step Standard Sample](12_generator_expansion.en.md) · 2026-12-20

**13-1~6 Implementation and validation complete.** 90 ships ’s Similar Candidate Phase 12 21 Couples, 13-1 6 Couples, [13-6](#13-6--automated-generation-quality-checks) The 7 pair. All three fractions support 7 ship class, 21 series. With a single seed, you create all three factions of the type: the battleship 72 and the civilian 18. I have a name and equipment for [](../../docs/04_roles.en.md#available-ship-families).

## Scope and completion criteria

| Phase | Development content | How to check |
|---|---|---|
| 13-1 | Carrier, Transporter, Large Cargo Ship Seed Ratio and Structure Change | Recalibration of 1,305 pairs by 90 ships, same 48 pixel projection as in step 12 and 90% · 70%. Changes in existing candidate 21 pairs and new candidates separately |
| 13-2 | Early, improved, medium-armament type of destroyer, cruiser, battleship | Maintain the rider/hull/propulsion of the same seed and check the difference between upper and lower armament and protection |
| 13-3 | Vanguard, Corsair, Sovereign, anti-aircraft, missile, reconnaissance | by action bridge and propulsion or asymmetry configuration, weapons and sensors by mission, check the shooting path |
| 13-4 | Specialized for use by transport, large cargo and miner | Ensure cargo loading and work equipment are reflected in the actual shape |
| 13-5 | bridges, engines, heat sinks, sensors, armored connections | Proximity screen, triangle budget, window·hull number·navigation lights, two output profiles |
| 13-6 | Generate quality auto-check magnification | Comparison of distribution and candidate change of fixed specimen, junction, simultaneous turning, required features, and bundle build |

## Common Principles

- Maintains the existing default command and the selection method of the 12 step frigate format. The mission variant is applied to molding and armament configurations.
- Configuration selection is determined by ship class, faction, and seed. Sample numbers will not be automatically re-drawn as an exception or compared to other spacecraft.
- by faction [Essential Parts](../../design_system/tokens/silhouettes.json) and [Mobile Site](../../docs/06_output_format.en.md). Contrasts the overall build with the result of single-build, iterative generation.
- Mobile 100 ships performance and GLES3 marking verification are performed separately after securing the device.

## 13-1 · Recheck 90 silhouettes

The length, width, and height of the central section of the three ship classes with the same hull repeated as a separate random number. The forward and backward sections maintain their length, so the ratio between cargo compartment and cargo compartment and stern is different. Of the 90s produced by the same number as before, the 82s are the same as the final production seed, and the 8s have a different balance check retry.

| ship class | Current Candidates | Continue Candidates | New Candidate | Finalist | The same action top view. |
|---|---:|---:|---:|---:|---:|
| carrier | 5 | 0 | 0 | 0 | 84.9 → 80.4% |
| transport | 8 | 1 | 2 | 3 | 80.9 → 73.6% |
| heavy freighter | 8 | 2 | 1 | 3 | 77.0 → 75.5% |
| All | 21 | 3 | 3 | 6 | Compare 435 pairs per ship class |

- Similar pairs have been the Transport 12, 27, the Large Cargo 12, 30, and 19, 28. The new candidates are Transport 05 · 14 and 06 · 27, and Large Cargo 12 · 21. We haven't changed the overlap criteria or the equipment score formula.
- For example, the transporter 03 · 21 has been lowered from the 98.2% · 97.6% to 93.2% · 88.9%. The large cargo ship 19 · 28 still resembles the 95.9% · 91.7%, and only has a defense turret on the 19.
- The same faction side median for the carrier was raised from 68.0% to 69.4%. The maximum carrier top view of different fractions has also been raised from 77.8% to 85.0%. In the next check, view extreme cross-section and deck ratios together. Auto-restocking continues to hold.

## 13-2 to 13-5 · Families and parts

- [x] **Warships** expanded from frigate to destroyer, cruiser and battleship. The initial, improved, and medium armament arms are stretched one by one. The destroyer adds a lower armament, and the ship class that allows gloves also changes the side protection. Hull, Rider, Section, Chamfer, Length, and Propulsion are fixed in the same line of seed.
- [x] The **mission variant** deploys sensors with other armament by action. Corsair destroyer's additional torpedo launcher was moved downwards, while Sovereign moved the bridge backward, preventing it from reaching the barrel. The `hull_foundry` of the Corsair cruiser leaves a hull after the engine room.
- [x] The **Civilian ships** distinguishes between load type and feed type lathe, ford and tank configuration, drilling type and exploration type drill length, ore height and sensor. Corsair miner matched the triangular budget by placing the ore barrel in two sections while maintaining the auxiliary drill.
- [x] **Connections** is a mission variant. Added the bridge upper kit, engine coupling collar, heat sink connector, sensor stand and supports, and a step inside the armature. See also [Purpose](../../docs/05_ship_features.en.md#connections-on-mission-variants) and [by Faction](../../design_system/02_factions.en.md#criteria-for-distinguishing-series-and-missions).

Sensors and industrial equipment are represented by molding. Detection, oil, and mining AI and game levels remain in place. In step 13, we changed the hull ratio and part geometry, so the previous version of GLB might look different.

## 13-1 to 13-5 test results

| Check | Result |
|---|---|
| Basic 10 ship class | 300/300 Pass. Measures for 24 and 42 below the recommended lower limit for triangles with some reduced weapons according to existing criteria. |
| Family 21 | Normal paint 3 seed 270/270, wear 6 seed 540/540 pass. Reduce the number of armament requested 0 ships |
| Reimport | The basic 30 ships and the series 90 `game` and `hi` 120/120 respectively. Number of seeds, parts, sockets, and lengths between profiles |
| Reproducibility | In the entire basic 30 ships and the partial regeneration of each action 7 ships, both profiles match the GLB · detail · shared texture. The running time of `fleet.json` is excluded from comparison. |
| Godot 4.7.2 | 120 import warning for game 0 in new project. Material error 0. Turret 275 during rotation limit 62, error 0 from aiming 1,760 in fire arc |

## 13-1 to 13-5 reproduction commands

```powershell
python shipkit.py check --per-role 30
python shipkit.py build --profile both --out out/phase13/baseline
python shipkit.py build --profile game --roles carrier,transport,freighter --per-role 30 --out out/phase13/shapes
python shipkit/similarity.py out/phase13/shapes/game out/phase13/shapes
python shipkit/silhouettes.py out/phase11_after/game out/phase13/shapes/game out/phase13/compare
$roles = 'frigate,destroyer,cruiser,battleship,transport,freighter,miner'
foreach ($look in 'vanguard','corsair','sovereign') {
    python shipkit.py check --roles $roles --look $look --variant all --per-role 6 --wear
    python shipkit.py build --roles $roles --look $look --variant all --per-role 1 --profile both --out "out/phase13/$look"
}
```

Post-war comparisons require an `out/phase11_after/game` archived prior to modification. If you overwrite the location with the current code, you will be comparing between the same versions. `out/phase13/index.html` for local review is a separate drawing. `candidates.csv` has an existing candidate and a new candidate 24 pair. Models, diagrams, and images are excluded from Git tracking.

## 13-6 · Automated generation quality checks

- [x] [Stage 12](../samples/phase12_sample.json) and [13-6](../samples/phase13_sample.json) sample numbers, fraction and final seed, median·P95 ·Max, and similar candidates were saved. Each ship class has an 10 in it. You can choose one of the two criteria without GLB.
- [x] Collects the interference results of the [Quality Report](../../docs/09_quality.en.md#generation-quality-report) equipment-specific junction path, the by-faction required equipment and the two turrets. Record failed files and seeds, part addresses or sockets, angles, and sole reproduction commands.
- [x] My other form of the series is the star. If all the LOD0 triangle coordinates in the basic position are the same, it is also determined to be duplicated within the series. Image duplication and rescue, features, and re-implementation errors are treated as failures. Similar candidates remain subject to review.

### Attachment and rotation

We've changed the position of the battery wingtip to fit inside the support pole. We adjusted the height of the tank on the inside of the fixed ring and above the shelf to fit the cross section of the cylindrical cargo tank. Corsair's cooling tanks and reactors have a connector that runs from the hull. Loose ore confirms the bonding of the ore to itself, except in inspection.

Contrasted Turret 406 pairs in 210 output for existing games. The 25 pair in the 38 ships collided at the same time. Take Corsair, for example. `frigate_02.glb` Gatling gun barrel 0 Burns 1 Each of them 45°, − 145° All round and all round. 0° reached at work. The generator adjusts and re-checks the rotation limit of the side that has been further back from the front of the two turrets. When we created the same sample, the collision at the sample angle was an 0 pair. Continuation between 5° and 15° is an additional test.

### Changes in similarity

Compare 135 pairs for each ship class. In step 12, the change to 13-6 was expressed as a percentage.

| ship class | Top view of Central | Top P95 | Side median | Side P95 | Current Candidate |
|---|---:|---:|---:|---:|---:|
| carrier | 84.9 → 80.3 | 98.9 → 94.1 | 68.0 → 69.4 | 90.6 → 86.9 | 0 |
| transport | 80.9 → 73.5 | 97.4 → 91.4 | 78.8 → 74.4 | 93.7 → 89.0 | 3 |
| heavy freighter | 77.0 → 75.4 | 95.2 → 90.0 | 75.7 → 74.9 | 92.8 → 89.8 | 4 |

Comparison between fractions 1,305 Sleek Phase 12 Candidates 21 Pairing 18 The pair was released. 3 The pair remained. 4 The pair came in new. The final seed was changed in the 8. 13-1 The addition of Sovereign large cargo ships 21 and 30 raised the lateral overlap rate from 89.5% to 93.5%. The mounting equipment is the same and the original shape is different. In the next cargo ship molding review, the pair will check the silhouette of the tank bundle.

### 13-6 test results

| Check | Result |
|---|---|
| Create Rules | Pass the basic 300/300, wear-applied series 180/180. Reduction of weapons in base model 24 and triangle recommended lower limit 41 are counted separately |
| Reimport and Quality Report | Pinned 90 Dog, basic. 30 Dog, series 90 Dog `game` Default 30 Dog `hi` Total 240 Dog files passed. Basic and fixed samples contain the same number |
| Interference/Duty | Examine the Turret 494 pair in both profiles. Collision·Failure·Required feature missing·Image duplicate 0 cases. Intended series pair 189 pcs |
| Single Reproduction | Build a total of 13 specified files in the 6 bundle one by one. GLB·Details·Share texture matching. Fleet items are limited to running time only |
| Godot 4.7.2 | In the new project, the basic and series 120 material error 0 cases. The rotation limit is applied to 63 of the turret 275. Error 0 in aiming 1,721 in fire arc |
| Failure Path | Check the old default 30 ships to record the Turret Interference 19 case and the geometry difference 12 case with the new part definition and check the exit code 1. Passed regression test 9 |

### 13-6 reproduction commands

```powershell
$root = 'out/phase13/audit'
$roles = 'frigate,destroyer,cruiser,battleship,transport,freighter,miner'
python shipkit.py check --per-role 30 --contacts "$root/contacts.csv"
python shipkit.py build --profile both --out "$root/base"
python shipkit.py build --profile game --roles carrier,transport,freighter --per-role 30 --out "$root/shapes"
foreach ($look in 'vanguard','corsair','sovereign') {
    python shipkit.py check --roles $roles --look $look --variant all --per-role 2 --wear
    python shipkit.py build --profile game --roles $roles --look $look --variant all --per-role 1 --out "$root/$look"
}
python shipkit.py quality "$root/shapes/game" --baseline plans/samples/phase12_sample.json --also "$root/base/game" "$root/vanguard/game" "$root/corsair/game" "$root/sovereign/game" "$root/base/hi" --rebuild frigate_02,transport_02,freighter_19,carrier_06 --out out/phase13/quality
python -m unittest discover -s tests
```

The local report is `out/phase13/quality/index.html`. The next change is `--baseline plans/samples/phase13_sample.json`, which allows us to keep track of the changes in this candidate 7 pair. A separate render comparison is found in `out/phase13/audit/renders/index.html`. Corsair frigate 1 Turret was earlier. 150° ~ 150° − 125° ~ 130° Adjusted.
