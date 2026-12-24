# 30단계 · 비행 중 행성의 원근감

**한국어** · [English](30_planet_depth.en.md)

2026-12-23 · 구현과 PC 검수 완료 · [계획 목차](../README.md) · [천체 구현](../../backdrop/README.md)

기본 시험 비행에서 시작할 때 지구형 행성과 가스 행성의 화면 지름이 170px, 154px로 비슷했고 두 행성과 위성이 화면 위쪽에 모여 있었다. 가까운 행성은 크게, 먼 행성은 작게 보이도록 거리를 조절하고 함선의 진행 방향을 비웠다. 지표에 접근하면 구름의 높이, 해안선과 지평선의 색으로 고도를 가늠할 수 있게 했다.

## 진행 순서

| 단계 | 구현과 확인 기준 |
|---|---|
| [x] 30-1 · 구도 | [기본 배치와 씨앗 생성](../../backdrop/systems.py)을 함께 조정했다. 가까운 행성을 낮게 두고, 위성이 기체나 다른 천체를 가리는지 검사했다. |
| [x] 30-2 · 시차 | 행성·위성·소행성대의 3D 좌표를 사용한다. [카메라 이동 검사](../../tests/check_planet_depth.gd)에서 공전 시각과 시선 방향을 고정하고 500 m 이동 후 화면 좌표와 투영식의 차이가 0.01px 미만인지 확인했다. |
| [x] 30-3 · 구름 | [천체 셰이더](../../backdrop/celestial.gdshader)에서 지구형과 해양 행성의 구름층을 각각 반지름의 0.9%, 1.2% 위에 뒀다. 시선과 햇빛이 구름층을 통과하는 위치를 따로 구해 지표에 그림자를 드리운다. |
| [x] 30-4 · 지평선 | 시선이 대기를 통과하는 길이로 푸른 빛의 농도를 바꾸고 낮과 밤의 경계에는 따뜻한 빛을 섞었다. 카메라가 대기 안으로 들어가면 카메라까지의 거리로 제한한다. |
| [x] 30-5 · 지형 | 접근 시 기존 지도를 더 작은 간격으로 읽어 바위와 산지의 경사, 얕은 바다와 해안의 경계, 구름 내부의 결을 표현했다. 지형은 셰이더로 그리며 충돌 경계는 구형이다. |
| [x] 30-6 · 고리 | 적도면 위아래에 두께를 줬다. 가까이 가면 흩어진 입자와 빈 띠가 드러난다. 소행성대를 숨기고 고리를 정확히 옆에서 봐도 행성 바깥에 띠가 남는지 검사했다. |
| [x] 30-7 · 선체 | [반사광 계산](../../backdrop/sky_system.gd)에서 행성과 위성의 겉보기 면적, 밝은 면과 색을 하나의 보조광에 합쳤다. 같은 거리에서 낮·경계·밤 순으로 약해지는지 확인했다. |
| [x] 30-8 · 검수 | PC 세 렌더러의 비행 화면을 검사하고, 기본 항성계에서 네 장면의 프레임 시간을 전후 비교했다. 고리당 소행성 320개와 도트 최대 512단위는 유지했다. |

3D 예제와 벤치마크에서 공유하는 배경에 적용했다. 2D PixelPlanets 출력, 함선 생성과 전투 규칙은 유지했다. 기존에 내보낸 프로젝트는 그대로다. 새로 생성하면 같은 항성계 씨앗에도 새 배치가 적용되며, 이 버전에서 같은 씨앗을 반복하면 같은 결과를 얻는다. `system.json` 형식은 3을 유지한다.

## 비행 화면 비교

Godot 4.7.2의 Compatibility 렌더러, 1280×720, 기본 항성계와 `fighter_01`로 비교했다. 아래는 [배경 검사](../../tests/check_backdrop.gd)에서 저장한 원본 화면이다.

| 장면 | 변경 전 | 변경 후 |
|---|---|---|
| 출발 | ![이전 출발 화면](../samples/phase30_opening_before.png) | ![가까운 지구형 행성과 먼 가스 행성](../samples/phase30_opening.png) |
| 지평선 | ![이전 지평선](../samples/phase30_horizon_before.png) | ![구름과 그림자, 해안과 노을](../samples/phase30_horizon.png) |

[고리와 행성의 그림자](../samples/phase30_ring.png) · [고리 옆면](../samples/phase30_edge.png) · [mist 항성계](../samples/phase30_mist.png) · [Forward+의 낮 비행](../samples/phase30_day.png)

