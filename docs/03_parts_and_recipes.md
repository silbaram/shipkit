# 03 부품과 레시피

**한국어** · [English](03_parts_and_recipes.en.md)

키트의 내용물은 두 폴더의 JSON이에요. 배를 바꾸거나 늘리는 일은 대부분 이 파일들만 고치면 돼요.

| 폴더 | 무엇 | 비유 |
|---|---|---|
| [`shipkit/parts/`](../shipkit/parts/) | 선체·뱃머리·팔·포탑·함교 등 부품 JSON 192개 | 레고 블록 |
| [`shipkit/roles/`](../shipkit/roles/) | 부품의 위치와 선택 확률을 정하는 함종 레시피 10개 | 조립 설명서 |

파일 이름(확장자 뺀 것)이 그 부품이나 함종의 이름이에요. JSON이 깨졌거나 꼭 있어야 할 칸이 빠지면, 어느 파일의 무엇인지 알려 주고 멈춰요.

## 부품

부품 종류는 JSON의 `"kind"`가 정해요. 선체와 뱃머리는 `kind` 없이 생김새로 알아봐요(`spine`이 있으면 선체, `segments`가 있으면 뱃머리). 둘 다 아니고 `kind`도 없으면 팔이에요.

### 선체 (`hull_*`)

배의 몸통이에요. 가운데 상자(`base`)에서 앞뒤로 마디(segment)를 늘여 만들어요.

