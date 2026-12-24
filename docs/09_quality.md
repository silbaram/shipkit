# 09 품질 검사

**한국어** · [English](09_quality.en.md)

생성 중에 적용하는 검사와 출력한 묶음을 대상으로 실행하는 검사를 나눠요.

| 검사 | 언제 | 무엇을 |
|---|---|---|
| 균형 검사 (`balance.py`) | 배 하나를 지을 때마다 | 부품 비율, 쏠 수 없는 무기 → 다시 짓기 |
| 사격 범위 (`arcs.py`) | 배 하나를 지을 때마다 | 무기마다 쏠 수 있는 방향 |
| 메시 검사 (`validation/mesh.py`) | GLB를 쓰기 직전 | LOD·먼 배의 중복 면과 모서리, 고유 면 손실 |
| 함종 검사 (`check`) | 코드를 고친 뒤 | 레시피 규칙, 엔진, 무기 |
| 다시 읽기 (`verify`) | `build` 끝에 저절로, 또는 따로 | GLB가 `fleet.json`과 맞는지 |
| 품질 보고서 (`quality`) | 빌드한 뒤 따로 | 실루엣 분포, 실제 중복, 접합, 동시 선회, 필수 특징, 선택한 배의 단독 빌드 |
| [세력별 함대 비교](../plans/archive/29_fleet_review.md#재검사) | 레시피나 도색을 조정할 때 | 같은 씨앗 300척의 세력 안팎 유사도, 3D 원본과 2D 시트·슬라이스의 일치 여부 |
| [Studio와 2D 제작](#studio와-2d-검사) | 변환, 저장·복원, 내보내기를 바꿀 때 | 시트·슬라이스의 방향과 소켓, 작업 취소, 게임용 폴더 독립 실행 |
| [3D 행성](#행성의-원근감과-조명) | 항성계와 배경 셰이더를 바꿀 때 | 카메라 시차, 고리의 옆면, 낮과 밤의 반사광, 프레임 시간 |

그밖에 Khronos glTF Validator, 같은 코드로 두 번 지어 바이트 단위로 견주기, Godot 실전 검증을 해요.

## GitHub Actions 자동 검사

[Shipkit CI](../.github/workflows/ci.yml)는 Python 3.13을 사용해요. 같은 이벤트와 브랜치 또는 PR에 새 실행이 시작되면 진행 중인 이전 실행을 취소해요.

| 실행 시점 | 검사 내용 |
|---|---|
| 푸시, PR, 수동 실행 | Ubuntu에서 Python 문법, [한영 문서와 내부 링크](../tests/check_docs.py), [배포 ZIP과 고지](10_dev_guide.md#소스-배포본-만들기), 2D 전용 설치, 모듈 의존성, 에셋 변환 로직, 크레딧과 기존 파일 보호를 검사해요. |
| `main` 푸시와 수동 실행 | 위 검사가 통과하면 Windows에서 새 가상 환경을 만들고 `setup.cmd`를 실행해요. 전체 단위 테스트와 함종별 씨앗 3개를 검사한 뒤 세 세력의 전투기를 `game`·`hi`로 생성하고 다시 읽어 두 프로필을 비교해요. Node.js와 ply2d로 게임용 GLB를 슬라이스 장면으로 변환해요. |

워크플로가 기본 브랜치에 반영된 뒤 [Actions → Shipkit CI → Run workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)에서 브랜치를 골라 전체 검사를 실행할 수 있어요. 실패하면 [실행 기록](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs)에서 실패한 작업과 단계를 펼쳐 테스트 이름과 오류를 확인하세요.

로컬에서는 저장소 루트에서 `python tests/check_docs.py`로 문서 링크를 확인하고, 전체 설치 환경에서 `python -m unittest discover -v -s tests`로 테스트를 재현할 수 있어요. `python`은 가상 환경의 실행 파일을 가리켜요. 실제 Godot 화면과 동작은 [Studio와 2D 검사](#studio와-2d-검사)에서 별도로 확인해요. 이 워크플로는 배포하거나 저장소에 파일을 올리지 않아요.

## 균형 검사

`balance.build_role`이 배를 지은 뒤 부품마다 선체와 견줘 재요.

| 부품 | 재는 값 | 한계 |
|---|---|---|
| 엔진 통 (`nac@`) | 굵기 ÷ 선체 굵기 (`cross`) | 0.6 |
| 혹 (`pod@`) | 선체 상자 아래로 (`down`), 위로 (`up`) 나온 정도 (선체 높이 단위), 옆으로 나온 정도 (`side`, 반폭 단위) | 0.5, 0.6, 1.0 |

레시피의 `"balance"`로 함종마다 한계를 바꿀 수 있어요(예: 화물선 `nac cross .8`).

- 한계를 넘거나, 쏠 수 없는 무기가 있거나, 삼각형이 예산(레시피 `"tris"`의 둘째 값)을 넘거나, 항해등 한 쌍을 달 자리가 없으면(불을 켠 배) 다른 변형 씨앗(`<씨앗>r1`, `r2` …)으로 다시 지어요. 첫 시도를 포함해 후보는 최대 8개(`TRIES`)예요. 삼각형은 어느 프로필로 짓든 `game` 마감(선체 무리 1단 베벨)으로 세서, 두 팩이 같은 배를 골라요.
- 다시 지어도 모습(`look`)과 마킹은 처음 씨앗의 것을 지켜요.
- 배마다 10%(`WILD_RATE`, 레시피 `wild_rate`로 바꿈, 스트림 `<함종>|<씨앗>|wild`)는 "별난 배"로 뽑혀, 비율이 넘쳐도 그대로 둬요. 쏠 수 없는 무기, 예산을 넘는 삼각형, 항해등 없음은 별난 배라도 받아 주지 않아요.
- 8번 모두 안 되면 문제가 가장 적은 변형을 다시 지어 돌려줘요(`fleet.json`의 `balance.bad`, `blocked`, `heavy`, `unlit`에 남아요).

## 사격 범위

`arcs.measure`가 무기마다 배 둘레를 5도(`STEP`)마다 돌며 BVH 광선을 쏴요. 광선 길이는 배 길이의 3배예요.

- **포탑:** 그 방향으로 3도 들어(배 밑 포탑은 -3도) 쏜 광선이나 수평 광선 중 하나라도 막히지 않으면 열린 방향이에요. 열린 각도의 합(`free_deg`)이 90도(`MIN_TURRET`)보다 작으면 문제예요.
- **고정 무기:** 정면과 좌우 4도(`FIXED_CONE`) 세 광선이 모두 열려야 해요(`forward_clear`).
- 등(`lgt@`)과 마킹(`mrk@`) 면은 광선을 막지 않아요.
- 광선은 소켓에서 출발해요. 포탑의 도는 조각은 모두 소켓보다 아래에 있어야 해요(안에서 출발한 광선은 0을 읽어요).

결과는 GLB 소켓 extras와 `fleet.json`의 `arc`, `free_deg`, `forward_clear`에 들어가요.

## 함종 검사 (`check`)

```bash
python shipkit.py check --per-role 15        # 함종마다 15척, 150척: 150 of 150 ok 가 나와야 해요
python shipkit.py check --roles miner --per-role 30
```

GLB를 내보내지 않고 짓기만 해요(균형 검사 포함). 배마다 확인하는 것:

- 레시피의 `must.has` 부품이 있고 `must.not` 부품이 없는지 (이름 앞부분으로 견줌)
- [세력별 필수 부품](../design_system/tokens/silhouettes.json)의 `required_part_prefixes`가 조립 명세에 모두 있는지. 세력마다 10척씩 보려면 `--per-role 30`을 써요.
- 선실 창문 재질이 `windows` 설정과 맞는지, 요청한 함번과 문장, 세력별 선이나 사선이 실제로 붙었는지, 커세어 전투기 함번이 캐노피 앞에 있는지
- 포구 광선에 더해 포탑별로 좌우 5° 간격과 사격·회전 범위의 양 끝과 중간, 상하 0~75°를 15° 간격으로 검사해요. 먼저 다른 포탑을 기본 자세에 두고, 이어서 두 포탑이 각자 허용 범위 안에서 움직이는 조합을 검사해요. 접촉한 방향을 제외하고 새 경계와 중간을 다시 검사해요. `python shipkit.py check --per-role 30 --contacts out/contacts.csv`로 최종 배치에서 제외한 각도와 두 부품을 남길 수 있어요. `weapon_index`는 `fleet.json`의 무기 목록에서 0부터 센 순서예요. `verify`는 GLB 소켓의 `traverse`와 `arc`도 명세와 대조해요.
- VLS는 수직 이탈 뒤 전방이 열리는지, 발사관에 `launcher`가 기록됐는지. `verify`는 소켓과 `fleet.json`의 발사 방식과 이탈 거리를 대조해요.
- 노즐 수 = `expected_engines` (꼬리 엔진 수 + 엔진 통마다 2). 슬롯이 놓일 마디가 곧은 상자가 아니면 엔진 통이 조용히 빠지는데, 이것으로 잡혀요.
- 무기를 바랐는데 하나도 없지 않은지
- 균형 문제(별난 배가 아닌데)와 쏠 수 없는 무기
- 한쪽 부품(커세어 우현 붐, 좌현 기관실)을 단 배의 무게 중심이 가운데 선에서 배 폭의 12%(`checks.ASYM_COM`, 디자인 시스템 04의 비대칭 균형 한도) 넘게 벗어나지 않았는지(`lopsided`)
- `game` LOD0 삼각형(선체, 쉬는 자리의 포탑, 마킹; `balance.game_tris`)이 레시피 `"tris"`의 예산(둘째 값) 안인지(`over budget`). 예산은 디자인 시스템 `tokens/silhouettes.json`의 `game_lod0_tris_target`이에요.
- 불을 켠 배(`"lights"`가 꺼지지 않은 레시피)에 항해등 한 쌍(좌현 빨강, 우현 초록)이 있는지(`no nav lamps`, 디자인 시스템 체크리스트 5). 커세어는 우현 붐이 옆면을 많이 가리고 남은 옆면도 장갑판으로 잘게 나뉘어서, 예전에는 구축함·순양함 커세어에 항해등이 없는 배가 있었어요. 지금은 광선이 닿은 점이 하나도 맞지 않으면 그 면들의 가운데에 달아 보고, 그래도 없으면 다시 지어요.

바란 것보다 무기가 적은 배(짧은 마디에 포가 하나만 들어간 경우)와 삼각형이 목표의 아래 끝(`"tris"` 첫 값)보다 적은 배는 세기만 하고 실패로 치지 않아요(가벼운 건 성능에 문제가 아니라서요. 지금 150척 중 24척, 대부분 전함: 60~80 m로 키울 때 모양과 삼각형을 그대로 두어 5~6천이에요). 결과 끝에 별난 배 수, 다시 지은 수, 무기가 적은 배 수, 목표보다 가벼운 배 수가 나와요.

포탑 두 기가 닿을 수 있는 경우에는 양쪽 회전 한계 안에서 좌우 최대 2.5°, 상하 7.5° 간격으로 한 번 더 검사해요. 두 기가 모두 기존 각도인 조합은 다시 계산하지 않아요. 선체와 고정 장비에 대한 단일 포탑 검사는 기존 간격을 사용해요. [14단계 기록](../plans/archive/14_silhouettes_and_families.md#14-5--회전-한계-주변의-간섭-검사)에 재현 각도와 측정 결과가 있어요.

## 계열과 사용감 검사

`check`와 `build`에서 `--roles`, `--look`, `--variant`, `--per-role`을 같은 값으로 주면 같은 계열을 검사해요. 아래 첫 명령은 한 세력의 10개 함종을 씨앗 2개로 검사해요. `vanguard`를 `corsair`, `sovereign`으로 바꿔 반복하면 세 세력의 총 216척을 확인할 수 있어요.

```
python shipkit.py check --roles fighter,corvette,frigate,destroyer,cruiser,transport,miner,carrier,battleship,freighter --look vanguard --variant all --per-role 2 --wear
```

12단계 이지스 호위함을 다시 검사하는 절차도 유지해요.

```
python shipkit.py check --variant all --per-role 30 --wear
python shipkit.py build --variant all --per-role 2 --wear --out out/escort
python shipkit/similarity.py out/escort/game out/review
python shipkit.py bench --pack out/escort/game --out bench_escort
godot --headless --path bench_escort --import
godot --headless --path bench_escort --script res://check_paint.gd
godot --headless --path bench_escort --script res://check_aim.gd
```

1. 여섯 형식 × 씨앗 30개를 검사해요. 한 씨앗에서 선체, 단면, 모따기, 기수, 길이, 엔진 수와 추진부 배치가 달라지거나 무기가 줄면 실패해요. 수직 발사관 묶음마다 소켓 하나가 있는지, 정찰형과 탐사형에 센서가 생겼는지도 봐요. `--wear`는 색이 바뀐 면이 있는지, 보호한 면이 그대로인지 검사해요.
2. `similarity.csv`는 같은 함종의 모든 쌍을 담아요. `similarity.html`은 분류마다 최대 30쌍의 상면과 측면, 장착 차이를 보여 줘요. `--contour 90 --equipment 70`으로 기준을 바꿀 수 있어요. [판정 예시](../plans/archive/12_generator_expansion.md#유사도-판정)처럼 구성이 같아도 윤곽이 달라질 수 있어요. 이 검사는 읽기 전용이에요.
3. `check_paint.gd`는 가져온 선체의 꼭짓점 색 속성과 재질 적용 여부, 마킹의 알파 블렌드를 확인해요. 다른 묶음을 함께 볼 때는 명령 끝에 `-- res://ships/game res://ships/hi`처럼 프로젝트 안에 있는 경로를 적어요. 마킹이 있는 배는 `lights` 재질에서 텍스처와 UV를 가진 면이 마킹 삼각형 수 이상인지 확인합니다. 표시등 렌즈와 공유하는 재질이라 글자 판독과 장비에 가려지는 문제는 렌더로 확인하세요.
4. [`check_aim.gd`](../godot/benchmark/check_aim.gd)는 같은 경로 지정법을 써요. 가져온 포탑의 소켓과 회전 한계를 `fleet.json`과 대조하고, 복부 포탑의 반대 방향, 한계 통과 여부, 사격 구간의 중간각과 경계, 조준 후 정지 자세 복귀를 확인해요. `bench`를 다시 만들면 조준 예제와 검사 스크립트가 함께 복사돼요.

## 두 프로필 비교

```powershell
python shipkit.py build --profile both --out out/profile_check
python tests/check_profiles.py out/profile_check
```

[프로필 비교 검사](../tests/check_profiles.py)는 같은 묶음의 `game`과 `hi`를 읽어요. 파일 이름, 최종 씨앗, 모따기 옵션을 제외한 설계도, 전장, 장비, 소켓과 회전 한계가 일치해야 합니다. 각 프로필에서 고정 무기는 정면이 열려 있어야 하고 포탑의 가용각은 90° 이상이어야 해요. 모따기에 따른 포탑 시야 차이는 배와 소켓별로 출력합니다. 자세한 각도 범위는 해당 프로필의 [무기 목록](06_output_format.md#weapons)을 확인하세요.

여러 묶음의 상위 폴더를 공백으로 구분해 한 번에 검사할 수 있어요. `quality --also`는 각 묶음을 따로 검사합니다. [15-6 검증 결과](../plans/15_generator_usability.md#15-6-검증-결과)에 두 검사의 범위를 정리했어요.

## 생성 품질 보고서

```powershell
python shipkit.py quality out/game --also out/hi --rebuild frigate_02,transport_02 --out out/quality
python -m unittest discover -s tests
```

`fleet.json`, GLB, `.spec.json`, 공유 텍스처가 있는 로컬 빌드 폴더를 사용해요. `--also`의 각 묶음은 독립적으로 검사해요. 같은 이름이 여러 묶음에 있어도 서로 중복으로 세지 않아요. 결과는 `index.html`, 전체 측정값과 재현 명령은 `quality.json`, 실패 목록은 `issues.csv`에 기록해요.

| 판정 | 검사 방법 |
|---|---|
| 접합 실패 | 현재 부품 정의로 명세를 다시 조립해 선체에서 고정 장비까지 접촉 경로가 있는지 확인해요. 면 주소와 좌우별로 공유 꼭짓점, 표면 교차, 꼭짓점과 면 사이 거리(전장 × 0.00001 이내)를 확인해요. 포탑은 고정 고리로 연결하고, 마킹·표시등·광석 더미는 제외해요. 같은 주소 안의 작은 장식 하나하나의 결합까지 보증하지는 않아요. |
| 형상·특징 실패 | 마킹과 가동부를 제외한 마감 후 꼭짓점을 GLB 본체와 대조해요. 이전 부품으로 만든 GLB도 차이가 날 수 있어요. 세력별 필수 부품이 실제로 고정 면을 남겼는지, 커세어 붐과 기관실의 방향, 정찰·탐사·초계 센서, 정비형 용골, 전투기의 고정 무장, 창문·표식·발사관을 확인해요. |
| 선회 실패 | 내보낸 LOD0의 포탑과 포신을 각자 소켓의 허용 범위에서 움직여요. 위의 간격과 회전 한계·중간각에서 두 기가 교차하면 소켓 이름과 각도를 남겨요. 두 표본 사이의 움직임은 별도 검토가 필요해요. |
| 중복 실패 | 같은 함종끼리 기본 자세의 LOD0 본체와 가동부를 미터 단위로 대조해요. 정점 순서와 재질 구분을 제거한 삼각형 좌표가 모두 같으면 계열과 무관하게 실패해요. |
| 검토 후보 | 상면·측면 각각 48픽셀 윤곽 겹침률 90% 이상, 장착 위치와 부품 설정을 포함한 장비 일치율 70% 이상인 쌍이에요. 같은 세력·함종·계열·계열 씨앗의 서로 다른 형식은 따로 세고 분포에서 제외해요. 후보 수와 겹침률 변화는 자동 재추첨이나 실패 조건에 쓰지 않아요. |
| 단독 재생성 실패 | `--rebuild`로 지정한 이름을 각 묶음에서 찾아 임시 폴더에 하나씩 다시 만들어요. `all`은 전부, 생략하면 건너뛰어요. 기본 균형 검사를 적용한 빌드가 기준이에요. 수동 선택은 목록과 설계도의 `manual_part`를 대조하고 `--seed`와 `--part`로 재생성해요. GLB·명세·참조 텍스처는 바이트로, 함대 항목은 `seconds`만 빼고 비교해요. |

종료 코드는 통과 0, 검사 실패 1, 입력 오류 2예요. `--baseline`은 첫 묶음과 대조할 이전 `snapshot.json`이에요. [90척 고정 표본](../plans/samples/phase12_sample.json)처럼 파일 번호, 함종·세력, 계열과 형식, 출력 프로필과 판정 기준을 맞춰요. 재시도로 달라진 최종 씨앗은 표시해요. 보고서 폴더에 첫 묶음의 새 `snapshot.json`이 생겨요. 기존 기준을 유지하려면 다른 폴더를 지정하세요.

호위함과 채굴선을 포함한 7개 함종 210척을 대조할 때는 조형 개선 전의 [14단계](../plans/samples/phase14_other.json)와 개선 후의 [15-5](../plans/samples/phase15_other.json)를 구분하세요. 기본형의 `shape`는 윤곽에만 반영하고 장비 일치율은 `parts`로 계산해요. 같은 계열 씨앗의 요격형·타격형은 보고서에서 같은 계열의 다른 형식으로 분류하므로 [측면 겹침률과 복부 모양](../plans/15_generator_usability.md#소버린-전투기)을 따로 확인해요.

`stats`는 쌍 수, 상면 중앙값·P95·최대, 측면 중앙값·P95·최대 순서예요. P95는 오름차순으로 정렬해 쌍 수의 95%를 올림한 순번의 값이에요. [단계별 실행 예시](../plans/archive/13_family_and_detail.md#13-6--생성-품질-자동-검사)를 참고하세요.

## 내보내기 직전 메시 검사

선체를 단순화하면 얇은 판의 앞뒷면이 같은 꼭짓점을 쓰거나 같은 두 점을 잇는 모서리가 겹칠 수 있어요. [메시 검사](../shipkit/validation/mesh.py)는 Blender의 glTF 내보내기가 수행하는 `Mesh.validate()`를 먼저 실행해요. 이미 단순화를 적용한 선체 LOD와 먼 배에서만 중복 제거를 허용합니다. 원본 선체, 충돌체, 포탑과 총열, 단순화 수정자를 아직 적용하지 않은 원본 데이터는 수정이 필요하면 빌드를 멈춰요.

검사 결과가 바뀐 메시만 빌드 로그에 남아요. 예를 들어 `fighter_02_FAR`에서는 면 569개가 543개로 줄고 모서리 1,082개는 그대로예요. `opposite groups`는 앞뒤 방향이 다른 면이 겹친 묶음 수, `mixed materials`는 재질 슬롯이 다른 면이 겹친 묶음 수예요. 이 표본에서는 각각 26과 0입니다.

꼭짓점 위치와 고유한 모서리, 면을 이루는 꼭짓점의 연결 순서를 대조해요. 남은 면의 방향과 재질 조합이 원래 있던 것인지도 확인해요. 중복 외에 고유한 면까지 사라지면 해당 GLB를 쓰기 전에 중단합니다. 같은 좌표에 있는 별개의 꼭짓점을 합치지 않아요.

[메시 회귀 테스트](../tests/test_export_mesh.py)에서 중복 모서리만 있는 경우와 고유 면 손실을 구분합니다. 기본 전환 거리로 가져온 시제품에서는 [원거리 검사](../tests/check_far.gd)로 선체와 먼 배의 정렬, 전환 거리와 여유 폭, 삼각형 수, 공유 재질과 텍스처 연결을 확인할 수 있어요.

```sh
godot --headless --path proto --script "$PWD/tests/check_far.gd"
```

## 다시 읽기 (`verify`)

본체 LOD0의 `hull_lights` 삼각형 안에서 발광 텍스처를 표본 검사해요. 한 곳도 불이 들어오지 않으면 `cabin UVs miss the lit windows`가 나와요. 특정 카메라에서의 가림이나 실제 화면 밝기는 렌더에서 따로 확인해요.

`build`가 끝나면 저절로 돌고(`--no-verify`로 끔), 따로 돌릴 수도 있어요.

```bash
python shipkit.py verify out/game
```

GLB를 Blender로 다시 가져와 `fleet.json`과 견줘요. 삼각형 수는 GLB의 인덱스에서 직접 세요(Blender 가져오기는 다른 면과 겹친 면을 버려서).

| 항목 | 확인 |
|---|---|
| 본체 | extras `shipkit` = 1, 길이가 2% 안, UV와 `COLOR_0`(충돌 말고 모든 메시), 부모 관계 |
| LOD | `MSFT_lod` 단계 수, 단계별 삼각형 수, LOD 노드가 장면 밖인지, `lod_error_m`이 커지는지 |
| 포탑 | 머리와 포신이 있는지, 삼각형 수, 각자의 LOD 단계·오차 |
| 먼 배 | 노드가 있는지, 장면 밖인지, 재질 두 개(`hull_lights` 또는 `hull`, `exhaust_burn`), 삼각형, 단계, 오차, 본체 extras `far_node`·`far_m` |
| 소켓 | 이름 집합이 `fleet.json`과 같은지, 불빛 extras(종류, 색, 깜빡임) |
| 마킹 | `lights` 재질이 `alphaMode: BLEND`인지, 각 LOD의 `lights` 삼각형이 마킹보다 많고 LOD0보다 적은지 |
| 텍스처 | 파일이 있는지, 내용 해시가 이름과 같은지(짓고 나서 바뀌지 않았는지), 목록이 `fleet.json`과 같은지. `--embed-textures`면 GLB 안에 있는지 |
| 묶음 | `fleet.json`에 있는데 GLB가 없거나, GLB가 있는데 `fleet.json`에 없는 배 |

## glTF Validator

Khronos glTF Validator(2.0.0-dev.3.10)로 기본 묶음 60개 GLB(세 세력으로 바꾼 뒤 30척 × game/hi, 2026-12-19)와 실전 검증 묶음 80척 모두 오류 0이에요. 일부러 남긴 경고와 정보:

- `MESH_PRIMITIVE_GENERATED_TANGENT_SPACE`: 탄젠트를 넣지 않아요(넣으면 파일이 50% 커지고, 엔진이 가져올 때 만들어요).
- 빈 소켓 노드, 텍스처 없는 발광 재질의 UV.
- 정보: `UNSUPPORTED_EXTENSION`(MSFT_lod), `UNUSED_OBJECT`(장면 밖 LOD 노드), `URI_GLB`(`textures/`의 이미지).

## 같은 씨앗 = 같은 배 (결정성)

코드와 부품, 레시피, 생성 옵션, 도구 버전과 환경을 고정하고 같은 입력으로 두 번 지으면 GLB, `.spec.json`, 텍스처가 바이트까지 같아야 해요. `fleet.json`은 `seconds`를 제외하고 비교해요. 씨앗은 같아도 레시피나 생성기를 바꾸면 결과가 달라질 수 있어요.

```bash
python shipkit.py build --profile game --out /tmp/before     # 고치기 전 코드로
python shipkit.py build --profile game --out /tmp/after      # 고친 뒤
# fleet.json에서 seconds를 빼고 견주고, GLB는 cmp로
```

이 성질을 지키는 장치(자세한 건 CLAUDE.md "Mesh order"):

- **난수:** 모든 무작위 값은 이름 붙은 스트림(`R.Random(f'{함종}|{씨앗}|...')`)과, 면마다 면 주소로 나뉜 스트림에서 뽑아요. 한 부품을 바꿔도 다른 부품의 난수가 밀리지 않아요.
- **요소 순서:** Blender bmesh 연산은 메모리 주소 순서로 요소를 남겨서, 실행마다 순서가 바뀌었어요. Decimate(LOD), 볼록 껍질, GLB가 그 순서를 따라요. 그래서 `canonical_order`(점은 위치로, 면은 가장 낮은 점부터, 면과 모서리는 그 점들로)와 `orient_edges`(모서리를 낮은 점에서)를 짓기 끝, 굽기 뒤, `sub_mesh`마다 돌려요.
- **집합 금지:** 순서가 중요한 곳에서는 BMesh 요소의 파이썬 `set`을 돌지 않아요(해시가 주소예요). 목록이나 `dict.fromkeys`를 써요.
- **축에 붙은 면:** 면 노멀의 마지막 비트가 첫 루프에 따라 달라서, 밀어내기(`extrude_face`)가 1e-6보다 작은 성분을 0으로 만들어요.
- **원점:** Blender의 질량 중심 대신 면적 가중 표면 중심을 메시 순서대로 더해 구해요(`centre_of_surface`). 거울상인 배는 y = 0이 정확해요.
- **거울:** 가운데를 지나는 모서리를 낮은 점에서 먼저 자르고(`cut_centre`), 가운데 점을 y = 0에 붙이고, 순서를 다시 맞춘 뒤 퇴화 요소를 지워요.

## Studio와 2D 검사

- [전체 단위 검사](10_dev_guide.md#고친-뒤-확인하는-순서)에는 [픽셀 변환](../tests/test_pixels.py), [최근 결과](../tests/test_studio_results.py), [작업 취소](../tests/test_studio_jobs.py)가 포함돼요. 아래의 실제 창과 렌더링 검사는 별도로 실행해요.
- [Studio 통합 검사](../tests/check_studio_workflow.py)는 Tk 창과 실제 생성기를 사용해요. [슬라이스 반복 검사](../tests/check_stack_stability.py)는 반복 변환과 자유 회전 창을 닫은 뒤의 자원 사용을 확인해요.
- [게임용 2D 검사](../pixelplanets/tools/tests/README.md)에서 투영한 소켓, 회전 중 윤곽과 추진광, 전체 층과 최적화된 영역의 차이를 확인해요. [28단계 측정](../plans/archive/28_refinement.md)과 [29단계 함대 검수](../plans/archive/29_fleet_review.md)는 당시의 표본과 환경을 기록한 자료예요.

## 행성의 원근감과 조명

[배치 단위 검사](../tests/test_backdrop.py)는 첫 1,000개 씨앗에서 앞쪽 두 행성의 깊이와 화면 크기 차이, 기체와 천체의 여백을 확인해요. [30단계 추가 표본 5,000개](../plans/archive/30_planet_depth.md#pc-측정)는 별도 검수 기록이에요.

[원근감 검사](../tests/check_planet_depth.gd)는 1280×720에서 `fighter_01`로 비행해요. 카메라를 옆으로 500 m 옮긴 뒤 예상 이동량과 실제 화면 좌표의 차이, 위성·소행성대의 중심, 낮·경계·밤의 반사광과 고리 옆면을 확인해요. [프레임 측정](../tests/profile_planets.gd)은 기본 항성계에서만 실행하며, 장면별 24프레임 예열 뒤 120프레임의 중앙값과 P95를 출력해요. [실행 명령](../plans/archive/30_planet_depth.md#재검사)을 참고하세요.

## 실전 검증 (Godot)

기본 시제품은 10개 함종에 세력마다 2척씩, 총 60척을 등록해요. [화면 전환 검사](../tests/check_integration.gd)는 실제 메뉴에서 시험 비행, F3 통계, 천체 관찰과 복귀, 25 대 25 함대전과 재시작을 확인해요. 같은 시간만큼 진행한 두 판에서 승패와 함선별 위치·방향·체력이 같은지도 비교해요.

아래는 기본 `proto`를 만든 뒤 PowerShell에서 실행하는 순서예요. 화면을 그리는 두 번째 명령에는 `--headless`를 붙이지 마세요.

```powershell
godot --headless --import --path proto
$flow = (Resolve-Path tests/check_integration.gd).Path
$shots = Join-Path $PWD 'out/quality/screens'
godot --path proto --resolution 1280x720 --script $flow -- "--capture-dir=$shots"
```

`--pack out/game`으로 30척을 넣은 시제품은 마지막 명령의 `--` 뒤에 `--expected-ships=30`을 추가하세요. 이 값은 등록된 함선 수를 검사하며, 한 판에 출전할 함선 수는 바꾸지 않아요.

[배경과 조명 검사](../tests/check_backdrop.gd)는 기본 항성계에서 원본 하늘과 플레이 화면의 별을 따로 추적해요. 정면 근거리·원거리, 측면, 하늘 이미지 경계와 모서리에서 화면 중앙 기준 0.25픽셀씩 1픽셀까지 시점을 바꿔요. 정지 화면의 밝기가 같은지, 밝기가 25% 이상 떨어진 별이 각 조건에서 1% 미만인지 확인해요. 역광 100m와 행성 그림자 100·300m에서는 같은 구도로 배경만, 선체, 선체와 불빛을 차례로 찍어 밝기 차이를 검사해요.

```powershell
$backdrop = (Resolve-Path tests/check_backdrop.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/backdrop/$renderer"
    godot --path proto --resolution 1280x720 --rendering-method $renderer --script $backdrop -- --flight=fighter_01 --seed=1 --lights=1 --sky=1 "--capture-dir=$shots"
}
```

[원거리 시인성 검사](../tests/check_visibility.gd)는 기본 하늘과 불빛을 켠 상태에서 실행하세요. 같은 카메라로 원래 하늘, 근거리 설정, 원거리 설정을 비교해 밝은 픽셀 수가 단계별로 줄어드는지 검사해요. 엔진 소켓과 선미 방향, 표식 묶음과 화면 경계, 실제 선택·명령과 관찰 복귀도 확인해요. 밀집 표식 옆에 다른 배를 배치한 뒤 치우면서 수량 표시가 선체를 피하고 빈자리에 다시 나타나는지 화면 픽셀로 확인해요.

```powershell
$visibility = (Resolve-Path tests/check_visibility.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/visibility/$renderer"
    godot --path proto --rendering-method $renderer --resolution 1280x720 --script $visibility -- --seed=1 "--capture-dir=$shots"
}
```

[전투 HUD 검사](../tests/check_battle_hud.gd)는 가져오기를 마친 기본 60척 또는 30척 시제품에서 실행해요. 클릭과 단축키를 보내 선택, 공격, 정지, 해제와 일시정지를 검사해요. 정보창이 마우스를 올린 배와 선택한 배, 공격 표적을 피하는지, 경계나 양쪽이 찬 장면에서 위치를 유지하는지 확인해요. 표적이 사라지거나 선택한 배가 격침됐을 때의 정보, 여러 척의 내구도 합산, F3 통계와 표시 영역, 50 대 50 관전 재시작도 확인해요. 화면을 저장하므로 렌더러를 켜 두세요.

```powershell
$hud = (Resolve-Path tests/check_battle_hud.gd).Path
foreach ($size in '1280x720', '1920x1080') {
    $shots = Join-Path $PWD "out/quality/battle_hud/$size"
    godot --path proto --script $hud -- --seed=1 "--capture-size=$size" "--capture-dir=$shots"
}
```

[명령 표시 검사](../tests/check_orders.gd)는 [공통 전투 장면](../tests/battle_scene.gd)에서 시뮬레이션을 멈추고 입력을 보내요. 역방향 드래그, Shift로 추가와 해제, Esc 취소, 이동 명령 교체, 집중 공격과 H 정지를 검사해요. 저장 이미지에서 도착 원과 조준 고리의 색도 확인해요. 50척 대형에서는 한 척의 도착과 다른 한 척의 격침을 따로 검사해요.

```powershell
$orders = (Resolve-Path tests/check_orders.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/orders/$renderer"
    godot --path proto --rendering-method $renderer --script $orders -- --seed=1 --capture-size=1280x720 "--capture-dir=$shots"
}
```

[피격·격침 검사](../tests/check_impacts.gd)는 같은 전함을 근거리와 1,800m에서 관찰해요. 일반 피격, 중어뢰와 격침의 중복 여부, 원거리 밝기, 폭발 바깥의 파편 픽셀을 확인해요. 25척 동시 격침으로 파편 상한, 일시정지, 결과 화면의 잔여 효과와 전투 시계를 검사하고 시험 비행 과녁의 복귀도 확인해요.

`01_hit`, `01_railgun`, `01_rocket`, `01_laser`는 같은 위치에 명중한 지 5단계가 지난 장면이에요. 무기별 섬광과 명중음의 조합도 확인해요. 별도로 전투기가 0.5초간 30m를 이동할 때 명중할 탄의 궤적과 도착 시각, 효과음과 섬광의 위치, 빗나간 탄의 방향을 검사해요.

```powershell
$impacts = (Resolve-Path tests/check_impacts.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/impacts/$renderer"
    godot --path proto --rendering-method $renderer --script $impacts -- --seed=1 --sky=1 --capture-size=1280x720 "--capture-dir=$shots"
}
```

[추진광 검사](../tests/check_propulsion.gd)는 기본 60척 또는 30척 묶음의 모든 엔진 소켓을 확인해요. 같은 기체와 카메라에서 추진광을 켜고 끈 화면을 비교하고 가속·순항·선회·제동·후진, 거리 전환, 불빛 끄기와 격침 때 남는 궤적을 검사해요. 50 대 50 지휘에서도 이동 명령을 내려 확인해요.

`06_cruise`와 `06_brake_1`·`06_brake_3`·`06_brake_6`은 순항과 제동 후 1·3·6번째 시뮬레이션 단계예요. 1단계는 1/60초예요. 노즐 불꽃과 실제 그려진 궤적이 점차 짧아지는지, 제동 중 일시 정지하면 세기가 유지되는지 확인해요. `06_relight`에서는 재가속 후 새 위치로만 궤적을 그려요.

```powershell
$propulsion = (Resolve-Path tests/check_propulsion.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/propulsion/$renderer"
    godot --path proto --rendering-method $renderer --script $propulsion -- --seed=1 --lights=1 --sky=1 --capture-size=1280x720 "--capture-dir=$shots"
}
```

[전투 카메라 검사](../tests/check_camera.gd)는 4배속 전투기와 편대를 추적하고, 교전 중 표적 교체와 격침, 수동 복귀와 관전 재개를 확인해요. 한 척에서 함대 전체로 바꿀 때 30·60·120 FPS에 해당하는 고정 시간 간격으로 카메라 거리와 전투기의 화면 이동량을 비교해요. 전환 도중 추적을 해제하면 시점이 유지되는지, 프레임 간격이 길어져도 휠로 부드럽게 확대되는지 검사해요. 지정한 화면에서 투영한 선체와 표식이 HUD를 피하는지 확인하고 50 대 50 전투에서 사거리 안의 교전 쌍을 찾는지도 검사해요.

```powershell
$camera = (Resolve-Path tests/check_camera.gd).Path
foreach ($renderer in 'forward_plus', 'mobile', 'gl_compatibility') {
    $shots = Join-Path $PWD "out/quality/camera/$renderer"
    godot --path proto --rendering-method $renderer --script $camera -- --seed=1 --sky=1 --capture-size=1280x720 "--capture-dir=$shots"
}
```

[전투 사운드 검사](../tests/check_sounds.gd)는 Godot의 가상 오디오 드라이버와 `AudioEffectCapture`로 스테레오 출력을 측정해요. 스피커를 사용하지 않고 실제 소켓 10종과 명중·격침 구분, 좌우 채널, 거리 감쇠, 동시 재생 상한, 음소거와 정지·재개, 관찰·메뉴 전환을 확인해요. 기본 60척 또는 30척 묶음을 사용하세요.

```powershell
$sounds = (Resolve-Path tests/check_sounds.gd).Path
$shots = Join-Path $PWD "out/quality/sounds"
godot --path proto --audio-driver Dummy --script $sounds -- --seed=1 --sky=1 --sound=0 --capture-size=1280x720 "--capture-dir=$shots"
```

저장 폴더에는 개별 효과음과 발사음 모음 `weapons.wav`, 명중·격침음 모음 `impacts.wav`, 50 대 50 전투 녹음 `battle.wav`가 생겨요. `competing.wav`는 왼쪽 약 1,018m에서 명중한 직후 오른쪽 약 85m에서 같은 무기가 명중한 녹음이에요. 가까운 오른쪽 채널의 에너지가 왼쪽의 1.35배를 넘는지 확인해요. 전투 녹음에는 실제 재생 시간과 프레임 간격이 반영되어 실행마다 파형이 달라질 수 있어요.

### 게임 화면의 선체 전환 검사

[선체 전환 검사](../tests/check_ship_lod.gd)는 가져오기를 마친 기본 시제품에서 전함 01·03과 코르벳 03을 시험 비행해요. `--battles`를 붙이면 25 대 25와 50 대 50 관전도 각각 9초까지 진행한 뒤 아군의 첫 생존 전함을 검사해요. 화면을 실제로 그려야 하므로 `--headless`는 사용할 수 없어요.

```powershell
$lod = (Resolve-Path tests/check_ship_lod.gd).Path
$shots = Join-Path $PWD "out/quality/ship_lod"
godot --path proto --windowed --resolution 1280x720 --rendering-method forward_plus --audio-driver Dummy --script $lod -- --seed=7 --sky=1 --battles "--capture-dir=$shots"
```

- `--ships=battleship_01,corvette_03`처럼 확장자를 뺀 이름을 지정하면 시험 비행 목록만 바뀌어요. 소수의 배만 담은 묶음에서는 `--battles`를 빼세요. 캡처 경로를 지정하면 실제 배경과 조명으로 양쪽 측면, 정측면에서 앞뒤 12°씩 돌린 사선, 선미, 중거리, 전환 거리의 90%와 110%를 먼저 저장해요.
- 이후에는 진단용으로 선체와 원거리 통합 메시(FAR)만 서로 다른 색으로 그려요. `LOD` JSON의 `factors`는 기준 거리 대비 카메라 거리, `states`의 `H`는 선체, `F`는 FAR예요. 5% 전환 여유 안에서 직전 상태가 유지되는지, 왕복 중 각 방향에서 한 번씩 바뀌는지 확인해요.
- `pixels`는 화면 중앙 최대 180×180 영역에서 검출한 픽셀 수예요. `primitives`는 해당 뷰포트에서 그린 기본 도형 수로, 특정 LOD 번호나 전투 전체 삼각형 수를 의미하지 않아요. 색상 판정은 각 거리의 정지 화면을 검사하므로 이동 중 깜빡임과 함번 가독성은 별도로 살펴보세요.

### 전투 화면 성능 비교

[전투 화면 측정](../tests/profile_battle.gd)은 25 대 25와 50 대 50의 전 함대 이동 명령, 같은 규모의 관전, 50 대 50 근접 관전과 시험 비행을 순서대로 실행해요. Godot에서 가져오기를 마친 시제품을 사용하세요. `--auto`는 사운드와 조작 화면을 바꾸므로 이 검사에서는 빼세요.

```powershell
$profile = (Resolve-Path tests/profile_battle.gd).Path
$shots = Join-Path $PWD "out/quality/battle"
godot --path proto --windowed --resolution 1280x720 --disable-vsync --rendering-method forward_plus --audio-driver Dummy --script $profile -- --seed=7 --sky=1 --samples=240 "--profile-dir=$shots"
```

- 측정 중에는 조작을 멈춰 주세요. 함대전은 고정 시점, 시험 비행은 전속 자동 사격과 추적 시점을 사용해요. 지휘 화면은 전투 2초, 관전은 9초까지 먼저 진행하고 각 장면에서 90프레임을 더 그린 뒤 측정해요.
- 콘솔의 `FRAME` JSON 한 줄이 한 장면이에요. `p50_ms`와 `p95_ms`는 화면을 그린 뒤 다음 화면을 그릴 때까지의 시간, `draws`는 프레임당 평균 그리기 호출 수예요. `update_ms`는 직접 호출한 게임 갱신 시간의 중앙값이에요. 예약된 UI 그리기와 렌더링 시간은 이 값에서 빠져요.
- 매 프레임 전투를 1/60초씩 진행해요. 같은 함선 묶음, 씨앗, 해상도, 표본 수로 측정하고 `state`로 각 장면 끝의 생존 함선·위치·체력·발사 수·피해가 같은지 비교하세요. 마지막 화면은 측정이 끝난 뒤 저장해요. `--profile-dir`을 빼면 파일을 저장하지 않아요.
- 전체 전투 결과는 별도로 `--headless -- --auto --seed=7 --speed=16 --sky=0 --lights=1`에 `--size=small` 또는 `--size=large`를 붙여 비교해요. 화면이 없는 실행의 프레임 시간과 그리기 호출 수는 성능 비교에서 제외해요.

### 지휘 초반 프레임 시간

[지휘 화면 측정](../tests/profile_command.gd)은 전투 2초에 해당하는 준비 구간과 90프레임을 거친 뒤, 게임 시간 3.5초부터 33.5초까지 50 대 50 이동 명령을 그려요. 위의 전투 화면 측정과 같은 구도와 배치를 사용해요. 카메라와 UI가 포함된 최신 시제품을 준비하세요.

```powershell
$command = (Resolve-Path tests/profile_command.gd).Path
godot --path proto --windowed --resolution 1280x720 --disable-vsync --rendering-method forward_plus --audio-driver Dummy --script $command -- --seed=7 --sky=1 --lights=1 --samples=300
```

- `COMMAND` 한 줄에 `--samples`로 정한 프레임 수를 묶어요. 300이면 5초씩 6구간이에요. 소요 시간은 밀리초 단위로 [중앙값, P95] 순서예요. 각 항목의 백분위는 따로 계산하므로 더해도 전체 백분위가 되지 않아요.
- `frame`은 연속된 두 화면의 그리기 종료 간격, `update`는 게임 갱신, `overlay`는 함선 표식과 명령선, `hud`는 전황과 정보창을 그리는 함수의 실행 시간이에요. 다시 그리지 않은 프레임의 해당 UI 시간은 0이에요.
- `render`는 Godot의 `frame_pre_draw`부터 `frame_post_draw`까지의 경과 시간이어서 렌더링 제출과 대기가 포함돼요. GPU만의 실행 시간은 따로 측정해야 해요. `other`는 위 구간을 뺀 나머지 시간이고 `slow`는 1/60초를 넘긴 프레임 수예요.
- 두 빌드를 번갈아 실행하고 `COMMAND END`의 함선 상태 값과 같은 구간의 `draws`를 비교하세요. 표식을 그리는 방식이 바뀌면 그리기 호출 수는 달라질 수 있어요. [시인성 검사](../tests/check_visibility.gd)는 함종별 표식의 색과 중심, 함선 간 등화 셰이더 공유와 개별 밝기 설정도 확인해요.

### 장시간 전투와 메뉴 복귀

[반복 전투 검사](../tests/profile_endurance.gd)는 위의 화면 측정과 같은 전투 배치와 명령을 써요. 한 번 실행하면 한 프로세스에서 50 대 50 전체 관전, 근접 관전, 지휘 전투를 차례로 끝내고 매번 결과 화면에서 메뉴로 돌아와요. 관전 시점은 자동 순회를 해제해 시작 구도를 유지해요.

```powershell
$endurance = (Resolve-Path tests/profile_endurance.gd).Path
$log = Join-Path $PWD "out/quality/endurance.log"
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
godot --path proto --windowed --resolution 1280x720 --disable-vsync --rendering-method forward_plus --audio-driver Dummy --log-file $log --script $endurance -- --seed=7 --sky=1 --lights=1 --cycles=2 --samples=900
```

- `--cycles=2`는 세 장면을 두 번씩 실행해요. 전투 시간을 한 프레임에 1/60초씩 진행하므로 실제 경과 시간은 PC마다 달라요. `--samples=900`은 게임 시간 15초씩 묶어요. 끝까지 그린 뒤에만 구간별 통계를 계산하고 출력해요.
- `WINDOW`에서 `start_s`는 전투 시작 후 게임 시간이에요. `p95_ms`와 `p99_ms`는 프레임 시간, `update_p95_ms`는 게임 갱신 시간, `slow`는 1/60초가 넘은 프레임 수예요. 마지막 구간은 짧을 수 있어요. 같은 장면의 같은 시점끼리 `frames`와 `draws`를 함께 비교하세요. 전투 후반에는 남은 함선 수가 줄어요.
- `BATTLE`은 전투 결과와 진행한 프레임 수, 생존 함선 상태를 `outcome`에 기록해요. 같은 장면을 반복했을 때 이 값이 달라지거나 카메라가 바뀌면 검사가 실패해요.
- `MENU`는 메뉴로 돌아와 0.5초 기다린 뒤의 측정값이에요. 첫 복귀와 비교해 노드나 고아 노드 수가 바뀌거나 기존 함대·효과·표본 함선이 남으면 실패해요. `static_bytes`는 Godot의 정적 메모리, `video_bytes`는 렌더러가 보고한 비디오 메모리예요. 프로세스 전체 메모리는 운영체제에서 별도로 측정하세요.
- 종료 코드 0과 `ENDURANCE OK 6`을 확인하고 로그에 오류나 누수 경고가 없는지 살펴보세요. `--cycles=1 --limit=13`으로 짧게 실행하면 결과와 메뉴 복귀 경로만 빠르게 점검할 수 있어요.

### 이전 측정 기록

아래 4단계 기록은 Godot 4.6.3 소프트웨어 렌더링에서 측정한 그리기 호출, 삼각형, 픽셀 비교와 물리 결과예요. Godot 4.7.2의 [PC 벤치마크](../plans/archive/12_generator_expansion.md#실제-기기-검증)는 별도로 기록했어요.

| 회 | 날짜 | 묶음 | 찾고 고친 것 |
|---|---|---|---|
| 1 | 2026-12-17 | 36척 (3함종) | 애드온 그림자 메시가 Compatibility를 죽임 → 그림자 메시를 같은 단계로 |
| 2 | 2026-12-17 | 48척 (6함종) | 무법자 격자 장식이 LOD 오차를 두 배로, 먼 배가 LOD0만큼 무거움 → 격자 높이 낮춤 |
| 3 | 2026-12-18 | 64척 (8함종) | 둥근 면 매끈 처리가 배 전체를 매끈하게, 먼 배 창문이 꺼짐, 두 번 지은 결과가 다름 → 모두 고침 |
| 4 | 2026-12-19 | 80척 (10함종) | 고칠 것 없음 |

4회 결과(80척, 1280×720):

- 가져오기 13초, 경고 0, 표면 984개 모두 그림자 메시 단계 수 = 본 메시.
- 그리기 호출: 80척이 모두 멀면 160개(배마다 2개).
- 삼각형 LOD 켬/끔: 606 m에서 5.5만/11.5만, 236 m에서 2.4만/6.5만.
- LOD를 켠 화면과 끈 화면의 차이: 64 m 안에서 배 픽셀의 1% 이하.
- 먼 배로 바뀌는 순간: 가운데 값 2.9%, 가장 큰 것 9.7%(흩어진 1~2픽셀).
- 160척(두 벌) 먼 배 켬(끔), 1,500 m: Compatibility 960(4,624), Mobile 160(796), Forward+ 176(992).
- 물리(Jolt): 정면 충돌 18쌍이 25 m/s씩에서 0.75 m 안에서 멈춤, 무작위 120번 중 1.5 m 넘게 파고든 것 0.
- 포탑 조준: 159개, 8,948번, 가장 크게 벗어난 것 0.0004도.
- Validator 오류 0.

자세한 수치는 README "Godot에서 쓰기"와 CLAUDE.md "Known / open"에 있어요.

## 아직 못 한 것

- 모바일 실기에서 같은 30종으로 100척을 띄운 프레임 수치.
- 실제 GLES3 기기에서 마킹의 깊이 깜빡임(z-fighting): llvmpipe에서는 3.4 mm 띄운 마킹도 깜빡이지 않았지만, 키트는 24비트 깊이를 가정하고 띄워요.
- 모바일에서 햇빛 방향에 따른 마킹 그림자와 이동 중 깜빡임.
- [첫 사용 관찰과 실기 검증](../plans/development_plan.md#실기-검증)에 있는 실제 사용자 과제와 스피커·헤드폰 청취 검사. PC의 Mobile 렌더러 측정과 모바일 기기 측정은 구분해요.
