# 09 Quality checks

[한국어](09_quality.md) · **English**

Some checks run during generation. Others verify the files in a completed bundle. This guide covers both groups.

| Check | When? | What? |
|---|---|---|
| The Balance Check`balance.py`) | Every time you build a spaceship. | Parts ratio, weapons that cannot be shot → Rebuild |
| firing arc (`arcs.py`) | Every time you build a spaceship. | Each weapon can be shot. |
| mesh validation (`validation/mesh.py`) | Just before writing GLB. | LOD·Duplicate face and corners of distant spacecraft, loss of unique face |
| Ship class checks (`check`) | Fix the code. | recipe rules, engines, weapons |
| Reimport (`verify`) | `build` at the end, or by itself. | GLB is equal to `fleet.json`. |
| The Quality Report`quality`) | Borrowed separately. | Silhouette distribution, real redundancy, splicing, simultaneous slewing, essential features, exclusive build of the selected spacecraft |
| [by Faction Fleet](../plans/archive/29_fleet_review.en.md#retest) | Adjusting the recipe or paint | Faction of same seed 300, similarity in and out, match of original 3D and 2D seat and slice stack |
| [Studio and 2D](#studio-and-2d-checks) | Convert, Save/Restore, Export When Changing | Run seat/slice stack direction and socket, undo operation, game folder independent |
| [3D Planet](#planetary-depth-and-lighting) | When changing the star system and background shaders | Camera parallax, side of ring, day and night reflection, frame time |

Additional checks include Khronos glTF Validator, byte comparisons between repeated builds and running the results in Godot.

## GitHub Actions checks

[Shipkit CI](../.github/workflows/ci.yml) uses Python 3.13. A newer run cancels an older run for the same event and branch or pull request.

| Trigger | Checks |
|---|---|
| Push, pull request or manual run | Ubuntu checks Python syntax, [paired guides and internal links](../tests/check_docs.py), [the source ZIP and notices](10_dev_guide.en.md#build-a-source-release), 2D-only installation, module boundaries, conversion logic, credits and file protection. |
| Push to `main` or manual run | After the quick checks pass, Windows creates a virtual environment and runs `setup.cmd`. It runs the full suite, checks three seeds per class, builds and reimports fighters from all three factions, and compares the `game` and `hi` profiles. Node.js and ply2d convert the game GLBs to slice scenes. |

Once the workflow reaches the default branch, use [Actions → Shipkit CI → Run workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) to select a branch for the full checks. If a job fails, expand that job and step in the [run log](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs) to find the test name and error.

To reproduce the checks from a local checkout, run `python tests/check_docs.py` for the links and `python -m unittest discover -v -s tests` for the full suite. Use the Python executable in your virtual environment. Follow [Studio and 2D checks](#studio-and-2d-checks) for actual Godot playback and visual review. The workflow does not publish releases or write files back to the repository.

## Balance checks

The `balance.build_role` builds this spaceship, and then the parts are matched against the hull.

| Parts | Resize Value | Limits |
|---|---|---|
| engine nacelle (`nac@`) | The Big Holl`cross`) | 0.6 |
| Al - Qadr`pod@`) | Down the box (`down`), up (`up`), down (hull height), sideways (`side`, half width) | 0.5, 0.6, 1.0 |

With the `"balance"` in recipe, you can change the limits for each ship class (e.g. cargo ship). `nac cross .8`).

- If you have a weapon that can't cross limits, shoot it, or a triangle is over budget (the second value of recipe `"tris"`), or if you don't have a pair of navigation lights in place (a ship that has turned on the lights), reshape it with another variant seed (`<씨앗>r1`, `r2`...). Including the first attempt, the maximum number of candidates is 8 (`TRIES`). The triangle is counted as the `game` finish (hull group 1 only bevel) of any profile, so you pick a ship with the same two packs.
- Rebuild (`look`) and mark the first seed.
- 10% (`WILD_RATE`, recipe `wild_rate`) is chosen for each spaceship, and the stream `<함종>|<씨앗>|wild` is selected as a "difficult ship", leaving it in full proportion. No weapons, no triangles, no navigation lights.
- 8 If you don't do it all the time, you'll get the least variation back. `fleet.json` `balance.bad`, `blocked`, `heavy`, `unlit` Remains).

## Firing arcs

For each weapon, `arcs.measure` rotates around the ship every 5 degrees (`STEP`) and shoots BVH rays. It's an 3 ship.

- **turret:** In that direction. 3 Listen (under the spaceship turret) -3 If any of the shot rays or horizontal rays are not blocked, it's open. The problem is that the sum of open angles (`free_deg`) is less than 90 degrees (`MIN_TURRET`).
- **Fixed Weapon:** The front and the right sides of the 4 degrees, `FIXED_CONE`, all three rays have to be open.`forward_clear`).
- The back (`lgt@`) and the marking (`mrk@`) sides do not block the beam.
- The beams start from the sockets. All turning pieces of the turret should be below the socket (the beam from the inside should read 0).

