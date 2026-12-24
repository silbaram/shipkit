# Shipkit space backdrops and celestial bodies

[한국어](README.md) · **English**

## Generate a star system

[systems.py](systems.py) writes `backdrop/system.json` for each project. The default layout and `--system-seed` both use format 3. Seeded layouts include a dedicated surface map name (`field`) and moon type (`material`). The `star` entry gives the direction, distance and radius in meters, and color temperature in kelvin. Each entry in `planets` specifies the type, position, radius, axial tilt, rings and moons. For a planet, `orbit.axis` is the unit orbital axis in world coordinates and `orbit.period_s` is the orbital period in seconds. For a moon, `orbit_m` is the orbital radius measured from its parent planet’s center and `period_s` is the period in seconds. The initial angle `phase_deg` and orbital inclination `inclination_deg` are relative to the direction of the star. The default moon starts at `offset_m` relative to the terrestrial planet’s center.

The default system places a terrestrial planet 12 km away at the lower left and a gas giant 55 km away at the upper right. With a seed, one of the first two planets appears larger and closer, the other smaller and farther away. The seed determines which side each occupies. Asteroid belt parallax comes from 3D positions and camera projection. See [phase 30 flight view](../plans/archive/30_planet_depth.en.md#compare-flight-screens).

The planet follows a circular orbit from its starting position around the star. The moon's orbital plane also moves along the direction of the star seen by the parent planet, and the eclipse occurs in the same phase. The rotation axis and the slope of the ring are maintained in the world coordinate system. First, we calculate the position of all moons and then the shadow between the same planet and the moons. If you have two celestial bodies, use a darker side at each point. The rings are placed on the equator and only on planets with rings have an asteroid belt.

Find the radius of each planet, including moons and asteroid belts. Planets with a distance range from the star are bound together in the same cycle. When the average orbital radius of each group is 150 km, set the period to 30 time and proportional to the radius 1.5 squared. [Orbit Validation](../plans/archive/18_planet_terrain.en.md#18-7--planetary-orbits) calculates the starting point of the fleet and the minimum distance from other planets throughout the cycle.

Starting from `proto` to `-- --planet-orbits=0`, only the planetary center is fixed. Placements without `orbit`, such as the format 1 and 2, are also centered. External picture groups with no surface information remain stationary.

Ice, desert, ocean, and lava use a map of the species. Each moon has an 4 map of the rocks, ice, and volcanoes. Moon spacing and spacecraft margins are checked at the test flight starting point and only the orbital motion starting angle of the moon is adjusted to maintain eclipses and lunar eclipses during the flight. [Stage 18](../plans/archive/18_planet_terrain.en.md) See also When recreating a terrain in the same configuration, change `--body-seed`. The two sides are separated from the spaceship Seed. Use your celestial body arrangement for external picture bundles.

## Default planet surfaces

`shipkit.py proto` and `shipkit.py bench` use `godot/benchmark/backdrop/`. The base seed is `shipkit-1`. Nebula 6 And the stars and the earth. `sky/params.json` `stellar_color` When turned on, the color and width around the bright star will depend on the direction of the sky.

In flight battle [Stage 20](../plans/archive/20_ship_visibility.en.md) through prototype, only small dots are selected for the original texture. The same Texel will use the same choice if the time changes. The remaining luminosity coefficients are near 0.75 and far 0.55. This filter is not applied to the base state where `point_brightness` is negative and to the observation screen, benchmarks, and cube maps for sky lighting.

- [surfaces.py](surfaces.py) separates the random flow with the celestial body type and seed string, and extends the sphere in order of magnitude, storing it as 1024×512 RGB8 (an additional moon is 512×256) data. The basic data is stored in the repository and can be used without regeneration. If `--body-seed eclipse-16` is specified, new data and `body_seed` are written only to the output project. It is independent of the `seed` Sky Shuttle.
- [sky_system.gd](sky_system.gd) applies the same time to all celestial bodies. Recreates a specific moment with `seek(seconds)`. The game uses the speed of the menu, and the benchmark always uses the default speed. The camera and the selection area are updated even while stopping.
- [sky_body.gd](sky_body.gd) selects one of 16, 32, 64, 128, 256, 512 depending on the screen diameter. By default, a pixel art space will be more than 2 pixels on the screen. 16 and 512 are lower and upper bounds.
- [celestial.gdshader](celestial.gdshader) reads the map by calculating the point of contact with the sphere at the center of the pixel art. The direction of latitude is limited in the anode, and the longitudinal direction is circular. The mipmap steps according to the screen diameter are continuously changed separately from the pixel art steps. Light calculates the direction towards the star in each celestial body. Between the two pixel art stages, the sample position of the large pixel art is gradually shifted to the four centers of the next stage. Adjust the color and brightness of the horizon according to the distance and star direction of the eye from the surface to the camera. As you get closer, add a detailed pattern to the height and slope of the terrain to distinguish between the mountain and the coast. This height is only used for surface contrast, and the collision boundary is spherical.
- And bring it to a standstill. Since the height and slope are different when color correction is taken, the data sampler does not use `source_color`. External groups without `surface` are represented by the original image and the normal map.

| `surface` | `*_field.png` R/G/B | One Wheel |
|---|---|---|
| `star` | Active Area / Plasma / Particle Boundary | rotation 210 sec., activity full loop 840 sec. |
| `gas` | Curved Cloud Band / Storm / Turbulence | 320 second, inside of the big storm is 64 second |
| `terran` | Altitude / Cloud Density / Humidity | 480 second, cloud 384 second |
| `moon` | Reflectance / East Tilt / North Tilt | Rotation and Orbital Motion 1,200 |
| `ice` | Iceboard altitude / crack / frost and bump | 680 sec |
| `desert` | Terrain altitude / Canyon / Sand Dunes | 530 sec |
| `ocean` | Underwater terrain and islands / cloud density / humidity | 420 sec |
| `lava` | Basalt altitude / lava / rock and heat changes | 780 sec |
| `moon_{rock,ice,volcanic}_N` | Reflectance and volcanic emission / East slope / North slope | Orbital period of each moon |

The surface seed of the star determines the active region 12. The direction of [Share shader code](stellar.gdshaderinc) and the time of ejection are used together by the photosphere and [Mussel Mesh](prominence.gdshader). Both sunspot pairs and the tip of a region rotation along the same coordinates. When the eruption is strong, the nearest corona will light up and attenuate when it sinks. It does not draw random numbers for each frame, but calculates the celestial body clock to support pause and restart. At an apparent diameter of less than 48 pixels, it hides the mussels and slowly reveals up to 148 pixels. Star activity does not affect hull lighting or combat calculations.

[Planetary weather](weather.gdshaderinc) is determined by surface seed and planetary type. [Celestial body initialization](sky_body.gd) After that, you will be able to use the same rotation four times a day. Use existing terrain and cloud maps again, so no additional images are needed.

- Three typhoons of Earth-like and marine planets travel with clouds to the 1.25 spacecraft of the Earth's rotation. If the terrain below the center is high, it weakens. The cloud layers are on 0.9% and 1.2% of the radius, respectively. In the same cloud pattern, the clouds and shadows are read by the two points that meet the cloud layer in the direction of the star and the eye.
- Lightning only shines around the eye of the typhoon and in the great storm of the gas planet. In the default pixel setting, the screen diameter of 96 pixels is omitted. You can turn off the `proto`'s start screen or Godot's `-- --lightning=0`.
- In the desert, they draw dirt wires and tails that pass through the canyon. The Earth-like planet draws a green and purple aurora at night's high latitudes. Weather does not affect combat and spaceship lighting.

The base moon is about 3.17 km away from the Earth-like planet and turns once every 1,200 seconds. Orbital motion is determined by the initial position and star direction. The size of the star and the relative position of the two celestial bodies are calculated by shadow and antishadowing on the surface. At basic speed, the moon is aligned towards the star at about 36.7, and it enters behind the planet at about 636.7. The effect is applied to the surface of the two celestial bodies.

The `storm` gas planet records the longest, latitude, and angular radius of the greatest storms in radians. The ring is placed on the top and bottom of the equator, and it reads the band and particle density in the range through which the eye passes. When viewed from the side, the planet's front and back are separated, and the shadow boundary is smoothed by the apparent size of the star. For each ring, the outer asteroid 320 is placed in `body_seed`, drawing one `MultiMesh`. The ring and asteroid have no click-and-crash determination.

[Asteroid Shader](asteroid.gdshader) moves three orbits near the equator. The center distance is the 2.12, 2.31 and 2.51 spacecraft of the planet's radius. Turn from inside to 840, 960 and 1,080. The center orbit is rotated by the `Belt` node, and the two-sided orbit is compensated by the rotational difference at the vertex. Individual asteroids rotate 960 3~11 times per second. Mineral patterns and craters are fixed to the rotation stone.

[Dust](belt_dust.gdshader) draws a plane on the equator. There are five asteroids in each orbit. [Shades and Shadows](belt.gdshaderinc) uses the same planetary radius and stellar position for stone and dust. On the screen, if the planet is less than 96 pixels in diameter, dust is omitted, and stones are omitted in small order based on an estimated diameter of about 1.3 pixels.

In the test flight, it leaves the 32m between the center and surface of the spacecraft it controls, the 1.4 spacecraft of the length of the spacecraft, and the 2% of the celestial body radius. Reducing only the movement towards the surface and the celestial body between the camera and the spacecraft reduces the trace distance. Reduces direct light by the visible proportions of stars. It determines the intensity of the reflected light in proportion to the apparent area and bright surface of the surrounding planets and moons. Apply a slightly tilted direction towards the light and a single auxiliary light by combining the celestial body-specific colors. The planet is blue, the gas planet is golden, and the moon is blue. Apply the light of the spacecraft reference to control the entire flight scene. This function does not apply to the existing stop picture background.

The application range and results can be seen in [Factory Tour](../design_system/05_celestial.en.md) and [Log in](../plans/archive/16_celestial_detail.en.md).

## Background tools and early experiments

shipkit A tool to create 3D space skies to launch a spaceship. Do not mix with shipkit/ and addons. The owner used it).2026-12-18)
Benchmark `shipkit.py bench` presents the owner's chosen background (below "benchmark").
This folder itself is a Godot 4 project (gl_compatibility). Godot It was built on the 4.8 and tested on the shipkit fleet on the 4.6.3.

