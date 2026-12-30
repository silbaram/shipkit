# 06 출력 형식

**한국어** · [English](06_output_format.en.md)

3D 함선은 `fleet.json`, 2D 함선은 `ships.json`을 기준으로 묶어요. [Studio와 픽셀 제작](11_studio_and_pixels.md)에서 같은 GLB로 두 형식을 만드는 과정을 확인할 수 있어요.

배포할 때 `CREDITS.txt`를 함께 제공하세요. 2D 함선의 `ship_origin`은 원본의 생성기 표시를 기록합니다. 자세한 내용은 [게임 배포와 라이선스](13_licenses.md)를 참고하세요.

Studio에서 한 척의 시트나 슬라이스를 게임용 묶음으로 내보내면 해당 함선만 담은 `ships.json`이 포함돼요. 묶음을 옮긴 뒤 이 파일을 열면 원본 GLB 없이도 결과를 다시 볼 수 있어요. 새로 변환할 때는 GLB가 필요해요.

키트가 게임에 넘기는 것의 규약이에요. 게임 코드는 이 이름과 값에 기대요. 바꿀 때는 Godot 애드온, 예제, 시제품, `verify`도 함께 바꿔야 해요.

## 천체와 항성계의 출력

| 제작 명령 | 보관할 파일과 좌표 |
|---|---|
| `pixel render` | 크기별 PNG와 프레임·재생 정보를 담은 JSON을 함께 보관해요. |
| `pixel bundle` | 시트와 장면, 재생 스크립트를 함께 옮겨요. 편집용 원본 사양은 `source.spec.json`으로 보관해요. |
| `pixel backdrop` | 실시간 2D 장면과 `planet_live.gd`, `Planets/`가 한 묶음이에요. |
| `pixel system` | [2D 편집 파일](../shipkit/pixels/orbits.py)의 `system.json`은 `centre`와 `bodies`를 담아요. 부모는 `around`, 궤도 반경은 `orbit`(px), 주기는 `period`(초), 시작 각도는 `phase`(도)예요. 각 천체 폴더와 `system.tscn`도 함께 유지하세요. |
| `proto`, `bench` | [3D 배경 파일](../backdrop/systems.py)인 `backdrop/system.json`은 형식 3으로 `star`와 `planets`를 담아요. 거리와 반지름은 m, 공전 주기는 초예요. |

