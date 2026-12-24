# 02 빌드 과정

**한국어** · [English](02_build_pipeline.en.md)

`python shipkit.py build` 한 번이 GLB 파일이 되기까지 무엇이 어떤 순서로 일어나는지 설명해요. 함수 이름은 코드에서 찾아볼 수 있게 그대로 적었어요.

## 생성 화면에서 시작할 때

[생성 화면](guide/README.md#생성-화면에서-한-척-만들기)은 `python shipkit.py studio`로 열어요. [commands/desktop.py](../shipkit/commands/desktop.py)가 Tk를 시작해요. [studio_ui.py](../shipkit/studio_ui.py)는 입력과 작업 상태를 관리하고, [studio_views](../shipkit/studio_views/)는 생성·비교와 [2D 제작 화면](11_studio_and_pixels.md)을 담당해요. [studio.py](../shipkit/studio.py)는 함종 레시피의 `looks`와 세력별 `family.variants`에서 선택지를 읽고 화면의 한국어 이름을 연결합니다. 기본형은 `--variant`를 생략해요. 한 번에 한 척이므로 `--variant all`과 `--profile both`는 목록에 없어요.

1. `Design.filename()`이 [공통 선택 규칙](../shipkit/catalog.py)으로 입력을 확인하고 파일 이름을 계산해요. `reserve_folder()`가 새 작업 폴더를 확보해요.
2. `Build`가 같은 Python으로 `shipkit.py build --seed N --preview studio`를 실행해요. Tk는 100ms마다 자식 프로세스의 종료 여부와 `build.log`의 렌더·검증 진행 문구를 읽어요. 취소와 창 닫기는 현재 자식 프로세스를 종료해요.
3. 종료 코드가 0이고 `fleet.json`의 한 척과 예정한 파일 이름이 일치하는지, GLB와 설계도가 있는지 확인해요. 미리보기 PNG를 읽는 데까지 성공하면 마지막 결과와 설정을 교체해요. 생성에 실패했을 때는 작업 기록 경로와 실패 원인을 표시해요.

### 저장된 배를 다시 볼 때

- [`studio.recent()`](../shipkit/studio.py)는 선택한 폴더에서 `seed-*/build.log`의 검증 성공 기록과 단일 출력의 목록·설계도·원본 파일을 확인해 최대 20척을 찾습니다. [통합 최근 작업](../shipkit/studio_results.py)은 별도로 최대 40건의 경로를 기록하고 중복되지 않는 3D 결과를 목록에 보탭니다.
- 재생성 명령은 [품질 검사](../shipkit/quality.py)와 `catalog.rebuild_args()`를 공유해요. Studio는 `direct=True`로 최종 씨앗의 재시도 접미사를 제외한 입력 번호를 복원합니다.
- [미리보기](../shipkit/rend.py)의 사선은 생성 시 한 번 렌더링해요. 다른 시점 또는 사선 PNG가 필요할 때만 `Render`가 해당 GLB를 별도 프로세스로 가져와요. 원본 메시와 포탑을 남기고 충돌체·LOD·먼 배 메시를 숨깁니다. 상면·측면·복부는 기수가 왼쪽을 향해요. 측면과 복부에는 해당 시점에서만 아래쪽 조명을 더하고, 실패하더라도 임시 조명을 정리합니다. 한 결과의 그림을 다른 폴더의 같은 이름으로 대체하지 않아요.
- 카메라는 화면에 보이는 선체와 부착물의 정점을 시점별로 투영해 가로·세로 범위의 중심을 조준해요. 직교 카메라의 기본 촬영 폭은 선체에서 가장 긴 축의 1.15배예요. 네 변에 각각 화면 폭의 2.5% 이상을 남기기 위해 필요한 경우에만 촬영 폭을 넓혀요.
- [비교 계산](../shipkit/studio_compare.py)은 `fleet.json`의 무기 소켓을 종류별로 세고, 두 설계도의 `parts`를 `at`별로 묶어 개수와 설정까지 대조해요. 같은 위치에 붙은 여러 부품도 유지합니다. 실제 크기 비교에서는 [PNG 메모](../shipkit/preview_frame.py)의 `shipkit_frame_m` 값에 비례해 그림 폭을 정해요. 메모가 없는 이전 그림은 `max(size_m) × 1.15`로 계산합니다. 기존 그림은 그대로 두고, 새로 렌더링할 때부터 바뀐 구도를 적용해요.

### 수동 선택과 내보내기

1. `--part`는 `--seed`와 한 함종을 지정할 때만 허용해요. 출력 폴더를 만들기 전에 [후보 목록](03_parts_and_recipes.md#수동으로-선택할-수-있는-부품)을 확인합니다. 균형 검사는 항상 켜 둡니다.
2. [balance.build_role()](../shipkit/balance.py)이 자동 선택과 재시도를 끝냅니다. 수동 선택이 있으면 `edit_part()`가 확정된 설계도를 복제하고 선택한 자리의 `use`만 교체합니다. `manual_part`에 선택값을 기록하고 같은 최종 씨앗으로 한 번 더 조립해요. 경사 팔이 만드는 `wingtip`도 이때 다시 계산합니다.
3. 비율·항해등·사격각·게임용 삼각형 예산, 무장 구성과 필수 특징을 검사하고 [접합 검사](../shipkit/assembly.py)를 적용합니다. 자동 생성에서 허용된 비율 예외는 같은 위반에만 유지합니다. 편집 실패 시 다른 씨앗으로 바꾸지 않고 중단해요.
4. [내보내기](../shipkit/studio_files.py)는 선택한 결과와 출력 옵션이 같으면 해당 파일만 복사해요. 품질이나 내장 옵션이 다르면 임시 폴더에서 한 척을 만들고 GLB를 다시 읽어 검사합니다. 마감용 베벨 설정을 제외한 설계도가 같을 때만 새 폴더에 결과를 복사해요.

## 명령과 출력 위치

| 선택 | 입력과 결과 |
|---|---|
| `build` | 기본값은 10개 함종 × 입력 씨앗 3개 × `game`·`hi`예요. 한 프로필당 30척이 생겨요. |
| `--seed N` | 0부터 시작하는 입력 번호예요. 함종을 생략하면 기본 10개 함종을 모두 처리해요. 한 척만 원하면 `--roles fighter --seed 1 --profile game`처럼 지정하세요. |
| `--variant all` | 함종을 생략하면 호위함, 세력을 생략하면 이지스예요. 한 씨앗으로 [해당 계열의 모든 형식](04_roles.md#선택-가능한-계열)을 만들어요. |
| `--only fighter_02` | 지정한 묶음 범위 안에서 파일 이름으로 일부만 갱신해요. `--seed`는 `--only`나 `--per-role`과 함께 쓸 수 없어요. |

`--out`은 프로필의 상위 폴더예요. `--out out/demo --profile game`으로 만들면 묶음은 `out/demo/game`에 생겨요. `verify`, `quality`, `proto --pack`에는 `fleet.json`이 들어 있는 묶음 폴더를 넘겨요. [출력 폴더 처리](../shipkit/commands/fleet.py)는 두 프로필을 만들기 전에 입력과 경로 충돌을 확인해요.

## 한눈에

```
shipkit.py build
 ├ commands.fleet.prepare()                       catalog로 함종·세력·형식과 씨앗을 확인하고 출력 폴더 검사
 └ commands.fleet.build_both()                    game과 hi의 Blender 상태를 분리해 각 프로세스에서 build() 실행
    └ export.export_fleet(out, profile, per_role, roles)
       └ 함종마다, 번호마다 (cruiser_01 = 씨앗 0, cruiser_02 = 씨앗 1 ...)
          ├ balance.build_role(role, seed)       고르고 짓고 재기, 어긋나면 변형 씨앗으로 다시
          │  ├ roles.ship_from_role()             레시피 → 설계도(spec)
          │  ├ shipspec.build(spec)               설계도 → Blender 메시 (+ 칠)
          │  ├ balance.measure / problems         부품 비율 검사
          │  └ arcs.measure / problems            무기마다 쏠 수 있는 각도
          ├ export: 마감                          모서리 다듬기 굽기, 포탑 분리, AO, UV, 소켓, LOD, 먼 배, 충돌
          ├ validation.mesh.validate_export_mesh  중복 면·모서리 정리와 고유 면 보존 확인
          ├ Blender glTF 내보내기                 GLB
          ├ glb.*: GLB 다시 쓰기                   MSFT_lod, 장면 밖 노드, 색 압축, 텍스처 꺼내기
          └ <배>.spec.json, fleet.json 항목
       └ fleet.json 쓰기, 전체 빌드일 때만 이번에 안 만든 배와 안 쓰는 텍스처 지우기
    └ checks.verify_dir(out)                     다시 읽기 검사 (--no-verify로 끔)
```

## 1. 레시피 → 설계도 (`roles.ship_from_role`)

기본형의 선체, 기수, 장비는 `random.Random(f'{함종}|{씨앗}')` 순서로 골라요. 계열형은 계열과 씨앗으로 공통 선체를 정하고, 형식별 장비와 장비 설정을 별도 난수로 골라요.

1. 세력(`look`: `regular` 이지스, `outlaw` 커세어, `sovereign` 소버린)을 먼저 정해요. 숫자 씨앗 k번째 배는 레시피 `looks`의 비율대로 차례로 받아요(같은 비율이면 `_01` 이지스, `_02` 커세어, `_03` 소버린). 그다음 레시피를 그 세력의 것으로 바꿔요([`catalog.recipe_for`](../shipkit/catalog.py): `looks`의 그 세력 칸이 덮어쓰고, 슬롯은 그 세력 것만).
2. 레시피의 `hull`, `nose` 목록에서 선체와 뱃머리를 하나씩 골라요.
3. 엔진 수(`engines` 범위), 크기(`size` 범위, 미터)를 골라요. 색은 세력 팔레트예요(`paint.faction_colors`).
4. 강조색, 마킹은 **다른 난수 흐름**에서 골라요(`{함종}|{씨앗}|accent`, `|marks`). 그래서 강조색 목록이나 마킹을 바꿔도 배 모양은 그대로예요.
5. 선체와 뱃머리가 만드는 마디 이름을 모아요. 가운데 `base`, 뒤쪽 `R0`, `R1`…, 앞쪽(뱃머리 포함) `F0`, `F1`…이에요.
6. 이름 붙은 자리(앵커)를 풀어요. 순서는 이래요.
   - 키트 기본: `tip` = 뱃머리의 마지막 마디
   - 레시피의 `anchors`: 예) `"main": "F0"`
   - 선체 파일의 `anchors`: 같은 이름이면 이게 이겨요. 예) `hull_hammer`의 `"main": "F3"`
7. 레시피의 `slots`를 차례로 돌아요. 자리가 이 선체에 있으면 `chance` 확률로 `pick`에서 부품 하나를 골라 그 자리에 붙여요. 자리가 목록이면 한 번 고른 부품을 그 자리마다 붙여요. `set`이 있으면 부품 값을 덮어써요. 부품이 `name`을 갖고 있으면(예: 팔의 `wingtip`) 그 이름이 새 자리가 돼요.
8. `fixed_forward`: 돌지 못하는 레일건과 프리즘 빔 앞을 다른 위 포탑이 막으면 둘의 자리를 바꿔요.
9. 기본형에 [치수 범위](03_parts_and_recipes.md)가 있으면 장비 선택이 끝난 뒤 `hold_layout`과 `shape`에 실제 치수를 기록해요. 치수 범위를 조정해도 장비를 뽑는 난수 순서는 유지돼요.

[레시피 변환](../shipkit/roles.py)에서 `ship_from_role("cruiser", 0)`을 호출한 직후의 설계도 일부예요. 내보낼 때는 균형 검사를 마친 결과를 [`<배>.spec.json`](06_output_format.md)에 저장합니다.

```json
{
  "seed": "cruiser-0", "role": "cruiser", "look": "regular",
  "hull": "hull_split_wedge", "nose": "nose_mount", "engines": 3, "size": 27.4,
  "shape": {"rear": 1.145, "engine_gap": 0.097, "front": 0.905}
}
```

## 2. 설계도 → 메시 (`shipspec.build`)

`geometry.blueprint.complete(spec)`이 설계도를 펼쳐요. 선체와 뱃머리 파일의 마디를 붙이고, 부품 이름을 부품 값으로 바꾸고, 빠진 값(모따기, 장식 비율, 마킹 등)을 채워요. 그다음 `build`가 한 메시(bmesh) 위에서 차례로 지어요.

| 순서 | 하는 일 | 함수 |
|---|---|---|
| 1 | 장면 비우기 (재질 이름이 늘 같게) | `reset_scene` |
| 2 | 가운데 상자에서 앞뒤로 마디를 늘여 선체 만들기 (`len`, `scale`, `offset_z`, `rot_y`, `ribs`) | `build` |
| 3 | 선체 긴 모서리 모따기 (단면이 팔각형). 잘린 띠와 얇은 면은 `bare`/`thin`으로 표시해 부품을 안 달아요 | `chamfer` |
| 4 | 맨 선체의 높이 H와 크기 U 재기. 포는 H로, 함교와 장갑은 U로 크기를 정해서, 부품을 짓는 순서가 크기를 바꾸지 않아요 | `build` |
| 5 | 자리마다 부품 짓기: 팔, 엔진 통, 함교, 포탑, 조종석, 갑판, 드릴, 커터, 세력 뱃머리, 커세어 붐과 기관실, 화물. 장갑 띠, 화물 선반, 격납고는 옆면을 쓰니까 맨 나중 | `add_wing`, `add_nacelle`, `add_bridge`, `weapons.mount`, `add_canopy`, `add_deck`, `add_drill`, `add_cutter`, `add_prow`, `add_boom`, `add_bay`, `add_hold`, `add_hopper`, `add_cargo`, `add_belt`, `add_hangar` |
| 6 | 덧붙은 혹(pod): 레시피의 `pod_rate` 확률로, 뱃머리·경사면·부품 자리 밖에서 | `build` |
| 7 | 마킹 자리 잡기: 선체 번호와 문장이 갈 평평한 면. 그 면에는 장식을 안 해요 | `plan_marks` |
| 8 | 면마다 장식: 격자, 장갑판, 안테나, 원통, 원반, 구, 창문, 엔진. 방향(위, 옆, 밑, 앞, 뒤)마다 레시피의 `style` 비율로, 세력(`LOOKS`: 격자 → 장갑판, 안테나 없앰, 노즐 모양)이 한 번 더 바꿔요 | `add_plates`, `add_engine`/`add_nozzle`, 원본 생성기 함수들 |
| 9 | 마킹 붙이기: 번호, 문장 | `add_marks` |
| 10 | 항해등, 비콘, 꼬리등 | `add_lights` |
| 11 | 작은 라벨과 위험 줄무늬 (등을 피해서) | `add_labels` |
| 12 | 좌우 대칭: +Y 쪽을 -Y로 비춰요. 가운데 점은 정확히 y = 0. 커세어 붐과 기관실은 그다음 한쪽 사본을 지우고 붐 무기를 -Y로 옮겨요 | `cut_centre`, `symmetrize`, `recanon`, `one_sided` |
| 13 | 흩어진 점과 모서리 지우기, 요소 순서 고정 | `canonical_order`, `orient_edges` |
| 14 | 원점을 겉면의 중심으로 옮기기 | `centre_of_surface` |
| 15 | 모서리 다듬기(Bevel) 수정자 달기. 판에 따라 선체만(game) 또는 날카로운 모든 모서리(hi) | `build` |
| 16 | 재질 8개와 꼭짓점 칠 (세력 팔레트) | `paint.materials`, `paint.paint` |

면마다 어느 부분의 것인지가 정수 속성 `addr`에 남아요(`Tagger`). 이름은 선체 마디(`base`, `F0`, `R1` …)이거나 `tur@F0.top.0`(F0의 위쪽 면에 단 포탑), `brg@base.top.0`(함교), `cgo@…#pod3`(화물 용기) 같은 부품 이름이에요. 부품 이름의 `@` 뒤는 그 부품이 선 면의 주소 `<이름>.<방향>.<번호>`예요(방향: `top`, `bottom`, `side`, `front`, `rear`, `other`). 균형 검사, 칠, 불빛, 마킹, LOD가 모두 이 이름을 읽어요.

난수는 면 주소마다 따로 뽑아요(`geometry.streams.stream(seed, key)`). 그래서 한 곳에 부품을 더하거나 빼도 다른 면의 장식은 그대로예요.

## 3. 균형 검사와 다시 뽑기 (`balance.build_role`)

배를 지은 뒤 세 가지를 재요.

- **부품 비율** (`balance.measure`): 부품마다 선체에 대한 굵기, 길이, 아래·위·옆으로 튀어나온 정도. 기본 한계는 엔진 통 굵기 0.6, 혹이 아래 0.5·위 0.6·옆 1.0이고, 레시피의 `balance`로 바꿔요.
- **사격 범위** (`arcs.measure`): 무기마다 5도 간격으로 광선을 쏴서 선체에 막히지 않는 각도를 재요. 고정 무기는 정면 좌우 4도가 열려 있어야 하고, 도는 포는 90도 이상 열려 있어야 해요.
- **삼각형 예산** (`balance.game_tris`): `game` 팩의 LOD0 삼각형(선체, 포탑, 마킹)이 레시피 `"tris"`의 둘째 값(디자인 시스템 `game_lod0_tris_target`의 위 끝)을 넘지 않아야 해요. 어느 프로필로 짓든 `game` 마감으로 세요.

[균형 검사](../shipkit/balance.py)는 처음 한 번과 `3r1`~`3r7` 같은 재시도를 합해 최대 8개 후보를 평가해요. 세력과 마킹은 처음 씨앗의 값을 유지해요. `wild_rate`(기본 0.1)는 부품 비율 예외에만 적용돼요. 사격각·삼각형 예산·항해등 조건은 그대로 검사해요. 모두 실패하면 문제가 가장 적은 후보를 다시 조립하고 `fleet.json`의 `balance`에 남은 문제를 기록해요.

## 4. 마감과 내보내기 (`export.export_fleet`)

| 순서 | 하는 일 |
|---|---|
| 1 | 모서리 다듬기 수정자를 메시에 굽고, 요소 순서를 다시 고정해요 |
| 2 | 둥근 부품(화물 탱크, 등)만 매끈하게 칠하고, 나머지는 각진 그대로 둬요 (`smooth_round`) |
| 3 | 도는 포탑을 떼어 내요: 머리(좌우로 돎)와 포신(위아래로 듦)을 각각 메시로 (`split_turrets`) |
| 4 | 주변광 차폐(AO)를 광선 32개로 구워 꼭짓점 색에 곱해요. 포탑은 선체를 가림막으로 (`paint.occlusion`) |
| 5 | UV: 4 m마다 텍스처 한 장(`box_uv`), 둥근 탱크는 둘레를 감아서(`round_uv`), 등 렌즈와 함교 창문 띠(`lamp_uv`), 마킹 글자(`decal_uv`) |
| 6 | 미터로 크기 맞추기, 노드 extras `shipkit: 1` |
| 7 | 소켓: 엔진(노즐마다), 무기(포탑이면 `turret_<무기>_N` > `_gun` > 소켓), 등 |
| 8 | 마킹을 뺀 "바탕 메시"로 LOD 3단계를 Decimate로 만들고, 오차를 미터로 재요 (`make_lods`, `lod_error`) |
| 9 | 마킹을 LOD0의 판에서 깊이 정밀도만큼 띄워요 (`decal_lift`) |
| 10 | 포탑 머리와 포신의 LOD: 면 수를 줄여 다시 지어요(줄여 깎지 않아요) (`weapons.build_turret`) |
| 11 | 먼 배 메시: 선체 + 포탑을 한 메시, 재질 2개로. 그 단계들도 (`make_far`) |
| 12 | 마킹을 LOD 단계마다 보이는 동안만 남겨요 (`mark_lods`) |
| 13 | 충돌: 바탕 메시와 제자리 포탑의 점들로 만든 볼록 껍질 (`<배>-convcolonly`) |
| 14 | Blender glTF 내보내기 (탄젠트는 일부러 뺌: 파일이 50% 커지고 엔진이 가져올 때 만들어요) |
| 15 | GLB 다시 쓰기 (`glb.py`): 먼 배를 장면 밖으로(`off_scene`), LOD 노드를 `MSFT_lod`로(`lods_to_msft`), 꼭짓점 색을 RGBA 바이트로(`colors_to_bytes`), 그림을 `textures/`로 꺼내기(`images_out`) |
| 16 | `fleet.json` 항목과 `<배>.spec.json` 쓰기 |

`--seed`와 `--only`가 없으면 그 폴더는 이번에 만든 배들의 묶음이 돼요. 이번에 안 만든 키트 이름의 파일(`<함종>_NN.glb` 등)과 아무 배도 안 쓰는 텍스처는 지워요. `--only`는 그 배만 다시 만들어 `fleet.json`에 합치고 아무것도 지우지 않아요.

[선택 규칙](../shipkit/catalog.py)의 `builds`가 일괄 생성과 `--seed N`에 같은 파일 번호를 배정해요. 직접 지정하면 N번째 씨앗에 해당하는 번호만 순회해요. `--only`는 지정한 파일 번호에서 씨앗과 형식을 역산하므로 큰 씨앗의 단독 재현도 앞 번호를 순회하지 않아요.

`--seed`는 작업 폴더를 한 번 정하고 두 프로필에 같은 경로를 넘겨요. 지정한 위치에서는 실행 전에 두 프로필의 충돌을 확인하고 실제로 쓸 때도 새 프로필 폴더만 만들어요. 전체 정리와 기존 목록 병합은 실행하지 않아요.

## 5. 다시 읽기 검사 (`checks.verify_dir`)

내보낸 GLB를 하나씩 다시 읽어 `fleet.json`과 맞춰 봐요. 삼각형 수, LOD 단계와 오차, 소켓, 포탑 노드, 먼 배, 마킹, 텍스처 해시, 꼭짓점 색 등을 확인해요. 자세한 목록은 [09 검사와 품질](09_quality.md)에 있어요.

## 빌드 시간 확인

`fleet.json`의 `seconds`는 배마다 달라져요. [결정성 검사](09_quality.md#같은-씨앗--같은-배-결정성)에서 이 값은 제외합니다. 전체 작업 시간을 비교할 때는 같은 프로필과 씨앗을 사용하고 미리보기와 재검사 옵션도 맞추세요. `--profile both`는 두 프로필을 별도 프로세스에서 차례로 만들어요.
