# 29단계 · 생성 결과물 종합 품질 검수

**한국어** · [English](29_fleet_review.en.md)

2026-12-23 · [개발 계획](../development_plan.md) · [28단계](28_refinement.md) · [기존 품질 검사](../../docs/09_quality.md)

## 검수 대상

한 세력에 치우치지 않도록 이지스·커세어·소버린 각각에 기본 함종 10개와 입력 씨앗 0~9를 적용합니다. 프로필은 `game`으로 고정하고 별도 형식과 마모는 사용하지 않습니다. 입력 씨앗과 균형 조정 뒤의 최종 씨앗을 구분합니다.

## 진행 순서

- [x] **29-1** 세력별 100척씩 생성하고 GLB 300척을 다시 읽어 명세와 대조했습니다.
- [x] **29-2** 같은 함종의 4,350쌍에서 상면·측면 실루엣과 부품 구성을 비교했습니다.
- [x] **29-3** 고정 장비의 접합, 비대칭 부품과 필수 표식, 포탑 1,010쌍의 동시 회전 간섭을 검사했습니다.
- [x] **29-4** 함종별로 세 세력의 3D 모델을 나란히 보고 기수, 동체, 추진부, 무장 배치를 검토했습니다.
- [x] **29-5** 같은 GLB로 상면·사선 시트와 슬라이스를 제작하고 화면 잘림, 소켓 좌표와 원본 식별값을 검사했습니다.
- [x] **29-6** PC에서 3D 함대전의 원거리 표시와 2D 전투의 대비, 표시 방식 전환을 확인했습니다.
- [x] **29-7** 레시피와 도색 배치를 수정한 뒤 같은 입력으로 다시 검사했습니다.

## 판정 기준

기존 [품질 기준](../../shipkit/quality_metrics.py)에 따라 48px 원거리 메시를 길이에 맞춰 비교합니다. 상면과 측면의 겹침률이 각각 90% 이상이고 장비 구성 일치율이 70% 이상인 쌍은 집중 검수 대상으로 분류합니다. 후보라는 이유만으로 씨앗을 다시 뽑지 않습니다.

| 같은 함종끼리 비교 | 쌍 수 | 수정 전 후보 | 수정 후 후보 |
|---|---:|---:|---:|
| 같은 세력 | 1,350 | 24 | 9 |
| 다른 세력 | 3,000 | 0 | 0 |

같은 세력의 유사 후보는 62.5% 줄었습니다. 다른 세력끼리는 윤곽만 비슷한 6쌍이 남았습니다. 최종 300척 모두 재가져오기와 품질 검사를 통과했습니다. 실제 중복이나 접합 오류, 필수 표식 누락, 검사한 회전 자세에서의 포탑 충돌은 발견되지 않았습니다.

## 함종별 전후 비교

한 칸에는 한 척을 넣고 카메라 방향을 고정했습니다. 각 칸에 맞게 확대했으므로 실제 크기는 서로 다릅니다. 행 안의 번호는 입력 씨앗입니다. 예를 들어 02는 파일명 끝이 `_03`인 기체입니다.

| 함종 | 전후 이미지 | 후보 | 조정 내용 |
|---|---|---:|---|
| 전투기 | [전](../samples/phase29_fighter_before.png) · [후](../samples/phase29_fighter.png) | 4 → 0 | 앞뒤 길이와 함께 이지스는 날개 폭·기울기, 커세어는 비대칭 무장 위치, 소버린은 날개 폭·후퇴각을 바꿉니다. |
| 구축함 | [전](../samples/phase29_destroyer_before.png) · [후](../samples/phase29_destroyer.png) | 7 → 2 | 이지스는 동체 비율과 앞뒤 길이, 소버린은 후미 길이를 조정했습니다. 두 세력 모두 엔진 간격을 바꿉니다. 커세어는 기존 무장 배치를 보호하기 위해 원래 범위를 유지합니다. |
| 순양함 | [전](../samples/phase29_cruiser_before.png) · [후](../samples/phase29_cruiser.png) | 3 → 1 | 후미 길이와 엔진 간격을 바꾸고 이지스와 소버린에는 선수와 동체 비율 변화도 적용합니다. |
| 전함 | [전](../samples/phase29_battleship_before.png) · [후](../samples/phase29_battleship.png) | 4 → 1 | 이지스와 소버린의 기존 나셀 이동에 동체 비율 변화를 더했습니다. |

