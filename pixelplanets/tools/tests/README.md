# 픽셀 제작 검수

**한국어** · [English](README.en.md)

저장소 루트에서 실행합니다. `$py`는 Python 실행 파일, `$env:GODOT`은 Godot 4 실행 파일입니다. [준비](../../README.md#준비)를 참고하세요. 화면이 필요한 검사에는 실제 렌더러를 사용합니다. Linux에서 디스플레이가 없으면 `xvfb-run -a`를 앞에 붙입니다.

## Studio와 CLI 통합 검사

Tk가 열리는 환경과 bpy, Godot 4, NumPy, Pillow가 필요합니다. [통합 검사](../../../tests/check_studio_workflow.py)는 독립된 작업 폴더에서 Studio를 실행합니다. 검사마다 `out/Studio 검증 …/`에 파일을 남기며 첫 줄에 전체 경로가 표시됩니다.

```powershell
& $py -m unittest discover -s tests
& $py tests/check_studio_workflow.py
```

1. 전투기 씨앗 0과 1의 상면을 비교한 뒤 좌우를 교체합니다. 씨앗 0의 설정을 저장하고 Studio를 다시 열어 생성한 GLB가 일치하는지 검사합니다.
2. 같은 GLB의 상면 16방향·사선 32방향 시트, 별·행성·위성의 항성계, 천체 12종의 64 px·4프레임 시트, 자전을 멈춘 실시간 배경을 만듭니다. CLI 출력과 파일 목록 및 내용을 대조합니다. Studio의 입력 사본과 로그는 제외합니다.
3. 최근 작업에서 네 종류의 2D 결과를 추가 렌더 없이 복원합니다. 내보낸 함선과 항성계만 들어 있는 새 프로젝트에서 [Godot 검사](studio_check.gd)가 함선의 90° 방향과 행성·위성 위치를 확인합니다. `STUDIO OK 122 positions`와 최대 오차가 표시됩니다.
4. [실시간 행성 미리보기 검사](preview_planet_check.gd)는 실제 그래픽 장치로 120초·정지·−120초 주기를 재생합니다. 30초 뒤의 회전값과 화면 변화를 대조하고 실제 크기·화면 맞춤·일시정지·재개를 확인합니다. 작업 폴더에 `preview_120.png`, `preview_0.png`, `preview_-120.png`를 남깁니다.
5. 같은 세 결과로 새 프로젝트를 각각 만들어 이동합니다. Studio를 종료한 상태에서 다시 렌더한 `example_*.png`와 미리보기 PNG가 일치해야 합니다.

### Studio 장면과 게임 갱신

아래 검사에는 앞에서 만든 Studio 검증 폴더와 `compare` 모드의 전투 예제가 필요합니다. 예제는 임시 폴더로 복사합니다. 기존 게임은 변경하지 않습니다.

```powershell
$work = (Get-ChildItem out -Directory -Filter 'Studio 검증 *' | Sort-Object CreationTime -Descending | Select-Object -First 1).FullName
& $py tests/check_studio_scene.py $work out/battle_compare
```

[장면 통합 검사](../../../tests/check_studio_scene.py)는 [Godot 검사](scene_check.gd)로 실시간 행성 2개, 항성계, 천체 시트, 슬라이스, 사선·상면 시트를 확인합니다. 전투 예제 사본에 최초 한 번만 장면을 배치한 후 1234 → 1235 → 같은 결과 → 1234로 복구할 때마다 다시 실행합니다. [Tab 비교](stack_game_check.gd)는 화면을 대조할 때 추가 행성의 시계를 잠시 고정합니다. 검증 폴더 아래 `게임 장면 …/`에 캡처를 남깁니다.

[장면 단위 검사](../../../tests/test_studio_scene.py)는 Godot 없이 설정 저장 실패, 원본 이동, 준비 취소, 외부 변경, 적용 중 기록 실패와 직전 버전 복구를 검사합니다.

버튼과 파일 선택을 자동화한 검사입니다. [실제 첫 사용 관찰](../../../plans/24_studio_ux.md#첫-사용-관찰표)에는 처음 쓰는 사람의 수행 결과를 따로 기록합니다.

## 사양과 변환 검사

```powershell
& $py -m unittest discover -s tests -p test_pixels.py
& $py shipkit.py pixel ships out/game --out out/pixel/fleet
& $py tests/check_pixel_pack.py out/game out/pixel/fleet
```

[사양 검사](../../../tests/test_pixels.py)는 별도 Godot 설치 없이 실행할 수 있습니다. [함선 검사](../../../tests/check_pixel_pack.py)는 GLB에서 모델 중심과 소켓을 다시 계산하고 시트의 크기, 잘림, 빈 칸, 노멀맵의 알파, 발광 범위를 확인합니다.

### 사선 좌표와 자유 회전

기본 30척 묶음과 위에서 만든 상면 시트를 사용합니다. 마지막 명령은 [ply2d 설치](../../README.md#자유-회전과-게임용-시트) 후 실행하세요. 새 검사 폴더를 지정하세요.

```powershell
& $py shipkit.py pixel ships out/game --projection oblique --out out/pixel/oblique
& $py tests/check_pixel_pack.py out/game out/pixel/oblique
& $py tests/check_ship_views.py out/game out/pixel/fleet out/pixel/oblique out/ship_views --studio
```

마지막 검사는 원본 모델과 텍스처 해시, 중심, 소켓, 방향별 표시 각도를 `samples.json`에 저장합니다. 대표 5척의 단면을 캐시하고 회전과 게임 시트 전환을 촬영합니다. `profile.log`의 각 행에는 방식, 시나리오, 회차, 첫 화면까지의 시간(ms), 프레임 간격 중앙값과 95백분위(µs), 그리기 호출 중앙값, 텍스처 메모리 증가량(바이트)이 기록됩니다.

[Studio 반복 검사](../../../tests/check_stack_stability.py)는 임시 폴더에 상면·사선 시트를 만든 뒤 실제 작업 프로세스를 통해 [검사용 미리보기](stack_cycle_check.gd)를 실행합니다. 회전 각도가 1°씩 이어지는지, 작업 종료 후 타이머·이미지·완료된 작업 객체가 누적되는지 확인합니다. 축척 세 가지를 번갈아 사용하며 첫 회부터 다섯 회마다 게임용 묶음도 저장합니다. 아래 명령은 미리보기를 자동으로 닫으므로 직접 조작할 필요가 없습니다.

```powershell
& $py tests/check_stack_stability.py out/game/fighter_02.glb --cycles 30
```

[전투 예제](../../examples/battle/make.sh)를 사선으로 만들고 Godot에서 한 번 가져온 뒤 `ships_check.gd`와 `ship_light_check.gd`를 실행하세요. 조명 검사에는 화면을 그릴 수 있는 렌더러가 필요합니다.

```powershell
& $env:GODOT --headless --path $game -s (Resolve-Path pixelplanets/tools/tests/ships_check.gd)
& $env:GODOT --path $game --rendering-method gl_compatibility -s (Resolve-Path pixelplanets/tools/tests/ship_light_check.gd)
```

### 슬라이스 조명과 전투 비교

`--studio`는 한글과 공백이 있는 경로에서 Studio와 CLI가 저장한 슬라이스 파일을 대조하고, 내보내기 전의 사선 시트와 표시 칸이 유지되는지 확인합니다. 아래 명령은 별도로 조명 방향과 발광을 검사하고, 같은 GLB에서 만든 슬라이스와 사선 32방향의 소켓 위치를 비교합니다. 마지막 검사는 같은 시점에서 **Tab**을 두 번 눌러 선체가 원래 픽셀로 돌아오는지 확인합니다.

```powershell
& $env:GODOT --path pixelplanets --rendering-method gl_compatibility -s res://tools/tests/stack_light_check.gd
$game = 'out/battle_compare_30'
& $py pixelplanets/examples/battle/make.py out/game $game compare
& $env:GODOT --headless --path $game --import
& $env:GODOT --path $game --rendering-method gl_compatibility -s (Resolve-Path pixelplanets/tools/tests/stack_game_check.gd) -- (Resolve-Path out/ship_views)
& $env:GODOT --path $game --rendering-method gl_compatibility -s (Resolve-Path pixelplanets/tools/tests/stack_regions_check.gd)
& $env:GODOT --path $game --rendering-method gl_compatibility --disable-vsync -s (Resolve-Path pixelplanets/tools/tests/stack_fleet_check.gd)
```

마지막 두 검사는 새로 내보낸 기본 30척 묶음으로 실행합니다. `stack_regions_check.gd`는 각 함선을 27개 각도에서 정지 1·2·4배와 이동 0.25·0.5·0.83·1.2·1.73·2.49배로 그립니다. 이동할 때는 각도에 0.31°를 더하고 중심을 픽셀 사이로 옮깁니다. 7,290장 모두 원래 층별 사각형과 분할 메시의 색 및 투명도가 일치해야 하며 빈 화면은 실패로 처리합니다. `stack_fleet_check.gd`는 세 세력의 전투기를 225~315°까지 1° 간격으로 돌리고 1·2·4배에서 엔진마다 발광을 확인합니다. 피격색·반투명·숨김·복원 후 픽셀을 검사하고, 50척과 100척의 공유 메시 수와 그리기 호출, 프레임 간격을 기록합니다. [28단계 측정 결과](../../../plans/archive/28_refinement.md#함대-성능)를 참고하세요.

`stack_regions_check.gd`는 같은 텍스처를 쓰는 장면을 함께 열어 분할 정보가 없는 장면의 정점 수와 축척을 바꾼 장면의 경계 상자도 확인합니다. 설정이 같은 복제본은 메시를 계속 공유하고 다른 축척의 마지막 인스턴스를 해제하면 해당 메시도 해제되어야 합니다.

미리보기의 회전 안정성은 표준 품질 0.3m/px 전투기에서 확인합니다. 아래 검사는 0°와 360°가 일치하는지 확인하고 1°마다 불투명도 합계의 차이를 기록합니다. 이어서 실제 창에 축소한 뒤 어두운 배경에서 방향광을 끄고 노즐의 밝기를 확인합니다. `RESOLVED` 결과에서 세 전투기 합계는 정지 3개 배율 2,184건, 이동 8개 배율 5,824건이며 어두운 노즐은 양쪽 모두 0개여야 합니다.

```powershell
foreach ($name in 'fighter_01', 'fighter_02', 'fighter_03') {
    $cache = "out/ship_views/turn_$name-$([guid]::NewGuid())"
    & $py shipkit.py pixel stack "out/game/$name.glb" --out $cache --mpp 0.3
    if ($LASTEXITCODE) { throw "Failed to build $name" }
    $manifest = Get-ChildItem -LiteralPath $cache -Recurse -Filter stack.json | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    & $env:GODOT --path pixelplanets --rendering-method gl_compatibility --disable-vsync -s res://tools/tests/stack_turn_check.gd -- $manifest.FullName 0 $name
    if ($LASTEXITCODE) { throw "Failed to rotate $name" }
}
```

## 편집기와 프레임

새 출력 폴더를 사용하세요. `editor_check.gd`는 12종 전환, 색상 변경과 복원, PNG·GIF·시트 저장, 내보내기 취소와 소행성 시작 각도를 검사합니다. 기존 크레딧 파일 두 개를 보존하고 번호를 붙인 새 고지를 반복 저장 시 재사용하는지도 확인합니다. 각 종류의 저장 설정을 모은 `editor-check.json`은 아래 명령으로 다시 검증합니다. `test_sheet.gd`는 실제 편집기의 32칸 시트와 288개 기준 프레임을 생성합니다.

```powershell
$target = New-Item -ItemType Directory out/pixel/test -Force
$earth = (Resolve-Path pixelplanets/examples/system/earth.json).Path
& $env:GODOT --headless --path pixelplanets --import
& $env:GODOT --path pixelplanets -s res://tools/tests/editor_check.gd -- $target.FullName $earth
& $py shipkit.py pixel validate "$target/planet.spec.json"
foreach ($action in 'apply', 'cancel', 'close') {
    $folder = New-Item -ItemType Directory -Path (Join-Path $target.FullName "$action-$([guid]::NewGuid())")
    & $env:GODOT --path pixelplanets -s res://tools/tests/editor_check.gd -- $folder.FullName $earth --studio $action
    if ($LASTEXITCODE) { throw "Studio editor check failed ($action)" }
    if ($action -eq 'apply') { & $py shipkit.py pixel validate "$($folder.FullName)/studio-apply.json" }
}
@'
import json, sys, shipkit
from pathlib import Path
from pixels import spec

items = json.loads(Path(sys.argv[1]).read_text('utf8'))
assert {s['type'] for s in items} == set(spec.CATALOG)
for item in items:
    spec.check(item)
'@ | & $py - "$target/editor-check.json"
$ref = New-Item -ItemType Directory out/pixel/reference -Force
& $env:GODOT --path pixelplanets -s res://tools/tests/test_sheet.gd -- $ref.FullName $earth
& $py pixelplanets/tools/tests/match.py $ref.FullName
```

같은 환경에서 지구형 예제의 일치 번호는 0, 9, 18 순서로 증가합니다. `lit_test.gd`의 인수는 스크립트 첫머리에 있습니다. 같은 시트를 노멀맵 사용과 미사용으로 나누어 광원이 움직이는 48개 프레임을 비교합니다.

## 새 게임에서 실행

[전투 예제](../../examples/battle/make.sh)로 만든 게임의 루트를 `$game`으로 정합니다. 그 안에 `pixel system`으로 만든 항성계를 `systems/sol`, 지구형·고리 행성 묶음을 `planets/earth`·`planets/ringed`에 두고 `--headless --import`를 먼저 실행합니다. 원본의 예제와 같은 이름을 사용합니다. 외부 검사 스크립트는 절대 경로로 넘길 수 있습니다.

```powershell
& $env:GODOT --path $game --headless --import
& $env:GODOT --path $game --headless -s (Resolve-Path pixelplanets/tools/tests/ships_check.gd).Path
& $env:GODOT --path $game --fixed-fps 60 -s (Resolve-Path pixelplanets/tools/tests/bundle_check.gd).Path
```

- `ships_check.gd`는 `fleet/ships.json`의 모든 장면을 열고 각 방향에서 칸과 소켓 좌표 회전을 확인합니다.
- `bundle_check.gd`는 시트 재생과 확대율별 해상도를 확인합니다. 같은 시트를 사용하는 중에도 지름을 60에서 75로 바꾸면 화면 크기가 따라오는지 자동 선택을 켜고 끈 상태에서 각각 검사합니다.
- `system_check.gd`는 항성계 공전, `battle_check.gd`는 실시간 배경과 함선 비행을 60장씩 저장합니다. 두 검사는 같은 `frames/`에 쓰므로 결과를 따로 보관하세요.