## Create the sky
```
GODOT=/path/to/godot python3 space3d.py SEED OUT_DIR [RES] [--no-pointstars --no-stars --no-nebulae --no-sun --hide-sun]
                                    [--colors raw|muted|space|mono]
```
- One seed string creates front/back/left/right/top/bottom.png, cubemap.png (the same cross arrangement as the original), and params.json (the sun direction, color, etc.).
- 1024px About 3 seconds per suit (9 seconds in software rendering). No border seams. The same sky. 6 Cotton PNG 2~4 MB.
- space3d.py directly launches Godot (render_faces.gd). On Linux without a screen (DISPLAY, WAYLAND_DISPLAY) only to `xvfb-run -a`
  You should only have an xvfb-run. The Godot window opens and closes for a moment.
- `--hide-sun`: Solar light is calculated (params.json No, not in the sky. Use the Pixel Star sprite to place it in place.
- `--colors`: Color of nebula and sun. Space -3 d is an RGB that is often drawn from deep green, pink nebulae and green/pink suns.
  In either mode, random numbers are selected, and the shape and position of the nebula are the same, and only the color changes.
  - `raw`: Original color intact. Same as the sky up to 2026-12-18 byte.
  - `muted`A: The shades remain, the Saturation 0.45 spacecraft, and the Brightness 0.6 spacecraft. The 0.35 spacecraft.
  - `space` (basic, owner's pus 2026-12-18): the color of the universe near tones (light blue dust 28°, turquoise 188°, blue 222°, violet 262°, Transfer to rose 325°, saturation 0.3~0.5,
    Brightness 0.25~0.5. The color of the real star to match the sun's hue (red and orange) → Orange, Yellow → Yellow, Green → White, Blue-green → Blue White, Blue → Blue,
    See also Pink. → White).
  - `mono`Like `space`, all nebulae are painted with one tonal (±12°) of the first nebula.
  - params.json to `colors` (mode), and `raw_color` for the original or for each nebula/year.

Pixel feel sky:
```
python3 pixelate_sky.py SKY_DIR OUT_DIR [SIZE=320] [COLORS=24]
```
Reduce the number of colors by reducing 6 faces and using one palette together. It looks better on the Pixel Planet.
- A point star (brighter than the 1.6 spacecraft, brighter than the 70) is left at its brightest pixel. COLORS / 6 color of the palette (if 24 color)
  4 The stars are white even in the sky. Without it, the stars would almost disappear, and in the sunless sky they would become brown dots.
- Each side is individually Floyd-Steinberg dithering. The sun's rays and nebulae spread to points instead of flattened strips (the sun looked like a planet).
  Following the 6 face down to one line, the error passes to the first column on the next side, causing the line to follow the cube edge.

## Import into Godot
- `skybox_faces.gdshader` (smooth, linear filter) / `skybox_faces_px.gdshader` (pixel, nearest filter): Sky shader.
  Add `f_front`...`f_bottom` to 6 face texture.
- The Sun is params.json `sun.pos`. If DirectionalLight3D is placed on the opposite side, the spacecraft and the planet receive light from the sun in the sky.

## Test scene scripts
```
xvfb-run -a $GODOT --rendering-driver opengl3 --rendering-method gl_compatibility --path backdrop \
  -s ship_shot.gd -- SKY_DIR GLB OUT_PREFIX
xvfb-run -a $GODOT --rendering-driver opengl3 --rendering-method gl_compatibility --path backdrop \
  -s pp_shot.gd -- SKY_DIR SKY_SHADER GLB PP_DIR OUT_PREFIX
```
- ship_shot.gd: Sky + Solar Lights + GLB, three-way screenshots.
- Both scripts read GLB while running.GLTFDocument). At that time, the import hint does not apply to shipkit GLB's crash mesh
  (`<배>-convcolonly`) is drawn as a mesh covering the spacecraft, thus clearing the node. It is +X. To view it as a game-packed ship
  Try the Navy below.
