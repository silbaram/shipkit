# Customize 3D star systems and planets

[한국어](space.md) · **English**

[Shipkit](../../README.en.md) · [User guides](../README.en.md#find-a-guide-by-task) · [Studio screen guide](../12_studio_screen_guide.en.md)

Choose a star system layout with `--system-seed` or regenerate surfaces in the existing layout with `--body-seed`. To edit 2D orbits, open [2D star system in Studio](../12_studio_screen_guide.en.md#2d-star-system).

[The new star system](#generate-a-star-system-from-a-seed) · [Celestial body surface](#change-planets-in-the-same-system) · [Test flight](prototype.en.md#test-flight)

![The ring planets and asteroids seen on Godot's celestial body observation screen](../../plans/samples/phase30_ring.png)

## Generate a star system from a seed

Using `proto` and `bench` with `--system-seed` determines the color of the stars, the configuration of the planet 2~5, the rings, and the orbits of each of the 0~2 individual moons. If you omit the option, the construction of step 16 is maintained. When you use `--body-seed` together, it retains the layout and can regenerate only the surface.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py proto --system-seed meridian --out out/meridian
.\bpyenv\Scripts\python.exe shipkit.py proto --system-seed meridian --body-seed eclipse-17 --out out/meridian-alt
```

If you already have a fleet, use `--pack out/game` to reuse it. Open `project.godot` in the output folder on Godot, press F 5 and start the test flight. Follow the next celestial body with **C**and the previous celestial body with**Shift+C**. The rider stays and turns the camera around. Press **V** to return to the view from the back, and drag the middle mouse button to see for yourself.

Press **O**to pause the flight and see the celestial body up close. Select the moon from the list on the left, or open the star system map with**M**and click on the planet. Drag it with the mouse to change the point of view and zoom in on the wheel. If you select**3,600×**on the map, you will see an hour of orbital motion in 1 seconds. Press**V** to go back to the point where you started observing. See also [Celestial body observation manipulation](../08_godot_projects.en.md#celestial-body-observation).

You can also select moons by the parent planet in the outer background, which uses dynamic planets and spherical moon images. All celestial bodies are off proximity observation in static background, opening with **O**.

| Star System Seed | Configuration |
|---|---|
| `meridian` | Yellow stars, marine ice caps, desert planets and moon 4 |
| `deneb` | Red stars, lava and gas planets and moon 2 |
| `night` | Blue-white stars, glacial and marine planets and moon 3 |
| `mist` | Red stars, planets 5 and moon 8 |

Ice sheets of glaciers, desert canyons and sand dunes, marine island clusters, and lava fissures are created separately. Moons are divided into rock, ice and volcanic formations, and do not overlap in the same star system. If you choose the moon as **C** during the test flight, you can see the type.

To view the stars, press **C** once in a test flight. As the sunspots rotate, they move, and the corona near the redness lights up. From a distance, reduce the redness to not blink. The celestial body speed and pause also apply to stellar activity.

As we get closer to the planet, we see storms, lightning, sandstorms, night aurora. You can see the ocean, desert, and ice at once with the `--system-seed meridian`. To turn off only lightning, turn off **Lightning** on the Start screen or Godot on `godot --path proto -- --lightning=0`.

[Stage 18](../../plans/archive/18_planet_terrain.en.md) has adjusted the construction of the star system that was seeded. If you create a new project with a seed such as [Stage 17](../../plans/archive/17_seeded_systems.en.md), the number of moons and planets will remain, and the planet's position, size and moon orbit will be different.

## Change planets in the same system

If you use an already built `out/game` fleet, you can create different projects using the two commands below. Open `project.godot` in each folder and select Test Flight for Fighters. You can see planets and moons at first, and you can see stars when you press the middle mouse button and turn to the right.

```powershell
./bpyenv/Scripts/python.exe shipkit.py proto --pack out/game --out out/flight-default
./bpyenv/Scripts/python.exe shipkit.py proto --pack out/game --body-seed eclipse-16 --out out/flight-eclipse
```

`--body-seed` alters the celestial body surface and asteroid configuration. Nebula, the position of the background star, the spaceship and the battle setting are intact. The surface made of the same seed is the same, and after you run the game, it looks different in rotation. You only need NumPy when using a new seed. Use it separately from `--backdrop` to select an external background.

As you approach a planet with a ring, you'll see three 320 asteroids orbiting it. The inside spins faster, and where the stone is gathered, you see a thin strip of dust. Compare the proportions of rock, metal, and ice on the basic configuration of the gas planet with the glacier planet `--system-seed meridian`. Recreating with the same surface seed from [18-6](../../plans/archive/18_planet_terrain.en.md#18-6--asteroid-belts) will change the asteroid's position and material from the previous version.

Next to the **Space and planet backdrop** on the Start screen, you can select the celestial body stop, slow 0.5 spacecraft, basic 1 spacecraft, and fast 2 spacecraft. Press the space bar on the test flight and the fleet battle to stop the celestial body. The camera can keep moving. At basic speed, the planet rotates once every 8 minutes, and the moon orbits once every 20 minutes. Check out the gas planet's rings, asteroid belts, night-side coastal lights, and moon shadows.

The planet slowly revolves around the star from its starting position. If you pick an **C**planet during a test flight, you can see the orbital period and the distance to the surface. At `meridian`, the ocean planets revolve about 23.6 hours, while the glaciers and desert planets revolve around 30.7 hours. If you release**Planetary orbital motion** on the start screen or run it with `godot --path proto -- --planet-orbits=0`, only the center of the planet will be fixed and rotation and moon orbital motion will continue.

In the background, **celestial body approach deceleration** is displayed when you get close to the celestial body during a test flight. The speed to the surface is reduced, so you can fly sideways or turn back. When you turn the camera with the middle mouse button, the planet blocks its field of view, and the camera moves closer to the spacecraft. When a planet covers a star, the hull darkens, and near a terrestrial planet, you see a blue reflected light.

```powershell
godot --path out/flight-default -- --flight=fighter_01 --sky-speed=0.5
```
