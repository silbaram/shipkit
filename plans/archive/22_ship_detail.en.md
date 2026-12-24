# Phase 22 · Ship modeling quality

[한국어](22_ship_detail.md) · **English**

2026-12-22 Completed · [Current plan](../development_plan.en.md) · [PC Follow-up checkup](22_pc_review.en.md) · [Step by step table](../README.en.md) · [21 Level Battle Verification](21_combat_experience.en.md#21-7--integration-tests-and-performance-tuning)

## Goals and Scope

All three fractions of the 10 ship class. You can see ship classes and actions from a distance, you can read the function of propulsion and armor from a distance, and you can choose whether the supports, armor, and paint naturally lead up close. New ship classes and add-ons are pending.

- Apply [Common forming principles](../../design_system/01_principles.en.md) and [by Faction](../../design_system/02_factions.en.md). The angular symmetry structure of the Vanguard, the heavy-duty and exposed frame on one side of the Corsair, and the margin between the surface of the Sovereign and the ring.
- If you change the seed, the length, rider, equipment combination and contour are protected. Recreating the same seed and settings should yield the same result. Similar candidates are directly contrasted and do not hide with automatic re-examination.
- Create commands and maintain [Output Format](../../docs/06_output_format.en.md), socket name and axis, turret rotation range, and combat readings. If you change the backrest or outboard, check the interference and long distance silhouette.

## Implementation sequence

| Phase | Task | Completion judgment |
|---|---|---|
| 22-1 | [base model 30 ships visual audit](#22-1--visual-audit-of-30-base-models) | by faction 10 reviews the ships in five directions and leaves a file name/timeline for the feature to be preserved. |
| 22-2 | [Silhouettes and Parts Couplings](#22-2--silhouettes-and-part-connections) | The roots and ends of the load-bearing supports naturally continue, comparing the intended gaps to whether asymmetry is maintained before and after. |
| 22-3 | [Armature·Panel·Structure](#22-3--armor-panels-and-structures) | Start with a panel that repeats at the same interval as a large blank surface. On the top, bottom and side, the main lumps should be seen first, leaving a small equipment and a sentence spot. |
| 22-4 | [Nozzles and propulsion](#22-4--nozzles-and-propulsion) | The depth of the outer shell, inner wall, and emission is differentiated from the rear. Check the actual engine socket and light center, and the length and distance of the short adjusted engine glow. |
| 22-5 | [Turret·barrel·launcher](#22-5--turrets-barrels-and-launchers) | [Weapon-specific form](../../design_system/03_weapons.en.md)Check the gun, armor, gun and launcher. During rotation and elevation, hull interference is checked to ensure that the position and weapon configuration do not change. |
| 22-6 | [material·paint·wear·marking](#22-6--materials-paint-wear-and-markings) | In the same light, distinguish between gloves and mechanical material. by action Check before and after setting color, left and right hull number, sentence readability, wear. |
| 22-7 | [Faction consistency and seed diversity](#22-7--faction-consistency-and-seed-variety) | The base model 300 is divided into 90 and 210 and compared to [Existing two samples](../README.en.md#comparison-samples). distinguish between similar candidates and actual duplicates, and check each of the mission variants of the same series and the variations of the different seeds. |
| 22-8 | [Game Screen Integration Checker](#22-8--integrated-review-in-the-game) | Test flight and 25 vs. 25 and 50 vs. 50 are checked for near, mid, far and LOD transitions. Compare [Frame time·draw calls](../../docs/09_quality.en.md#combat-performance-comparison) with the results of the same Seed's battle and distinguish between untested environments. |

## Workflow by phase

1. Start with a high-priority case. Other ship classes and factions that use the same parts are also selected.
2. I will post the same post-change. The normalized screen determines the size and distance between the outer and the combined screen, and the actual dimensions and game screen.
3. If the model changes, [Factory Tour](../../docs/09_quality.en.md) will check the assembly inspection, `game` · `hi` build and re-import, repeat generation and triangle count. Write down the improvements and remaining issues and move on to the next step.

## 22-1 · Visual audit of 30 base models

**2026-12-22 Complete** · [Standard sample for gaming](../samples/phase22_game.json) · [Compare Render Scripts](../../tests/render_ship_review.py) · [22-2 Priority](#priorities-for-22-2)

The base model 30 was reopened in Blender 5.3.1 to review the four-wire, top view, side view, and stern sequences. Each column is Vanguard (`_01`), Corsair (`_02`), and Sovereign (`_03`). As the length of each column is magnified, small nacelles are also seen in the line. Each scene uses the same angle and light, excluding collisions and independent LOD and FAR meshes. Turret and barrel included.

### Findings

- The game 30 and GLB currently have the same name file and bytes as `proto/ships/game`. High quality 30 scale-like spherical rendering. The entire game was reviewed and in high quality, the Corsair fighters and other suspected points were contrasted separately.
- With `quality --rebuild all`, each 30 was recreated for gaming and high quality, confirming the failure of 0. Of the 30, the 9 has a retry suffix on the seed that is confirmed after the balance test. In the post-war comparison, the final seed of `fleet.json` is also matched with the file number.
- 30's `tris.LOD0` total is 137,854's for gaming, and 550,242's for high quality. If you add up to `turrets[].tris` of the Turret, there are 147,882 and 627,836, respectively. This is the geometric value of the group and the actual cost of drawing per frame is measured in 22-8.
- For games, the similar candidate among the 30 pairs that have mated different fractions of the same ship class is the 0 pair. [FAR Configuration Overlap Rate](../../shipkit/silhouettes.py) was the highest in the top view, with `transport_01` and `_03` being 81.84%, and `transport_01` and `_02` being 83.74%. Whether there is sufficient seed change in the same fraction is determined separately in 22-7's 300 ships test.

### Notes by ship class

The file name is the first column of the English name with the by action number and `.glb`. Each column has a feature to keep and a point to look closer and again. Thin or monotonous areas are candidates for a formative review and are checked separately for actual separation or interference.

| ship class | Vanguard `_01` | Corsair `_02` | Sovereign `_03` |
|---|---|---|---|
| fighter `fighter` | The top two views are clear. It looks like the end of a long arm. | Maintains the Gatling gun and exposure frame of the line. In a high-quality top view, there is a black wedge behind the canopy. | The two Fords are clearly in the top view. The connection between the arm end and the ford is tapered. |
| corvette `corvette` | The front turret looks good. The top view's short double support is also checked with the fighter. | You can see the armature boom above. Check the firing range on the side. | Nassel and Hull are read separately. In the top view, check the narrow steps at the end of the arm. |
| frigate `frigate` | Keep the 4 sphere nozzle and louver of stern. There is a wide gap between the top view behind the turret and the bridge. | A long player and one boom are characteristic. Check the spherical tank and truss boundary of the side. | The sides are very thin, so the upper armament and bridge appear to be one line. The top view of the ring is preserved. |
| destroyer `destroyer` | The top view's constant turret and side hull number are visible. The wide middle section is monotonous. | The two bases between the protrusion armament and the body, shown above, are hidden from the side. | The linear optical armament at the line looks small. Maintain the gap between the ring and the body. |
| cruiser `cruiser` | Keep the twigs and abdominal turrets. From the rear glove on the side, you see the border to the rovers. | Maintain the truss next door and the front side armament. Check out the two narrow support sections of the top view. | In the top view, the slanted arm and ring are connected to a short corner. I also check the savant. |
| battleship `battleship` | The split player and the 4 sphere outer nozzle are distinct. The front of the top view is full of gloves. | From the top view, you can see a black triangle where the player, center and stern meet. | The long beam channel and ring are clear. On the side, the hull number and the nacelle's front outline are close. |
| carrier `carrier` | Maintain side hangars and runways. The vertical wall at the end of the runway looks large. | Preserve side hangars and exposure equipment. Check the top view's square cover and launcher boundary. | Maintain a thin hull and hangar on the side. The white color of the gold plate is faint. |
| transport `transport` | The 3 single layer on the side is characteristic. See the fixed structure between containers repeated in the same size. | The deck load and side cargo compartment of the top view are clear. Check the support rails below. | Keep three groups of airtight pods on the side. The connection between the body and the pod is not visible in the top view. |
| heavy freighter `freighter` | The front-end frame is well-read. There are a lot of outliers out there. | Three tanks are clear. See the link between the axes and the spheres on the side. | It preserves the chain of tanks. A small nozzle is lined up on the wide bulkhead of the stern. |
| miner `miner` | There is a mid-career section above. On the side, three drills appear to overlap. | Side drills and ore barrels are obvious. Check the surface repeats in three oreholes of the line. | The emission lens of the cutting arm is well visible on the line. The top view is the emblem and the outer surface. |

### Priorities for 22-2

1. **Corsair Fighter Canopy** · `fighter_02`, Final Seed `fighter-1`. Only one high-quality GLB was opened and reproduced as an existing [Studio Renderer](../../shipkit/rend.py). 660×660 The Left Side of the Top View 433, 335 the plane of the right triangle of normal Z 1 All three points of the normal Z are shaded +1 It was. All the games were in +1.
2. **Joint Contrast** · [Long visor](../../shipkit/parts/canopy_visor_long.json) The bottom length of the attachment 1.15 the Center 0.04 Moving as much. [Canopy Generator](../../shipkit/geometry/superstructure.py) expands this base first at the same height. the Base Length 0.88 In the experiment, the black area disappeared, but it was shortened to glass. Regular corrections ensure that the long visors are proportionate and do not collapse. The dark boundary of `battleship_02` is investigated as a separate cause.
3. **Nassel** · Maintain the open gap of `fighter_01` · `corvette_01` and trim both ends. `fighter_03`· The `cruiser_03`'s nacelle-linked neck and `transport_03`'s pod support contrast the contact and thickness at the top, bottom and stern first. Do not fill the margin between Sovereign's ring and Hull.

Experiments were performed on `out/phase22_1/canopy_test/`. Both trials were passed by re-importing, and the original ratio of GLB was the same as the original high-quality files and bytes. Basic components and generators have not been changed in this stage.

### Repeat the checks

Run `bpy` on the repository root with Python installed. The screen comparison folder uses a new path to preserve the old render. The base file for `quality` is dedicated to the game 30.

```powershell
python shipkit.py build --profile both --per-role 3 --out out/review22
python shipkit.py quality out/review22/game --also out/review22/hi --rebuild all --baseline plans/samples/phase22_game.json --out out/review22/quality
python tests/render_ship_review.py out/review22/game out/review22/views_game
python tests/render_ship_review.py out/review22/hi out/review22/views_hi
```

The local comparison screen for this sample is in `out/phase22_1/index.html`, and the quality report is in `out/phase22_1/quality/index.html`. The original size renders for both profiles are in `review/` and `hi/`, respectively.

## 22-2 · Silhouettes and part connections

**2026-12-22 Complete** · [Test results](#test-results) · [22-3 Priority](#priorities-for-22-3)

I checked the [Case taken from 22-1.](#priorities-for-22-2) again with the same seed. In [Joint regression test](../../tests/test_attachments.py), check the order of canopy, hull chamfer, open wing, nacelle, cargo base and engine socket.

### Changes by faction

| Destination | Causes and Changes | Confirmed Results |
|---|---|---|
| Corsair `fighter_02` | The [Long Canopy](../../shipkit/geometry/superstructure.py) exits from the attachment surface, starting at the 90% length of the deck and restoring the original length 115% and center movement above the jaws. Three types of fighter hulls were also chamfered to the rider `F1`. | Glass proportions and one remained neutral. High Quality Top View 433, 335 The Law of Z 1 +1 It was changed and matched the three-point shade rule. The black wedge around the sentence and below the rider disappeared. |
| Corsair `battleship_02` | On both sides of the short section where the width changes rapidly, [Mocha](../../shipkit/geometry/hull.py) is broken and the face overlaps. [battleship hull](../../shipkit/parts/hull_anvil.json)'s `F1` · `R1`'s `continuous_chamfer`. | The black belt on the front shoulder was gone. Each of the top oblique edges leads to one square face. |
| Vanguard `fighter_01` ·`corvette_01` | The existing gap in [Double Support](../../shipkit/geometry/superstructure.py) was reduced from root to 10%, to end to 8%. | The short arm, the basic arm, and the long arm have a thickness at both ends and penetrate the center. The outer slope and armament end were maintained. The lights moved along the side of the extended end plate. |
| Sovereign `fighter_03` · `corvette_03` · `frigate_03` ·`cruiser_03` | The arm's tilt extends to the inside of the wingtip octagonal nacelle, and one side of the support is lifted. The neck of the connection was widened and the arm was tilted to a flattened inside the nacelle. | The four corners of the cruiser base are equal to 10% of the nacelle radius. The margin between the ring and the hull, the center of the nozzle and the axis were maintained. |
| Sovereign `transport_03` | The [Cargo Ford](../../shipkit/geometry/cargo.py) was superimposed on the original base, but only a black plate appeared to be floating. The outer 60% has a narrow white base, leaving a dark seam on the inner 40% of the base. | You can see the car below the Ford line. The entire depth of the pedestal and Ford centre remained. |

### Limits of before-and-after comparisons

- Corsair corvette `corvette_02`'s `hull_hammerhead` was followed by a chamfer, which changed the range of the revolver from 280° to 310°. Except for this change. In 22-5, this interval and barrel interference are examined together.
- In high-quality `cruiser_03`, the hull's surface center changes, placing the nozzle in the same line on both sides of the boundary rounding the absolute X coordinate. Based on the backmost nozzle of each column in [Export](../../shipkit/export.py), the nozzle with an X difference of less than 1 mm is grouped and aligned left and right.

### Test results

- [New regression test 7 pcs](../../tests/test_attachments.py) the Unit Test 92 The dog passed. The `check --per-role 15` passed all 150. Allowed Strange Spaceships 1 ship, regenerative 50 less armament than requests. 12 ships, less than a triangular target. 23 Squirrel [19-6 Notes](19_preview_and_quality.en.md#19-6--documentation-builds-and-integration-tests) It looks like a count. [Assembly Inspection](../../shipkit/checks.py) calculates only some armament and the triangular lower limit separately.
- `game`· Each `hi` 30 ships passed the re-import. The 9 is different by profile, and the other 21 is the same as the previous GLB byte. The final seed, hull dimension, part list, armament configuration, fire arc and balance determination of all samples remain the same.
- The GLB's parent node transform was combined to match the armament and engine sockets by the same name. The axis was matched and the relative position difference, except for the surface area center movement, was less than 0.008 mm. Separate navigation lights moved from `fighter_01` to about 0.875m and from `corvette_01` to about 0.692m.
- The `quality --rebuild all` re-creates one 60 model each, and the failure is 0. There were no similar candidates when each profile contrasted 30 pairs between fractions of the same ship class.
- Sovereign’s fighter aircraft, corvette, frigate, and cruisers identified the `_03` and `_06` side by side. The `frigate_06`'s support left the flat side of the eight-angle nacelle, limiting half of its thickness to within 40% of the nacelle's radius. All four sides of the 8 ships were inside and passed re-importation and repeat generation checks on both profiles. base model `_03` Two profiles of four GLBs matched byte before the thickness limit was applied.

| base model 30 ships sum | 22-1 hull LOD0 | 22-2 hull LOD0 | 22-1 Turret included | 22-2 Turret included |
|---|---:|---:|---:|---:|
| Game | 137,854 | 137,758 | 147,882 | 147,786 |
| High quality | 550,242 | 550,138 | 627,836 | 627,732 |

Local post-war comparisons are shown in `out/phase22_2/index.html`, inspection models in `out/phase22_2/stable/`, and quality reports in `out/phase22_2/verified/index.html`. You can build on a new path with the command of [Recheck](#repeat-the-checks). The original `out/game` · `out/hi` and `proto/ships` were maintained as contrasts. The real game is played on 22-8.

### Priorities for 22-3

Vanguard `destroyer_01`'s wide bottom glove and `frigate_01`'s turret bridge. The height of the block and structure of the large plate holds the car first, leaving the turret rotation space and the hole number. Compare panels repeated at the same interval with examples of using the same parts in different fractions.

## 22-3 · Armor, panels and structures

**2026-12-22 Complete** · [Glove shape](../../shipkit/geometry/armour.py) · [Placement Rules](../../shipkit/shipspec.py) · [Glove Revolving Test](../../tests/test_armour.py) · [22-4 Priority](#22-4-priority)

### Equipment and plating boundaries

| Destination | Replaced | The Preserved Part |
|---|---|---|
| Vanguard Destroyer `destroyer_01` | The central glove narrowed towards the rider, and the low sided plate, divided into rear maintenance covers. | Only apply when the central lower part is empty from frigate to battleship. Do not touch discs, turrets, existing keel and markings. |
| Vanguard frigate `frigate_01` ·battleship `battleship_01` upper | We measured the actual outside of the vertical launcher and the narrow side of the deck, placing a sloped cover on both sides and a small plate on the front and back. | Keep the shot below the normal height. There is no shortage of battleships, rear decks, cruisers, and swivels. |
| Vanguard frigate Corsair destroyer `destroyer_02` | They put long sided gloves on. The small maintenance cover is placed from Vanguard to the back, from Corsair to the front. | The hull number, emblem and shootout marks were kept in place. |
| Vanguard Vents | Five squares of the same spacing were divided into two pairs, with a deck and a reinforcement in the middle. | I kept the outside and the depth. Corsair three-row, Sovereign two-line arrangement remains the same. |

In the first Xi'an, high-quality chamfers pushed the long seam ends, overturning the two sides of the lower `destroyer_01`. The plate was made inside with a certain width and the groove depth was limited to the reference length of 0.3%. We checked each of the four corresponding sections in the default and the chamfer width 5, 10, 15, 20%, and found that neither of the 20 combinations had any upsides.

### Model and socket comparison

- The base model 30 of the 22-2 is contrasted. The Vanguard 8 and Corsair 1 have changed. The final seed, part list, dimensions, armament and fire arc, hull number, and balance determination remain the same.
- [Sort sockets for multi-stage nacelles](../../shipkit/export.py) is numbered from the bottom of the same column. If the order changes with the chamfer, the nozzle numbers of the two profiles match. The original high-quality `freighter_01` has been adapted to the game order by changing the position of the engine sockets 2, 3 and 6 and 7 respectively. The spacecraft's mesh and nozzles are the same.

| base model 30 ships sum | 22-2 hull LOD0 | 22-3 hull LOD0 | 22-2 Turret included | 22-3 Turret included |
|---|---:|---:|---:|---:|
| Game | 137,758 | 138,188 | 147,786 | 148,216 |
| High quality | 550,138 | 549,956 | 627,732 | 627,550 |

### 22-3 Test results

- [Glove regression test 8 pcs](../../tests/test_armour.py) [Multistage Engine Socket Inspection](../../tests/test_attachments.py) the Unit Test 101 The dog passed.
- The base model 150 passed the assembly test. 12 and triangle count with less armament than requested, and 22, which was below target, were counted separately according to [Existing scan rules](../../shipkit/checks.py). The Vanguard Mission Variant 48 and Corsair Destroyer Mission Variant 12 were fitted with all the required armor.
- Each high quality 30 has passed the re-import. In both profiles, 22-2 and the different 10 species were recreated, confirming that the results were identical. The failure to quality check is 0, and there were no similar candidates among 30 pairs between fractions of the same ship class. The Local Quality Report is on `out/phase22_3/report/index.html`.

On the local comparison screen `out/phase22_3/index.html`, you can see the 6 magnification scene and the five-way render of the 10 ship class. The new model was released on the `out/phase22_3/release/`. `out/game` · `out/hi` and the example game installation have been maintained.

### 22-4 Priority

Compare the Vanguard frigate·battleship’s 4 sphere nozzle, Corsair’s exposure propulsion unit, and Sovereign ring with stern and line. Contrast the depth of the nozzle shell, inner wall, and emission with the socket center, and check the short engine glow and distance switching in the game. In high-quality `destroyer_01`, check with the short black lead shown from 22-2 on the edge of the machine compartment just behind the keel.

## 22-4 · Nozzles and propulsion

**2026-12-22 Complete** · [Nozzle Section](../../shipkit/geometry/engines.py) · [engine glow shader](../../godot/prototype/flight/propulsion.gdshader) · [22-5 Priority](#22-5-priority)

### Close-up comparison of sterns

The 22-3 and 22-4 GLB, made of the same seed, were opened at the Blender, expanding at the front and diagonals based on the center of the nozzle. The outer surface is separated by fraction, and the emission face inside each nozzle is kept in a lump. No new materials were added.

| Destination | Checked issues and fixes |
|---|---|
| Vanguard `frigate_01` ·`battleship_01` | The rim and inner jaws of the 4 sphere nozzle were followed by the same gray color. The two sides of the outer shell were covered with hulls and shared with a shady interior wall. |
| Corsair `fighter_02` ·`frigate_02` | The exposed cylinder looked like a mass. The ring was moved to the exit to reveal its neck, and a two-sided fastener was expressed in four directions. |
| Sovereign `fighter_03` ·`battleship_03` | The dark jaws between the gilt and the emission department were widened and the center cone was given a step. As it accelerated, the central light of the nearest stern point was reduced so that the white light did not cover the middle. |
| Vanguard `destroyer_01` | The chamfer passed over the outer plate where the machine room border and partition met. [Machine room at the bottom of the stern](../../shipkit/geometry/hull.py) first set the number of squares and then widened the border. 2×4 Maintained array and navigational position. |

### Changes in the game

- [engine glow](../../docs/08_godot_projects.en.md#engine-glow-and-flight-trajectories) adjusts the brightness according to the width and angle of view occupied by the screen. The exposure to the entire scene or any other emission material did not change. The central area in the acceleration scene of the Sovereign battleship (1280×720 Screen x 475~804, y 315~394 the City of Hope RGB All three channels. 240 More than a pixel 1,321 Dog 143 Reduced dog. This is a comparison of only two captures of the same sphere.
- The flame is within 24% of the hull. The trajectory maintained a cruising 55%, acceleration 80%, and rapid turn 110%. The projection length is less than 40 pixels and the trajectory is less than 22 pixels. The medium-range beam and the far-range sterne, when zoomed in again, confirmed the trajectory's new beginning.
- Godot The 4.7.2 runs [Nozzle position and engine glow inspection](../../tests/check_propulsion.gd) with PC's Forward+, Mobile, and Compatibility. I checked each 30 socket 156, and the representative 5 ships contrasted the position and direction of the center light with the spray on the real screen. The [FAR Switch](../../tests/check_far.gd) is headless 30 and the [Remote Visibility](../../tests/check_visibility.gd) is forward+. Mobile performance was not measured.

### 22-4 Test results

- [Nozzle section and socket inspection 4 pcs](../../tests/test_nozzles.py), [Cirrus Machine Room Revolving Inspection](../../tests/test_armour.py) the Unit Test 106 The dog passed. The high-quality bottom of the destroyer was tested with the base chamfer width 7.72%, and the inverted triangle was reduced from 12 to 0. The width of 5, 10, 15, and 20% had no upsides to the area.
- The base model 150 passed the assembly test. As a rule, the 12 and the triangle count, which had less armament than the request, counted separately the insane 20. The Vanguard Mission Variant 48 and Corsair Destroyer Mission Variant 12 were fitted with all the required armor.
- Each high quality 30 has passed the re-import. Compared to the 22-3 of the same profile, the final seed, dimensions, parts, armament and fire arc, marking configuration, and balance determination were matched. On the [Compare between profiles](../../tests/check_profiles.py), the difference in the angle of the rotational cannons of the Corsair corvette/destroyer/transport line is the same as 22-3.
- GLB The error perpendicular to the radial axis between the area center of the emission triangle and the engine socket is less than 0.005 mm in both profiles. In the depth direction, the difference between the polygon center and the triangle area center is left. Less than 28.3 mm, within 1.2% of the short diameter of the emission part and at the same level as 22-3. Socket names and axes were retained.

| base model 30 ships sum | 22-3 hull LOD0 | 22-4 hull LOD0 | 22-3 Turret included | 22-4 Turret included | Increase rate |
|---|---:|---:|---:|---:|---:|
| Game | 138,188 | 139,340 | 148,216 | 149,368 | +0.78% |
| High quality | 549,956 | 551,092 | 627,550 | 628,686 | +0.18% |

The `quality --rebuild all` re-created each of the 60 profiles. The results were all identical and there were no similar candidates among the 30 pairs between fractions of the same ship class in each profile. The local comparison screen is `out/phase22_4/index.html` and the quality report is `out/phase22_4/report/index.html`. The inspection model and the test flight project were separated from the `out/phase22_4/release/` and `out/phase22_4/proto/`. `out/game` · `out/hi` and the example game installation have been maintained.

### 22-5 Priority

Corsair `corvette_02`'s hull chamfers and rotors are available. It is then compared to Vanguard's turret pedestal, pedestal, and vertical launcher, and a four-wire view of Sovereign's radial muzzle. When the barrel is rotated or raised, the hull interference, firing position, and armament configuration are examined together.

## 22-5 · Turrets, barrels and launchers

**2026-12-22 Complete** · [Armament Shape](../../shipkit/weapons.py) · [Player and armament boom](../../shipkit/geometry/outfitting.py) · [Regression checking](../../tests/test_weapon_geometry.py) · [22-6 Priority](#22-6-priority)

### Shape comparison

| Destination | Observation and modification |
|---|---|
| Vanguard `frigate_01` ·`cruiser_01` | After the rail turret, the blocks looked across the roof. The bottom was placed on the turret, and both gloves wrapped around the barrel shaft. Turret also has a wide base surface that touches the deck. |
| Vanguard `frigate_01` ·`battleship_01` | A flat hatch of vertical launchers left a border and lowered the inside. The height of the socket from which the missile came was maintained. |
| Corsair `corvette_02` ·`destroyer_02` | The fixed ring covered six guns of the Gatling gun. He dug inside the ring and showed the ammunition box behind the turret. In LOD1, only the fixed ring is pushed back, and in LOD2, barrels are combined into a single mass. |
| Corsair `frigate_02` ·`destroyer_02` | Applying beveled herniation and concave muzzle to autocannon and made a dark wall inside the rocket launcher. When mounted through the armament boom, the Corsair shape settings are delivered. |
| Sovereign `battleship_03` ·`cruiser_03` | Inside the metal border of the laser muzzle was an emission lens. Prism Beam showed a home with a gold guide and lowered the middle of the front jaw to match the slope. |

### Preserve firing arcs and seeds

- If `corvette_02`'s player edge `F1` is trimmed, the barrel will open without touching it. 5° When checked at intervals, the game was open from +50° to +75°, and the high quality was opened from +50° to +65°, both of which became 310°. The hull is left intact and the existing available angles 280° and 290° are put into the regression test, respectively.
- If the entire fixed ring is pushed backward in `destroyer-4`, the angle of contact with the bridge has been changed and the available angles have been increased from 315° to 325°. It has since restored the rotational limit of left and right 155°. The `cruiser-7r1` kept the 260° avaliable by turning the width of the ammunition canisters that had interfered with its neighbor, autocannon.
- The `destroyer-8` with six lasers exceeded the budget 6,800 with a triangular 6,818 during the test. Only the back of the barrel covered in a rotary shaft was omitted, reducing it to 6,782. Re-examination rules and combat levels were maintained.

### Test results

- Unit tests passed the assembly test of 114 and base model 150. Retry the gun. 50 The ship that did less than the request, 12 Squirrel 22-4 Same. A spacecraft that failed to hit the triangle count target was reduced from 20 to 16. Each of the Vanguard mission variant 48 and Corsair/Sovereign destroyer mission variant 12 were fitted with the required armament.
- The Corsair base model 50 was re-matched with the previous code. The final seed, the number of retries, the weapon-specific firing range and the turret rotation limit were the same.
- In contrast to the same profile of 22-4, GLB of 21 of each 30 is different. Final seeding, parts, dimensions, armament configuration and fire arc, marking configuration, balance determination were matched. On the [Compare between profiles](../../tests/check_profiles.py), there are still 3 differences in the existing rotatable cannons of Corsair corvette, destroyer, and transport lines.
- Armament sockets per profile 80 Dog, turn turret 57 Under the Flag 10 Ki, vertical launcher. 5 I checked qi. Subtract the hull origin shift, depending on the shape, and the local coordinate difference between the socket and the rotation axis is less than 0.005 mm. The relative position difference of all non-illuminated sockets until the parent transformation was less than 0.016 mm.
- [Interference Testing](../../shipkit/clearance.py) finds contact with the hull/turret, and examines posture at intervals of 15° from elevation 0° to 75°. In the comparison render, the upper 4 and lower 2 were rotated to 25° and the position was raised to 35°. Do not interpret all rotating positions as a result of testing.
- A separate Godot 4.7.2 project passed missile inspection, Forward+ 1280×720 25 vs. 25 integrated inspection, and hit directing inspection. The number of fragments of the turret head and barrel's LOD0 mesh divided by material remained 146 in both profiles. The cost of the actual battle frame is checked in 22-8.

| base model 30 ships sum | 22-4 hull LOD0 | 22-5 hull LOD0 | 22-4 Turret included | 22-5 Turret included | Increase rate |
|---|---:|---:|---:|---:|---:|
| Game | 139,340 | 140,152 | 149,368 | 151,074 | +1.14% |
| High quality | 551,092 | 556,288 | 628,686 | 641,440 | +2.03% |

Both profiles passed the re-import of 30s. The `quality --rebuild all` re-creates one 60 and confirms that they are all identical. Comparisons between factions of the same ship class did not have similar candidates in the 30 pairs per profile.

The local comparison screen is `out/phase22_5/index.html` and the quality report is `out/phase22_5/quality/index.html`. The `out/phase22_5/checked/` model and the test flight project were installed on the `out/phase22_5/flight_checked/`. `out/game` · `out/hi` and the example game installation have been maintained.

### 22-6 Priority

Compare the white tops of Sovereign Carrier `carrier_03` with the gold, miner `miner_03`. Turn the wear on and off on the same seed of all three fractions, check the contrast between the glove, the mechanical material, the broken panel line in the turret, and the left and right hull numbers and sentences.

## 22-6 · Materials, paint, wear and markings

**2026-12-22 Complete** · [Material and Wear](../../shipkit/paint.py) · [Emblem](../../shipkit/textures/make_decals.py) · [turret UV](../../shipkit/uvbox.py) · [Regression checking](../../tests/test_finish.py) · [22-7 Priority](#22-7-priority)

### Surfaces and markings

- Sovereign sentence 4 put a dark rim of about 2 pixels on the gold stroke of the species. 2048×2048 In Atlas, only the sentence 4 has changed. Obsidian hull number and side gold lines, marking of different fractions, navigation lights and emission maps were maintained.
- The [by Faction](../../design_system/tokens/palette.json) is equipped with the metalloid and rudder of the canopy. In the same lighting, Vanguard's matte gloves were compared with rail turret, Corsair's graphite outer shell with autocannon, Sovereign's bright outer shell and dark barrel.
- In [Export](../../shipkit/export.py), the rotating parts, barrels, and hulls are projected onto the non-seamless part of the existing texture. The pattern of the surrounding deck and the UV direction of the turret were maintained.
- The `--wear`'s scratches were limited to a small side being rounded outwards. The two adjacent sides share one selection result for the same corner. The nozzle heat discoloration and replacement panels were maintained. Default is off.

### Inspect emblems under identical lighting

| Tops Text | Game 22-5 → 22-6 | High quality 22-5 → 22-6 |
|---|---:|---:|
| carrier `carrier_03` | 8.0 → 65.6 | 5.8 → 80.7 |
| miner `miner_03` | 13.2 → 68.6 | 7.6 → 86.9 |

The value is the brightness difference (0~255) between the upper edge of the ring and the surrounding outer panel in the 820×454 extended render. In the central 40 column, the brightness of each outer plate was obtained with the maximum difference between the center and boundary intervals and recorded the median of the values of the 40. This is a measurement limited to these two scenes, and the actual battle distance and illumination are checked in 22-8.

### Test results

- Unit test 119 and base model 150 ships assembly test with wear. 50 retry, 12 with less armament than request and 16 with less than the triple count target, is the same number as 22-5.
- Game and high-quality 30s were taken back and contrasted with the same profile of 22-5s. Seat, shape, armament and fire arc, socket 428 and rotation turret 57 were matched. The LOD0 triangle count with turret is the same as the game 151,074, and the high quality 641,440. Corsair corvette, destroyer, and transport lines have 3 differences.
- Vanguard frigate, Corsair destroyer, Sovereign battleship, carrier, and miner. When the 5's game model turned on the wear, only the color of the triangular vertex attribute changed.
- `quality --rebuild all` Game 30 ships, High Quality 30 ships, wear the game. 5 Individually regenerate the ships. 65 The dogs all agreed. In the same ship class and other fraction comparisons of base models, there were no similar candidates among the 30 pairs per profile.
- In a separate Godot 4.7.2 project, Forward+ 1280×720 passed the 25 vs. 25 integration and hit inspection and the 50 vs. 50 propulsion inspection.

The local comparison screen is `out/phase22_6/index.html`. When you change the profile, the zoom screen, full-image, and both hull number photos and quality reports are changed together. The wear comparison was fixed for gaming. The `out/phase22_6/release/`, `out/phase22_6/weathered/`, and `out/phase22_6/flight_checked/` test flights were installed. `out/game` · `out/hi` and the example game installation have been maintained.

### 22-7 Priority

The carrier, transport, and large cargo ship 90 and the other 7 ship class 210 are contrasted with [Original Sample](../README.en.md#comparison-samples) respectively. In the same ship class·faction, check the ship with a side-by-side view that looks similar to the seed elsewhere. The features shared by the same series of mission variants are recorded separately, and do not automatically re-examine similar candidates.

## 22-7 · Faction consistency and seed variety

**2026-12-22 Complete** · [corvette](../../shipkit/roles/corvette.json) · [battleship](../../shipkit/roles/battleship.json) · [Assembly](../../shipkit/geometry/blueprint.py) · [The Hull Number.](../../shipkit/geometry/markings.py) · [22-8 Priority](#22-8-priority)

### 300 base models

We used seeds 0–29 for each of the 10 base classes. Following the [existing criteria](../../shipkit/quality_metrics.py), we scaled the longer axis of each far mesh to 48 px. Candidate pairs needed at least 90% overlap in both top and side views and at least 70% agreement on equipment, placement and settings. We found 0 exact geometry duplicates.

| Samples for gaming | The same ship class. | Current Candidates | Keep | New | Dismiss | Finalist |
|---|---:|---:|---:|---:|---:|---:|
| [Carrier·Transporter·Large cargo ship 90 ships](../samples/phase22_cargo.json) | 1,305 | [2](../samples/phase14_sample.json) | 2 | 1 | 0 | 3 |
| [The other 7 ship class 210 ships](../samples/phase22_other.json) | 3,045 | [21](../samples/phase15_other.json) | 9 | 3 | 12 | 12 |
| Total | 4,350 | 23 | 11 | 4 | 12 | 15 |

- No spacecraft has changed the final seed in the previous two specimens. 22-6 Soon after, the 300 scale candidate was an 23 pair. Here the corvette 6 pair and the battleship 2 pair are released. New 4 pairs compared to previous samples: destroyer 07 · 13 and 24 · 27, cruiser 21 · 24, transporter 12The 27 was nominated before this dimension adjustment.
- The final 15 pair came from the same fraction 1,350 pair. Battleship 5 pair, destroyer 4 pair, cruiser/transporter 2 pair, corvette/large cargo ship 1 pair. Among the other pairs of action 3,000, Sovereign·Vanguard destroyer 09·28 overlapped the top view 94.20%, and the side 91.15%, but the equipment match was 9.09%.

### Shape changes with identical equipment

After selecting the equipment, the [Independent Dimensions Random Number](../../docs/03_parts_and_recipes.en.md#hull-and-equipment-ranges-shape_ranges) was used. The assembly rules of Corsair and the mission variant were maintained. Table P95 is the 95th percentile for each pair of fraction 135 in the ship class.

| 22-6 → 22-7 | Similar Candidates | Top P95 | Side P95 | LOD0 triangle total for games with turret |
|---|---:|---:|---:|---:|
| Corvette 30 ships | 7 → 1 | 94.11 → 81.14% | 94.16 → 93.62% | 113,370 → 113,370 |
| Battleship 30 | 7 → 5 | 97.63 → 94.64% | 95.02 → 93.75% | 175,652 → 175,710 |

- Corvette changed the length and position of the support. Vanguard's double supports vary in forward angle, and Sovereign's end height. Vanguard 04 · 19's top view overlap rate has been reduced from 96.32% to 81.94%. Sovereign 12 and 24 still overlap with top view 93.75% and side 97.34%.
- The battleship moved Nassel back and forth from the base. Vanguard 04 · 10's top view overlap rate has been reduced from 98.99% to 87.13%. In a test that adjusted the stern length, one armament of Sovereign 06 was omitted. Reduced the length of the sovereign nacelle movement from ± 0.24 to ± 0.18 to secure a hull number.
- Vanguard chooses the side where the Hull number does not cover. Sovereign finds a hull number at a narrower interval next to the moving nacell. There was no ray screening of the 1,568 inside the edge of the letter on either side of the corvette·battleship 40 of the two actions. Time is a star check.

### Test results for 216 mission variants

- Each fraction 36 mission variant was applied to seed 0 and 1, wear. The 396 pair of the same series and the same seed had the same number of hulls, jockeys, and engines, and different equipment configurations. Other candidates for the seed 504 pair are the Vanguard 16 pair, Corsair 15 pair, and Sovereign 19 pair. Of the total 50 pairs, the 43 pairs were on the same mission. Separated from base model statistics.
- [Unit Inspection](../../tests/test_quality.py) 124 and base model assembly passed 300 ships. Assembly retry 94 times, specific type 2 ships, spacecraft 25 ships with less armament than request, triangular target lower than 25 ships. The game base model and mission variant 516 were reimported, and the quality test showed no shape duplication, missing essential features, and failure of joining and turning inspection.
- The 39 GLB of the corvette/battleship 60 was changed. There are 1 types of gaming armament 270, the firing arc and engine armament socket names and orientations. The vertical launcher 13 of the 11 ships is up to 10.62 cm in height from the hull. The Vanguard battleship 01 has been added with an additional taillight, bringing the light sockets from 6 to 7.
- Regenerating the 60 game-profile ships separately reproduced the same output. All 60 ships in each profile passed reimport and quality checks. The [profile comparison](../../tests/check_profiles.py) showed differences of 5–10° in available firing arcs on corvettes 02·14 and battleships 05·08·17·21·27. Mechanical rotation limits match. Each model uses its own firing arcs.
- The Vanguard battleship 19 has a game map of 77.97m and high quality of 77.75m due to the distance that the player marks even in the original design. The two values were matched by 77.74m using the impactor map, including the barrel that stopped at [Export](../../shipkit/export.py). Added [Regression checking](../../tests/test_seed.py). With this correction, only base model 10 maps were recorded, and GLB was maintained.
- Godot 4.7.2 In Forward+ 1280×720, 25 vs. 25 integration tests and 50 vs. 50 propulsion tests were passed. Local `out/phase22_7/index.html` comparisons, leftover candidate 15 pairs, fraction comparisons and mission variants were collected. The test project is `out/phase22_7/flight_release/`. Existing output folders and example game installations were maintained.

Retesting uses the 90 and 210 build conditions of [Reproduction of the base model](14_silhouettes_and_families.en.md#redo). `quality --baseline` Each `plans/samples/phase22_cargo.json` `plans/samples/phase22_other.json` Specified. The mission variant specifies the 10 ship class and applies `--profile game --per-role 2 --variant all --wear` as the by-faction.

### 22-8 Priority

In the test flight, check the hull number and propulsion of battleship 01 · 03, corvette 03 · 22, and see if the two actions of destroyer 09 · 28 are separated from each other at a distance. 25 Compare battle results, frame time, draw calls, and LOD transitions with the same seed in vs. 25 and 50 vs. 50. It distinguishes between the results found in PC and the missing items in mobile performance.

## 22-8 · Integrated review in the game

**2026-12-22 Complete** · [Hull conversion check](../../tests/check_ship_lod.gd) · [How to reproduce](../../docs/09_quality.en.md#hull-transitions-in-the-game-view) · [Frame Measurement](../../tests/profile_battle.gd)

In the same example game, we added an 21-7 archive and a newly created `game` 60 after 22-7, respectively. Each ship class can be arranged in 6 groups. The previous GLB 60s were identical to the existing `proto/ships/game`s, and the newer GLB 60s were the same byte as the corresponding files in 22-7's 300s. The `out/game`, `out/hi`, and `proto` models are supported. In this phase, we added checks and records, as well as game codes and rules of creation.

### Flight and battle views by distance

Godot The 4.7.2 and Radeon 8060 S were the test-flight seed 1s, shooting both sides, the stern, the mid-range, and the transition distances of 90% and 110%. To determine the number not in the 60 bundle, only the following 6s were bundled separately in the 22-7 sample.

| Destination | Confirmed Results |
|---|---|
| Vanguard battleship 01 ·corvette 22 | In terms of receiving light, BB -33 and K -199 are read. At the stern, the square nozzle of the body and both auxiliary nozzles are separated. |
| Sovereign battleship 03 ·corvette 03 | The heart and soul are distinct. The first letter of the battleship BB -38 overlaps with the shadow of Nassel, and the corvette 87 is weak in contrast to its bright outer surface. On the other side, it is difficult to read the hull number. |
| Sovereign destroyer 09 ·Vanguard destroyer 28 | At the distance of the 4 spacecraft, the white nacelle and gray nacelle bands are distinguished. On the FAR and 720p screen, both spacecraft appear to be approximately 40 pixels wide. The difference is light, but it is difficult to hide the action by outline. |

- PC Forward+ 1280×720 · 1920×1080 Mobile·Compatibility 1280×720 Each 6 I checked ships. One color was detected in all 336 readings of the 14 distance sample in round-trip order. Inside the boundary, ±2% has remained in its previous state and has changed once for each exit and entry. In 720 p Forward+, the difference between the base distance hull and FAR detection area was 0~2 pixels per ships.
- In Battle Seed 7, 25 vs. 25 and 50 vs. 50 respectively, the distance was shifted along the 9 seconds of Allied battleship 01. All previous and current groups switched from Forward+ 720 p to the same order. The latest group also passed in 1080 p. The measurement is based on a still screen, and the turret and light were excluded from color checking.
- When drawing only the latest battleship 01 in 720 p, the default number of shapes is the base distance 10% to 5,094, in 90%. There were 590 and 110% to 826. Since FAR contains a stop turret, it can be more numerous than the previous step where only the hull is visible. The full cost of the battle screen is compared in the table below.

### Combat outcomes and reproducibility

The Auto Battle 7, 16 Speed, background off, spaceship light up and running. The surviving numbers are the Vanguard-Sovereign Coalition and the Corsair Order, which also includes spacecraft without armor. Run each condition twice to see if the odds, end times, survival numbers, shooting and damage stats are the same.

| Scale | 21-7 Model | 22-7 Model |
|---|---|---|
| 25 Great 25 | Corsair Win · 3 min 30 sec · 2 / 3 | Union Win · 3 min 19 sec · 5 / 0 |
| 50 Great 50 | Corsair Win · 4 min 29 sec · 3 / 2 | Corsair Win · 4 min 20 sec · 0 / 5 |

The two groups are the same as the final seed, parts, recorded maps, and the 163 type of weapon, and the fire arc. `size_m` is different from 9. [Reset the game's spaceship](../../godot/prototype/ship.gd) is an imported mesh boundary box that calculates the length, the radii and the turret size. After passing through [Fleet deployment and by ship class calibration](../../godot/prototype/battle/formation.gd), the maximum variation at both scales was the determination radius 5.37% (corvette 04), the maximum health 0.42%, and the expected damage 1.05% per second. The order of the files was the same, but there were differences from the beginning. The battle constants remained, but the actual calculations and results were different. As a result of one seed, it is not possible to determine the single cause of the overall win-rate or loss change.

### PC measurements

Forward+ 1280×720, Seed 7, Background and HUD, vertical sync off, two bundles alternately performed with Dummy audio three times. Each frame progressed in 1/60 seconds, and the 240 frame was measured after 90 frame preparation by scene. Each column has three medians: 21-7 on the left and 22-7 on the right. Three times in the same group were matched by a scene-by-scene `state`. The difference between the two groups is also in the battle state.

| Scene | P50 (ms) | P95 (ms) | Average draw calls per frame |
|---|---:|---:|---:|
| 25 Commanding the 25 | 2.675 → 2.787 | 3.585 → 3.613 | 509.7 → 509.3 |
| 50 Commanding the 50 | 5.473 → 4.711 | 7.332 → 6.651 | 755.0 → 755.0 |
| 25 Vs 25 | 2.531 → 2.609 | 3.206 → 3.355 | 349.8 → 349.8 |
| 50 Vs 50 | 5.114 → 4.427 | 8.328 → 7.043 | 565.2 → 562.9 |
| 50 Vs 50 Close-up | 4.103 → 4.171 | 5.114 → 5.508 | 385.3 → 382.5 |
| Test flight | 1.609 → 1.699 | 1.818 → 1.870 | 197.7 → 197.7 |

50 P95 vs. 50 close-up increased 0.394ms. For a short period of time, you need to make sure that there is the same difference. Mobile device performance, marking blinks when moving in real life, and actual sound listening are left on the [Device testing](../development_plan.en.md#device-tests).

Unit inspection 124 and the latest 60 ships for gaming have passed quality inspection. The Godot's FAR, Missile, Integration, Visibility, Camera, Propulsion, Hit, Combat HUD, Command, and Sound tests also failed. The local checkerboard is `out/phase22_8/index.html`, and the latest 60 is `out/phase22_8/after/project.godot`.

## Follow-up review of distant silhouettes and hull numbers

**2026-12-22 Complete** · [destroyer recipe](../../shipkit/roles/destroyer.json) · [The Hull Number.](../../shipkit/geometry/markings.py) · [by Faction](../../design_system/02_factions.en.md) · [Check Method](../../docs/09_quality.en.md#hull-transitions-in-the-game-view)

### Sovereign propulsion and side markings

- If the base model Sovereign destroyer draws a short support and a wingtip ring nacelle together, the support is directed to the player and the nacelle forwards. Xi'an has also changed the size of the specimens unrelated to 03's stern light, which is attached directly to the hull. 30 ships. 09 · 12 · 21 The height and width were changed and the battlefield was maintained.
- The front and back spacing of the destroyer 09's two-sided nozzles and the central nozzle were reduced from 2.60m to 0.36m. Vanguard 28 is an 2.90m. Two top view overlaps compared to [FAR Mesh Projection](../../shipkit/silhouettes.py) were reduced from 94.20% to 65.12%, and from 91.15% to 80.65%. Vanguard and Sovereign destroyer In each 10 pair of 100 pairs, the pair overlapping 90% has been reduced from 1 to 0. It does not measure the true rate of action.
- Sovereign battleships, corvettes, and destroyers prefer not to be hidden from the front and back sides of 12°. When the design size 68% was applied to all three ship classes, the destroyer 09 chose different parts during the assembly retry. For the narrower players of the destroyer, the existing 45% lower limit was applied to preserve the original seed and equipment. The 1,120 inside each letter corner of the hull number was examined in the camera direction of the two sides, the right side and the right side, and the distance of the hull length 1.12 spacecraft, so that there was no cover in the 4,480 rays.
- The battleship BB -38 is visible from the front of the nassel, while the corvette K -87 is visible from the rear. Raised the roughness of [Marking and lamp common material](../../shipkit/paint.py) from 0.45 to 0.85. Emission strength and hull number are maintained. the Xi'an City Hall 720 p On the side screen, the Hull Number area brightness difference(P90 − P10, 0~255 BB) -38 74 → 97, K -87 54 → 89 It was. Comparing the two scenes. On the other side, it’s still hard to read.

### Battle comparison by seed

In Godot 4.7.2 we ran 70 battles across 5 bundles, two fleet sizes and seeds 1–7. Win counts are for the Vanguard–Sovereign alliance. Each cell shows the seven outcomes in seed order, with `연` for an alliance victory and `커` for a Corsair victory.

| Model bundle | 25 vs. 25 | 50 vs. 50 |
|---|---|---|
| 21-7 baseline | 5 wins · 연커연연연연커 | 3 wins · 커커커연연연커 |
| 22-8 baseline | 4 wins · 커커커연연연연 | 2 wins · 커커커커연연커 |
| After follow-up fixes | 3 wins · 커커커연연연커 | 2 wins · 커커커커연연커 |
| 22-8 with destroyers 09·12 before the fix | 5 wins · 연커커연연연연 | 2 wins · 커커커커연커연 |
| 22-8 with destroyers 09·12 after the fix | 4 wins · 연커커연연커연 | 4 wins · 커커커연연연연 |

- The basic 60 had the same final seed, part list, recording dimensions, weapon and socket information as compared to the 22-8. Vanguard and Corsair 40's GLB also matched. Godot The determination radius obtained from this mesh was up to 0.105%, and the maximum health after the ship class correction was up to 0.014%. The winner was changed only in 25 vs 25 seed 7.
- In the basic group, there is no shape-changing destroyer. In a separate comparison, 22-8's Sovereign Destroyer 03 and 06 were replaced by 09 and 12 to secure the remaining 58. 25 25, 09, 50, and 50 were both 09 and 12. 09's decision radius has been increased from 6.537m to 6.840m. After the ship class correction, the expected damage difference per second was up to 0.95%. The winner was changed in 25 vs. 25 seed 6 and 50 vs. 50 seed 4 and 6.
- The multiplier change direction varies depending on the size and the small sample of the weaponry/by ship class battle constants were maintained. The battle was carried out in `--headless --fixed-fps 20 -- --auto --speed=16 --sky=0 --lights=1 --size=small --seed=1`, replacing `small` and `large`. Seed 7 21-7 22-8 All the previous records, defeats, ending times, and shooting and damage statistics matched.

### Verification and execution

Sovereign battleship, corvette, and destroyer Each 10 ships has been reintroduced and passed quality tests for both gaming and high quality. In each profile, the battleship 03, corvette 03, and destroyer 09, 12, and 21 were independently reproduced to match. The 30 armament and fire arcs were maintained. Compared with high quality for gaming, the shooting angle of each laser turret of battleship 21, 27, and destroyer 12, 21, and 24 differed by 10°.

PC's Forward+, Mobile, Compatibility 1280×720 passed each 8 conversion test 336. Real mobile device measurements remain. You can compare screen and combat history in Local `out/phase22_followup/index.html`. Default 60 ships `out/phase22_followup/release/project.godot`, destroyer 09 · 12 · 21 including test flights. 8 ships `out/phase22_followup/trial_final/project.godot` Run. The basic installation `proto/` was maintained.
