# Shipkit

[한국어](README.md) · **English**

[![Shipkit CI](https://github.com/silbaram/shipkit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/silbaram/shipkit/actions/workflows/ci.yml)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB)](docs/guide/README.en.md#setup)
[![Godot 4.7.2](https://img.shields.io/badge/Godot-4.7.2-478CBF)](docs/10_dev_guide.en.md#environment)
[![Code · MIT](https://img.shields.io/badge/Code-MIT-287764)](LICENSE)
[![Generated ships · CC BY 3.0](https://img.shields.io/badge/Ships-CC_BY_3.0-805B22)](docs/13_licenses.en.md)

**Build your own space fleet with one command. No modeling needed.** Pick a ship class, a faction and a seed, and out comes a ship with armor plates, turrets, engines and a hull number. Change the seed and you get another ship. Export it as a **3D model or a 2D pixel art sprite sheet** and drop it into your game.

![A Vanguard battleship passing a blue planet, a Corsair battleship firing its guns, a Sovereign battleship firing a beam, and all three heading for a ringed planet](docs/images/ultra_reel.webp)

<p align="center"><sub>Battleships made by Shipkit at <code>ultra</code> quality, filmed in Godot 4. The ships were not touched up by hand;<br>the shots, beam and engine flames are effects attached to the weapon and engine positions marked on each ship.</sub></p>

[Releases](https://github.com/silbaram/shipkit/releases) · [Verify the ZIP](docs/14_release.en.md) · [Installation](docs/guide/README.en.md#setup) · [Studio screen guide](docs/12_studio_screen_guide.en.md) · [Documentation](docs/README.en.md)

**Try before installing** · [Browser preview](https://silbaram.github.io/shipkit/) · [Controls](docs/15_browser_preview.en.md) · [Download for desktop](https://github.com/silbaram/shipkit/releases/latest)

Start **Fleet tour** to see 12 ships from three factions. Drag to orbit your favorite, then switch to **2D sprites** to compare four projections of the same ship. All you need is a browser.

## Three factions, ten ship classes

From 7 m fighters to battleships over 70 m long: build **fighters, corvettes, frigates, destroyers, cruisers, carriers, battleships, transports, miners and freighters** in the style of three factions.

| Vanguard | Corsair | Sovereign |
|:---:|:---:|:---:|
| ![A Vanguard battleship with broad gray armor plates and a split prow](docs/images/ultra_vanguard.jpg) | ![A rough, dark Corsair battleship firing its main guns in front of a lava planet](docs/images/ultra_corsair.jpg) | ![A Sovereign battleship with white armor, gold trim and ring engines](docs/images/ultra_sovereign.jpg) |
| An elite navy with angular armor and rail turrets | Outlaws with worn armor and exposed machinery | A high-tech fleet of white ceramic, gold trim and prism beams |

Every ship comes with what a game needs: turrets that turn on their own, marked weapon and engine positions, a collision shape and simpler models for longer distances.

## `ultra`: the closer you look, the more you see

`ultra` is a new trial quality level for shots that fill the screen. Armor plates with real gaps between them cover the whole hull of large ships, turrets and nozzles get rounder, and fighters get a cockpit. Textures are 4K.

![The same Corsair battleship wiped between hi and ultra. Armor plates, pipes and vents appear in ultra.](docs/images/ultra_compare.webp)

<p align="center"><sub>Same seed, same ship: <code>ultra</code> on the left, the high-quality <code>hi</code> on the right.</sub></p>

| Rail turrets | Engine nozzles |
|:---:|:---:|
| ![Rail turrets in front of the bridge and bolted armor plates](docs/images/ultra_turret.jpg) | ![Four engine nozzles of a Corsair battleship surrounded by machinery](docs/images/ultra_engine.jpg) |
| **Runway and hangars** | **Cockpit** |
| ![A Vanguard carrier with a lit runway and side hangars](docs/images/ultra_hangar.jpg) | ![A Vanguard fighter with its cockpit visible through the glass canopy](docs/images/ultra_cockpit.jpg) |
| **Gatling gun** | **Cargo tanks** |
| ![A Corsair fighter with a huge forward gatling gun](docs/images/ultra_gatling.jpg) | ![A Vanguard freighter carrying tanks strapped around its spine](docs/images/ultra_freighter.jpg) |

Build the Corsair battleship shown above yourself. After [setup](#quick-start), run this in the same folder to get `out/ultra/battleship_02.glb`.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py build --profile ultra --only battleship_02 --roles battleship --out out
```

For now `ultra` is available from the command line only, and its ships are heavy: a battleship has 110,000 to 250,000 triangles and takes 12 to 26 MB, plus about 4 MB of 4K textures. Use it to show a few ships up close, and the light `game` profile for fleets. [More about `ultra`](docs/01_overview.en.md#the-trial-ultra-profile)

## Quick start

On Windows, install 64-bit Python 3.13 with Tcl/Tk. If you downloaded a ZIP, extract it into a new folder. Open PowerShell in the folder containing `setup.cmd` and run setup once. Open `studio.cmd` whenever you want to use Studio.

```powershell
.\setup.cmd
.\studio.cmd
```

Studio starts in English. Select **한국어** on the welcome screen or top bar to switch to Korean. Select **English** to switch back. Studio remembers your choice. The screenshots below show the Korean interface.

On first launch, choose **Open 3D** (3D 모델 열기). Press `F2` to reopen the [guide and tool checks](docs/12_studio_screen_guide.en.md#first-launch-and-tool-checks).

To compare two fighters, select **Build ship** (한 척 만들기), **Pin to compare** (비교할 배 고정), then **Next** (다음). To convert the ship on the left, select **Swap** (좌우 교체) and **Convert to 2D** (2D로 변환).

| [Build and compare 3D ships](docs/guide/README.en.md#quick-start) | [Convert the same ship to 2D](docs/12_studio_screen_guide.en.md#2d-conversion) |
|:---:|:---:|
| ![Two Vanguard fighters generated with seeds 0 and 1](docs/images/studio_3d.png) | ![Top view and weapon and engine sockets on a 32-direction sprite sheet](docs/images/studio_convert.png) |

[Compare top, oblique, isometric and 2:1 pixel sheets in Godot](pixelplanets/tools/ships/README.en.md#compare-projections).

## Try it in Godot

Fly through a star system you built and command a fleet.

![A Shipkit frigate and two fighters bank toward a ringed planet as the sun rises over a blue world](docs/images/shipkit_flyby.webp)

[Set up Godot 4 separately](docs/10_dev_guide.en.md#environment) to convert ships to sprite sheets, render planets or run a game.

| [Place planets and ships in a 2D scene](docs/12_studio_screen_guide.en.md#2d-scene) | [Fly through a 3D star system](docs/guide/prototype.en.md#test-flight) |
|:---:|:---:|
| ![Godot running a scene with a planet, a moon and a 2D ship placed in Studio](docs/images/studio_game.png) | ![A close view of a gas giant’s rings and asteroids in Godot](docs/images/planet_rings.png) |

To start with one planet, open **Planets** (천체) → **Live backdrop** (실시간 배경) → **Build backdrop** (실시간 배경 만들기). Under **Apply to game…** (게임에 적용…), [create a demo or connect an existing game](docs/12_studio_screen_guide.en.md#apply-to-a-game).

[Commands and output files](docs/guide/cli.en.md) · [Import 3D ships](docs/guide/godot.en.md) · [Design system](design_system/README.en.md)

[Report a bug](https://github.com/silbaram/shipkit/issues/new?template=bug_report.yml) · [Request a feature](https://github.com/silbaram/shipkit/issues/new?template=feature_request.yml)

[Built on SpaceshipGenerator](docs/01_overview.en.md#changes-from-the-original-generator) · [Code · MIT](LICENSE) · [Generated ships · CC BY 3.0 and game credits](docs/13_licenses.en.md)