- pp_shot.gd: On top of that, launch the PixelPlanets Sprite on a very distant billboard. PP_DIR to star.png, giant.png (+ giant_normal.png),
  You must have moon.png (+ moon_normal.png), galaxy.png. The planet is illuminated by a normal map.

## Shipkit fleet test (`fleet_test.py`)
A seed in three different shapes is placed behind the six spacecraft that were brought to the shipkit add-on, and is then grouped into a comparison plate.
```
GODOT=/path/to/godot \
  python3 backdrop/fleet_test.py SEED OUT_DIR --pack out/game --planets [--res 1024] [--ships a,b,...]
```
- `--pack`The borrowed game. Create a benchmark project (Compatibility) in OUT_DIR /proj with `python shipkit.py bench --pack`
  fleet.gdAdd, fleet_shot.gd and Sky Shader to proj/backdrop/, and bring it once (Adon: LOD, front -Z, crash shaped, far mesh).
- fleet.gdA celestial body test is also used. fleet_test.py, `project()`, `shot()`, `sheet()`
  The celestial body test. Godot 900 Seconds (Once a Scene 300 If it doesn't end, it will kill you. SceneTree If the script fails,
  The coroutines stop and the Godot doesn’t end.
- Appearance: Smooth (RES), pixels (320px, 24 colors), pixels with `--planets` or `--pp` + planets (`--hide-sun` sky, Star sprite in sunspot).
- Ships: freighter_01, battleship_02, cruiser_02, frigate_01, corvette_01, fighter_01 (changed to `--ships`), large ships to large fleets,
  Add a light example (ship_lights.gd). The lighting is in the params.json sun direction and colors (white and semi-white), and the ambient light is in the sky.0.45).