[전투기 레시피](../shipkit/roles/fighter.json)에서 기본형의 조립과 관련된 항목을 발췌했어요. 공통 `hull`과 `nose`는 각 세력의 후보로 교체돼요. 실제 조립에 쓰이는 후보 수는 [함종표](04_roles.md#한눈에)에서 확인할 수 있어요.

```json
{"proportions": [1.1, 1.0, 0.72],
 "spine": {"front": [{"len": 1.0}, {"len": 0.9, "scale": [0.86, 0.88]}],
           "rear":  [{"len": 0.8}, {"len": 0.25, "scale": [1.35, 1.2]}, {"len": 0.9}, {"len": 0.25, "scale": [0.88, 0.88]}]},
 "anchors": {"second": "F1"}}
```

| 칸 | 뜻 |
|---|---|
| `proportions` | 가운데 상자의 `[길이, 너비, 높이]` 비율 |
| `spine.front`, `spine.rear` | 앞뒤로 늘일 마디 목록. 앞 마디는 `F0`, `F1` …, 뒤 마디는 `R0`, `R1` …이라는 이름이 붙어요 |
| `chamfer` | 모따기 폭(긴 모서리를 깎는 비율). 없으면 배마다 0.15~0.3. 화물선·항모처럼 옆면이 넓어야 하는 선체는 0.1~0.14 |
| `anchors` | 이 선체에서 이름 붙은 자리가 어느 마디인지 (아래 "자리") |

마디 하나의 칸이에요.

| 칸 | 뜻 |
|---|---|
| `len` | 길이 |
| `scale` | 끝면의 `[너비, 높이]` 배율. 1보다 작으면 좁아지고, 크면 넓어져요 |
| `continuous_chamfer` | 폭이 급변하는 짧은 마디에서 길이 방향 모따기를 이어요. [커세어 전함](../shipkit/parts/hull_anvil.json)의 `F1`·`R1`처럼 앞뒤 모따기가 겹칠 때 `true`로 지정해요. 기본값은 `false`예요. |
| `offset_z` | 끝면을 위(+)나 아래(-)로 옮기기 (높이 × 길이에 대한 비율) |
| `rot_y` | 끝면을 각도만큼 숙여, 다음 마디부터 그 방향으로 자라게 (앞 마디는 +면 코가 아래로) |
| `ribs` | `[수, 줄임]`: 주름 |
| `extra` | 원본 생성기의 덧마디 |

`scale`, `offset_z`, `rot_y`가 없는 마디가 옆과 위가 평평한 **곧은 마디**예요. 포탑, 함교, 팔 같은 부품은 곧은 마디에만 제대로 붙어요. 비스듬한 면에 걸린 부품은 말없이 빠지므로, 부품이 올라갈 마디는 곧게 두세요.

### 뱃머리 (`nose_*`)

선체 앞에 이어 붙는 마디 목록이에요. 칸은 선체 마디와 같아요.

```json
{"segments": [{"len": 0.5, "scale": [0.6, 0.9]}, {"len": 0.45, "scale": [0.55, 0.6], "offset_z": -0.1}]}
```

뱃머리 마디도 `F` 번호를 이어받아요. 선체 앞 마디가 2개면 뱃머리 마디는 `F2`, `F3` …이에요. 뱃머리 마디에는 덧붙은 혹(pod)을 달지 않아요. `nose_mount`는 드릴을 평평한 면에 달려고 만든 짧고 곧은 뱃머리예요.

### 그 밖의 부품

| 종류 (`kind`) | 무엇 | 주요 칸 | 예 |
|---|---|---|---|
| (없음) 팔 | 옆으로 뻗는 구조물. 끝면이 새 자리가 돼요 | `span` 길이, `sweep` 뒤로 젖힘, `cant_deg` 전진각(지정하면 우선), `twin` 지지대 사이를 뚫음, `chord` 뿌리와 끝 폭, `thick` 두께, `name` 끝 자리, `lift`, `sections` | `arm_canted`, `arm_sponson`, `arm_stub`, `mining_arm` |
| `fin` | 등에 얹는 낮은 덩어리 (꼬리날개가 아님) | 팔과 같음 | `keel_dorsal` |
| `nacelle` | 엔진 통. 뒤에 노즐(대칭이라 한 쌍씩) | `radius`, `length`, `pylon` 받침 높이, `pylon_chord`, `shift_x`, `plates` 긴 면에 장갑판, `nozzles` 노즐 수(1 또는 `[가로, 줄]`), `sides: 8` 팔각 통, `intake: "halo"` 금테 빛 고리 흡입구, `louver` 비늘창 띠 수 | `nacelle`, `nacelle_heavy`, `nacelle_louver`, `nacelle_halo`, `nacelle_prism` |
| `turret` | 선체 위(또는 아래)의 무기 | `weapon` (`cannon`, `laser`, `missile`, `railgun`, `rail_cannon`, `rotary`, `rocket`), `count` 한 줄에 몇 문, `barrels` 포신 수, `size`, `face: "bottom"` 배 밑, `launcher: "torpedo"` 또는 `"vls"`, `tubes`, `length`, `coils`, `fixed: true` 도는 무기(`cannon`, `laser`, `rail_cannon`, `rotary`)를 고정포로 (커세어 전투기 붐 아래 개틀링) | `turret_dual`, `laser_turret`, `railgun`, `torpedo_tubes`, `turret_rail`, `turret_rotary`, `rocket_pod`, `vls_cells` |
| `tipgun` | 팔 끝에 다는 고정 무기 | `weapon`, `drop` | `gun_cannon`, `gun_laser`, `missile_rail` |
| `bridge` | 함교, 지휘 블록, 배 밑 용골 | `unit: "hull"` 선체 크기 기준, `foot` 바닥 비율, `tiers` 층 목록, `band` 창문 띠, `wings` 띠가 옆으로 벌어짐, `roof`, `shift_x`, `face: "bottom"` 아래로, `visor` 띠가 검은 유리(커세어·소버린), `trim` 지붕 테가 금 | `bridge_small`, `command_block`, `ventral_keel`, `bridge_flush`, `bridge_visor`, `bridge_panoramic`, `command_flush`, `command_visor`, `command_panoramic`, `bridge_cab_trim` |
| `canopy` | 전투기 조종석 유리 | `foot`, `height`, `shift_x`, `tiers` 유리 층 목록 `[높이, 길이 배율, 너비 배율, 뒤로 물림]`, `frame` 유리 판마다 금속 테(두께 비율) | `canopy`, `canopy_visor` (커세어: 테 두른 어두운 유리 두 층) |
| `sight` | 뱃머리 아래 붉은 광학 조준경 (커세어 전투기, `tip`) | `lens` 큰 렌즈 반지름(선체 크기 비율) | `sight_red` |
| `belt` | 옆면 장갑 띠 | `cover` 덮는 비율, `depth`, `drop`, `slope` | `belt_plate`, `belt_heavy` |
| `sensor` | 정찰·탐사형 안테나와 지지대 | `span` 폭과 `height` 높이는 선체 높이 기준. `array`에 따라 `regular` 수신판 두 줄, `outlaw` 격자, `sovereign` 광학 렌즈. `panels`는 판 또는 격자 칸 수 | `sensor_array` |
| `cargo` | 화물. `shape`로 모양을 골라요 | 상자 선반(기본), `tank`, 척추를 두르는 `ring`·`sphere`, 광석 통 `hopper`. `count`, `rows`, `cover`, `gap`, `sides`, `ends`, `ratio`, `wall`, `heap`, `rubble` 등. `hopper`에 `sealed: true`면 광석 더미 대신 해치 덮개(`hatches` 해치 수, `cover_h` 높이) | `cargo_rack`, `cargo_tank_ring`, `cargo_sphere`, `ore_hopper`, `ore_hopper_sealed`, `ore_store_sealed` |
| `cargo` · `shape: cowl` | 금테를 두른 밀폐형 포드 하나 | `rows: 1`, `cover`, `gap`, `rack` | `cargo_cowl` |
| `hangar` | 옆면 격납고 (소버린 배는 칸 테가 금) | `count` 가로 칸 수, `rows` 층 수, `taper` 바깥면 길이 비율, `cover`, `plate`, `mouth`, `frame`, `depth` | `hangar_bays`, `hangar_bays3`, `hangar_split` |
| `deck` | 비행갑판 (활주로, 표시등, 뒤쪽 격납 블록) | `cover`, `height`, `slope`, `runway`, `lights`, `hangar` | `deck_flight`, `deck_wide` |
| `drill` | 뱃머리 드릴 | `size`, `length`, `tiers` 단 수, `teeth` 이빨 수 | `drill_head`, `drill_long` |
| `cutter` | 채굴 팔 끝의 작은 드릴. `beam: true`면 드릴 대신 빛나는 렌즈 방출기(소버린 광학 채굴) | `radius`, `length`, `size`, `head`, `tiers`, `teeth`, `shift_x`, `beam` | `cutter_head`, `cutter_beam` |
| `prow` | 뱃머리 끝의 세력 뱃머리: 두 갈래 레일(`style: "rail"`, 가운데 레일건), 빛 홈(`"lance"`, 프리즘 빔), 전투기 코(`"fighter"`) | `style`, `weapon`, `length`, `channel` 홈 폭, `slot`, `floor`, `taper` | `prow_rail`, `prow_lance`, `prow_fighter`, `prow_needle` |
| `boom` | 커세어 우현 무장 붐 (한쪽만, 05 "커세어 붐과 기관실") | `length`, `width`, `height`, `out` 선체와 띄운 거리, `shift_x`, `z`, `top`·`bottom`·`front` 무기(`weapon`, `count`, `size`, `tubes` …), `drill` 붐 앞끝의 드릴(`size`, `head`, `tiers`, `teeth`: 커세어 채굴선), `gatling` 앞면 위 바깥의 6연장 고정 개틀링(`size`, `barrel`, `y`, `z`), `rockets` 앞면 아래 안쪽의 로켓 포드(`tubes` `[가로, 세로]`, `length`, `w`, `h`, `y`, `z`, `sunk` 앞면 뒤로 묻힌 깊이, 포드 길이 배수): 둘 중 하나라도 있으면 붐 앞이 평평한 장갑판, `brow` 윗판 앞에 얹어 무기 위로 내민 장갑 이마(붐 높이 비율), `lamp` 붐 바깥 옆면의 우현 항해등(앞에서 길이의 몇 할). `out`이 0.05 이하면(선체에 붙은 붐) 버팀대가 없어요 | `boom_ordnance`, `boom_rotary`, `boom_turret`, `boom_torpedo`, `boom_drill`, `boom_fighter` (앞에 개틀링과 로켓 포드) |
| `bay` | 커세어 좌현 트러스 기관실 (한쪽만) | `depth`, `spheres` 저온 구 수, `radiators` 방열판 수, `core` 빛나는 노심(`core_r` 반지름, `core_h` 높이 비율), `bays` 기둥 칸 수, `rise` 위로 솟는 높이, `roof` 우리 위 구리 방열판 수(`roof_from`부터 두 줄); `cage`와 `armour`를 함께 쓰면(커세어 전투기) 우리가 선체에 박혀요: 기둥·버팀·위 갈빗대가 티타늄색, 열린 윗면에도 X자 버팀, 앞쪽에 은빛 구, 그 뒤에 기둥 높이 창살을 두른 노심, `roof`는 뒤쪽 `roof_len` 길이를 가로지르는 구리 널, 우리 뒤에 우리보다 높은 고물 덩어리, 밑에 바깥으로 내민 턱(`ledge` 높이 비율), 위에 굵은 테; `pod` 방열 통(`length`, `radius`, `out`, `shift_x`, `z`, `fins` 구리 고리 수, `pipes` 구리 관 수, `drop` 우리 밑 틈(0이면 버팀 없이 턱에 붙음), `cowl` 앞을 반지름의 몇 배로 벌려 깊은 흡입구, 구리 소매): `cage: true`면 우리 밑에 매달고, 아니면 우리 대신 옆에 띄워요; `lamp` 고물 덩어리 바깥면의 좌현 항해등(`armour`와 함께) | `bay_truss`, `bay_small`, `bay_reactor`, `bay_fighter` (우리, 밑에 파이프 통) |

값은 대부분 붙는 면이나 선체에 대한 비율이에요. 그래서 같은 부품이 작은 배와 큰 배에 모두 맞아요. 포탑 크기는 그 면의 크기와 부품을 달기 전 맨 선체의 높이로 정해요.

**한 마디에 위 부품은 하나:** 함교, 포탑, 갑판, 지휘 블록, 조종석, 드릴은 그 마디의 가장 큰 위쪽(또는 앞쪽) 면 하나에만 서요. 지휘 블록과 포탑을 한 덩어리에 두려면 그 덩어리를 곧은 마디 둘로 나눠요(`hull_carrier_twin`, `hull_pusher`).

**짓는 순서:** 장갑 띠, 화물 선반, 격납고, 광석 통은 맨 나중에 지어요. 팔과 엔진 통이 옆면에서 자라기 때문에, 먼저 쓰면 팔이 설 자리가 없어져요. 팔이나 엔진 통이 이미 쓴 면, 비스듬한 면에는 장갑 띠를 달지 않아요.

## 함종 레시피

```json
{"name": "fighter",
 "size": [5, 8],
 "shape_ranges": {"front": [0.84, 1.24], "rear": [0.82, 1.24]},
 "tris": [2200, 4200],
 "hull": ["hull_fighter", "hull_slim", "hull_brick", "hull_dart", "hull_delta", "hull_boom"],
 "nose": ["nose_needle", "nose_wedge", "nose_snub"],
 "engines": [1, 2],
 "slots": [
   {"at": "F0", "pick": ["canopy_visor", "canopy_visor", "canopy_visor_long"], "chance": 1.0, "looks": ["outlaw"]},
   {"at": "boom", "pick": ["boom_fighter", "boom_fighter", "boom_fighter_gatling", "boom_fighter_rockets"],
    "chance": 1.0, "looks": ["outlaw"]},
   {"at": "bay", "pick": ["bay_fighter", "bay_fighter", "bay_fighter_open"], "chance": 1.0, "looks": ["outlaw"]},
   {"at": "tip", "pick": ["sight_red"], "chance": 1.0, "looks": ["outlaw"]},
   {"at": "tip", "pick": ["prow_fighter", "prow_fighter", "prow_fighter_long", "prow_fighter_blunt"], "chance": 1.0,
    "looks": ["regular"]},
   {"at": "R0", "pick": ["arm_canted", "arm_canted", "arm_canted_long", "arm_canted_short"], "chance": 1.0,
    "looks": ["regular"]},
   {"at": "wingtip", "pick": ["gun_cannon", "gun_cannon", "missile_rail", "nacelle"], "chance": 1.0,
    "set": {"radius": 0.15, "length": 1.1, "pylon": 0.08, "pylon_chord": 0.4}, "looks": ["regular"]},
   {"at": "tip", "pick": ["prow_needle", "prow_needle", "prow_needle_short"], "chance": 1.0, "looks": ["sovereign"]},
   {"at": "R0", "pick": ["arm_cantilever", "arm_cantilever", "arm_cantilever_wide", "arm_cantilever_short"],
    "chance": 1.0, "looks": ["sovereign"]},
   {"at": "wingtip", "pick": ["nacelle_prism", "nacelle_prism", "gun_laser"], "chance": 1.0, "looks": ["sovereign"]}],
 "pod_rate": 0.0,
 "must": {"has": ["arm_"], "not": ["bridge_", "turret_"]},
 "windows": false,
 "marks": {"digits": 2, "emblems": [1, 7], "side_emblem": 0, "labels": 0.12},
 "looks": {"regular": {"hull": ["hull_split_interceptor", "hull_split_interceptor", "hull_split_interceptor_long",
                                 "hull_split_interceptor_wide"], "nose": ["nose_mount"], "shape_ranges": {"span": [0.88, 1.19], "cant_deg": [-4, 6]}},
           "outlaw": {"hull": ["hull_corsair_fighter", "hull_corsair_fighter", "hull_corsair_fighter_long",
                               "hull_corsair_fighter_heavy"],
                      "nose": ["nose_chisel_fighter", "nose_chisel_fighter", "nose_chisel_short", "nose_chisel_long"],
                      "anchors": {"boom": "base", "bay": "R0"}, "engines": [2, 2], "beacon": "amber",
                      "must": {"has": ["boom_", "bay_", "sight_"], "not": ["bridge_", "turret_"]},
                      "marks": {"labels": 0.12, "digits": 2, "number_at": "top", "accent": "band", "tally": 0.8,
                                "band": {"at": [0.24, 0.36], "width": 0.08, "tilt": -20}},
                      "shape_ranges": {"boom_shift": [-0.14, 0.17]}, "rough": 0.1, "machinery": 0.1},
           "sovereign": {"hull": ["hull_ace_twin_needle", "hull_ace_twin_needle", "hull_ace_twin_needle_long",
                                  "hull_ace_twin_needle_wide"], "nose": ["nose_mount"],
                         "shape_ranges": {"span": [0.82, 1.24], "sweep": [-0.2, 0.2]}}}}
```

[세력 선택](../shipkit/catalog.py)은 `looks`의 `share` 비율을 적용해요. 세력별 항목이 공통 항목을 덮어쓰고 `shape_ranges`는 아래의 병합 규칙을 따라요. 슬롯에 `looks`가 없으면 모든 세력에 적용하고, 있으면 해당 목록의 세력만 사용해요. 색은 `paint.FACTIONS`에서 정해요.

- 목록에 같은 이름을 두 번 적으면 그만큼 자주 뽑혀요. 전투기는 컨셉 그림의 모양(`hull_corsair_fighter`, `prow_fighter` 같은 원래 부품)을 두 번 적어 가장 자주 나오게 하고, 길이·너비·팔·무장이 다른 변형을 한 번씩 적었어요(04 "fighter").
- 기본형은 선체와 뱃머리에 없는 자리를 건너뛰어요. 계열형은 필요한 자리가 빠지면 오류를 내요.
- 자리가 목록이면(`["F0", "base", "R0"]`) 한 번 고른 부품을 그 자리마다 붙여요(전함 옆 장갑).
- 슬롯은 적힌 순서로 하나씩 난수를 써요. 그래서 슬롯을 끼워 넣거나 순서를 바꾸면 그 함종의 배가 달라져요.
- `"tris"`는 `game` LOD0 삼각형의 `[목표 아래 끝, 예산]`이에요(디자인 시스템 `tokens/silhouettes.json`의 `game_lod0_tris_target`을 옮겨 적음). 예산을 넘는 배는 균형 검사가 다른 변형으로 다시 짓고, `check`는 넘는 배를 실패로, 아래 끝보다 가벼운 배를 수로만 알려요. 무거운 부품을 더하면 다시 짓는 배가 늘어요.
- `"rough"`, `"machinery"`는 세력의 거친 정도(장식 없는 면에 한 번 더 뽑을 확률)와 판 사이 기계 덩어리 비율(`geometry.blueprint.LOOKS`)을 이 함종만 바꿔요. 커세어 전투기는 둘 다 0.1이에요(커세어 기본 0.35: 붐과 우리가 이미 무거워서 예산을 넘었어요).
- `"marks"`의 `"number_at": "top"`은 번호를 뱃머리 윗면 가운데에(앞에서 읽히게; 띠가 있는 배는 흰 번호), `"accent": "band"`는 커세어 강조 사선 대신 뱃머리를 감싸는 넓은 띠를 칠해요(`"band"`: `at` 코끝에서 띠 가운데까지 선체 길이 비율 목록(코 앞으로 나온 총은 빼고 잰 길이), `width` 선체 길이 비율, `tilt` 기울기: +는 윗면이 뒤로, −는 앞으로). `"tally"`는 커세어 배에 격추 표시를 붙일 확률(기본 0.45)이고, 번호가 윗면에 있으면 격추 표시는 코 옆면에 따로 붙어요. 셋 다 커세어 전투기(`type2_corsair_fighter`의 흰 `44`, 번트오렌지 띠 둘, 코 옆 격추 표시)가 써요. 커세어 전투기의 선체 `hull_corsair_fighter`는 자기 `anchors`로 붐을 F0, 우리를 base에 달아요(레시피의 `boom`·`bay`를 덮어씀).

### 기본형의 적재 치수 (`hold_ranges`)

수송선과 대형 화물선의 `looks.<세력>.hold_ranges`에 부품별 치수 범위를 적어요. 예를 들어 `"cargo_spindle": {"cover": [0.63, 0.99], "gap": [0.05, 0.14]}`는 앞뒤 묶음의 길이와 간격을 각각 정해요. 두 축의 비율을 받는 선반은 `cover`에 범위 두 쌍을 적어요.

장비 선택을 마친 후 씨앗·부품·장착 위치·치수마다 별도 난수를 써요. 결과는 설계도 `hold_layout`에 `cargo_spindle@F0`처럼 기록해요. 조립할 때 부품 기본값, 해당 위치의 치수, 장착 명세의 직접 지정값 순으로 덮어써요. 계열형에는 적용하지 않아요. 장비 일치율은 계속 `parts`만 비교하므로 치수 차이만으로 장비가 다르다고 세지 않아요.

### 기본형의 선체와 장비 치수 (`shape_ranges`)

전투기·호위함·순양함·채굴선과 이지스·소버린의 코르벳·구축함·전함은 장비를 고른 뒤 각 치수를 `shape.<이름>`이라는 독립 난수로 뽑아 설계도의 `shape`에 저장해요. 계열형과 이 필드가 없는 예전 설계도에는 적용하지 않아요. `parts`의 직접 지정값이 우선해요.

세력별 `looks.<세력>.shape_ranges`는 함종의 공통 치수에 해당 세력의 치수를 더해요. 같은 항목은 세력 설정이 우선해요. 예를 들어 이지스 구축함은 공통 `rear`와 `engine_gap`에 `front`를 더해요. 커세어 구축함처럼 빈 객체 `{}`를 지정하면 공통 치수도 적용하지 않아요. `proportion_ranges`는 세력별 목록 전체를 쓰므로 커세어 순양함처럼 `[]`를 지정하면 중앙 마디의 기본 비율을 유지해요. [함종별 전후 비교](../plans/archive/29_fleet_review.md#함종별-전후-비교)에서 같은 씨앗의 변화를 볼 수 있어요.

| 치수 | 조립에 쓰는 방법 |
|---|---|
| `front`, `rear` | 기수를 포함한 앞 마디와 뒤 마디의 길이 배율이에요. 가운데 마디와 장착 위치 이름은 유지해요. |
| `span`, `sweep` | 지지대·절삭 팔의 길이 배율과 뒤로 물리는 양의 증가분이에요. 증가분은 뿌리 면 길이 기준이고 음수는 앞으로 이동해요. |
| `cant_deg`, `lift` | 이지스 전투기는 기존 전진각에 −4°~+6°를 더하고, 이지스 코르벳의 이중 지지대는 최대 ±6°를 더해요. 소버린 코르벳은 지지대 길이의 ±10% 범위에서 끝 높이를 조절해요. |
| `engine_gap` | 선체에 직접 단 엔진의 기본 받침 길이에 더하는 조립 단위예요. 팔 끝의 엔진 간격은 팔 길이로만 정해요. |
| `engine_shift` | 선체에 직접 단 나셀의 `shift_x`에 더해요. 양수는 선수 쪽으로 옮겨요. 이지스 전함은 ±0.24, 소버린 전함은 ±0.18 조립 단위예요. |
| `boom_gap`, `boom_shift` | 선체와 붐 사이 간격의 배율과 앞쪽 이동량의 증가분이에요. 이동량은 장착 면 길이 기준이에요. |
| `drill`, `wall`, `cover` | 드릴 길이, 광석통 벽 높이, 통의 앞뒤 길이에 곱해요. 드릴을 교체해도 배율은 같고 부품별 기본 길이가 달라져요. |

소버린 타격형의 `tipgun.drop`은 임무 장비에 직접 지정해요. 포드 치수 단위 `h`의 0.62배만큼 아래로, 팔 끝 폭의 0.14배만큼 앞으로 내려 달아요. 경사진 받침이 팔 끝과 포드 안쪽에 걸치고, 총구의 발사 위치도 포드와 함께 이동해요.

### 계열과 형식 (`family`)

각 [함종 레시피](../shipkit/roles)의 `looks.<세력>.family`는 `--variant`를 지정할 때 적용해요. `id`는 계열 이름, `hull`과 `engines`는 공통 선체와 주 엔진 수예요. 공통 `slots`에 `variants[형식]`의 자리를 이어 붙여요. `all`의 파일 번호는 형식을 적은 순서에 따라 정해지므로 새 형식은 뒤에 붙이세요. 계열에서 존재하지 않는 장착 위치를 쓰면 오류가 나요.

`proportion_ranges`는 중앙 마디 길이·폭·높이의 배율 범위를 `[[최소, 최대], …]` 순서로 담아요. 계열 안에 값이 있으면 우선하고 없으면 함종 설정을 써요. 별도 난수로 계산한 실제 세 값이 설계도의 `proportions`에 기록돼요. 선체의 나머지 마디 길이는 유지하므로 중심부와 앞뒤의 비율이 바뀌어요. 균형 검사에서 재시도할 때 계열의 단면과 모따기 값은 그대로예요.

계열 자리의 `chance` 기본값은 1이에요. `set`에 공통 설정을 쓰고 `options`에 서로 어울리는 설정을 한 묶음씩 넣어요. 예를 들어 정찰형은 넓은 안테나에 한 줄 6판, 좁은 안테나에 4판을 써요. 기수와 길이는 계열 씨앗으로, 장비 설정은 계열 씨앗과 형식으로 고정해요. 균형 검사에서 다시 지을 때도 이 값은 유지돼요.

### 이름 붙은 자리 (`anchors`)

선체마다 마디 배치가 달라요. 그래서 레시피는 마디 번호 대신 `main`, `second`, `drive` 같은 이름에 부품을 달고, 그 이름이 어느 마디인지는 세 곳에서 정해요. 뒤에 오는 것이 이겨요.

1. 키트 기본: `tip` = 뱃머리의 마지막 마디
2. 레시피의 `anchors`: 예) 전함 `{"main": "F0", "second": "F1", "third": "R0", "drive": "R1", "flank": ["F0", "base", "R0", "R1"]}`
3. 선체 파일의 `anchors`: 예) `hull_hammer`는 `"main": "F3"`(앞쪽 머리에 주포)

