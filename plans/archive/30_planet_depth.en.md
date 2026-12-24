# Phase 30 · Planetary depth in flight

[한국어](30_planet_depth.md) · **English**

2026-12-23 · Completed implementation and PC inspection · [Plan index](../README.en.md) · [Celestial body implementation](../../backdrop/README.en.md)

At the start of the basic test flight, the Earth-like and gas-planet screen diameters were similar to 170px and 154px, with the two planets and moons gathered at the top of the screen. The nearest planets were large, and the distant planets were small, adjusting their distances and clearing the direction of the spacecraft's progression. When approaching the surface, the height of the cloud and the color of the coastline and horizon allowed us to measure altitude.

## Steps

| Phase | Implementation and verification criteria |
|---|---|
| [x] 30-1 | I've worked with [Basic layout and seed generation](../../backdrop/systems.py). Lowered the nearest planet, moons were examined to see if they covered the spacecraft or any other celestial body. |
| [x] 30-2 · Parallax | 3D coordinates of the moon-asteroid belt are used. In [Check camera movement](../../tests/check_planet_depth.gd), the orbital motion time and gaze direction were fixed, and after moving 500 m, the screen coordinates and projections were checked to see if the difference was less than 0.01px. |
| [x] 30-3 · Cloud | At [Celestial Body Shader](../../backdrop/celestial.gdshader), the cloud layers of Earth-like and marine planets were placed on 0.9% and 1.2% of the radius, respectively. The sun and the sky are visible, and the clouds are visible. |
| [x] 30-4 · Horizon | The length of the eye's passage through the atmosphere changes the concentration of blue light and mixes the warm light between day and night. When the camera enters the atmosphere, it is limited to the distance to the camera. |
| [x] 30-5 · Terrain | At the approach, the existing map was read at smaller intervals to represent the slopes of the rocks and mountains, the boundaries of the shallow seas and coasts, and the condensation inside the clouds. The terrain is shaded and the collision boundary is spherical. |
| [x] 30-6 · Ring | The enemy gave them both. As you get closer, scattered particles and empty belts appear. The asteroid belt was hidden and the rings were examined to see if there was a belt outside the planet. |
| [x] 30-7 · hull | In [Calculation of reflectors](../../backdrop/sky_system.gd), the apparent area of the planets and moons, their bright sides and colors, were combined into one auxiliary light. Check if they are on the same street at night. |
| [x] 30-8 · Check | PC The flight screen of the three renderers was examined, and the frame time of the four scenes in the basic star system was compared before and after. The asteroid 320 and the pixel art Max 512 units per ring were maintained. |

3D Used for example and in the background shared by Benchmark. 2D PixelPlanets Output, spacecraft generation and combat rules were maintained. Projects that were put out there are the same. If you create a new one, a new batch is applied to the same star system seed, and if you repeat the same seed in this version, you get the same result. `system.json` It is maintained by 3.

## Compare Flight Screens

Godot Compare 4.7.2's compatibility renderer, 1280×720, and the basic star system with `fighter_01`. Below is the original image from [Background check](../../tests/check_backdrop.gd).

| Scene | Before Change | After the change |
|---|---|---|
| Departure |![Previous Start Screen](../samples/phase30_opening_before.png) |![Near Earth-like planets and distant gas planets](../samples/phase30_opening.png) |
| Horizon |![Previous Horizon](../samples/phase30_horizon_before.png) |![Clouds and Shadows, Coasts and Rows](../samples/phase30_horizon.png) |

