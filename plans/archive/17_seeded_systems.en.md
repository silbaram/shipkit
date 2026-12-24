# Phase 17 · Generating star systems from seeds

[한국어](17_seeded_systems.md) · **English**

2026-12-21 Implementation and completion of PC inspection · [Development plan](../development_plan.en.md) · [16 space backdrop](16_celestial_detail.en.md) · [celestial body design standard](../../design_system/05_celestial.en.md)

## Test flight

To compare the same fleet with other star systems, specify an existing `out/game` as shown below. If you create a fleet for the first time, `--pack out/game` is omitted.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py proto --pack out/game --out out/phase17/meridian --system-seed meridian
.\bpyenv\Scripts\python.exe shipkit.py proto --pack out/game --out out/phase17/paired --system-seed meridian --body-seed eclipse-17
```

Open the `project.godot` in each folder on the Godot, launch it on the F 5, and start a fighter test flight. If **C**is pressed, the planets and moons will be viewed from the star. The screen displays the target name and the distance to the surface. Even during observation, the spacecraft flies in its original direction. You can change the object even if it is stopped by**Space**. Return to the **V** at the tracking point or drag the middle mouse button to browse it yourself.

| Star System Seed | Star | Planetary Order | Number of planetary moons | A planet with a ring |
|---|---|---|---|---|
| omitted | Original Blue White | Gas, Earth Type | 0, 1 | Gas |
| `meridian` | Yellow | Oceans, glaciers, deserts | 1, 1, 2 | Glacier |
| `deneb` | Red | Lava, Gas | 1, 1 | Gas |
| `night` | Blue White | Glaciers, oceans | 1, 2 | Glacier |
| `mist` | Red | Earth, Desert, Lava, Glacier, Marine | 2, 1, 2, 2, 1 | Glaciers, oceans |

## Scope of Implementation

### 17-1 · Separate layout data

The `backdrop/system.json` produced by the [systems.py](../../backdrop/systems.py) reads the same [sky_system.gd](../../backdrop/sky_system.gd) as the test flight and benchmark. The basic arrangement maintains the initial position of the moon with the existing star 150 km, the gas planet 45 km, the terrestrial planet 12 km and the 1,200 second orbital period. The external background can be written as `--backdrop`. This eliminates the two seed options.

### 17-2 · Check seeds and layouts

- `--system-seed` is a discrete random number generator that determines the type, size, direction, ring, moon and orbit of stars and planets. Take 2~5s from different planets and place them in the front and back.
- `--body-seed` determines the surface pattern and asteroid configuration. Adding `--body-seed eclipse-17` to `meridian`, the placement JSON and the sky front were the same, and the surface data 4 had all changed. The ship's creation and use in combat are independent.
- The ship's starting radius of 8 km is empty, and overlaps with other celestial bodies are examined, including the ring and asteroid belt and the entire orbital motion path of the moon. Early inspections showed that Seed `5821`'s moon orbit had invaded the starting area, correcting planetary distance calculations and adding them to regression tests.

### 17-3 · Render stars and planets

The star's red (3,200 K), yellow (5,700 K), and blue-white (9,800 K) are reflected on the star's surface, its rays, spaceships, and planetary illumination. In addition to the existing terrestrial and gas planets, [Celestial Body Shader](../../backdrop/celestial.gdshader) represents the divisions of glaciers, desert sand dunes, shallow seas and reflections of the ocean, and the emission of lava. The new four types reuse earth-like surface data.

### 17-4 · Moons and rings

The Planetary Moon 0~2 At least on the first planet. 1 I have a dog. The center of the parent planet is fixed, and the moon orbits a circle along the specified slope and cycle. Each frame first calculates the position of all moons, drawing two moon shadows and a lunar eclipse at the same time. Each planet has a different ring presence, width, color, and opacity. The approach of the test flight was also applied to the new celestial body to reduce deceleration and prevent camera screening.

### 17-5 · Test results

- Python tests passed 57. In addition, we passed 5 million batch checks from the string seed `0` to `49999`. The default layout and the JSON created by the two projects in `deneb`, `meridian` and `mist` were identical.
- In [Default background check](../../tests/check_backdrop.gd), the default layout and the previous static external background were checked. In [Star System Inspection](../../tests/check_system.gd), we examined the star system seed 4 in the table above, and the orbital period, expression, approach distance, point of view transition, and pause of `meridian` that changed the surface. Turned the second moon shadow on and off at the same time to determine the difference in actual surface brightness.
- Windows Godot 4.7.2 has been checked with Forward+. The `meridian` also passed the PC's Mobile and OpenGL Compatibility. Mobile performance needs to be tested separately.
- 25 16 level basic deployments and `mist` combat time, win/lose, remaining spacecraft, and weapon-specific hit/damage records were the same in the 25 automatic battle. `--auto --speed=8 --seed=3 --sky=1 --sky-speed=2` to 178 seconds and Vanguard + Sovereign 6 left.

## PC measurements with 100 ships

Windows, Radeon 8060 S, Godot 4.7.2 Forward+ Vulkan, 1280×720, MSAA off with vertical synchronization. 30 type 100 ships, light source effect·Far mesh·space backdrop was turned on. After preheating 1 second by interval, 4 second was measured. Once in the order of the tickets, once in reverse order.

Each column is **Average frame time / 95 percentile frame time** and the unit is ms. The arithmetic mean of each indicator obtained in both runs was displayed. The lower the faster.

| Star system | Long Distance | Mid-distance | Near Field | Inside the fleet. |
|---|---:|---:|---:|---:|
| Default Layout | 0.790 / 1.180 | 0.890 / 1.170 | 1.035 / 1.235 | 0.970 / 1.260 |
| `deneb` | 0.755 / 1.085 | 0.870 / 1.080 | 0.995 / 1.175 | 0.925 / 1.215 |
| `meridian` | 0.725 / 0.985 | 0.870 / 1.090 | 0.870 / 1.115 | 0.820 / 1.070 |
| `mist` | 0.695 / 0.995 | 1.030 / 1.265 | 0.985 / 1.365 | 0.895 / 1.205 |

Celestial Body 14 Personal `mist` Farther Than Basic Placement 95 M s 0.130ms It was long. For each star system, the lighting direction and the celestial body on the screen are different, and the measurement time is short, and it is difficult to rank performance with a small difference.

## Reproduce the checks

Godot If the executable is on PATH and the above test flight project and the `out/game` fleet are ready, run it with the following command: Screen comparisons are performed on a real renderer.

```powershell
.\bpyenv\Scripts\python.exe -m unittest discover -s tests
.\bpyenv\Scripts\python.exe -c "from backdrop.systems import generate; all(generate(str(i)) for i in range(50000))"
$check = (Resolve-Path tests/check_system.gd).Path
$pics = Join-Path $PWD 'out/phase17/meridian_shots'
godot --headless --import --path out/phase17/meridian
godot --path out/phase17/meridian --resolution 1280x720 --script $check -- --flight=fighter_01 "--capture-dir=$pics"

.\bpyenv\Scripts\python.exe shipkit.py bench --pack out/game --out out/phase17/b_mist --system-seed mist
godot --headless --import --path out/phase17/b_mist
godot --path out/phase17/b_mist --resolution 1280x720 --disable-vsync -- --auto --count=100 --seconds=4 --warmup=1.0 --sky=1
```