The result goes into GLB socket extras and `fleet.json`, `arc`, `free_deg`, `forward_clear`.

## Ship class checks (`check`)

```bash
python shipkit.py check --per-role 15        # 15 ships per class, expect 150 of 150 ok
python shipkit.py check --roles miner --per-role 30
```

Just build it without exporting GLB (including the equilibrium test). Checking each ship:

- Has `must.has` parts in recipe and no `must.not` parts (suspended to the front of the name)
- [by Faction Essential Parts](../design_system/tokens/silhouettes.json) and `required_part_prefixes` are all in the assembly specification. For each action, use `--per-role 30` to see 10.
- Whether the cabin window material matches the `windows` setting, the requested hull number and sentence, by fraction, or if the Corsair fighter hull number is in front of the canopy.
- In addition to the muzzle beams, test 5° spacing and 0~75° above and below the left and right sides of the range of fire and rotation with 15° spacing. First, put the other turrets in the default position, and then examine the combinations in which the two turrets move within their respective tolerances. Re-check the new boundary and middle, except for the contact direction. With the `python shipkit.py check --per-role 30 --contacts out/contacts.csv`, you can leave two parts and an angle aside from the final batch. `weapon_index` is the 0 from the `fleet.json`'s weapon list. `verify` also contrasts with `traverse` and `arc` on GLB sockets.
- The VLS is vertically derailed and the `launcher` is on the launch tube. `verify` contrasts the firing distance between socket and `fleet.json`.
- Number of nozzles = `expected_engines` (Tail engine number + engine every nacelle 2). If the slot is not a straight box, the engine nacelle falls silent and is caught.
- I wanted a weapon, but nothing.
- Balance problems (not a special spaceship) and weapons that cannot be shot
- The center of gravity of the spacecraft with one component (Corsair right-wing boom, left-wing engine room) was not more than 12% (the asymmetrical balance limit of `checks.ASYM_COM`, design system 04) in the center line.`lopsided`)
- `game` LOD0 The triangle (hull, turret in rest; `balance.game_tris`) is in the budget (second value) of recipe `"tris"`.`over budget`). The budget is `game_lod0_tris_target` of the design system `tokens/silhouettes.json`.
- A pair of navigation lights (left-hand red, right-hand green) is present in the lit vessel (recipe where `"lights"` is not turned off) (`no nav lamps`, design system checklist 5). Corsair had a spaceship with no navigation lights in the former destroyer and cruiser Corsair, where the right-wing boom covered a lot of sides, and the left side was also divided into armatures. Now, if you don't hit any of the rays, you can hang them in the middle, and if you don't, you can rebuild them.

