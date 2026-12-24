# 04. 세 세력 디자인 적용 로드맵 (10단계)

**한국어** · [English](04_shipkit_blueprint.en.md)

이 문서는 10단계에서 세 세력 디자인을 도입할 때 세운 계획입니다. 아래 단계와 수치에는 당시 제안도 포함됩니다. 적용한 내용과 남은 항목은 [구현 상태](README.md), 다음 작업은 [현재 개발 계획](../plans/development_plan.md)에서 확인하세요.

---

## 단계별 구현 계획

### Phase 1. 컬러·재질·3번째 `look` 기반 구축 (코드 수정 소규모, 시각 체감 최대)
- **`shipkit/paint.py`:**
  - `design_system/tokens/palette.json`을 기준으로 `regular`(vanguard) · `outlaw`(corsair) 팔레트 리파인 및 3번째 `look: "sovereign"` 추가.
  - 공통 재질에 고금속 트림 슬롯 `trim_metal`(금속성 `0.80`, 거칠기 `0.26`) 1개 추가 → 꼭짓점 색(`COLOR_0`)으로 `corsair`의 구리 방열판·구형 탱크와 `sovereign`의 샴페인 골드 트림을 공용 처리.
  - `sovereign`용 낮은 거칠기(세라믹 펄화이트) 분기 또는 `hull_mr` 거칠기 배율 조정.
  - `outlaw` 패치 목록(`PATCH`)에서 지상군 올리브/탁한 분홍 유발 색 제거 → 다크 그라파이트·브러시드 티타늄·번트오렌지 계열로 정돈.
- **`shipkit/roles.py` & `shipkit.py`:**
  - `build --look regular|outlaw|sovereign` 지원.
  - 레시피의 `"looks"` 가중치(예: `{"regular": 0.34, "outlaw": 0.33, "sovereign": 0.33}`) 도입(미지정 시 기존 `"outlaw"` 호환).
- **`shipkit/textures/make_decals.py`:**
  - 덩어리 강조색 대신 **얇은 직선 전술 스트라이프(TYPE 1)**와 **거친 사선 슬래시(TYPE 2)** 데칼 셀 추가.

### Phase 2. 세력별 시그니처 선체 & 부품 추가 (JSON + `shipspec.py` 핵심 파츠)
- **TYPE 1 (`vanguard`) 신규 파츠:**
  - 분할 쌍갈래 선수(`hull_split_wedge.json` + `prow_rail.json`).
  - 전방 경사 이중 지지대(`arm_canted*.json`)와 비늘창 추진 포드(`nacelle_louver.json`).
  - 매립형 스텔스 함교(`bridge_flush.json`).
- **TYPE 2 (`corsair`) 비대칭 궤도 파츠:**
  - `shipspec.py`에 **비대칭 슬롯 지원(`side: "+y" | "-y"`)** 도입 — `symmetrize` 이후에 비대칭 파츠를 빌드하거나, 좌(`+y`)/우(`-y`) 각각 전용 파츠를 배치하고 `centre_of_surface` 편차를 폭의 12% 이내로 제한.
  - 좌현 노출 트러스 베이 + 구형 극저온 탱크 + 구리 방열판 + 철창 용융 앰버 원자로 파츠(`bay_truss`).
  - 우현 중화기 연장 붐(`boom_ordnance`) + 환형 엔진 다발 + 바이저 캐노피(`canopy_visor`).
- **TYPE 3 (`sovereign`) 하이테크 파츠:**
  - 분할 세라믹 외장 + 중앙 터콰이즈 에너지 채널(`hull_sovereign_blade`, `hull_ace_twin_needle`).
  - 일체형 파노라마 바이저 함교(`bridge_panoramic`) + 캔틸레버 링(환형) 나셀(`nacelle_halo`, `smooth_round` 대상 포함).

### Phase 3. 3대 세력 전용 무기 파츠 & Godot 전투 이펙트 분화
- **`shipkit/weapons.py`:**
  - `look`별 포탑 하우징 스타일(스텔스 각진 하우징 / 중장갑 방패+제퇴기 / 세라믹 돔+골드 칼라) 분기.
  - 신규 무기 지오메트리 추가:
    - `_rotary` (6연장 로터리 개틀링 + 타공 방열 덮개, LOD2~3 단일 원통화)
    - `_rocket` (적층형 다연장 무유도 로켓 포드)
    - `shipspec.add_prow` (분할 선수 에너지 집속 채널)
    - `_vls` (매립형 수직/갑판 유도 미사일 셀)
  - 소켓 규격(`socket_<weapon>_N`, `extras.weapon`)은 기존 그대로 유지하므로 Godot 애드온(`ship_import.gd`) 수정 불필요.
- **`godot/prototype/ship.gd` & `fx.gd`:**
  - `WEAPONS` 테이블에 `rail_cannon`, `rotary`, `rocket`, `prism_beam`을 추가합니다. 중어뢰와 VLS는 `missile` 소켓에 `launcher`를 추가합니다. [토큰](tokens/weapons.json)의 중어뢰·VLS 전용 전투 수치는 향후 조정 목표입니다.
  - `COLORS`를 3세력 대응(시안 `#38E8FF` / 앰버 `#FF8C1A` / 터콰이즈 `#00F0D4`)으로 확장, 3파전 또는 선택 세력 대결 지원.
  - `fx.gd`의 `Streaks` + `Glows` MultiMesh 2개(드로우콜 2개) 유지한 채 `beam` 지속 시간 차등(`0.55s` 프리즘 빔 vs `0.12s` 펄스 레이저) 및 `rocket` 산포·`torpedo` 대형 충격파 적용.

---

## 매 단계 완료 검증 기준

각 Phase 종료 시 반드시 아래 4가지를 모두 통과해야 다음 단계로 넘어갑니다.

1. `python shipkit.py check --per-role 15` — 전 함종 **100% 통과** (사격각·노즐·균형 검사, 비대칭 선체 중심 편차 포함).
2. `python shipkit.py build --profile both --out out` — `game`/`hi` 빌드 및 `verify` 통과 + 두 번 빌드 시 **바이트 단위 동일(재현성)**.
3. **시각 비교 시트 확인:** Blender Cycles 렌더(`--preview`)로 3세력 × 주요 함종(전투기·구축함·순양함·전함)과 48px 원거리 실루엣을 나란히 놓고 소유자 확인.
4. **Godot 4.6+ 가져오기 및 전투 검증:** 새 가져오기 경고 `0`, LOD·그림자 메시 단계 일치, `_FAR` 전환 튐 확인, `proto --auto` 3렌더러 오류 `0`.