- Directions: Sea side (backlight), backside of the sun, side by side (light). Planets are one by one: stars in the sun, galaxies on the side of the sun, and half-way across.
  Bright gas planets and moons.
- `--planets`: Paint examples/pixel_planets specification to OUT_DIR /pp with built-in PixelPlanets. Planet Pixel One Sky Pixel
  One and the same size (1° to 3.6 pixels in 320px sky: stars 9°, galaxies 20°, gas planets 18°, moon 4.5°, rings and coronas). Star of the Sea
  Tints, gas planets, and galaxies are painted in the tints of the two brightest nebulae (the luminosity is the specification, the saturation 0.85 times). Not in the `--colors raw`.
  Calm down (the color of the celestial body test below). `--pp DIR`: Elsewhere
  Green sprites (star, giant(+_normal), moon(+_normal), galaxy).
- Result: OUT_DIR /shots/<view>_< 0.. 2 >.png(1280x720), sheet.png (line: image, column: side, light, side), draws.json (from the first direction)
  Black background, sky, sky + planet's draw calls·object·triangle).
- fleet_shot.gd only: in the bench project
  `godot --path PROJ -s res://backdrop/fleet_shot.gd -- SKY_DIR res://backdrop/skybox_faces_px.gdshader OUT_PREFIX [PP_DIR]`.
