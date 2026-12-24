# 04 함종

**한국어** · [English](04_roles.en.md)

지금 키트에는 함종이 10가지 있어요(`shipkit/roles/*.json`). 전투함 7가지와 민간선 3가지예요. 함종마다 배는 원하는 만큼 뽑을 수 있고, 배마다 세 세력 가운데 하나로 나와요([design_system/](../design_system/README.md)): **이지스 네이비**(`regular`, 슬레이트 스텔스, 갈라진 뱃머리, 레일포), **커세어**(`outlaw`, 흑연빛 비대칭 해적선: 우현 무장 붐과 좌현 트러스 기관실), **소버린**(`sovereign`, 진주 흰색과 금, 빛 홈 뱃머리, 고리 엔진). 모든 함종이 세 세력을 같은 비율로 뽑고, 번호 차례로 돌아가요(`_01` 이지스, `_02` 커세어, `_03` 소버린, …). 세력마다 선체, 뱃머리, 슬롯이 달라요(레시피 `looks`와 슬롯 `looks`, [03](03_parts_and_recipes.md)). 커세어 전투기는 합친 컨셉 그림(`design_system/references/type2_corsair_fighter.jpg`)에 맞춰 만들었어요.

## 한눈에

| 함종 | 크기 | 엔진 노즐 | 선체 종류 | 뱃머리 종류 | 꼭 있는 것 | 이지스 함번 예시 |
|---|---|---|---|---|---|---|
| fighter (전투기) | 5~8 m | 1~2 | 9 | 4 | 팔 (커세어: 붐과 방열 통) | 두 자리 숫자 |
| corvette (코르벳) | 9~12 m | 2~3 | 6 | 6 | 함교 | K-123 |
| frigate (호위함) | 12~18 m | 2~3 | 8 | 5 | 함교 | FF-123 |
| destroyer (구축함) | 16~22 m | 2~3 | 4 | 4 | 함교 | DD-123 |
| cruiser (순양함) | 20~30 m | 3~4 | 8 | 6 | 함교 | CR-123 |
| battleship (전함) | 60~80 m | 3~4 | 8 | 4 | 지휘 블록 | BB-12 |
| carrier (항모) | 28~40 m | 3~4 | 8 | 3 | 갑판, 격납고, 지휘 블록 | CV-12 |
| transport (운송선) | 18~28 m | 2~4 | 8 | 3 | 화물 | TX-1234 또는 TR-1234 |
| freighter (화물선) | 40~60 m | 4~6 | 4 | 3 | 화물 | HF-1234 또는 BX-1234 |
| miner (채굴선) | 20~32 m | 2~4 | 3 | 3 | 드릴, 광석 통 | MN-1234 또는 OR-1234 |

선체와 뱃머리는 [`catalog.recipe_for()`](../shipkit/catalog.py)로 기본형의 세력별 설정을 적용한 뒤 `hull`과 `nose`에서 중복을 빼고 센 값이에요. 가중치를 주려고 두 번 적은 부품과 세력이 공유하는 부품은 한 번만 세요. `tip`에 나중에 붙이는 레일이나 포드는 뱃머리 수에 포함하지 않아요.

엔진 노즐 수는 뒤 끝면의 것이에요. 엔진 통(nacelle)이 붙으면 한 쌍마다 노즐이 2개 더 생겨요. 민간선 셋은 비콘이 주황(`"beacon": "amber"`)이고, 전투기는 객실 창문이 없어요(`"windows": false`, 조종석 유리가 그 몫).

아래 표에서 "자리"는 레시피의 `at`이고, 세력마다 그 자리에 붙는 부품이에요. 퍼센트는 그 자리에 부품이 붙을 확률(없으면 100%), `×2`는 그만큼 자주 나와요. `—`는 그 세력이 쓰지 않는 자리예요. 선체 이름은 `hull_`, 뱃머리 이름은 `nose_`를 뺐어요.

## 씨앗에 따른 기본형의 차이