남은 후보는 이지스 구축함 03·08, 커세어 코르벳 08·09, 호위함 02·07, 순양함 04·07, 소버린 전함 02·09, 구축함 05·06, 코르벳 08·09, 수송선 02·05와 07·09입니다. 특히 소버린 수송선은 나란한 화물 포드가 반복됩니다. 채굴선은 드릴과 광석 적재부, 화물선은 탱크 크기와 고정 방식, 항모는 갑판과 격납고로 구별됩니다.

## 도색과 무장 배치

- 기존 커세어 순양함 08에서는 측면에 빈 평판이 없어 사선 무늬가 빠졌습니다. [도색 배치](../../shipkit/geometry/markings.py)에서 기울어진 선수 옆판까지 찾습니다. 소버린 항모 03·07·09는 격납고가 옆판을 가리므로 바깥에서 보이는 갑판과 격납고 가장자리를 추가로 검사합니다.
- 형상 조정 중 이지스 구축함 02의 문장이 빠져 작은 판에도 맞출 수 있도록 했습니다. 소버린 순양함 02에서는 나셀에 함번이 가려져 엔진 간격이 변하는 함선에도 더 촘촘한 위치 탐색을 적용했습니다. [함번 검사](../../tests/test_paint.py)는 양쪽의 글자 모서리에서 시야를 확인합니다.
- 초기 시안의 커세어 구축함 04는 재생성되며 무장 9개가 5개로 줄었습니다. 커세어 구축함은 원래 비율로 되돌리고, 소버린 구축함과 커세어 순양함은 선수와 동체 비율을 유지했습니다. [기존 무장 회귀 검사](../../tests/test_weapon_geometry.py)의 씨앗, 사격각, 삼각형 예산을 그대로 통과했습니다.
- **기존 출력물과의 차이**가 있습니다. 형상을 고르는 난수는 장비 선택과 분리되어 있고 임무별 파생형의 공통 플랫폼도 유지됩니다. 다만 조립 시 장착 공간과 균형 검사 결과가 달라져 300척 중 9척의 최종 씨앗이 바뀌었고, 15척의 완성 무장 수가 달라졌습니다. 전체 무장은 820개에서 818개가 됐습니다. 종전 함대를 그대로 사용할 때는 기존 GLB와 명세를 함께 보관합니다.

## 내보내기와 전투 화면

시트는 모두 0.3m/px, 슈퍼샘플링 2배로 만들었습니다. 대량 검수와 기본 방향 수 검사를 구분했습니다.

| 대상 | 검사 결과 |
|---|---|
| 3세력 300척 | 상면 4방향과 사선 8방향 3,600프레임에서 빈 화면, 잘림, 법선 투명도 불일치, 선체 밖 발광이 없었습니다. GLB 기준 소켓 4,185개, 최대 좌표 오차 0.00699px 미만입니다. |
| 같은 원본의 슬라이스 | 300개 장면, 9,797개 층의 경계와 영역 개수, 색상·표면 아틀라스 파일과 크기, 원본 식별값, 중심과 소켓 위치를 대조했습니다. |
| 기본 배정 30척 | 상면 16방향 480프레임과 사선 32방향 960프레임을 검사했습니다. Godot에서 사선 시트와 슬라이스의 소켓 위치 13,696건 중 최대 편차는 0.00011px 미만입니다. 기존 전체 메시와 최적화 메시를 대조한 7,290프레임도 일치했습니다. |
| 3D 프로필 | 기본 30척의 `game`과 `hi` 모두 재가져오기를 통과했습니다. 형상 설정과 소켓이 일치했습니다. 모서리 처리에 따라 코르벳 02·구축함 02·수송선 02의 회전포 한 기씩에서 사격각이 각각 10°·5°·10° 달랐습니다. 여기서 번호는 파일 번호입니다. |

