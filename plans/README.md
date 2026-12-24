# Shipkit 개발 계획 목차

**한국어** · [English](README.en.md)

2026-12-24 갱신 · [현재 개발 계획](development_plan.md) · [최근 개발](#최근-개발) · [검증이 남은 단계](#검증이-남은-단계) · [완료한 단계](#완료한-단계) · [비교 표본](#비교-표본) · [진행 기록](#진행-기록)

공개 준비와 첫 사용 관찰, 기기별 검증은 [현재 계획](development_plan.md#지금-할-일)에서 관리합니다. 이전 단계의 결정과 측정 결과는 [22~30단계 기록](archive/22_30_plan.md)에 모았습니다.

## 최근 개발

**[33단계 · 0.1.0 품질과 설치 검증](development_plan.md#지금-할-일)** · Studio 첫 실행과 재시도, 함번, 천체 씨앗과 고리, 시트·슬라이스, 설치 복구와 배포본을 점검합니다.

**[32-7 · 첫 릴리스 준비](../docs/14_release.md)** · 소스 ZIP과 SHA-256 확인 파일을 만들고 설치·업데이트 방법, 크레딧과 제약을 한영 문서로 정리했습니다.

**[32-6 · 신규 설치 통합 검증](development_plan.md#지금-할-일)** · GitHub에서 새로 설치해 함선과 천체를 만들고 Godot에서 독립 실행, 기존 게임 갱신과 복구를 확인했습니다.

**[32-5 · GitHub Actions](../docs/09_quality.md#github-actions-자동-검사)** · 푸시와 PR의 빠른 검사, `main` 푸시와 수동 실행의 Windows 전체 검사를 [Shipkit CI](../.github/workflows/ci.yml)에 구성했습니다.

**[32-4 · 첫 실행 안내와 오류 복구](../docs/12_studio_screen_guide.md#첫-실행과-도구-확인)** · `F2`로 제작 경로와 작업별 도구 상태를 확인합니다. Godot 경로를 지정한 뒤 입력값을 유지한 채 실패한 작업을 다시 실행할 수 있습니다.

**[32-3 · Windows 설치와 환경 진단](../docs/guide/README.md#준비)** · `setup.cmd`로 전체 또는 2D 전용 환경을 만들고 `studio.cmd`로 실행합니다. `doctor`로 작업별 도구를 확인합니다. [다음 계획](development_plan.md#지금-할-일)

**[32-2 · 게임 배포와 라이선스](../docs/13_licenses.md)** · 내보내는 에셋에 따라 크레딧을 생성하고 Studio에서 출처 표시 방법을 안내합니다.

**[32-1 · Godot 프로젝트 덮어쓰기 방지](../docs/08_godot_projects.md#출력-폴더-선택과-갱신)** · `proto`와 `bench` 갱신 시 사용자 파일을 보존하고 적용 실패 시 복구합니다.

**[31단계 · Studio 사용성과 게임에 에셋 적용하기](31_studio_game.md)** · 31-1~7 구현 및 PC 검증 완료

- [31-1~2 완료](31_studio_game.md#31-1--결과와-다음-행동) · 선택한 결과를 구분하고 직접 만든 행성을 별도 게임 화면에서 재생합니다. [PC 검증과 자전 비교](31_studio_game.md#pc-검증-기록)
- [31-3a](31_studio_game.md#31-3a--행성-하나로-새-예제-만들기) · 행성 결과에서 곧바로 새 예제를 만들고 Studio를 종료한 뒤에도 다시 실행합니다.
- [31-3b~c](31_studio_game.md#31-3b--두-행성-배치와-교체) · 여러 행성을 배치하고 하나만 교체한 뒤 저장·복원합니다.
- [31-4~6](31_studio_game.md#31-4--함선과-항성계-연결) · 함선과 항성계까지 지원하고, 기존 Godot 프로젝트의 장면을 연결·갱신하거나 직전 상태로 되돌립니다.
- [31-7](31_studio_game.md#31-7--통합-검증과-첫-사용-관찰) · 기존 제작 경로, [장면 편집](samples/phase31_layout.png)과 [게임 실행](samples/phase31_game.png), 연결 교체와 복구를 검증했습니다.

## 검증이 남은 단계

| 단계 | 완료한 작업 | 남은 확인 |
|---|---|---|
| [15 · 함선 생성과 사용 편의성](15_generator_usability.md) | [15-7 씨앗 후보 탐색](15_generator_usability.md#15-7--씨앗-후보-탐색)까지 구현 및 자동 검사 | [15-6](15_generator_usability.md#15-6--통합-검증과-사용-안내)에서 처음 한 척을 만들고 비교·저장·복원하는 과정 관찰 |
| [24 · Studio 사용 경험](24_studio_ux.md) | [24-7 PC 통합 검증](24_studio_ux.md#24-7--통합-검증과-첫-사용-관찰)과 코드 리뷰 | [24-7](24_studio_ux.md#첫-사용-관찰표)에서 2D 변환·내보내기와 항성계 편집·복원 과정 관찰 |
| [31 · Studio 게임 적용](31_studio_game.md) | 새 예제, 2D 장면 저장과 기존 게임 연결·복구, PC 통합 검증 | [31-7 관찰표](31_studio_game.md#31-7--통합-검증과-첫-사용-관찰)에서 첫 사용 과제 4개 관찰 |

15·24단계는 [공통 관찰표](24_studio_ux.md#첫-사용-관찰표)에 순서대로 기록합니다. 모바일 성능, 마킹과 배경의 표시 품질, 오디오 장비 점검은 [실기 검증](development_plan.md#실기-검증)에서 따로 확인합니다.

## 완료한 단계

| 단계 | 주요 내용 |
|---|---|
| [30단계 · 행성 원근감](archive/30_planet_depth.md) | 항성계 배치와 시차, 구름·지형·지평선, 고리의 두께와 그림자, 선체 반사광 검수 |
| [29단계 · 함대 품질 검수](archive/29_fleet_review.md) | 300척의 형상과 장비, 세력별 표식, 2D 시트와 슬라이스, 전투 화면 검수 |
| [28단계 · 회전 품질과 성능](archive/28_refinement.md) | 이동·축소 중 추진광과 윤곽, 재질, 100척 렌더링, 축척 재사용과 Studio 반복 작업 |
| [27단계 · 게임용 슬라이스 품질과 사용성](archive/27_stack_polish.md) | 원본 연결, 실제 크기와 자동 회전, 네 가지 품질, 세력 재질, 피격과 발광, 메시 공유 |
| [26단계 · 슬라이스 고도화](archive/26_stack.md) | 표면 조명과 발광, 연속 회전 장면 내보내기, [전투 비교](archive/26_stack.md#캡처-비교), [PC 측정](archive/26_stack.md#회전-비용) |
| [25단계 · 2.5D 함선 제작](archive/25_ply2d.md) | 자유 회전, 사선 32방향, 방향별 발사점과 추진광, Studio 전환, [PC 측정](archive/25_ply2d.md#pc-검사-결과) |
| [23단계 · PixelPlanets 제작 도구](archive/23_pixelplanets.md) | [사전 검토](archive/23_pixelplanets_review.md), 픽셀 천체 12종, 2D 항성계, GLB 변환, 편집기와 Studio 통합 |
| [22단계 · 우주선 모델링 완성도](archive/22_ship_detail.md) | 10개 함종의 구조·무장·도색, [씨앗 다양성](archive/22_ship_detail.md#22-7--세력-일관성과-씨앗-다양성), [게임 화면 통합 검수](archive/22_ship_detail.md#22-8--게임-화면-통합-검수) |
| [21단계 · 예제 게임의 전투 경험](archive/21_combat_experience.md) | 전투 HUD와 명령 표시, 피격·격침과 추진광, 카메라 추적과 무기별 사운드, [함대전 성능 비교와 통합 검증](archive/21_combat_experience.md#21-7--통합-검증과-성능-최적화) |
| [20단계 · 원거리 함선 시인성](archive/20_ship_visibility.md) | 배경 점별과 거리별 밝기, 선미 보조광, 조종 기체 표시와 밀집 함대 표식, PC 세 렌더러 검증 |
| [19단계 · 미리보기와 생성 품질 개선](archive/19_preview_and_quality.md) | 미리보기 구도와 조명, 출력 경로와 관찰 화면, 메시 검증, 소버린 함번, 중어뢰와 전투 효과, 기본 생성본 갱신과 PC 통합 검증 |
| [18단계 · 행성 지형과 위성](archive/18_planet_terrain.md) | 전용 지형과 위성, 항성 활동, 기상, 소행성대, 행성 공전, 근접 관찰과 [PC 통합 검증](archive/18_planet_terrain.md#18-9--전체-통합-검증) |
| [17단계 · 씨앗 기반 항성계 생성](archive/17_seeded_systems.md) | 항성 색온도, 행성 6종, 복수 위성, 배치 검증과 천체 관찰, 100척 측정 |
| [16단계 · 별과 행성의 디테일](archive/16_celestial_detail.md) | 씨앗별 표면, 자전·공전, 야경과 식, 근접 비행, 대기와 반사광, 소행성대, PC 검증 |
| [14단계 · 씨앗별 실루엣과 함종별 계열 확장](archive/14_silhouettes_and_families.md) | 기본형 300척 비교, 화물칸과 선미 개선, 30개 계열, 포탑 정밀 검사와 [통합 검증](archive/14_silhouettes_and_families.md#통합-검사-결과) |
| [13단계 · 함선 계열화와 디자인 다양성](archive/13_family_and_detail.md) | 선체 비율, 전투함과 민간선의 임무형, 부품 디테일, [13-6 생성 품질 자동 검사](archive/13_family_and_detail.md#13-6--생성-품질-자동-검사) |
| [12단계 · 생성기 확장](archive/12_generator_expansion.md) | 설계 계열과 사용감 시범 적용, 유사도 판정, PC 100척 성능과 마킹 검증 |
| [11단계 · 함선 조형과 디테일](archive/11_design_refinement.md) | 세력별 실루엣, 씨앗별 변형, 표면과 연결부, 포탑 회전과 마킹 |
| [0~10단계 계획 원문](archive/00_10_plan.md) | 초기 목표, 생성·출력, Godot 연동, 세력별 디자인과 단계별 결정 |

단계별 결정은 [22~30단계](archive/22_30_plan.md), [15~21단계](archive/15_21_plan.md), [11~14단계](archive/11_14_plan.md), [0~10단계](archive/00_10_plan.md)에 정리했습니다.

## 비교 표본

### 화면과 측정 결과

| 대상 | 비교 자료 |
|---|---|
| 2D 행성 미리보기 | [자전](samples/phase31_turn.png) · [정지](samples/phase31_stop.png) · [역회전](samples/phase31_reverse.png) |
| 3D 행성과 위성 | [출발 화면과 지평선 전후](archive/30_planet_depth.md#비행-화면-비교) · [고리 옆면](samples/phase30_edge.png) · [PC 프레임 시간](archive/30_planet_depth.md#pc-측정) |
| 3D 함대와 2D 변환 | [같은 씨앗의 함종별 전후](archive/29_fleet_review.md#함종별-전후-비교) · [3D·2D 전투 화면](archive/29_fleet_review.md#내보내기와-전투-화면) |
| 슬라이스 | [사선 시트와 전투 비교](archive/26_stack.md#캡처-비교) · [품질 4단계](archive/27_stack_polish.md#품질-비교) · [회전과 재질](archive/28_refinement.md#회전과-재질-비교) · [50·100척 성능](archive/28_refinement.md#함대-성능) |
| 2D 함선 제작 방식 | [ply2d 적용 전 검토](archive/23_ply2d_review.md) · [대표 5척의 입력](samples/phase25_ships.json) · [각도별 출력](samples/ply2d_turn.png) · [세력별 출력](samples/ply2d_fleet.png) |

### 생성 품질 기준

`python shipkit.py quality`의 `--baseline`에는 검사할 묶음과 함종, 파일 번호, 세력, 출력 프로필이 같은 표본을 지정하세요. [품질 보고서 사용법](../docs/09_quality.md#생성-품질-보고서)과 [14단계 재현 명령](archive/14_silhouettes_and_families.md#다시-실행하기)에 예시가 있습니다.

| 기본형 묶음 | 최신 기준 | 이전 기준 |
|---|---|---|
| [10개 함종 × 3세력 30척](archive/22_ship_detail.md#다시-검사하기) (`game`) | [22-1](samples/phase22_game.json) | 최초 표본 |
| 항모·수송선·대형 화물선 90척 | [22-7](samples/phase22_cargo.json) | [14단계](samples/phase14_sample.json) · [13-6](samples/phase13_sample.json) · [12단계](samples/phase12_sample.json) |
| 나머지 7개 함종 210척 | [22-7](samples/phase22_other.json) | [15-5](samples/phase15_other.json) · [14단계](samples/phase14_other.json) · [14단계 변경 전](samples/phase14_other_before.json) |

[보관 표본](samples/)은 저장소에 포함합니다. 예전 기록에 나오는 `out/` 경로는 당시의 로컬 출력 위치입니다. 정리된 결과는 [함대 재검사](archive/29_fleet_review.md#재검사)와 [행성 재검사](archive/30_planet_depth.md#재검사)처럼 각 문서의 절차로 다시 만들 수 있습니다.

## 진행 기록

| 날짜 | 주요 내용 |
|---|---|
| [2026-12-23](archive/22_30_plan.md#2026-12-23) | [23~24단계 픽셀 제작과 Studio](archive/22_30_plan.md#픽셀-제작과-studio), [25~28단계 2D 함선 변환과 렌더링](archive/22_30_plan.md#2d-함선-변환과-렌더링), [29~30단계 함대와 3D 천체](archive/22_30_plan.md#함대와-3d-천체), [31단계 Studio와 게임 적용 계획](31_studio_game.md) |
| [2026-12-22](archive/22_pc_review.md#진행-기록) | [21단계 전투 경험](archive/15_21_plan.md#2026-12-22)과 [성능 비교](archive/21_combat_experience.md#pc-성능-비교), [22단계 함선 모델링](archive/22_ship_detail.md), [PC 후속 검수와 재시작 성능 개선](archive/22_pc_review.md) |
| [2026-12-21](archive/15_21_plan.md#2026-12-21) | [14단계 통합 검사](archive/14_silhouettes_and_families.md#통합-검사-결과), [15단계 Studio](15_generator_usability.md#15-6-검증-결과), 16~18단계 우주 배경과 천체, 19단계 생성 품질, 20단계 원거리 시인성 |
| [2026-12-20](archive/2026-12-20.md) | 세력별 변형, 커세어 전투기 확정, [무장 배치와 창문 재점검](archive/2026-12-20.md#세력별-조형과-무장-배치-재점검-2026-12-20), [11~13단계와 14단계 계획](archive/11_14_plan.md#진행-기록) |
| [2026-12-19](archive/2026-12-19.md) | 10개 함종 검증, Godot 함대전과 시험 비행, 세 세력 디자인 도입 |
| [2026-12-18](archive/2026-12-18.md) | 마킹과 선체 계열, 벤치마크, 우주 배경, 구축함·채굴선 초안 |
| [2026-12-17](archive/2026-12-17.md) | 전함 재설계, 함종 확장, Godot 실전 검증, 화물선과 불빛 |
| [2026-12-16](archive/2026-12-16.md) | 첫 계획, 실루엣 비교, 전함 초안 |

각 날짜의 기록과 수치는 당시 버전 기준입니다. 현재 동작은 [사용 설명서](../docs/guide/README.md), [디자인 시스템](../design_system/README.md), [개발 문서](../docs/README.md)에서 확인하세요.

## 문서 보관 기준

- 상위 폴더에는 현재 계획과 검증이 남은 단계의 문서를 둡니다. 완료한 단계의 상세 문서는 [archive/](archive/)에 보관합니다.
- 문서를 옮길 때는 본문에서 참조하는 코드·화면과 다른 문서에서 들어오는 링크를 함께 갱신합니다. 비교용 이미지와 JSON은 [samples/](samples/)에 유지합니다.
