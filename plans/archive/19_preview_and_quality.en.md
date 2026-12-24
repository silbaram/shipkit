# Phase 19 · Preview and generation quality

[한국어](19_preview_and_quality.md) · **English**

2026-12-21 · [The whole plan.](../development_plan.en.md) · [Step by step table](../README.en.md)

Based on the problems reproduced in `a231799`, we finished from 19-1 to 19-6. It retained the component selection and game output format according to the seed, and compared the post-war changes to the battle numbers with the same spacecraft as the combat seed.

| Commit implementation | Scope | Main changes |
|---|---|---|
| `db51d7d` | 19-1, 19-3, 19-4 | Studio Preview & Scale, Before Exporting Mesh Validation, Sovereign Hull Number |
| `67d9c70` | 19-2 | Godot Original path protection, observation screen and moon display |
| `9ae9d88` | 19-5, 19-6 | Heavy torpedo and combat effects, weapon-specific balance, F 3 statistical placement and integrated inspection |

## 19-1 · Preview framing and lighting

**2026-12-21 Complete** · [Renderer](../../shipkit/rend.py) · [Studio Compare](../../shipkit/studio_compare.py) · [Regression Test](../../tests/test_preview.py)

- In the four-lane preview of the Corsair fighter `fighter_02`, the left barrel was cut about 41px. Aiming at the center of the hull boundary box is about 9px.
- Convert the hull and turret·barrel vertices of the render point to camera coordinates to center the screen. It expands the shooting range only when the existing magnification margin is insufficient. The collisions LOD and FAR are excluded from the calculation.
- Apply the same principles to PNG and PNG that were re-created in the stored GLB shortly after the build. The actual size comparison reflects the shooting width of each point and also supports the traditional PNG comparison method.
- The side and abdomen light should be cleaned after the render is finished. Keep the light at different points in case of repeated calls and errors.
- PNG Record the actual shooting width on the note's `shipkit_frame_m`. PNG does not automatically overwrite. The scaling and processing of the previous pictures are arranged in [Build Process](../../docs/02_build_pipeline.en.md#when-i-look-at-the-saved-spaceship-again).

### Test results

| Check | Result |
|---|---|
| 3 Faction Fighters, Cruisers, and Battleships 1 ship. | All four-point 36 chapters re-created in Build Deadline 9 and GLB have margins. `fighter_02` is left and right. 13px |
| `game` and `hi` each 30 | Studio Four point and four point camera projection 480 with normal render pass through center, margin and front and back slicing inspection |
| Lighting and Scales | Change the order of time, remove temporary lighting in the event of an exception, separate protruding child mesh and hidden mesh, and pass the old and new PNG mix comparison |
| Product | Before fix, GLB 9, blueprint 9, texture 9 matches. `fleet.json` is the same as the time required. |
| The full Python test | Passes 73 including new 5s |

## 19-2 · Output path protection and observation mode

**2026-12-21 Complete** · [Path Validation](../../tests/test_structure.py) · [Monitor screen boundaries](../../tests/check_observation_edges.gd) · [Flight/Observation Return Inspection](../../tests/check_observation.gd)

- [Install Project](../../shipkit/godot_pack/project.py) Check the actual output path before. `bench` and `proto` block each other's source, example folders, add-ons, and paths to copy the background back into place. The creation can be renewed in the existing location.
- [Star system](../../backdrop/sky_system.gd) records the mother planet type and moon sequences. The [Watch Screen](../../godot/prototype/observatory.gd) and flight dashboards display names even if the moon's shadow cover is empty. The image does not display rotation orbital period.
- If the field of view is 0 or later, the camera and the preview time are maintained. The time button is placed on the top right.

### Output and observation checks

| Check | Result |
|---|---|
| Path Crashes and Renewals | Both commands and the 10 combination of the protected path 5 preserve the original. Check for repeated renewal of separate output paths and retention of user files |
| Godot 4.7.2 | Import of basic, mixed, spherical, `mist` project 4 successfully. Screen boundary 4, real renderer observation 4, star system·orbital motion·Integrated inspection 3 |
| Mixed Background | All 4 lists are displayed until the old moon, and successful selection, map switching, and flight return. Keep proximity observation disabled on static background |
| Resize | Keep the camera at height 0. 960×540change to 1920×1080, 1280×720, but the margin of the point-of-view button is 24px, above. 30px |
| The full Python test | Passes 75 including new 2s |