A ship with less weapons than you want (with only one gun in the short section) and a ship with less triangles than the bottom end of the target (the first value of `"tris"`) will only last for a few centuries and not fail (because light is not a performance issue. Now we have 24 of the 150's, mostly battleships: 5~6 cloth, with its shape and triangles as it grows to 60~80 m). In the end, you get an unusual number of spacecraft, a re-built number, a smaller number of weapons, and a lighter number of spacecraft than your target.

When the two turrets can be reached, check once more with the 2.5° and 7.5° intervals, up and down, left and right within the two rotational limits. I don't want to re-calculate the combination of both of these. A single turret inspection of the hull and fixed equipment uses existing spacing. The [Phase 14 Recording](../plans/archive/14_silhouettes_and_families.en.md#14-5--check-interference-near-rotation-limits) has a reproducible angle and measurement result.

## Variants and wear

If you give `check` and `build` the same values as `--roles`, `--look`, `--variant`, and `--per-role`, they will check the same series. The first command below examines the 10 ship class of a faction with seed 2. If you change `vanguard` to `corsair` and `sovereign`, you can see the total 216 of all three fractions.

```
python shipkit.py check --roles fighter,corvette,frigate,destroyer,cruiser,transport,miner,carrier,battleship,freighter --look vanguard --variant all --per-role 2 --wear
```

The 12 Vanguard frigate is also re-scanned.

```
python shipkit.py check --variant all --per-role 30 --wear
python shipkit.py build --variant all --per-role 2 --wear --out out/escort
python shipkit/similarity.py out/escort/game out/review
python shipkit.py bench --pack out/escort/game --out bench_escort
godot --headless --path bench_escort --import
godot --headless --path bench_escort --script res://check_paint.gd
godot --headless --path bench_escort --script res://check_aim.gd
```

1. Test for six-type x seed 30 dogs. One seed will fail if the hull, cross-section, chamfer, rider, length, engine number and propulsion are different or the weapon is reduced. Check whether each bundle of vertical launcher has a socket and whether the reconnaissance and reconnaissance type have sensors. `--wear` checks if the color has changed and if the protective side remains the same.
2. `similarity.csv` lists every pair within a class. For each category, `similarity.html` shows top and side views and equipment differences for up to 30 pairs. Change thresholds with `--contour 90 --equipment 70`. As the [example assessment](../plans/archive/12_generator_expansion.en.md#similarity-criteria) shows, identical equipment can still produce different silhouettes. This check is read-only.
3. `check_paint.gd` checks the vertex colors attribute of the imported hull and whether the material is applied, and the alpha blend of the marking. When viewing other groups together, write down the path in the project, such as `-- res://ships/game res://ships/hi`, at the end of the command. A spacecraft with markings checks that the `lights` material has texture and a side with UV is more than a marking triangle count. The material is shared with the indicator lens, so check with the renderer for text reading and equipment.
4. [`check_aim.gd`](../godot/benchmark/check_aim.gd) uses the same routing method. Contrast the socket and rotational limit of the imported turret with `fleet.json`, check the reverse direction of the abdominal turret, whether the limit is passed, the mid-angle and boundary of the firing range, and then return to the stop position after aiming. When you re-create `bench`, the aiming example and the inspection script are copied together.

## Compare both profiles

```powershell
python shipkit.py build --profile both --out out/profile_check
python tests/check_profiles.py out/profile_check
```

[Check Profile Comparison](../tests/check_profiles.py) reads `game` and `hi` of the same group. The blueprint, map, equipment, socket and rotation limits must match, except for file names, final seeds, and chamfer options. In each profile, the fixed weapon must be frontal and the turret must have an angle of 90° or higher. Turret field of view difference according to the chamfer is output per spacecraft and socket. For a detailed angle range, see [List of weapons](06_output_format.en.md#weapons) in your profile.

You can check multiple groups of parent folders by space at once. `quality --also` checks each group separately. We've summarized the scope of the two tests in [15-6 Test results](../plans/15_generator_usability.en.md#15-6-test-results).

## Generation quality report

```powershell
python shipkit.py quality out/game --also out/hi --rebuild frigate_02,transport_02 --out out/quality
python -m unittest discover -s tests
```

`fleet.json`Use local build folders with, GLB, `.spec.json`, and shared textures. Each group of `--also`s is independently checked. Even if the same names are in multiple groups, they don’t count as duplicates. The results are written in `index.html`, the full measurement and reproduction instructions in `quality.json`, and the failure list in `issues.csv`.

| Decision | Check Method |
|---|---|
| Bonding failure | Reassembling the specification with the current part definition to see if there is a contact path from hull to fixed equipment. Check the distance between the face address and the shared vertex, the cross-surface, and the face (within 0.00001) by side. Turret is connected by a fixed ring, except for marking lights and ore piles. We don't guarantee a single piece of decoration in the same address. |
| Character failure. | After finishing except marking and moving parts, contrast the vertex with the GLB body. The GLB made from previous components may also be different. by action Check if the required parts have actually left a fixed surface, the direction of the Corsair boom and engine room, the reconnaissance, the probe, the sighting sensor, the maintenance keel, the fixed armament of the fighter, the window, the marking, the launcher. |
| Turning failed | Move the exported LOD0 turret and barrel to the allowable range of each socket. If the two groups intersect at the interval and rotation limit and mid-angle, leave the socket name and angle. The movement between the two specimens requires a separate review. |
| Duplicate Failed | In the same ship class, the basic LOD0 body and operation are contrasted in meters. If both the vertex order and the triangle coordinates that remove the material division are equal, they fail regardless of the series. |
| Review Candidates | Top view and side 48 pixel contour overlap rate of 90% or higher, and equipment match rate of 70% or higher, including mounting position and part setting. The same action, ship class, sequence, and sequence seed are separate forms, except in the counting and distribution. Changes in the number of candidates and overlapping rates are not used for auto-recurrence or failure conditions. |
| Sole Regeneration Failure | Find the names specified by `--rebuild` in each group and recreate them one by one in the temporary folder. All `all` is skipped. A basic balance check is required. Manual selection contrasts the list with the `manual_part` in blueprint and recreates it with `--seed` and `--part`. GLB·Details and reference textures are byte, compared to the fleet items except `seconds`. |

Exit codes are 0 for success, 1 for failed checks and 2 for invalid input. Set `--baseline` to a previous `snapshot.json` for comparison against the first bundle. Match file numbers, classes, factions, families, variants, output profiles and criteria, as in the [fixed sample of 90 ships](../plans/samples/phase12_sample.json). The report flags final seeds that changed on retry. It writes a new `snapshot.json` for the first bundle in the report folder. Choose a different folder to keep the existing baseline.

When you contrast 7 ship class 210 ships, including frigate and miner, distinguish [Stage 14](../plans/samples/phase14_other.json) from [15-5](../plans/samples/phase15_other.json) before and after molding improvements. The `shape` in the base model only reflects the configuration, and the equipment match rate is calculated as `parts`. The interception and strike types of the same series seed are classified into different types of the same series in the report, so check the [Lateral Overlap Rate and Abdominal Shape](../plans/15_generator_usability.en.md#sovereign-fighter) separately.

`stats` is the number of pairs, top view median·P95 ·Max, side median·P95 ·Max order. P95 is the order by which the pair of 95%s are rounded up. Please see [Example step-by-step execution](../plans/archive/13_family_and_detail.en.md#13-6--automated-generation-quality-checks).

## Mesh checks before export

If we simplify the hull, the front and back sides of the thin plate can use the same vertex or overlap the edges between the same two points. [mesh validation](../shipkit/validation/mesh.py) first runs `Mesh.validate()`, which is carried out by Blender's glTF export. Allow deduplication only on Hull LOD and distant spacecraft that have already applied simplification. Original data that has not yet been applied to the original hull, collider, turret and barrel, simplified modifiers, will stop building if necessary.

Only meshes that have changed will remain in the build log. For example: `fighter_02_FAR` In the face 569 Dog 543 the Dog Corner 1,082 The dog is. `opposite groups` is the number of double-sided bundles, and `mixed materials` is the number of double-sided bundles with different material slots. In this sample, we have 26 and 0, respectively.

Corresponds to the position of the vertex and the order of the connection of the faceted vertices. Check if the material combination and the left side were there. If it disappears to its own side other than redundancy, the GLB will be stopped before it is used. It doesn't add up to separate vertices at the same coordinates.

[Mesh regression test](../tests/test_export_mesh.py) distinguishes between duplicate edges and unique face loss. In the prototype, you can see the alignment, transition distance and free width, triangle count, shared material and texture connection between the Hull and the distant spacecraft with [Remote Inspection](../tests/check_far.gd).

```sh
godot --headless --path proto --script "$PWD/tests/check_far.gd"
```

## Reimport (`verify`)

Sample the emission texture within the `hull_lights` triangle of the console LOD0. If there is no fire, the `cabin UVs miss the lit windows` will come out. Check the screen or actual screen brightness on a particular camera separately on the render.

When `build` is finished, you can rotate it by itself (turn it off by `--no-verify`).

```bash
python shipkit.py verify out/game
```

Bring the GLB back to Blender and compare it to `fleet.json`. The triangle count is placed directly in the index of GLB (by discarding the overlap with the other side of the Blender import).

| Item | Check |
|---|---|
| Main | extras `shipkit` = 1, length not 2%, UV and `COLOR_0` (all meshes, not conflicting), parent relationships |
| LOD | `MSFT_lod` Step count, step-by-step triangle count, whether the LOD node is out of the scene or whether the `lod_error_m` is bigger |
| turret | Has head and barrel, triangle count, each LOD stage·error |
| Remote Spacecraft | Has a node, is it out of the scene, has two materials (`hull_lights` or `hull`, `exhaust_burn`), triangle, step, error, body extras `far_node` ·`far_m` |
| Sockets | Whether the name set is the same as `fleet.json`, light extras (kind, color, flicker) |
| Markings | `lights` If the material is `alphaMode: BLEND`, if the `lights` triangle of each LOD is more than the marking and less than LOD0 |
| Textures | Whether a file exists, the content hash is the same as the name (and hasn't changed since), or the list is the same as `fleet.json`. If `--embed-textures` is inside GLB |
| Grouped | It's on `fleet.json`, it's on GLB, it's on GLB, it's on `fleet.json`. |

## glTF Validator

Khronos glTF Validator(2.0.0 -dev. 3.10 the Basic Grouping 60 Dog GLB (Changed to all three actions. 30 ships × game/hi, Both 2026-12-19 and 80 ships are error 0. Warnings and information on purpose:

- `MESH_PRIMITIVE_GENERATED_TANGENT_SPACE`Do not insert tangents (if inserted, the file will grow to 50% and will be created when the engine imports it).
- Empty socket node, no texture emission material UV.
- Information: `UNSUPPORTED_EXTENSION` (MSFT_lod), `UNUSED_OBJECT` (outside LOD nodes), `URI_GLB` (image from `textures/`).

## Determinism across builds with the same seed

If you fix the code and parts, recipe, creation options, tool version and environment and make it twice with the same input, the GLB, `.spec.json`, and textures should be the same byte. `fleet.json` is compared to `seconds`. The seed can be the same, but if you change the recipe or the generator, the result can be different.

```bash
python shipkit.py build --profile game --out /tmp/before     # Before editing
python shipkit.py build --profile game --out /tmp/after      # After editing
# Compare fleet.json without seconds and compare GLBs using cmp
```

Devices that adhere to this property (for more information, see CLAUDE.md "Mesh order"):

- **Random number:** All random values are generated by a named stream (`R.Random(f'{함종}|{씨앗}|...')`) and a stream divided into face-to-face addresses. Changing one part doesn't push the random number of other parts.
- **Tag:** Blender The bmesh operation left elements in memory address order, which changed with each execution. Decimate(LOD), convex shell, GLB in that order. So... `canonical_order` (Points are positioned, faces are from the lowest points, faces and corners are from those points) `orient_edges` (from the lower point of the corner) End, baking back, `sub_mesh` Turn it every time.
- **Payment Terms:** Where order is important, it does not run the BMesh element's Python `set` (it is the hash address). Write a list or `dict.fromkeys`.
- **Payment Terms:** If the last bit of the normal depends on the first loop, push(`extrude_face`) makes the element 0 smaller than 1 e -6.
- **Origin:** Instead of the center of mass of Blender, add the center of the area-weighted surface in mesh order.`centre_of_surface`). The object in the mirror is y = 0.
- **Mirror:** Cut the corners across the center at a lower point (`cut_centre`), attach the center point to y = 0, reorder it, and clear the degeneration element.

## Studio and 2D checks

- [Full Unit Inspection](10_dev_guide.en.md#checks-after-a-change) includes [Pixel Conversion](../tests/test_pixels.py), [Recent Results](../tests/test_studio_results.py), and [_Other Organiser](../tests/test_studio_jobs.py). Run the actual window and render check separately below.
- [Studio Integrated Inspection](../tests/check_studio_workflow.py) uses the Tk window and the actual generator. [Slice Stack Repeat Check](../tests/check_stack_stability.py) checks the use of resources after iteration and closing the free spins window.
- See the socket projected in [2D Scan for Games](../pixelplanets/tools/tests/README.en.md), the contours and engine glow during rotation, and the difference between the entire layer and the optimized area. The [Phase 28 Measurement](../plans/archive/28_refinement.en.md) and [Phase 29 Fleet Checker](../plans/archive/29_fleet_review.en.md) records the specimens and environment of the time.

## Planetary depth and lighting

[Batch Unit Inspection](../tests/test_backdrop.py) checks the depth and screen size of the front two planets in the first 1,000 seed, as well as the margins of the spacecraft and the celestial body. [30 step additional sample 5,000 pieces](../plans/archive/30_planet_depth.en.md#pc-measurement) is a star checker.

[Peripheral Inspection](../tests/check_planet_depth.gd) flies from 1280×720 to `fighter_01`. Move the camera 500 m to the side and check the difference between the expected amount of travel and the actual screen coordinates, the center of the moon and asteroid belt, the day and night reflectors and the side of the ring. [Frame Measurement](../tests/profile_planets.gd) runs only on the default star system, and after preheating the scene-specific 24 frame, it prints the median of the 120 frame and P95. See also [Execute command](../plans/archive/30_planet_depth.en.md#retest).

## Testing in Godot

The basic prototype registers 2 for each action in the 10 ship class, and 60 for the total. [Check for transitions](../tests/check_integration.gd) Test flight in real menu, F 3 statistics, celestial body observation and return, 25 Great 25 Check the fleet battle and restart. In the same two versions, we also compare the position, direction, and gravity of each ship.

Below is the order in which the default `proto` is created and executed in PowerShell. Do not attach `--headless` to the second command.

```powershell
godot --headless --import --path proto
$flow = (Resolve-Path tests/check_integration.gd).Path
$shots = Join-Path $PWD 'out/quality/screens'
godot --path proto --resolution 1280x720 --script $flow -- "--capture-dir=$shots"
```

`--pack out/game` 30 The prototype is the last command. `--` Behind `--expected-ships=30` Add. This value checks the number of spacecraft registered, and does not change the number of spacecraft that will be in the game.

[Background and light inspection](../tests/check_backdrop.gd) tracks the original sky and the stars of the play screen separately in the default star system. Change the point of view from the front near, far, side, sky image boundary and corner to the center of the screen by 0.25 pixels to 1 pixels. Make sure that the brightness of the still screen is the same, and that the stars that are more than 25% are less than 1% in each condition. In backlighting 100m and planetary shadow 100 and 300m, only the background, Hull, Hull, and light are taken to check the difference in brightness.

```powershell
$backdrop = (Resolve-Path tests/check_backdrop.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/backdrop/$renderer"
    godot --path proto --resolution 1280x720 --rendering-method $renderer --script $backdrop -- --flight=fighter_01 --seed=1 --lights=1 --sky=1 "--capture-dir=$shots"
}
```

Run [Distance Positivity Test](../tests/check_visibility.gd) with the default sky and light on. Use the same camera to compare the original sky, near and far settings to check if the number of bright pixels decreases step by step. Check engine sockets and stern directions, marker bundles and screen boundaries, actual selection and command and observation return. Place another ship next to a dense marker and remove it, and check with the screen pixel to see if the quantity appears again in empty space, avoiding the hull.

```powershell
$visibility = (Resolve-Path tests/check_visibility.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/visibility/$renderer"
    godot --path proto --rendering-method $renderer --resolution 1280x720 --script $visibility -- --seed=1 "--capture-dir=$shots"
}
```

[Battle HUD Scan](../tests/check_battle_hud.gd) runs on either the default 60 or 30 ships prototypes that have finished importing. Click and send shortcuts to check for selection, attack, stop, release and pause. Make sure the information window is positioned against the mouse-caught spacecraft, the selected spacecraft, and avoid attack targets, while the boundary or both are in the scene. Check for information when a target is lost or the selected spacecraft is sunk, multiple durations combined, F 3 statistics and display areas, and restart 50 vs. 50 surveillance. Turn on the renderer to save the screen.

```powershell
$hud = (Resolve-Path tests/check_battle_hud.gd).Path
foreach ($size in '1280x720', '1920x1080') {
    $shots = Join-Path $PWD "out/quality/battle_hud/$size"
    godot --path proto --script $hud -- --seed=1 "--capture-size=$size" "--capture-dir=$shots"
}
```

[Check Command Mark](../tests/check_orders.gd) stops the simulation on [Common Battle Scenes](../tests/battle_scene.gd) and sends the input. Inspect reverse drag, Shift to add and release, Esc cancel, change movement commands, focus attacks, and H stops. Check the color of the circles and the aiming rings in the save image. In an 50 formation, one arrival and the other bites are examined separately.

```powershell
$orders = (Resolve-Path tests/check_orders.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/orders/$renderer"
    godot --path proto --rendering-method $renderer --script $orders -- --seed=1 --capture-size=1280x720 "--capture-dir=$shots"
}
```

[](../tests/check_impacts.gd) observes the same battleship in close range and in 1,800m. Check the normal target, heavy torpedo and whether the damage is duplicated, the distance brightness, and the fragmented pixels outside the explosion. The 25 ships kills simultaneously to check for debris damage, pauses, residual effects on the resulting screen, and combat clocks, as well as return to the test flight target.

`01_hit`, `01_railgun`, `01_rocket`, `01_laser` Hitting the same position. 5 That's past the stage. Check the combination of weapon-specific flashes and hits. Separately, as the fighter moves 0.5 30m for a second, it examines the trajectory of the hit bullet, its arrival time, the position of the sound and flash, and the direction of the missed shot.

```powershell
$impacts = (Resolve-Path tests/check_impacts.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/impacts/$renderer"
    godot --path proto --rendering-method $renderer --script $impacts -- --seed=1 --sky=1 --capture-size=1280x720 "--capture-dir=$shots"
}
```

[engine glow inspection](../tests/check_propulsion.gd) checks all engine sockets in the base 60 or 30 bundles. Turn on the engine glow on the same spacecraft and camera, compare the string screen, and check the remaining trajectory when accelerating, cruising, braking, reversing, switching distance, turning off light and hitting. 50 Check the 50 command.

`06_cruise` `06_brake_1` · `06_brake_3` · `06_brake_6` After cruising and braking 1 · 3 · 6 The third simulation phase. Phase 1 is 1/60 seconds. Make sure that the nozzle sparks and the actual drawn trajectory are gradually shortened, and that if you pause during braking, the intensity is maintained. In `06_relight`, the trajectory is only drawn to the new position after re-acceleration.

```powershell
$propulsion = (Resolve-Path tests/check_propulsion.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/propulsion/$renderer"
    godot --path proto --rendering-method $renderer --script $propulsion -- --seed=1 --lights=1 --sky=1 --capture-size=1280x720 "--capture-dir=$shots"
}
```

[Battle Camera Inspection](../tests/check_camera.gd) 4 Track your squadrons and fleets, check for target replacements, kills, manual returns, and resuming surveillance during engagements. When switching from one unit to the entire fleet, compare the camera distance and the screen movement of the fighter at fixed time intervals corresponding to 30 · 60 · 120 FPS. Detach during conversion to ensure that the point of view is maintained, and that the length of the frame extends smoothly to the wheel. Make sure that the projected hull and markers on the specified screen avoid HUD, and also look for pairs of engagements within range in 50 vs. 50 battles.

```powershell
$camera = (Resolve-Path tests/check_camera.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/camera/$renderer"
    godot --path proto --rendering-method $renderer --script $camera -- --seed=1 --sky=1 --capture-size=1280x720 "--capture-dir=$shots"
}
```

[Battle Sound Checker](../tests/check_sounds.gd) measures the stereo output with Godot's virtual audio driver and `AudioEffectCapture`. Check the actual socket 10 type and hit/hit separation, left and right channels, distance attenuation, simultaneous playback limit, mute/stop/reset, and monitor/menu switching without using a speaker. Use a basic 60 or 30 bundle.

```powershell
$sounds = (Resolve-Path tests/check_sounds.gd).Path
$shots = Join-Path $PWD "out/quality/sounds"
godot --path proto --audio-driver Dummy --script $sounds -- --seed=1 --sky=1 --sound=0 --capture-size=1280x720 "--capture-dir=$shots"
```

The storage folder contains the individual sound effects and launch notes collection `weapons.wav`, the hit and hit sounds collection `impacts.wav`, and the 50 vs. 50 battle recordings `battle.wav`. The `competing.wav` is the same weapon that hit the left at about 1,018m and right at about 85m. Make sure that the energy from the nearest right channel exceeds the 1.35 spacecraft on the left. The combat recordings reflect the actual duration and frame spacing, so the waveforms can vary from execution to execution.

### Hull transitions in the game view

The [Hull conversion check](../tests/check_ship_lod.gd) will test the battleship 01 · 03 and corvette 03 in the basic prototype. After `--battles` is attached, 25 vs. 25 and 50 vs. 50 conduct each of the 9 seconds before inspecting your ally's first survival battleship. You can't use `--headless` because you have to actually draw the screen.

```powershell
$lod = (Resolve-Path tests/check_ship_lod.gd).Path
$shots = Join-Path $PWD "out/quality/ship_lod"
godot --path proto --windowed --resolution 1280x720 --rendering-method forward_plus --audio-driver Dummy --script $lod -- --seed=7 --sky=1 --battles "--capture-dir=$shots"
```

- If you name the `--ships=battleship_01,corvette_03` without the extension, only the test flight will be changed. Subtract `--battles` from a group of only a handful of spacecraft. If you specify a capture path, save the 90% and 110% of the line, stern, medium distance, and transition distance on both sides, front and back, and 12° on both sides with actual background and lighting.
- Afterwards, only the hull and the distant integrated mesh (FAR) are drawn in different colors for diagnostic purposes. `LOD` JSON's `factors` is the camera distance relative to the reference distance, `states`'s `H` is the hull, and `F` is the FAR. 5% Make sure that you stay on the move and change once in each direction during the round trip.
- `pixels` is the number of pixels detected in the maximum 180×180 area at the center of the screen. `primitives` is the basic number of shapes drawn in that viewport, and does not refer to a specific LOD number or the entire triangle count of the battle. The color determination checks the still screen of each distance, so look at the flicker and hull number readability separately on the move.

### Combat performance comparison

[Battle Screen Measurement](../tests/profile_battle.gd) performs 25 vs. 25 and 50 vs. 50 all-vehicle movement commands, same-sized controls, 50 vs. 50 close-up and test flights in order. Use a prototype that has been imported from Godot. `--auto` changes the sound and operation screen, so remove it from this test.

```powershell
$profile = (Resolve-Path tests/profile_battle.gd).Path
$shots = Join-Path $PWD "out/quality/battle"
godot --path proto --windowed --resolution 1280x720 --disable-vsync --rendering-method forward_plus --audio-driver Dummy --script $profile -- --seed=7 --sky=1 --samples=240 "--profile-dir=$shots"
```

- Stop the manipulation during the measurement. Fleet Battle uses fixed points and test flights to automatically shoot and track. The command screen is followed by 2 seconds for battle, and 9 seconds for observation, followed by more 90 frames for each scene.
- One line of `FRAME` JSON on the console. The time between `p50_ms` and `p95_ms` to draw the next screen, and `draws` is the average number of draw calls per frame. `update_ms` is the median of the game's manually called update time. The scheduled UI drawing and rendering time are subtracted from this value.
- Battle every frame in 1/60 seconds. Measure the same ship bundle, seed, resolution, and sample number and compare each scene with `state` to see if it has the same survival spaceship, position, force, number of launches, and damage. The last screen is saved after the measurement is finished. `--profile-dir` does not save the file.
- The entire battle results are compared separately to `--headless -- --auto --seed=7 --speed=16 --sky=0 --lights=1` with either `--size=small` or `--size=large`. The frame duration and the number of draw calls in the run without a screen are excluded from the performance comparison.

### Frame time at the start of fleet command

[Control Screen Measurement](../tests/profile_command.gd) draws the 50 vs. 50 movement command from 3.5 to 33.5 seconds after the 2 seconds of preparation and 90 frames. Use the same construction and layout as the battle screen measurements above. Get ready for the latest prototype with camera and UI.

```powershell
$command = (Resolve-Path tests/profile_command.gd).Path
godot --path proto --windowed --resolution 1280x720 --disable-vsync --rendering-method forward_plus --audio-driver Dummy --script $command -- --seed=7 --sky=1 --lights=1 --samples=300
```

- `COMMAND` Bind the number of frames specified by `--samples` on a line. 300 is equal to 6 every 5 seconds. The duration is in the order [center value, P95] in milliseconds. The percentile of each item is calculated separately, so it doesn't add up to the total percentile.
- `frame` is a continuous two-screen drawing end interval, `update` is a game update, `overlay` is a spaceship marker and command line, and `hud` is the run time of a function that draws a legend and an information window. The corresponding UI time for the frame that is not drawn again is 0.
- `render` is the elapsed time of Godot from `frame_pre_draw` to `frame_post_draw`, which includes rendering submissions and queues. The running time of the GPU is measured separately. `other` is the remainder of the time, and `slow` is the number of frames that pass 1/60 seconds.
- Run the two builds alternately and compare `draws` with `COMMAND END`'s spacecraft state value. If you change the way you draw, the number of draw calls may vary. The [Positivity Test](../tests/check_visibility.gd) also checks the color and center of the ship class markings, the sharing of light shaders between spacecraft and individual brightness settings.

### Extended battles and return to menu

[Repeated Battle Test](../tests/profile_endurance.gd) uses the same battle layout and commands as the screen measurement above. Once you run it, you'll end up with 50 vs. 50 full-view, close-up, and command battles in one process, then return to the menu from the results screen each time. The point of view is to turn off the automatic circuit to maintain the starting line.

```powershell
$endurance = (Resolve-Path tests/profile_endurance.gd).Path
$log = Join-Path $PWD "out/quality/endurance.log"
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
godot --path proto --windowed --resolution 1280x720 --disable-vsync --rendering-method forward_plus --audio-driver Dummy --log-file $log --script $endurance -- --seed=7 --sky=1 --lights=1 --cycles=2 --samples=900
```

- `--cycles=2` performs three scenes twice. The duration of each battle is 1/60 seconds per frame, so the actual duration varies for every PC. `--samples=900` Game Time 15 Bind it by seconds. Calculate and print the interval statistics only after drawing to the end.
- In `WINDOW`, `start_s` is the game time after the start of the battle. `p95_ms` and `p99_ms` are frame times, `update_p95_ms` is game refresh time, and `slow` is the number of frames that are more than 1/60 seconds. The last line can be short. Compare `frames` and `draws` at the same time. There are fewer ships left in the second half of battle.
- `BATTLE` records the outcome of the battle, the number of frames played, and the status of the survival spacecraft on `outcome`. If the same scene is repeated and the value changes or the camera changes, the test fails.
- The `MENU` returns to the menu and waits for 0.5 seconds. If the number of nodes or orphan nodes changes, or if the existing fleet, effects, and specimen ship remains, it will fail. `static_bytes` is the static memory of Godot, and `video_bytes` is the video memory reported by the renderer. The entire process memory is measured separately by the operating system.
- Check the exit codes 0 and `ENDURANCE OK 6` and see if there are any errors or leak warnings in the log. With `--cycles=1 --limit=13`, you can quickly check the result and menu return path.

### Earlier measurements

The 4 step records below are the results of the draw calls, triangles, and pixel comparisons measured in the Godot 4.6.3 software rendering. Godot 4.7.2's [PC Benchmark](../plans/archive/12_generator_expansion.en.md#device-tests) was recorded separately.

| The Assembly | Date | Grouped | Find and fix. |
|---|---|---|---|
| 1 | 2026-12-17 | 36 (3 ship class) | Addon Shadow Mesh Kills Compatibility → the Shadow Mesh |
| 2 | 2026-12-17 | 48 (6 ship class) | Outlaw grid decoration with LOD error in two spaceships, as heavy as a distant spaceship LOD0. → Lower grid height |
| 3 | 2026-12-18 | 64 (8 ship class) | Rounded-face smoothing makes the entire ship smooth, turns off the far-space window, and has two different results. → Fix All |
| 4 | 2026-12-19 | 80 (10 ship class) | Nothing to Fix |

4 results (80 ships, 1280×720):

- Import 13 second, warning 0, surface 984, all shadow mesh steps number = seen mesh.
- Draw calls: 160 if 80 is far away (2 for each spaceship).
- Triangle LOD On/off: 606 In m 5.5 Only/ 11.5 Only. 236 In m 2.4 Only/ 6.5 Only.
- The difference between the LOD on screen and the string screen: less than 1% of the spacecraft pixel within 64 m.
- The moment of turning into a distant spacecraft: the middle value 2.9%, the largest 9.7% (dispersed 1~2 pixels).
- 160 ships (two bees) distant spaceship (off), 1,500 m: Compatibility 960 (4,624), Mobile 160 (796), Forward+ 176(992).
- Physical (Jolt): Frontal collision 18 pair stops within 0.75 m at 25 m/s, digging over 1.5 m in random 120 0.
- Turret Aiming: 159, 8,948, the most significantly off 0.0004.
- Validator error 0.

Detailed figures are in README "Write in Godot" and CLAUDE.md "Known / Open".

## Remaining checks

- The number of frames in mobile handset that have the same 30 type as the 100.
- Z-Fighting of markings on real-world GLES3 devices: While llvmpipe didn't blink at the 3.4 mm markings, the kit assumes an 24 bit depth.
- On the mobile, the marking shadows in the direction of sunlight and flicker on the move.
- Check for real user tasks and speakers/headphones on the [First use observation and practical verification](../plans/development_plan.en.md#device-tests). PC's Mobile renderer measurement and mobile device measurement are different.
