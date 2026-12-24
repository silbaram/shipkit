# 13 Game distribution and licenses

[한국어](13_licenses.md) · **English**

[Shipkit](../README.en.md) · [Guide index](README.en.md) · [Studio screen guide](12_studio_screen_guide.en.md)

**You can use Shipkit-generated ships in commercial games with attribution.** In Studio, choose **라이선스** (Licenses) or press `F1` to copy the basic ship credit. Start with the `CREDITS.txt` from the exported pack when preparing a release.

## Which files are you distributing?

Shipkit creator silbaram used AI to create the [six concept references](../design_system/references/README.en.md). In the table below, generated ships are models produced by the Shipkit procedural generator and assets converted from those models.

| Material | Terms and action |
|---|---|
| Shipkit code, Studio and original Godot example code | [MIT](../LICENSE). Retain the copyright and permission notices with copies or substantial portions. |
| SpaceshipGenerator-based ships and sheets or slice stacks derived from them | Follow [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) as specified in the [original notice](../licenses/SpaceshipGenerator-LICENSE.txt). Credit the author, work and source, link the license and describe adaptations. |
| Imported GLBs, textures and backdrops | Check the rights and terms for the original assets and add the applicable notices. Conversion preserves the original rights. |
| Planets, systems and backgrounds | Retain the notices for code and images you distribute. See the component list below and [background sources](../backdrop/LICENSES.md). |

The ship attribution terms alone do not require publishing your game's source code. [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/legalcode.en) allows commercial sharing and adaptation under its conditions. The author expressed reservations about direct model sales. If you intend to sell models themselves, review the [author's note](https://github.com/a1studmuffin/SpaceshipGenerator/blob/master/LICENSE) and the terms of your marketplace.

## Before releasing a game

1. **Find the notice.** `build` writes it in the selected `game/` or `hi/` profile. `proto` and `bench` put it at the project root. Look in the output folder for 2D conversions, planets, systems and Studio game packs. A scene connected to an existing game uses `res://shipkit/<scene ID>/`. Use `pixel stack-pack` for distribution. `pixel stack` creates a working cache.
2. **Check the source assets.** In a 2D fleet's `ships.json`, `ship_origin` is `shipkit` when the GLB contains the generator tag and `unmarked` when the tag is absent. Editors can strip tags and older results may lack this field. Credit any Shipkit-generated ships even if the tag is missing. For mixed packs, identify which files belong to each source.
3. **Review the text.** Add your actual changes and third-party notices as in the example below. Ordinary asset exports use a separate name such as `Shipkit-CREDITS.txt` if the existing credits differ. Managed Godot projects [stop a refresh](08_godot_projects.en.md#choosing-and-refreshing-the-output-folder) when a new file conflicts with yours.

   If `Shipkit-CREDITS.txt` is also in use, look for a numbered file such as `Shipkit-2-CREDITS.txt`. `PixelPlanets-LICENSE.txt` and `ply2d-LICENSE.txt` use fixed names. If an existing copy differs, the export stops to protect it. Choose a separate folder.

4. **Open the final build.** Make the notices available in the credits screen or accompanying documentation. Keep the supplied texts such as `PixelPlanets-LICENSE.txt` and `ply2d-LICENSE.txt`. Godot may omit plain text files. Place them beside the game or add `*.txt` to the export filter. Check the engine and third-party notices for your version using the [Godot distribution guide](https://docs.godotengine.org/en/stable/about/complying_with_licenses.html).

### Example ship credit

> Ships generated with [Shipkit](https://github.com/silbaram/shipkit), based on [SpaceshipGenerator](https://github.com/a1studmuffin/SpaceshipGenerator) by Michael Davies. Licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). We repainted the hulls and converted the models to directional sprite sheets.

## Third-party components

| Component | Source and notices |
|---|---|
| SpaceshipGenerator by Michael Davies | [Original MIT software and CC BY 3.0 content terms](../licenses/SpaceshipGenerator-LICENSE.txt) |
| PixelPlanets by Deep-Fold | [MIT](../pixelplanets/LICENSE) |
| GIF exporter and LZW by Igor Santarek | [GIF MIT](../pixelplanets/addons/gdgifexporter/LICENSE) · [LZW MIT](../pixelplanets/addons/gdgifexporter/gif-lzw/LICENSE) |
| ply2d by Daniel White | [MIT](../pixelplanets/tools/ships/ply2d-LICENSE.txt) |
| space-3d by Rye Terrell and webgl-noise by Stefan Gustavson and Ashima Arts | [Unlicense and backdrop sources](../backdrop/LICENSES.md) · [Noise MIT](../licenses/webgl-noise-LICENSE.txt) |
| Silkscreen Expanded by Jason Kottke | [Author's OFL statement](https://kottke.org/plus/type/silkscreen/) · [SIL OFL 1.1](../pixelplanets/Silkscreen-OFL.txt). Include the notices and license with the font when redistributing it. |

The bundled `slkscre.ttf` identifies itself as Expanded 1.0 from 1999. Its SHA-256 matches the file in the [older four-face distribution](https://www.dafont.com/silkscreen.font). Its `readme.txt` permits personal and corporate use and redistribution of the unmodified font on a website. It asks users to avoid redistributing modified copies. The author's current page lists the Silkscreen family under the OFL. Shipkit ships the unchanged file and records both notices.

## Distributing the tools

This repository does not ship Blender or [`bpy`](https://pypi.org/project/bpy/) binaries. `bpy` is distributed under GPL-3.0. Shipkit's MIT notice does not cover Blender. Before bundling Blender or `bpy` or distributing a combined program, check the scope, license and corresponding source obligations under [GPL 3.0](https://opensource.org/license/gpl-3.0). Check the notices for your versions of Godot, Node.js and any other runtimes you include.

The generated credits help identify sources. They cannot verify rights to imported files or determine all obligations for your distribution.