Windows PC, Godot 4.7.2, Radeon 8060S, Compatibility 렌더러에서 확인했습니다.

- **3D** [1280×720 함대전](../samples/phase29_fleet.png)에서 먼 소형선은 진영 색상과 함종 표식이 먼저 보입니다. 원거리 메시 30척의 전환과 25대 25 함대전, 시험 비행의 [표시 검사](../../tests/check_visibility.gd)를 통과했습니다.
- **2D** 960×540의 전투 시작 1.8초 시점 [슬라이스](../samples/phase29_battle_stack.png)와 [사선 시트](../samples/phase29_battle_oblique.png)를 비교했습니다. Tab을 두 번 누르면 처음과 같은 기체 픽셀이 복원됩니다.
- [배경 대비 검사](../../tests/check_fleet_readability.gd)는 추진광과 발사 효과를 끄고 30척을 각각 22.5°로 고정했습니다. 배경 대비 RGB 중 한 채널이라도 24/255 이상 달라진 픽셀을 셌습니다. 두 배경 중 한 곳 이상에서 기준을 넘은 픽셀 가운데 어두운 우주에서도 기준을 넘긴 비율의 최솟값은 슬라이스 85.3%, 사선 60.4%였습니다. 사선 시트의 어두운 테두리는 밝은 행성 위에서 더 뚜렷합니다. 한 방향 정지 화면의 측정값으로, 이동 중 사람의 식별률이나 모바일 성능은 별도로 확인해야 합니다.

## 재검사

저장소 루트에서 새 출력 폴더를 지정합니다. [함대 검사](../../tests/check_fleet_review.py)는 세력별로 함종과 씨앗이 빠지거나 겹치면 중지합니다. `--bake`는 없는 묶음을 만들고 기존 묶음도 검증합니다. 이미 내보낸 자료만 확인할 때는 `--views`를 씁니다.

```powershell
$py = '.\bpyenv\Scripts\python.exe'
$root = 'out/phase29_recheck'
foreach ($look in 'vanguard', 'corsair', 'sovereign') {
    $pack = "$root/$look"
    & $py shipkit.py build --profile game --look $look --per-role 10 --out $pack
    & $py shipkit.py check --look $look --per-role 10 --contacts "$pack/contacts.csv"
    & $py shipkit.py quality "$pack/game" --out "$pack/audit"
}
& $py tests/check_fleet_review.py $root --bake
& $py shipkit.py build --profile both --per-role 3 --out "$root/profiles"
& $py tests/check_profiles.py "$root/profiles"
& $py shipkit.py quality "$root/profiles/game" --rebuild fighter_02,destroyer_03,cruiser_03,battleship_03 --out "$root/repeat"
& $py -m unittest discover -s tests
```

결과는 `pairs.csv`와 세력별 `audit/index.html`에 남습니다. 이번 검수에서 위 4척의 단독 재생성 결과가 일치했고 단위 테스트 210개를 통과했습니다. [비교 이미지 생성기](../../tests/render_fleet_grid.gd)는 Godot에서 직접 GLB를 읽어 `boards/`에 저장합니다.

```powershell
$godot = (Get-ChildItem -LiteralPath out/tools/godot -Filter '*.exe' | Select-Object -First 1).FullName
$grid = (Resolve-Path -LiteralPath tests/render_fleet_grid.gd).Path
$dir = (Resolve-Path -LiteralPath $root).Path
& $godot --path pixelplanets --rendering-method gl_compatibility --resolution 1332x986 -s $grid -- $dir fighter corvette frigate destroyer cruiser transport miner carrier battleship freighter
& $py pixelplanets/examples/battle/make.py "$root/profiles/game" "$root/battle" stack
& $py shipkit.py pixel ships "$root/profiles/game" --supersample 2 --out "$root/top"
& $py shipkit.py pixel ships "$root/profiles/game" --projection oblique --supersample 2 --out "$root/battle/sheets"
& $godot --headless --path "$root/battle" --import
$contrast = (Resolve-Path -LiteralPath tests/check_fleet_readability.gd).Path
& $godot --path "$root/battle" --rendering-method gl_compatibility -s $contrast
```
