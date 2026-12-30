# 11 Studio와 픽셀 제작

**한국어** · [English](11_studio_and_pixels.en.md)

[개발 문서 목차](README.md) · [기능별 준비](10_dev_guide.md#환경) · [Studio 화면 안내](12_studio_screen_guide.md) · [픽셀 제작 방법](../pixelplanets/README.md#studio에서-만들기) · [출력 형식](06_output_format.md)

Studio에서 만든 함선 한 척을 3D와 2D에서 함께 쓰려면 GLB를 먼저 확정하세요. 2D 변환은 그 파일의 모양과 소켓을 읽으므로 함선을 새로 뽑을 필요가 없어요. 천체와 항성계는 함선 없이도 만들 수 있어요.

## Studio에서 결과 확인하기

- 3D 결과의 **2D로 변환**은 선택한 함선을 사용해요. **2D 변환** 탭으로 돌아가면 선택해 둔 외부 GLB도 유지돼요.
- **천체 → 실시간 배경 → 실시간 배경 만들기 → 미리보기 ↗**로 행성을 재생해요. [조작과 게임에 배치하는 방법](../pixelplanets/README.md#행성을-게임에서-보기)을 참고하세요. [미리보기 작업](../shipkit/studio_game.py)은 [게임용 파일](../shipkit/pixels/delivery.py)과 [미리보기 전용 화면](../pixelplanets/tools/godot/preview_planet.gd)을 임시 프로젝트에서 실행해요.
- 천체나 시트 입력을 바꾸면 최근 결과와 입력이 다르다는 안내가 나와요. 작업을 취소하거나 실패해도 마지막 성공 결과를 **이전 결과 선택**으로 다시 쓸 수 있어요. **최근 작업**(`Ctrl+O`)에서 결과를 다시 열면 입력도 함께 복원돼요.

## Studio에서 게임으로 옮기기

| 하고 싶은 작업 | 순서 | 확인할 결과 |
|---|---|---|
| 행성 하나로 시작하기 | **천체**에서 `Terran Wet`, 씨앗 1234, 지름 256 px, 주기 120초로 실시간 배경을 만들고 **게임에 적용… → 새 예제 만들기 → 실행** | [새 프로젝트](../pixelplanets/README.md#새-예제로-실행하기)의 `project.godot`을 Godot 4에서 다시 열어 F5로 실행할 수 있어요. |
| 함선을 행성 앞에 놓기 | 각 결과에서 **장면에 추가**를 누르고 `Ctrl+5`에서 함선을 선택해 **앞으로** 이동한 뒤 **저장 → 미리보기 ↗** | [편집 화면](images/studio_layout.png)과 [Godot에서 실행한 화면](images/studio_game.png)의 같은 배치를 비교해 보세요. |
| 기존 전투 예제에 연결하기 | **기존 게임에 연결**에서 예제의 `project.godot`을 고르고 **처음 연결**을 누른 뒤 Godot에서 생성된 `main.tscn`을 `Battle` 아래 `Planet` 다음에 배치하고 저장 | 예를 들어 (180, 140)에 놓으면 기본 행성은 90초, 추가 행성은 120초에 한 바퀴 돌아요. `compare` 예제에서는 Tab으로 함선을 바꿔 보세요. |
| 같은 위치에서 교체하기 | 씨앗 1235로 다시 제작해 **기존 연결 교체 → 변경 적용**을 누르고 게임을 다시 열기 | [직전 적용 되돌리기](../pixelplanets/README.md#기존-게임에-연결하고-되돌리기)로 1234가 복원돼요. 배치 위치와 사용자 파일은 유지돼요. |

[장면 저장](../shipkit/studio_scene.py)은 에셋 참조를 유지하므로 원본 폴더도 함께 보관하세요. [게임 적용](../shipkit/studio_publish.py)은 실행 파일을 복사해요. 새 예제의 `preview.tscn`에만 화면 맞춤과 함선 조명이 들어갑니다. 기존 게임의 함선에는 조명 마스크 2를 사용하고, 조합한 항성계의 별빛은 마스크 4를 사용해요. 기존 게임에 방향광이 없으면 Godot에서 `DirectionalLight2D`를 추가하고 `range_item_cull_mask`를 2로 설정하세요.

## 어떤 결과를 만들지 고르기

| 목표 | 명령 | 게임에 넣는 결과 |
|---|---|---|
| 3D 함선과 가동 포탑 | `build` | GLB와 공유 텍스처, 함대 목록 `fleet.json` |
| 위에서 본 2D 함선 | `pixel ships` | 상면 시트와 장면. 기본 16방향 |
| 옆면 높이가 보이는 2D 함선 | `pixel ships --projection oblique` | 사선 시트와 장면. 기본 32방향 |
| 정통 아이소메트릭 타일 | `pixel ships --projection isometric` | 고도 35.264°, 방위각 45°, 기본 32방향 |
| 2:1 픽셀 타일 | `pixel ships --projection dimetric` | 고도 30°, 방위각 45°, 기본 32방향 |
| 방향 사이를 연속으로 회전하는 함선 | `pixel stack-pack` | 단면을 쌓아 그리는 장면과 색상·표면 아틀라스 |
| 자전하는 2D 천체 | `pixel bundle` 또는 `pixel backdrop` | 크기별 시트를 재생하는 장면 또는 실시간 셰이더 장면 |
| 2D 행성과 위성의 공전 | `pixel system` | 천체별 폴더와 `system.tscn` |
| 비행 중 거리와 시차가 보이는 3D 천체 | [`proto` 또는 `bench`](08_godot_projects.md#3d-항성계의-거리와-시차) | 생성한 프로젝트의 `backdrop/` |

시트와 슬라이스에는 변환할 때의 포탑 자세가 들어가요. 무기 효과는 [게임용 소켓](06_output_format.md#2d-함선-시트)을 사용해 배치하세요. `pixel stack`은 미리보기와 캐시에 쓰고, 다른 게임 프로젝트에 옮길 때는 `pixel stack-pack`으로 내보내세요.

## 한 척을 만들어 시트와 슬라이스로 변환하기

저장소 루트의 PowerShell에서 실행해요. [도구 준비](10_dev_guide.md#환경)를 마친 뒤 아래 예제를 한 창에서 순서대로 실행하세요. `$work`는 실행마다 새로 만들 작업 위치예요.

```powershell
$py = '.\bpyenv\Scripts\python.exe'
$work = "out/example-$(Get-Date -Format yyyyMMdd-HHmmss)"
& $py shipkit.py build --profile game --roles fighter --seed 1 --out "$work/model"
& $py shipkit.py verify "$work/model/game"

$glb = "$work/model/game/fighter_02.glb"
& $py shipkit.py pixel ships $glb --projection oblique --mpp 0.3 --out "$work/oblique"
$sheet = "$work/oblique/fighter_02.json"
& $py shipkit.py pixel stack-pack $glb --sheet $sheet --quality standard --mpp 0.3 --cache "$work/cache" --out "$work/stack"
```

입력 씨앗 1은 기본 배정에서 커세어 전투기 `fighter_02`예요. 이 예제의 [설계도](06_output_format.md#배specjson)와 GLB를 비교할 수 있어요. 기존 GLB를 쓴다면 `$glb`와 `$sheet`의 이름을 같은 함선으로 맞추세요. 공유 텍스처가 있는 GLB는 `textures/`의 상대 위치도 유지하세요.

- `--mpp 0.3`은 화면 한 픽셀당 0.3 m예요. 작은 값일수록 같은 함선이 크게 보여요. `--quality`는 단면의 복셀 해상도와 색 수를 정해요. [품질 4단계와 자유 회전 조작](../pixelplanets/README.md#자유-회전과-게임용-시트)을 참고하세요.
- `--sheet`는 한 척을 내보낼 때 원본과 소켓을 대조해요. 게임용 출력은 비어 있어야 하고 캐시와 서로 포함 관계가 없는 경로여야 해요. 게임에는 `stack/` 폴더를 복사해요.
- 같은 시트와 슬라이스를 눈으로 비교할 때는 아래 창에서 **Space**를 눌러요. **S**는 소켓, **L**은 조명, **R**은 자동 회전을 전환해요. 이 예제에서 9°는 사선 32방향 중 11.25° 칸에 대응해요.

```powershell
& $py shipkit.py pixel stack $glb --out "$work/cache" --sheet $sheet --quality standard --mpp 0.3 --angle 9 --view
```

## 2D 천체와 항성계 만들기

기존 예제 사양으로 지구와 달을 추가해요. 이 블록은 함선 예제와 독립적으로 실행할 수 있어요.

```powershell
$py = '.\bpyenv\Scripts\python.exe'
$src = 'pixelplanets/examples/system'
$system = "out/system-$(Get-Date -Format yyyyMMdd-HHmmss)"
& $py shipkit.py pixel catalog
& $py shipkit.py pixel validate "$src/earth.json"
& $py shipkit.py pixel system new $system "$src/sun.json" sun
& $py shipkit.py pixel system add $system "$src/earth.json" earth --orbit 200 --period 10
& $py shipkit.py pixel system add $system "$src/moon.json" moon --around earth --orbit 45 --period 2.5
& $py shipkit.py pixel system show $system
```

중심은 `Star` 또는 `Black Hole`이에요. `show`에서 지구가 태양 주위를 반경 200px, 주기 10초로 돌고 달이 지구 주위를 45px, 2.5초로 도는지 확인하세요. `--around`를 생략해 처음 추가하면 중심 천체가 부모가 돼요. [궤도 검사](../shipkit/pixels/orbits.py)는 중복 이름, 없는 부모, 순환 참조를 거부해요. 위성이 있는 행성을 지울 때는 위성을 먼저 옮기거나 삭제하세요.

3D 배경은 별도로 생성해요. [3D 함선의 입력 씨앗](02_build_pipeline.md#명령과-출력-위치), 2D 천체 사양의 `seed`, 3D 배치의 `--system-seed`, 표면의 `--body-seed`는 각각 따로 정해요.

## 작업을 다시 열거나 옮길 때

| 작업 | 편집을 계속하려면 |
|---|---|
| 3D 함선 | `.shipkit.json`은 선택값을 복원해요. 완성한 Studio 결과를 옮길 때는 `build.log`, 프로필 폴더와 텍스처가 있는 `seed-번호/` 전체를 보관하고 `fleet.json`을 여세요. |
| 함선 시트 | 시트와 같은 이름의 JSON 또는 장면을 열어요. 시트 재생에는 GLB가 필요 없어요. 다른 방향 수로 변환하거나 슬라이스를 만들 때는 **원본 GLB 다시 연결**로 이동한 원본을 지정하세요. |
| 천체 시트와 실시간 배경 | Studio가 저장한 `source.spec.json`을 유지하세요. CLI로 만들었다면 명령에 사용한 사양 파일을 보관해야 색과 레이어를 다시 편집할 수 있어요. |
| 2D 항성계 | 편집용 `system.json`과 천체 하위 폴더를 함께 옮기세요. [게임용 내보내기](../pixelplanets/README.md#최근-작업과-게임용-묶음)에는 편집용 파일 일부가 빠져요. |

**설정 저장**은 현재 입력을 기록하고 **게임용 묶음 내보내기**는 마지막으로 연 결과나 생성에 성공한 결과를 사용해요. 경로를 옮겼다면 **최근 작업 → 이동한 결과 찾기**에서 새 경로를 지정하세요. [최근 작업 기록](../shipkit/studio_results.py)은 `out/studio/recent.json`에 경로를 최대 40건 저장해요. 원본 파일은 따로 보관하세요.

## 문제를 추적할 때

| 증상 | 확인할 곳 |
|---|---|
| 작업 실패 또는 취소 | 생성은 `build.log`, 시점 재렌더는 `render.log`, [픽셀 작업](../shipkit/pixels/jobs.py)은 `pixel.log`를 확인해요. 자유 회전과 슬라이스는 `out/pixel/stack_logs/`에서 실패·취소 로그를 찾아요. 정상 완료를 확인한 뒤에는 해당 로그를 정리해요. |
| 같은 이름의 함선인데 비교가 안 됨 | [원본 판정](../shipkit/pixels/stack_source.py)은 GLB와 외부 이미지 내용을 확인해요. [전투 예제](../pixelplanets/examples/battle/battle.gd)의 **Tab** 비교는 장면 이름과 축척도 확인해요. |
| 축척만 바꿨는데 오래 걸림 | [캐시 검사](../shipkit/pixels/stack.py)에서 원본·세력·품질과 실제 복셀 해상도가 일치하는지 확인해요. 새 단면을 만들 때는 Node.js와 ply2d가 필요해요. |
| 회전 중 특정 부위가 사라짐 | [표시 영역 계산](../shipkit/pixels/stack_geometry.py), [게임용 장면 저장](../shipkit/pixels/stack_pack.py), [Godot 표시 코드](../pixelplanets/tools/ships/stack_sprite.gd) 순으로 확인해요. [회전·영역 검사](../pixelplanets/tools/tests/README.md)로 원본과 비교하세요. |