- What I learned (seed shipkit -1, Godot 4.6.3 Compatibility, software rendering): The sky has four draw calls 0 (the sky passes to the Godot monitor)
  not caught. The cost of painting the whole screen once is calculated on the device), and the planet has 1 for every visible thing. the Sun Spaceship Lighting
  (The spaceship is almost straight.) There is no light in the sky, and the ship is buried in the sky.

## Celestial body tests (`bodies_test.py`)
One star, two planets (earth-shaped, gas), one moon, in the real place in front of the smooth sky (hides the sun), and one PixelPlanets sprite.
See if you can click and select. The sky is the sky is the sky. 2026-12-18).
```
GODOT=/path/to/godot \
  python3 backdrop/bodies_test.py SEED OUT_DIR --pack out/game [--texels 2] [--res 1024] [--ships a,b,...]
```
- Pixel Density (`--texels`, sky_body.gd `px_per_texel`): Number of screen pixels covered by one sprite pixel. This is the 2 that the owner chooses.
  (2026-12-18). `--texels 4,2,1` compares to a rougher (4), a smoother (1), and a line.
- sky_body.gd(One Node3D is a celestial body):
  - Rendering uses a camera-facing quad through the center of each body. Its size matches the sphere’s projected outline. For radius R and distance d, the apparent radius is R/√(1−(R/d)²),
    As you get closer, it grows. At the edge of the screen, the sphere is stretched outward (34° face 1.46 at the center of the screen), and the camera
    The billboards on the flat face contradicted the round Chara painting and click area. The circle drawn on the square to see the camera position is the outline of the sphere.
  - Click: Radius R of the Area3D sphere (`Pick`, input_ray_pickable, Meta `body` = celestial body). the Viewport
    Turn on `physics_object_picking`. Radial Quality `collide_with_areas`.
  - Sprite size: If you give `"pixels": [16, 32, 64, 128, 256, 512]` to the PixelPlanets render, the image and NAME.json will appear.
    Each frame sprite uses the largest image that covers more than one screen pixel `px_per_texel`. It's the same size as Seed.
    The pattern changes and only the shape changes.
  - Light: A picture with a normal map (moon) receives DirectionalLight of the scene. The stars are just as they are, and then there's a mixture of lights.
    (`glow_color`Put, radius 8).
  - If the image and NAME.json are within the project (res://), read it as a resource (load: no PNG in the exported game), or while running
    Read from file (Image.load_from_file, test script).
- bodies_shot.gd: stars 150 km (radius 6 km, a little behind the right side of the fleet), gas planets 55 km (5 km), terrestrial planets 12 km (1.8 km), moons
  About 3.17 km (350 m) from the terrestrial planet. Light is one DirectionalLight coming from the star side (sun color and white halves), ambient light is in the sky 0.45.
  Direction Four: Behind the Fleet (planets in front of the sidelight), behind the Star (backlight) in the Fleet, 6 radius on the Earth, and 2 radius (two in front of the camera 60 m).
  A frigate.
- Inspection: For each celestial body shown on the screen, the beam is shot from the center to the actual contour of the sphere at the 0.9 and 1.15 points. Hopes
  Right/Right/Various. If a closer celestial body is received, it is "covered" (the correct action), if not "WRONG". Click the real mouse.
  (Put InputEventMouseButton in the viewport and pick up the physics) Turn the celestial body on and off in the first direction
  Count the draw calls, then fly to the Earth-sized planet from 60 to 1.2 radius and write down the uniform sprite size.
- The stars are the shades of the sun, the gas planets are the hues of the brightest nebulae (Saturation 0.85 times), the terrestrial planets are the primary colors of the Saturation 0.8 spacecraft and the moon are the primary colors.
  If the sky is not `--colors raw` (the default `space`), press calmly like a nebula (`fleet_test.calm`, the owner of the pus 2026-12-18): the palette has the most colors.
  The true color of the star (RGB maximum - the minimum) is lowered to 0.28 and the other colors are lowered at the same rate (the difference between brightness and color remains).
  The gas planet becomes dark orange and the earth-like planet becomes a little calmer with green land and blue sea.0.34 → 0.28). Moon is already
  0.28 Exactly below. `raw` The sky is a real planet like before.
  At first, the HLS saturation was measured, and almost a white cloud (Chastity 0.83, Dark 0.07) was captured in its darkest colors, bringing the land and sea closer to gray.
  He was shorn (Seriously 0.14, owner: "It's like a dead star").
  Specifications: examples/pixel_planets/ {star,gas,terran,moon}.json.
