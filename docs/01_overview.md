# 01 개요

**한국어** · [English](01_overview.en.md)

## 무엇을 하는 프로젝트인가

Shipkit은 함종·세력·씨앗으로 게임용 우주선을 만들고, 같은 3D 모델에서 2D 게임용 그림도 만들 수 있는 제작 도구예요. [Studio](11_studio_and_pixels.md)에서 한 척씩 비교하거나 [명령행](guide/cli.md#명령)에서 여러 함종을 한 번에 만들어요. 행성과 항성계도 2D 게임용과 3D 비행용으로 나눠 만들 수 있어요.

3D 함선 묶음에는 다음 정보가 들어 있어요.

- 거리에 따라 바꿔 그리는 LOD 단계 3개(`MSFT_lod`)와, 아주 멀리서 쓰는 가벼운 "먼 배 메시"
- 충돌 모양(볼록 껍질)
- 엔진, 무기, 불빛 자리(소켓). 무기 소켓에는 무기 종류와 쏠 수 있는 각도가 함께 적혀 있어요.
- 좌우로 돌고 위아래로 드는 포탑 노드
- 칠(꼭짓점 색), 함께 쓰는 텍스처, 빛나는 창문과 항해등, 선체 번호와 문장(마킹)

바탕은 Blender 애드온 [SpaceshipGenerator](https://github.com/a1studmuffin/SpaceshipGenerator)예요. 원본은 Blender 2.77a에서 시험한 스크립트이고 개발이 멈춰 있었어요. 이 키트는 그것을 Blender 5.3에서 돌도록 고쳤어요(`shipkit/spaceship_generator.py`). 그 위에 함종 레시피, 씨앗 고정, 게임용 출력을 더했어요.

## 구성 요소

| 구성 요소 | 어디 | 하는 일 |
|---|---|---|
| **키트** (파이썬) | `shipkit.py`, `shipkit/` | 부품과 레시피로 배를 모델링해 GLB와 설명 파일을 만들어요. Blender를 파이썬 모듈(`bpy`)로 써요. |
| **Studio** | [studio_ui.py](../shipkit/studio_ui.py), [studio_views/](../shipkit/studio_views/) | 3D 후보 비교, 2D 변환, 천체·항성계 편집, 최근 작업과 게임용 내보내기를 한 창에서 관리해요. |
| **픽셀 제작** | [pixels/](../shipkit/pixels/), [pixelplanets/](../pixelplanets/) | 12종 천체, 2D 항성계, GLB의 상면·사선 시트와 연속 회전용 슬라이스를 만들어요. |
| **Godot 애드온** | `godot/addons/shipkit/` | Godot이 GLB를 가져올 때 키트의 LOD, 앞 방향, 충돌, 먼 배 메시, 마킹 재질을 제대로 살려요. |
| **Godot 예제** | `godot/examples/` | 포탑 조준(`turret_aim.gd`)과 항해등 깜빡임(`ship_lights.gd`) 스크립트. 게임에 가져다 쓰는 출발점이에요. |
| **Godot 프로젝트** | `godot/benchmark/`, `godot/prototype/` | 기기에서 프레임을 재는 벤치마크와 함대전 게임 시제품. 명령이 배와 애드온을 모아 실행할 수 있는 프로젝트로 만들어요. |
| **3D 우주 배경** | [backdrop/](../backdrop/README.md) | 하늘과 천체의 표면 지도를 만들고, 게임에서 천체의 3D 위치와 시선에 맞춰 자전·공전·식·대기·고리를 그려요. |

게임은 GLB의 소켓과 `extras`, `fleet.json`을 읽어 조준·발사·이동을 처리해요. 2D 게임에는 시트나 슬라이스와 투영된 소켓을 넘겨요. [2D 항성계](../pixelplanets/README.md#2d-항성계-편집)와 [3D 배경](08_godot_projects.md#3d-항성계의-거리와-시차)은 좌표계와 파일 형식이 달라요.

## 배가 만들어지는 흐름

```
부품 (shipkit/parts/*.json)          선체, 뱃머리, 포탑, 함교, 엔진 통, 장갑, 화물 ... 조각 하나하나
   ↓ 레시피가 부품을 고름
함종 레시피 (shipkit/roles/*.json)   "이 함종은 이렇게 만든다"는 규칙
   ↓ 씨앗(함종 이름과 번호)에 따라 고름          → 설계도(spec)
   ↓ 파이썬 코드가 Blender로 모델링, 마감, 내보내기
완성된 배 (out/game/cruiser_01.glb ...) + 설계도(cruiser_01.spec.json) + 묶음 설명(fleet.json)
```

- **부품**은 값만 적힌 JSON이에요. 예를 들어 `laser_turret.json`은 `{"kind": "turret", "weapon": "laser", "count": 2, "size": 1.2}`예요. 모양을 실제로 만드는 건 `shipkit/geometry/`와 `shipkit/weapons.py`의 코드예요.
- **함종 레시피**는 크기, 선체와 뱃머리 후보, 자리마다 달 부품 후보와 확률, 색, 마킹 규칙을 정해요.
- **씨앗**은 기본형에서 0부터 시작해요. `cruiser_01`의 입력은 0, `cruiser_02`는 1이에요. 균형 검사에서 재시도하면 최종 씨앗에 `r1` 같은 접미사가 붙어요. `--variant all`은 한 씨앗의 여러 형식에 연속 번호를 붙여요. 재현할 때는 함종·세력·형식·부품·출력 옵션과 코드 및 도구 버전을 함께 맞추세요.
- **설계도(spec)**는 레시피에서 고른 결과예요. 이 배는 어떤 선체에 어떤 뱃머리, 어느 마디에 어떤 부품을 달았는지가 들어 있어요. 배마다 `<배>.spec.json`으로 저장돼요.

자세한 과정은 [02 빌드 과정](02_build_pipeline.md)에 있어요.

## 원본 생성기와 무엇이 다른가

| | 원본 SpaceshipGenerator | shipkit |
|---|---|---|
| 배 고르기 | 매번 무작위 | 함종과 세력을 고르고 씨앗으로 변형을 재현 |
| 모양 | 상자 선체 + 무작위 장식 | 모따기한 선체, 선체 계열 수십 가지, 포탑·함교·엔진 통·화물·드릴 같은 부품 |
| 출력 | Blender 장면 | 게임용 GLB와 메타데이터, 선택한 GLB에서 만드는 2D 시트·슬라이스 |
| 검사 | 없음 | 레시피·균형·사격 범위 검사, 다시 읽기 검사, 같은 씨앗 = 같은 파일 |
| 게임 엔진 | 없음 | Godot 애드온과 예제, 벤치마크, 게임 시제품 |

## 폴더 지도

```
shipkit.py                  studio, build, check, verify, quality, bench, proto, pixel 진입점
shipkit/
  commands/                 명령 해석과 실행, 프로필별 프로세스 분리, Studio 시작
  godot_pack/               프로젝트 원본, 함선 묶음, 우주 배경 설치
  spaceship_generator.py    원본 생성기 (Blender 5.3용으로 고친 판): 면 늘이기, 격자·안테나 장식 등 기본 연산
  catalog.py                Blender 없이 레시피와 함종·세력·형식을 읽고 입력 씨앗과 파일 번호 결정
  studio.py                 한 척의 선택값, 최근 결과, 생성·렌더 프로세스와 결과 확인
  studio_files.py           설정 파일과 설계도 읽기, 설정 저장, 선택한 배 한 척 내보내기
  studio_compare.py         무장 집계, 장착 위치별 차이, 비교 화면 축척
  studio_ui.py              Studio 입력과 작업 상태 관리
  studio_gallery.py         씨앗 후보 네 척 비교
  studio_views/             함선·천체 편집, 미리보기, 비교, 최근 결과와 내보내기 화면
  studio_jobs.py            백그라운드 작업, 상태와 취소
  studio_results.py         최근 결과 기록과 유효성 확인
  studio_delivery.py        2D 결과의 게임용 내보내기
  pixels/                   천체·항성계 사양, GLB 시트 변환, 슬라이스 생성과 묶음 출력
  roles.py                  레시피 → 설계도(spec): 씨앗으로 선체, 뱃머리, 부품, 색, 모습, 마킹 고르기
  shipspec.py               설계도에서 메시를 조립하는 순서
  geometry/                 설계도 해석, 난수, 메시 연산, 부품별 형상
  validation/               조립과 품질 검사에서 공유하는 디자인 규칙
  weapons.py                무기 모양(포, 레이저, 미사일, 어뢰, 레일건)과 포탑 LOD
  arcs.py                   사격 범위: 선체에 막히지 않고 쏠 수 있는 각도를 광선으로 재기
  balance.py                균형 검사: 부품이 너무 크거나 무기가 막히거나 삼각형 예산을 넘는 배를 다른 변형 씨앗으로 다시 뽑기
  paint.py                  트림 포함 기본 재질 8종, 꼭짓점 칠, 주변광 차폐(AO), 마킹 색
  closeup.py                ultra 판의 근접 단계 둘을 만들어 hi 배 앞에 붙이기 (형상은 geometry/ultra.py)
  export.py                 마감과 내보내기: 모서리 다듬기, 포탑 분리, UV, 소켓, LOD, 먼 배 메시, 충돌, GLB
  glb.py                    GLB 다시 쓰기: MSFT_lod, 장면 밖 노드, 색 압축, 텍스처 꺼내기
  checks.py                 check(레시피 검사)와 verify(다시 읽기 검사)
  profiles.py               판 설정(game, hi, 시험 중인 ultra)과 기본 함종 목록
  uvbox.py, rend.py         상자 UV, 미리보기 그림
  parts/                    부품 JSON
  roles/                    함종 레시피 JSON
  textures/                 함께 쓰는 텍스처와 그것을 만드는 스크립트(make_textures.py, make_decals.py)
godot/
  addons/shipkit/           Godot 애드온
  examples/                 포탑 조준, 불빛 예제
  benchmark/                벤치마크 프로젝트 원본 (+ backdrop/ 기본 우주 배경)
  prototype/                게임 시제품 원본
    battle/                 함대 구성과 배치
    flight/                 비행 효과와 사운드
    ui/                     메뉴, 계기판, 결과 화면과 공통 문구
backdrop/                   3D 하늘, 천체 배치·표면·셰이더, 시험 스크립트
pixelplanets/               2D 천체 셰이더와 편집기, 함선 표시 스크립트와 전투 예제
design_system/              세력별 조형·도색·무장 기준과 토큰
tests/                      Python 단위 검사와 실제 Godot 프로젝트 검사
docs/                       이 개발 문서
```

명령이 만드는 결과물 폴더는 저장소에 올리지 않아요(`.gitignore`).

| 폴더 | 만드는 명령 | 내용 |
|---|---|---|
| `out/game`, `out/hi` | `build` | 배 GLB, `spec.json`, `fleet.json`, `textures/` |
| `out/studio/seed-*/` | Studio 또는 `build --seed N` | 선택한 번호의 작업 폴더. 같은 씨앗을 다시 쓰면 새 폴더를 만들어요. |
| `out/pixel/` | 픽셀 제작 | 시트와 장면의 예시 출력 위치, 자유 회전용 단면 캐시와 작업 로그 |
| `bench/` | `bench` | 벤치마크 Godot 프로젝트 (배 포함) |
| `proto/` | `proto` | 게임 시제품 Godot 프로젝트 (배 포함) |

## 필요한 도구

- 3D 생성과 GLB 재검사에는 Python 3.13과 `bpy` 5.3.1을 사용했어요. 기존 묶음을 `bench --pack`이나 `proto --pack`으로 설치할 때는 Blender를 불러오지 않아요.
- Godot 애드온과 예제는 4.6.3에서 초기 검증했고, 최근 3D 배경과 2D 변환은 PC의 4.7.2에서 확인했어요. 게임에서 LOD와 먼 배 메시를 연결하는 코드는 [애드온 안내](07_godot.md)를 참고하세요.
- Studio에는 Tk, 함선 시트에는 NumPy와 Pillow, 새 슬라이스 생성에는 Node.js 20 이상과 ply2d 0.1.1이 필요해요. [기능별 준비와 설치](10_dev_guide.md#환경)를 먼저 확인하세요.

## 판(profile) 두 가지

배는 같고 마감만 달라요. 설정은 `shipkit/profiles.py` 한 곳에 있어요.

| 판 | 모서리 다듬기 | 텍스처 | 쓰임 |
|---|---|---|---|
| `game` | 선체의 큰 모서리만 곧게 한 번 | 1024 px | 게임 안 |
| `hi` | 30도보다 날카로운 모든 모서리를 두 단으로 둥글게 | 2048 px | 가까이 찍는 그림 |

두 판 모두 LOD 비율은 `[.5, .25, .12]`예요(LOD0 삼각형의 50%, 25%, 12%). 먼 배 메시는 배가 화면에서 48 px이 되는 거리부터 써요.

### 시험 중인 `ultra`

PC에서 몇 척만 아주 가까이 볼 때 쓰는 판이에요. 아직 시험 단계라 `--profile both`에는 들어가지 않고 직접 골라야 해요.

```
python shipkit.py build --profile ultra --only fighter_01,battleship_01 --roles fighter,battleship --out out
```

- **배는 같아요.** 같은 씨앗이면 선체, 부품, 소켓, 포탑, 충돌 메시, 먼 배로 바뀌는 거리가 `hi`와 같아요. `hi` 배 앞에 근접용 단계 둘을 더 붙이는 방식이에요.
- **모든 함종에 더해지는 것:** 오목한 곳의 기계 장치, 포탑 장갑, 서너 배 둥근 노즐·포신·등, 전투기의 유리 덮개와 조종석, 4096 px 텍스처.
- **함종에 따라 달라지는 것:** 이름은 하나지만 함종을 보고 알아서 나뉘어요. 따로 고를 필요가 없어요.

| 함종 | 선체 | LOD0 삼각형(포탑 포함) | GLB |
|---|---|---|---|
| 전투기, 코르벳, 호위함, 구축함, 운송선, 순양함, 채굴선 | 매끈한 선체에 해치, 환기구, 정비 상자, 자세 제어 분사구 몇 개 | 2.2만~7.8만 | 2.6~10.3 MB |
| 항모, 화물선, 전함 | 틈이 실제로 벌어진 장갑판이 선체 전체를 덮음 | 5.8만~24.5만 | 6.7~24.9 MB |

- **잰 방법:** 열 함종을 세력마다 한 척씩, 모두 30척을 만들어 쟀어요. 텍스처는 GLB 밖에 있어 빠진 값이에요. 네 묶음을 함께 돌릴 때 한 척에 10~75초가 걸렸어요. 실제 그래픽 카드에서의 프레임 속도는 아직 재지 않았어요.
- **첫 실행:** 4096 px 텍스처를 한 번 그려 `shipkit/textures/4096/`에 둬요(약 80초). 텍스처 생성기(`make_textures.py`)가 바뀌면 알아서 다시 그려요. 이 폴더는 저장소에 넣지 않아요.
- **Studio:** `ultra` 배의 설계도(`.spec.json`)는 고품질(`hi`)로 열려요. `ultra`로 다시 만들 때는 위 명령을 써요.
