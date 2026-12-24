# shipkit 3D 우주선 디자인 시스템

**한국어** · [English](README.en.md)

3D 우주선 모델링(수동 Blender 작업 및 `shipkit` 절차적 생성 파이프라인·Godot 전투 프로토타입)에 바로 적용할 수 있도록 **3대 세력 외형·실루엣·재질·무기·기술 규격**을 정리한 디자인 시스템입니다.

게임 배경의 색과 거리별 표현은 [우주 배경과 천체](05_celestial.md)를 참고하세요.

## 한눈에 보는 3대 세력

| 구분 | TYPE 1 · 이지스 스텔스 네이비 | TYPE 2 · 아이언 오비탈 커세어 | TYPE 3 · 소버린 에테르 |
|---|---|---|---|
| **코드명 / `look`** | `vanguard` (`regular` 리파인) | `corsair` (`outlaw` 리파인) | `sovereign` (신규 3번째 `look`) |
| **핵심 컨셉** | 최정예 우주 해군 · 칼각 스텔스 거함거포 | 중화기 화력 × 순수 궤도 비대칭 해적함 | 슈퍼카 유선형 · 주인공 에이스 하이테크 |
| **대칭성** | 좌우 대칭 (쌍갈래 포크 선수) | **좌우 비대칭** (우현 중화기 / 좌현 궤도 공학) | 좌우 대칭 (이중 세라믹 분할 외장) |
| **대표 컬러** | 슬레이트 티타늄 · 오프화이트 · 크림슨 띠 | 다크 그라파이트 · 티타늄 · 구리 방열판 · 번트오렌지 | 세라믹 펄화이트 · 카본 옵시디언 · 샴페인 골드 |
| **발광 포인트** | **아이스 시안** (`#38E8FF`) | **용융 앰버·오렌지** (`#FF8C1A`) | **일렉트릭 터콰이즈** (`#00F0D4`) |
| **전용 무기** | 전자기 레일건 · 스마트 유도 미사일(VLS) | 중구경 실탄 · 로터리 개틀링 · 로켓 · 중어뢰 | 연속 프리즘 빔 · 고속 펄스 레이저 · 자율 비트 |
| **전투 역할** | 초장거리 정밀 저격 · 일제 사격 | 근·중거리 압도적 물리 탄막 · 폭발 폭딜 | 즉발 광학 절단 · 기동 표적 초정밀 추적 |

---

## 폴더 구성

```text
design_system/
├── README.md                    # 지금 보고 있는 마스터 인덱스
├── 01_principles.md             # 공통 3D 우주선 조형 원칙 · 좌표계 · LOD/트라이앵글 예산
├── 02_factions.md               # 3대 세력 아트 바이블 (실루엣 · 부품 문법 · 10함종 적용표)
├── 03_weapons.md                # 3대 무기 체계 3D 규격 · 소켓 · Godot VFX & 상성 밸런스
├── 04_shipkit_blueprint.md      # shipkit 코드/JSON 및 Godot 프로토타입 적용 로드맵
├── tokens/
│   ├── palette.json             # HEX · sRGB · shipkit HLS [h,l,s] · PBR 재질 토큰
│   ├── silhouettes.json         # 비율 · 모따기 · 대칭/비대칭 규칙 · 10함종 크기/LOD 예산
│   └── weapons.json             # 세력별 무기 3D 특성 · 소켓 규격 · Godot 전투/VFX 수치
└── references/
    ├── README.md                # 레퍼런스 이미지 목록 및 하이브리드 조합 가이드
    ├── type1_vanguard_battleship.jpg
    ├── type1_vanguard_fighter.jpg
    ├── type2_corsair_battleship.jpg
    ├── type2_corsair_fighter.jpg
    ├── type3_sovereign_battleship.jpg
    └── type3_sovereign_fighter.jpg
```

---

## 3D 우주선 제작 시 빠른 체크리스트

새 선체·부품·함선을 만들 때마다 아래 6가지를 먼저 확인합니다.