Copy `godot/benchmark/backdrop/` to a separate folder and exclude `surface` and `body_seed` from `bodies/moon.json` on **Copy**. Specify this folder as `--backdrop` and create a prototype with a bundle of spaceships with `fighter_01`. Import the creation and check it with the following command.

```sh
godot --headless --path out/mixed --script "$PWD/tests/check_observation_edges.gd" -- --flight=fighter_01 --expect=mixed
```

## 19-3 · Mesh integrity and Blender compatibility

**2026-12-21 Complete** · [mesh validation](../../shipkit/validation/mesh.py) · [Regression Test](../../tests/test_export_mesh.py) · [Long Distance Conversion](../../tests/check_far.gd)

- [GLB Export](../../shipkit/export.py) Run the test that was performed when Blender was released just before. Allow deduplication only in the already simplified hull LOD · FAR. Like `corvette_03_FAR_LOD1`, the face 393 is maintained and only the duplicate edges 2 are removed is also checked.
- If the vertex position, unique face or edge changes, stop before writing the corresponding GLB. The left side contrasts the material combination with the left side, and the double sides with different orientations or materials are aggregated separately in [Build Log](../../docs/09_quality.en.md#mesh-checks-before-export).
- [Paint](../../shipkit/paint.py)In [Original Generator](../../shipkit/spaceship_generator.py), [Renderer](../../shipkit/rend.py), `use_nodes` settings were removed. bpy Use the basic material and world nodes of 5.3.1.

### Mesh and rendering checks

| Check | Result |
|---|---|
| Fighter, cruiser, and battleship each 3 | Non-efficacy Mesh Warning 19 to 0. The number of 19 faces in the cleanup target has been reduced from 11,507 to 11,102, and the number of sides and edges of each mesh corresponds to the existing export |
| Both sides and material | All of the double-sided 405 samples have opposite directions and the material is the same. Original cotton loss 0 pcs. Compare 19-1 to the four-wire preview of the 9 pixel match |
| `game` and `hi` each 30 | Non-efficacy Mesh Warning 71 to 0. Even if the disposal notice is treated as an error, both the 60 ships are built and reimported. GLB Match 60, blueprint 60 and texture 18 bytes. `fleet.json` is the same as the time required. |
| Remote Display | Top·side silhouette 60 chapter pixel match. Godot Matches the transition distance and free width of each 30 in 4.7.2 before and after, node alignment, triangle count, sharing material and texture connection |
| Regression checking | Python tests passed 80. Pass 10 build and import with separate seed `1903` |

The test output was separated by `out/phase19_3/`. Texture samplers and unused vertices of existing glTF exports are maintained. There was a Unicode interpretation message from the first Godot import, but it was not reproduced in the new project, and both projects passed distance inspection. Blender 6.0 I didn’t really test.

## 19-4 · Sovereign hull number legibility

**2026-12-21 Complete** · [Paint](../../shipkit/paint.py) · [Side placement](../../shipkit/geometry/markings.py) · [Regression Test](../../tests/test_paint.py)

- Apply [Optical Ink](../../design_system/tokens/palette.json) (`ink_dark_hls`) to the null number line when the HLS brightness of the sovereign hull is greater than 0.5. The markings of gold text, trim, gold lines, shapes next to the hull number, hatch maintenance numbers and other fractions maintain the existing color.
- On the right side, Nassel checked the back seat of the number. Find the [Empty seats on the same board](../../docs/05_ship_features.en.md#markings) first, and reduce the text only if necessary. If you can't avoid the cover, keep the original arrangement. After confirming the vertex order and the hull origin, the hull number was moved so that the hull LOD and the distant spacecraft would not change.

### Hull number checks

The game GLB was rendered with the same light and camera. The size of the screen corresponding to the 99% of the first LOD transition distance was compared on four-wire and side-by-side, respectively. 1080 p, the projection size of the vertical viewing angle 75° standard was reproduced with an orthogonal camera.

| ship class | Primary Hull Number | Coordinated results from the same panel | Height of side letter just before switching |
|---|---|---|---|
| Supercharged | `K-87` | Keep size, move position | 11.7px |
| cruiser | `CR-01` | Collapse to the existing 65%, move position | 4.5px |
| battleship | `BB-38` | Collapse to the existing 70%, move position | 5.5px |

- In the close-up screen, the end of the three hull numbers and the gold line are separated. At the end of the shift, the numbers are small. `game` The cruiser misses the LOD2, where the letter width is below the existing 2px standard with 1.91px, and the number triangle 20 is missing at this stage.
- `game`· `hi` Each 30 build and re-import pass. Blueprint 60 and Texture 18 match the previous step. The Vanguard and Corsair GLB 40 are the same byte, while the Sovereign 20 maintains a material and a surface other than a hull number. Of the basic Sovereign 10 species, the remaining 7 species also retained their position and size.
- Python tests 85, ship class inspection 30, longitudinal silhouette 60 comparison and longitudinal inspection of each 30 before and after Godot 4.7.2. The validation output was separated from `out/phase19_4/final/`, and the local comparison screen from `out/phase19_4/comparison.html`.

## 19-5 · Heavy torpedoes and combat effects

**2026-12-21 Complete** · [Launch and Battle Figures](../../godot/prototype/ship.gd) · [Hit effect](../../godot/prototype/fx.gd) · [Check Sockets](../../tests/check_missiles.gd) · [Battle Measures](../../tests/profile_combat.gd)

- [Weapons Design](../../design_system/03_weapons.en.md)'s heavy torpedo-only values were applied to `launcher=torpedo`. Base damage 120, reload 8.5, speed 135m /s, base range 920m, turnaround rate 1.1 rad/s, launch counterclockwise by rider 45°. The standard missile and VLS numbers, GLB's `weapon=missile` and socket names were retained.
- The regular missiles and VLS display one flash and one explosion, while the heavy torpedo displays one 2.2 spacecraft explosion. When the fuel runs out, it does not have an effect. In passive shooting, heavy torpedo is not induced on targets outside the range.
- [Auto Battle Results](../../godot/prototype/main.gd) distinguishes between ordinary missiles and VLS heavy torpedo. In the course of the engagement, the total damage that was actually given was divided into theoretical damage totals and estimated `LANDS` by mounting method. See also [Command and Output Standard](../../docs/08_godot_projects.en.md#missiles-and-combat-contributions).

### Weapon measurements and selected coefficients

In the group of 3s per ship class, the existing values, heavy torpedo separation, real measurements applied, summing, and final proposals were compared to the same seed 1~6. After rounding the contribution percentage immediately after heavy torpedo separation from the display precision in the table below, the mixed fleet battle victory was reversed. The first coefficients of application are 0.35, 0.12, 0.06, 0.06, 0.32 and 0.26 in the order of the arms in the table.

Heavy torpedo separation and real-sightedness applied to each additional damage and theoretical damage recorded in the test, resulting in a combined coefficient. The final proposal reduced the adjustment width by placing 75% on the following sum coefficients and 25% on the previous coefficients, rounding to the second decimal place. The normal VLS missile coefficient was maintained by 0.41.

| Weapons and mounting methods | Log In | Heavy torpedo separation. | Combined coefficients | Factory Tour | Subsidiary after adoption. |
|---|---:|---:|---:|---:|---:|
| rail turret | 0.30 | 35.1% | 0.36 | 0.35 | 37.0% |
| Gatling gun turret | 0.22 | 11.8% | 0.14 | 0.16 | 14.3% |
| The Gatling Gun | 0.10 | 5.9% | 0.06 | 0.07 | 6.0% |
| Fixed Rocket | 0.18 | 5.5% | 0.06 | 0.09 | 6.0% |
| Priced Prism Beam | 0.15 | 32.0% | 0.28 | 0.25 | 24.3% |
| heavy torpedo | 0.41 | 26.0% | 0.33 | 0.35 | 36.0% |

### Automated battle tests

Godot In 4.7.2, 25 vs. 25, it was executed in 60 steps per second. The multiplier of each row is **The front cover.** in the column heading. The union is Vanguard and Sovereign. The group of 30 ships is before 6 for one combination, and the group of 60 ships, which is 6 for each ship class, is before 3 for one combination with a separate seed 7~9. Total 144 pre-done in timeout 600 seconds.

| Bundles and Settings | Number of battles | Average Time | Union vs Corsair | Vanguard vs Corsair | Sovereign vs Corsair | Vanguard vs Sovereign |
|---|---:|---:|---:|---:|---:|---:|
| 30 ships | 24 | 195.1 sec | 6 | 6 | 6 | 0 |
| 30 ships heavy torpedo separation | 24 | 178.5 sec | 6 | 6 | 6 | 0 |
| Apply 30 ships measurement | 24 | 237.1 sec | 0 | 1 | 1 | 3 |
| 30 ships sums two tests | 24 | 232.0 sec | 0 | 4 | 2 | 1 |
| 30 ships Final | 24 | 224.4 sec | 2 | 4 | 5 | 0 |
| 60 ships | 12 | 188.3 sec | 3 | 3 | 3 | 0 |
| 60 ships Final | 12 | 252.7 sec | 2 | 2 | 3 | 0 |

In the basic mix, the result of the Union's victory over 9 was changed to the Union's victory over 4 and Corsair's victory over 5. The average battle time increased by two groups. In the final, Sovereign won the 9 match against Vanguard and 9 against Corsair before 8. I can’t believe that all of this falsification is done.

Read the actual GLB to see initial figures, induction, injections, reloads, fuel burnout, damage and kill counts by launch method. The GLB and the texture are the same. The actual `--auto` seed 1 winner, time, and weapons-specific tally of 13 was consistent with the fixed-stage measurements. Flight, observation, and combat restart integration checks and Python test 85s have been passed. Local sources were stored in `out/phase19_5/battles.csv` and `out/phase19_5/weapons.csv`.

## 19-6 · Documentation, builds and integration tests

**2026-12-21 Complete** · [Creating a prototype](../../docs/08_godot_projects.en.md) · [Composition of material](../../design_system/01_principles.en.md) · [Godot Check Method](../../docs/09_quality.en.md#testing-in-godot)

The basic material is 8, including `trim`. Default `out/game` `out/hi` Each 10 Faction in a Dog Ship Class 1 I'm sorry. 30 ships. `proto` Faction 2 I'm sorry. Upgraded to 60. The basic star system includes stars, gas planets, terrestrial planets and rocky moons.

Before the replacement contrasted the fleet list, template history, import cache from the existing two bundles and the 40 ships prototype. No user files were found. I kept the original on local `out/phase19_6/backup/` and checked that all SHA -256 of the 751 files written to `originals.json` match. Studio The working folder has not changed.

| PC Check | Result |
|---|---|
| Python·Studio | 85 passes through. Includes real-world creation, two seed comparisons and point-of-view additions, recording and setting restore. |
| `check --per-role 15` | Pass the 150 ships. Allowed unusual spacecraft 1 ship, regenerated 50 times, less than request armament 12 ships, and less than triangular target 23 ships. |
| Blender Reimport | Installed game 30 ships, hi 30 ships, and prototype 60 ships all pass. There was no API warning. Existing texture samplers and unused vertex color warnings remain. |
| Reproducibility | Each `quality out/game --also out/hi --rebuild all` regenerates one 60 and fails 0. The 19-4's two profiles and the 19-5's 60 bundle also matched the GLB ·blueprint ·texture byte and the `seconds`. |
| Godot 4.7.2 · Forward+ · 1280×720 | Flight in the 60 ships basic prototype and 30 ships bundle, confirmed celestial body observation and 3 time preview, return, 25 vs. 25 battle and restart, command mode entry. It was the same with the two re-releases. |
| Godot Run without screen | In the basic prototype, the long-range switch 60 ships, passed observational boundary conditions and missile tests. Seed 7 Auto-battle wins Corsair, game time 210 Eloise 19-5 the National Rifle Association 13 The dog matched. |

Shortly after the start of flight and the return of observation during the screen check, F 3 statistics overlapped with the speed indicator. [HUD](../../godot/prototype/main.gd) and statistics were placed in a vertical container. [Integrated Inspection](../../tests/check_integration.gd) added two areas of overlap and statistics to the 2 before modification and 0 after modification. Local reports are in `out/phase19_6/quality/index.html`, and screen 13 is in `out/phase19_6/screens/`.

New users' first use observations and [Mobile· GLES3 Real-time verification](../development_plan.en.md#device-tests) remain separate.