이름이 같은 두 `system.json`은 서로 호환되지 않아요. 3D 명령의 `--backdrop`에는 [3D 배경 묶음](08_godot_projects.md#프로젝트를-만드는-방식)이 필요해요.

## 2D 함선 시트

[함선 시트](../pixelplanets/tools/ships/README.md)는 한 척마다 색상·노멀·발광 PNG, JSON, Godot 장면을 만듭니다. 스크립트와 셰이더, 라이선스, `ships.json`도 함께 옮기세요. Godot 내보내기의 리소스 외 파일 필터에는 `*.json`을 포함하세요.

| CLI 프리셋 | 고도 | 방위각 | 세로 축소율 | 기본 방향 수 |
| --- | ---: | ---: | ---: | ---: |
| `top` | 90° | 0° | 1 | 16 |
| `oblique` | 42.844° | 0° | 0.68 | 32 |
| `isometric` | 35.264° | 45° | 1/√3 | 32 |
| `dimetric` | 30° | 45° | 0.5 | 32 |

`projection`이 없으면 상면으로 읽습니다. 두 타일 프리셋은 함선별 JSON과 목록에 `elevation_deg`, `azimuth_deg`를 기록합니다. 고도는 XZ 평면에서 위쪽으로, 카메라 방위각은 +Z에서 +X 쪽으로 잽니다. 첫 칸의 기수는 +X를 향합니다. 타일 격자에서 +X는 오른쪽 아래, +Z는 왼쪽 아래로 보입니다. 마름모의 가로와 세로 비율은 아이소메트릭이 √3:1, 픽셀 아이소메트릭이 2:1입니다.

- 칸 `i`에서는 함선을 +X에서 +Z 쪽으로 `i × 360° / directions`만큼 돌립니다. 상면을 제외한 시트는 GLB 좌표에서 `center_m`을 뺀 뒤 XZ 좌표를 이 각도와 카메라 방위각의 합만큼 회전합니다. `(X, squash × Z − √(1 − squash²) × Y)`를 `metres_per_pixel`로 나누면 칸 중심 기준 화면 픽셀 좌표입니다.
- `sockets_px`는 첫 칸의 값입니다. 사선과 두 타일 시트는 `sockets_by_frame_px[i][이름]`을 사용합니다. 두 칸의 정확한 중간에서는 시계 방향 다음 칸을 고릅니다. 기존 상면은 첫 칸의 소켓을 회전합니다.
- `heading`은 월드 기준 라디안입니다. 이동은 `project_vector()`, 화면 목표 조준은 `aim_at()`, 현재 칸의 발사 방향은 `fire_vector()`, 발사점은 `socket_position()`을 사용하세요. 타일 시트의 `ship_iso.gd`와 `ship_sprite.gd`는 함께 옮기세요.

## 2D 함선 슬라이스

[`pixel stack-pack`](../pixelplanets/tools/ships/README.md#게임용-슬라이스)은 한 척마다 `이름.tscn`, `이름_slices.png`, `이름_surface.png`를 만듭니다. 공용 파일은 `stack_sprite.gd`, `stack_lit.gdshader`, `ships.json`, `ply2d-LICENSE.txt`입니다. 라이선스를 함께 배포하세요.

- 장면 루트는 `Node2D`를 상속한 `CanvasGroup`입니다. `stack_data`에 복셀 크기와 배치, 층별 경계, 축척, 원본 중심, 소켓 좌표, 품질(`quality`), 세력(`faction`), 원본 식별값(`source_id`)이 들어 있습니다. 사선 시트와 같은 투영식에 현재 `heading`을 그대로 사용합니다. `socket_position()`, `aim_at()`, `fire_vector()`, `project_vector()`는 사선 시트와 같은 방식으로 호출합니다.
- 새 GLB는 선체 노드의 `extras.shipkit_faction`에 세력을 기록합니다. 기존 Shipkit 함선은 옆에 있는 `.spec.json`의 `look`을 사용합니다. 정보가 없는 외부 모델에는 중립 재질을 적용합니다. 새 시트의 `source_id`는 GLB의 JSON, 바이너리와 외부 텍스처의 내용으로 계산합니다.
- 피격 색과 페이드에는 `self_modulate`를 사용합니다. 같은 아틀라스에서 배치, 표시 영역, 중심, 소켓과 축척이 같은 함선끼리 메시를 공유합니다. 각도와 색은 독립적입니다. 장면마다 `stack_data`를 다르게 쓸 때는 트리에 추가하기 전에 해당 인스턴스의 `stack_data`를 `duplicate(true)`로 복사해 수정하세요. 26단계 묶음은 기존 파일끼리 계속 사용할 수 있습니다. 새 버전으로 바꿀 때는 장면, 스크립트, 셰이더를 함께 새로 내보내세요.
- 두 PNG는 아래층부터 가로로 채웁니다. `slices`에는 색과 불투명도, `surface`의 RGB에는 표면 방향이 들어 있습니다. 표면의 알파 값은 빈칸 0, 재질 32·64·96·128, 발광 255입니다. 손실 압축을 피하세요.
- `stack_data.regions`는 각 층에서 그릴 사각형 목록입니다. 각 사각형은 해당 층의 픽셀 좌표 `[왼쪽, 위, 오른쪽, 아래]`로 오른쪽과 아래 경계는 제외합니다. 고정된 `squash`와 모든 수평 회전 각도를 기준으로 계산합니다. 빈 목록인 층은 건너뜁니다. 이전 장면에 `regions`가 없으면 층별 `bounds`를 그대로 그립니다. 카메라 기울기를 직접 바꿀 때는 표시 범위를 다시 계산하거나 `regions`를 제거하세요.
- 기본 장면의 셰이더 `resolve_scale`은 1입니다. [전투 예제](../pixelplanets/examples/battle/battle.gd)와 [자유 회전 미리보기](../pixelplanets/tools/ships/stack_view.gd)는 함선만 가로·세로 2배로 렌더링해 축소할 때 이 값을 2로 설정합니다. 작은 노즐의 밝은 중심이 최종 화면 한 픽셀에 모이도록 하며 실제 소켓 좌표는 바꾸지 않습니다.
- 전투 예제는 `ships.json`에서 `projection: "stack"`, `metres_per_pixel`, 장면 목록을 읽습니다. 새 슬라이스와 원본을 확인할 수 있는 시트는 `ships[]`의 각 항목에도 `source_id`를 기록합니다. **Tab** 비교에는 축척, 장면 이름, 식별값이 일치하는 함선만 사용합니다. 양쪽에 식별값이 모두 없는 이전 묶음은 축척과 장면 이름으로만 대조합니다.
- 시트 PNG가 입력 GLB 중 하나의 외부 텍스처를 덮어쓸 경우 변환을 중단합니다. 출력 폴더를 바꿔 다시 실행하세요.
- Godot 배포 시 예제의 포함 필터에 `*.json`을 지정하세요. 단독 장면은 제작용 캐시(`stack.json`, `slices.png`, `surface.png`)나 GLB 없이 동작합니다.

## 묶음 폴더

```
out/game/
  fighter_01.glb             배 (메시, LOD, 먼 배, 충돌, 소켓, 포탑)
  fighter_01.spec.json       그 배의 설계도
  ...
  fleet.json                 묶음 설명: 배마다 한 항목
  textures/                  묶음의 GLB가 참조하는 공유 텍스처. 구성에 따라 개수가 달라져요.
    hull_base_f6d238.jpg     이름_내용해시6자리
    decals_774676.png        마킹 아틀라스 (투명도 때문에 PNG)
    ...
  preview_fighter_01_persp.png   --preview를 줬을 때만
```

GLB는 텍스처를 `textures/...` 상대 경로로 가리켜요. 그래서 GLB를 옮길 때는 `textures/`를 같은 자리 관계로 함께 옮겨요. 파일 이름 끝이 내용의 해시라서 같은 텍스처는 몇 척이 쓰든 파일 하나예요. `--embed-textures`로 뽑으면 GLB가 텍스처를 품고(`fleet.json`의 `textures_embedded: true`), `textures/`는 쓰지 않아요.

`--seed N`을 쓰고 `--out`을 생략하면 `out/studio/seed-<N>/` 아래에 선택한 프로필 폴더가 생겨요. `--profile both`는 `game/`과 `hi/`를 모두 만들어요. 반복할 때 붙는 폴더 번호는 씨앗과 무관해요.

[생성 화면](guide/README.md#생성-화면에서-한-척-만들기)에서는 선택한 한 가지 프로필만 만들어요. 작업 폴더 바로 아래의 `build.log`는 해당 작업의 진단 기록이고 프로필 폴더 밖에 둬요. `--preview`는 기존 300×300 PNG, `--preview studio`는 같은 사선 시점의 투명 배경 480×480 PNG를 저장해요. 둘 다 `preview_<배 이름>_persp.png`를 사용해요. GLB와 목록의 형식은 같아요.

추가로 요청한 각도는 같은 프로필 폴더의 `preview_<배 이름>_top.png`(상면), `_side.png`(측면), `_bottom.png`(복부)에 저장해요. 각 파일은 480×480 투명 PNG입니다. 렌더링 기록은 작업 폴더의 `render.log`에 남아요. 생성 화면에서 최근 결과를 다시 찾으려면 `seed-번호` 작업 폴더와 `build.log`를 함께 보관하세요.

## 좌표와 단위

| | Blender (키트 안) | glTF 파일 | Godot (애드온 기본) |
|---|---|---|---|
| 단위 | 미터 | 미터 | 미터 |
| 앞 | +X | +X | **-Z** |
| 위 | +Z | +Y | +Y |
| 왼쪽 | +Y | -Z | -X |

애드온 없이 가져오면 Godot에서도 앞이 +X예요. 애드온의 가져오기 옵션 `shipkit/forward`로 `-Z`(기본), `+Z`, `+X`(돌리지 않음)를 골라요.

원점은 겉면의 넓이 가중 중심이에요. 좌우 대칭인 배는 원점이 정확히 y = 0(가운데 선)에 있어요. 커세어(`look: "outlaw"`) 배 가운데 붐이나 기관실을 단 배는 좌우가 달라서, 원점이 가운데 선에서 조금 벗어나고 붐 무기는 우현(Blender −Y)에 하나씩만 있어요(거울 짝 없음).

## GLB 노드 구조

```
cruiser_01                       배 본체 (메시, extras: shipkit, lod_error_m, far_node, far_m)
├ cruiser_01-convcolonly         충돌 볼록 껍질 (Godot이 충돌 모양으로 가져옴)
├ socket_engine_0 … N            엔진 소켓 (노즐마다)
├ socket_light_0 … N             불빛 소켓 (extras: light, color, size_m, blink)
├ socket_missile_0 …             고정 무기 소켓 (extras: weapon, mount, up, free_deg, arc)
└ turret_cannon_0                포탑 머리: 좌우로 돎 (extras: socket, weapon, up)
  └ turret_cannon_0_gun          포신: 위아래로 듦 (extras: lod_error_m …)
    └ socket_cannon_0            포탑 무기 소켓

장면 밖 (MSFT_lod로만 가리킴)
  cruiser_01_LOD1 … LOD3         선체 LOD 단계
  turret_cannon_0_gun_LOD1 …     포탑 조각 LOD 단계
  cruiser_01_FAR                 먼 배 메시 (본체와 같은 변환)
  cruiser_01_FAR_LOD1 …          먼 배 LOD 단계
```

LOD 노드와 먼 배 노드는 장면 밖에 있어서, 이 확장을 모르는 도구는 본체만 보여 줘요. 장면 밖 노드는 본체와 같은 변환을 가져요.

## 노드 extras

### 배 본체

| 키 | 값 | 뜻 |
|---|---|---|
| `shipkit` | `1` | 키트가 만든 배 (형식 1: 미터, 앞 +X). Godot 애드온은 이 표시가 있는 파일만 돌리고 손봐요 |
| `lod_error_m` | `[0.0267, 0.0596, 0.2278]` | LOD1~3이 원래 모양에서 가장 멀리 벗어난 거리, 미터. 단계마다 커져요. `ultra`는 앞에 근접 단계 둘이 더 있어 LOD1~5예요. 이때 노즐 안쪽과 조종석 안쪽 부품은 오차에서 빼요 |
| `MSFT_screencoverage` | `[0.0624, 0.0125, 0.0009, 0.0]` | 다른 엔진용 힌트: 1080p에서 그 단계의 오차가 1픽셀이 되는 화면 비율. 마지막 0 = 사라지지 않음 |
| `far_node` | `"fighter_01_FAR"` | 먼 배 메시 노드 이름 |
| `far_m` | `123.81` | 먼 배로 바뀌는 거리, 미터 |

확장: `MSFT_lod: {"ids": [LOD 노드 번호…]}`.

### 무기 소켓 `socket_<무기>_N`

무기 종류마다 0부터 번호를 매겨요(`socket_cannon_0`, `socket_cannon_1`, `socket_laser_0` …).

| 키 | 값 | 뜻 |
|---|---|---|
| `weapon` | `cannon`, `laser`, `missile`, `railgun`, `rail_cannon`, `rotary`, `rocket`, `prism_beam` | 무기 종류. 도는 포탑이 될 수 있는 것은 `cannon`, `laser`, `rail_cannon`, `rotary`. 나머지는 늘 고정(정면만) |
| `mount` | `turret`, `fixed` | 도는 포탑인지, 정면만 쏘는지. 종류만 보지 말고 이 값을 봐요: 전투기의 기관포와 레이저, 커세어 전투기 붐 앞면의 개틀링(`rotary`)과 로켓 포드(`rocket`)는 `fixed`예요 |
| `up` | `1`, `-1` | 배 위에 달렸는지, 배 밑에 달렸는지 |
| `launcher` | `vls`, `torpedo` | 선택 항목. 두 종류 모두 `socket_missile_N`과 `weapon=missile`을 써요. 없으면 기존 방식대로 처리해요. |
| `launch_lift_m` | `0.78331` | VLS만 있어요. 해치에서 배의 위쪽 축을 따라 `up × launch_lift_m` m만큼 이동한 뒤 정면으로 나가요. |
| `free_deg` | `325` | 쏠 수 있는 각도의 합 |
| `arc` | `[20.0, 340.0]` | 쏠 수 있는 범위 `[시작, 끝, 시작, 끝, …]`(펼친 목록), 도. 0 = 정면, +90 = 왼쪽, 180 = 뒤. 뒤로 감기는 범위는 180을 넘겨 적어요(`[20, 340]`) |
| `traverse` | `[-120.0, 120.0]` | 회전 한계가 있는 포탑에만 붙는 `[최소, 최대]` 각도예요. 선체 정면 0°를 포함하고 180°를 넘어갈 수 있어요. 옛 묶음과 제한이 없는 포탑에는 이 값이 없어요. |

소켓의 앞이 쏘는 방향이에요. Blender·glTF에서는 소켓의 +X, Godot(애드온 기본)에서는 `-basis.z`예요. 포탑의 `arc`와 `traverse`는 회전축에서 본 선체 기준 각도예요. 예를 들어 한계가 ±120°일 때 +110°에서 −110°로 조준을 바꾸려면 정면을 지나가요. 복부 포탑의 로컬 회전 한계는 부호를 바꾸고 양 끝을 맞바꿔요.

### 포탑 머리 `turret_<무기>_N`

| 키 | 뜻 |
|---|---|
| `socket` | 이 포탑의 소켓 이름 |
| `weapon` | 무기 종류 |
| `up` | 1 배 위, -1 배 밑 (배 밑 포탑은 앞을 축으로 180도 뒤집혀 달려요) |

머리는 자기 위 축으로 돌고(Blender +Z, glTF +Y, Godot `rotation.y`), 포신 `_gun`은 자기 옆 축으로 들어요(Blender Y, glTF X, Godot `rotation.x`). 머리와 포신에 LOD가 있으면 그 노드에 `lod_error_m`, `MSFT_screencoverage`, `MSFT_lod`가 붙어요.

### 불빛 소켓 `socket_light_N`

| 키 | 값 | 뜻 |
|---|---|---|
| `light` | `nav`, `stern`, `beacon`, `strobe` | 등 종류 |
| `color` | `[1.0, 0.08, 0.05]` | 색 (sRGB) |
| `size_m` | `0.08` | 렌즈 크기, 미터 |
| `blink` | `[1.5, 0.05, 1.49]` | 깜빡이는 등만: `[주기, 켜진 시간, 시작 시각]` 초 |

소켓의 앞이 등이 비추는 쪽이에요.

### 엔진 소켓 `socket_engine_N`

extras는 없어요. 소켓의 앞(Blender +X → 배의 뒤쪽)이 불꽃이 뿜어지는 방향이에요. 노즐마다 하나예요.

### 먼 배 노드 `<배>_FAR`

먼 배에 LOD 단계가 있으면 `lod_error_m`, `MSFT_screencoverage`, `MSFT_lod`가 붙어요.

## 재질

| 재질 | glTF | 비고 |
|---|---|---|
| `hull`, `hull_dark` | 불투명 | 판 무늬·거칠기·법선 텍스처(커세어는 낡은 판 무늬 `hull_base_worn`, `hull_lights`는 `hull_lights_base_worn`). `hull`의 금속성·거칠기 배수는 세력마다 달라요(`paint.FINISH`: 이지스 무광 티타늄 0.2 / 1, 커세어 단조 흑연 0.32 / 1, 소버린 새틴 세라믹 0.08 / 0.48) |
| `hull_lights`, `exhaust_burn`, `glow_disc` | 불투명, 발광 | `KHR_materials_emissive_strength`. `hull_lights`는 `hull`과 같은 마감 |
| `canopy` | 불투명 (`ultra`의 전투기는 `alphaMode: BLEND`) | 조종석이 있는 배만. 유리 빛깔은 세력마다(이지스 푸른빛, 커세어 거의 검은 바이저, 소버린 호박빛) |
| `lights` | `alphaMode: BLEND`, 발광 | 등 렌즈와 마킹 (`decals.png`). 커세어 전투기 코 밑 붉은 조준경 렌즈도 이 재질이지만 등이 아니라서 `socket_light_N`은 없어요 |
| `trim` | 불투명, 금속성 0.78~0.85 | 금속 테: 소버린 금테(격납고 칸 테, 광학 채굴기 렌즈 테 포함), 커세어 구리 방열판과 저온 구, `halo` 노즐 테 (판 무늬 텍스처) |

배마다 쓰는 재질만 들어가요(창문 없는 전투기에는 `hull_lights`가 없고, `trim`은 그 부품이 있는 배만).

모든 메시에 꼭짓점 색 `COLOR_0`(RGBA, 정규화된 바이트)이 있고, 바탕색에 곱해져요. 배의 색은 이 값에만 들어가서 재질과 텍스처는 모든 배가 같아요. 탄젠트는 넣지 않아요(엔진이 가져올 때 만들어요).

## `fleet.json`

묶음의 배마다 한 항목인 목록이에요. 함종 순서, 그다음 파일 이름 순서로 정렬돼요.

| 키 | 예 | 뜻 |
|---|---|---|
| `file` | `"cruiser_01.glb"` | GLB 파일 이름 |
| `role` | `"cruiser"` | 함종 |
| `seed` | `"cruiser-0r1"` | 최종 생성 씨앗. 함종 뒤에 입력 씨앗을 붙이고 재시도하면 `r1`, `r2` 등이 붙어요. 다시 만들 때는 `--seed 0`처럼 입력한 정수만 사용해요 |
| `family`, `family_seed`, `variant` | `"escort"`, `0`, `"recon"` | 계열 생성 시에만 기록하는 계열 이름, 0부터 시작하는 계열 씨앗, 개별 형식 |
| `manual_part` | `"arm_canted_short"` | 사용자가 선택한 부품 이름. 자동 선택일 때는 생략 |
| `wear` | `true` | 사용감을 켰을 때만 기록 |
| `look` | `"outlaw"` | 세력: `regular` 이지스 네이비(vanguard), `outlaw` 커세어(corsair), `sovereign` 소버린 |
| `faction` | `"corsair"` | 디자인 시스템의 세력 이름(`vanguard`, `corsair`, `sovereign`; 세력 없는 설계도는 `null`). `look`과 같은 뜻이에요 |
| `length_m`, `size_m` | `21.8`, `[21.8, 10.99, 4.59]` | 길이, 크기 `[x, y, z]` (Blender 축, 미터). `length_m`과 `size_m[0]`은 정지 자세의 포신을 포함한 충돌체의 전장이에요. 마킹을 표면에서 띄운 거리는 제외해요. |
| `parts` | `["bridge_ridge", "turret_dual", "turret_dual", "arm_sponson", …]` | 쓴 부품 이름 |
| `paint` | `{"hull": [0.604, 0.247, 0.127], "accent": [0.052, 0.518, 0.78], "zones": []}` | 선체 색, 강조색 (HLS), 강조색을 칠한 곳(세력 배는 빈 목록: 강조는 마킹으로) |
| `tris` | `{"LOD0": 8146, "LOD1": 4086, …, "COL": 396}` | 단계별 삼각형 수 (도는 포탑 제외), 충돌 |
| `lod_error_m` | `[0.0611, 0.1346, 0.4276]` | 단계별 오차 |
| `turrets` | 아래 | 도는 포탑 목록 |
| `weapons` | 아래 | 무기 목록 |
| `weapons_asked` | `4` | 레시피가 바란 무기 수 |
| `lights` | 아래 | 불빛 목록 |
| `markings` | 아래 | 마킹 |
| `sockets` | `{"engine": 6, "weapon": 4, "light": 7}` | 소켓 수 |
| `expected_engines` | `6` | 있어야 할 노즐 수 |
| `far` | 아래 | 먼 배 메시 |
| `textures`, `textures_embedded` | `["textures/hull_base_f6d238.jpg", …]`, `false` | 쓰는 텍스처 파일 |
| `balance` | `{"wild": false, "tries": 2, "bad": [], "blocked": [], "heavy": [], "unlit": []}` | 균형 검사: 별난 배인지, 몇 번 만에 통과했는지, 어긋난 곳, 쏠 수 없는 무기, 삼각형 예산 초과(`"6288 tris > 6000"`), 항해등 없음(`"no nav lamps"`; 둘 다 8번 모두 그럴 때만 남아요) |
| `mb`, `seconds` | `1.4`, `6.2` | GLB 크기(MB), 만드는 데 걸린 시간(초) |

`seconds`만 실행마다 달라요. 나머지는 같은 코드면 늘 같아요.

위 선택 필드는 `<배>.spec.json`에도 들어가요. 기존 GLB 노드와 소켓 규약은 같아요. `--variant all`에서는 [계열별 형식 수](04_roles.md#선택-가능한-계열)에 따라 번호가 달라져요. 호위함·구축함·순양함·전함은 파일 01~06이 씨앗 0, 07~12가 씨앗 1이에요. 전투기·코르벳·항모와 민간선은 01~02가 씨앗 0, 03~04가 씨앗 1이에요. 한 형식만 뽑으면 01·02가 각각 씨앗 0·1이에요. 여러 묶음을 합칠 때는 `role`, `faction`, `family`, `family_seed`, `variant`를 함께 확인하세요. 같은 계열 씨앗의 형식끼리는 함번도 공유해요. `--only`는 현재 설정의 파일 번호로 지정해요. 빈 목록과 범위 밖 번호가 들어간 목록은 두 프로필의 출력을 시작하기 전에 거절합니다. `--wear`는 번호를 바꾸지 않아요.

`--seed N`을 지정해도 파일 번호는 일괄 생성과 같아요. 기본형과 단일 형식은 `N + 1`, `--variant all`은 `N × 함종별 형식 수 + 형식 순번`이에요. 형식 순번은 1부터 시작해요. 입력 씨앗은 파일 번호와 형식으로 구할 수 있어 별도 필드를 추가하지 않아요.

일부 기본 수송선과 대형 화물선은 설계도에만 [`hold_layout`](03_parts_and_recipes.md#기본형의-적재-치수-hold_ranges)을 저장해요. 키는 `부품명@장착위치`이고 값은 그 자리에 적용할 실제 치수예요. 이 필드가 없는 기존 설계도는 부품과 장착 명세에 적힌 치수를 사용해요.

선체 비율을 바꾼 설계도에는 중앙 마디의 `proportions`가 들어가요. 이 값은 조립 전 단위이며 완성 길이는 `fleet.json`의 `length_m`예요. 계열에서 고정한 `chamfer`도 설계도에 기록하거나 선체 부품의 값을 그대로 써요. 센서와 민간 작업 장비에는 별도의 게임 소켓을 추가하지 않았어요.

포구 시야는 해당 프로필의 모따기가 적용된 표면에서 계산해요. 같은 씨앗으로 만든 `game`과 `hi`도 경계 근처에서 `arc`와 `free_deg`가 달라질 수 있어요. 모델과 같은 폴더에 있는 `fleet.json`을 사용하세요. 두 프로필에서 설계, 무기 소켓과 기계적 회전 한계(`traverse`)를 대조하고, 각 모델의 고정포 정면과 포탑 가용각은 [프로필 비교 검사](09_quality.md#두-프로필-비교)로 따로 확인하세요.

### `weapons[]`

```json
{"socket": "socket_cannon_0", "type": "cannon", "mount": "turret", "up": 1, "turret": "turret_cannon_0",
 "arc": [[-165, 165]], "free_deg": 335, "forward_clear": true}
```

`arc`는 GLB extras와 달리 `[[시작, 끝], …]` 쌍의 목록이에요. `traverse`는 소켓과 같은 한 쌍이에요. `forward_clear`는 정면이 열려 있는지예요. 고정 무기에는 `turret`이 없어요.

13-6부터 두 포탑을 동시에 돌릴 때의 간섭도 `traverse`에 반영해요. 기존 파일의 형식은 그대로예요. 이전에 생성한 묶음의 각도는 다시 빌드해야 바뀌어요. [품질 보고서](09_quality.md#생성-품질-보고서)는 묶음 밖에 별도로 저장해요.

`type: "missile"`이면 소켓과 같은 선택 항목 `launcher`, `launch_lift_m`이 있을 수 있어요. `vls`의 `forward_clear`는 수직 이탈과 그 뒤의 전방 경로가 모두 열려 있어야 참이에요. 소켓 자체는 해치에 있어요.

### `turrets[]`

```json
{"node": "turret_cannon_0", "gun": "turret_cannon_0_gun", "socket": "socket_cannon_0", "tris": 152,
 "lod_tris": {"head": [], "gun": [92, 36, 28]}, "lod_error_m": {"head": [], "gun": [0.0285, 0.0663, 0.0664]}}
```

`tris`는 LOD0의 머리와 포신 합이에요. 기관포 머리처럼 상자 하나인 조각은 LOD가 없어요(빈 목록).

### `lights[]`

```json
{"socket": "socket_light_3", "light": "beacon", "color": "red", "size_m": 0.08, "blink": [1.2, 0.12, 0.87]}
```

`color`는 이름(`red`, `green`, `white`, `amber`)이에요. GLB extras에는 RGB 값이 들어가요.

### `markings`

`built`에는 빈 면에 추가로 놓은 두 자리 정비 번호(`svc`)와 함교의 부대 문장(`unit`)도 들어갈 수 있어요. 부대 문장은 그 배의 세력 문장을 작게 반복해요. `num`과 `emb`는 기존의 주 함번과 문장만 셉니다.

```json
{"number": "33", "emblem": "navy.1", "style": "clean", "built": {"num": 1, "emb": 1, "lbl": 1},
 "tris": 16, "offset_m": 0.002, "items": 5, "lods": [[5, 16, 0.0046], [4, 12, 0.0145], [0, 0, 0.0]]}
```

`built`는 붙인 수(`num` 번호, `emb` 문장, `tally` 격추 표시(번호가 윗면에 있을 때 코 옆면에 따로: 커세어 전투기; 옆면 번호의 격추 표시는 `num`에 들어요), `lbl` 라벨, `haz` 경고 줄무늬, 세력 강조 `str` 이지스 줄, `sla` 커세어 사선, `lin` 소버린 금선), `emblem`은 `navy.0`~`7`, `outlaw.0`~`5`, `sovereign.0`~`3` 또는 `null`, `items`는 마킹 묶음 수(번호 한 줄이 하나), `lods`는 LOD 단계마다 `[남은 묶음, 삼각형, 가장 높이 띄운 거리]`예요.

### `far`

```json
{"node": "fighter_01_FAR", "distance_m": 123.81, "px": 48, "tris": 492, "error_m": 0.0596,
 "lod_tris": [247], "lod_error_m": [0.2278]}
```

## Studio 설정 파일

`.shipkit.json`에는 `format`(`shipkit.studio`), `schema`(1), `generator_version`, `bpy_version`과 생성 입력을 저장합니다. `role`, `faction`, `variant`, `seed`(재시도 전 정수), `profile`, `wear`, `embed_textures`, `manual_part`가 입력입니다. 자동 선택 부품과 기본형의 임무형 값은 각각 `null`입니다. 화면과 생성 결과가 일치하면 사용한 부품 이름을 `required_parts`에 포함해 파일 누락을 확인합니다. 저장 경로는 포함하지 않아요.

[설정 열기](../shipkit/studio_files.py)는 지원하지 않는 파일 형식이나 없는 부품을 알리고 중단해요. 생성기 또는 bpy 버전 차이는 적용 전에 안내합니다. 기존 설계도에서는 `miner-1r1`의 입력 씨앗 1처럼 재시도 접미사를 제외하고, 베벨 설정으로 품질을, 옆의 `fleet.json`으로 텍스처 내장 여부를 확인합니다. 확인되지 않은 옵션은 안내 후 게임용·공유 텍스처를 기본값으로 사용해요.

## `<배>.spec.json`

[한 척 변환 예제](11_studio_and_pixels.md#한-척을-만들어-시트와-슬라이스로-변환하기)의 `fighter_02.spec.json`이에요. 필드의 값은 `--roles fighter --seed 1 --profile game`으로 생성한 결과예요. 같은 코드와 부품이 있으면 `shipspec.build(spec)`으로 형상을 다시 조립할 수 있어요.

```json
{
  "seed": "fighter-1",
  "role": "fighter",
  "hull": "hull_corsair_fighter_heavy",
  "nose": "nose_chisel_short",
  "engines": 2,
  "pod_rate": 0,
  "symmetry_y": true,
  "parts": [
    {"use":"canopy_visor_long","at":"F0"},
    {"use":"boom_fighter","at":"F0"},
    {"use":"bay_fighter","at":"base"},
    {"use":"sight_red","at":"F2"}
  ],
  "colors": {
    "hull": [0.604,0.17,0.127],
    "belly": [0.606,0.11,0.136],
    "metal": [0.591,0.3,0.1],
    "copper": [0.083,0.49,0.49],
    "silver": [0.593,0.74,0.136],
    "accent": [0.052,0.518,0.78],
    "glow": [0.042,0.505]
  },
  "size": 7.5,
  "look": "outlaw",
  "marks": {
    "style": "worn",
    "number": "81",
    "emblem": "outlaw.2",
    "side_emblem": false,
    "tally": true,
    "labels": 0.12,
    "hazard": 0.15,
    "accent": "band",
    "number_at": "top",
    "band": {"at":[0.24,0.36],"width":0.08,"tilt":-20}
  },
  "style": {
    "top": [["none",0.75],["grid",0.25]],
    "side": [["none",0.7],["grid",0.3]],
    "bottom": [["none",0.8],["grid",0.2]],
    "front": [["none",1]]
  },
  "windows": false,
  "beacon": "amber",
  "rough": 0.1,
  "machinery": 0.1,
  "shape": {"front":0.935,"rear":1.023,"boom_shift":0.036},
  "bevel_segments": 1,
  "bevel_limit": "VGROUP"
}
```

`colors`는 세력 팔레트예요(`paint.FACTIONS`: `hull` 옆면, `upper` 윗면, `belly` 밑면, `metal` 무기와 장갑 띠, 소버린 `trim` 금, 커세어 `copper`·`silver`). `marks.accent`는 세력 강조 마킹(`stripes`, `slash`, `line`)이에요.

기본형의 `shape`는 [함종과 세력에 따른 조립 치수](03_parts_and_recipes.md)예요. 전투기의 앞뒤 길이와 붐 위치, 채굴선의 드릴 길이, 전함의 엔진 위치 등이 들어가요. 운송선과 화물선의 위치별 적재 치수는 `hold_layout`에 따로 기록해요. `.shipkit.json`은 입력 씨앗과 선택한 부품을 저장해요.

`parts[].at`은 앵커를 푼 마디 이름이에요. 위 예제의 `boom`은 선체의 앵커 설정에 따라 `F0`에 놓였어요. `wingtip`처럼 부품이 만든 앵커는 그대로 남아요. 생략된 값은 [`geometry.blueprint.complete()`](../shipkit/geometry/blueprint.py)가 채워요. Studio에서 설계도를 열면 생성 입력을 복원하고, 명세를 그대로 조립할 때는 Python의 [`shipspec.build()`](../shipkit/shipspec.py)를 사용해요.
