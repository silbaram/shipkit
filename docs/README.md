# Shipkit 사용법과 개발 문서

**한국어** · [English](README.en.md)

2026-12-24 갱신 · [Shipkit](../README.md) · [Studio 화면 안내](12_studio_screen_guide.md) · [설치와 개발 환경](10_dev_guide.md#환경) · [개발 계획](../plans/development_plan.md) · [단계별 검증 기록](../plans/README.md#완료한-단계)

처음이라면 [설치와 첫 함선 만들기](guide/README.md)를 열어 보세요. Studio를 실행한 뒤에는 [화면 안내서](12_studio_screen_guide.md)에서 실제 화면을 보며 버튼을 찾을 수 있어요.

## 작업별로 찾아보기

| 하고 싶은 일 | 읽는 순서 |
|---|---|
| 처음 한 척 만들기 | [설치](guide/README.md#준비) → [생성·저장·복원](guide/README.md#빠른-시작) → [씨앗 4개 비교](guide/README.md#씨앗-4개를-한눈에-보기) |
| Studio에서 버튼 위치와 사용법 찾기 | [화면별 안내](12_studio_screen_guide.md) → [저장 버튼 고르기](12_studio_screen_guide.md#저장-버튼-고르기) → [게임에 적용](12_studio_screen_guide.md#게임에-적용) |
| 게임 배포 준비하기 | [라이선스와 크레딧](13_licenses.md) → [함선 출처 예시](13_licenses.md#함선-출처-예시) |
| 함대 만들고 검사하기 | [명령행 예제](guide/cli.md#명령) → [기존 묶음 갱신](guide/cli.md#기존-묶음-갱신) → [결과물](guide/cli.md#결과물) |
| 세력과 함종에 따른 차이 보기 | [세 세력의 실루엣](guide/ships.md#세-세력) → [도색과 마킹](guide/appearance.md) → [거리별 메시](guide/appearance.md#lod) |
| 씨앗마다 달라지는 부분 이해하기 | [함종별 차이](04_roles.md#씨앗에-따른-기본형의-차이) → [레시피](03_parts_and_recipes.md) → [세력별 비교](../plans/archive/29_fleet_review.md#함종별-전후-비교) |
| 한 척을 3D와 2D 게임에서 함께 사용하기 | [변환 실습](11_studio_and_pixels.md#한-척을-만들어-시트와-슬라이스로-변환하기) → [시트와 슬라이스 형식](06_output_format.md#2d-함선-시트) → [2D 검사](09_quality.md#studio와-2d-검사) |
| 2D 행성·위성 배치하기 | [항성계 예제](11_studio_and_pixels.md#2d-천체와-항성계-만들기) → [편집기와 CLI](../pixelplanets/README.md#2d-항성계-편집) |
| Godot에서 2D 게임 만들기 | [장면 배치](12_studio_screen_guide.md#2d-장면) → [새 예제 실행](12_studio_screen_guide.md#새-예제로-시작하기) → [기존 연결 갱신](12_studio_screen_guide.md#같은-자리에-새-결과-반영하기) |
| Godot에서 3D 함선 사용하기 | [애드온 설치](guide/godot.md#godot에서-쓰기) → [무기 소켓과 포탑](guide/weapons.md) → [조준 예제](guide/godot.md#포탑-조준-예제) |
| 함대전과 시험 비행 실행하기 | [함대 지휘](guide/prototype.md) → [시험 비행 조작](guide/prototype.md#시험-비행) → [성능 측정](guide/benchmark.md) |
| 3D 비행에서 행성의 크기와 거리 바꾸기 | [항성계와 행성 변경](guide/space.md) → [거리와 시차](08_godot_projects.md#3d-항성계의-거리와-시차) → [셰이더](../backdrop/README.md) → [같은 화면에서 전후 비교](../plans/archive/30_planet_depth.md#비행-화면-비교) |
| 이전 결과를 열거나 다른 PC로 옮기기 | [결과별 보관 파일](11_studio_and_pixels.md#작업을-다시-열거나-옮길-때) → [Studio 설정](06_output_format.md#studio-설정-파일) |
| 부품과 함종 추가하기 | [레시피와 크기 조절](guide/customize.md) → [균형 검사](guide/customize.md#균형-검사) → [코드 구조](10_dev_guide.md#코드-구조) |

## 목차

| 문서 | 내용 |
|---|---|
| [01 개요](01_overview.md) | 프로젝트 구성과 폴더 지도, 생성 흐름, 출력 프로필 |
| [02 빌드 과정](02_build_pipeline.md) | 입력 번호, 출력 폴더, 설계도 조립, 균형 검사와 GLB 생성 순서 |
| [03 부품과 레시피](03_parts_and_recipes.md) | JSON 규칙, 장착 위치, 치수 범위와 부품 교체 |
| [04 함종](04_roles.md) | 함종 10가지의 크기·장비, 3개 세력의 선체와 계열별 형식 |
| [05 배의 기능](05_ship_features.md) | 엔진, 무기와 포탑, 사격 범위, 도색, 마킹, LOD와 충돌 |
| [06 출력 형식](06_output_format.md) | 3D GLB와 `fleet.json`, 2D `ships.json`, 천체와 항성계, Studio 설정과 설계도 |
| [07 Godot 애드온과 예제](07_godot.md) | GLB 가져오기, 소켓 방향, 포탑 조준과 항해등 |
| [08 Godot 프로젝트](08_godot_projects.md) | 벤치마크와 시제품 설치, 함대 지휘·비행·천체 관찰, 3D 시차와 조명 |
| [09 검사와 품질](09_quality.md) | 레시피, GLB 재검사, 시트·슬라이스, 3D 행성, 함대전과 성능 측정 |
| [10 개발 안내](10_dev_guide.md) | 기능별 도구 설치, 코드 구조, 변경 후 검사와 문서 관리 |
| [11 Studio와 픽셀 제작](11_studio_and_pixels.md) | GLB에서 2D로 변환하기, 행성과 항성계 만들기, 작업 복원과 문제 추적 |
| [12 Studio 화면 안내](12_studio_screen_guide.md) | 다섯 탭과 최근 작업 창, 입력과 결과 구분, 2D 장면 배치, Godot 연결과 복구 |
| [13 게임 배포와 라이선스](13_licenses.md) | 내보낸 크레딧 확인, 함선 출처 예시와 외부 구성 요소 |
| [14 릴리스 안내](14_release.md) | ZIP 확인, 설치와 업데이트, 필요한 도구와 알려진 제약 |

## 개발 문서를 처음 읽는다면

1. [01 개요](01_overview.md)로 전체 그림을 잡아요.
2. 배를 바꾸고 싶으면 [03 부품과 레시피](03_parts_and_recipes.md)와 [04 함종](04_roles.md)을 봐요.
3. 게임에서 쓰려면 [06 출력 형식](06_output_format.md)과 [07 Godot 애드온과 예제](07_godot.md)를 봐요.
4. 코드를 고치기 전에 [10 개발 안내](10_dev_guide.md)를 꼭 읽어요.

---

한영 번역에는 Helsinki-NLP OPUS-MT의 [한영](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-ko-en)·[영한](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-ko) 모델을 사용했습니다. Studio 화면은 한국어판을 기준으로 합니다.
