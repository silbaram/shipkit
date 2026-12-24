# From a description to a PixelPlanets specification

[한국어](text-to-spec.md) · **English**

PixelPlanets (Godot 4) renders 12 types of celestial bodies from JSON specifications. This guide explains how to turn a written description into a specification.
Use the shipkit.py pixel command and shipkit/pixels/planet_catalog.json in the repository root.

## Workflow

1. **Choose a type.** See `python3 shipkit.py pixel catalog` to 12. Choose the right type of text.
   - Sea, Continent, River → `Terran Wet` / Ocean Island → `Islands` / Desert·Medium → `Terran Dry`
   - Ice and snow → `Ice World` / Lava and volcano → `Lava World` / Atmospheric-free moon, crater → `No atmosphere`
   - Gas planet, band → `Gas giant 1` / ringed gas planet → `Gas giant 2`
   - Asteroids → `Asteroid` / Black Hole → `Black Hole` / Galaxy → `Galaxy` / Stars·Solar → `Star`
   - Do not throw away the right kind (e.g. polar ice caps, city lights) but write down the "unincorporated" in the report.
2. **Check with Khan.** `python3 shipkit.py pixel catalog "<종류>"` shows the number of colors, the meaning of each color, and the control value.
3. **Pick a color.**Then put it in the**Dark color order from light color** (in front of the light, behind the shade).
   - When generating multiple steps in a reference color, use `python3 shipkit.py pixel ramp "#c8553d" 4`.
   - If you look at the shade, it looks pixelated. Original primary color (`default colours`) is also referenced.
   - If there is no color in the text, use the default color of that kind or leave it blank (the default color is `colors`).
4. **Controlled.**Words such as "cloudy", "small island" and "wide ring" in the text are moved to the catalog's control value. The value is selected within the tested range. There is a lot of confusion in the way you read it (e.g. `cloud_cover` is the larger the cloud).**Little.**).
5. **Rest.**
   - `seed`: 0..999. It just changes shape. If you want to write the same seed, divide the hash of the article by 1000.
   - `pixels`: Basic 100, 16..2048. "Small Icon" is 50, "Big Picture" is 200. If you want to zoom in and out of the game, write a list like `[50, 100, 200]`. Per Size `OUT_50.png`, `OUT_100.png` Like a normal map, the larger the planet, the better it is drawn. As the camera approaches, change it to a larger sheet.
   - `light`: [x, y], 0.. 1, (0,0) in the upper left. "Light from the top left" = [0.3, 0.3], "Half-shade" = [0.0, 0.5]. `Star` has no light direction.
   - `rotation`: Radian. Normal 0.
   - `export`: `{"frames": 프레임 수, "columns": 한 줄 칸 수, "margin": 0, "fps": 10}`. fps is the fastest to play in the game (default 10), entering the column information and Godot scene. A round of rotation is divided into frames, leading to the beginning and end. Preliminary frames. 1.
   - `layers`: Layers can be hidden, such as `{"Cloud": false}` (e.g. planets without clouds, gas planets without rings).
   - `normal_map`To use the lights in the game. `true`. The same size as the `OUT_normal.png`. The light is then painted evenly in front (`"lighting": "flat"`), and the shade is made of game lights. Galaxy, Star and Black Hole cannot be used.
6. **Check.** `python3 shipkit.py pixel validate spec.json`. If there is an error, correct it. Warnings are read and judged.
7. **Draw.** `python3 shipkit.py pixel render spec.json out.png`. The column information `out.json` (the column size, frame, line count, fps, file by size) also appears. If you want to play the game, use the `python3 shipkit.py pixel bundle spec.json 폴더 [이름]`. With pictures, normal maps, and column information, `이름.tscn` and `planet_sprite.gd` appear in the folder and drag and drop the scene into the second Godot 4 project. Godot If 4 is not placed on `godot`, `GODOT=<바이너리 경로>` is placed in front of it. On the server without a screen, you can use xvfb-run.
8. **Check with your eyes.** Open the picture and see if it fits. If it doesn’t, change the color and the control value one by one. It ends in two or three.
9. **Look.** Figure JSON, together with what is missing from the article.

## A star and its planets

Instead of making them all at once, make the stars first and then attach the planets one by one.

