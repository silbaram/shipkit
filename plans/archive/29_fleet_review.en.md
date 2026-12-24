# Phase 29 · Reviewing generated assets

[한국어](29_fleet_review.md) · **English**

2026-12-23 · [Development plan](../development_plan.en.md) · [Stage 28](28_refinement.en.md) · [Existing Quality Inspection](../../docs/09_quality.en.md)

## Scope

Apply the default ship class 10 and input seed 0~9 to each Vanguard, Corsair, and Sovereign to avoid biasing against a single action. Profiles are fixed to `game` and do not use separate formats and wear. Separate the input seed from the final seed after balancing.

## Sequence

- [x] **29-1** I created by fraction 100 and re-readed the GLB 300 to contrast with the specifications.
- [x] **29-2** Compare top view and side silhouettes and component configurations in 4,350 pairs of the same ship class.
- [x] **29-3** Tested the junction of fixed equipment, asymmetric parts and essential markings, and simultaneous rotational interference of Turret 1,010 pairs.
- [x] **29-4** By ship class, 3D models of all three fractions were looked at side by side and reviewed the placement of the rider, fuselage, propulsion, and armament.
- [x] **29-5** We created top view·oblique sheet and slice stack with the same GLB, and inspected screen truncation, socket coordinates and original identification.
- [x] **29-6** In PC, we identified the distance indication of the 3D fleet battle and the contrast and display transitions for the 2D battle.
- [x] **29-7** After modifying the recipe and paint placements, I checked again with the same input.

## Acceptance criteria

Compare the 48px far mesh to length according to the existing [Quality Standard](../../shipkit/quality_metrics.py). Pairs with top view and side overlap rates greater than 90% and equipment configuration match rates greater than 70% are classified as intensive check targets. We don’t re-elect Seed just because he’s a candidate.

| The same ship class. | Number of pairs | Pre-modification Candidates | Nominees after modification |
|---|---:|---:|---:|
| The same Faction | 1,350 | 24 | 9 |
| Other Factions | 3,000 | 0 | 0 |

Similar candidates for the same fraction were reduced by 62.5%. Other fractions have a similar 6 pair of contours. All final 300 ships have passed re-import and quality inspection. No real duplicates or junction errors, missing essential markers, or Turret collisions were found in the checked rotational position.

## Before and after by ship class

We put one in a row and fixed the camera's orientation. We've zoomed in on each column, so the actual size is different. The number in the row is the input seed. For example, 02 is a spaceship with the end of the file name `_03`.