| 기본 배치 | 거리 | 반지름 | 화면 지름 전 → 후 | 옆으로 500 m 이동 시 화면 이동 전 → 후 |
|---|---:|---:|---:|---:|
| 지구형 | 12 km 유지 | 1.5 → 1.8 km | 170.4 → 218.0px | 28.2 → 29.9px |
| 가스 | 45 → 55 km | 5 km 유지 | 154.3 → 132.6px | 7.6 → 6.6px |

지름은 엔진이 계산한 `disc_px`로, 고리와 대기를 제외한다. 기본 위성은 약 3.17 km 궤도를 1,200초에 한 바퀴 돌고 약 36.7초와 636.7초에 각각 일식과 월식의 중심을 지난다. 지구형 행성의 새 반지름에 따른 전투기 감속 기준은 36 m이고 실제 정지 높이는 약 36.06 m였다.

## PC 측정

- [단위 검사](../../tests/test_backdrop.py)를 포함한 전체 210건을 통과했다. 씨앗 0~4,999의 배치와 궤도 검증도 통과했다. 함대 원점에서 정면을 볼 때 앞쪽 두 행성의 화면 지름 비는 1.45~2.22배, 횡이동에 따른 시차 비는 1.98~3.55배였다. 기본 항성계는 별도 고정 배치다.
- Compatibility에서 기본 배치와 `mist`, `5821`, `15`의 시차와 반사광을 확인했다. [기상](../../tests/check_weather.gd), [공전](../../tests/check_orbits.gd), [소행성대](../../tests/check_belt.gd), [씨앗별 구성](../../tests/check_system.gd), [25대 25 전투와 시험 비행 가시성](../../tests/check_visibility.gd) 검사도 통과했다.
- PC의 Forward+와 Mobile에서도 기본 배경과 원근감 검사를 통과했다. 모바일 기기에서의 성능과 표시 품질은 [실기 검증](../development_plan.md#실기-검증)에 남겨 둔다.

[측정 스크립트](../../tests/profile_planets.gd)는 Windows PC, Radeon 8060S, Compatibility, 1280×720에서 함선·효과·UI를 숨긴다. 각 장면을 24프레임 예열하고 120프레임의 표시 간격을 잰다. 출발 장면은 전체 배경을, 근접 장면은 해당 행성만 표시한다. 아래 수치는 전체 프레임 간격이며 GPU 셰이더 단독 비용은 분리하지 않았다.

변경 전후 각 3회 실행하고 두 번째 비교에서는 실행 순서를 바꿨다. 각 지표는 세 번의 측정 결과 중 중앙값이다. 출발 화면의 P95가 0.121 ms 늘고 지평선에서는 0.199 ms 줄었다. 측정마다 출발 화면 P95가 변경 전 8.494~8.838 ms, 변경 후 8.470~8.706 ms로 달라져 작은 차이를 일관된 성능 변화로 단정하기 어렵다.

| 장면 | 중앙값 전 → 후 (ms) | P95 전 → 후 (ms) |
|---|---:|---:|
| 출발 | 8.333 → 8.344 | 8.500 → 8.621 |
| 지구형 | 8.335 → 8.333 | 8.541 → 8.565 |
| 가스 | 8.332 → 8.338 | 8.661 → 8.570 |
| 지평선 | 8.340 → 8.331 | 8.741 → 8.542 |

## 재검사

저장소 루트에서 실행한다. 기존 `game` 묶음이 있으면 첫 번째 빌드를 생략하고 `--pack` 경로를 바꾼다. Godot 실행 파일 경로는 로컬 설치에 맞춘다.

```powershell
$py = '.\bpyenv\Scripts\python.exe'
$gd = (Get-ChildItem -LiteralPath out/tools/godot -Filter '*.exe' | Select-Object -First 1).FullName
$project = 'out/phase30/default'
& $py shipkit.py build --profile game --per-role 3 --out out/phase30
& $py shipkit.py proto --pack out/phase30/game --out $project --renderer gl_compatibility
& $gd --headless --path $project --import | Out-Host
& $py -m unittest discover -s tests -p test_backdrop.py
foreach ($test in 'check_planet_depth', 'check_backdrop', 'profile_planets') {
    $script = (Resolve-Path "tests/$test.gd").Path
    $shots = Join-Path (Get-Location) "out/phase30/default_$test"
    & $gd --path $project --resolution 1280x720 --rendering-method gl_compatibility --rendering-driver opengl3 --disable-vsync --audio-driver Dummy -s $script -- --flight=fighter_01 "--capture-dir=$shots" | Out-Host
}
```

다른 항성계는 `proto`에 `--system-seed mist`를 더해 별도 폴더에 생성하고 `check_planet_depth.gd`와 `check_system.gd`를 실행한다. `check_backdrop.gd`와 `profile_planets.gd`는 기본 항성계를 기준으로 한다.