| 함종 | 장비를 고른 뒤 달라지는 부분 |
|---|---|
| 전투기 | 앞뒤 길이와 함께 이지스는 팔 길이·전진각, 커세어는 붐 위치, 소버린은 팔 길이·기울기가 바뀌어요. |
| 코르벳·호위함 | 지지대나 엔진 간격이 달라져요. 커세어 코르벳에는 이 치수 조정을 적용하지 않아요. |
| 구축함·순양함 | 이지스는 앞뒤 길이와 엔진 간격, 소버린은 선미와 엔진 간격을 바꿔요. 소버린 순양함은 기수도 바뀌어요. 커세어는 순양함의 선미와 엔진 간격만 조절해요. |
| 전함 | 이지스와 소버린은 중앙 마디의 비율과 엔진 통의 앞뒤 위치가 달라져요. |
| 항모·운송선·화물선·채굴선 | 항모는 중앙 마디 비율, 운송선·화물선은 단면과 적재부, 채굴선은 드릴·광석통·팔의 치수가 달라져요. |

[조립 치수 규칙](03_parts_and_recipes.md)과 [세력별 같은 씨앗 비교](../plans/archive/29_fleet_review.md#함종별-전후-비교)에서 기본형의 차이를 확인할 수 있어요.

## 선택 가능한 계열

표 안의 이름은 설계도에 기록하는 **계열 ID**예요. CLI의 `--variant`에는 아래 설명에 나오는 **형식**을 넣어요. 예를 들어 `--roles fighter --look corsair --variant strike`는 `shrike` 계열의 타격형이에요. 함종을 생략하면 호위함, 세력을 생략하면 이지스를 선택해요.

| 함종 | 이지스 | 커세어 | 소버린 |
|---|---|---|---|
| 전투기 | `dart` | `shrike` | `needle` |
| 코르벳 | `picket` | `hound` | `warden` |
| 호위함 | `escort` | `raider` | `watch` |
| 구축함 | `sentinel` | `privateer` | `lancer` |
| 순양함 | `spearhead` | `corsair_line` | `radiance` |
| 전함 | `bastion` | `siegebreaker` | `crown` |
| 항모 | `citadel` | `hive` | `aurora` |
| 수송선 | `shuttle` | `runner` | `courier` |
| 대형 화물선 | `convoy` | `caravan` | `ark` |
| 채굴선 | `quarry` | `excavator` | `prospector` |

- 전투기는 요격형(`interceptor`)에 가벼운 고정포를 달아요. 타격형(`strike`)은 이지스의 미사일 레일과 복부 발사대, 커세어의 로켓 붐, 소버린의 팔 끝 아래로 내린 굵은 레이저 포드와 하부 고정포로 구별해요.
- 코르벳의 호위형(`escort`)은 복부 방어포가 있고 초계형(`patrol`)은 세력별 센서가 있어요. 이지스 호위함의 계열 이름도 `escort`예요. 코르벳 호위형은 `--roles corvette --variant escort`로 만들어요.
- 항모의 출격형(`launch`)은 긴 발진 통로와 넓은 격납구를 써요. 정비형(`service`)은 통로를 줄이고 격납구를 세 칸씩 나눠요. 선체 아래에는 두 단으로 된 용골을 달아요.
- 호위함·구축함·순양함·전함은 초기형(`early`)에서 개량형(`refit`), 중무장형(`heavy`)으로 갈 때마다 무기 소켓이 하나씩 늘어요. 구축함은 장갑 띠 금지 규칙을 지켜요. 전함은 하부 용골, 순양함과 전함은 세력에 따라 분할 기수나 비대칭 무장 붐을 유지해요.
- 대공형(`aa`)은 작은 포탑을 여러 방향으로 분산해요. 미사일형(`missile`)은 이지스와 소버린에 수직 발사관, 커세어에 중어뢰를 달아요. 정찰형(`recon`)은 함교 앞쪽에 세력별 센서를 달아요.
- 수송선은 적재형(`haul`)에 상부 적재대를, 급유형(`fuel`)에 원통형 탱크를 달아요. 대형 화물선은 적재용 각형 포드와 급유용 원통 묶음 또는 구형 탱크로 구별해요. 커세어는 두 형식 모두 구형 탱크를 남겨요.
- 채굴선은 굴착형(`bore`)의 긴 4단 드릴과 높은 광석통, 탐사형(`survey`)의 짧은 2단 드릴과 센서를 비교하세요. 커세어는 보조 드릴 붐을, 이지스와 소버린은 절삭 팔을 유지해요.

## 전투함

### fighter (전투기, 5~8 m)

작고 날렵한 배예요. 함교와 포탑은 없어요. 이지스와 소버린은 옆 팔 끝에 무기나 엔진 통을 달고, 커세어는 팔 대신 한쪽에만 붙는 무장 붐과 방열 통을 달아요.

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| R0 | `arm_canted`×2, `arm_canted_long`, `arm_canted_short` | — | `arm_cantilever`×2, `arm_cantilever_wide`, `arm_cantilever_short` |
| bay | — | `bay_fighter`×2, `bay_fighter_open` (좌현 트러스, 선체에서 base로 옮김) | — |
| boom | — | `boom_fighter`×2, `boom_fighter_gatling`, `boom_fighter_rockets` (우현 무장 붐, 선체에서 F0으로 옮김) | — |
| wingtip | `gun_cannon`×2, `missile_rail`, `nacelle` | — | `nacelle_prism`×2, `gun_laser` |
| F0 | `canopy` | `canopy_visor`×2, `canopy_visor_long` | `canopy` |
| tip | `prow_fighter`×2, `prow_fighter_long`, `prow_fighter_blunt` | `sight_red` (붉은 조준경) | `prow_needle`×2, `prow_needle_short` |
| 선체 | split_interceptor×2, `_long`, `_wide` | corsair_fighter×2, `_long`, `_heavy` | ace_twin_needle×2, `_long`, `_wide` |
| 뱃머리 | mount | chisel_fighter×2, `nose_chisel_short`, `nose_chisel_long` | mount |

장식을 줄여 매끈하게 했어요(`style`). 이지스는 갈래 코(`prow_fighter`)와 앞으로 꺾인 팔, 소버린은 바늘 코와 앞으로 뻗은 프리즘 포드예요. 커세어는 design_system의 컨셉 그림 `references/type2_corsair_fighter.jpg`(`44`)를 따라요. 넓고 납작한 화살촉 선체(`hull_corsair_fighter`: 붐을 F0, 우리를 base에)와 깎아 내린 코(`nose_chisel_fighter`), 고물 가로로 큰 엔진 둘(`engines` `[2, 2]`), 선체에 붙인 우현 붐(장갑 이마 밑 앞면에 머즐 브레이크 드럼을 단 길고 가는 6연장 개틀링(`rotary`, 위 바깥)과 깊이 박은 벌집 로켓 포드(`rocket`, 아래 안쪽), 위 앞 모서리 옆에 초록 등), 좌현에 선체에 박힌 긴 트러스 우리(열린 윗면의 X자 버팀, 앞에 은빛 구, 가운데 창살 두른 큰 호박색 노심, 뒤쪽 위에 구리 널, 우리보다 높은 고물 덩어리에 붉은 등, 밑에 내민 턱)와 턱 밑에 붙인 굵은 파이프 통(구리 관과 소매, 앞에 벌어진 덮개 속 호박색 흡입구), 티타늄 테를 두른 낮고 긴 어두운 유리 캐노피, 코 밑 붉은 조준경(`sight_red`), 코끝 뒤를 감싸는 번트오렌지 띠 둘, 코 윗면의 흰 번호와 코 옆의 격추 표시, 호박색 비컨이에요. 꼭 있는 것은 `boom_`, `bay_`, `sight_`예요(레시피 `looks.outlaw.must`). 붐과 우리가 무거워서 장식은 줄였어요(`style`, `rough`·`machinery` 0.1).

전투기는 컨셉 그림을 그대로 찍어내지 않고 느낌을 살려 씨앗마다 모양이 달라져요(2026-12-20, 소유자: "시안이랑 완전 똑같이 만드는 게 아니라 느낌을 살리라는 것"). 자리마다 컨셉의 원래 부품(×2)이 가장 자주 나오고, 변형이 한 번씩 섞여요.

- 이지스: 길고 가는 선체(`_long`)나 넓고 짧은 선체(`_wide`), 긴 갈래 코(`prow_fighter_long`)나 뭉툭한 코(`_blunt`), 길게 뒤로 젖힌 팔(`arm_canted_long`)이나 짧고 굵은 팔(`_short`).
- 커세어: 길고 낮은 선체(`hull_corsair_fighter_long`)나 굵고 짧은 선체(`_heavy`), 짧거나 긴 끌 코, 긴 캐노피(`canopy_visor_long`), 붐은 굵은 개틀링 하나(`boom_fighter_gatling`)나 가는 개틀링 위·큰 로켓 포드 아래(`boom_fighter_rockets`), 기관실은 파이프 통 없이 구 둘(`bay_fighter_open`).
- 소버린: 길고 가는 선체(`_long`)나 넓은 선체(`_wide`), 짧은 바늘 코(`prow_needle_short`), 길고 넓은 팔(`arm_cantilever_wide`)이나 포드를 선체 가까이 붙이는 짧은 팔(`_short`).

세력의 정체(커세어의 우현 붐·좌현 우리·조준경·띠·고물 엔진 둘, 이지스의 갈래 코와 꺾인 팔, 소버린의 바늘 코와 프리즘 포드, 색과 마킹)는 그대로예요. 세력마다 12척씩 지어 보면 부품이 모두 컨셉과 같은 배는 2~3척이고, 나머지는 선체·코·팔·붐·우리·캐노피 가운데 한두 가지가 변형이에요.

### corvette (코르벳, 9~12 m)

전투기와 호위함 사이의 작은 군함이에요. 낮고 긴 함교에 포탑이 하나예요. 높은 함교는 굴뚝처럼 보여서 낮게 했어요.

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| R0 | `bridge_flush`<br>`arm_canted`, `arm_sponson` | `bridge_visor`<br>`arm_block`, `arm_sponson`, `arm_drop` 90% | `bridge_panoramic`<br>`arm_cantilever` 90% |
| F0 | `turret_rail_dual`×2, `vls_cells` | `turret_rotary`, `turret_dual`, `missile_pod`, `rocket_pod` | `laser_turret` |
| wingtip | `nacelle`×2, `gun_cannon`, `missile_rail` | `gun_cannon`×2, `missile_rail`, `nacelle`×2 | `nacelle_prism`×2, `gun_laser` |
| F1 | — | `chin_gun` 30% | — |
| R1 | — | `keel_dorsal` 25% | — |
| boom | — | `boom_rotary` | — |
| 선체 | cutter, stepped | hammerhead, gunboat, brick | blade, cutter |
| 뱃머리 | wedge, chisel, prow | wedge, snub, blunt, prow, chisel | needle, wedge, chisel |

### frigate (호위함, 12~18 m)

기본 소형 군함이에요. 기본형의 앞몸통과 선미 길이는 씨앗마다 따로 정해요. 이지스와 소버린은 팔의 길이와 전후 기울기를, 커세어는 우현 무장 붐의 간격을 바꿔요. 이지스의 넓은 선미처럼 팔 없이 엔진을 다는 경우에는 받침 길이를 바꿔요.

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| R0 | `bridge_flush` | `bridge_visor` | `bridge_panoramic` |
| F0 | `turret_rail_dual`, `turret_rail` | `turret_dual`, `turret_rotary`, `missile_pod`, `rocket_pod` | `laser_turret` |
| base | `vls_cells` | — | — |
| boom | — | `boom_turret` | — |
| bay | — | `bay_small` | — |
| R1 | `arm_sponson` | — | `arm_sponson_swept`, `arm_sponson_long` |
| wingtip | `nacelle_louver` | — | `nacelle_halo` |
| stern | `nacelle_louver` (꼬리 옆, `hull_broadstern`만: 그 선체는 R1이 없어요) | — | — |
| 선체 | broadstern, stepped, wide | spine, hook, ribbed | blade, knife |
| 뱃머리 | blunt, needle, prow, wedge, chisel | blunt, needle, prow, wedge, chisel | needle, wedge, chisel |

#### 이지스 호위함 계열

`--variant`로 고르는 `escort` 계열이에요. `hull_escort`의 R0에 낮은 함교, R2에 좌우 루버 엔진 통, 중앙에 수직 발사관 6셀을 둬요. 주 엔진 3개와 엔진 통의 노즐 8개가 공통이에요.

| 형식 | 장비와 위치 | 씨앗별 선택 |
|---|---|---|
| 초기형 `early` | F0 레일 포탑 1기 | 포신 1개 또는 2개 |
| 개량형 `refit` | F0 레일 포탑 2기, F1 경장갑 | 장갑판이 덮는 길이와 높이 |
| 중무장형 `heavy` | F0·F1 상부와 F0 하부에 레일 포탑, F1·F0·중앙에 중장갑 | 장갑 두께 |
| 대공형 `aa` | F0에 2기, F1과 R2 하부에 각 1기, 총 4기 | F0 포탑마다 포신 1개 또는 2개 |
| 미사일형 `missile` | F0·F1에 수직 발사관 추가, F0 하부에 레일 포탑 | F0 8셀 또는 12셀로 전체 23셀 또는 27셀 |
| 정찰형 `recon` | F0 가로 안테나와 F1 방어 포탑 | 안테나 폭과 한 줄의 수신판 수 |

발사관은 한 묶음에 무기 소켓 하나를 써요. 정찰 안테나는 외형 부품이고 별도 탐지 로직이나 전투 AI는 추가하지 않았어요.

### destroyer (구축함, 16~22 m)

호위함과 순양함 사이의 날렵한 공격함이에요. `drive`에 엔진 통을 직접 달거나 짧은 팔 끝에 달아요. 이 자리를 비울 확률은 이지스·커세어 30%, 소버린 20%예요.

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| bridge | `bridge_flush` | `bridge_visor`, `bridge_low` | `bridge_panoramic` |
| fore | `turret_rail_dual` | `turret_dual`×2, `turret_rotary` | `laser_turret` |
| second | `vls_cells` | `torpedo_tubes` | `laser_turret` 80% |
| aft | `turret_rail_dual` 85% | `turret_dual`, `turret_rotary` 85% | `laser_turret` 85% |
| belly | `turret_rail_belly` 30% | `turret_belly` 30% | — |
| drive | `nacelle_louver`×2, `arm_stub` 70% | `nacelle`×2, `arm_stub` 70% | `nacelle_halo`×2, `arm_stub` 80% |
| wingtip | `nacelle_louver` | `nacelle` | `nacelle_halo` |
| boom | — | `boom_torpedo` | — |
| 선체 | destroyer, knife, forecastle | rapier, destroyer | knife, rapier |
| 뱃머리 | needle, wedge, chisel, prow | needle, wedge, chisel, prow | needle, wedge, chisel, prow |

선체 계열: destroyer, rapier(긴 가는 뱃머리, 넓은 엔진부), forecastle(앞이 솟은 덩어리), knife(넓고 납작한 날). 가는 선체 위의 등 덩어리는 돛대처럼 보여서 달지 않아요. 큰 엔진 통 앞 끝에는 강조색을 칠하지 않아요(`accent_zones`).

### cruiser (순양함, 20~30 m)

앞뒤 포탑과 옆 팔·엔진 통을 갖춘 중형 군함이에요.

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| bridge | `bridge_flush` | `bridge_visor`, `bridge_ridge` | `bridge_panoramic` |
| fore | `turret_rail_dual`, `turret_rail` | `turret_main_twin`, `turret_dual` | `laser_turret` |
| second | `vls_cells` 55% | `turret_rotary`, `missile_pod`, `torpedo_tubes` 55% | — |
| belly | `turret_rail_belly` 40% | `turret_main_belly` 80% | `laser_turret_belly` 40% |
| aft | `turret_rail_dual` 80% | `turret_dual`×2, `turret_rotary` 80% | `laser_turret` 80% |
| flank | `belt_plate` 50% | `belt_plate` 50% | — |
| boom | — | `boom_ordnance` | — |
| bay | — | `bay_truss` | — |
| tip | `prow_rail` | — | `prow_lance`×2, `prow_lance_long`, `prow_lance_short` |
| drive | `arm_sponson` | — | `arm_sponson`×2, `arm_sponson_swept`, `arm_sponson_long` |
| wingtip | `nacelle_louver` | — | `nacelle_halo` |
| 선체 | split_wedge, split_arrow | twinblock, hook, citadel | sovereign_blade×2, `_long`, `_broad` |
| 뱃머리 | mount | prow, wedge, stepped, needle, chisel | mount |

이지스와 소버린 순양함은 전함과 같은 갈래 선체(split_wedge, split_arrow, sovereign_blade)에 레일·빛 홈 뱃머리를 달아요. 소버린은 선체가 하나뿐이라 같은 모양만 나와서(2026-12-20) 전투기처럼 컨셉 부품을 두 번 적고 변형을 더했어요: 앞몸통이 긴 선체(`hull_sovereign_blade_long`), 넓고 고물이 벌어진 선체(`_broad`), 긴 빛 홈 뱃머리(`prow_lance_long`)와 짧은 것(`_short`), 뒤로 젖힌 팔(`arm_sponson_swept`)과 긴 팔(`_long`). 팔 끝 엔진 통은 레시피 `set`이 크기를 정해요.

### battleship (전함, 60~80 m)

함대에서 가장 큰 배예요(2026-12-19에 30~45 m에서 키웠어요; 레시피의 `size`만 바꿨고 모양과 무기는 그대로예요). 바다의 전함처럼 보이지 않게, 높은 탑·돛대·층층이 쌓인 포탑 대신 낮은 지휘 블록, 배 밑 용골, 배 밑 주포, 옆 장갑 띠로 만들었어요. 선체는 쐐기 계열(wedge, arrow), 척추 계열(hammer, drive), 넓고 낮은 머리(anvil)예요.

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| bridge | `command_flush` | `command_visor`×2, `command_ridge` | `command_panoramic` |
| keel | `ventral_keel` 80% | `ventral_keel` 80% | `ventral_keel` 80% |
| main | `turret_rail`, `turret_rail_dual`<br>`turret_rail_belly` 70% | `turret_main`, `turret_main_twin`×2<br>`turret_main_belly` 70% | `laser_turret`<br>`laser_turret_belly` 50% |
| second | `turret_rail_dual`, `vls_cells` | `turret_main_twin`, `turret_dual`, `turret_rotary`<br>`turret_belly` 50% | `laser_turret` |
| third | `turret_rail_dual`, `vls_cells`, `turret_rail` 85% | `turret_main_twin`, `turret_rotary`, `turret_dual` 85% | `laser_turret` 85% |
| flank | `belt_plate`, `belt_heavy` 85% | `belt_plate`, `belt_heavy` 85% | `belt_plate` 40% |
| tip | `prow_rail` | — | `prow_lance`×2, `prow_lance_long`, `prow_lance_short` |
| drive | `nacelle_louver` | — | `nacelle_halo`×2, `nacelle_halo_out`, `nacelle_halo_aft` |
| boom | — | `boom_ordnance` | — |
| bay | — | `bay_truss` | — |
| 선체 | split_wedge, split_arrow | hammer, drive, anvil | sovereign_blade×2, `_long`, `_broad` |
| 뱃머리 | mount | prow, stepped, blunt | mount |

포탑이 커서 짧은 마디에는 두 문 대신 한 문만 들어가는 일이 잦아요(검사에서 "fewer weapons than asked"로 세요. 실패는 아니에요). 장식은 상자 격자와 안테나 대신 장갑판을 써요.

소버린 전함도 순양함처럼 선체(`_long`, `_broad`)와 빛 홈 뱃머리(`_long`, `_short`) 변형이 섞이고, 고물 엔진 통은 멀리 띄운 것(`nacelle_halo_out`: 버팀대가 길어요)과 뒤로 물린 것(`nacelle_halo_aft`)이 섞여요(통 크기는 레시피 `set`). 긴 선체를 처음에 가늘게(너비 1.15) 했더니 엔진 통이 선체 단면의 0.7배를 넘어 균형 검사에서 자주 다시 뽑혀서, 너비는 원래 선체와 같게 두고 길이만 늘였어요.

### carrier (항모, 28~40 m)

바다의 항공모함처럼 보이지 않게, 옆으로 비킨 함교와 배 전체를 덮는 갑판 대신 앞 마디의 활주로와 격납 블록, 옆면 격납고, 가운데의 낮은 지휘 블록으로 만들었어요.

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| deck | `deck_flight`, `deck_wide` | `deck_flight`, `deck_wide` | `deck_flight`, `deck_wide` |
| bays | `hangar_bays`, `hangar_bays3` | `hangar_bays`, `hangar_bays3` | `hangar_split` (금테가 있는 2단 격납구) |
| command | `command_flush` | `command_visor`, `command_ridge` | `command_panoramic` |
| keel | `ventral_keel` 50% | `ventral_keel` 50% | `ventral_keel` 50% |
| aft | `turret_rail_dual` 80% | `turret_rotary` 80% | `laser_turret` 80% |
| guns | `turret_rail_belly` 50% | `turret_rotary_belly` 50% | `laser_turret_belly` 50% |
| bay | — | `bay_truss` | — |
| 선체 | carrier_wedge, carrier_stepped, carrier_bastion | carrier_twin, carrier_long, carrier_rig | carrier_arc, carrier_saber |
| 뱃머리 | blunt, prow, stepped | blunt, prow, stepped | blunt, prow, stepped |

## 민간선

### transport (운송선, 18~28 m)

컨테이너 선반과 탱크를 실은 중형 민간선이에요.

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| crew | `bridge_cab` | `bridge_cab` | `bridge_cab_trim` |
| hold | `cargo_rack`×2, `cargo_rack_tall`<br>`cargo_deck` 60% | `cargo_rack`×2, `cargo_rack_tall`, `cargo_tanks`<br>`cargo_deck` 60% | `cargo_cowl` |
| aft | `turret_rail_dual` 50% | `turret_rotary` 70% | `laser_turret` 50% |
| bay | — | `bay_small` (R2) | — |
| 선체 | freighter, hauler, van | barge, pusher, tug | transport_skiff, transport_arc |
| 뱃머리 | blunt, snub, stepped | blunt, snub, stepped | blunt, snub, stepped |

컨테이너는 하나하나 따로 칠해요(배마다 세 가지 색).

### freighter (화물선, 40~60 m)

가장 큰 민간선이에요. 조종실 블록, 가는 척추로 이은 화물 모듈 2~4개, 큰 엔진부로 이뤄져요. 화물은 척추를 두르는 탱크 고리, 둥근 용기 고리, 구형 탱크예요(상자 더미는 "나무 상자를 나르는 배"처럼 보여서 바꿨어요).

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| crew | `bridge_cab` | `bridge_cab` | `bridge_cab_trim` |
| hold | `cargo_pod_ring`×2, `cargo_tank_ring` | `cargo_sphere`×2, `cargo_sphere_pair` | `cargo_spindle`, `cargo_tank_ring8` |
| drive | `nacelle_louver` 60%<br>`turret_rail_dual` 50%<br>`belt_heavy`, `belt_plate` 70% | `bay_reactor`<br>`turret_rotary` 50%<br>`belt_heavy`, `belt_plate` 70% | `nacelle_halo`<br>`laser_turret` 50% |
| 선체 | bulk, bulk_long, bulk4 | bulk, bulk_long, bulk4 | bulk_stream, bulk4, bulk_long |
| 뱃머리 | blunt, snub, stepped | blunt, snub, stepped | blunt, snub, stepped |

선체를 공유해도 이지스는 여섯 개씩 묶은 용기, 커세어는 노출된 구형 탱크, 소버린은 여덟 개씩 묶은 가는 용기와 양옆으로 띄운 추진기로 구분해요. 씨앗에 따라 화물칸 수와 길이, 기수와 방어 무장이 바뀌어요.

### miner (채굴선, 20~32 m)

뱃머리 드릴, 광석 통, 채굴 팔(커세어는 드릴 붐)을 단 민간선이에요. 세력마다 채굴 방식이 달라요(design_system/02의 교리): 이지스는 해치로 덮은 광석 통과 팔 끝 드릴(정돈된 산업선), 커세어는 열린 깊은 광석 통과 우현 드릴 붐(거친 약탈선), 소버린은 봉인된 저장고와 팔 끝 광학 채굴기(빛 렌즈, 드릴 이빨 없음)예요.

기본형은 같은 드릴을 써도 노출 길이가 달라져요. 광석통은 높이와 앞뒤 간격을 한 배 안에서 통일하고, 절삭 팔의 길이와 기울기, 커세어 붐의 전후 위치와 간격을 바꿔요.

| 자리 | 이지스 `regular` | 커세어 `outlaw` | 소버린 `sovereign` |
|---|---|---|---|
| tip | `drill_head`×2, `drill_long` | `drill_head`×2, `drill_long` | `drill_head`×2, `drill_long` |
| hold | `ore_hopper_sealed` | `ore_hopper_deep` | `ore_store_sealed` |
| crew | `bridge_cab` | `bridge_cab` | `bridge_cab_trim` |
| drive | `nacelle_louver` 35%<br>`belt_heavy`, `belt_plate` 40% | `nacelle_heavy` 35%<br>`belt_heavy`, `belt_plate` 40% | `nacelle_halo` 50% |
| guard | `turret_rail_dual` 35% | `turret_rotary`, `turret_dual` 35% | `laser_turret` 30% |
| head | `mining_arm` | `boom_drill` (우현 붐, 끝에 드릴) | `mining_arm` |
| cutter | `cutter_head` | — | `cutter_beam` |
| bay | — | `bay_reactor` | — |
| 선체 | miner, rig | dredge, miner | miner, rig |
| 뱃머리 | mount, snub, blunt | mount, snub, blunt | mount, snub, blunt |

선체 계열: miner, dredge(높은 뒤 탑, 앞은 곧은 블록), rig(짧은 줄기에 넓은 머리). 뱃머리는 드릴을 평평한 면에 달려고 `nose_mount`를 써요. 색은 세력 팔레트예요(예전의 겨자, 녹슨 갈색 같은 함종 색은 없어졌어요).

## 디자인 원칙

함종을 만들고 다듬으며 정한 원칙이에요. 새 함종도 따르는 게 좋아요.

- **비행기 날개와 꼬리날개는 쓰지 않아요.** 얇은 삼각형 날개는 우주선에 어울리지 않아요. 옆으로는 두꺼운 팔(`arm_*`, 두께 0.75~0.95, 거의 안 젖힘)을 뻗어요.
- **바다의 배처럼 보이지 않게 해요.** 높은 탑, 돛대, 층층이 쌓인 포탑, 옆으로 비킨 함교, 배 전체를 덮는 갑판은 피해요. 가는 안테나도 돛대처럼 보여요.
- **너무 알록달록하지 않게 해요.** 세력 팔레트가 색을 정하고, 강조는 마킹 한 줄(진홍·코발트 줄, 주황 사선, 금선)이에요. 화물 색도 세력에 맞춰 차분하게 골랐어요.
- **세력의 교리를 지켜요.** 이지스는 레일과 미사일, 커세어는 포·개틀링·로켓·어뢰, 소버린은 레이저와 프리즘 빔이에요(design_system/03_weapons.md). 커세어의 붐과 기관실처럼 세력 고유 부품은 그 세력 슬롯에만 둬요.
- **같은 함종 안에서 실루엣이 여러 갈래로 나오게 해요.** 함종마다 선체 계열을 여럿 둬서, 위에서 본 모양이 다른 함종과 헷갈리지 않게 해요.