선체 파일의 `anchors`로 두 가지를 더 할 수 있어요.
- 마디 이름 자체를 옮기기: `hull_boom`의 `"F0": "F3"`은 `F0`에 달 조종석을 앞 덩어리 `F3`에 달아요.
- 빈 목록으로 자리 비우기: `hull_broadstern`의 `"R1": []`는 넓은 엔진부 앞에 팔을 달지 않아요.

그래서 레시피 하나가 모양이 다른 선체 여럿에 맞아요.

## 수동으로 선택할 수 있는 부품

[공통 선택 규칙](../shipkit/catalog.py)의 `part_choices()`는 아래 후보 중 세력별 슬롯의 `pick`에 있고 실제 부품 파일이 존재하는 것만 반환해요. 가중치용으로 중복된 항목은 한 번만 표시해요. 계열형과 나머지 함종은 자동 선택을 사용합니다.

| 함종 | 세력 | 위치 | `--part` 값 |
|---|---|---|---|
| 전투기 기본형 | 이지스 | `R0` | `arm_canted_short`, `arm_canted`, `arm_canted_long` |
| 채굴선 기본형 | 전체 | `tip` | `drill_head`, `drill_long` |

`tip`은 각 선체와 기수의 앞 마디 수를 합쳐 실제 마지막 `F` 마디로 바꿔요. 자동 생성이 끝난 설계도에서 그 위치와 후보 이름에 맞는 부품이 정확히 하나일 때만 복제본을 고칩니다. 레시피와 원래 부품 파일은 유지합니다.

