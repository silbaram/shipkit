# 10 개발 안내

**한국어** · [English](10_dev_guide.en.md)

키트를 고치거나 늘리는 사람을 위한 규칙과 작업 순서예요.

## 환경

Windows에서는 [설치 스크립트와 작업별 진단](guide/README.md#실행-환경-진단)을 사용할 수 있어요. 직접 설치하려면 저장소 루트의 PowerShell에서 아래 명령을 실행하세요. 이미 `bpyenv`를 쓴다면 첫 줄은 건너뛰세요.

```powershell
py -3.13 -m venv bpyenv
$py = '.\bpyenv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
& $py shipkit.py doctor
& $py shipkit.py --help
& $py shipkit.py studio
```

| 작업 | 필요한 도구와 확인 방법 |
|---|---|
| 3D 함선 생성·재검사 | Python 3.13과 `bpy` 5.3.1로 확인했어요. Blender 메시를 다루는 코드에서는 `bpy`를 `bmesh`보다 먼저 가져오세요. |
| Studio | Tk가 필요해요. `& $py -m tkinter`로 확인해요. 3D 생성과 미리보기 렌더는 별도 프로세스에서 실행해요. |
| 기존 GLB 사용 | `bench --pack`, `proto --pack`과 기존 GLB의 2D 변환은 Blender를 불러오지 않아요. |
| Godot | 최근 PC 검증은 4.7.2에서 진행했어요. [픽셀 실행 코드](../shipkit/pixels/engine.py)는 `GODOT` 환경 변수, PATH의 `godot4`·`godot`, `out/tools/godot/Godot_v4*.exe` 순서로 찾아요. `GODOT`을 설정했다면 해당 파일이 있어야 해요. |
| 천체 노멀맵·함선 변환 | Blender 없이 설치하려면 `& $py -m pip install -r requirements-2d.txt`를 사용해요. 3D 배경에서 `--body-seed`로 표면을 다시 만들 때도 NumPy를 사용해요. |
| 새 슬라이스 생성 | Node.js 20 이상과 ply2d 0.1.1을 사용해요. 저장소 루트에서 `npm.cmd install --prefix out/tools/ply2d --ignore-scripts --no-save ply2d@0.1.1`을 실행해요. 게임에서 내보낸 장면을 실행할 때는 Node.js를 사용하지 않아요. |

Godot을 직접 지정하려면 실제 경로로 바꿔 `$env:GODOT = 'C:\Tools\Godot.exe'`를 실행한 뒤 같은 PowerShell에서 `& $py shipkit.py doctor --only planet`으로 확인하세요. `.\studio.cmd`도 그 창에서 실행해야 해당 설정을 이어받아요.

Godot의 `--headless`는 가져오기나 장면 로딩 검사에 써요. 실제 시트와 화면을 캡처할 때는 그래픽 장치와 화면이 필요해요. [2D 제작 예제](11_studio_and_pixels.md)와 [3D 예제 실행](08_godot_projects.md#프로젝트를-만드는-방식)을 참고하세요.

## 원칙 (개발 계획에서)

- **소유자 규칙:** "쉽게 우주선이 만들어진다만 잘 지키고 고퀄리티로 가자."
  - `python shipkit.py build` 한 줄로 끝나야 해요. 새 기능은 기본으로 켜지고, 새 옵션이나 손작업을 늘리지 않아요.
  - 내용(부품, 함종)은 JSON으로 늘려요. JSON으로 안 되는 모양이 필요할 때만 코드를 고치고, 새 값의 기본은 지금 모양과 같게 해요.
  - 예전 모양을 그대로 지키는 것보다 품질이 먼저예요.
- **기술 동결:** 내보내기 파이프라인(LOD, 텍스처, 충돌, 소켓, Godot 애드온)은 지금으로 충분해요. 버그, 검사 실패, 실전 검증이나 게임에서 막히는 문제가 나올 때만 고쳐요.
- **소유자 취향:** 얇은 삼각 날개, 꼬리날개, 가는 돛대, 바다 군함 같은 모습(높은 탑, 층층이 쌓은 포), 너무 알록달록한 색은 피해요. 목표는 모바일과 PC에서 한 화면에 100척이에요.
- 다음 할 일은 [plans/development_plan.md](../plans/development_plan.md)를 먼저 읽고 골라요.

## 고친 뒤 확인하는 순서

빠른 확인에는 아래 명령을 사용해요. Tk 창이 필요한 테스트는 데스크톱에서 실행하고 건너뛴 항목이 있는지 확인하세요.

```powershell
& $py -m unittest discover -s tests
& $py shipkit.py check --per-role 3
```

| 수정한 부분 | 추가로 확인할 내용 |
|---|---|
| 함종·부품·도색 | `& $py shipkit.py check --per-role 15`로 범위를 넓히고 [함대 비교](../plans/archive/29_fleet_review.md#재검사)를 실행해요. |
| 프로필·GLB | `& $py shipkit.py build --profile both --out out/dev-review`로 프로필별 30척을 만들고 [두 프로필 비교](09_quality.md#두-프로필-비교)를 확인해요. |
| Studio·픽셀 제작 | [창·변환과 재실행](09_quality.md#studio와-2d-검사)을 점검해요. |
| 게임·천체 | [실전 검증](09_quality.md#실전-검증-godot)과 [시차·반사광 검사](09_quality.md#행성의-원근감과-조명)를 실행해요. |

전후 비교는 다음 순서로 진행해요.

1. 고치기 전 코드로 같은 묶음을 하나 지어 둬요(다른 폴더에).
2. 고친 뒤 다시 지어서 `fleet.json`(`seconds` 빼고)과 GLB를 견줘요. 같은 씨앗은 같은 배라서, 바뀌면 안 되는 배가 바뀌었는지 바로 보여요.
3. 모양을 바꿨으면 `--preview`로 그림을 뽑아 전후를 나란히 봐요.
4. 내보내기나 애드온을 바꿨으면 glTF Validator와 Godot 가져오기(경고 0)도 확인해요.

같은 코드로 두 번 지으면 GLB, 설계도, 텍스처가 바이트까지 같아야 해요. 다르면 버그예요([09](09_quality.md)의 "결정성").

## 코드 규칙

### 난수

- 모든 무작위 값은 이름 붙은 스트림에서 뽑아요: `R.Random(f'{함종}|{씨앗}')`, 강조색 `|accent`, 세력 `|look`(숫자 씨앗은 비율대로 차례, 난수 없음), 마킹 `|marks`, 별난 배 `|wild`, 불빛 깜빡임 `{씨앗}|lights`, 화물 `{씨앗}|cargo`·`|tank`·`|ore`.
- 세력의 장식 바꾸기(`LOOKS swap`)는 난수를 뽑은 **뒤에** 종류만 바꿔요. 그래서 세력 규칙을 바꿔도 같은 면의 다른 난수는 그대로예요.
- 면마다 장식은 면 주소(`addr`)로 나뉜 스트림에서 뽑아요. 그래서 부품 하나를 더해도 다른 면의 장식이 그대로예요.
- 새 무작위 값이 필요하면 기존 스트림에서 더 뽑지 말고 새 스트림을 만들어요. 기존 스트림에서 하나 더 뽑으면 뒤따르는 값이 모두 밀려서 모든 배가 바뀌어요.
- 파이썬 `hash()`나 기본 `random`은 쓰지 않아요.

### 메시 순서

- Blender bmesh 연산이 남기는 요소 순서는 메모리 주소를 따라요. 순서가 결과에 영향을 주는 곳(Decimate, 볼록 껍질, GLB)에서는 `canonical_order`와 `orient_edges`를 거쳐요.
- BMesh 요소의 `set`을 순서가 중요한 곳에서 돌지 않아요. 목록이나 `dict.fromkeys`를 써요.
- 축에 나란한 면의 노멀은 0에 가까운 성분을 0으로 만들어요(`extrude_face`가 이미 해요).

### 모양

- 부품이 놓일 마디는 평평한 옆면과 윗면을 가진 곧은 상자여야 해요. 아니면 부품이 조용히 빠져요(엔진 통이 빠지면 `check`가 노즐 수로 잡아요).
- 마디 하나에 윗면 부품(함교, 포탑, 조종석, 갑판, 드릴)은 하나뿐이에요. 둘이 필요하면 곧은 마디 둘로 나눠요.
- 포탑의 도는 조각은 소켓보다 아래에 두고, y로 대칭이게 만들어요.
- 마디 `rot_y`(뱃머리 숙이기)는 한 마디에만 둬요. 숙인 뱃머리까지 높이(H)에 들어가 포가 커지고 덜 들어가요.

### 파일

- 전체 빌드(`--seed`와 `--only` 없이)는 묶음 전체예요. 짓지 않은 배의 키트 이름 파일(`<함종>_NN.glb`, `.spec.json`, `preview_<함종>_NN_*.png`)과 쓰지 않는 텍스처를 지워요. 다른 파일은 건드리지 않아요.
- `--seed`는 별도 폴더에 씁니다. [번호 결정 규칙](../shipkit/catalog.py)과 [재현·출력 보호 테스트](../tests/test_seed.py)를 함께 확인하세요.
- 생성 화면을 바꿀 때는 [Studio 테스트](../tests/test_studio.py)를 포함해 `python -m unittest discover -s tests`를 실행하세요. Tkinter나 화면 연결이 없으면 창을 쓰는 검사는 건너뜁니다. 데스크톱에서 첫 생성과 오류 복구, 씨앗 이동, 고정과 시점 변경, 이전 결과 열기를 확인하세요. 캐시된 그림을 볼 때 생성·렌더 프로세스가 시작되지 않는지 검사합니다. `build`와 `check`는 GUI 없이 동작해야 합니다.
- [씨앗 후보 화면](../shipkit/studio_gallery.py)은 시작 씨앗에서 연속된 네 개의 `Design`을 만들고 기존 `Build` 또는 `Render`를 한 번에 하나씩 실행합니다. `Studio.tick`에서 결과를 확인한 뒤 다음 후보를 시작합니다. 전체 출력 설정과 작업 위치가 같은 최근 결과만 재사용해요. 취소·재시도, 창 닫기, 누락된 미리보기, 비교 좌우 교체 후 저장·내보내기 대상을 확인하세요.
- [부품 편집·저장 회귀 테스트](../tests/test_studio_files.py)는 자동 선택 보존, 잘못된 부품 거부, 설정과 기존 설계도 복원, 재생성 및 내장·공유 텍스처 내보내기를 확인합니다. 생성 규칙이 달라질 때는 [설정 파일](../shipkit/studio_files.py)의 `GENERATOR` 식별자도 갱신하세요.
- `shipkit/textures/`의 PNG는 `make_textures.py`, `make_decals.py`로 만든 것을 커밋해 둔 거예요. 텍스처를 바꿀 때만 다시 돌려요: `python shipkit/textures/make_textures.py`(bpy와 numpy가 있는 Python, 약 40초). 마킹 아틀라스도 함께 만들고, 먼 배가 읽을 판 한 점(`hull.json`)도 다시 골라요. 그다음 `check`와 빌드를 돌리고, 먼 배 전환을 Godot에서 확인해요(판 한 점이 바뀌면 먼 배 밝기가 달라질 수 있어요).

## 코드 구조

[전체 폴더 지도](01_overview.md)에서 원본 위치를 찾고, 다음 표에서 변경할 동작과 연결 지점을 확인하세요. 표의 Python 경로는 `shipkit/`, 게임 경로는 `godot/prototype/` 기준이에요.

| 작업 | 구현과 연결 지점 | 확인 방법 |
|---|---|---|
| 명령과 선택 조건 | [commands/cli.py](../shipkit/commands/cli.py)에서 인수를 해석하고 [commands/fleet.py](../shipkit/commands/fleet.py)에서 출력 폴더와 함선 선택을 검사해요. 외부 프로세스를 실행할 함수는 호출자가 전달해요. | [명령과 프로젝트 조립 테스트](../tests/test_structure.py), [씨앗 테스트](../tests/test_seed.py) |
| 설계도와 형상 | `roles.py`에서 선택한 부품을 [geometry/blueprint.py](../shipkit/geometry/blueprint.py)에서 풀고 [shipspec.build](../shipkit/shipspec.py)에서 순서대로 조립해요. 공통 메시 연산은 `geometry/mesh.py`, 난수는 `geometry/streams.py`에 있어요. | `check` 후 같은 씨앗의 `game`과 `hi` 묶음을 각각 비교해요. |
| 디자인 검증 | [validation/design.py](../shipkit/validation/design.py)의 규칙을 `assembly.py`, `balance.py`, `checks.py`에서 사용해요. 부품 교체 검사만 실행할 때도 같은 규칙을 적용해요. | `check`, `quality`와 수동 교체 테스트 |
| 메시 검증 | [validation/mesh.py](../shipkit/validation/mesh.py)가 GLB 내보내기 직전에 중복 면과 모서리를 확인해요. 원본과 단순화한 메시의 허용 범위는 [품질 검사](09_quality.md#내보내기-직전-메시-검사)에 정리했어요. | [Blender 검사](../tests/test_export_mesh.py), [Godot 원거리 전환](../tests/check_far.gd) |
| Studio | `commands/desktop.py`에서 Tk를 열어요. 함선 생성과 선택값은 `studio.py`, 화면 제어는 `studio_ui.py`와 `studio_gallery.py`, 공통 위젯과 그림은 [studio_views/](../shipkit/studio_views/)에서 관리해요. | [창과 갤러리 테스트](../tests/test_studio.py) |
| 작업 실행과 취소 | [공통 작업 처리](../shipkit/studio_jobs.py)가 단계와 경과 시간, 로그, 하위 프로세스를 관리해요. Windows에서는 [작업별 Job Object](../shipkit/studio_winjob.py)에 실제 인터프리터를 등록하고, POSIX에서는 작업마다 새 세션을 열어요. [상태와 복구 버튼](../shipkit/studio_views/tasks.py)은 현재 실행의 응답만 반영해요. | [실제 프로세스 취소 검사](../tests/test_studio_jobs.py), [화면 재시도 검사](../tests/test_studio.py) |
| Godot 프로젝트 | [godot_pack/project.py](../shipkit/godot_pack/project.py)의 `PROJECTS`에서 원본 폴더와 기본 수량을 정해요. `ships.py`와 `assets.py`가 함선과 우주 배경을 준비해요. | [프로젝트 복사 테스트](../tests/test_structure.py) 후 생성본을 Godot로 가져와요. |
| 픽셀 제작 | [Studio 화면](../shipkit/studio_views/pixel.py)은 함선과 천체 입력을 따로 유지해요. [작업 실행](../shipkit/pixels/jobs.py)은 [명령](../shipkit/commands/pixel.py)을 호출하고 [시트 정보](../shipkit/pixels/sprite_sheet.py)는 이미지 경로와 칸 배치를 검사해요. [엔진 호출](../shipkit/pixels/engine.py)과 [2D 항성계](../shipkit/pixels/systems.py)는 3D 게임 경로와 분리해요. | [화면 전환](../tests/test_studio.py), [사양과 경계 검사](../tests/test_pixels.py) |
| 천체 편집 | [색상과 레이어](../shipkit/studio_views/planet_palette.py)는 종류별 목록을 따르고 [천체 재생](../shipkit/studio_views/planet_preview.py)은 선택한 크기의 이미지만 읽어요. [Godot 편집기](../pixelplanets/GUI/GUI.gd)는 Studio에서 열었을 때만 적용 버튼을 표시해요. Studio는 작업 폴더의 `studio-apply.json`이 [사양 검사](../shipkit/pixels/spec.py)를 통과하면 입력을 갱신해요. | [Godot 검사](../pixelplanets/tools/tests/README.md) |
| 2D 항성계 | [편집 화면](../shipkit/studio_views/system.py)과 CLI가 [공전 관계 검사](../shipkit/pixels/orbits.py)와 [저장 코드](../shipkit/pixels/systems.py)를 공유해요. [궤도 미리보기](../shipkit/studio_views/orbit_preview.py)는 부모의 위치에 상대 위치를 더해요. [제작 작업](../shipkit/studio_system.py)은 바뀐 천체만 임시 폴더에 렌더하고, 저장 직전에 기존 설정이 외부에서 바뀌었는지 확인해요. | [Godot 공전 규칙](../pixelplanets/tools/godot/orbit.gd), [CLI 검사](../tests/test_pixels.py), [화면 검사](../tests/test_studio.py) |
| 최근 작업과 2D 내보내기 | [최근 목록](../shipkit/studio_results.py)은 결과와 GLB 경로를 로컬에 기록해요. [결과 선택](../shipkit/studio_views/results.py) 시 실제 파일을 다시 확인해요. [내보내기 작업](../shipkit/studio_delivery.py)은 [작업별 파일 목록](../shipkit/pixels/delivery.py)에 따라 임시 폴더에 복사하고, 성공한 묶음만 새 이름으로 옮겨요. | [재시작과 내보내기 검사](../tests/test_studio_results.py), [화면 검사](../tests/test_studio.py) |
| 함선 방향별 미리보기 | [시트 읽기](../shipkit/pixels/sprite_sheet.py)에서 칸 배치와 이미지 크기를 확인하고 [Godot의 회전 규칙](../pixelplanets/tools/godot/ship_sprite.gd)으로 소켓 좌표를 계산해요. [비교 화면](../shipkit/studio_views/ship_preview.py)은 3D 상면의 표시 방향만 맞추고 2D 시트에서 현재 칸을 잘라 보여 줘요. | [1·10·16방향, 레이어와 소켓 검사](../tests/test_studio.py) |
| 슬라이스 | [원본과 소켓 검증](../shipkit/pixels/stack_source.py) → [단면 생성과 캐시](../shipkit/pixels/stack.py) → [표시 영역](../shipkit/pixels/stack_geometry.py) → [게임용 출력](../shipkit/pixels/stack_pack.py)으로 이어져요. | [반복 변환 검사](../tests/check_stack_stability.py), [표시 영역 검사](../pixelplanets/tools/tests/stack_regions_check.gd) |
| 3D 천체 | [배치 생성](../backdrop/systems.py)과 [공전·조명](../backdrop/sky_system.gd)은 같은 좌표를 사용해요. [표면 셰이더](../backdrop/celestial.gdshader)는 각 천체의 위치와 관찰 방향을 받아요. | [배치 검사](../tests/test_backdrop.py), [원근감 검사](../tests/check_planet_depth.gd) |
| 게임 | `main.gd`에서 장면과 게임 상태를 관리해요. `ui/game_menu.gd`가 시작 신호를 보내고 `battle/formation.gd`가 전달받은 생성 함수로 함대를 배치해요. | [Godot 파일별 역할](08_godot_projects.md), [화면 전환 검사](../tests/check_integration.gd) |

부품 모듈에서 `shipspec`을 다시 가져오면 아직 초기화되지 않은 함수를 참조할 수 있어요. 두 부품이 공유하는 연산은 해당 연산을 담당하는 모듈에서 가져오세요. 갤러리와 메인 창은 [widgets.py](../shipkit/studio_views/widgets.py)를 공유해요. [의존 방향 테스트](../tests/test_structure.py)는 형상, 검증, 프로젝트 조립, 공통 화면 모듈이 자신을 호출하는 상위 모듈을 직접 불러오는지 확인해요.

### 시제품 변경 확인

`godot/prototype/`의 원본을 수정한 뒤 아래 명령으로 별도 폴더에 시험용 프로젝트를 만들어요. 게임용 묶음이 이미 있으면 첫 줄을 생략하고 두 번째 줄의 `--pack`에 해당 폴더를 지정하세요. 하위 폴더의 스크립트와 셰이더도 같은 경로로 복사돼요.

```sh
python shipkit.py build --profile game --out out/proto-review-pack
python shipkit.py proto --pack out/proto-review-pack/game --out out/proto-review
godot --headless --import --path out/proto-review
```

## 새 기능을 넣는 곳

| 하고 싶은 것 | 고칠 곳 |
|---|---|
| 새 부품 (있는 종류) | `shipkit/parts/<이름>.json` 하나. 레시피 슬롯에 이름을 더해요 |
| 새 함종 | `shipkit/roles/<함종>.json`, `profiles.ROLES`, 시제품의 `ship.gd` `ROLES`와 `battle/formation.gd`의 `ROWS`와 `CIVIL` ([03](03_parts_and_recipes.md)) |
| 새 부품 종류 (JSON으로 안 되는 모양) | `geometry/`의 해당 부품 모듈에 `add_<종류>()`, `shipspec.build`에서 부르기, 태그 접두사, 필요하면 `paint.py` 색, `arcs`/`lights`/`marks`가 건너뛸지 |
| 새 무기 | [무기 기준](../design_system/tokens/weapons.json), `weapons.py`의 형상과 소켓, `export.expected_weapons`, 시제품 `ship.gd`의 `WEAPONS`·`LANDS`·`VFX`와 발사 처리 |
| 새 재질 | `paint.py` (트림 포함 기본 재질 8종에 재질을 더 쓰면 그리기 호출이 늘어요), 먼 배의 재질 묶기(`export.make_far`), `verify` |
| 출력 형식 | `export.py`, `glb.py`, `checks.verify_dir`, 애드온과 예제, [06](06_output_format.md) |
| 애드온 | `godot/addons/shipkit/*.gd`. 키트 배(extras `shipkit`)가 아닌 파일은 건드리지 않게 |

## 문서 관리

| 문서 | 언제 고치나 |
|---|---|
| [첫 화면](../README.md) | 대표 이미지와 빠른 시작 명령, 안내서 링크를 최신 상태로 유지해요. |
| [사용 안내](README.md#작업별로-찾아보기) | 설치, 제작, 게임 적용과 조작법은 `docs/guide/`에 정리해요. 화면이 바뀌면 [Studio 화면 안내](12_studio_screen_guide.md)와 캡처도 확인해요. |
| `docs/` (한국어·영어) | 구조, 규약, 기능이 바뀔 때. 특히 [06 출력 형식](06_output_format.md)은 게임 코드가 기대는 약속이에요 |
| `CLAUDE.md` (영어 원본) | 코드 구조, 규칙, 시험 기록("Known / open") |
| [현재 개발 계획](../plans/development_plan.md) | 단계를 끝내거나 우선순위를 바꿀 때 진행 기록에 날짜, 결정 내용과 관련 커밋을 남겨요 |
| [단계별 계획과 이전 기록](../plans/README.md) | 세부 진행 상황은 해당 단계 문서에 표시해요. 이전 기록을 보관할 때는 목차에서 연결해요 |

기능의 현재 동작은 사용 설명서와 개발 문서에 적고, 측정 결과는 기기·렌더러·표본·재검사 절차와 함께 [단계별 계획](../plans/README.md#완료한-단계)에 남겨요. 문서에서 비교 화면을 연결할 때는 [보관 표본](../plans/samples/)을 사용하세요. 로컬 `out/` 아래의 검사 결과는 정리할 수 있어요.

한국어와 영어 문서를 함께 갱신하세요. 한국어 원본에는 `.en.md`를, 영어 원본에는 `.ko.md`를 짝으로 둡니다. 상단 언어 링크는 같은 문서의 다른 언어판으로, 본문 링크는 같은 언어의 문서와 해당 절로 연결하세요.

## 소스 배포본 만들기

1. [배포 스크립트](../tests/package_release.py)의 `VERSION`과 `RELEASE_DATE`, 한영 [릴리스 안내](14_release.md)의 파일명을 맞추세요. Python 3.13과 `git archive --mtime`을 지원하는 Git을 사용합니다.
2. 배포할 커밋의 깨끗한 체크아웃에서 `python tests/package_release.py`를 실행하세요. 지정된 경로의 Git 인덱스만 사용합니다. 추적 중인 파일에 스테이징하지 않은 수정이 있으면 중단하고, 추적하지 않는 파일은 포함하지 않습니다.
3. `out/releases/<버전>/`에 ZIP과 `.zip.sha256`이 생깁니다. 스크립트는 압축 파일 안의 경로, 설치 스크립트 줄바꿈, 필수 파일과 고지, 한영 문서 링크를 검사합니다. 기존 폴더는 보존합니다. 재검사는 `--out out/recheck`처럼 새 폴더를 지정하세요.
4. ZIP을 새 폴더에 풀고 [설치와 첫 함선 생성](guide/README.md#빠른-시작)을 확인하세요. 게임용 출력은 [배포 직전 점검](13_licenses.md#배포-직전-점검)을 따르세요. 스크립트와 CI는 태그를 만들거나 파일을 공개하지 않습니다.

## 저장소

```
shipkit.py                 CLI (studio, build, check, verify, quality, bench, proto, pixel)
shipkit/                   키트 (파이썬, 부품·레시피 JSON, 텍스처)
godot/addons/shipkit/      Godot 애드온
godot/examples/            포탑 조준, 불빛 예제
godot/benchmark/           벤치마크 원본
godot/prototype/           게임 시제품 원본
backdrop/                  3D 우주 배경과 천체 셰이더
pixelplanets/              2D 제작용 Godot 프로젝트, 예제와 검사
design_system/             부품·세력·무기 설계 기준
tests/                     Python과 Godot 검사
plans/                     개발 계획
docs/                      이 문서들
out/, bench/, proto/       만들어지는 것 (gitignore)
```

## 처음 고쳐 볼 때 해 볼 만한 것

1. `python shipkit.py build --profile game --roles cruiser --per-role 3 --preview --out out/cruiser-review` 으로 순양함 셋을 뽑아 그림을 봐요.
2. `shipkit/roles/cruiser.json`의 `size`나 슬롯 확률(`chance`)을 바꾸고 다시 뽑아 견줘요.
3. `shipkit/parts/turret_dual.json`을 복사해 이름과 값을 바꾼 부품을 만들고, 순양함 레시피의 슬롯에 더해 봐요.
4. `python shipkit.py check --roles cruiser --per-role 15`로 레시피가 지켜지는지 봐요.