1. **순수 무중력(Zero-G) 확인:** 얇은 비행기 삼각 날개, 수직 꼬리날개, 바다 군함형 높은 함교탑/돛대, 밑면이 텅 빈 흘수선 구조가 없는지 확인 ([01_principles.md](01_principles.md)).
2. **세력 실루엣 일치:** 48px 원거리 실루엣만 봐도 `vanguard`(대칭 칼각 쐐기) / `corsair`(좌우 비대칭 궤도함) / `sovereign`(유선형·링 나셀) 중 어느 세력인지 구별되는지 확인 ([02_factions.md](02_factions.md)).
3. **토큰 컬러·재질 사용:** 임의의 색 대신 [tokens/palette.json](tokens/palette.json)의 세력별 `hls`와 PBR 거칠기/금속성 범위를 사용. 특히 `corsair`에 지상군 올리브 그린 금지.
4. **무기 교리 일치:** 세력에 맞는 무기 계통과 포탑 하우징 스타일을 적용하고, 포신 피벗·사격각(arc)·소켓 명명 규칙(`socket_<weapon>_N`) 준수 ([03_weapons.md](03_weapons.md)).
5. **스케일 단서(Scale Cues):** 4m 판 무늬 타일(`TILE_M = 4.0`), 전투기 외 함종의 선실 창문 발광, 좌현 빨강(+Y)/우현 초록(-Y) 항해등, 세력별 스텐실 마킹 확보.
6. **게임 최적화 규격:** [tokens/silhouettes.json](tokens/silhouettes.json)의 함종별 `game` LOD0 삼각형 예산, `MSFT_lod` 3단계(`0.5 / 0.25 / 0.12`), 원거리 2재질 `_FAR` 메시 전환 검증 통과.

---

## shipkit 구현 상태 (2026-12-20)

세력별로 유지할 부품은 [실루엣 토큰](tokens/silhouettes.json)의 `required_part_prefixes`에서 관리합니다. 함종 레시피에 변형을 더한 뒤 `python shipkit.py check --per-role 30`으로 각 세력의 함종별 10척을 검사하세요. [조형 예시](02_factions.md)와 [48px 비교 방법](../plans/archive/11_design_refinement.md)을 참고해 상면과 측면을 확인합니다. [무장 규격](03_weapons.md)에는 포탑의 회전 한계와 갑판 발사대의 이탈 경로를 정리했습니다.

이 디자인 시스템을 따라 키트를 바꾼 결과예요. [10단계 도입 기록](../plans/archive/2026-12-19.md)과 [세력별 조형 개선 기록](../plans/archive/2026-12-20.md)에 작업 경위를 남겼어요. [11단계 비교 결과](../plans/archive/11_design_refinement.md)에서 실루엣과 포탑 검사를, [사용 설명서](../docs/guide/README.md)와 [배의 기능](../docs/05_ship_features.md)에서 사용법과 구현을 확인할 수 있어요.