| ship class | Before and After Images | Candidate | Purpose |
|---|---|---:|---|
| fighter | [I'm...](../samples/phase29_fighter_before.png) · [After](../samples/phase29_fighter.png) | 4 → 0 | Along with the front and back lengths, Vanguard changes the wing width and tilt, Corsair changes the asymmetric armament position, and Sovereign changes the wing width and backward angle. |
| destroyer | [I'm...](../samples/phase29_destroyer_before.png) · [After](../samples/phase29_destroyer.png) | 7 → 2 | Vanguard adjusted the fuselage ratio and the front-to-back length, and Sovereign adjusted the aft length. Both factions change the engine spacing. Corsair maintains its original range to protect existing armament deployments. |
| cruiser | [I'm...](../samples/phase29_cruiser_before.png) · [After](../samples/phase29_cruiser.png) | 3 → 1 | Change the aft length and engine spacing and apply to Vanguard and Sovereign with changing the player and fuselage ratio. |
| battleship | [I'm...](../samples/phase29_battleship_before.png) · [After](../samples/phase29_battleship.png) | 4 → 1 | Added a change in the fuselage ratio to the existing nacelle movement of Vanguard and Sovereign. |

The remaining candidates are Vanguard destroyer 03 · 08, Corsair corvette 08 · 09, frigate 02 · 07, cruiser 04·07, Sovereign battleship 02 · 09, destroyer 05· 06, corvette 08, 09, transport ship 02, 05 07See also 09. Especially the Sovereign transporter repeats the cargo pods in a row. The miner is divided into drill and ore loading, the cargo ship is tank size and fixed type, the carrier is divided into deck and hangar.

## Paint and weapon placement

- The existing Corsair cruiser 08 has no blank reputation on the side, and has a four-wire pattern. Find the side panel of the tilted player in [Paint placement](../../shipkit/geometry/markings.py). The Sovereign carrier 03 · 07 · 09 is a hangar that covers the side panel, thus further inspecting the deck and hangar edges visible from the outside.
- During the shape adjustment, the Vanguard destroyer 02's sentence was omitted, allowing it to fit into small plates. The Sovereign cruiser 02 also applied tighter position navigation to the spacecraft with the hull number obscured by the nacelle and changing engine spacing. [Hull number checking](../../tests/test_paint.py) checks the field of view on both sides of the letter.
- Early Cyan’s Corsair destroyer 04 regenerates, reducing the amount of armament 9 to 5. The Corsair destroyer returned to its original ratio, and the Sovereign destroyer and Corsair cruiser maintained a fuselage ratio with the player. [Existing armament regression test](../../tests/test_weapon_geometry.py)'s seed, fire arc, and triangle budget have been passed.
- I have **Differences from existing outputs**. Random numbers that pick shapes are separated from the equipment selection, and a common platform of mission-specific derivatives is maintained. However, due to the different mounting space and balance test results during assembly, the final seed of the 9 in the 300 was changed, and the number of finished 15 was changed. The total armament was 820 to 818. When using the old fleet as it is, keep the existing GLB and specifications together.

## Export and combat view

The seats were all made with the 0.3m/px and Supersampler 2 spacecraft. We differentiated between mass inspection and basic number of directions.

| Destination | Test Results |
|---|---|
| 3 Faction 300 ships | In the top view 4 direction and 8 direction 3,600 frame, there was no blank screen, no truncation, no normal transparency mismatch, and no emission outside the hull. GLB Base socket 4,185, maximum coordinate error less than 0.00699px. |
| Same original slice stack | It contrasted 300 scenes, 9,797 layers boundaries and number of areas, color and surface Atlas files with size, original identification, center and socket position. |
| Basic Placement 30 ships | 16 direction 480 frame and 32 direction 960 frame were inspected. The maximum deviation between Godot and the socket position 13,696 of the oblique sheet and the slice stack is less than 0.00011px. The 7,290 frame matched the entire existing mesh and the optimization mesh. |
| 3D Profile | Both the `game` and `hi` of the base 30 have passed the re-import. The configuration and socket matched. Corvette 02 ·Destroyer 02 ·Transportation line 02, each machine rotated, the fire arc was different from 10° · 5° · 10°. The number here is the file number. |

Windows PC, Godot 4.7.2, Radeon 8060 S, Compatibility Renderer.

- **3D** Far from the [1280×720 fleet battle](../samples/phase29_fleet.png), the small lines show the camp colors and ship class markings first. Far Mesh 30 Switch and 25 vs. 25 Fleet Battle, passed the test flight [Check Indication](../../tests/check_visibility.gd).
- **2D** We compared [Slice stack](../samples/phase29_battle_stack.png) and [oblique sheet](../samples/phase29_battle_oblique.png) at the 1.8 seconds of the battle on 960×540. Pressing Tab twice restores the same spaceship pixel as the first time.
- The [Background Contrast Check](../../tests/check_fleet_readability.gd) turned off the engine glow and the launch effect and fixed the 30 to 22.5°, respectively. Even one channel of RGB against the background has turned on pixels that have changed over 24/255. At one or more of the two backgrounds, even in the dark universe, the highest percentage of pixels exceeded the standard was slice stack 85.3% and quadrant 60.4%. The dark borders of the oblique sheet are more pronounced on bright planets. A measurement of a one-way stop screen, which requires a separate check of the identification rate or mobile performance of the person on the move.

## Retest

Specify a new output folder in the storage root. [Fleet Inspection](../../tests/check_fleet_review.py) stops when ship class and seed are missing or overlapped with by action. `--bake` creates a non-existent group and verifies existing groups. I use `--views` to check out the data I have already exported.

```powershell
$py = '.\bpyenv\Scripts\python.exe'
$root = 'out/phase29_recheck'
foreach ($look in 'vanguard', 'corsair', 'sovereign') {
    $pack = "$root/$look"
    & $py shipkit.py build --profile game --look $look --per-role 10 --out $pack
    & $py shipkit.py check --look $look --per-role 10 --contacts "$pack/contacts.csv"
    & $py shipkit.py quality "$pack/game" --out "$pack/audit"
}
& $py tests/check_fleet_review.py $root --bake
& $py shipkit.py build --profile both --per-role 3 --out "$root/profiles"
& $py tests/check_profiles.py "$root/profiles"
& $py shipkit.py quality "$root/profiles/game" --rebuild fighter_02,destroyer_03,cruiser_03,battleship_03 --out "$root/repeat"
& $py -m unittest discover -s tests
```

The result is left with `pairs.csv` and by fraction `audit/index.html`. In this test, the top 4 single-regeneration results were matched and passed the unit test 210. [Compare Image Generator](../../tests/render_fleet_grid.gd) reads GLB directly from Godot and stores it in `boards/`.

```powershell
$godot = (Get-ChildItem -LiteralPath out/tools/godot -Filter '*.exe' | Select-Object -First 1).FullName
$grid = (Resolve-Path -LiteralPath tests/render_fleet_grid.gd).Path
$dir = (Resolve-Path -LiteralPath $root).Path
& $godot --path pixelplanets --rendering-method gl_compatibility --resolution 1332x986 -s $grid -- $dir fighter corvette frigate destroyer cruiser transport miner carrier battleship freighter
& $py pixelplanets/examples/battle/make.py "$root/profiles/game" "$root/battle" stack
& $py shipkit.py pixel ships "$root/profiles/game" --supersample 2 --out "$root/top"
& $py shipkit.py pixel ships "$root/profiles/game" --projection oblique --supersample 2 --out "$root/battle/sheets"
& $godot --headless --path "$root/battle" --import
$contrast = (Resolve-Path -LiteralPath tests/check_fleet_readability.gd).Path
& $godot --path "$root/battle" --rendering-method gl_compatibility -s $contrast
```