[The Ring and the Planet's Shadow](../samples/phase30_ring.png) · [the Ring Side](../samples/phase30_edge.png) · [mist star system](../samples/phase30_mist.png) · [Daytime Flight of Forward+](../samples/phase30_day.png)

| Default Layout | Street | Radius | Purpose → After | Before moving the screen when moving 500 m sideways → After |
|---|---:|---:|---:|---:|
| Geotype | 12 Keep the km | 1.5 → 1.8 km | 170.4 → 218.0px | 28.2 → 29.9px |
| Gas | 45 → 55 km | 5 Keep the km | 154.3 → 132.6px | 7.6 → 6.6px |

The diameter is the `disc_px` calculated by the engine, except for rings and atmospheres. The basic moon orbits about 3.17 km in 1,200 seconds and passes the center of the eclipse and lunar eclipse, respectively, in about 36.7 and 636.7 seconds. The standard for slowing down the warplane according to the planet's new radius was 36 m and the actual stop height was about 36.06 m.

## PC Measurement

- It has passed all 210 cases, including the [Unit Inspection](../../tests/test_backdrop.py). Seed 0~4,999's deployment and orbital verification have also been passed. From the point of view of the fleet, the first two planets had a diameter ratio of 1.45~2.22 spacecraft and a parallax ratio of 1.98~3.55. The basic star system is fixed.
- In Compatibility, the base configuration and parallax of `mist`, `5821`, and `15` were checked. [Weather](../../tests/check_weather.gd)[Orbit](../../tests/check_orbits.gd), [asteroid belt](../../tests/check_belt.gd), [Set by Seed](../../tests/check_system.gd) and [25 vs. 25 Battle and Test Flight Visibility](../../tests/check_visibility.gd) tests were also passed.
- PC's Forward+ and Mobile also passed basic background and perspective checks. The performance and display quality of mobile devices are left on the [Device testing](../development_plan.en.md#device-tests).

[Measurement Scripts](../../tests/profile_planets.gd) hides spacecraft, effects, and UI on Windows PC, Radeon 8060 S, Compatibility, and 1280×720. Preheat each scene to the 24 frame and subtract the display spacing of the 120 frame. The starting scene shows the entire background, while the close-up scene shows only the corresponding planet. The numbers below are full frame spacing and the cost of the GPU shader alone is not separated.

Each 3 before and after the change was executed, and the second comparison changed the order of execution. Each indicator is the median of three measurement results. The P95 on the start screen increased by 0.121 ms and the 0.199 ms on the horizon decreased. For each measurement, the starting screen P95 is different from 8.494~8.838 ms before change and 8.470~8.706 ms after change, making it difficult to conclude a small difference as a consistent performance change.

| Scene | Purpose → After (ms) | P95 I'm... → After (ms) |
|---|---:|---:|
| Departure | 8.333 → 8.344 | 8.500 → 8.621 |
| Geotype | 8.335 → 8.333 | 8.541 → 8.565 |
| Gas | 8.332 → 8.338 | 8.661 → 8.570 |
| Horizon | 8.340 → 8.331 | 8.741 → 8.542 |

## Retest

Runs on the repository root. If you have an existing `game` bundle, omit the first build and change the `--pack` path. Godot The executable path is aligned to the local installation.

```powershell
$py = '.\bpyenv\Scripts\python.exe'
$gd = (Get-ChildItem -LiteralPath out/tools/godot -Filter '*.exe' | Select-Object -First 1).FullName
$project = 'out/phase30/default'
& $py shipkit.py build --profile game --per-role 3 --out out/phase30
& $py shipkit.py proto --pack out/phase30/game --out $project --renderer gl_compatibility
& $gd --headless --path $project --import | Out-Host
& $py -m unittest discover -s tests -p test_backdrop.py
foreach ($test in 'check_planet_depth', 'check_backdrop', 'profile_planets') {
    $script = (Resolve-Path "tests/$test.gd").Path
    $shots = Join-Path (Get-Location) "out/phase30/default_$test"
    & $gd --path $project --resolution 1280x720 --rendering-method gl_compatibility --rendering-driver opengl3 --disable-vsync --audio-driver Dummy -s $script -- --flight=fighter_01 "--capture-dir=$shots" | Out-Host
}
```

The other star system adds `proto` to `--system-seed mist`, creating a separate folder, and running `check_planet_depth.gd` and `check_system.gd`. `check_backdrop.gd` and `profile_planets.gd` are based on the basic star system.