- **세력 = `look`:** `regular`(vanguard), `outlaw`(corsair), `sovereign`. 함종마다 번호 차례로 돌아가며 받아서 `_01` 이지스, `_02` 커세어, `_03` 소버린이에요. 레시피 `"looks"`로 비율과 세력별 선체·부품을 정해요. `fleet.json`의 `faction`과 `build --look`은 이 디자인 시스템의 이름(`vanguard`, `corsair`, `sovereign`)을 써요.
- **됨:** 세력 팔레트와 발광색, 금 테 재질(`trim`), 이지스 분할 선수(`prow_rail`, `hull_split_*`)·비늘창 나셀·매립 함교·전방 경사 팔, 커세어 우현 붐(`boom_*`)·좌현 트러스 베이(`bay_*`: 극저온 구, 구리 방열판, 앰버 노심)·바이저 함교·환형 노즐, 소버린 세라믹 블레이드 선체·프리즘 빔 선수(`prow_lance`)·파노라마 함교·헤일로 나셀, 세력별 포탑 하우징과 새 무기(`rail_cannon`, `rotary`, `rocket`, `vls`, `prism_beam`), 세력 마킹(줄, 사선, 금선, 소버린 문장), 세력 마감(`paint.FINISH`: 이지스 무광 티타늄, 커세어 단조 흑연, 소버린 새틴 세라믹 거칠기 0.48, 세력별 조종석 유리), 소버린 어깨의 흑요석 이음선(`cowl_seams`), 소버린 격납고 금테, 세력별 채굴(이지스 해치 덮은 광석 통, 커세어 열린 통과 드릴 붐, 소버린 봉인 저장고와 광학 채굴기), 커세어 전투기(합친 컨셉 그림 `references/type2_corsair_fighter.jpg`대로: 넓고 납작한 화살촉 선체 `hull_corsair_fighter`와 깎아 내린 코, 고물의 큰 엔진 둘, 선체에 붙인 우현 붐 `boom_fighter`의 장갑 이마와 머즐 브레이크 개틀링·벌집 로켓 포드·초록 등, 좌현에 박힌 긴 트러스 우리 `bay_fighter`(앞 은빛 구, 가운데 큰 호박색 노심, 뒤 구리 널, 높은 고물 덩어리의 붉은 등, 내민 턱)와 그 밑의 굵은 파이프 통, 티타늄 테 캐노피 `canopy_visor`, 붉은 조준경 `sight_red`, 코끝 뒤의 번트오렌지 띠 둘, 코 윗면의 흰 번호와 코 옆 격추 표시), 모든 배에 항해등 한 쌍(체크리스트 5: 없는 배는 다른 변형으로 다시 짓고 `check`가 `no nav lamps`로 잡아요), 비대칭 균형 검사(`check`의 `lopsided`, 폭의 12%), 함종별 `game` LOD0 삼각형 예산(레시피 `"tris"`: 넘는 배는 다른 변형으로 다시 짓고 `check`가 `over budget`로 잡아요), 시제품의 세력 무기 수치·세력 탄 색(`shot_color_hex`)·무기별 그림(`vfx`: 빔 지속 시간, 프리즘 흰 심, 레일건 줄기와 포구 고리, 로켓 일제 사격, 폭발 크기, 미사일 꼬리 색)·세력 대진 고르기.
- **아직:** 소버린 자율 비트(`drone_bay`: 키트에 그 소켓이 없어요), 시제품의 3파전(두 쪽 싸움만, 한쪽에 세력 둘까지).
- **토큰과 다른 점:** 꼭짓점 색(`COLOR_0`)은 선형 값이라 `palette.json`의 sRGB 숫자를 그대로 쓰면 밝게 떠요. 이지스는 소버린처럼 하얗게 보여서 그림을 보며 더 어둡게 골랐어요(옆면 밝기 0.27, 윗면 0.44). 커세어 불빛(`emissive_main`)은 토큰 색을 선형으로 바꾼 값을 써요(그대로 쓰면 Godot에서 흰빛이 도는 노랑). 구리(`thermal_copper`)와 번트오렌지(`accent_orange`)는 토큰 숫자 그대로예요: 선형으로 바꾸면 Godot에서 검붉은 갈색과 빨강으로 보이고, 그대로 쓰면 컨셉처럼 구리와 번트오렌지로 보여요. 조종석 유리(`pbr.canopy.tint_srgb`)는 이지스와 소버린은 그대로(Godot에서 푸른 유리, 금빛 유리), 커세어는 선형 값이에요(그대로 쓰면 갈색 판이라 해치처럼 보여서 컨셉의 어두운 바이저로). 비대칭 커세어의 표면 중심은 폭의 9.7% 안이에요(기준 12%, `check`가 배마다 재요). 삼각형 목표의 아래 끝은 세기만 해요: 150척 중 24척이 그보다 가볍고, 대부분 60~80 m 전함(5~6천, 키울 때 모양과 삼각형을 그대로 둠)이에요. 가벼운 건 성능 문제가 아니라서 예산의 위 끝만 지켜요.
