# Phase 24 · Improving the Shipkit Studio workflow

[한국어](24_studio_ux.md) · **English**

2026-12-23 Renewal · 24-1~24-7 implementation and PC verification completed · [First use observation waiting](#first-use-observation-sheet) · [Current plan](development_plan.en.md) · [Phase 23 Integration Results](archive/23_pixelplanets.en.md) · [Plan index](README.en.md)

**Replace the selected spacecraft with 2D to compare it to the original, place the moon with the planet, and then continue the task in the next run.** At first, the 3D spacecraft screen opens like it used to. If you want to create a celestial body, you don't need to create a spaceship first.

## Usability issues and goals

| Task | Actions identified in step 23 | What to do in step 24 |
|---|---|---|
| Switch production screen | When [Pixel Creation Window](../shipkit/studio_views/pixel.py) opens, you cannot manipulate the default window. | In the same window, even if you move between the ship and the celestial body, there is an input, a selected result, and a spaceship to compare. |
| Check the conversion results | You only see the first column of the sheet. [Spaceship Comparison](../shipkit/studio_ui.py) targets two 3D results. | View 3D top view and 2D directional images of the same spacecraft side by side, and the celestial body sheet plays by size. |
| Celestial body compilation | You need to export the picture from [Godot Editor](../pixelplanets/GUI/GUI.gd) and close the window to return to Studio. | The default adjustment ends in Studio, and the detailed edits are applied or canceled without exporting the file. |
| Star System Configuration | In [Command line](../shipkit/commands/pixel.py), enter the celestial body name and the orbital motion target directly. | Add, modify, and remove stars, planets, and moons by viewing their connections and orbits. |
| Recovery after failure | [Phase 23 Review](archive/23_pixelplanets.en.md#phase-24-review) has been modified to maintain the final success result in case of failure. When you close the pixel window while you're working, you still get a beep. | You can cancel/retry, and open a separate record of the last successful result and failure. |

## Implementation sequence

| Phase | Task | Acceptance criteria |
|---|---|---|
| [24-1](#24-1--keep-selections-across-tabs) Complete | Switch between tasks and keep selections | It's clear which spacecraft you're going to convert after you've modified the seed, and then go through the other screen. |
| [24-2](#24-2--job-status-and-error-recovery) Complete | Recovery of executables and errors | Cancel/fail, enter and execute again with the last success result. |
| [24-3](#24-3--compare-3d-ships-with-2d-sprites) Complete | Comparison of 3D and 2D | Look at the selected orientation, paint, emission, and socket without re-creating it. |
| [24-4](#24-4--edit-and-animate-celestial-bodies) Complete | Celestial Body Editing and Playback | Edit colors and layers, resize frames and outputs to see the results. |
| [24-5](#24-5--edit-a-2d-star-system) Complete | Edit a 2D star system | Create, save, and reopen stars, planets, and moons without inputting commands. |
| [24-6](#24-6--save-and-reopen-results) Complete | Save and reopen | Studio After a restart, find the desired result, and move the required files to the game folder. |
| [24-7](#24-7--integration-tests-and-first-use-observations) PC Completed verification · Waiting for observation | Integrated verification and first use observation | Record the difference between existing 3D operations, automatic inspection of new production flows, and observation of actual use. |

### 24-1 · Keep selections across tabs

- [x] [Studio](../shipkit/studio_ui.py) Switch **3D model**, **2D conversion**and**Celestial bodies**of the spacecraft in one window. 24-5 to**2D star system** also connected.
- [x] Divided [celestial body input screen with spaceship](../shipkit/studio_views/pixel.py) and separated [Run Tasks](../shipkit/pixels/jobs.py) and [Read the sheet](../shipkit/pixels/sprite_sheet.py). Maintains on-screen input, output position and final success results.
- [x] **Settings in Input**I have **Selected Generation Results**and**Fixed results for comparison**. Displays the GLB you want to convert with the hull number·faction·seed. You can also select External GLB to return to **Use selected ship**.
- [x] I checked the main button and status on 950×645. Even if the input space has a cursor, it will switch to `Ctrl+1` · `Ctrl+2` · `Ctrl+3`.

**First Argument Inspection** · Fix the fighter of Seed 0 and make the fighter of Seed 1. Change the input only to 2, then enter seed 21 in the celestial body and return to the ship. The fixed spacecraft must be 0, 1 for conversion, and 2 for inanimate input. If you go back to the celestial body, 21 remains. If Blender or Godot is executed with conversion alone, it fails.

**2026-12-23 Windows Scan Results**

- Two Vanguard fighter jets were produced to identify the fixed hull number 33 (seed 0), selected hull number 75 (seed 1, `fighter_02.glb`), input 2, and celestial body 21. The new process call in [Check Conversion](../tests/test_studio.py) during the transition was 0.
- The selected spacecraft and the external GLB are converted to the 7 direction respectively. Celestial body exported Terran Wet to 48 · 96 px normal map bundle and 96 px real-time scene. If you fail or close the editor without saving it, the previous success results are retained.
- Full automatic inspection 149 has been passed. After adjusting the Restore Settings button to show even in long ship class names, Studio scan 7 cases and the actual conversion/export passed again.
- `check --per-role 3` Passed 30 ships and 3 faction fighter `game` · `hi` re-import 6. The fighter GLB 6 was the same as the result before embarking on stage 24 and up to the byte. There was no difference in comparing profiles and building `fighter_02` iterations on both profiles.

Locks the transition while running or comparing four seed candidates. After you restart Studio, open the result in the most recent operation of [24-6](#24-6--save-and-reopen-results).

### 24-2 · Job status and error recovery

- [x] 3D and Pixel work with [Common Execution Processing](../shipkit/studio_jobs.py) and [Show Status](../shipkit/studio_views/tasks.py). Shows the step and elapsed time, and displays the current number of moves and the total number of sizes when creating a celestial body of multiple sizes.
- [x] Only check [Godot·NumPy·Pillow](../shipkit/pixels/engine.py) for required tasks. Provides **Retry**with Korean guidance on missing files, wrong size, storage permission error and the original record can be read on**Details**.
- [x] Block duplicate execution. When you cancel or close a window, you end the subprocess that the task started through an [The Windows Job Object](../shipkit/studio_winjob.py) or POSIX process group.
- [x] Retain existing results in case of cancellation/failure. Unverified 3D builds are excluded from recent results. [Studio](../shipkit/studio_ui.py) and [Pixel Screen](../shipkit/studio_views/pixel.py) ignore responses from the current operation and other executions.

**2026-12-23 Windows Scan Results**

- Passed the full automatic inspection 156. I checked [Scan Screen](../tests/test_studio.py) to block duplicate execution, ignore late responses from previous tasks, error instructions and detailed history, and retry after cancellation.
- During the actual celestial body render, close the **_Other Organiser** and Studio windows respectively. In both cases, the Godot process was shut down and the separately run Godot for inspection continued to run. [Process Inspection](../tests/test_studio_jobs.py) also verifies the isolation of other tasks that were performed immediately after the start, before the acceptance of the results, and at the same time.
- 48· After creating 96 px result, cancel the next render to keep the previous preview. We modified the size to 96 px and retryed it to create a normal map-included bundle. Godot Even if the route is wrong, we have a real-time scene.
- With Python `-S`, we created regular celestial body bundles and real-time scenes with the exception of additional packages. Only normal map and ship conversion showed the installation instructions for NumPy ·Pillow.
- Confirmed flight creation cancellation and retry, two top view renders, 16-direction sheet conversion. `check --per-role 3` 30 ships, `game` · `hi` Re-import 6 cases, profile comparison and `fighter_02` repeat build has been passed. All of the GLB 6 fighters matched up to the 24-1 result and byte.

Task history and unfinished files can be left in the folder of that execution. The settings you want to keep in the detail editor are left with **Apply to Studio**and then**Save settings**.

### 24-3 · Compare 3D ships with 2D sprites

- [x] Compare the two **3D model**'s and **2D conversion**'s [Compare one ship](../shipkit/studio_views/ship_preview.py). If the top view of the selected spacecraft is not reused, **Creating a Top View** will be requested. External GLB also converts without a top view.
- [x] Read direction count, column count and cell size from [sheet metadata](../shipkit/pixels/sprite_sheet.py). Support previous and next frame, autoplay, actual size, zoom up to 16× and drag to pan.
- [x] Switch colors, normal, emission, and view weapons, engines, and lighting sockets. 3D The top view matches the 0° by turning the 180° only on the comparison screen. 2D The direction increases clockwise from right, and the socket follows [The rules of the game](../pixelplanets/tools/godot/ship_sprite.gd).
- [x] In [Studio Check](../tests/test_studio.py), 1 · 10 · 16 direction, skip blanks, keep previous results in case of sheet verification failure, check the same name of different folder GLB classification and additional render protection.

**2026-12-23 Windows Scan Results**

- The Real Transformation 1 · 10 · 16 Color of direction sheet·Normal·emission gun 81 Read columns in original size PNG Contrasted in pixels. Godot The maximum error of the socket coordinates 272 compared to `turn_point()` in 4.7.2 was less than 0.000003 px.
- We converted the Corsair fighter without the top view to the 10 direction and then created only the top view. 3D The time and choice of the screen was maintained. In 950×645, we checked the left and right arrow keys, space bar, 16 spaceship zoom and drag, and socket name display. The new process call during orientation, magnification, and layer switching was 0.
- Full automatic inspection 159 gun, `check --per-role 3` 30 ships and `game` · `hi` GLB re-import 6 gun of all three actions fighter made in the previous stage.

### 24-4 · Edit and animate celestial bodies

- [x] Adjust Studio to [Color·Layer](../shipkit/studio_views/planet_palette.py) with type, seed, and size. If you use [Celestial Body List](../shipkit/pixels/planet_catalog.json) and [Check spec](../shipkit/pixels/spec.py) and change the type, delete the previous type of dedicated settings.
- [x] Keep the input required for **Sprite sheets**and**Live backdrop** separately. In [Play Sheet](../shipkit/studio_views/planet_preview.py), check the resizing, playback and pause, previous and next columns and FPS. The live backdrop specifies the diameter and rotation period.
- [x] [Advanced editor](../pixelplanets/GUI/GUI.gd)'s **Apply to Studio**reflects only valid settings.**Cancel**or Close Window preserves existing input. PNG, GIF, and**Open Editor File** sheets exported separately.
- [x] We have verified the conversion of 12 species from [Scan Screen](../tests/test_studio.py) and [Godot Check](../pixelplanets/tools/tests/editor_check.gd), the normal map limit of stars, seed, color, layer, size list and frame setting.

**2026-12-23 Windows Scan Results**

- 950×645 On Studio, we built the ring planet 32 · 64 px with a normal map. The actual column size is 96 · 192 px. 7.5 FPSPlay, 4 column, size-by-size 9 frame, and make sure that all 18 columns match the original PNG pixel.
- Godot Apply settings without saving images in 4.7.2, clear after saving PNG, and close windows after saving PNG respectively. The independent editor checked the 12 configuration and PNG · GIF · sheet output.
- In a separate Godot project, the celestial body of the diameter 512 px stopped during the 60 frame with rotation period 0. Cycle 120 In seconds, 30 Turned 1 4 in the opposite direction for a second.
- Full automatic inspection 165 gun, `check --per-role 3` 30 ships and 24-1 all three action fighter `game` · `hi` GLB retake Passed the 6.

### 24-5 · Edit a 2D star system

- [x] [2D star system](../shipkit/studio_views/system.py) provides new and open existing folders. Center the star or black hole, select the orbital motion target from the list, and add the current celestial body or saved specification.
- [x] Show the hierarchy list and [Preview Orbit](../shipkit/studio_views/orbit_preview.py) together. The radius and diameter are pixels, the period is seconds, and the phase is roadways. Stop and reverse turn to match with [Godot Orbital motion.](../pixelplanets/tools/godot/orbit.gd).
- [x] Share [Orbital Motion Relationship Test](../shipkit/pixels/orbits.py) and [Save Code](../shipkit/pixels/systems.py) with CLI. Orbital overlapping warning, parental rotation, name collision, moon-remaining planet deletion, and 3D star system opening are blocked before saving. After showing the target and its effects, check it.
- [x] Build a star → planet → moon hierarchy from [sample specifications](../pixelplanets/examples/system). The moon should follow its planet when the planet’s orbital radius changes. Save, inspect through the CLI, edit there and reopen the result in Studio.

**2026-12-23 Windows Scan Results**

- 950×645In, 1080×710, 1180×780, we checked the screen transition and its running status. Moving to `Ctrl+4` and passing through the celestial body screen, the radii was retained.
- In the path with Hangul and spaces, we saved examples, Celestial body screen Earth, and JSON file Moon. When changing the Earth radius from 200 px to 260 px, the sheet was reused without a new render. View the save results with CLI, fix them with radius 275 px, cycle 0, and reopen them in Studio.
- In a separate Godot 4.7.2 project, we compared the Earth and Moon coordinates 60 in a static, forward, and reverse scenario. The difference between the preview and the actual node was less than 0.000032 px.
- Canceling a [build job](../shipkit/studio_system.py) while adding a ringed planet left all 24 existing timestamps intact and removed the temporary folder. Retrying added the planet successfully, then we removed it. [UI tests](../tests/test_studio.py) confirmed detection of external changes, cancellation of deletion and preservation of user-added files.
- Full automatic inspection passed 169 gun and `check --per-role 3` 30 ships. 24-1 All three fractions. `game` · `hi` fighter GLB 6 The dog passed the test.

### 24-6 · Save and reopen results

- [x] **Save settings**, **Open result folder**, **Export game bundle** Displays what each of them deals with. In [Recent work](../shipkit/studio_views/results.py), check the job type, name, seed, or source GLB, storage path.
- [x] Separate [Recent History](../shipkit/studio_results.py) from [Game Files](../shipkit/pixels/delivery.py), which is used only in Studio. Maintains existing 3D settings, celestial body specifications, 2D star system and 3D background file formats.
- [x] If the original has been moved after a restart, this will allow you to reconnect. A sheet that has already been created must be open without the original. If you export with the same name, save it to a new folder with the number.
- [x] Re-open and export from Hangul·blank path. Move only the resulting folder to the new Godot project and run the sheet, real-time celestial body, star system and spacecraft.

**2026-12-23 Windows Scan Results**

- The 3D model·cosmic seat·celestial body seat·live backdrop·star system was opened in the path with Hangul and spaces. After restarting Studio, the original GLB played the 10-direction sheet that was moved and connected a new path. 3D When I moved the working folder and reconnected it, there was no duplicate history or additional render.
- Existing sheet and frame information is opened even when the celestial body does not have the original settings. Colors and layers cannot be restored, so we will guide you to use the defaults on your screen. Unsaved input is excluded from the recovery target when restarted.
- With [Export Actions](../shipkit/studio_delivery.py), we copied four of the 2D results to the new Godot 4.7.2 project. Run the scene 5 dog, including the ship duplicate export, from the actual renderer, and check the sheet size and normal map, the rotation stop in the background, the parents of the moon and the cycle, the direction of the ship. Existing bundles were retained and no editing specifications and logs were included.
- Full automatic inspection including [Check Recent Records and Bundles](../tests/test_studio_results.py) and [Scan Screen](../tests/test_studio.py) 175, `check --per-role 3` 30 ships, 24-1 `game`·`hi` GLB Reimport Passed the 6.

### 24-7 · Integration tests and first-use observations

| Verification | Purpose |
|---|---|
| Auto Scan | [Studio](../tests/test_studio.py)· Adds conversion, cancellation, restart, and invalid file cases to [Pixel Tools](../tests/test_pixels.py) · [Module Boundary](../tests/test_structure.py). Pass the entire unit test and [Validate Existing Generation](../docs/09_quality.en.md). |
| Applying Games | [Phase 23 Verification Sample](../pixelplanets/README.en.md#test-results) verifies the celestial body 12, 30 ships × 16 direction, socket and orbital motion. The CLI and Studio results of the same input must match and existing 3D productions must be possible without the need for pixel tools. |
| First-use observations | Go to [The first use of 15-6](15_generator_usability.en.md#15-6--integration-tests-and-user-guide) first. Next, compare and export the 2D of the selected spacecraft, and make sure that the planet·moon placement and reopening are completed without assistance. |

**2026-12-23 Windows Scan Results**

Confirmed in Python 3.13.17, bpy 5.3.1, Godot 4.7.2 environments. [How to reproduce inspections](../pixelplanets/tools/tests/README.en.md#studio-and-cli-integration-tests) and [How to move to the game](../pixelplanets/README.en.md#recent-work-and-game-bundles) have been updated.

| Check | Result |
|---|---|
| Regression checking | The whole 178 thing. Fixed an issue where 3D results from recent tasks would not be opened except for pixel modules. If the star system default setting is missing or damaged, you can keep the current screen and input and try again. |
| 3D Solo Production | We have passed ship class inspection 150, `game` and `hi` respectively, 30 build, import, and profile comparison in separate folders except `shipkit/pixels` and `pixelplanets`. Quality inspection failure 0 cases. Studio After a restart, there was no additional creation when reopening the ship in recent operations. |
| 23 step and contrast | Two GLB ·blueprint ·Texcher 138 profiles matched in bytes. The fleet list was the same with 60 items except for the creation time. Blender's unused vertices and texture sampler warnings remained the same number of times. The Turret angle difference between the two profiles was 5~10° in the 3 ships, all of which are acceptable. |
| Celestial body contrast with original | 12 species were created with seed 21, 64 px, and 4 frames, and the background example 6 was also rendered again. The PNG 22 chapter, including the normal map, matched the 23 step criteria. |
| Spaceships and Sockets | Converted the 23 step 30 ships to 0.3 m/px. Both the [Check Sheet](../tests/check_pixel_pack.py) and 480 directions are free of spaces and truncated, and the error compared to the GLB socket is less than the maximum 0.007 px. [Godot Rotate Inspection](../pixelplanets/tools/tests/ships_check.gd) Passed the 6,864. |
| [Studio CLI](../tests/check_studio_workflow.py) | I compared the seed 0 · 1 top view and saved the selected 0 as a configuration file. The Studio reopened and the GLB matched the original file. A spaceship made with the same input 9 The dog, the star system 24 dog, celestial body seat 12 Bell 60 Dog, live backdrop 46 Dog and others output files 139 The dog matched. The work log and the Studio input copy were excluded from the comparison. 2D There were no additional renders when you reopened the four types. |
| [Run in a new game](../pixelplanets/tools/tests/studio_check.gd) | We just installed the exported fighter and the star system. Planetary Cycle 10 Seconds, moon cycle 2.5 Eloise 0~10 Seconds 61 position at the dog point. 122 I compared the dog. The maximum error is less than 0.000022 px. OpenGL In both screens, we also saw the direction of the spacecraft and the change in orbital motion position. |

#### Phase 24 code review and fixes

2026-12-23 Windows checked for storage and restoration, image overwriting, and editing the same star system in different windows.

| Reproduced problem. | Revision and regression checks |
|---|---|
| If you quit from another screen, unsaved star system changes have disappeared. | [Studio](../shipkit/studio_ui.py) checks for unsaved changes to the star system before closing and canceling operations. If you cancel, the work in progress will also be retained. |
| Fixed for comparison referenced the previous folder, even if you reconnected the spacecraft you moved. If your recent work is full, other items are also missing. | Fixes and updates the selection together and replaces the previous record at once. In [Check the actual spaceship folder move](../tests/test_studio.py), make sure the preview opens without any additional renders. |
| When you open the sheet information with the celestial body setting, the default 100 px·1 frame is applied. | [Input Validation](../shipkit/pixels/spec.py) guides you to recent work by separating sheets and retains existing edits. |
| Stopping using the celestial body setting could damage the existing file. Recent tasks are not recorded even if they reopen the same result after a save failure. | [Save settings](../shipkit/studio_files.py) and [Recent work](../shipkit/studio_results.py) close and replace temporary files. Added [Retry after failure](../tests/test_studio_results.py). |
| The sole render could use a sheet that did not match the existing scene or overwrite the PNG ·normal map·emission map by size of different results. | Checks [Sheet Composition](../shipkit/pixels/render.py) and [Results for viewing images](../shipkit/pixels/output.py). Normal updates and deletions of the same bundle are allowed. |
| CLI During rendering, the star system or new file where other tasks were saved was overwritten. | [Star System Storage](../shipkit/pixels/systems.py) Recheck the existing settings and output path just before. [Simultaneous Change Check](../tests/test_pixels.py) preserves what other tasks have saved. This check does not lock files between editors. |

After modification, the entire test 186 case, `check --per-role 3` 30 case, and the existing `game` · `hi` each 30 ships were passed to re-import. In [Integrated Inspection](../tests/check_studio_workflow.py), Studio and CLI output 139 matches and we identified Godot orbital motion position 122. Even in real-world Earth-like bundles, we've seen normal sheet updates and conflicting outputs blocked.

#### First-use observation sheet

**Wait for observation** · There are no records of actual new users. Autorun times are not shown in the table below. Give [Quick start](../docs/guide/README.en.md#quick-start) and task goals to the first person. First, complete the three tasks of 15-6 and move on to 24-7. The observer does not give the button name or answer first.

| Tasks | Complete before assistance | Completed after assistance | Time required | Invalid Selection | Stopped and requested help. |
|---|---|---|---|---|---|
| 15-6 · First Fighter Generation | — | — | — | — | — |
| 15-6 · Choose one compared to other seeds | — | — | — | — | — |
| 15-6 · Save the settings of the selected spacecraft and create the same spacecraft after restart | — | — | — | — | — |
| 24-7 Comparison of 3D top view and 2D direction of the selected spacecraft | — | — | — | — | — |
| 24-7 · Exporting bundles of spaceships for games, find scenes | — | — | — | — | — |
| 24-7 · Planets around the stars, stored after moon placement around the planets | — | — | — | — | — |
| 24-7 · Open the star system after restart to check moon’s orbital motion target | — | — | — | — | — |

Record the time when the task starts and when it finishes or stops. In case of assistance, we will leave the results immediately before and after the intervention. After the observation, connect the results to [Two items in the current plan](development_plan.en.md#first-use-observations).

## Scope and priorities

In 24-1 and 24-2, the selection state and failure recovery are covered first. 24-3 to 24-5 are in order of comparing spacecraft, creating celestial body, and organizing star system. Reopen the saved tasks in 24-6 and 24-7 and check the process of moving them to the actual game.

Maintain basic 3D generation rules, seed-specific shapes, and existing CLI and game output conventions. 2D The spacecraft displays fixed turret positions and sockets. **Turret Independent Rotation** is a separate review, as the turret separation output and the game's aiming action must be designed together. New ship classes and combat features are excluded from this range.

24-3 plays an existing directional sprite sheet, and 24-6 restores work and results. In [25 stage ply2d application and 2.5 D spacecraft production](archive/25_ply2d.en.md), add a free rotation preview and a choice of four-wire outputs to this screen. Step 24 can be completed without installing ply2d.
