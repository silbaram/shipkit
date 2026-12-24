# Phase 23 · PixelPlanets integration review

[한국어](23_pixelplanets_review.md) · **English**

2026-12-22 · Records at the time of pre-review · [Current plan](../development_plan.en.md) · [Stage 22](22_ship_detail.en.md) · [Step by step table](../README.en.md)

> All production tools were subsequently migrated in [phase 23](23_pixelplanets.en.md). This document records the comparison and initial decisions before integration.

## Decisions

**The entire repository is reserved and preserves the PixelPlanets source and history.** Shipkit's 3D celestial body and the game remained in place until the end of [22-8 Integrated Inspection](22_ship_detail.en.md#22-8--integrated-review-in-the-game). 2D When there is a demand for production, a separate tool is examined for introduction. If it does, it starts with a space shuttle switch.

- The objective of running the basic game independently is already met. Maintain a path that uses `build` · `proto` · `bench` without the original repository.
- The original code is needed for the purpose of burning back to the previous picture or creating assets for the 2D game. [The Celestial Body Test](../../backdrop/bodies_test.py#L28) and [--planets option of fleet test](../../backdrop/fleet_test.py#L97) refer to `PIXELPLANETS` and use external projects.
- The original 2D app and GUI, how to write text specifications, 2D star system editing, unique shaders and examples have independent uses. The entire pre-existing and pre-existing process is decided separately.

| Choice. | What you get | Cost and Judgment |
|---|---|---|
| Stay current | You can play the basic game and the background as you do now. | The remodeling of the old painting requires a star check-out. |
| Connect only the tools you need | The same spacecraft GLB is also used in the 2D game. Renders the original celestial body separately only for users who want it. | Compatability checks for converters and file formats. 2D Recommended when production is needed. |
| Merge All Sources | Manage 2D and 3D sources, tools, examples, and history from one repository. | Two Godot projects, separate renderer settings, different seed and orbital formats, GUI, and two test bundles must be maintained. There is no shortage of these costs in the current product range. |

## Existing overlap

The [PixelPlanets main](https://github.com/silbaram/pixelplanets/blob/2f79024f9f441848da192aecc4d98db53777d408/README.md) reviewed is the same as the version written in `2f79024` to [Source of the existing image](../../backdrop/LICENSES.md#pixelplanets-mit-deep-fold). The Shipkit was based on a local 22-5 version. The source sprite and normal map are in the repository, and [Project Generator](../../shipkit/godot_pack/assets.py#L18) checks the image list even in the basic package. If you delete the saved image, the package creation can be broken.

| Area | PixelPlanets | Boundaries to be maintained on Shipkit |
|---|---|---|
| Celestial body surface | [12 Bell Scene](https://github.com/silbaram/pixelplanets/blob/2f79024f9f441848da192aecc4d98db53777d408/render_spec.gd) and individual shaders. Also includes the black hole. | [Celestial body surface 8 species](../../backdrop/sky_body.gd#L24) and Asteroid Belt. Although the names are similar, color control and terrain generation methods are different. |
| Star system | [2D Editor](https://github.com/silbaram/pixelplanets/blob/2f79024f9f441848da192aecc4d98db53777d408/.claude/skills/planet-from-text/planet_tool.py#L520) stores `centre` and `bodies` and creates `Node2D` scenes. | Maintain `star` · `planets` · `moons`, meter distance and orbital motion axis and period of [Type 3](../../backdrop/systems.py). Do not use two `system.json`s in the same folder. |
| Seed | [Check Original Specification](https://github.com/silbaram/pixelplanets/blob/2f79024f9f441848da192aecc4d98db53777d408/.claude/skills/planet-from-text/planet_tool.py#L86) guides the 1,000 unit repetition of the integer seed. | Separate the star system from the surface seed. The same number does not guarantee the same terrain in both tools. |
| Images and actions | Supports multiple resolutions and frames, optional normal map, and [Real-time 2D scene](https://github.com/silbaram/pixelplanets/blob/2f79024f9f441848da192aecc4d98db53777d408/tools/godot/planet_live.gd). | [External Image Paths](../../backdrop/sky_body.gd#L422) reads the entire texture to fit the size. Stop painting and do not play the sheet's columns. Dynamic rotation and orbital motion are left in [Default Background](../../backdrop/README.en.md#generate-a-star-system). |
| Convert ship | [top view renderer](https://github.com/silbaram/pixelplanets/blob/2f79024f9f441848da192aecc4d98db53777d408/tools/ships/bake_ship.gd) and [Sheet Making Machine](https://github.com/silbaram/pixelplanets/blob/2f79024f9f441848da192aecc4d98db53777d408/tools/ships/ship_sprites.py) create color, normal, emission, socket, and Sprite2D scenes in GLB. | The conversion input is a reference texture to the completed GLB. You can print the original mesh and `fleet.json` to a separate folder without modifying it. |
| Text Spec·GUI | There are working instructions for creating JSON in the original app and text. | 2D Automatic conversion to 3D generation settings or add specification edits to Studio is pending. |

## Findings from an isolated environment

For Windows, Godot 4.7.2, NumPy 2.5.5, and review-only Pillow 13.0.0 were used. Only the files needed for the original rendering were imported into the review folder. The original conversion was tested with OpenGL Compatibility and Shipkit Flight Screen with Forward+ 1280×720. A real renderer is needed to bake a picture.

### Three ships

22-5 Three GLBs were converted to 0.3m, 16, and 16 color settings twice per pixel. The output file 18 was matched in bytes. None of the 48 directions had blank spaces and edges.

| ship | One Space | Sockets | The maximum difference between the top view location calculated by GLB |
|---|---:|---:|---:|
| Corsair `fighter_02` | 36×36 | 10 | 0.0058 px |
| Vanguard `frigate_01` | 66×66 | 20 | 0.0070 px |
| Sovereign `battleship_03` | 240×240 | 19 | 0.0041 px |

In the new Godot project, we opened three scenes and identified the selection area of the 48 frame and the socket coordinate rotation 784. Unlike the 3D battle, in which the turret moves independently, the seat is roasted. It is not possible to reproduce the actual turret aiming and firing position.

**The paint problem has to be solved first.** [Shipkit Paint](../../shipkit/paint.py#L1) goes into `COLOR_0`. The original converter does not pass a vertex color setting when creating a new material. The difference between the opaque pixel-by-pixel RGB and the minimum was 5 on the original seat and 2 on the frigate. In the review copy, the vertex color was reflected and was increased to 55 and 75 respectively. The normal Emission Socket JSON was the same. The Corsair fighter looks darker and requires more lighting and pallet adjustment. No changes were made to the GLB to force the vertex color in batches.

### Celestial bodies and backdrops

- The original 12 species were rendered with seed 21, 64 pixels, and 4 frames, as well as [Shipkit Examples](../../backdrop/examples/pixel_planets) and 6. Two PNG 22 runs matched. `Gas giant 1` and `No atmosphere` differ in only two of the four images under these conditions. You can't judge the softness of a motion by the number of frames.
- One-size-fits-all image of a star or gas planet or moon was packaged as an 30 project, but failed on four [Check distance resolution](../../tests/check_backdrop.gd)s. Each celestial body is remade into 16 · 32 · 64 · 128 · 256 · 512 pixels and packaged in `--backdrop`. Phases and [Checking the observation mode boundaries](../../tests/check_observation_edges.gd) passed. These six sizes are standard for inspections. You can even open an external background at one size.
- The same version of the generator also contrasted the existing pictures of the grilled pictures and storage. Color Image 24 Purpose 18 The price of pixels is different. The normal map 18 had different file bytes, but all the decoded pixels were the same. All 42 alphas were matched. The cause of the color difference has not been determined, so do not replace the existing image.

The local comparison screen is `out/phase23_review/index.html`. The original conversion results are in `ships/`, the vertex color experiment in `vertex_sheet/`, and the external background test project in `full_build/`. All are local outputs in the review folder. Original GUI full, text specification creation, 2D star system editing and large real-time scenes, mobile environment excluded from execution validation.

## Proposed integration sequence

Below is a list of what to do when you need an 2D.

| Workflow | Task | Completed or Pending Criteria |
|---|---|---|
| 23-1 | 2D Ship Conversion and Paint Verification | Check the 16 direction of the 10 ship class x 3 fraction. Compare color, emission, and marking with 3D top view and scan for truncated, blank, and socket missing. When the dark hull disappears, the introduction is withheld. |
| 23-2 | External celestial body creation path cleanup | Specifies the specification support scope of the original 12 species. 3D The external background uses a list of still images and sizes, and the animated sheet is separated by a separate 2D output. Investigate existing color differences. |
| 23-3 | Deployment and regression check for selection tools | Python dependencies are read only during conversion. Checks existing commands in an environment with no original checkout with Pillow. The original versions, [Deep - Fold](https://github.com/silbaram/pixelplanets/blob/2f79024f9f441848da192aecc4d98db53777d408/LICENSE) and [Shipkit Software and product notation](../../LICENSE), are written separately. |
| 23-4 | Full Previous Review | Review how the original app, setup, test, example, and history are preserved and the maintenance costs of both projects. The independent user can check to see if they can continue to use the required functionality, and then decide separately whether to keep the original. |

This review did not change the product code or the original repository.