1. **Not much start.** Create a Star or Black Hole specification in the order above. `python3 shipkit.py pixel system new 폴더 별.json 이름`. The folder contains star clusters, `system.json`, and `system.tscn`.
2. **attaching the planet.** Create a planetary specification and ask the user which solar system to attach to, or read from the text ("past it in the red star solar system"). If not, I'm going to try `bundle`. When attached. `python3 shipkit.py pixel system add 폴더 행성.json 이름 --orbit 거리`.
   - `--orbit`: Distance from the center (game pixel). From the inside, it will be about 1.5 times the size of a star and 2~3 times the diameter of a planet. Warnings are coming.
   - `--period`: One wheel in seconds. The further you are outside the street, the slower you are.
   - `--around 이름`If you pick a planet that has already been attached to it instead of a star, it becomes the moon of that planet. Moon distance is from the planet's radius + Moon diameter.
   - `--phase 각도`You can also use `--diameter 크기`.
   - normal_map turns on if not used separately (lights up in the starry direction).
3. **Subtract.** If you do `add` again with the same name, only the celestial body is drawn again (keep the value you wrote before if you don't give it an orbital value). Subtract from `system remove 폴더 이름` (when moon is present). See also `system show 폴더`.
4. **In the game.** Insert the folder into the Godot 4 project and place the `system.tscn` in the scene. The starlight reaches only this solar system's celestial body (light mask 2), and the dark planet at night is assigned an ambient of `planet_lit.gdshader`, so that no other pictures of the game change. The orbits are changed to `orbit.gd` radius, period, squash (an ellipse smaller than 1), and show_path.

## A large planet behind a battle

It is used when the spaceship lays a planet that fills the screen behind the fighting screen. Don't burn with sheets, draw directly with shaders in the game.

- `python3 shipkit.py pixel backdrop spec.json 폴더 [이름] [--turn 초]`. The folders `이름.tscn` and `planet_live.gd` appear. `--turn` is a one-wheeled second (default 120, stops if 0).
- The specification `pixels` is the number one, 16..4096 and **Display Size**. The node size is set to 1. So that one pixel of the planet is like a pixel of spaceship, and the picture doesn't seem to match. `export` and `normal_map` are not used. The light direction is set to `light` and the game's solution direction.
- The output folder contains the required `Planets/`. Move the folder.
- The starting point of rotation is the first column of the sheet. When the size is very large, the pattern becomes smooth, reducing the pixel feel. If you want to feel tougher, reduce `pixels` and grow nodes (the planet pixel is thicker than the spacecraft).
- Seats (`render` and `bundle`) are up to 2048, but if the column size × the number of rows exceeds 16384, error will occur and warning will occur if 8192 is exceeded (web and mobile phone limit).

Spaceship images are made with the [Convert ship](tools/ships/README.en.md) command `python3 shipkit.py pixel ships`.

## Sample specifications

```json
{
  "type": "Islands",
  "seed": 412,
  "pixels": 100,
  "light": [0.35, 0.35],
  "dither": true,
  "colors": ["#e08fd0", "#a35bb8", "#4a2a6b",
             "#f5d76e", "#d99b48", "#9c5a3c", "#5e3433",
             "#ffffff", "#e6d9f2", "#a78bc9", "#6b4f8f"],
  "extra": {"Land": {"land_cutoff": 0.55}, "Cloud": {"cloud_cover": 0.6}},
  "export": {"frames": 16, "columns": 8, "margin": 0}
}
```

## Notes

- See also Seed 1,000. If you need more variations, change the `size`-like control values together.
- `Gas giant 2` is a planet-sized 3 spacecraft, and `Star` and `Black Hole` are the 2 spacecraft (due to ring and light).
- The normal map is Godot (OpenGL), so the green is above. Godot In 2D, replace the texture of Sprite2D with CanvasTexture, place the picture in the diffuse, normal map in the normal, PointLight2D (gain height) and darkened CanvasModulate. See also `tools/tests/lit_test.gd`. A scene created by a bundle will take care of this connection.
- The values of the bundle scene (`planet_sprite.gd`): `fps`, `speed_scale` (when 0 is stopped, negative side is reversed), `diameter` (the diameter of the planet in the game, the smallest size in the base), and `auto_size` (when the camera approaches it is replaced by a larger sheet).
- A normal map is a planetary ball shape standard. The rings are flattened, and the asteroids are made from a softly raised shape inside the rim. Terran Dry is a flat, but the front remains a little brighter.
- You can also write other values in `advanced` in the catalog, but make sure to check the figure for untested values.
