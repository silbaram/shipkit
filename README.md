# Shipkit

**한국어** · [English](README.en.md)

[![Shipkit CI](https://github.com/silbaram/shipkit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/silbaram/shipkit/actions/workflows/ci.yml)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB)](docs/guide/README.md#준비)
[![Godot 4.7.2](https://img.shields.io/badge/Godot-4.7.2-478CBF)](docs/10_dev_guide.md#환경)
[![코드 · MIT](https://img.shields.io/badge/Code-MIT-287764)](LICENSE)
[![생성 함선 · CC BY 3.0](https://img.shields.io/badge/Ships-CC_BY_3.0-805B22)](docs/13_licenses.md)

함종과 세력, 씨앗을 골라 우주선을 만들고 **3D 모델과 2D 픽셀 시트**로 내보내세요. Godot에서 직접 만든 항성계를 비행할 수도 있어요.

![푸른 행성 위로 해가 떠오르는 가운데 Shipkit 호위함과 전투기 두 대가 고리 행성을 향해 선회하는 모습](plans/samples/shipkit_flyby.webp)

[릴리스 목록](https://github.com/silbaram/shipkit/releases) · [ZIP 확인](docs/14_release.md) · [설치하기](docs/guide/README.md#준비) · [Studio 화면 안내](docs/12_studio_screen_guide.md) · [문서 목차](docs/README.md)

## 빠른 시작

Windows에서 Tcl/Tk가 포함된 64비트 Python 3.13을 준비하세요. ZIP을 받았다면 전체를 새 폴더에 풀고, `setup.cmd`가 있는 폴더에서 처음 한 번 설치하세요. 이후에는 `studio.cmd`만 열면 됩니다.

```powershell
.\setup.cmd
.\studio.cmd
```

첫 안내에서 **3D 모델 열기**를 선택하세요. `F2`로 [시작 안내와 도구 확인](docs/12_studio_screen_guide.md#첫-실행과-도구-확인)을 다시 열 수 있어요.

**한 척 만들기 → 비교할 배 고정 → 다음**으로 두 전투기를 비교하세요. 아래 예시처럼 왼쪽 배를 쓰려면 **좌우 교체 → 2D로 변환**을 누르세요.

| [3D 함선 만들고 비교하기](docs/guide/README.md#빠른-시작) | [같은 함선을 2D로 변환하기](docs/12_studio_screen_guide.md#2d-변환) |
|:---:|:---:|
| ![씨앗 0과 1로 만든 이지스 전투기 두 척](plans/samples/studio_3d.png) | ![전투기 상면과 32방향 픽셀 시트의 무기·엔진 위치](plans/samples/studio_convert.png) |

## Godot에서 실행하기

함선 시트 변환, 천체 렌더링과 게임 실행에는 [Godot 4를 별도로 준비](docs/10_dev_guide.md#환경)하세요.

| [행성과 함선을 2D 장면에 놓기](docs/12_studio_screen_guide.md#2d-장면) | [3D 항성계에서 시험 비행하기](docs/guide/prototype.md#시험-비행) |
|:---:|:---:|
| ![Studio에서 배치한 행성, 위성, 2D 함선을 Godot에서 실행한 화면](plans/samples/phase31_game.png) | ![Godot에서 가까이 본 가스 행성의 고리와 소행성](plans/samples/phase30_ring.png) |

행성 하나로 시작하려면 **천체 → 실시간 배경 → 실시간 배경 만들기**를 누르세요. **게임에 적용…**에서 [새 예제를 만들거나 기존 게임에 연결](docs/12_studio_screen_guide.md#게임에-적용)할 수 있어요.

[명령어와 출력 파일](docs/guide/cli.md) · [3D 함선 가져오기](docs/guide/godot.md) · [디자인 시스템](design_system/README.md) · [개발 계획](plans/development_plan.md)

[버그 신고](https://github.com/silbaram/shipkit/issues/new?template=bug_report.yml) · [기능 제안](https://github.com/silbaram/shipkit/issues/new?template=feature_request.yml)

[SpaceshipGenerator를 바탕으로 만든 키트](docs/01_overview.md#원본-생성기와-무엇이-다른가) · [코드 MIT](LICENSE) · [생성 함선 CC BY 3.0과 게임 배포 안내](docs/13_licenses.md)
