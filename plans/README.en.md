# Shipkit roadmap and archives

[한국어](README.md) · **English**

Updated 2026-12-24 · [Current plan](development_plan.en.md) · [Latest work](#latest-work) · [Pending checks](#phases-awaiting-validation) · [Completed phases](#completed-phases) · [Comparison samples](#comparison-samples) · [Progress log](#progress-log)

The [current plan](development_plan.en.md#current-work) tracks release preparation, first-use observations and device checks. See [phases 22–30](archive/22_30_plan.en.md) for earlier decisions and measurements.

## Latest work

**[Phase 33 · 0.1.0 quality and installation checks](development_plan.en.md#current-work)** · Studio onboarding and retry, hull numbers, terrain seeds and rings, sheets and slices, setup recovery and packaging.

**[32-7 · First release preparation](../docs/14_release.en.md)** · The source ZIP and SHA-256 file come with Korean and English guides covering setup, upgrades, credits and limitations.

**[32-6 · Fresh installation test](development_plan.en.md#current-work)** · We installed a new clone from GitHub, made ships and planets, ran standalone examples and verified updates and rollback in an existing Godot game.

**[32-5 · GitHub Actions](../docs/09_quality.en.md#github-actions-checks)** · [Shipkit CI](../.github/workflows/ci.yml) runs quick checks on pushes and pull requests and the full Windows checks on pushes to `main` and manual runs.

**[32-4 · First launch and recovery](../docs/12_studio_screen_guide.en.md#first-launch-and-tool-checks)** · Press `F2` to choose a workflow and inspect its tools. Set the Godot executable for the session and retry a failed job with the same inputs.

**[32-3 · Windows setup and environment checks](../docs/guide/README.en.md#setup)** · Use `setup.cmd` for a full or 2D-only Python environment, `studio.cmd` to launch and `doctor` to check tools by task. [Next steps](development_plan.en.md#current-work)

**[32-2 · Game distribution and licenses](../docs/13_licenses.en.md)** · Shipkit exports asset-specific credits and shows attribution guidance in Studio.

**[32-1 · Protect existing Godot projects](../docs/08_godot_projects.en.md#choosing-and-refreshing-the-output-folder)** · `proto` and `bench` preserve local files and roll back failed updates.

**[Phase 31 · Studio workflows and game integration](31_studio_game.en.md)** · Implemented 31-1~7 and completed PC verification

- [31-1 and 31-2](31_studio_game.en.md#31-1--results-and-next-actions) · Identify the active result and preview a custom planet in a separate game window. See [PC tests and rotation comparison](31_studio_game.en.md#pc-test-results).
- [31-3a](31_studio_game.en.md#31-3a--create-a-sample-game-with-one-planet) · Create a demo directly from a planet and run it again after closing Studio.
- [31-3b and 31-3c](31_studio_game.en.md#31-3b--place-and-replace-two-planets) · Place multiple planets, replace one and save and restore the layout.
- [31-4 through 31-6](31_studio_game.en.md#31-4--ships-and-star-systems) · Include ships and star systems. Connect a scene to an existing Godot project, update it or roll back the last change.
- [31-7](31_studio_game.en.md#31-7--integration-tests-and-first-use-observations) · Verified existing creation workflows, [scene editing](samples/phase31_layout.png), [game playback](samples/phase31_game.png), replacement and recovery.

## Phases awaiting validation

| Phase | Completed Tasks | Confirm Remaining |
|---|---|---|
| [15 · Spaceship creation and ease of use](15_generator_usability.en.md) | [15-7 Seek seed candidate](15_generator_usability.en.md#15-7--browse-seed-candidates) implementation and automatic inspection | Create the first one in [15-6](15_generator_usability.en.md#15-6--integration-tests-and-user-guide) and observe the process of comparison, storage, and recovery |
| [24 · Studio experience](24_studio_ux.en.md) | [24-7 PC Integration tests](24_studio_ux.en.md#24-7--integration-tests-and-first-use-observations) and Code Review | [24-7](24_studio_ux.en.md#first-use-observation-sheet) to 2D conversion/export and star system editing/restore process observation |
| [31 The Studio game.](31_studio_game.en.md) | New examples, 2D Scene Storage, Existing Game Connections and Recovery, PC Integration Verification | Observation of the first 4 usage tasks in [31-7 Observing Table](31_studio_game.en.md#31-7--integration-tests-and-first-use-observations) |

15· 24 steps are written in order to [Common Observing Table](24_studio_ux.en.md#first-use-observation-sheet). Mobile performance, marking and background display quality, and audio equipment inspection are checked separately on the [Device testing](development_plan.en.md#device-tests).

## Completed phases

| Phase | Purpose |
|---|---|
| [Stage 30 · Planetary perspective](archive/30_planet_depth.en.md) | Star system layout, parallax, cloud, terrain, horizon, ring thickness and shadow, and Hull reflection inspection |
| [29 stage · Fleet quality inspection](archive/29_fleet_review.en.md) | 300 geometry and equipment, by action marker, 2D sheet and slice stack, battle screen checker |
| [Phase 28 · Rotation quality and performance](archive/28_refinement.en.md) | Engine glow and contour, material, 100 ships rendering, scale re-use and Studio repeat operation |
| [Phase 27 · Slice quality and usability in games](archive/27_stack_polish.en.md) | Original connection, real size and automatic rotation, four kinds of quality, faction material, target and emission, mesh sharing |
| [26 stage · slice stack modernization](archive/26_stack.en.md) | surface illumination and emission, continuous rotating scene export, [Battle Comparison](archive/26_stack.en.md#capture-comparison), [PC Measurement](archive/26_stack.en.md#purpose) |
| [Phase 25 · 2.5 D spacecraft production](archive/25_ply2d.en.md) | Free rotation, quadrant 32 direction, direction-specific launch point and engine glow, Studio switch, [PC Measurement](archive/25_ply2d.en.md#pc-test-results) |
| [Phase 23 · PixelPlanets Creation Tool](archive/23_pixelplanets.en.md) | [Pre-review](archive/23_pixelplanets_review.en.md), pixel celestial body 12 species, 2D star system, GLB conversion, Studio integration with editor |
| [Phase 22 · Ship modeling quality](archive/22_ship_detail.en.md) | 10 ship class structure·armament·paint, [Seed Diversity](archive/22_ship_detail.en.md#22-7--faction-consistency-and-seed-variety), [Game Screen Integration Checker](archive/22_ship_detail.en.md#22-8--integrated-review-in-the-game) |
| [Phase 21 · Combat in the sample game](archive/21_combat_experience.en.md) | Battle HUD with command mark, attack and attack engine glow, camera tracking and weapon-specific sound, [Fleet Battle Performance Comparison and Integration Verification](archive/21_combat_experience.en.md#21-7--integration-tests-and-performance-tuning) |
| [Phase 20 · Ship visibility at a distance](archive/20_ship_visibility.en.md) | Brightness by background spot and distance, stern auxiliary light, control ship display and clustered fleet marking, PC serendipity verification |
| [Phase 19 · Preview and generation quality](archive/19_preview_and_quality.en.md) | Preview landscapes and lighting, output paths and observation screens, mesh validation, Sovereign hull number, heavy torpedo and combat effects, base generation updates and PC integration verification |
| [Phase 18 · Planetary terrain and moons](archive/18_planet_terrain.en.md) | Dedicated terrain and moon, stellar activity, weather, asteroid belt, planetary orbital motion, and close-up [PC Integration tests](archive/18_planet_terrain.en.md#18-9--full-integration-tests) |
| [Phase 17 · Generating star systems from seeds](archive/17_seeded_systems.en.md) | Star color temperature, planet 6 species, multiple moons, placement verification and celestial body observation, 100 ships measurement |
| [Phase 16 · Star and planet detail](archive/16_celestial_detail.en.md) | Surface by seed, rotation·orbital motion, night vision and expression, proximity flight, atmospheric and reflective light, asteroid belt, PC verification |
| [Phase 14 · Silhouette variation by seed and new ship families](archive/14_silhouettes_and_families.en.md) | Compare base model 300, improve cargo compartment and stern, 30 series, Turret precision inspection and [Integration tests](archive/14_silhouettes_and_families.en.md#integrated-inspection-results) |
| [Phase 13 · Ship families and design variety](archive/13_family_and_detail.en.md) | hull ratio, mission variant of battleships and civilian ships, part detail, [13-6 Generate quality auto-check](archive/13_family_and_detail.en.md#13-6--automated-generation-quality-checks) |
| [Phase 12 · Extending the generator](archive/12_generator_expansion.en.md) | Application of design series and wear demonstration, similarity determination, PC 100 ships performance and marking verification |
| [Phase 11 · Ship shapes and detail](archive/11_design_refinement.en.md) | by fraction Silhouette, seed-by-seed variation, surface and connection, turret rotation and marking |
| [0~Phase 10 Plan Original](archive/00_10_plan.en.md) | Initial goal, generation/output, Godot integration, by fraction design and step-by-step determination |

The step-by-step decisions were laid out in [Stage 22~30](archive/22_30_plan.en.md), [Stage 15~21](archive/15_21_plan.en.md), [Stage 11~14](archive/11_14_plan.en.md), and [Stage 0~10](archive/00_10_plan.en.md).

## Comparison samples

### Screenshots and measurements

| Destination | Log in |
|---|---|
| 2D Planet Preview | [Rotation](samples/phase31_turn.png) · [Stop](samples/phase31_stop.png) · [Reverse Turn](samples/phase31_reverse.png) |
| 3D Planets and moons | [Before and after the departure screen and horizon](archive/30_planet_depth.en.md#compare-flight-screens) · [the Ring Side](samples/phase30_edge.png) · [PC Frame time](archive/30_planet_depth.en.md#pc-measurement) |
| 3D 2D Conversion with Fleet | [Same thing with ship class.](archive/29_fleet_review.en.md#before-and-after-by-ship-class) · [3D· 2D Battle Screen](archive/29_fleet_review.en.md#export-and-combat-view) |
| Slice stack | [Oblique sheet and combat comparison](archive/26_stack.en.md#capture-comparison) · [Quality 4 stage](archive/27_stack_polish.en.md#quality-comparison) · [Turns and materials](archive/28_refinement.en.md#rotation-and-material-comparison) · [50· 100 ships Performance](archive/28_refinement.en.md#fleet-performance) |
| 2D How to build a spaceship | [ply2d Pre-Applied Review](archive/23_ply2d_review.en.md) · [Input of representative 5 ships](samples/phase25_ships.json) · [Power output by angle](samples/ply2d_turn.png) · [by Faction](samples/ply2d_fleet.png) |

### Generation quality criteria

In `python shipkit.py quality`'s `--baseline`, specify a sample with the same group to check, ship class, file number, fraction, and output profile. There are examples in [How to Use Quality Reports](../docs/09_quality.en.md#generation-quality-report) and [Phase 14 Reproduction Command](archive/14_silhouettes_and_families.en.md#redo).

| The base model. | Latest Criteria | Previous criteria |
|---|---|---|
| [10 ship class × 3 action 30 ships](archive/22_ship_detail.en.md#repeat-the-checks) (`game`) | [22-1](samples/phase22_game.json) | First Sample |
| Carrier·Transporter·Large cargo ship 90 ships | [22-7](samples/phase22_cargo.json) | [Stage 14](samples/phase14_sample.json) · [13-6](samples/phase13_sample.json) · [Stage 12](samples/phase12_sample.json) |
| The other 7 ship class 210 ships | [22-7](samples/phase22_other.json) | [15-5](samples/phase15_other.json) · [Stage 14](samples/phase14_other.json) · [Before the 14 step change](samples/phase14_other_before.json) |

[Storage Samples](samples/) is in storage. The `out/` path in the old record is the local output location at the time. Organized results can be recreated with the procedure of each document, such as [Fleet Retest](archive/29_fleet_review.en.md#retest) and [Planet Retest](archive/30_planet_depth.en.md#retest).

## Progress log

| Date | Purpose |
|---|---|
| [2026-12-23](archive/22_30_plan.en.md#2026-12-23) | [23~Phase 24 Pixel Production Studio](archive/22_30_plan.en.md#pixel-tools-and-studio), [25~Phase 28 2D Ship Conversion and Rendering](archive/22_30_plan.en.md#2d-conversion-and-rendering), [29~30 and 3D celestial body](archive/22_30_plan.en.md#fleets-and-3d-celestial-bodies), [Phase 31 Studio and Game Coverage Plans](31_studio_game.en.md) |
| [2026-12-22](archive/22_pc_review.en.md#progress-log) | [Phase 21 Battle Experience](archive/15_21_plan.en.md#2026-12-22) [Performance Comparison](archive/21_combat_experience.en.md#pc-performance-comparison), [Phase 22 Spacecraft Modeling](archive/22_ship_detail.en.md), [PC Improved follow-up checks and restart performance](archive/22_pc_review.en.md) |
| [2026-12-21](archive/15_21_plan.en.md#2026-12-21) | [Phase 14 Integration Inspection](archive/14_silhouettes_and_families.en.md#integrated-inspection-results), [Stage 15 Studio](15_generator_usability.en.md#15-6-test-results), 16~18 stage space backdrop and celestial body, 19 stage generation quality, 20 stage distance identification |
| [2026-12-20](archive/2026-12-20.en.md) | by action, confirmed Corsair fighter, [Armament placement and recalibration of windows](archive/2026-12-20.en.md#by-faction-and-armament2026-12-20), [Phase 11~13 and Phase 14 Planning](archive/11_14_plan.en.md#progress-log) |
| [2026-12-19](archive/2026-12-19.en.md) | 10 ship class validation, Godot fleet battle and test flight, all three fractions design introduced |
| [2026-12-18](archive/2026-12-18.en.md) | Marking and hull series, benchmark, space backdrop, destroyer·miner draft |
| [2026-12-17](archive/2026-12-17.en.md) | Battleship redesign, ship class expansion, Godot real-world verification, cargo ship and light |
| [2026-12-16](archive/2026-12-16.en.md) | First Plan, Silhouette Comparison, Battleship Draft |

The records and figures for each date are based on the version at the time. Check the current behavior on [User guide](../docs/guide/README.en.md), [Design system](../design_system/README.en.md), and [Developer documentation](../docs/README.en.md).

## Archiving policy

- The parent folder will leave the document with the current plan and validation remaining. The details of the completed steps are stored in [archive/](archive/).
- When you move a document, it updates the code and screen referenced in the text along with the link that comes from another document. The comparison image and JSON are retained in [samples/](samples/).
