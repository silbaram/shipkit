# Benchmark a fleet in Godot

[한국어](benchmark.md) · **English**

[Shipkit](../../README.en.md) · [User guides](../README.en.md#find-a-guide-by-task) · [Studio screen guide](../12_studio_screen_guide.en.md)

Use the same fleet and camera to compare renderers, shadows and backdrops. The [3D star system settings](space.en.md) apply to both the benchmark and test flight.

[Benchmark](#benchmark) · [Sample measurements](#sample-measurements) · [Battle Performance Measurement](prototype.en.md#sample-combat-measurements)

## Benchmark

[Phase 12 PC 100 ships](../../plans/archive/12_generator_expansion.en.md#device-tests) has Godot 4.7.2's forward+ and compatibility results. Existing projects need to copy the latest add-on and bring back GLB to apply the hull color correction.

When I launch a spaceship 100 on my PC or mobile phone, I make the Godot project a command that measures how much the frame is.

> If an older `bench/` folder has no `.shipkit-project.json`, add `--out out/bench-32` to the generation command and use `--path out/bench-32` in Godot. See [how refreshes protect your files](../08_godot_projects.en.md#choosing-and-refreshing-the-output-folder).

```
python shipkit.py bench                                   # Create bench/ with scene, add-on, lights, backdrop and 30 game ships (3 per class)
python shipkit.py bench --pack out/game                   # Reuse a pack without bpy
python shipkit.py bench --renderer gl_compatibility       # Use Compatibility on every device
python shipkit.py bench --backdrop 폴더                    # Replace 폴더 with an output directory from backdrop/bodies_test.py
python shipkit.py bench --body-seed eclipse-16             # Four new bodies under the same sky
```

**From PC:** Godot Open `bench/project.godot` with 4.6 (take a spaceship when you open it, about 10 seconds). Press F 5 (run), select the number of spacecraft (50/100/200), antialiasing (MSAA off/2 x/ 4 x/ 8 x), light, sun shadow, far mesh, space backdrop (Space sky and planes), and press Start. If you see the result table after 45 second, click Copy results to paste it. The results are also stored in `user://shipkit_bench.txt` (the path is shown on the screen). You can also use the command line without an editor: the first time you import a spaceship into `godot --headless --import --path bench`, `godot --path bench -- --auto` immediately prints the stock results and ends. We can add `--count=200 --msaa=4 --lights=0 --shadows=0 --far=0 --sky=0 --seconds=8 --out=결과.txt`.

**On your phone (Android):** Godot Prepare only once in the editor. Download the template from Editor → Export Template Management, and put the Android SDK and JDK paths in Editor Settings → Export → Android. Then, in Project → Export, add the Android preset and export it to APK to install it on your phone, or turn on and connect to USB debugging on your phone and click Run One-Click (Android icon) on the top right of the editor. Texture's mobile compression (ETC2/ASTC) was pre-lit into the project. Your iPhone must have Mac and Xcode (exported to the Xcode project). For more information, see the Godot document "Exporting for Android".

**Renderer:** If you don't decide. PC Forward+ is a mobile renderer. Godot default). If you want to make your game compatible (GLES3, old phones and the web), you have to use it: `--renderer gl_compatibility` or PC to run it on `godot --path bench --rendering-method gl_compatibility`. It says a renderer on the first head.

**Tag:** The spacecraft alternates all types of `ships/game` (4~5 for each 100), and scatters the seed to the fixed grid. Same ship every time. The camera rotates through four intervals, taking 1.5 seconds and then 8 seconds after each interval. I'm going to go through four sections before I recover and precompile my first shader.

| Section | Camera | What's visible |
|---|---|---|
| far | 1,200 m at the edge of the fleet | All ships have far mesh. |
| mid | 300 m from the edge | 20 The LOD is a small, far-mesh spacecraft. |
| near | 100 m from the edge | Spaceships in front of you are the best. |
| inside | Flying between the fleet floor. | Spaceship 20~130 m away, light and shadow nearby |

Columns in the result table: `fps` (average), `ms_avg` · `ms_med` (frame time average and middle value), `ms_p95` · `ms_p99` (frame 95% · 99% is faster). `ms_worst`, `gpu_ms` (Time spent on GPU in one frame, only when the driver tells you. Or `-`), `cpu_ms` (the CPU time spent on rendering), `draws` (draw calls), `tris` (triangle), `objects` (green object), they're all framed. 60 fps is 16.7 ms and 30 fps is 33.3 ms. At the beginning, it contains the device, GPU, renderer, screen size, vertical synchronization, load time, and video memory.

- Phones often fail to turn off vertical synchronization. Then fps will stop at the screen refresh rate (60/90/120), so look at `gpu_ms` and `ms_p95`.
- Your phone slows down when it's hot. Turn it two or three times and compare it.
- If you run `bench` again in the same folder, just change the kit files (scenes, scripts, `project.godot`, add-ons, folds) and leave the rest (export settings, `.godot`). We don't bring the same ship back.
- `bench` `proto` `--out` Please specify two folders for your creation. For example, you can use `--out out/flight`. Specifying an original folder, such as `godot/benchmark` or `godot/prototype`, stops the file before it is written and guides you through a different path.

- The first run can be slow to compile shaders. Before recovery, most scans are blocked, but if the numbers are odd, try to do it again.

**Anti-aliasing:** The base is off. If you turn on Anti-aliasing (MSAA) or `--msaa=4` in the menu and compare the two results of the string, you will see the cost of MSAA on that device. The result is written as `MSAA off`/`4x` at the end of the screen line of the first head. In this container (Compatibility, 1280×720, 100), the MSAA 4 x used an extra 28 MB of video memory (70 → 98 MB). The cost of the frame is software rendering, so we can't do it here.

**Space backdrop:** The background selected by the owner is on by default. It's a smooth sky (cosmic color nebula), a calmly colored pixel star, a planet, a moon (made from seed `shipkit-1`, `backdrop/`). It's like playing with a background. To see the cost of the background, turn it on and off on the same device once (space sky and planes or `--sky=0`) to compare the two results. The result is written as `space backdrop on`/`off` at the end of the fleet line at the first head.

- Sky: Take 1024px 6 as a sky shader, and get ambient light from the sky. Cotton textures compress VRAM like a game (PC for BPTC, and phone ASTC, 1 for each face). The smaller S3TC/ETC2 (0.5 MB each) made the dark nebula darker and did not use the star green.
- The basic star system has stars (150 km), gas planets (55 km), terrestrial planets (12 km) and moons. If you fly sideways, the nearest terrestrial planet moves more on the screen than the distant gas planet. As you approach the surface, you can see the shadows under the clouds and the sunsets on the horizon. You can see it in [Compare Flight Screens](../../plans/archive/30_planet_depth.en.md#compare-flight-screens).
- The first line is `shipkit benchmark 12`. Even if you turn off the background in the basic arrangement, the direction of light on the spacecraft is the same. The `system` line shows the number of star system seeds and planets and moons. Please see [Post-war results measured with the same 100](../../plans/archive/16_celestial_detail.en.md#pc-measurement).
- If you want to do it in a different background, add `--backdrop 폴더` (the `backdrop/bodies_test.py` result). In `godot/benchmark/backdrop/`, copy only the background and terrain required for the star system. If the required files are missing, stop before copying.

## Sample measurements

At that time, the measurement environment GPU none, llvmpipe·lavapipe software rendering, 1280×720, game board 24 Bell 100 ships, they've all turned three Renderers to the end. Here, the frame value is meaningless, just refer to the draw calls and triangles (incl. a shadow, per frame). When you turn on space backdrop (50 ships, Compatibility) draw calls increase 3 in far·mid·near (155/318/500, 152/315/497) video memory increase 24 MB (67 → 91 MB). At that time, the measurement environment slowed down a few spaceships by releasing the BPTC software to turn on the background, and the actual GPU would release this format into hardware. I know I'll see you on the device.

| Section | Compatibility | Mobile | Forward+ |
|---|---|---|---|
| far (to the center 1,409 m) | 302 / 8.1 only | 202 / 8.1 only | 189 / 8.1 only |
| mid (509 m) | 582 / 9.9 only | 354 / 10.0 only | 332 / 10.0 only |
| near (309 m) | 894 / 16.6 only | 498 / 16.6 only | 491 / 16.6 only |
| inside | 542 / 19.9 only | 209 / 20.0 only | 481 / 20.1 only |

The 302s are far mesh 200s (material 2s for each spaceship) and light 100s (one for each spaceship). When the far mesh is turned off, the far section increases to 1,003. If you have 200, you have 602~1,406 in Compatibility, and only triangles 16 to 27. The container's Mobile renderer first loaded the ship a few times, stopped for a few minutes, and then it worked fine (the software Vulkan, which may differ from the actual device).
