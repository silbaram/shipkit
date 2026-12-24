# Phase 15 · Generator quality and usability

[한국어](15_generator_usability.md) · **English**

2026-12-21 15-1~7 Implementation·Automatic verification completed · Missing first user observation · [Current plan](development_plan.en.md) · [14 Step Scan Results](archive/14_silhouettes_and_families.en.md#integrated-inspection-results) · [Comparison images](README.en.md#comparison-samples)

**The first person you're using creates a spaceship that you want, compares the seed by changing it, and allows you to take your favorite spaceship back.** Existing users continue to build the base fleet with one line of `python shipkit.py build`.

## User tasks

1. **Create First Time** · Open the Create screen and create one by default. Preview and save locations are visible.
2. **Find a different shape** · Faction and ship classes are fixed and only seed is changed. View the old and new spacecraft side by side at the same time.
3. **I like the spaceship.** · Keep the hull, change the mission variant or replace one compatible part. You can go back to your original form.
4. **Write a game** · Save the game files of the selected spaceship. In the next run, load the same settings and also create a high-quality model.

## Implementation sequence

| Workflow | Scope of Implementation | Completion judgment |
|---|---|---|
| [15-1](#15-1--build-one-ship-from-a-seed) | Seed Direct Designation and Output Protection · Completed | Relive your desired ship without counting numbers and preserve your existing fleet |
| [15-2](#15-2--first-generation-screen) | Korean Generation Screen · Done | JSON From ship class·faction·form selection without editing to first result confirmation |
| [15-3](#15-3--preview-and-compare) | Preview, Seed Navigation, Compare Two · Done | Identify the shape and equipment difference without losing a candidate |
| [15-4](#15-4--select-and-save-parts) | Restricted parts replacement, set storage·restore, export · finished | Change only the selected parts and reopen to reproduce the same result |
| [15-5](#15-5--reduce-repeated-silhouettes) | Frigate·miner·Sovereign fighter molding · Completed | The difference between the same action and ship class. |
| [15-6](#15-6--integration-tests-and-user-guide) | Validation from the first use to the game application · Automatic inspection completed | Check existing command/output compatibility, quality, and usage procedures |
| [15-7](#15-7--browse-seed-candidates) | Four seed candidates and a comparison of the target selection · Completed | Reuse, replace left and right, and save selected spacecraft |

Guides you through creating, comparing, storing and reheating a single sheet in [Quick start](../docs/guide/README.en.md#quick-start). We have compiled the [15-6 Test results](#15-6-test-results) and PC auto-check results and the remaining observations. [Seek seed candidate](#15-7--browse-seed-candidates) adds a procedure to check four at a time.

## 15-1 · Build one ship from a seed

Currently, base model `fighter_02` in [Numbering code](../shipkit/catalog.py) is seed 1, and `fighter_02` in `--variant all` is seed 0. [Full Build](../shipkit/export.py) cleans up a spaceship that was not created this time in the same output folder. When you test just one, the generator is responsible for calculating numbers and protecting existing results.

- [x] [Command line](../shipkit.py) shows the number of ships, file names, profiles, and storage locations before interpreting and creating ship classes, factions, and templates. Without loading Blender, [Common Choice Rules](../shipkit/catalog.py) was separated so that it could be called from the screen of 15-2.
- [x] `build --seed N` takes one integer starting from 0 and creates only the seed with the selected by ship class. `--variant all` creates all support formats for that seed. Do not model the spacecraft of the front number first.
- [x] The base model and single-format file numbers are `N + 1`, and the entire format is `N × 형식 수 + 형식 순번(1부터)`. Type seed, check balance After retry, identify the final seed and file number. The retryed spaceship is also reproduced as an input seed.
- [x] `--seed` is stored below `out/studio/seed-N/`. Repeat to append `-2`, `-3` to the working folder name. If the `--out` you specify already has a destination profile folder, it will stop before the build. Maintains full replacement and `--only` partial renewal.
- [x] Negative, unsupported formats, and simultaneous input of `--seed` and explicit `--only` · `--per-role` block files before writing and show the correct example.

### 15-1 Test results

```powershell
python shipkit.py build --roles fighter --look sovereign --variant all --seed 1 --preview
python shipkit.py build --roles frigate --seed 1 --profile game
python -m unittest discover -s tests
```

- Sovereign Seed 1 fighter `fighter_03` · `fighter_04` and frigate `frigate_07` to `frigate_12` contrasted with previous batch builds in both profiles. We also compared the base model with the wear and texture built-in blow type. GLB·blueprint·texture matched by bytes, except for `seconds` in the list.
- base model `frigate_02` Input 1 After retrying `frigate-1r1` It's out. You can re-create it with input 1. Seed 0 and 10 billion were also generated directly. `quality --rebuild all` 5 Output of dog bundles 20 Checking the dog failed. 0 Gunn.
- base model `check` 150 ships [Regression Test](../tests/test_seed.py) including testing. 21 The dog passed. We compared the 14 steps by exporting the default 30 ships back to the two profiles, and the 69 files per profile matched.
- Fixed an issue where Preview PNG was saved under the drive root when Windows specified a relative path. It was created twice with the same seed to preserve the previous results and confirmed that a preview is created next to GLB in each of the `game` and `hi` of the new working folder.

## 15-2 · First generation screen

- [x] Open [Tkinter Window](../shipkit/studio_ui.py) in `python shipkit.py studio`. Loads the GUI module only when the window is opened, and guides commands that produce the same result in an environment that is not available.
- [x] On the first screen, we have ship class, faction, mission variant, seed, and **Build one ship**. The default is one Vanguard fighter base model, seed 0, and `game`. High-quality output, wear, texture inclusion and storage positions are placed in additional settings.
- [x] Read only possible combinations in [Ship recipes](../shipkit/roles). Display the Korean name and short description, and indicate the changed item if the existing selection is invalid due to ship class change. The base model and the mission variant.
- [x] [Build](../shipkit/studio.py) runs as a separate process. It shows the creation, render, verification, completion status and cause of failure. Prevent duplicate execution and maintain the last success result and settings in case of cancellation or error.

**Acceptance criteria** · Open the window in the prepared environment and press the default once to see the first result. The 10 ship class and the list of all three actions match [Support List](../docs/04_roles.en.md#available-ship-families), and the existing command is executed without a window.

### 15-2 Test results

- On Tk 8.6 on Windows, I ran **Build one ship** by default. Vanguard Aircraft `fighter_01.glb` creation, launch, inspection, preview, and storage path indication. At the minimum window size 882×630, we have identified the Add settings and Restore settings from previous results button.
- In [Studio Test](../tests/test_studio.py), we compared the actual selection list with the recipe of 10 ship class and all three fractions. You can choose from base model 30 and mission variant 108. If you move the reconnaissance type from frigate to cruiser and switch to fighter, you will return to base model and show instructions.
- The base fighter and Sovereign miner probes (seed 1, high quality wear, built-in texture) were created from the screen and command line respectively. GLB, blueprint, and external textures matched in bytes, including Hangul and spaces. The list matched except for `seconds` and the preview PNG matched the image data. The base fighter also matched the output for the 14-stage game.
- Confirmed continuous click, cancel out of renders, close window during creation, save location crash, attempt render failure mockup and restore last success settings. I also checked the command line instructions when I couldn't load Tkinter. `check` 150 and 26 unit integration tests have been passed.
- Existing `--preview` 300px the Create Screen `--preview studio` Transparent Background 480px Display one shot. The first user’s direct usability assessment has not yet been conducted.

## 15-3 · Preview and compare

- [x] Use the existing [Renderer](../shipkit/rend.py) to show a shot first. The top view, side, and abdomen are created when requested and the existing images are reused. There is no additional cost to the existing `build`.
- [x] **Previous Seed**, **Next Seed**, **Random Seed** Maintain the selected ship class, faction, and formatting. Randomly selected values are also displayed and recorded as numbers. Don't go down the seed 0.
- [x] Leave one for **Pin for comparison** and compare it with other candidates. Apply the same camera and light to both spacecraft and display the battlefield, armament, and repositioned mounting positions. Distinguish between form comparison and actual size comparison.
- [x] Recent results allow you to reopen the previous ship and find the blueprint/output folder. The regenerative command shares [Existing Replay Code](../shipkit/quality.py). If you don't have a picture or original, you won't display the image of the previous spacecraft incorrectly.

**Acceptance criteria** · Navigate to Seed 0 → 1 → 2, compare 0 and 2, and return to 1. Do not run the build when you see the remaining results again. See also the comparison that only changed the mission variant in the same series seed.

### 15-3 Test results

- In Windows, we fixed the Vanguard fighter base model seed 0 and moved to 1 and 2. 0 and 2 are compared in the same direction. I opened 1 with the previous button and returned to 2 in recent results to confirm that the child process does not start when I look at the existing point of view again.
- **Type Comparison**matches each spacecraft on the screen, and**Actual size** matches the scale of the orthogonal camera. In the two fighters of the battlefield 7.4m and 6.6m, one wingtip-mounted position was different. The interception and impact of the Sovereign fighter seed 2 had the same length of 5.2 m, with a laser socket of 3 and 4, respectively. Compare abdominal and wingtip together.
- The camera was positioned at the center of the hull so that the rider could not be cut off from the side, and the lights were added to the lower part to distinguish the armament of the abdomen. I checked the main window and the 950×645 window. If you delete a preview, only one chapter is created on that GLB and [Test](../tests/test_studio.py) has been checked to erase the wrong comparison image when you delete the original.
- The most recent list is up to 20. When the window is reopened, it reads the default storage location and if you select a folder for another storage location, it reads it. The fixed spacecraft and the current point of view are unlocked when the window is closed. **Copy Command** shares the quality check with [Regenerative rules](../shipkit/catalog.py) and creates a new task with `--seed`.
- `check` 150 and 29 unit integration tests have been passed. The 4 `quality --rebuild all` test compared to the screen did not fail. The fighter and frigate seed 1, which was previewed, were re-released in two profiles and contrasted with the 15-1. The 11 files per profile were the same, and the list matched except for `seconds`. The first user observation check was left on 15-6.

## 15-4 · Select and save parts

- [x] The first part replacement is the standard axis drill of base model [miner](../shipkit/roles/miner.json) and the tilt arm length of Vanguard [fighter](../shipkit/roles/fighter.json). Currently, recipe displays only the candidates allowed in that place and provides **Restore with Auto Select**.
- [x] Duplicate the original and replace only the selected place. Do not re-draw other armament, jockey, hull ratio, paint and hull numbers. The location of the connected equipment is calculated according to the new parts. If the junction/firing arc/budget test fails, the source is maintained and the cause is displayed.
- [x] In the Save settings, leave the input seed, action·ship class·form, wear, manual selection and generator version. Do not modify the original recipe. When you reopen the settings, it will tell you the missing part or version difference, and it will also allow you to read the existing blueprint.
- [x] Only one selected folder is exported to `game` or `hi` separately. The shared texture scheme copies the required files together, and if you want a GLB file, use the existing `--embed-textures`. Keeps blueprint and `fleet.json` of that profile.

**Acceptance criteria** · Replace parts → Save → Exit → Load → Recreate with the same profile. In the same code, configuration, and bpy versions, GLB · blueprint · textures are matched in bytes, and `fleet.json` is compared except for `seconds`. Manual selection also needs to be reproduced by `quality --rebuild`.

### 15-4 Test results

- Vanguard base model The fighter seed 0 `R0` has a short slant arm instead of a long slant arm. Maintained a full-length 7.4 m and an autocannon 3, while the wingspan was reduced from 7.91 m to 6.36 m. The Corsair base model miner seed 1 retains the retry result of `miner-1r1`, and only the standard drill of `F3` is changed to a longitudinal drill. In both profiles, the blueprint content was the same except for one part and a manual selection record.
- [Studio](../shipkit/studio_ui.py) saved the settings by selecting the parts and exited the program. In the new Python process, we opened the settings to create the same fighter. GLB·Blueprint·Shared Texture 7 files matched, and the list excludes only `seconds`. The original preservation was confirmed with [Regression Test](../tests/test_studio_files.py) when inputting the existing blueprint, version differences and missing parts, and failure to join, fire arc, and budget.
- With [Export one ship](../shipkit/studio_files.py), we created two bundles of game-like and high-quality built-in textures in separate folders. Both the 4 profiles and the exported 2 models did not fail with `quality --rebuild all`.
- `check` 150 and 37 unit integration tests have been passed. The 21 files per profile were matched against the previous batch build of the fighter/miner base model 6, which was manually selected. All 30 ships and 108 ships mission variants are validated in 15-6.

## 15-5 · Reduce repeated silhouettes

Based on [14 step base model 210 ships](samples/phase14_other.json) and [New Mission Variant Comparison](archive/14_silhouettes_and_families.en.md#14-4--mission-specific-carrier-decks-and-hangars). The numbers below are for observation. The creation rule applies to all seeds in the same condition.

| Destination | Checked issues | Change to test first. |
|---|---|---|
| Primary Frigate | Variant 19 pairs of Sovereign 11 pairs. Sovereign 09 · 30, Vanguard 07 · 28 are the same pair of equipment | The ratio of the length of the rider to the stern, the front position and engine spacing of the side supports |
| Primary Miner | Corsair 7 pair among similar candidate 10 pairs. Vanguard 01 · 25 overlaps top view 98.3% and side 97.3% | Drill Exposure Length, Ore Height and Spacing, Auxiliary Boom and Placement of Cutting Arm |
| Sovereign Fighters | In the series seed 0, the interception and strike sides overlap 98.8% | Maintain a common rider and arm, adjust the lower end and mounting position of the hit pod |

- [x] Maintain essential features of ship class and faction. The new dimension uses an independent random number to ensure that the machine selection and paint order are not changed.
- [x] The base model compares 300 ships and 4,350 pairs, such as the Phase 14. Candidate criteria are maintained at 48 pixel top view, 90% or higher on each side, and 70% or higher on the equipment match rate. There is no automatic re-examination to reduce the number of candidates.
- [x] frigate 19 Pair and miner 10 Reduce the pair by one and the same fraction top view of both ship classes. P95 Aim to not get worse. They differ in terms of reciprocity and reciprocity.
- [x] Sovereign fighter lowers the two-form side overlap rate maximum in Seed 0~2. Other forms of the same series are excluded from the general candidate tally, so they compare the non-chromatic side with the abdomen separately. Additional seed 3~9 also checks for effects and side effects.

### 15-5 Test results

Compare [Phase 14 210 ships](samples/phase14_other.json) and [15-5 Result](samples/phase15_other.json). The frigate and miner 60 were remade, while the other ship class 150 and [Separate 90 ships](samples/phase14_sample.json) were retested with the 14-level game GLB. 48 pixel top view and side 90% or higher and 70% or higher. Bottom P95 Same ship class as well. 135 Doodles 95 The fourth percentile.

| base model | Similar Candidates | Keep | New | Dismiss | Top P95 | Side P95 |
|---|---|---|---|---|---|---|
| frigate | 19 → 1 | 0 | 1 | 19 | 97.16 → 87.65% | 95.58 → 91.46% |
| miner | 10 → 0 | 0 | 0 | 10 | 95.57 → 87.62% | 92.62 → 88.59% |
| All 300 ships· 4,350 pairs | 51 → 23 | 22 | 1 | 29 | — | — |

- [Hull and Equipment Dimensions](../docs/03_parts_and_recipes.en.md) is written in base model `shape`. Vanguard, Corsair, and Sovereign are both ship classes with lower top view and side P95. The top view overlap rate of the same frigate is Sovereign 09 · 30 is 96.0 → 63.2%, Vanguard 07 · 28. 98.1 It was down to 68.9%. Vanguard miner 01 · 25 is the top view 98.3 → 87.5%, side 97.3 → 93.0%.
- The new candidate is only the **Vanguard frigate 16 ·25** directly with the engine on a wide stern. Top view 90.28%, Side 90.67%, and Equipment 100%. By changing the length of the stern support, Vanguard top view P95 was lowered from 90.55% to 89.70% on the first attempt. There were no exceptions or re-examinations to avoid this pair.
- The spacecraft whose final seed was changed with the existing generation inspections are frigate 08 (`7r1 → 7`) and 17 (`16r3 → 16r2`). This is also the 19 → 1 pair in the 28 shell minus these two. The remaining 58 blueprints matched the previous one, except for `shape`. All measurements of the 90 ships bundle were consistent with the previous one.

#### Sovereign fighter

I shared an arm with the jockey, and I lowered the hitting laser pod to the slant foot. Before and after the change, we created 20 models for the game, and compared the sides of the same seed interception and strike.

| Family Seeds | 0 | 1 | 2 | 3~9 Scope |
|---|---|---|---|---|
| Before Change | 98.8% | 93.9% | 80.5% | 86.6~96.7% |
| After the change | 69.5% | 57.8% | 58.2% | 37.2~59.8% |

- Both 10 pairs have lower lateral overlap rates. On the non-coloured side, you can see a step under the pod, and on the abdomen it is distinguished by a short barrel and a central fixation. The top view still overlaps with 90.3~94.1%. The Interceptive GLB 10 is intact, and the Strike type is pedestaled, increasing the height by 0.17~0.67 m, and the Game LOD0 by 24 triangles. The weapon socket retained an interceptor 3 and a batting 4.
- [General Similarity Candidate Count](../docs/09_quality.en.md#generation-quality-report) excludes other mission variants of the same seed. Similarities remain between the different jets of the same mission variant.

#### Reproduce the checks

- After the basic 300 `check` and pedestal adjustment, the frigate 30 ships retested, the Sovereign fighter series 20 ships, and the test 41 were passed. In 300 base model and `quality` fighter plane 20, there was no failure to interfere with the missing shape, overlap, and specimen angle. Quality inspection does not guarantee all successive angles.
- The base 30 is made of `game` and `hi`, and each one has been imported. 14 Step by step, both profiles have the same number of frigate·miner 6 Only ships has changed. The Corsair miner seed 1's manual longitudinal drill kept the final seed `miner-1r1` in dimension on both profiles and succeeded in sole reproduction with the high-quality output of the Sovereign strike type seed 0.
- Local results are in `out/phase15/shape/`. `review/index.html` is the base model 210, `review_shapes/index.html` is the 90, and `review_fighter/index.html` is the fighter 20. `hulls.png`, `sovereign.png`, `fighter-all.png` are comparison tables that render the actual GLB colorless.

To create a whole new one, set the output path in [Phase 14 Reproduction Procedure](archive/14_silhouettes_and_families.en.md#redo) separately, and check the base model 210 ships and Sovereign series as shown below.

```powershell
python shipkit.py build --roles fighter,corvette,frigate,destroyer,cruiser,battleship,miner --per-role 30 --profile game --out out/phase15/repeat/other
python shipkit.py quality out/phase15/repeat/other/game --baseline plans/samples/phase14_other.json --out out/phase15/repeat/review
python shipkit.py build --roles fighter --variant all --look sovereign --per-role 10 --profile game --out out/phase15/repeat/fighter
python shipkit.py quality out/phase15/repeat/fighter/game --out out/phase15/repeat/review_fighter
```

## 15-6 · Integration tests and user guide

| Check | Purpose |
|---|---|
| First Used | The first person you're using sees a quick start guide, creates one, compares different seeds, and completes the selected spaceship storage and re-heating. Record the time required and block points and reveal whether the actual user is verified. |
| Failed Recovery | English·blank path, duplicate name, invalid input, render failure, and file with user separately will be preserved in case of cancelling the operation. |
| Existing Actions | In 15-1~4, the default 30 ships that string new features match the 14 steps. The intended shape change of 15-5 is recorded separately. `--only`Keeps the file number of both profiles, `--variant all`, `--wear`. |
| Create Quality | Checks the basic 300 ships, wear mission variant 216 ships. Contrast [90 ships](samples/phase14_sample.json) and [210 ships](samples/phase14_other.json) respectively, and the actual geometry overlap, missing required features, failure to join, and Turret interference at the sample angle must be 0. |
| Output·Regeneration | Build and re-import the basic 30 and the family 108 in `game` and `hi`. Contrast direct seed assignment, part replacement, and configuration restoration cases with a single reproduction. The fire arc between profiles is inspected separately according to [Mobile Site](../docs/06_output_format.en.md). |
| Applying Games | Godot imports the game's 138 and the edited representative model to check the material, marking, and turret aiming. Mobile 100 ships and GLES3 are managed separately by [Device testing](development_plan.en.md#device-tests). |

- [x] Reuse the [Phase 14 Reproduction Procedure](archive/14_silhouettes_and_families.en.md#redo). The results are stored in `out/phase15/` and maintained in the 14 step source and the reference JSON.
- [x] Add support for seed and file numbers, input errors, reciprocal settings, part change scope, and existing file protection for unit tests. Run with `python -m unittest discover -s tests`.
- [x] First, we will introduce the process of creating and saving and restoring one in [User guide](../docs/guide/README.en.md), and update [Factory Tour](../docs/09_quality.en.md), [Mobile Site](../docs/06_output_format.en.md), and [Factory Tour](../design_system/02_factions.en.md) to match the implementation results. Measurement results and unverified items are left in this document and in [Progress log](archive/15_21_plan.en.md#2026-12-21).

In this step, we will use the existing 10 ship class and all three actions. The new ship class·faction, the free-range 3D editor, the Battle feature extension and other game engine integrations are targeted for follow-up review.

### 15-6 Test results

2026-12-21 Checked with Python 3.13.17, bpy 5.3.1, Godot 4.7.2 on Windows. Code and PC auto-validation completed. This is **The first use of real users is premature.**. The mobile 100 and GLES3 markings are left on the [Device testing](development_plan.en.md#device-tests).

#### First use and error recovery

The order of [Quick start](../docs/guide/README.en.md#quick-start) was executed automatically in the Tk window. Buttons and point-of-view changes used the actual creation/render process and injected a test path into the file dialog. I measured it once in a new working folder with Hangul and spaces.

| Course | Time required |
|---|---|
| Open windows and create basic fighter seed 0 | 4.56 sec |
| Fixed Criteria and Next Seed 1 Generation | 4.28 sec |
| Compare with two top view renders | 2.54 sec |
| Save settings | 0.04 sec |
| Restart windows and open settings | 0.22 sec |
| Same design regeneration | 4.55 sec |

That's 16.2 seconds. Other batch tests were also running and did not include guided reading, selection, and input times. I checked the top view of the two spacecraft, saved the right one, and reopened the window. The GLB ·blueprint · textures in the new folder matched the previous result in bytes, and the list excluded only `seconds`.

- If the point-of-view render of the new spacecraft is interrupted during the comparison, the preview has fixed the issue of rain. Maintain a four-wire preview of the two spacecraft while creating the requested angle. The original spacecraft and memo were also preserved in the name of the cancellation/render failure/duplicate log.
- An `--only` with only spaces or commas could lead to a full set replacement. It will be rejected before writing empty items, out-of-range numbers, duplicate ship classes, and quantities below 0. Incorrect settings, the output folder being used and JSON of the same name, not the configuration file, are also protected.
- In real-world observations, the first person to look at the guide compares the two and then saves the settings of the desired spacecraft and checks to see if they are reopened. Record completion time, stop button, and help points separated from auto-run.

#### Generation and output

| Check | Result |
|---|---|
| Regression checking | [Seeds and Numbers](../tests/test_seed.py)Pass [Studio](../tests/test_studio.py), [Settings and Editing](../tests/test_studio_files.py), [Assembly and Output](../tests/test_quality.py), 45 |
| The base model 300 | Pass `check` 300/300 with the current generator. Retry 94 times, allowable specific type 2 ships, less weaponry than requested spaceship 25 ships, and less than a triangular target lower 40 ships. [15-5](#15-5-test-results)'s existing game GLB 210 and 90's `quality` were re-launched to compare to the 14 level sample. 4,350 pair of similar candidates 23 pair, scan failed 0 case |
| Wear 216 | Each action seed 0 · 1 was created with `--wear --variant all` in 36 format. Re-import for games and pass `check` · `quality` 216/216. missing armament, duplication of actual shape, missing essential features, failure to join, Turret interference of sample angle 0 gun |
| Basic/sequence 138 ships | We've built two new profiles: base model 30 and by action 36. GLB 276 Re-import and quality inspection pass. In both profiles, the base model matches 15-5 and 69 files respectively. The list is time-out only. |
| Change Range | 15-1 The batch build and the 14-level default bundle matched both profiles. 15-4 See also base model. 6 It's a scale-like result. By contrasting the current output with the 14 step, only the default frigate·miner each 3 ships and the series Sovereign `fighter_02` have been changed. The file number and the mission variant sequence were kept. |
| Partial Regeneration | From Sovereign fighter `--variant all --wear --per-role 2` to `--only fighter_04`, only the seed 1's battalion has been remade. The entire 8 of the two profiles had separate notes. |
| Single Reproduction | A series of 18s and editing 4s, one seed 1 restored to storage settings, passed through `quality --rebuild`. Manual editing is a short arm of the Vanguard fighter and a longitudinal drill of the Corsair miner. |
| [Compare Profiles](../tests/check_profiles.py) | 138 and 2 design, electric power, socket, and mechanical rotation limits were matched. The Turret field of view of the 19 ships 20 differed from the 5~10° according to the chamfer. Both have passed at least 90°. Use the `fleet.json` you created with each model. |
| Godot PC Headless | I brought 138 for games, 2 for editing, and 140 for total. 140 Hull color·marking material·Texture·UV check, Turret 297 limit rotation 67, Firing arc aiming 2,154 and stopping position return error 0 cases. The GLB exported to Blender was rendered and also identified the representative hull number `FF-382`, `3142`, `33`, and `291`. |

#### Retest procedure

When you open `out/phase15/integration/index.html` locally, you can see by fraction frigate and the two renders you edited, as well as the reports and logs by inspection in one place. `out/` is not included in storage.

- The resulting folder is `out/phase15/integration/`. `review_shapes/` and `review_other/` are the base model samples, `base/review/` are the default two profiles, `family/<세력>/review/` and `wear/<세력>/review/` are mission variants, and `edits/<함종>/review/` are the editing results. Check `index.html` and `issues.csv` of each folder.
- In [14 Step Procedure](archive/14_silhouettes_and_families.en.md#redo), the base model is replaced by [90 ships](samples/phase14_sample.json) and [210 ships](samples/phase14_other.json). wear runs `build --profile game` after `quality` with the same choice as `check`.
- Below is the command to read existing local results. `python` uses the environment where bpy is installed, and `godot` can be replaced with a local executable path.

```powershell
$r = 'out/phase15/integration'
python -m unittest discover -s tests
python tests/check_profiles.py "$r/base" "$r/family/vanguard" "$r/family/corsair" "$r/family/sovereign" "$r/edits/fighter" "$r/edits/miner"
$packs = @('res://ships/game', 'res://ships/vanguard', 'res://ships/corsair', 'res://ships/sovereign', 'res://ships/edit-fighter', 'res://ships/edit-miner')
godot --headless --path "$r/bench" --script res://check_paint.gd -- $packs
godot --headless --path "$r/bench" --script res://check_aim.gd -- $packs
```

## 15-7 · Browse seed candidates

We've added [Studio on Candidate Screen](../shipkit/studio_gallery.py) so we can look at the shape of multiple candidates and pick the one we want. Compare four ships from the start seed according to [Instructions](../docs/guide/README.en.md#preview-four-seeds).

- [x] Change only the seed and keep the rest of the selection and job position. Check the GLB · blueprint · texture of recent results, and do not recreate the model when there is only a four-wire preview.
- [x] Create one at a time. If cancelled, the spacecraft remains and can only be re-tried for incomplete or failed candidates. Maintain the original and fixed spacecraft until you confirm your choice.
- [x] Open one or choose two to compare. Change the settings and export targets to the right ship when replacing left and right. In the same mounting parts, you can also see an increase in overall length, width and height.

### 15-7 Test results

- It took about 10 seconds to open the candidate of the Vanguard base fighter seed 0~3 for the first time, and about 1 seconds to reopen the same four ships. Measured once in development PC. We compared the seed 0 and 2 and replaced the left and right to see if the seed 0's settings and models were saved.
- The GLB ·blueprint ·texture and list of candidate 4 matches the batch generation of existing games. Except for the time on the list. The 8 fighter files of both profiles have been brought back and passed quality checks. The Corsair miner seed 1~4 retained the long-axle drill and wear settings, and both 4 ships matched the sole regeneration results.
- `check` of the base model 30 and 48 of the test were passed. I have checked the placement and comparison screen in the 950×645 and 1180×780 windows. Local screen examples are `out/phase15/explore/gallery.png`, `miner.png`, and `pair.png`. New user observations and mobile validation are separate.
