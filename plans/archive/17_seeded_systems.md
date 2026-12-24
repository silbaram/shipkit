# 17단계 · 씨앗 기반 항성계 생성

**한국어** · [English](17_seeded_systems.en.md)

2026-12-21 구현 및 PC 검사 완료 · [개발 계획](../development_plan.md) · [16단계 우주 배경](16_celestial_detail.md) · [천체 디자인 기준](../../design_system/05_celestial.md)

## 시험 비행

같은 함대를 다른 항성계에서 비교하려면 아래처럼 기존 `out/game`을 지정한다. 처음 함대를 생성한다면 `--pack out/game`을 생략한다.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py proto --pack out/game --out out/phase17/meridian --system-seed meridian
.\bpyenv\Scripts\python.exe shipkit.py proto --pack out/game --out out/phase17/paired --system-seed meridian --body-seed eclipse-17
```

Godot에서 각 폴더의 `project.godot`을 열고 F5로 실행한 뒤 전투기 시험 비행을 시작한다. **C**를 누르면 항성부터 행성과 위성을 차례로 바라본다. 화면에 대상 이름과 표면까지의 거리가 표시된다. 관찰 중에도 함선은 원래 방향으로 비행한다. **Space**로 멈춘 상태에서도 대상을 바꿀 수 있다. **V**로 추적 시점에 돌아가거나 마우스 가운데 버튼을 끌어 직접 둘러본다.

| 항성계 씨앗 | 항성 | 행성 순서 | 행성별 위성 수 | 고리가 있는 행성 |
|---|---|---|---|---|
| 생략 | 기존 청백색 | 가스, 지구형 | 0, 1 | 가스 |
| `meridian` | 황색 | 해양, 빙하, 사막 | 1, 1, 2 | 빙하 |
| `deneb` | 적색 | 용암, 가스 | 1, 1 | 가스 |
| `night` | 청백색 | 빙하, 해양 | 1, 2 | 빙하 |
| `mist` | 적색 | 지구형, 사막, 용암, 빙하, 해양 | 2, 1, 2, 2, 1 | 빙하, 해양 |

## 구현 범위

### 17-1 · 배치 데이터 분리

[systems.py](../../backdrop/systems.py)에서 생성한 `backdrop/system.json`을 시험 비행과 벤치마크가 같은 [sky_system.gd](../../backdrop/sky_system.gd)로 읽는다. 기본 배치는 기존 항성 150km, 가스 행성 45km, 지구형 행성 12km와 위성의 초기 위치 및 1,200초 공전 주기를 유지한다. 기존 외부 배경은 `--backdrop`으로 쓸 수 있다. 이때는 두 씨앗 옵션을 생략한다.

### 17-2 · 씨앗과 배치 검증

- `--system-seed`는 별도 난수 생성기로 항성과 행성의 종류, 크기, 방향, 고리, 위성 및 궤도를 정한다. 서로 다른 행성 2~5개를 뽑아 앞쪽 두 곳과 측후방에 배치한다.
- `--body-seed`는 표면 무늬와 소행성 배치를 정한다. `meridian`에 `--body-seed eclipse-17`을 더해도 배치 JSON과 하늘 앞면은 동일했고 표면 데이터 4장이 모두 바뀌었다. 함선 생성과 전투에 쓰는 씨앗은 독립적이다.
- 함대 출발점 반경 8km를 비워 두고, 고리와 소행성대 및 위성의 전체 공전 경로까지 포함해 다른 천체와의 겹침을 검사한다. 초기 검사에서 씨앗 `5821`의 위성 궤도가 출발 영역을 침범해 행성 거리 계산을 보정하고 회귀 검사에 추가했다.

### 17-3 · 항성과 행성 표현

항성의 적색(3,200K), 황색(5,700K), 청백색(9,800K)을 항성 표면과 빛무리, 함선과 행성 조명에 반영했다. [천체 셰이더](../../backdrop/celestial.gdshader)는 기존 지구형·가스 행성에 더해 빙하의 균열, 사막의 사구, 해양의 얕은 바다와 반사광, 용암의 발광부를 표현한다. 새 네 유형은 지구형 표면 데이터를 재사용한다.

### 17-4 · 위성과 고리

행성별 위성은 0~2개이며 첫 행성에는 최소 1개가 있다. 모행성 중심은 고정되고 위성은 지정된 기울기와 주기를 따라 원궤도를 돈다. 매 프레임 모든 위성의 위치를 먼저 계산해 두 위성의 그림자와 월식을 같은 시각에 그린다. 행성마다 고리의 유무와 폭, 색, 불투명도가 달라진다. 시험 비행의 접근 감속과 카메라 가림 방지를 새 천체에도 적용했다.

### 17-5 · 검사 결과

- Python 테스트 57개 통과. 추가로 문자열 씨앗 `0`부터 `49999`까지 5만 개의 배치 검사를 통과했다. 기본 배치와 `deneb`, `meridian`, `mist`에서 두 프로젝트가 만든 JSON이 각각 일치했다.
- [기본 배경 검사](../../tests/check_backdrop.gd)에서 기본 배치와 이전 정적 외부 배경을 확인했다. [항성계 검사](../../tests/check_system.gd)에서 위 표의 항성계 씨앗 4개와 표면을 변경한 `meridian`의 공전 주기, 식, 접근 거리, 시점 전환 및 일시 정지를 검사했다. 두 번째 위성 그림자를 같은 시각에 켜고 꺼서 실제 지표 밝기 차이를 확인했다.
- Windows의 Godot 4.7.2에서 Forward+로 검사했다. `meridian`은 같은 PC의 Mobile 및 OpenGL Compatibility에서도 통과했다. 모바일 실기 성능은 별도로 검증해야 한다.
- 25 대 25 자동 전투에서 16단계 기본 배치와 `mist`의 전투 시간, 승패, 잔존 함선, 무기별 명중·피해 기록이 같았다. `--auto --speed=8 --seed=3 --sky=1 --sky-speed=2`로 178초 후 Vanguard+Sovereign 6척이 남았다.

## PC 100척 측정

Windows, Radeon 8060S, Godot 4.7.2 Forward+ Vulkan, 1280×720, 수직 동기화와 MSAA 끔. 30종 100척, 광원 효과·태양 그림자·원거리 메시·우주 배경을 켰다. 구간별로 1초 예열 후 4초 측정했다. 표 순서대로 한 번, 역순으로 한 번 실행했다.

각 칸은 **평균 프레임 시간 / 95백분위 프레임 시간**이며 단위는 ms다. 두 실행에서 얻은 각 지표의 산술평균을 표시했다. 낮을수록 빠르다.

| 항성계 | 원거리 | 중거리 | 근거리 | 함대 내부 |
|---|---:|---:|---:|---:|
| 기본 배치 | 0.790 / 1.180 | 0.890 / 1.170 | 1.035 / 1.235 | 0.970 / 1.260 |
| `deneb` | 0.755 / 1.085 | 0.870 / 1.080 | 0.995 / 1.175 | 0.925 / 1.215 |
| `meridian` | 0.725 / 0.985 | 0.870 / 1.090 | 0.870 / 1.115 | 0.820 / 1.070 |
| `mist` | 0.695 / 0.995 | 1.030 / 1.265 | 0.985 / 1.365 | 0.895 / 1.205 |

천체가 14개인 `mist`는 근거리에서 기본 배치보다 95백분위가 0.130ms 길었다. 항성계마다 조명 방향과 화면에 들어오는 천체가 달라지고 측정 시간이 짧아 작은 차이만으로 성능 순위를 정하기 어렵다.

## 검사 재현

Godot 실행 파일이 PATH에 있고 위의 시험 비행 프로젝트와 `out/game` 함대가 준비된 경우 다음 명령으로 실행한다. 화면 비교는 실제 렌더러에서 수행한다.

```powershell
.\bpyenv\Scripts\python.exe -m unittest discover -s tests
.\bpyenv\Scripts\python.exe -c "from backdrop.systems import generate; all(generate(str(i)) for i in range(50000))"
$check = (Resolve-Path tests/check_system.gd).Path
$pics = Join-Path $PWD 'out/phase17/meridian_shots'
godot --headless --import --path out/phase17/meridian
godot --path out/phase17/meridian --resolution 1280x720 --script $check -- --flight=fighter_01 "--capture-dir=$pics"

.\bpyenv\Scripts\python.exe shipkit.py bench --pack out/game --out out/phase17/b_mist --system-seed mist
godot --headless --import --path out/phase17/b_mist
godot --path out/phase17/b_mist --resolution 1280x720 --disable-vsync -- --auto --count=100 --seconds=4 --warmup=1.0 --sky=1
```
