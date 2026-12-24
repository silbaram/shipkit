# 18단계 · 행성 지형과 위성

**한국어** · [English](18_planet_terrain.en.md)

2026-12-21 · 18-1~18-9 구현 및 PC 검증 완료 · [개발 계획](../development_plan.md) · [17단계](17_seeded_systems.md) · [천체 디자인 기준](../../design_system/05_celestial.md)

## 시험 비행

기존 함대가 `out/game`에 있을 때 아래 명령으로 비교한다. 새 함대를 만들려면 `--pack out/game`을 생략한다. 각 프로젝트에서 F5를 누른 뒤 전투기 시험 비행을 선택한다. **C**로 다음 천체를 추적하고 **O**로 근접 관찰을 연다. **V**로 이전 시점으로 돌아오고 **Space**로 일시 정지와 재개를 조작한다.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py proto --pack out/game --system-seed meridian --out out/phase18/meridian
.\bpyenv\Scripts\python.exe shipkit.py proto --pack out/game --system-seed meridian --body-seed eclipse-17 --out out/phase18/paired
.\bpyenv\Scripts\python.exe shipkit.py proto --pack out/game --system-seed deneb --out out/phase18/deneb
```

| 씨앗 | 볼 곳 |
|---|---|
| `meridian` | 해양의 섬 무리, 빙하의 균열, 사막의 협곡과 위성 세 유형 |
| `deneb` | 용암 행성의 발광부와 고리가 있는 가스 행성 |
| `mist` | 행성 5개, 서로 다른 충돌구 지도를 가진 위성 8개 |
| `0`, `15` | 이전에 출발점에서 모행성 뒤로 가려졌던 위성과 전투기 주변 여백 |

## 18-1 · 전용 지형

[표면 생성기](../../backdrop/surfaces.py)는 종류별 난수 흐름을 사용해 구면 위에서 지형을 만든다. [셰이더](../../backdrop/celestial.gdshader)에서 같은 지형을 거리와 조명에 맞게 표시한다.

- 빙하는 얼음판 경계의 파인 틈과 가장자리 융기, 눈을 구분한다.
- 사막은 고도에 따라 층이 달라지는 지형에 협곡을 파고, 바람을 따라 굽은 사구를 만든다.
- 해양은 해저 산맥의 높은 봉우리가 섬 무리를 이루고 수심에 따라 물빛과 포말이 바뀐다.
- 용암은 현무암 지대의 균열과 저지대에 열이 모인다. 밤과 식 중에도 발광부가 남는다.

## 18-2 · 위성 3종

암석형은 작은 충돌구가 많고, 얼음형은 파란 틈과 서리 반사광이 보이고, 화산형은 용암이 빛난다. 종류별 4장씩 총 12장의 512×256 수치 지도 중 한 항성계 안에서 중복 없이 선택한다. 위성이 3개 이상이면 세 유형이 모두 등장한다. 관찰 화면에서 모행성 이름과 위성 번호 옆에 유형을 표시한다.

기본 지도를 사용하면 기존 함대로 새 항성계를 만들 때 NumPy가 필요 없다. `--body-seed`를 주면 기본 4장과 선택된 추가 지도를 다시 만든다. `meridian`에서 표면 씨앗만 바꾸면 하늘 6면과 배치 JSON은 동일하고 표면 지도 11장이 달라지는 것을 확인했다. 새 배치로 같은 프로젝트를 갱신하면 쓰지 않는 추가 지도와 해당 가져오기 설정을 정리한다.

## 18-3 · 출발 구도

[배치 생성기](../../backdrop/systems.py)는 출발점 좌우의 행성 중 한쪽을 크게 배치하고 높이와 거리를 바꾼다. 기체와 양 날개가 차지하는 각도를 근사해 여백을 둔다. 위성은 기존 공전면에서 양방향으로 15도씩 시작 각도를 탐색한다. 이때 고리 바깥 반경을 포함하고, 여백을 확보하기 어려우면 후보 중 여백이 가장 큰 각도를 고른다. 출발 후에는 원래 공전 속도로 움직여 식이 일어난다.

`--system-seed`를 생략하면 기존 기본 배치인 형식 1을 쓴다. 새로 생성한 씨앗 기반 항성계는 형식 2다. 17단계와 같은 씨앗의 항성, 행성 종류, 고리 유무와 위성 수를 유지하며 위치·크기·궤도는 달라질 수 있다. 이전 구도를 보존하려면 별도 출력 폴더로 생성한다.

| 문자열 씨앗 0~999, 출발점에서의 계산 | 17단계 | 18단계 |
|---|---:|---:|
| 모행성 뒤에 완전히 숨은 위성이 있는 항성계 | 63 | 0 |
| 두 천체의 원반이 일부라도 겹친 항성계 | 247 | 0 |
| 앞쪽 두 행성의 큰 쪽과 작은 쪽의 반지름/거리 비율을 비교한 중앙값 | 1.07배 | 1.62배 |

정수 0~49,999를 문자열로 바꿔 생성한 5만 개 모두 출발점의 천체 원반, 기체 여백, 반경 8km 출발 영역과 전체 공전 궤도 간격 검사를 통과했다. 원반 통계는 출발점에서 본 구의 각반지름으로 계산했다. 고리와 대기광, 이후 이동 시점은 이 통계에서 제외한다.

## 18-4 · 항성 활동

시험 비행에서 **C**를 한 번 누르면 항성을 바라본다. `meridian`은 황색, `deneb`은 적색, 기본 배치는 청백색이다. 출발점에서 보이는 항성은 작다. 아래 검사 명령으로 중심에서 반지름의 2.8배 떨어진 위치의 0초, 12초, 32초 화면을 저장할 수 있다.

- 표면 씨앗에 따라 활성 영역 12곳의 경도와 위도, 방향, 크기, 분출 시점이 정해진다. 짙은 흑점 둘레에 옅은 반그림자와 작은 흑점이 나타난다. 행성 배치와 전투에 사용하는 난수에는 영향을 주지 않는다.
- [광구](../../backdrop/celestial.gdshader)와 [홍염](../../backdrop/prominence.gdshader)은 [같은 활성 영역](../../backdrop/stellar.gdshaderinc)을 사용한다. 홍염은 가닥 3개씩을 한 메시로 그린다. 양 끝은 고정되고 가운데가 솟아오른다. 항성 뒤에 가려지는 부분을 구와 시선의 교차로 판정한다.
- 코로나의 빛줄기는 광구의 위치와 분출 강도에 따라 달라진다. 자전은 210초, 활동 전체 반복은 840초다. 천체 속도와 일시 정지가 모두 적용된다. 화면 지름 48픽셀 이하는 홍염 메시를 생략하고 148픽셀까지 서서히 밝힌다. 전투 중 함선 조명은 기존 값을 유지한다.
- [항성 검사](../../tests/check_stellar.gd)에서 홍염 메시와 활성 영역을 차례로 끄며 원반 내부의 흑점과 외부의 홍염·코로나를 비교했다. 일시 정지, 2배속, 초기화, 180도 회전, 840초 주기 경계를 검사했다. 세 색온도와 다른 표면 씨앗이 통과했다. PC의 Mobile과 OpenGL Compatibility에서도 `meridian` 검사를 통과했다.
- Python 테스트 60개, 기존 기본·정적 배경 검사와 항성계 검사를 통과했다. 벤치마크 9의 기본 배치에서 Radeon 8060S, Forward+ Vulkan, 1280×720, 100척으로 구간별 1초 예열 후 4초씩 한 번 측정했다. 평균 프레임 시간은 원거리 0.68ms, 중거리 0.78ms, 근거리 0.88ms, 함대 내부 0.81ms였다. 모바일 기기와 항성 근접 전용 성능은 별도 검증 대상이다.

## 18-5 · 행성 기상 변화

기본 배치에서는 지구형과 가스 행성을, `meridian`에서는 해양·빙하·사막 행성을 관찰한다. 시작 화면의 **번개**를 해제하면 다른 효과는 그대로 유지된다. Godot 실행 시 `--` 뒤에 `--lightning=0`을 붙여도 된다.

- [기상 셰이더](../../backdrop/weather.gdshaderinc)는 표면 씨앗과 행성 종류로 정한 위치와 시차를 사용한다. 기존 지형과 구름 지도를 공유한다. 천체 시계를 멈추거나 속도를 변경하면 기상에도 적용된다.
- 지구형과 해양 행성에서 태풍은 구름과 함께 이동한다. 중심 아래의 지형이 높아지면 태풍과 그림자가 옅어진다. 태풍의 눈 주변과 가스 행성의 큰 폭풍에 번개가 친다. 기본 설정에서 화면 지름 96픽셀 이하는 번개를 생략한다.
- 사막에는 바람에 흩어지는 모래와 굽은 먼지 전선이 협곡 위를 지난다. 지구형과 빙하 행성은 밤의 고위도에 녹색과 보라색 오로라가 흐른다.
- [기상 검사](../../tests/check_weather.gd)는 같은 시각에 각 효과를 켜고 끈 화면을 비교한다. 기상 자체의 움직임, 정지, 2배속, 시각 복원, 자전 네 바퀴의 경계와 원거리 번개 생략을 확인했다. 주기 비교 시 위성의 그림자와 소행성 공전은 분리했다.
- Windows Godot 4.7.2 Forward+에서 기본 배치, `meridian`, 표면 씨앗만 바꾼 `paired`, `mist`와 이전 정적 배경을 확인했다. PC Mobile 및 OpenGL Compatibility에서도 `meridian`을 확인했다. Python 테스트 60개와 기존 배경·항성계·항성 검사도 통과했다.
- 벤치마크 10의 기본 배치에서 Radeon 8060S, Forward+ Vulkan, 1280×720, 30종 100척, 수직 동기화와 MSAA를 끄고 구간별 1초 예열 후 4초씩 한 번 측정했다. 평균 프레임 시간은 원거리 0.66ms, 중거리 0.81ms, 근거리 0.87ms, 함대 내부 0.81ms였다. 모바일 실기와 행성 근접 촬영의 성능은 별도 검증 대상이다.

## 18-6 · 소행성대

기본 배치의 가스 행성과 `meridian`의 빙하 행성에서 고리 바깥의 소행성대를 비교한다. `mist`에서는 빙하와 해양 행성의 소행성대를 한 항성계에서 볼 수 있다.

- [행성별 배치](../../backdrop/sky_body.gd)는 기존의 소행성 320개를 하나의 `MultiMesh`로 유지한다. 안쪽·가운데·바깥쪽 궤도의 공전 주기는 840초, 960초, 1,080초다. 공전과 자전은 천체 속도와 일시 정지를 따른다. 고리와 소행성에는 클릭과 충돌 판정이 없다.
- [소행성](../../backdrop/asteroid.gdshader)의 광맥과 균열, 충돌구는 돌과 함께 회전한다. 기본 가스 행성에서는 암석 178개, 금속 89개, 얼음 53개를 확인했다. `meridian`의 빙하 행성에서는 각각 64개, 78개, 178개다. 표면 씨앗에 따라 달라지며 18-5와 같은 씨앗을 써도 소행성 위치는 바뀐다.
- [먼지 띠](../../backdrop/belt_dust.gdshader)는 평면 한 장에 그리고 궤도별로 돌이 모인 구간을 강조한다. 화면 지름 96픽셀 이하는 생략한다. 돌과 먼지는 같은 [행성 가림과 반그림자 계산](../../backdrop/belt.gdshaderinc)을 사용한다.
- [소행성대 검사](../../tests/check_belt.gd)로 세 궤도의 위치, 반지름 2.65배 이내의 배치, 재질별 자전, 일시 정지, 2배속, 960초 경계, 세 주기가 일치하는 60,480초 후의 재현, 광원 방향에 따른 그림자, 먼지와 원거리 생략을 확인했다. 기본 배치, `meridian`, `paired`, `mist`, 정적 배경과 PC의 Mobile·OpenGL Compatibility 검사가 통과했다. Python 테스트 60개와 배경·항성계·항성·기상 검사도 통과했다.

### 소행성대 적용 전후 PC 100척 비교

벤치마크 11을 처음 한 번 실행했을 때 구간별 평균은 0.93~1.60ms였다. 이전 버전의 과거 기록과 실행 환경이 달랐을 가능성이 있어 벤치마크 10→11→11→10 순서로 다시 측정했다. Windows Godot 4.7.2, Radeon 8060S, Vulkan Forward+, 1280×720, 기본 배치, 30종 100척, 수직 동기화·MSAA 끔, 구간별 예열 1초와 측정 4초다. 표의 각 칸은 두 회차의 평균 프레임 시간과 95백분위 프레임 시간을 각각 산술평균한 값이다. 단위는 ms다.

| 단계 | 원거리 | 중거리 | 근거리 | 함대 내부 | 비디오 메모리 |
|---|---:|---:|---:|---:|---:|
| 18-5 | 0.775 / 1.125 | 0.885 / 1.175 | 1.040 / 1.265 | 0.895 / 1.220 | 216 MB |
| 18-6 | 0.795 / 1.075 | 0.950 / 1.230 | 1.095 / 1.405 | 0.890 / 1.130 | 216 MB |

구간별 평균 차이는 −0.005~+0.065ms였다. 이전 버전의 근거리 평균도 회차에 따라 1.14ms와 0.94ms로 차이가 있었다. 이 결과만으로 변경에 따른 고정 비용을 판단하기 어렵다. 소행성 근접 비행 성능과 모바일 기기 검증은 별도다.

## 18-7 · 행성 공전

시험 비행에서 **C**를 눌러 행성을 선택하면 표면까지의 거리와 공전 주기를 확인할 수 있다. 시작 화면의 **행성 공전**을 해제하거나 Godot의 `--` 뒤에 `--planet-orbits=0`을 붙이면 행성은 출발 위치를 유지한다. 이때도 위성, 소행성, 자전과 기상은 천체 시계를 따라 움직인다.

| 배치 | 행성 | 공전 주기 |
|---|---|---:|
| 기본 | 지구형, 가스 | 110,699초 · 약 30.7시간 |
| `meridian` | 해양 | 84,805초 · 약 23.6시간 |
| `meridian` | 빙하, 사막 | 110,550초 · 약 30.7시간 |

- [생성기](../../backdrop/systems.py)는 기존 출발 위치를 유지하고 각 행성에 원궤도의 축과 주기를 기록한다. `system.json` 형식은 3이다. 위성과 소행성대를 포함한 거리 범위가 겹치는 행성끼리는 같은 주기를 사용하며, 출발 위치와 공전축으로 서로의 간격을 확보한다. 게임용 원궤도 모델이다.
- 함대 출발 반경 8km와 행성 사이의 간격은 전체 주기에서 검증한다. 주기가 다른 행성은 항성 중심 공전 반지름의 차이로 간격을 보장한다. 주기가 같으면 두 행성의 상대 위치를 두 벡터의 사인·코사인 합으로 나타내고 거리의 최솟값을 계산한다. 기본 배치와 문자열 씨앗 0~49,999가 통과했다.
- [천체 시계](../../backdrop/sky_system.gd)는 매 시점에 행성부터 이동한 뒤 위성의 궤도면을 항성 방향에 맞춘다. 고리 기울기와 자전축은 세계 좌표계에 고정한다. 그 다음 모든 천체의 조명과 그림자를 갱신한다. 비행에서는 접근 감속과 관찰 카메라에 같은 시점의 위치를 쓴다.
- [Godot 검사](../../tests/check_orbits.gd)에서 4분의 1 주기, 반 주기, 한 바퀴와 104.25바퀴의 위치, 조명과 고리, 위성 거리, 일시 정지와 배속, 접근 여백과 카메라 추적을 확인했다. 기본 배치, `meridian`, `mist`, `paired`, 정적 배경과 명령줄 고정 옵션을 검증했다. PC Mobile·OpenGL Compatibility에서는 `meridian`을 검사했다. Python 테스트 62개와 기존 배경·항성계·항성·기상·소행성대 검사도 통과했다.
- 벤치마크 12의 기본 배치에서 Windows Godot 4.7.2, Radeon 8060S, Vulkan Forward+, 1280×720, 30종 100척, 수직 동기화와 MSAA 끔, 구간별 예열 1초와 측정 4초로 한 번 실행했다. 평균 프레임 시간은 원거리 0.74ms, 중거리 0.87ms, 근거리 1.03ms, 함대 내부 0.86ms였다. 모바일 실기는 별도 검증 대상이다.

## 18-8 · 천체 관찰 편의성

시험 비행에서 **O**로 [근접 관찰](../../godot/prototype/observatory.gd)을 열고 **M**으로 항성계 지도를 전환한다. 왼쪽 목록은 위성을 모행성 아래에 묶고 재질과 번호를 표시한다. 지도에서는 항성·행성 표식이나 이름표를 누르면 근접 화면으로 이동한다. [전체 조작법](../../docs/08_godot_projects.md#천체-관찰)을 참고한다.

- 비행 중 **C**와 **Shift+C**는 함선에서 다음·이전 천체를 추적한다. 근접 관찰에서는 별도 카메라가 추적 대상이나 마지막으로 본 천체를 비춘다. 다른 천체의 모습은 숨겨도 식과 그림자는 같은 천체 시각을 사용한다.
- 근접 화면은 1·5·10·30·60배속, 지도는 1·10·60·600·3,600배속을 제공한다. 두 화면은 같은 미리보기 시각을 공유하고 배속은 각각 기억한다. 1배속을 넘으면 번개를 숨긴다. 행성 공전이 꺼져 있으면 궤도선도 그리지 않는다.
- **V**, **O**, **Esc**로 닫으면 비행 시각, 천체 위치, 카메라, 일시 정지와 번개 설정을 복원한다. 관찰 중 누른 사격 버튼은 놓은 뒤 다시 눌러야 발사된다.
- 960×540, 1,024×768, 1,280×720, 1,600×720, 1,920×1,080에서 목록과 버튼 동작을 확인했다. 왼쪽 버튼을 누른 채 복귀해도 사격하지 않고, 놓았다 다시 누르면 발사되는지 검사했다.
- [관찰 검사](../../tests/check_observation.gd)에서 마우스와 키 입력으로 대상 선택, 목록 스크롤, 낮·밤·극지, 확대·회전, 화면 숨김, 움직이는 지도 표식 선택, 2시간 미리보기와 비행 복귀를 확인했다. 기본 배치, `meridian`, `mist`, `paired`, 공전·번개 끔과 천체 속도 0, 정적 배경, 배경 끔, 자동 비행을 검사했다. Windows Godot 4.7.2에서 Forward+와 PC의 Mobile·OpenGL Compatibility 렌더러를 사용했다. Python 테스트 62개와 기존 배경·항성계·항성·기상·소행성대·공전 검사도 통과했다. 모바일 실기는 남아 있다.

## 18-1~18-3 검사와 성능

- Python 단위 테스트 60개가 통과했다. [표면 및 배치 테스트](../../tests/test_backdrop.py)는 씨앗 재현, 경도 경계, 협곡과 지형 높이, 위성 지도 중복, 출발 각도와 패키지 갱신을 검사한다.
- Windows Godot 4.7.2 Forward+에서 위 예시와 `night`, 다른 표면의 `meridian`, 기본 배치 및 이전 외부 배경을 확인했다. [항성계 검사](../../tests/check_system.gd)는 로드된 지도, 위성 유형, 실제 위치, 관찰 시점, 궤도, 식과 접근 감속을 확인한다. `meridian`은 PC Mobile 및 OpenGL Compatibility에서도 통과했다. 모바일 실기 검증은 남아 있다.
- 17단계와 같은 `mist` 자동 전투에서 178초 후 Vanguard+Sovereign 6척이 생존했다. 무기별 사격·명중·피해와 최종 함선 상태가 일치했다.
- 생성된 배경의 원본 파일 합계는 기본 7.31MiB, `meridian` 12.15MiB, `mist` 14.70MiB다. Godot의 가져오기 캐시와 설정, UID는 제외했다.

### PC 100척 비교

같은 PC에서 `mist`를 17→18→18→17 순서로 측정했다. Godot 4.7.2, Radeon 8060S, Vulkan Forward+, 1280×720, 30종 100척, 각 구간 예열 1초와 측정 4초, 수직 동기화·MSAA 끔. 각 칸은 두 실행의 평균 프레임 시간 / 95백분위 프레임 시간을 각각 산술평균한 값이다. 단위는 ms다.

| 단계 | 원거리 | 중거리 | 근거리 | 함대 내부 | 비디오 메모리 |
|---|---:|---:|---:|---:|---:|
| 17 | 0.830 / 1.115 | 1.100 / 1.620 | 1.120 / 1.440 | 1.050 / 1.355 | 213 MB |
| 18 | 0.845 / 1.205 | 0.795 / 1.055 | 1.005 / 1.300 | 0.895 / 1.195 | 227 MB |

배치와 화면에 들어오는 천체 수가 다르고 짧은 실행 사이에도 편차가 있다. 비디오 메모리는 두 번 모두 14MB 늘었다. 프레임 시간의 차이만으로 속도 개선을 단정하기 어렵다.

### 검사 재현

```powershell
.\bpyenv\Scripts\python.exe -m unittest discover -s tests
godot --headless --import --path out/phase18/meridian
$check = (Resolve-Path tests/check_system.gd).Path
$pics = Join-Path $PWD 'out/phase18/meridian_shots'
godot --path out/phase18/meridian --resolution 1280x720 --script $check -- --flight=fighter_01 "--capture-dir=$pics"
$starCheck = (Resolve-Path tests/check_stellar.gd).Path
$starPics = Join-Path $PWD 'out/phase18/stellar_shots'
godot --path out/phase18/meridian --resolution 1280x720 --script $starCheck -- --flight=fighter_01 "--capture-dir=$starPics"
$weatherCheck = (Resolve-Path tests/check_weather.gd).Path
$weatherPics = Join-Path $PWD 'out/phase18/weather_shots'
godot --path out/phase18/meridian --resolution 1280x720 --script $weatherCheck -- --flight=fighter_01 "--capture-dir=$weatherPics"
$beltCheck = (Resolve-Path tests/check_belt.gd).Path
$beltPics = Join-Path $PWD 'out/phase18/belt_shots'
godot --path out/phase18/meridian --resolution 1280x720 --script $beltCheck -- --flight=fighter_01 "--capture-dir=$beltPics"
$orbitCheck = (Resolve-Path tests/check_orbits.gd).Path
$orbitPics = Join-Path $PWD 'out/phase18/orbit_shots'
godot --path out/phase18/meridian --resolution 1280x720 --script $orbitCheck -- --flight=fighter_01 "--capture-dir=$orbitPics"
$observationCheck = (Resolve-Path tests/check_observation.gd).Path
$observationPics = Join-Path $PWD 'out/phase18/observation_shots'
godot --path out/phase18/meridian --resolution 1280x720 --script $observationCheck -- --flight=fighter_01 "--capture-dir=$observationPics"
.\bpyenv\Scripts\python.exe shipkit.py bench --pack out/game --system-seed mist --out out/phase18/b_mist
godot --headless --import --path out/phase18/b_mist
godot --path out/phase18/b_mist --resolution 1280x720 --disable-vsync -- --auto --count=100 --seconds=4 --warmup=1 --sky=1
```

## 18-9 · 전체 통합 검증

### 메뉴에서 전투까지

[통합 검사](../../tests/check_integration.gd)는 시제품을 한 번만 열고 다음 과정을 진행한다. 재현을 위해 전투 두 판에 같은 시간 간격을 적용하고, 실제 메뉴 버튼과 키 입력으로 화면을 전환한다.

1. **구경하기**를 켠 뒤 시험 비행을 시작한다. **N**으로 배를 바꿔 이동하고 **C**로 행성을 추적한다.
2. **O**로 근접 관찰을 열고 지도에서 3,600배속으로 3시간을 미리 본다. 복귀했을 때 함선 위치와 자세, 비행 카메라, 천체 시각과 통계 표시를 비교한다.
3. 메뉴에서 현재 함선과 구경하기 선택을 확인한다. 행성 공전과 번개를 끄고 배경을 껐다 켜도 선택이 유지되는지 확인한다.
4. 25대 25 구경 모드에서 12초 제한 전투 후 **다시 하기**를 누른다. 두 판의 승패, 시각, 손실 목록과 50척 각각의 파일, 위치, 방향, 체력, 생존 여부를 비교한다.
5. 메뉴로 돌아가 시험 비행과 관찰을 다시 열고, 마지막에는 직접 지휘하는 전투로 전환한다.

| 재현한 문제 | 수정한 동작 |
|---|---|
| 구경하기가 선택돼 있어도 시험 비행 후 직접 지휘로 시작함 | 비행 중에만 직접 조종하고 전투 설정은 유지한다. |
| 비행에서 바꾼 배가 메뉴 선택과 달라짐 | 메뉴로 돌아올 때 마지막으로 탄 배를 선택한다. |
| 이전 비행이나 전투에 따라 다음 판의 함선 상태가 달라짐 | 매 판 처음에 양측 이동 순서와 함선 간격 계산 시점을 초기화한다. |
| 비행 조준선이 메뉴에 남고 720p 메뉴가 화면 양 끝에 닿음 | 조준 표시를 숨기고 메뉴 여백을 확보한다. 카메라의 추적, 흔들림과 구경 시점도 초기화한다. |

### 생성과 전투 결과

- 함종 10가지에 각 15개 씨앗을 사용한 레시피 검사 150건, Python 단위 테스트 62건을 통과했다. 레시피는 무기 수가 요청보다 적은 12건과 삼각형 수가 목표 하한보다 적은 23건을 참고 수치로 기록한다.
- 두 프로필의 품질 검사에서 실패는 0건이었다. `fighter_01`, `frigate_02`, `carrier_03`은 프로필별로 한 척씩 다시 만들어 묶음의 결과와 비교했다.
- `game`과 `hi` 각각 30척을 새로 만들고 GLB 재가져오기를 확인했다. 15단계 기준 묶음과 프로필별 GLB 30개, 텍스처 9개, 설계 파일 30개가 바이트 단위로 일치했다. `fleet.json`에서 달라진 항목은 생성 시간인 `seconds`뿐이다. `mist`의 시제품과 벤치마크는 같은 배경 파일 80개를 사용했다.
- 통합 검사는 Windows Godot 4.7.2에서 기본 배치, `mist`, `meridian`과 표면 씨앗 `eclipse-17` 조합을 확인했다. 1,280×720 Forward+ 외에 `mist`는 PC Mobile과 OpenGL Compatibility, 기본 배치는 960×540에서도 검사했다. 6회 모두 통과했다. 별도로 배경·항성계·항성·기상·소행성대·행성 공전·근접 관찰 검사 22회가 통과했다.
- 시간 제한이 짧은 통합 검사와 별개로 전투 씨앗 3, 25대 25, 8배속으로 종료까지 진행했다. `mist` 배경과 천체 2배속, 배경 끔 모두 178초에 이지스·소버린 6척이 생존했다. 앞서 기록한 18단계 결과와 양측 손실, 사격과 피해, 무기별 명중 피해 및 생존 함선 상태가 일치했다. 실행 시간과 그리기 통계는 이 비교에서 제외했다.

### PC 100척 성능

Windows Godot 4.7.2, Radeon 8060S, Vulkan Forward+, 1,280×720에서 벤치마크 12를 실행했다. `mist`에 게임용 30종을 반복해 100척을 배치했다. 조명과 그림자를 켜고 수직 동기화와 MSAA를 껐다. 구간마다 1초 예열 후 4초 측정했으며, 배경을 켬 → 끔 → 끔 → 켬 순서로 바꿨다. 표는 두 실행에서 나온 평균과 95백분위(P95)를 각각 산술평균한 값이다.

| 구간 | 배경 켬 평균 / P95 (ms) | 배경 끔 평균 / P95 (ms) | 평균 차이 (ms) |
|---|---:|---:|---:|
| 원거리 | 0.695 / 0.965 | 0.580 / 0.910 | +0.115 |
| 중거리 | 0.805 / 1.035 | 0.700 / 0.950 | +0.105 |
| 근거리 | 0.955 / 1.255 | 0.870 / 1.170 | +0.085 |
| 함대 내부 | 0.895 / 1.185 | 0.730 / 0.965 | +0.165 |

비디오 메모리는 배경을 켰을 때 227MB, 껐을 때 159MB였다. 차이 68MB에는 하늘과 천체 전체가 포함된다. 이 벤치마크는 함선 렌더링을 측정한다. 전투 AI와 관찰 화면은 포함하지 않는다. PC 결과만으로 모바일 기기 성능을 판단할 수 없다.

### 관찰 화면과 반복 복귀

같은 PC에서 [관찰 성능 검사](../../tests/profile_observation.gd)로 `mist`의 `fighter_01` 시험 비행을 별도로 측정했다. 프레임 제한을 풀고 각 화면에서 1초 예열 후 4초씩 두 차례 측정했다. 구간별 평균 프레임 시간은 비행 0.737~0.770ms, 지구형 행성 10배속 0.626~0.694ms, 고리가 있는 빙하 행성 10배속 0.663~0.724ms, 항성계 지도 3,600배속 1.221~1.324ms, 복귀 후 비행 0.716~0.735ms였다.

관찰 화면을 처음 열면 UI와 카메라가 만들어져 장면 노드 수가 292개에서 338개로 늘었다. 두 실행 모두 50회 추가로 열고 닫은 뒤에도 338개였고 비행 카메라가 다시 활성화됐다. 이 검사는 장면 노드의 누적 여부만 확인한다.

### 재현 명령

아래 명령은 저장소 루트에서 실행한다. `--pack` 없이 `proto`를 생성해 30종을 새로 만들고, 벤치마크에는 같은 배를 사용한다.

```powershell
.\bpyenv\Scripts\python.exe shipkit.py check
.\bpyenv\Scripts\python.exe shipkit.py proto --out out/phase18_9/mist --per-role 3 --system-seed mist
.\bpyenv\Scripts\python.exe shipkit.py build --profile hi --out out/phase18_9/reference
.\bpyenv\Scripts\python.exe shipkit.py quality out/phase18_9/mist/ships/game --also out/phase18_9/reference/hi --rebuild fighter_01,frigate_02,carrier_03 --out out/phase18_9/quality
godot --headless --import --path out/phase18_9/mist
$flow = (Resolve-Path tests/check_integration.gd).Path
$shots = Join-Path $PWD 'out/phase18_9/mist_flow'
godot --path out/phase18_9/mist --resolution 1280x720 --script $flow -- --expected-ships=30 "--capture-dir=$shots"
$profile = (Resolve-Path tests/profile_observation.gd).Path
godot --path out/phase18_9/mist --resolution 1280x720 --disable-vsync --script $profile -- --flight=fighter_01
godot --path out/phase18_9/mist --resolution 1280x720 --disable-vsync -- --auto --speed=8 --seed=3 --sky=1 --sky-speed=2
.\bpyenv\Scripts\python.exe shipkit.py bench --out out/phase18_9/b_mist --pack out/phase18_9/mist/ships/game --system-seed mist
godot --headless --import --path out/phase18_9/b_mist
foreach ($sky in 1,0,0,1) {
    godot --path out/phase18_9/b_mist --resolution 1280x720 --disable-vsync -- --auto --count=100 --seconds=4 --warmup=1 --msaa=0 "--sky=$sky"
}
```
