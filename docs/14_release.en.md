# Shipkit 0.2.0 release notes

[한국어](14_release.md) · **English**

[Shipkit](../README.en.md) · [Installation](guide/README.en.md#setup) · [Studio screens](12_studio_screen_guide.en.md) · [Credits](13_licenses.en.md)

Shipkit 0.2.0 comes as a **source ZIP with Windows setup scripts**. Build ships across ten classes and three factions, then convert the same models to 2D sheets or slice stacks. Studio can also create twelve types of celestial bodies and planetary systems for Godot games.

## Changes in 0.2.0

Open the [browser preview](https://silbaram.github.io/shipkit/) and select **Fleet tour** to try it before installing. To explore offline, extract the ZIP and open `preview/index.html`.

- The [browser preview](15_browser_preview.en.md) lets you orbit 12 ships across 10 classes and inspect four sets of directional sprites for each.
- [Studio](12_studio_screen_guide.en.md) starts in English on first launch. Choose **한국어** on the welcome screen or toolbar to switch languages. Studio remembers your choice.
- [Ship sprite export](../pixelplanets/tools/ships/README.en.md) adds isometric and 2:1 pixel isometric views alongside the existing top and oblique views. It stops before overwriting a different script or shader.
- The experimental `--profile ultra` CLI option adds 4K textures and more detailed nozzles, turrets and cockpits for close-ups.

## Changes in 0.1.1

- The guides and flyby animation now use `docs/images/`. The distribution excludes development plans and internal review files.
- The generator and file formats are unchanged from 0.1.0. Existing ships and systems work without conversion.

## Check the download

| File | Contents |
|---|---|
| `shipkit-0.2.0.zip` | Studio and CLI source, recipes, textures, Godot examples and add-on, PixelPlanets, offline browser preview, Korean and English guides, tests and licenses |
| `shipkit-0.2.0.zip.sha256` | SHA-256 checksum and filename of this ZIP |

Put both files in the same directory and run the following in PowerShell. A result of `True` means the ZIP matches the checksum. If you see `False`, check the versions and download both files again. GitHub's automatically generated source archives have different checksums.

```powershell
$zip = 'shipkit-0.2.0.zip'
$expected = ((Get-Content -Raw -LiteralPath "$zip.sha256") -split '\s+')[0]
(Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash -eq $expected
```

## First installation

1. Install **64-bit Python 3.13** with Tcl/Tk. Extract the entire ZIP into a new writable folder and open the folder containing `setup.cmd`. Git is optional.
2. Run `setup.cmd`. It downloads packages over the internet and installs them in the local `bpyenv` folder. If you only need existing GLBs and planets, run `.\setup.cmd --2d` in PowerShell. You can switch to the full installation later.
3. Open `studio.cmd` and choose **Open 3D → Build ship**. For a 2D installation, set up Godot and choose **Open planets**. Press `F2` to check the tools for each task.

| Task | Additional requirements |
|---|---|
| Generate new 3D ships | Full setup installs Blender’s Python module `bpy` 5.3.1. |
| Convert GLBs to directional sheets, render planets or play a game | Supply a Godot 4 executable separately. We tested 4.7.2. |
| Create new slice stacks | Install Node.js 20 or later and ply2d 0.1.1. Only Godot is needed to play the exported scenes. |

[Set up Godot and ply2d](10_dev_guide.en.md#environment) · [Check the installation](guide/README.en.md#check-your-environment) · [Apply assets to a game](12_studio_screen_guide.en.md#apply-to-a-game)

## Known limitations and upgrades

- We tested Studio on Windows. The browser preview requires WebGL 2 for 3D. Mobile tests used touch emulation.
- New celestial bodies use extended terrain seeds. Older settings keep their original appearance. See [seed compatibility](../pixelplanets/README.en.md).
- Install updates in a new folder and keep your previous `out/`. To move a Studio ship, keep its entire `seed-<number>/` folder, including `build.log`. Keep the original asset folders alongside saved 2D scene JSON files.
- Press `Ctrl+O` to open [Recent work](12_studio_screen_guide.en.md#recent-work). If the list is empty, choose **Open other file** and select the Studio ship's `game/fleet.json` or `hi/fleet.json`, or a saved scene JSON. If you moved a result already in the list, select its row and click **Locate moved result**.
- Updating an older or manually edited `proto` or `bench` project may stop to protect your files. Keep the original and [choose a new output folder](08_godot_projects.en.md#choosing-and-refreshing-the-output-folder).

## Credits and distribution

Shipkit code carries the [MIT notice](../LICENSE). Shipkit-generated ships and their converted sheets and slice stacks use CC BY 3.0 under Michael Davies’s [original SpaceshipGenerator notice](../licenses/SpaceshipGenerator-LICENSE.txt). Retain the exported `CREDITS.txt` and accompanying licenses with your game and add credits for external GLBs and textures.

[Example ship credit](13_licenses.en.md#example-ship-credit) · [PixelPlanets, ply2d, fonts and other components](13_licenses.en.md#third-party-components) · [Distributing the tools](13_licenses.en.md#distributing-the-tools)
