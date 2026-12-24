# Shipkit

[한국어](README.md) · **English**

[![Shipkit CI](https://github.com/silbaram/shipkit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/silbaram/shipkit/actions/workflows/ci.yml)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB)](docs/guide/README.en.md#setup)
[![Godot 4.7.2](https://img.shields.io/badge/Godot-4.7.2-478CBF)](docs/10_dev_guide.en.md#environment)
[![Code · MIT](https://img.shields.io/badge/Code-MIT-287764)](LICENSE)
[![Generated ships · CC BY 3.0](https://img.shields.io/badge/Ships-CC_BY_3.0-805B22)](docs/13_licenses.en.md)

Choose a ship class, faction and seed. Export your ship as a **3D model or a 2D pixel art sprite sheet**, then fly through a star system you built in Godot.

![A Shipkit frigate and two fighters bank toward a ringed planet as the sun rises over a blue world](plans/samples/shipkit_flyby.webp)

[Releases](https://github.com/silbaram/shipkit/releases) · [Verify the ZIP](docs/14_release.en.md) · [Installation](docs/guide/README.en.md#setup) · [Studio screen guide](docs/12_studio_screen_guide.en.md) · [Documentation](docs/README.en.md)

## Quick start

On Windows, install 64-bit Python 3.13 with Tcl/Tk. If you downloaded a ZIP, extract it into a new folder. Open PowerShell in the folder containing `setup.cmd` and run setup once. Open `studio.cmd` whenever you want to use Studio.

```powershell
.\setup.cmd
.\studio.cmd
```

On first launch, choose **Open 3D model** (3D 모델 열기). Press `F2` to reopen the [guide and tool checks](docs/12_studio_screen_guide.en.md#first-launch-and-tool-checks).

To compare two fighters, select **Build one ship** (한 척 만들기), **Pin for comparison** (비교할 배 고정), then **Next** (다음). To convert the ship on the left, select **Swap sides** (좌우 교체) and **Convert to 2D** (2D로 변환).

| [Build and compare 3D ships](docs/guide/README.en.md#quick-start) | [Convert the same ship to 2D](docs/12_studio_screen_guide.en.md#2d-conversion) |
|:---:|:---:|
| ![Two Vanguard fighters generated with seeds 0 and 1](plans/samples/studio_3d.png) | ![Top view and weapon and engine sockets on a 32-direction sprite sheet](plans/samples/studio_convert.png) |

## Try it in Godot

[Set up Godot 4 separately](docs/10_dev_guide.en.md#environment) to convert ships to sprite sheets, render planets or run a game.

| [Place planets and ships in a 2D scene](docs/12_studio_screen_guide.en.md#2d-scene) | [Fly through a 3D star system](docs/guide/prototype.en.md#test-flight) |
|:---:|:---:|
| ![Godot running a scene with a planet, a moon and a 2D ship placed in Studio](plans/samples/phase31_game.png) | ![A close view of a gas giant’s rings and asteroids in Godot](plans/samples/phase30_ring.png) |

To start with one planet, open **Celestial bodies** (천체) → **Live backdrop** (실시간 배경) → **Create live backdrop** (실시간 배경 만들기). Under **Apply to game…** (게임에 적용…), [create a demo or connect an existing game](docs/12_studio_screen_guide.en.md#apply-to-a-game).

[Commands and output files](docs/guide/cli.en.md) · [Import 3D ships](docs/guide/godot.en.md) · [Design system](design_system/README.en.md) · [Development plan](plans/development_plan.en.md)

[Report a bug](https://github.com/silbaram/shipkit/issues/new?template=bug_report.yml) · [Request a feature](https://github.com/silbaram/shipkit/issues/new?template=feature_request.yml)

[Built on SpaceshipGenerator](docs/01_overview.en.md#changes-from-the-original-generator) · [Code · MIT](LICENSE) · [Generated ships · CC BY 3.0 and game credits](docs/13_licenses.en.md)
