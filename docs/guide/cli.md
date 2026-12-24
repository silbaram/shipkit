# 명령행에서 함선 만들기

**한국어** · [English](cli.en.md)

[Shipkit](../../README.md) · [사용 안내](../README.md#작업별로-찾아보기) · [Studio 화면](../12_studio_screen_guide.md)

한 척을 시험할 때는 `--seed`를 지정하세요. 전체 묶음은 `build`로 만들고 [기존 묶음을 갱신](#기존-묶음-갱신)할 때는 덮어쓸 범위를 확인하세요.

[한 척 만들기](#씨앗으로-한-척-만들기) · [계열 비교](#같은-호위함을-여섯-형식으로-비교하기) · [출력 파일](#결과물) · [게임용과 고품질](#두-판의-차이)

## 명령

저장소 루트에서 실행하세요. 예시의 `python`은 [가상 환경](README.md#준비)의 Python이에요. Windows에서는 `.\bpyenv\Scripts\python.exe`, macOS·Linux에서는 `bpyenv/bin/python`으로 바꿔도 돼요.

```
python shipkit.py doctor                   # 전체 환경 진단
python shipkit.py doctor --only build      # 3D 함선 생성 도구만 확인
python shipkit.py studio                   # 한국어 생성 화면
python shipkit.py build                    # 게임용(game)과 고품질(hi) 묶음을 out/ 에 함종마다 3척씩 (10개 함종, 30척)
python shipkit.py build --roles fighter --seed 1 --profile game --preview  # 씨앗 1의 전투기 한 척과 미리보기
python shipkit.py build --profile game --per-role 5 --roles fighter,frigate
python shipkit.py build --only fighter_02 --preview   # 한 척만 다시 뽑아 fleet.json에 합치기, 미리보기 그림과 함께
python shipkit.py build --embed-textures   # 텍스처를 GLB마다 품기 (textures/ 폴더 없이 배마다 파일 하나)
python shipkit.py build --look corsair --out out_corsair  # 모든 배를 커세어로 (vanguard = 이지스, sovereign = 소버린; regular·outlaw도 받아요; 없으면 번호 차례로 섞어서)
python shipkit.py check                    # 함종 레시피 검사 (함종마다 15척)
python shipkit.py verify out/game          # 뽑은 GLB를 다시 읽어 검사
python shipkit.py bench                    # 기기에서 프레임을 재는 Godot 프로젝트를 bench/ 에
python shipkit.py proto                    # 함대전 게임 시제품을 proto/ 에
```

`bench`로 만든 프로젝트는 [성능 측정](benchmark.md)에서, `proto`로 만든 프로젝트는 [시험 비행과 함대 지휘](prototype.md)에서 이어가세요.

`build`는 GLB를 쓰기 전에 [메시를 검사](../09_quality.md#내보내기-직전-메시-검사)해요. LOD와 먼 배에서 중복 면이나 모서리를 정리하면 `[mesh]`에 전후 개수가 나와요. 고유한 면이 사라지면 내보내기를 중단해요.

GLB를 뽑은 뒤에는 `verify`를 저절로 돌려요. `--no-verify`는 이 다시 읽기 검사만 꺼요.

같은 키트 코드와 같은 bpy 버전에서 함종·세력·형식·씨앗과 출력 설정을 같게 하면 모양, 도색, LOD, 충돌 모양까지 같은 GLB가 나와요.

### 씨앗으로 한 척 만들기

```sh
python shipkit.py build --roles fighter --look sovereign --seed 1 --profile game --preview
```

소버린 전투기 한 척을 만듭니다. 처음 실행하면 `out/studio/seed-1/game/`에 `fighter_02.glb`와 미리보기 `preview_fighter_02_persp.png`가 생겨요. `--seed 1` 값을 바꿔 다른 모양을 찾아보세요. 세력을 유지하려면 `--look`을 그대로 두세요. 세력을 생략한 기본형은 씨앗에 따라 세력도 달라져요.

| 같은 입력 씨앗 1 | 생성하는 파일 |
|---|---|
| `--roles fighter --seed 1` | 기본형 `fighter_02.glb` |
| `--roles fighter --variant strike --seed 1` | 타격형 `fighter_02.glb` |
| `--roles fighter --variant all --seed 1` | 요격형 `fighter_03.glb`, 타격형 `fighter_04.glb` |
| `--roles frigate --variant all --seed 1` | 여섯 형식 `frigate_07.glb`~`frigate_12.glb` |

- 씨앗은 0부터 시작해요. 선택한 함종마다 해당 씨앗만 만들어요. `--roles`를 생략하면 기존과 같이 기본형은 10개 함종, `--variant`를 쓰면 호위함을 선택해요.
- 만들기 전에 파일명과 저장 위치를 보여 줘요. 균형 검사로 최종 씨앗이 `frigate-1r1`이 돼도 다시 만들 때는 처음 입력한 `--seed 1`을 써요.
- 같은 씨앗을 다시 실행하면 `seed-1-2`, `seed-1-3`처럼 새 폴더에 저장해요. 기본 설정은 한 작업 폴더에 `game`과 `hi`를 함께 만들어요. 직접 지정한 `--out`에 만들려는 프로필 폴더가 이미 있으면 시작 전에 멈춰요. 새 경로를 고르거나 `--out`을 생략하세요.
- `--seed`는 `--only` 또는 `--per-role`과 함께 쓰지 않아요. 기존 묶음에서 파일 하나만 다시 만들 때는 `--only`를 쓰세요. 예를 들어 `--only fighter_02`처럼 확장자를 빼고 적어요. 빈 항목이나 선택한 함종·형식·씨앗 수 범위 밖의 이름이 하나라도 있으면 쓰기 전에 멈춥니다.

### 기존 묶음 갱신

`--seed`와 `--only` 없이 뽑으면 그 판의 폴더(`out/game` 등)를 이번에 뽑은 배들로 새로 채워요. 예전에 뽑았지만 이번에는 안 뽑은 배의 파일(GLB, `spec.json`, 미리보기 그림)과, 이번 배들이 쓰지 않는 `textures/`의 텍스처는 지워요. 예를 들어 `--per-role 5`로 뽑은 뒤 `--per-role 3`으로 뽑으면 `fighter_04`, `fighter_05`가 지워지고, `--roles fighter`로만 뽑으면 다른 함종의 배가 지워져요. 키트가 만든 이름(`fighter_01.glb` 처럼 함종 이름과 번호, 텍스처는 `이름_해시6자리.jpg`)의 파일만 지우고, 그 밖의 파일은 그대로 둬요. `--only`로 뽑을 때는 아무것도 지우지 않고 `fleet.json`에 합쳐요.

### 같은 호위함을 여섯 형식으로 비교하기

```
python shipkit.py build --variant all --per-role 2 --wear --out out/escort
python shipkit/similarity.py out/escort/game out/review
```

첫 명령은 이지스 호위함을 씨앗 두 개로 6척씩 만들어요. 두 번째 명령은 `out/review/similarity.html`에 위와 옆에서 본 윤곽, 장착 위치와 부품 차이를 보여 줘요. 기존 `game` 묶음도 비교할 수 있어요.

- `--variant all`은 초기형(`early`), 개량형(`refit`), 중무장형(`heavy`), 대공형(`aa`), 미사일형(`missile`), 정찰형(`recon`) 순서예요. `--variant recon`처럼 한 형식만 뽑을 수도 있어요.
- 같은 씨앗의 여섯 형식은 선체, 기수, 추진부, 길이와 함번을 공유해요. 씨앗을 바꾸면 기수와 길이, 포신 수나 장갑 등 [형식별 장비](../04_roles.md#이지스-호위함-계열)도 달라질 수 있어요.
- `--wear`는 모든 세력에 쓸 수 있어요. 노즐 열변색, 교체한 패널, 모서리 마모를 꼭짓점 색으로 더해요.
- `--seed`와 `--out`을 생략하면 이지스 호위함은 `out/variants/<형식>/`에, 그 밖의 계열은 그 아래 `<세력>/<함종 목록>/`에 저장해요. 사용감을 켜면 그 아래 `wear/`에, 사용감만 켜면 `out/wear/`에 저장해요. 두 옵션을 모두 생략하면 기존 `out/game`과 `out/hi`를 써요.

### 다른 세력과 민간선 만들기

이지스(`vanguard`), 커세어(`corsair`), 소버린(`sovereign`)에서 다음 조합을 쓸 수 있어요. `--variant all`은 각 함종에서 지원하는 형식을 표의 순서로 모두 만들어요.

| `--roles` | 형식 | 씨앗 하나당 함종별 척 수 |
|---|---|---:|
| `fighter` | 요격형 `interceptor`, 타격형 `strike` | 2 |
| `corvette` | 호위형 `escort`, 초계형 `patrol` | 2 |
| `frigate,destroyer,cruiser,battleship` | `early`, `refit`, `heavy`, `aa`, `missile`, `recon` | 6 |
| `carrier` | 출격형 `launch`, 정비형 `service` | 2 |
| `transport,freighter` | 적재형 `haul`, 급유형 `fuel` | 2 |
| `miner` | 굴착형 `bore`, 탐사형 `survey` | 2 |

```
python shipkit.py build --roles destroyer,cruiser,battleship --look corsair --variant all --per-role 1 --out out/corsair
python shipkit.py build --roles transport,freighter,miner --look sovereign --variant all --per-role 2 --out out/industry
python shipkit.py build --roles cruiser --look vanguard --variant recon --per-role 3 --wear
python shipkit.py build --roles fighter,corvette,carrier --look sovereign --variant all --per-role 3 --out out/wing
```

위 명령은 차례로 18척, 12척, 3척, 18척을 만들어요. 마지막 명령에서는 각 함종의 01·02가 같은 씨앗의 두 임무형이고, 03·04부터 씨앗이 바뀌어요. 세 세력 10개 함종에서 씨앗 하나로 총 108척을 만들 수 있어요. 센서·급유·채굴·정비 기능은 외형으로 표현해요.

기본 항모·수송선·대형 화물선은 같은 선체를 골라도 중앙부 길이, 폭과 높이가 씨앗마다 달라져요. 적재 구조에 따라 화물칸 길이와 간격, 선미 장갑과 엔진 지지대도 바뀌어요. [14단계 결과](../../plans/archive/14_silhouettes_and_families.md)에서 변경 전후를 확인하세요.

## 생성 품질 보고서

기본 묶음을 만든 뒤 `python shipkit.py quality out/game --rebuild frigate_02`를 실행하면 [검사 기준](../09_quality.md#생성-품질-보고서)에 따라 장비 접합, 세력별 필수 부품, 포탑 동시 선회와 중복을 확인해요. 지정한 배는 임시 폴더에서 단독으로 다시 만들어 비교해요. `out/quality/index.html`에서 문제 위치, 씨앗과 재현 명령을 볼 수 있어요.

[13-6 고정 표본 비교](../../plans/archive/13_family_and_detail.md#13-6--생성-품질-자동-검사)에는 항모·수송선·대형 화물선 90척을 써요. 유사 후보는 따로 표시하며, 이 결과로 씨앗을 다시 뽑지 않아요.

## 결과물

기본 `build`는 `out/game/`과 `out/hi/`에 묶음을 만들어요. **한 척을 게임으로 옮길 때는 GLB와 같은 폴더의 `textures/`를 함께 복사하세요.** 함대 목록을 읽는 게임에는 `fleet.json`도 필요해요.

| 파일이나 폴더 | 들어 있는 내용 | 언제 쓰나요? |
|---|---|---|
| `fighter_01.glb` | 선체, 포탑, 거리별 메시, 충돌 껍질, 소켓 | [3D 게임으로 가져올 때](godot.md#godot에서-쓰기) |
| `fighter_01.spec.json` | 이 배 한 척의 설계도 | 부품 배치나 생성 설정을 확인할 때 |
| `textures/` | 한 묶음의 여러 배가 공유하는 텍스처 | GLB에 텍스처를 내장하지 않은 경우 |
| `fleet.json` | 함선마다 함종, 세력, 길이, 무장, 파일 크기 등을 모은 목록 | 조건에 맞는 배를 찾거나 장비를 연결할 때 |

### 모델과 장착 위치 확인하기

- **선체**는 미터 단위이고 앞 방향은 +X예요. [Godot 애드온](godot.md)은 가져올 때 앞 방향을 -Z로 돌려요. 본체 노드의 `extras`에는 키트 식별값 `shipkit: 1`, 거리별 메시 정보, 먼 배 노드 이름 `far_node`와 전환 거리 `far_m`가 들어가요.
- **거리와 충돌**에 따라 본체 메시, [LOD 3단계](appearance.md#lod)(`MSFT_lod`), [먼 배 메시](appearance.md#먼-배-메시)(`<배>_FAR`), 충돌용 볼록 껍질(`-convcolonly`)을 사용해요.
- **엔진과 불빛**은 `socket_engine_N`과 [`socket_light_N`](appearance.md#불빛)에서 위치를 찾아요.
- **무기**는 `socket_<무기>_N`(예를 들어 `socket_laser_0`)에 연결해요. `extras`의 `weapon`, `mount`, `up`, `free_deg`, `arc`로 [사격 범위](weapons.md#사격-범위)를 확인해요. 회전하는 [포탑](weapons.md#포탑)의 노드 이름은 `turret_<무기>_N`이에요.

### 텍스처를 공유하거나 내장하기

기본 GLB는 `textures/hull_normal_051b4d.jpg`처럼 상대 경로로 이미지를 찾아요. 파일 이름 끝에는 내용의 해시가 붙어 같은 텍스처는 한 번만 저장해요. `verify`는 파일 존재 여부와 해시를 확인해요. Unity, Unreal, three.js 등으로 가져갈 때도 상대 경로를 유지하세요.

[선체 색](appearance.md#도색)은 꼭짓점에 기록해요. 기본 공유 텍스처는 판 무늬(`hull_base`), 창문 바탕(`hull_lights_base`), 거칠기(`hull_mr`), 법선 맵(`hull_normal`), 창문 빛(`hull_windows_emit`), 등과 문자·문장·라벨을 담은 투명 PNG(`decals`), 마킹 발광(`decals_emit`)까지 일곱 개예요. 커세어가 있으면 사용감이 있는 `hull_base_worn`과 `hull_lights_base_worn`을 더해 아홉 개예요.

파일 하나로 전달하려면 `--embed-textures`로 생성하세요. 게임용 GLB는 한 척당 약 0.5MB가 늘어 0.8~2.5MB가 되고 Godot도 텍스처를 배마다 따로 꺼내요. `--only`와 함께 쓰면 특정 함선에만 내장할 수 있어요. `--only` 없이 전체 묶음을 내장 방식으로 다시 만들면 더 이상 사용하지 않는 `textures/` 폴더가 삭제돼요.

### 함대 목록 읽기

| `fleet.json` 항목 | 확인할 내용 |
|---|---|
| `look`, `faction` | [세 세력](ships.md#세-세력)의 이름이에요. 이지스 네이비는 `regular`와 `vanguard`, 커세어는 `outlaw`와 `corsair`, 소버린은 둘 다 `sovereign`이에요. |
| `paint`, `markings` | 선체 색, 강조색과 위치, [함번과 문장](appearance.md#마킹)의 종류, 개수 `built`, 삼각형 수 `tris`, 표면과의 간격 `offset_m`을 확인해요. |
| `weapons_asked`, `weapons` | 요청한 무기 수와 실제 장착 목록을 비교해요. 소켓, 무기 종류, 회전 여부, 사격 범위와 포탑 노드 이름이 들어가요. |
| `turrets` | 포탑 머리와 포신 노드, 소켓, 삼각형 수 `tris`, 단계별 `lod_tris`와 오차 `lod_error_m`을 확인해요. |
| `lights` | 소켓 이름, 등 종류 `light`, 색 `color`, 렌즈 크기 `size_m`와 점멸 방식 `blink`를 읽어요. |
| `tris`, `lod_error_m`, `far` | 회전 포탑을 제외한 본체의 삼각형 수와 오차를 읽어요. `far`에는 먼 배 노드, 전환 거리 `distance_m`, 기준 픽셀 `px`, 삼각형 수와 오차 `error_m`, 단계별 `lod_tris`와 `lod_error_m`가 있어요. |
| `textures`, `textures_embedded` | 내장한 배는 목록이 비어 있고 `textures_embedded`가 `true`예요. `verify`는 각 배의 설정에 맞춰 검사해요. |

크기, 사용한 부품, 엔진·무기·불빛 소켓 수와 나머지 필드는 [출력 형식과 값 예시](../06_output_format.md#fleetjson)를 참고하세요.

## 두 판의 차이

판 설정은 `shipkit/profiles.py` 한 곳에 있어요.

| 판 | 모서리 다듬기 | 쓰임 |
| --- | --- | --- |
| game | 선체의 큰 모서리만 (팔, 장식, 무기는 그대로) | 게임 안, GLB 0.4~2.2MB |
| hi | 30도보다 날카로운 모든 모서리를 두 단으로 둥글게 | 가까이 찍는 그림, GLB 1.1~12MB |

텍스처는 JPEG(마킹 아틀라스만 투명도 때문에 PNG)이고, game 판은 1024px(`textures/` 0.5MB), hi 판은 2048px(`textures/` 1.3MB)예요. game 판의 모서리는 곧게 한 번 깎고(삼각형이 적어요), hi 판은 둥글게 깎아서 가까이서 모서리에 빛이 맺혀요. 대신 hi 판은 삼각형이 game 판의 3~6배예요.