- Results: OUT_DIR / sky_nosun /, bodies/(size + NAME.json, four celestial body 0.5 MB), proj/, shots/texel<N>_<0..3>.png,
  sheet.png (line: texel, column: direction), bodies.json.
- What we learned (seed shipkit -1, Godot 4.6.3 Compatibility, software rendering, about 1 minutes in this container):
  - draw calls: 1 for each visible celestial body, 1 for more stars. Backwards of the fleet 64 → 67 (celestial body set, stars outside the screen), triangle +6.
  - Click: In all directions and in the texel, the center click selected the celestial body, and there is nothing wrong with the light scan. The first (camera flat billboard)
    The star at the edge of the screen was also selected to be pressed outside the 1.15 spacecraft.
  - LOD switch distances (texel 2, terrestrial planet, 1280x720, 55° field of view) use 16px down to 25 radii, 32 at 16 radii and 64 at 10 and 6 radii,
    4 and 3 radius 128, 2 radius 256, 1.5 radius 512. 512 End. 1.2 radii 2085px a Sprite Pixel
    The screen is 4 pixels. If you want to get closer or closer, you should have an 1024 or 2048 figure to see more closely with texel 1.
  - Appearance: Texel 4 is thick (closer to 6 pixels), Texel 2 is less rough, and Texel 1 is almost smooth.
    The owner chose the 2.
  - Limitations: The picture is a stop (using the PixelPlanets shader as it should be, but the shader cost per celestial body). The light is all-pervading.
    The celestial body receives light in the same direction. In this scene, the distance to the star is not 3~12 Varage of Celestial Body Street. into the planet.
    When he comes in, paint him.

## Nebula color tests (`nebula_test.py`)
Set the same seed sky side-by-side with each `--colors` mode. The sky is full of shade, and the sky is full of shade.
Compare one scene with a fleet.
```
GODOT=/path/to/godot python3 backdrop/nebula_test.py OUT_DIR --pack out/game [--seeds a,b,...] [--modes raw,muted,space,mono]
                                                     [--res 1024] [--ships a,b,...]
```
- Basic Seeds: shipkit -1, shipkit-test, shipkit -4, shipkit -6, shipkit -10, shipkit -11 (green, purple, red nebulae).
- Fleet scene: fleet_shot.gd `--look=x,y,z` (only one direction taken). In the first mode sky, the color is the most dark. 20° and then,
  Above the 35°, below the 20°. All mods in the same direction.
