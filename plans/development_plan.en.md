# Shipkit development plan

[한국어](development_plan.md) · **English**

Updated 2026-12-24 · [Plan index](README.en.md) · [Completed phases](README.en.md#completed-phases) · [Comparison samples](README.en.md#comparison-samples)

## Current work

**Phase 33 · [Shipkit 0.1.0](../docs/14_release.en.md) quality and installation checks**. Check that older assets reopen, Studio and the CLI produce matching results and setup explains how to recover from errors.

| Step | Change and verification |
|---|---|
| 33-1 · Code review | Reject invalid direction counts, sheet grids and malformed slice coordinates before reuse. |
| 33-2 · First launch | Highlight a ready action and explain missing tools. Retry with the same inputs after the check succeeds. |
| 33-3 · Ships | Brighten hard-to-read Corsair numbers on dark hulls. Preserve emblems, bands, other faction colours and geometry. |
| 33-4 · Celestial bodies | Preserve legacy seeds alongside extended seeds for new 2D planets. Reduce fine banding at grazing angles and in soft ring shadows in 3D. |
| 33-5 · Sheets and slices | Skip palette matching on transparent padding and stabilize thin-edge normals. Check emission and sockets across top, oblique and stacked views. |
| 33-6 · Setup | Check virtual environment pip recovery, dependency diagnostics and portable Godot version selection. |
| 33-7 · Distribution | [Build and verify](../tests/package_release.py) the ZIP and checksum, then install in a fresh folder. Check [GitHub Releases](https://github.com/silbaram/shipkit/releases) for publication status. |

First-use observation, mobile hardware and listening tests are tracked separately below.

### Phase 32 record

Phase 32 verified installation and packaging with the first release candidate, `v0.1.0-rc.1`.

| Release preparation | Completion criteria |
|---|---|
| 32-4 · Studio guidance | [Implemented and verified on PC](../docs/12_studio_screen_guide.en.md#first-launch-and-tool-checks) |
| 32-5 · GitHub Actions | [Automated checks](../docs/09_quality.en.md#github-actions-checks) · [GitHub run history](https://github.com/silbaram/shipkit/actions/workflows/ci.yml) |
| 32-6 · Fresh installation test | Verified a fresh Windows install, standalone playback and updates to an existing game in Godot 4.7.2. |
| 32-7 · First release preparation | [Source ZIP and SHA-256 generation](../docs/10_dev_guide.en.md#build-a-source-release), setup and upgrade instructions, credits and known limitations completed. |

**32-7 · First release preparation completed.** The [packaging check](../tests/package_release.py) inspects the launchers, original notices and documentation links inside the ZIP. [Regression tests](../tests/test_release.py) cover missing notices, invalid paths, stray local files and collisions with previous builds. The installation check extracts the ZIP to a separate folder, tries 2D setup, upgrades to full setup, opens Studio, builds a ship and converts it with Godot.

**32-6 · Fresh installation test completed.** We cloned the repository from GitHub into a path containing Korean characters and spaces. On a PC with Python 3.13 and Node.js 24, we created the environment with `setup.cmd`, set the Godot 4.7.2 executable separately and installed ply2d 0.1.1. We verified `studio.cmd` and the first launch guide.

- The [Studio and CLI comparison](../tests/check_studio_workflow.py) covered changing seeds, rebuilding a saved ship, 16 top views, 32 oblique views, all 12 celestial types and a planetary system. Standalone renders matched the previews for forward, paused and reverse rotation.
- The [Godot scene check](../tests/check_studio_scene.py) placed seven assets together, replaced a planet in the battle example and restored it. We compared 3,040 socket positions across six fighters and battleships from all three factions. Switching to oblique sheets and back restored the original ship pixels.

**[32-5 · Automated checks](../.github/workflows/ci.yml)** · Ubuntu checks documentation and 2D logic without Blender. Windows covers installation, the full suite, ship classes, profile comparison and slice conversion. The first Windows run revealed a mismatch between short and long paths. We reproduced it and fixed sheet validation and layout saving.

**[32-4 · First launch and recovery](../docs/12_studio_screen_guide.en.md#first-launch-and-tool-checks) completed.** Studio offers paths for building ships, converting existing GLBs and making planets. It shares its checks with `doctor`. On Windows we reproduced a failure with an invalid Godot path, selected the working executable and rendered a planet PNG with the original seed 824. [First launch and retry tests](../tests/test_studio_start.py) · [Tool checks](../tests/test_doctor.py)

**[32-3 · Setup and environment checks](../docs/guide/README.en.md#setup) completed.** In a temporary Windows copy we ran `setup.cmd --2d` and pointed Shipkit at Godot 4. Without Blender, we converted an existing GLB to a four-direction sprite sheet and rendered a planet and its normal map. After running the full installer in the same folder, we confirmed an existing file survived, launched `studio.cmd`, and built and verified one fighter. [Regression tests](../tests/test_doctor.py)

### Previous work

**[32-2 · Game distribution and licenses](../docs/13_licenses.en.md)** · Shipkit exports asset-specific credits and shows attribution guidance in Studio. [Export tests](../tests/test_credits.py)

**32-1 · Protect standalone Godot projects.** `proto` and `bench` now stage builds and verify file ownership before refreshing an existing project. See [output folders](../docs/08_godot_projects.en.md#choosing-and-refreshing-the-output-folder) and [regression tests](../tests/test_project_publish.py).

**[Phase 31](31_studio_game.en.md) implementation and PC testing are complete.** The next check is [31-7 first-use observation](31_studio_game.en.md#31-7--integration-tests-and-first-use-observations). New ship classes and combat features remain on hold.

Use [Apply to game](../pixelplanets/README.en.md#run-a-standalone-example) to create a new example or connect to an existing project. Send a single planet directly from its result. Open **2D scene** to position and reorder multiple assets together.

| Completed Tasks | PC Validation Range |
|---|---|
| [31-3 a · New example](31_studio_game.en.md#31-3a--create-a-sample-game-with-one-planet) | Create a new example as a planet without editing the scene. The game runs even when you exit Studio and you don't have the original folder. |
| [31-3 b~c · 2D Scene Composition](31_studio_game.en.md#31-3b--place-and-replace-two-planets) | Replace only two planets. After storage/restore, location/order/rotation settings are maintained. |
| [31-4 Spacecraft and the Star System](31_studio_game.en.md#31-4--ships-and-star-systems) | Use the seat/slice stack/star system alone or in combination with other assets. |
| [31-5~6 · Application and recovery of existing games](31_studio_game.en.md#31-5--add-assets-to-godot) | Connect the creation scene once in an existing Godot 4 game. Re-apply to the same location and return to the previous state. |
| [31-7 · Validation](31_studio_game.en.md#31-7--integration-tests-and-first-use-observations) | Make sure that the game is running without the original, and that the user files are preserved. The actual first use observation is recorded separately. |

The first use observation and device-specific verification are tracked separately.

| What to check | Confirmation order and recording location |
|---|---|
| The first time. | Proceed with [15-6 24-7](#first-use-observations) and write the result in [Common Observing Table](24_studio_ux.en.md#first-use-observation-sheet). |
| Mobile devices and audio equipment | [Device testing](#device-tests) records the measurement environment and results. Check with [PC Check-out](#follow-up-checks). |

## First-use observations

- [] [15-6 Check usability](15_generator_usability.en.md#15-6--integration-tests-and-user-guide) · Observes whether the first person to write only sees [Quick start](../docs/guide/README.en.md#quick-start) and creates one, compares with other seeds, and finishes saving and reopening the selected ship. Record the duration and clogged points.
- [] [24-7 Check production flow](24_studio_ux.en.md#first-use-observation-sheet) · Compare 2D and export bundles for games of the selected spacecraft, position the planets and moons, and restore the saved results.

Perform the three tasks of 15-6 first and then proceed to the four tasks of 24-7. The table records whether the help was completed before or after, the time taken, the wrong target, and the blocked point. Automatic inspection time is not included in the observation results.

## Device tests

- [] **Mobile 100 ships Performance** · Repeat the basic `game` 30 species to place the 100. Record device, GPU, renderer, resolution, setting, and `far`, `mid`, `near`, `inside` four sections of FPS, average, P95 frame time, draw calls, and triangle count.
- [] **GLES3 Markings** · Move the camera with `frigate_01` and `carrier_02`'s left and right hull numbers and sentences. Record the reproduction conditions by distinguishing the shadow from the depth flicker and the direction of sunlight. Compared to [I saw it on PC.](archive/12_generator_expansion.en.md#color-and-marking).
- [] **Background and celestial body** · Moving the camera on mobile, it compares the brightness of the stars, identification of distant spacecraft, parallax and horizon of the planet, and the side of the ring to [PC Flight Screen](archive/30_planet_depth.en.md#compare-flight-screens).
- [] **Battle Performance** · Start and restart fleet battle on mobile, record frame time and memory changes during long battles.
- [] **Battle Sound** · Check the [Shots, hits, screams and distance attenuation](archive/21_combat_experience.en.md#21-6--weapon-audio-and-distance-attenuation) on real speakers and headphones. PC checked with a virtual audio device.

See also [Phase 12 PC Measurement Condition](archive/12_generator_expansion.en.md#device-tests) and [Phase 21 Battle Screen Measurement](archive/21_combat_experience.en.md#pc-performance-comparison). The Mobile renderer results and mobile device measurements of the PC are distinguished.

## Follow-up checks

- [Brightness by background](archive/16_celestial_detail.en.md#brightness-of-the-background-star) I checked the [The Five Points of PC](archive/22_pc_review.en.md#space-backdrop-and-light-checker). Recheck the same behavior on your mobile device.
- [Battle Performance](archive/22_ship_detail.en.md#pc-measurements) · Keep [Complete Inspection](archive/22_pc_review.en.md#long-term-combat-and-restart-checks) and [Initial measurement of command](archive/22_pc_review.en.md#improved-command-and-restart-performance) relative to PC. Check the frame time and memory of your mobile device separately.
- [Planetary perspective and lighting](archive/30_planet_depth.en.md#pc-measurement) · Compare the frame time of the starting, global, gas planets, and horizons at the same resolution and point. In PC, each scene was preheated with an 24 frame and measured by an 120 frame.

## Guiding principles

- `python shipkit.py build` Create a basic fleet in one line. First, use the ship class recipe JSON.
- In the same code and settings, the same seed creates the same spacecraft. Other seeds change the hull, rider, armament and component combinations while retaining the by-faction essential features. The combination may overlap some.
- By action The required components are managed by [Silhouette Token](../design_system/tokens/silhouettes.json), by ship class selection in [recipe](../shipkit/roles). The displacement width of the already identified fighter jets and Sovereign battleships is maintained by comparison.
- LOD, Textures, crashes, sockets, and Godot add-ons are replaced only when bugs, scan failures, or the actual game needs to be identified. Ensure compatibility with [Mobile Site](../docs/06_output_format.en.md) and existing bundles.
- Perform `check` and two profile builds, import, and repeat build comparisons based on [Factory Tour](../docs/09_quality.en.md) after implementation changes. When you change the shape, you also compare the same number and the post-view image.
- Similar candidates are compared by people and are not automatically re-elected. The subsequent functions of fleet battle and test flight are determined separately. Other engine support is pending until [Phase 9 Decision](archive/00_10_plan.en.md) completes the upgrade to Godot and the target engine is set.

## Progress log

- 2026-12-24 · Phase 33 verified 60 exports across three factions, ten classes and both profiles. Bevels changed firing arcs by 5–10° on three Corsair ships. Traverse limits matched. Across 240 headings on five ships, socket error peaked at 0.006318 pixels. We compared Studio and CLI outputs for all twelve body types and checked standalone scenes against previews for forward, paused and reverse rotation.

- 2026-12-23 Finished with [31-3~7 Implementation and Integration Verification](31_studio_game.en.md#pc-test-results). Independent execution, connection/replacement/recovery in the combat example copy, and comparison of the spacecraft Tab.
- 2026-12-23 Finished with [31-1~2 Implementation and PC Verification](31_studio_game.en.md#pc-test-results). The real-time rotation, stop and turn of the planet was confirmed on Godot.
- 2026-12-23 I wrote the [Phase 31 Plan](31_studio_game.en.md#implementation-sequence). Overrides the flow from the Studio result check to the 2D game application. The start scene and script of an existing game are managed by the user.
- 2026-12-23 · I checked up to [Phase 30 Planetary Perspective](archive/30_planet_depth.en.md) and kept [25~30 Step 3](README.en.md#completed-phases). [22~Phase 30 Recording](archive/22_30_plan.en.md#progress-log) to 2D, Studio, Fleet and Flight Screen Verification.
- Previous plans and histories are in [Log by Date](README.en.md#progress-log) and [Phase 15~21 Comprehensive Plan](archive/15_21_plan.en.md).

When you finish a step or change your priority, you leave a date, a decision, a related document, and a commit here.
