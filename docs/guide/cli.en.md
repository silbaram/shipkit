# Build ships from the command line

[한국어](cli.md) · **English**

[Shipkit](../../README.en.md) · [User guides](../README.en.md#find-a-guide-by-task) · [Studio screen guide](../12_studio_screen_guide.en.md)

For a single test ship, specify `--seed`. Use `build` for a full bundle. Check which files will be overwritten before [updating an existing bundle](#update-an-existing-bundle).

[Build one ship](#build-a-ship-from-a-seed) · [Compare variants](#compare-six-frigate-variants) · [Output File](#output-files) · [High Quality](#compare-the-two-profiles)

## Commands

Run on the repository root. Example `python` is Python in [virtual environment](README.en.md#setup). On Windows, you can switch to `.\bpyenv\Scripts\python.exe` and macOS ·`bpyenv/bin/python` on Linux.

```
python shipkit.py doctor                   # Check the environment
python shipkit.py doctor --only build      # Check 3D ship generation tools only
python shipkit.py studio                   # Launch Studio in Korean
python shipkit.py build                    # Build game and hi packs under out/ with 3 ships per class (10 classes, 30 ships)
python shipkit.py build --roles fighter --seed 1 --profile game --preview  # Build a fighter with seed 1 and a preview
python shipkit.py build --profile game --per-role 5 --roles fighter,frigate
python shipkit.py build --only fighter_02 --preview   # Rebuild just this ship and preview, then merge into fleet.json
python shipkit.py build --embed-textures   # Embed textures in each GLB to remove the textures/ dependency
python shipkit.py build --look corsair --out out_corsair  # All Corsair ships. Also accepts vanguard, sovereign and the aliases regular and outlaw. Omit to cycle factions.
python shipkit.py check                    # Check 15 ships per class
python shipkit.py verify out/game          # Reimport and verify the generated GLBs
python shipkit.py bench                    # Create a Godot frame-time benchmark under bench/
python shipkit.py proto                    # Create the fleet battle prototype under proto/
```

Projects made in `bench` go in [Performance measurement](benchmark.en.md) and projects made in `proto` in [Test flight and fleet command](prototype.en.md).

`build` is [Mesh Inspection](../09_quality.en.md#mesh-checks-before-export) before writing GLB. On LOD and the distant spacecraft, if you clean up the duplicate faces or edges, you'll see the number before and after `[mesh]`. If the unique side disappears, stop exporting.

After GLB is created, turn `verify` on itself. `--no-verify` will only re-read this test.

In the bpy version of the same kit code, if you have the same set-up as ship class,faction,form,seed and output, you will get the same GLB shape, paint, LOD, and even crash.

### Build a ship from a seed

```sh
python shipkit.py build --roles fighter --look sovereign --seed 1 --profile game --preview
```

Create a sovereign fighter. The first time you run `out/studio/seed-1/game/`, you get `fighter_02.glb` and Preview `preview_fighter_02_persp.png`. `--seed 1` Change the price to find a different shape. To keep the fraction, leave `--look` alone. The base model that omits the fraction depends on the seed as well.

| Same input seed 1 | File to create |
|---|---|
| `--roles fighter --seed 1` | base model `fighter_02.glb` |
| `--roles fighter --variant strike --seed 1` | Blitz `fighter_02.glb` |
| `--roles fighter --variant all --seed 1` | Interceptive `fighter_03.glb`, Strike `fighter_04.glb` |
| `--roles frigate --variant all --seed 1` | Six formats `frigate_07.glb` to `frigate_12.glb` |

- The seed starts with 0. Create only the selected ship class. If `--roles` is omitted, the base model will use 10 ship class and `--variant` to select frigate.
- Show the file name and storage location before creating it. If the final seed is `frigate-1r1` with a balance check, then when you re-create it, you use the first type of `--seed 1`.
- When you run the same seed again, save it to a new folder, like `seed-1-2` and `seed-1-3`. The default setting is to create `game` and `hi` together in one working folder. If you already have a profile folder that you want to create on the `--out` you specify, stop before it starts. Select a new path or omit `--out`.
- `--seed` does not work with `--only` or `--per-role`. Use `--only` to recreate only one file from an existing bundle. Take the `--only fighter_02` extension, for example. If there is an empty item or a name outside the selected ship class, type, and seed count, it will stop before writing.

### Update an existing bundle

If you unplug without `--seed` and `--only`, fill the folder (`out/game`, etc.) in that version with the newly created ships. This time, the GLB, `spec.json`, and `textures/` textures that are not used by these ships will be removed. For example, if `--per-role 5` is created and then pulled to `--per-role 3`, `fighter_04` and `fighter_05` are erased, and if `--roles fighter` is drawn, the other ship class's spacecraft is cleared. Name created by Kit (`fighter_01.glb` ship class name and number, texture, `이름_해시6자리.jpg` Just delete the file, and leave the other file. When you create with `--only`, you don't delete anything, you add it to `fleet.json`.

### Compare six frigate variants

```
python shipkit.py build --variant all --per-role 2 --wear --out out/escort
python shipkit/similarity.py out/escort/game out/review
```

The first command creates two seeded Vanguard frigates, each with an 6. The second command shows the configuration, mounting position and parts difference seen above and next to the `out/review/similarity.html`. You can also compare existing `game` groups.

- `--variant all` is an initial (`early`), retrofit (`refit`), medium (`heavy`), anti-aircraft (`aa`), missile (`missile`), and reconnaissance (`recon`) sequence. You can only create one format like `--variant recon`.
- The six forms of the same seed share a hull, a jockey, a propellant, a length and a hull number. If you change the seed, the rider may have different lengths, barrel numbers, and [Typed Equipment](../04_roles.en.md#vanguard-frigates) gloves.
- `--wear` can be used for all factions. Add nozzle heat discoloration, replaced panels, and edge wear to vertex colors.
- If `--seed` and `--out` are omitted, Vanguard frigate will be stored in `out/variants/<형식>/` and the rest of the series will be stored in `<세력>/<함종 목록>/`. When you turn on the wear, you can put it on the `wear/` below, and the `out/wear/` on the wear. If you omit both options, use the existing `out/game` and `out/hi`.

### Other factions and civilian ships

You can use the following combinations in Vanguard(`vanguard`), Corsair(`corsair`), and Sovereign(`sovereign`): `--variant all` is a format that is supported by each ship class in the order of the tables.

| `--roles` | Type | One by one ship class. |
|---|---|---:|
| `fighter` | Interceptive `interceptor`, Strike `strike` | 2 |
| `corvette` | Escort `escort`, super-tall `patrol` | 2 |
| `frigate,destroyer,cruiser,battleship` | `early`, `refit`, `heavy`, `aa`, `missile`, `recon` | 6 |
| `carrier` | Model `launch`, Maintenance `service` | 2 |
| `transport,freighter` | Loading Type `haul`, Class Type `fuel` | 2 |
| `miner` | Excavated `bore`, exploratory `survey` | 2 |

```
python shipkit.py build --roles destroyer,cruiser,battleship --look corsair --variant all --per-role 1 --out out/corsair
python shipkit.py build --roles transport,freighter,miner --look sovereign --variant all --per-role 2 --out out/industry
python shipkit.py build --roles cruiser --look vanguard --variant recon --per-role 3 --wear
python shipkit.py build --roles fighter,corvette,carrier --look sovereign --variant all --per-role 3 --out out/wing
```

The command above, in turn, creates 18, 12, 3, and 18. In the last command, 01 and 02 of each ship class are two mission variants of the same seed, and the seed changes from 03 and 04. In all three fractions 10 ship class, you can make a total of 108 with a seed. Sensory, oil, mining, and maintenance functions are expressed in an external form.

A standard carrier, transporter, and large cargo ship can choose the same hull, but the length, width and height of the center will vary from seed to seed. Depending on the loading structure, the length and spacing of the cargo compartments, the stern gloves and the engine supports also change. Check before and after changes in [Step 14 Results](../../plans/archive/14_silhouettes_and_families.en.md).

## Generation quality report

After you have created the default bundle and run `python shipkit.py quality out/game --rebuild frigate_02`, you can check the equipment splicing, by action required parts, turret simultaneous slewing and redundancy according to [Checking Standards](../09_quality.en.md#generation-quality-report). Compare the specified spacecraft to being remade in a temporary folder alone. In `out/quality/index.html`, you can see the problem position, seed and replay commands.

The [13-6 Compare Fixed Samples](../../plans/archive/13_family_and_detail.en.md#13-6--automated-generation-quality-checks) is equipped with a carrier, transporter, and large cargo ship 90. Similar candidates are marked separately, and the result is that the seed will not be re-elected.

## Output files

The default `build` creates a group of `out/game/` and `out/hi/`. **When you move a game, copy `textures/` from the same folder as GLB.** You also need an `fleet.json` to read the fleet list.

| File or Folder | What's Included | When to use? |
|---|---|---|
| `fighter_01.glb` | Hull, Turret, Distance Mesh, Collision Shell, Socket | [3D When to bring the game.](godot.en.md#import-into-godot) |
| `fighter_01.spec.json` | Blueprint of this ship. | When checking part placement or creation settings |
| `textures/` | Textures shared by a group of spacecraft | If you don't have texture built into GLB |
| `fleet.json` | List of ship classes, faction, length, armament, file size, etc. per ship | Finding the right spaceship or connecting the equipment |

### Inspect the model and attachment points

- **hull** is in meters, and the forward direction is plus X. When [Godot Addon](godot.en.md) is taken, turn the front direction to -Z. The `extras` of the console node contains the kit identifier `shipkit: 1`, the distance-by-message information, the distant spacecraft node name `far_node` and the transition distance `far_m`.
- Depending on the **Streets and Collisions**, the main body mesh, [LOD Stage 3](appearance.en.md#lod) (`MSFT_lod`), [Far mesh](appearance.en.md#far-mesh) (`<배>_FAR`), and the collision convex shell (`-convcolonly`) are used.
- **Engines and lights.** finds its position in `socket_engine_N` and [`socket_light_N`](appearance.en.md#lights).
- **Weapons** connects to `socket_<무기>_N` (for example, `socket_laser_0`). `extras` `weapon`, `mount`, `up`, `free_deg`, `arc` [Firing arcs](weapons.en.md#firing-arcs) Check. The rotating node of [turret](weapons.en.md#turrets) is named `turret_<무기>_N`.

### Shared and embedded textures

The default GLB looks for images in relative paths, like `textures/hull_normal_051b4d.jpg`. At the end of the file name, the same texture with a hash of its contents is saved only once. `verify` verifies the presence and hash of the file. Keep your opponents on track when you take them to Unity, Unreal, three.js, etc.

[hull color](appearance.en.md#paint) is written at the vertex. The basic shared textures include plate pattern (`hull_base`), window base (`hull_lights_base`), roughness (`hull_mr`), normal map (`hull_normal`), window light (`hull_windows_emit`), etc. There are seven clear PNG (`decals`) and marking emission (`decals_emit`). Corsair has nine plus `hull_base_worn` and `hull_lights_base_worn` with wear.

Create `--embed-textures` to transfer to a single file. The game GLB is about 0.5MB each, which becomes 0.8~2.5MB, and the Godot textures are removed separately from each ship. When combined with the `--only`, it can only be embedded in certain spacecraft. `--only` Without it, recreating the entire bundle in a built-in way will delete the `textures/` folder that you no longer use.

### Read the fleet manifest

| `fleet.json` Item | What to check |
|---|---|
| `look`, `faction` | It's called [The three factions](ships.en.md#the-three-factions). Vanguard Navy is `regular` and `vanguard`, Corsair is `outlaw` and `corsair`, Sovereign is both `sovereign`. |
| `paint`, `markings` | Check the hull color, highlight color and position, the type of [Hull Numbers and Sentences](appearance.en.md#markings), the number `built`, the triangle count `tris`, and the spacing `offset_m` with the surface. |
| `weapons_asked`, `weapons` | Compare the number of weapons requested with the actual mounting list. Socket, weapon type, rotation or not, fire arc and turret node name. |
| `turrets` | Check the turret head, barrel node, socket, triangle count `tris`, step-by-step `lod_tris` and error `lod_error_m`. |
| `lights` | Read the socket name, type `light`, color `color`, lens size `size_m` and flashing `blink`. |
| `tris`, `lod_error_m`, `far` | Read the triangle count and error of the body, except for the rotational turret. `far` has a distant spacecraft node, transition distance `distance_m`, reference pixels `px`, triangle count and error `error_m`, step-by-step `lod_tris` and `lod_error_m`. |
| `textures`, `textures_embedded` | The built-in spacecraft has a blank list and `textures_embedded` is `true`. `verify` checks each ship's configuration. |

Please refer to [Example output format and value](../06_output_format.en.md#fleetjson) for size, used parts, number of engine, weapons, and light sockets and the rest of the field.

## Compare the two profiles

The board setup is in one place with `shipkit/profiles.py`.

| Edition | Trim Corners | Uses |
| --- | --- | --- |
| game | Hull's large corners only (arms, decorations, weapons intact) | not the game, GLB 0.4~2.2MB |
| hi | Round all edges sharper than 30 degrees in two steps | drawing closer, GLB 1.1~12MB |

The texture is JPEG (PNG) because of the transparency of decal atlas, the game version is 1024px (`textures/` 0.5MB), and the hi version is It's 2048px (`textures/` 1.3MB). The edges of the game board are trimmed straight once (less triangles), and the hi board is rounded and lighted up to the edges. Instead, the hi-pan is 3~6 of the game-pan.
