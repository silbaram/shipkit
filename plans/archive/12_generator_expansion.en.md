# Phase 12 · Extending the generator

[한국어](12_generator_expansion.md) · **English**

**2026-12-20 · Completed four demonstration functions and PC verification** · [Development plan](../development_plan.en.md) · [Validate the remaining threads](../development_plan.en.md#device-tests) · [Phase 11 Molding Improvement](11_design_refinement.en.md)

The default creation method is maintained. You can choose from six forms of Vanguard frigate and a by-faction wear. The mobile 100 and GLES3 markings remain in practice.

## Trial application results

| Item | Checked Difference | Decision |
|---|---|---|
| Purpose | Early, improved, medium, armament-type rail turret 1 · 2 · 3 tile side glove 0 · 1 · 3 section | Vanguard frigate keeps it as a selection feature. The other ship class sets the common structure by faction first. |
| mission variant | anti-aircraft turret 4, missile vertical launcher 3 bundle, reconnaissance horizontal antenna | Apply to appearance and armament placement. Recon sensor behavior and mission-specific AI are out of range. |
| Cialis | In the 11-stage 90 ships, the 21 pair exceeded both criteria. | There is a difference in size and armor. Auto restocking is pending. |
| wear | The nozzle is painted with heat discoloration, replacement panel, edge wear by faction strength. | Default is Off. Does not add textures and materials. |

## How seeds affect variants

- [x] Keep the [by Faction Essential](../../design_system/tokens/silhouettes.json). If the `escort` series seed is the same, then the single-order hull, the rider, the length and the hull number are the same, and the lower bridge of R 0 and the louver propulsion of R 2, and the central vertical launcher are left.
- [x] Within the range of [Typed Equipment](../../docs/04_roles.en.md#vanguard-frigates), according to the seed, draw barrel count, glove thickness, launcher cell count and antenna width. Try again in the balance check to maintain common structure and equipment settings. It does not use the visual weight of the action, function, or object as a lottery probability.
- [x] Seed 0 is a FF -382 and a needle-shaped jockey, and seed 1 is a FF -580 and a cut-out jockey. Missile-type front launchers change from 12 cells to 8 cells, and reconnaissance receivers change from 6 to 4 in a row. Some choices can be repeated.
- [x] 01~06 and 07~12 of `--variant all --per-role 2` are one family seed respectively. Check `family`, `family_seed`, and `variant` of [Power Supply](../../docs/06_output_format.en.md) together because they are a comparison format that shares the same hull number.

## Similarity criteria

Each of the same ship classes aligns the top and side contours of the far mesh with the long axis 48 pixels. The overlap rate divides the sum of the smaller values of the two share by pixels into the sum of the larger values. They are similar in shape, shape, and shape, and they are similar in shape.

The standard is **Top view and side 90% or higher, mounting configuration 70% or higher**. The action, sequence, and sequence seed match, and separate the different pairs first. The same construction decision also requires a hull and a jockey match.

| Sample | Up / Side / Mounting Configuration | Judgment and Interpretation |
|---|---|---|
| `transport_03` · `21` | 98.2 / 97.6 / 100% | The most similar candidate. Same as hull, jockey, part, and hull number, but the length is 26.2 m and 20.2 m. |
| `freighter_19` · `28` | 99.4 / 92.8 / 83.3% | Nominated. Only 19 has a turret in R 3, so treating the two with the same spacecraft will lose the armament difference. |
| `transport_16` · `28` | 83.2 / 94.6 / 100% | The same configuration or top view is different. If you only inspect the parts, it will be overwritten. |
| `carrier_17` · `20` | 98.7 / 97.4 / 60% | The configuration is similar, but the hangar configuration of F 1 and R 1 is different. |

- 11 stage 90 pairs of 1,305 pairs of similar candidates 21 pairs (carrier 5, transporter 8, large cargo ship 8), Same with 11 pairs. 5 pairs with different configurations or configurations, and other 1,268 pairs.
- Among the 66 pairs of 12 specimens in the family, different 30 pairs of the same seed were classified separately. The 36 pair with different seed is a guitar.
- The reports are `out/phase12/similarity.html` and `out/phase12/family/similarity.html`. Write all pairs to `similarity.csv` in each folder.

## Generation and output checks

- [x] Existing 10 ship class 300 ships, series 30 x 6 type 180 ships passed [Factory Tour](../../docs/09_quality.en.md#variants-and-wear). The series sample did not have a spacecraft that reduced the requested armament.
- [x] I brought back the basic 30's `game` and `hi`. 11 Step by step of each profile GLB ·blueprint·Share texture 69 All the dog files were the same byte. `fleet.json` is different from `seconds`.
- [x] Two pairs of 12s were created with two profiles. Each profile had an 31 file and a time exclusion specification. The game GLB created with `--only frigate_12,frigate_01,frigate_05` also matched. It was the same with 01 and 06 blueprints.
- [x] We compared the basic 30 ships before and after the wear application. Initially, when trimming the corners, the material assignment around the 3's window changed, moving the order of painting the wear back. After modification, the vertex colors of both 30 ships were changed, while positioning, normalization, UV and material allocation, marking and emission material, and sharing texture were maintained.

You can view the four comparative images, reports, and measurements together on the local review page `out/phase12/index.html`. This page and images were created separately for this review. The following command creates a model and similarity report and executes the benchmark.

## Device tests

### 100 ships on PC

2026-12-20 · Windows NucBox EVO-X2 · Ryzen AI MAX+ 395 · Radeon 8060S · Godot 4.7.2 · 1280×720 · Vertical synchronization MSAA Light, sunlight, and shadow. 100 M, far mesh and space backdrop. Repeat the basic `game` 30 species to the 100. Measured for 8 seconds after each 1.5 second. Screen save turned on only by running the star.

| Renderer | Distance and distance (m) | FPS | Average / p95 (ms) | draw calls | Triangle |
|---|---|---:|---:|---:|---:|
| Forward+ Vulkan | far 1,473 | 1,782.3 | 0.56 / 0.71 | 165 | 67,394 |
| | mid 573 | 1,403.2 | 0.71 / 0.86 | 298 | 77,695 |
| | near 373 | 1,234.9 | 0.81 / 0.99 | 493 | 93,798 |
| | inside 28~175 | 1,310.6 | 0.76 / 0.92 | 411 | 98,819 |
| Compatibility OpenGL 3.3 | far 1,473 | 1,619.4 | 0.62 / 0.88 | 305 | 67,394 |
| | mid 573 | 1,199.1 | 0.83 / 1.09 | 603 | 77,714 |
| | near 373 | 838.4 | 1.19 / 1.75 | 815 | 94,522 |
| | inside 28~175 | 1,147.0 | 0.87 / 1.26 | 468 | 99,064 |

Both renderers have the largest p95 near. The first frame was forward+ 26 ms, and compatibility 30,143 ms. This time is lost in interval measurements. The FPS is the throughput of the benchmark for vertical synchronization and the monitor is 75 Hz. It does not translate into game performance or mobile performance, including combat logic. The originals are `out/phase12/verified/timed_forward_plus.txt` and `timed_gl_compatibility.txt`.

### Color and Marking

- [x] I read `COLOR_0` on the base 30 and found 33 surfaces of materials that do not apply to the hull. The add-on has applied vertex colors to the built-in `hull` with color properties. I need an [Existing projects are reimported after the add-on renewal](../../docs/07_godot.en.md#hull-color-and-marking-material).
- [x] In the new project, the default 30 ships, the two profiles of the family, each 12 ships, and the 30 ships import warning, error, and the hull color, and the marking material error were both 0. An `get_multiple_md5` file open error was recorded during texture processing when re-importing to an existing temporary project. The material check passed and the new project did not reproduce this error.
- [x] I turned on the directional light and the shadow at the left and right quadrants, and I checked with two renderers. `frigate_01` checked the marking of FF -382 and the side of the hanger at 10.54 · 20.15 m and `carrier_02` at 27.00 · 51.61 m respectively. Even the 90% and 110%, far from the ship transition, left a hull outline and bright spots. A small sign disappears from the distance. No decision was made about the flicker while moving to the stop screen. The screen is located in `verified/markings/` and `verified/vulkan/`.
- [] On mobile, the same 30 type 100 ships records the device, GPU, renderer, resolution, settings, and four-section results. There were no Android devices connected to this environment.
- [] GLES3 On the device, you will see the left and right hull numbers and sentences of the same two spacecraft in a row. Check the depth of the marking and the shadow in the direction of sunlight separately. PC OpenGL Different from measurement.

## Reproduction commands

```sh
python shipkit.py check --per-role 30 --wear
python shipkit.py check --variant all --per-role 30 --wear
python shipkit.py build --profile both --out out/phase12/baseline
python shipkit.py build --profile both --variant all --per-role 2 --wear --out out/phase12/family
python shipkit.py build --profile game --wear --out out/phase12/wear
python shipkit.py build --profile game --roles carrier,transport,freighter --per-role 30 --out out/phase11_after
python shipkit/similarity.py out/phase11_after/game out/phase12
python shipkit/similarity.py out/phase12/family/game out/phase12/family
python shipkit.py bench --pack out/phase12/baseline/game --out bench12
godot --headless --path bench12 --import
godot --headless --path bench12 --script res://check_paint.gd
godot --path bench12 --rendering-method forward_plus --resolution 1280x720 --disable-vsync -- --auto --count=100 --lights=1 --shadows=1 --far=1 --sky=1 --msaa=0 --seconds=8 --warmup=1.5
```

Replace the `forward_plus` of the last command with `gl_compatibility` and run it again under the same conditions. [Benchmark Document](../../docs/08_godot_projects.en.md) has a save path and an execution option.