## 새로 더하기

### 새 부품

1. 비슷한 부품 파일을 복사해서 `shipkit/parts/<이름>.json`으로 저장해요.
2. 값을 바꿔요.
3. 쓸 레시피의 `pick` 목록에 그 이름을 넣어요.

### 새 함종

1. 가장 비슷한 레시피를 복사해서 `shipkit/roles/<이름>.json`으로 저장해요. 키트는 `roles` 폴더를 직접 읽어서, 파일만 넣으면 `--roles <이름>`으로 뽑을 수 있어요.
2. 옵션 없이 `build`할 때도 뽑히게 하려면 `shipkit/profiles.py`의 `ROLES`에 이름을 더해요.
3. 게임 시제품에서 쓰려면 `godot/prototype/ship.gd`의 함종 표와 `battle/formation.gd`의 함대 구성에도 더해요.

### 새 모양

드릴, 탱크 고리처럼 지금 없는 모양은 `shipkit/geometry/`의 해당 부품 모듈(무기는 `weapons.py`)에 짓는 함수를 더하고, `shipspec.build`에서 그 `kind`를 부르게 해야 해요. [10 개발 안내](10_dev_guide.md)의 규칙(면 태그, 난수 흐름, 메시 순서)을 따라요.

### 더한 뒤에는

```bash
python shipkit.py check --per-role 15
```

기본 10개 함종이면 총 150척을 대상으로 `must`, 엔진 노즐 수, 균형, 사격 범위, 삼각형 예산을 확인해요. 그림을 뽑을 때는 기존 묶음과 다른 출력 폴더를 고르세요.

```bash
python shipkit.py build --profile game --roles fighter --per-role 8 --preview --out out/recipe-review
```

레시피를 고치면 **그 함종의 배는 같은 번호라도 달라져요.** 다른 함종은 그대로예요. 게임에 이미 넣은 배가 바뀌면 안 되면, 고치기 전과 후의 `fleet.json`을 비교해 보세요.