- Results: OUT_DIR /sky/<seed>_<mode>/, proj/, shots/, panoramas.png and fleet.png (line: seed, column: mode), colors.json (nebulous and harmful) HSV,
  direction of view). Seed in this Container 6 Dog × Mode 4 Dog Medicine 5 Minutes.
- What we learned: The originals are green (shipkit -4), red (shipkit-test), and red (shipkit -11), which covers the screen and makes it more visible than the spacecraft. The `muted`
  The same color is turbid, but the green sky is still green. `space` is green as turquoise, purple as violet, rose as red as amber.
  And then there are the two colors in the sky. `mono` is the most calm, but the seed is less different. the Light of the Sun
  It was almost white in the rest of the mode. The sky is not caught by draw calls, so the cost is not in the mode.

## Benchmark (`shipkit.py bench`)
The basic sky and PixelPlanets pictures are taken from `bodies_test.py`'s sky_nosun/ and bodies/. Starting with step 16, the basic grouping also has a numerical data 4 for rotating celestial body. `shipkit.py bench` copies this bundle and sky_system.gd, sky_body.gd, skybox_faces.gdshader, celestial.gdshader, stellar.gdshaderinc, weather.gdshaderinc, prominence.gdshader, asteroid.gdshader, belt.gdshaderinc, belt_dust.gdshader to bench/backdrop/. Turning off the menu or `--sky=0` will give you a dark solid background.
- Other backgrounds: `python shipkit.py bench --backdrop OUT_DIR` (bodies_test.py results). If there is a missing file, nothing changes.
  Stop. The outer group uses the image provided by the group.
- Import settings (only when there is no.import): The sky side is VRAM compressed high quality (PC BPTC, mobile phone ASTC 4x4, 1 MB per face). Normal
  Compression (S3TC/ETC2, 0.5 MB) makes the dark nebula darker (an average of RGB in the sky is lossless 15.5/17.7/25.9.
  11/15.4/20.6 I changed the star to green. BPTC is the same as 14.9/17.2/24.9 with lossless eyes. Sprite is lossless (pixel image).
- The celestial body is the same size as bodies_shot.gd. The sun (direction light) comes from the star side (the bench mark turns off the background).
- Checked (Godot 4.6.3, 50 ships): Compatibility, Mobile, Forward+ all draw. In compatibility, draw calls from far, mid, near.
  +3, Video memory +24 MB. After importing, the PNG is also drawn in the project (instead of the exported game). This Container
  Unpacking the BPTC with software makes no sense.

## PixelPlanets planet sprites
Draws the [Create pixel assets with Shipkit](../pixelplanets/README.en.md) command from the repository root.
```
GODOT=/path/to/godot python3 shipkit.py pixel render SPEC OUT.png
```
- Example specifications: examples/pixel_planets/ {star,giant,moon,galaxy}.json(Armed Test), {star,gas,terran,moon}.json(celestial body test).
  The color key is "colors".
- `"normal_map": true` and OUT_normal.png.
- Note: render uses OUT.json together. If you send a file with the same name as the folder, the specification will be overwritten.
- examples/pixel_planets/shipkit-1/: Ship Kit -1 Sky-aligned sprites and their specifications (*.spec.json).
  silbaram/pixelplanets Drawn with `2f79024` (2026-12-17). Original color (`raw`) Matched to the sky. And then we don't draw. `fleet_test.py ... --pp backdrop/examples/pixel_planets/shipkit-1`
  You can turn it around (the color does not match the sky in other seeds).

## Changes from the upstream generator
- Original is point. 10 Ten thousand directions. Math.random The same sedation was different with each new one. Fix the seed here.
- Random numbers are not the same sky as a numpy web page.
- The smoothstep(1,1,x) term not defined in GLSL is subtracted. Uninitialized displace variables in the original shader are initialized to 0.

License: LICENSES.md
