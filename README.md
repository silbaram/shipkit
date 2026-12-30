# Shipkit

**한국어** · [English](README.en.md)

[![Shipkit CI](https://github.com/silbaram/shipkit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/silbaram/shipkit/actions/workflows/ci.yml)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB)](docs/guide/README.md#준비)
[![Godot 4.7.2](https://img.shields.io/badge/Godot-4.7.2-478CBF)](docs/10_dev_guide.md#환경)
[![코드 · MIT](https://img.shields.io/badge/Code-MIT-287764)](LICENSE)
[![생성 함선 · CC BY 3.0](https://img.shields.io/badge/Ships-CC_BY_3.0-805B22)](docs/13_licenses.md)

**모델링 없이, 명령 한 줄로 나만의 우주 함대를 만드세요.** 함종과 세력, 씨앗만 고르면 장갑판부터 포탑, 엔진, 함번까지 갖춘 우주선이 나와요. 씨앗을 바꾸면 또 다른 배가 나오고요. 완성한 배는 **3D 모델과 2D 픽셀 시트**로 내보내 게임에 바로 넣으세요.

![푸른 행성 앞을 지나는 이지스 전함, 포격하는 커세어 전함, 빔을 쏘는 소버린 전함, 고리 행성을 향해 나란히 가는 세 전함](docs/images/ultra_reel.webp)

<p align="center"><sub>Shipkit이 <code>ultra</code> 품질로 만든 전함을 Godot 4에 넣고 찍은 화면이에요. 배는 손으로 다듬지 않았고,<br>포탄과 빔, 엔진 불꽃은 배에 표시된 무기·엔진 위치에 효과를 붙인 거예요.</sub></p>

[릴리스 목록](https://github.com/silbaram/shipkit/releases) · [ZIP 확인](docs/14_release.md) · [설치하기](docs/guide/README.md#준비) · [Studio 화면 안내](docs/12_studio_screen_guide.md) · [문서 목차](docs/README.md)

**설치 전에 체험하기** · [웹 체험판](https://silbaram.github.io/shipkit/) · [사용 방법](docs/15_browser_preview.md) · [데스크톱 버전 받기](https://github.com/silbaram/shipkit/releases/latest)

**함대 감상**을 누르면 세 세력의 함선 12척이 차례로 등장합니다. 마음에 드는 배를 드래그해 돌려 보거나 **2D 시트**에서 같은 배의 네 가지 투영을 비교하세요. 브라우저만 있으면 됩니다.

## 세 세력, 열 가지 함종

7 m 전투기부터 70 m가 넘는 전함까지 **전투기, 코르벳, 호위함, 구축함, 순양함, 항모, 전함, 운송선, 채굴선, 화물선**을 세 세력의 모습으로 만들 수 있어요.

| 이지스 | 커세어 | 소버린 |
|:---:|:---:|:---:|
| ![넓은 회색 장갑판과 갈라진 뱃머리의 이지스 전함](docs/images/ultra_vanguard.jpg) | ![용암 행성 앞에서 주포를 쏘는 거칠고 어두운 커세어 전함](docs/images/ultra_corsair.jpg) | ![흰 장갑과 금빛 테, 고리 엔진을 단 소버린 전함](docs/images/ultra_sovereign.jpg) |
| 각진 장갑과 레일 포탑을 갖춘 정예 해군 | 낡은 장갑에 기계를 드러낸 무법자 | 흰 세라믹과 금빛 테, 프리즘 빔의 첨단 함대 |

배마다 게임에 필요한 것이 이미 들어 있어요. 포탑은 따로 돌고, 무기와 엔진 위치가 표시돼 있고, 충돌 모양과 거리별 간략 모델도 함께 나와요.

## 가까이 볼수록 드러나는 `ultra`

새로 시험 중인 `ultra`는 화면을 가득 채우는 장면을 위한 품질이에요. 큰 배에는 틈이 실제로 벌어진 장갑판이 선체 전체를 덮고, 포탑과 노즐은 더 둥글어지고, 전투기에는 조종석이 생겨요. 텍스처는 4K예요.

![같은 커세어 전함을 hi와 ultra로 번갈아 보여 주는 비교. ultra에서 장갑판과 배관, 환기구가 나타나요.](docs/images/ultra_compare.webp)

<p align="center"><sub>같은 씨앗, 같은 배예요. 왼쪽이 <code>ultra</code>, 오른쪽이 고품질 <code>hi</code>예요.</sub></p>

| 레일 포탑 | 엔진 노즐 |
|:---:|:---:|
| ![함교 앞에 나란히 선 레일 포탑과 볼트가 박힌 장갑판](docs/images/ultra_turret.jpg) | ![기계 장치에 둘러싸인 커세어 전함의 엔진 노즐 네 개](docs/images/ultra_engine.jpg) |
| **활주로와 격납고** | **조종석** |
| ![유도등이 켜진 활주로와 옆 격납고가 보이는 이지스 항모](docs/images/ultra_hangar.jpg) | ![유리 덮개 안으로 조종석이 비치는 이지스 전투기](docs/images/ultra_cockpit.jpg) |
| **개틀링** | **화물 탱크** |
| ![커다란 개틀링을 앞으로 내민 커세어 전투기](docs/images/ultra_gatling.jpg) | ![탱크를 척추 둘레에 묶어 나르는 이지스 화물선](docs/images/ultra_freighter.jpg) |

위의 커세어 전함을 직접 만들어 보세요. [설치](#빠른-시작)를 마친 폴더에서 실행하면 `out/ultra/battleship_02.glb`가 나와요.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py build --profile ultra --only battleship_02 --roles battleship --out out
```

`ultra`는 아직 명령행에서만 만들 수 있고, 전함 한 척이 삼각형 11만~25만 개, 12~26 MB로 무거워요(4K 텍스처 약 4 MB 별도). 몇 척을 크게 보여 줄 때 쓰고, 함대를 띄울 때는 가벼운 `game`을 쓰세요. [`ultra` 자세히 보기](docs/01_overview.md#시험-중인-ultra)

## 빠른 시작

Windows에서 Tcl/Tk가 포함된 64비트 Python 3.13을 준비하세요. ZIP을 받았다면 전체를 새 폴더에 풀고, `setup.cmd`가 있는 폴더에서 처음 한 번 설치하세요. 이후에는 `studio.cmd`만 열면 됩니다.

```powershell
.\setup.cmd
.\studio.cmd
```

Studio는 처음에 영어로 열립니다. 시작 안내나 상단의 **한국어**를 누르면 한국어로 다시 열리고, 다음 실행에도 선택이 유지됩니다. 영어로 돌아가려면 **English**를 누르세요.

첫 안내에서 **3D 모델 열기**를 선택하세요. `F2`로 [시작 안내와 도구 확인](docs/12_studio_screen_guide.md#첫-실행과-도구-확인)을 다시 열 수 있어요.

**한 척 만들기 → 비교할 배 고정 → 다음**으로 두 전투기를 비교하세요. 아래 예시처럼 왼쪽 배를 쓰려면 **좌우 교체 → 2D로 변환**을 누르세요.

| [3D 함선 만들고 비교하기](docs/guide/README.md#빠른-시작) | [같은 함선을 2D로 변환하기](docs/12_studio_screen_guide.md#2d-변환) |
|:---:|:---:|
| ![씨앗 0과 1로 만든 이지스 전투기 두 척](docs/images/studio_3d.png) | ![전투기 상면과 32방향 픽셀 시트의 무기·엔진 위치](docs/images/studio_convert.png) |

[Godot에서 상면·사선·아이소메트릭·2:1 픽셀 시트 비교하기](pixelplanets/tools/ships/README.md#투영-비교)

## Godot에서 실행하기

직접 만든 항성계를 비행하고 함대를 지휘해 보세요.

![푸른 행성 위로 해가 떠오르는 가운데 Shipkit 호위함과 전투기 두 대가 고리 행성을 향해 선회하는 모습](docs/images/shipkit_flyby.webp)

함선 시트 변환, 천체 렌더링과 게임 실행에는 [Godot 4를 별도로 준비](docs/10_dev_guide.md#환경)하세요.

| [행성과 함선을 2D 장면에 놓기](docs/12_studio_screen_guide.md#2d-장면) | [3D 항성계에서 시험 비행하기](docs/guide/prototype.md#시험-비행) |
|:---:|:---:|
| ![Studio에서 배치한 행성, 위성, 2D 함선을 Godot에서 실행한 화면](docs/images/studio_game.png) | ![Godot에서 가까이 본 가스 행성의 고리와 소행성](docs/images/planet_rings.png) |

행성 하나로 시작하려면 **천체 → 실시간 배경 → 실시간 배경 만들기**를 누르세요. **게임에 적용…**에서 [새 예제를 만들거나 기존 게임에 연결](docs/12_studio_screen_guide.md#게임에-적용)할 수 있어요.

[명령어와 출력 파일](docs/guide/cli.md) · [3D 함선 가져오기](docs/guide/godot.md) · [디자인 시스템](design_system/README.md)

[버그 신고](https://github.com/silbaram/shipkit/issues/new?template=bug_report.yml) · [기능 제안](https://github.com/silbaram/shipkit/issues/new?template=feature_request.yml)

[SpaceshipGenerator를 바탕으로 만든 키트](docs/01_overview.md#원본-생성기와-무엇이-다른가) · [코드 MIT](LICENSE) · [생성 함선 CC BY 3.0과 게임 배포 안내](docs/13_licenses.md)
