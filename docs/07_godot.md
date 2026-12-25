# 07 Godot 애드온과 예제

**한국어** · [English](07_godot.en.md)

이 문서는 **3D GLB 가져오기**를 다뤄요. [Shipkit 애드온](../godot/addons/shipkit/)은 게임에서 바로 쓸 수 있도록 `MSFT_lod`와 장면 밖의 먼 배 메시를 복원하고, 앞 방향과 충돌 노드를 맞춰요. 초기 검사는 Godot 4.6.3에서 진행했고 4.7.2에서는 선체의 꼭짓점 색 적용과 함대 화면을 확인했어요.

## 파일

| 파일 | 하는 일 |
|---|---|
| `plugin.cfg`, `plugin.gd` | 에디터 플러그인. 아래 둘을 등록하고, 배를 가져온 뒤 공유 텍스처의 밉맵을 켜요 |
| `msft_lod_gltf.gd` | `GLTFDocumentExtension`. glTF를 읽을 때 `MSFT_lod`의 LOD 메시와 먼 배 메시(장면 밖 노드)를 버리지 않고 노드 메타데이터(`_msft_lod`, `_shipkit_far`)로 남겨요. 모든 glTF에서 돌지만, LOD 단계나 먼 배(extras `far_node`)가 있는 노드에만 메타데이터를 남겨요 |
| `ship_import.gd` | `EditorScenePostImportPlugin`. 앞 방향 돌리기, LOD 단계 넣기, 충돌 옮기기, 마킹 재질, 먼 배 노드 |

## 설치

1. `godot/addons/shipkit` 폴더를 게임 프로젝트의 `addons/` 아래로 복사해요.
2. GLB와 공유 `textures/` 폴더의 상대 경로를 유지해 프로젝트에 복사해요. `--embed-textures`로 만든 GLB에는 텍스처가 들어 있어요. 함대 목록을 읽는 게임에는 `fleet.json`도 함께 넣으세요.
3. 프로젝트 설정 → 플러그인에서 "shipkit"을 켜요.
4. 애드온을 켜기 전에 가져온 GLB가 있으면 파일시스템 창에서 골라 다시 가져오기(Reimport)를 해요.

[`bench`와 `proto`](08_godot_projects.md)는 애드온과 모델을 함께 설치해요. 에디터에서 프로젝트를 열거나 `godot --headless --path proto --import`로 처음 한 번 가져오세요. 기존 프로젝트에서 애드온을 교체했다면 이미 가져온 GLB도 다시 가져와야 변경이 반영돼요.

## 2D 장면을 가져올 때

[시트와 슬라이스](06_output_format.md#2d-함선-시트)는 게임용 폴더를 통째로 복사하고 해당 함선의 `.tscn`을 배치해요. 이 경로에서는 3D 가져오기 애드온을 사용하지 않아요. 장면이 읽는 JSON을 내보내기 필터의 `*.json`에 포함하고 함께 제공된 라이선스를 유지하세요. [게임용 묶음과 원본 보관](11_studio_and_pixels.md#작업을-다시-열거나-옮길-때)에서 필요한 파일을 확인할 수 있어요.

## 가져오기 옵션

GLB를 고르고 가져오기 독에서 바꿔요(배마다 다르게 둘 수 있어요).

| 옵션 | 값 | 뜻 |
|---|---|---|
| `shipkit/forward` | `-Z (Godot forward)` 기본, `+Z (glTF model front)`, `+X (as exported)` | 배의 앞을 어디로 돌릴지 |
| `shipkit/far_distance` | 0~4, 기본 1.0 | 먼 배로 바뀌는 거리(`far_m`)에 곱하는 값. 0이면 먼 배 노드를 만들지 않아요 |
| Root Type (Godot 기본 옵션) | `Node3D` 기본, `RigidBody3D`, `CharacterBody3D`, `Area3D` … | 물리 몸체를 고르면 애드온이 충돌 모양을 루트 바로 아래로 옮겨요 |

모든 배에 한 번에 적용하려면 프로젝트 설정 → 가져오기 기본값(Import Defaults) → Scene에서 바꿔요.

## 가져올 때 일어나는 일

```
GLB 읽기 ─ msft_lod_gltf.gd: LOD 메시, 먼 배 메시를 메타데이터로 남김
  ↓
_pre_process (ship_import.gd): shipkit 배만
  앞 방향 돌리기: 메시, LOD 메시, 먼 배 메시, 충돌 점, 모든 노드 변환을 +Y 둘레로 돌림
  ↓
(Godot: -convcolonly → StaticBody3D, 그림자 메시, 자체 LOD)
  ↓
_post_process (ship_import.gd)
  LOD: 키트 LOD 메시를 그 메시의 LOD 단계로 (그림자 메시도 같은 단계로 다시 만듦)
  충돌: Root Type이 물리 몸체면 CollisionShape3D를 루트 아래로, StaticBody3D 지움
  마킹 재질: lights 재질을 TRANSPARENCY_ALPHA, render_priority 가장 앞으로
  먼 배: <배>_FAR MeshInstance3D를 배 옆에 두고 거리 설정
  ↓
plugin.gd (가져오기가 끝난 뒤): 그 배가 쓰는 textures/ 파일의 밉맵을 켜고 다시 가져옴
```

앞 방향, 충돌, 마킹, 먼 배는 키트가 만든 배(본체 노드 extras에 `shipkit`이 있는 GLB)에만 해요. LOD 넣기는 `MSFT_lod`가 있는 파일 모두에 해요.

### 앞 방향

기본(`-Z`)이면 가져온 배는 앞이 -Z, 위가 +Y, 오른쪽이 +X예요. 소켓도 함께 돌아서, 쏘거나 뿜는 방향은 소켓의 `-basis.z`예요. 무기 소켓은 앞(-Z)을, 엔진 소켓은 뒤(+Z)를 봐요.

| `shipkit/forward` | 배의 앞 | 소켓이 쏘는 방향 | 예제의 `forward` |
|---|---|---|---|
| `-Z` (기본) | -Z | `-basis.z` | `Vector3(0, 0, -1)` |
| `+Z` | +Z (`MODEL_FRONT`) | `+basis.z` | `Vector3(0, 0, 1)` |
| `+X` | +X (내보낸 그대로) | `+basis.x` | `Vector3(1, 0, 0)` |

사격 범위의 각도(0 = 정면, +90 = 왼쪽)는 `Basis(Vector3.UP, deg_to_rad(각도)) * Vector3.FORWARD`로 배 기준 방향이 돼요(기본 `-Z`일 때).

### LOD

키트의 LOD 메시가 배 메시의 LOD 단계로 들어가요. 노드는 `MeshInstance3D` 하나 그대로이고, 재질(표면)마다 단계가 생겨요. Godot는 오차(`lod_error_m`)가 화면에서 1픽셀보다 작아지면 다음 단계로 넘어가요. 프로젝트 설정 `rendering/mesh_lod/lod_change/threshold_pixels`(기본 1.0)를 키우면 더 일찍 줄어요.

- 어떤 단계에서 재질 하나가 통째로 없어지면 그 단계에서는 그 재질을 그리지 않아요(빈 삼각형 하나를 넣어요).
- Godot는 표면 자신보다 짧은 인덱스 목록만 단계로 받아서, 키트는 각 단계의 `lights` 표면을 LOD0보다 작게 만들어요.
- 그림자 메시도 같은 단계로 다시 만들어요. Godot가 만든 그림자 메시를 그대로 두면 Compatibility 렌더러가 먼 단계의 그림자를 그릴 때 죽었어요.
- 포탑 머리와 포신도 각자 LOD를 가져요.

애드온이 없으면 Godot가 스스로 LOD를 만드는데, 각진 면과 상자 UV 때문에 선체(삼각형의 77~85%)를 거의 줄이지 못해요.

### 먼 배

`<배>_FAR` `MeshInstance3D`가 배 노드 옆(형제)에 같은 변환으로 생겨요.

- `visibility_range_begin` = `far_m` × `shipkit/far_distance`, 여유(`visibility_range_begin_margin`) 5%. 멀어질 때는 1.05배, 다가올 때는 0.95배 거리에서 바뀌어요.
- 배 노드의 `visibility_parent`가 `<배>_FAR`라서, 가까우면 배와 그 아래(포탑, 소켓) 전부, 멀면 먼 배만 그려요. 숨은 배의 노드(소켓, 포탑, 충돌)는 그대로 움직이고 쓸 수 있어요.
- 게임 중에 거리를 바꾸려면 `<배>_FAR`의 `visibility_range_begin`을 고쳐요.
- 먼 배 메시도 LOD 단계와 그림자 메시를 가져요. 그림자·레이어·GI 설정은 배를 따라가요.
- 재질은 배 메시의 같은 이름 재질을 그대로 써요. 그리기 호출은 배마다 2개예요.

### 선체 색과 마킹 재질

Godot 4.7.2에서 일부 `hull` 재질이 GLB의 `COLOR_0`을 읽고도 바탕색에 곱하지 않아 선체가 하얗게 보였어요. 애드온은 꼭짓점 색이 있는 내장 `hull` 재질의 `vertex_color_use_as_albedo`를 켜요. 기존 프로젝트는 애드온을 갱신한 뒤 해당 GLB를 다시 가져오세요. 배를 다시 생성할 필요는 없어요. [가져온 재질 검사](09_quality.md#계열과-사용감-검사)로 실제 적용 여부를 확인할 수 있어요.

glTF의 알파 블렌드 재질을 Godot는 깊이 선패스(`TRANSPARENCY_ALPHA_DEPTH_PRE_PASS`)로 가져와요. 그러면 배마다 그리기 호출이 하나 늘고, 판에서 살짝 뜬 마킹이 그림자를 드리워요. 애드온은 `lights` 재질을 보통 알파(`TRANSPARENCY_ALPHA`)로 바꾸고 `render_priority`를 가장 앞(-128)으로 둬요. `ultra` 전투기의 비치는 `canopy` 유리도 보통 알파로 바꿔요. 그대로 두면 유리가 그림자를 드리워 조종석 안이 깜깜해져요. 사용자가 바꿔 끼운 재질(파일로 저장된 재질)은 건드리지 않아요.

### 텍스처 밉맵

배들은 `textures/`의 같은 파일을 함께 써서 Godot도 텍스처를 파일마다 한 번만 올려요. 그냥 놓인 이미지 파일은 밉맵 없이 가져와지기 때문에, `plugin.gd`가 배를 가져온 뒤 그 배의 텍스처 밉맵을 켜고 다시 가져와요. 사용자가 손댄 텍스처는 건드리지 않아요.

## 가져온 장면

```
<루트>                       Root Type (기본 Node3D)
├ cruiser_01                 MeshInstance3D: 배, LOD 단계, visibility_parent = cruiser_01_FAR
│ ├ (StaticBody3D            Root Type이 Node3D일 때 Godot가 -convcolonly로 만든 충돌
│ │   └ CollisionShape3D)
│ ├ socket_engine_0 …        Node3D
│ ├ socket_light_0 …
│ ├ socket_missile_0 …       고정 무기
│ └ turret_cannon_0          MeshInstance3D: 포탑 머리 (rotation.y로 돎)
│   └ turret_cannon_0_gun    MeshInstance3D: 포신 (rotation.x로 듦)
│     └ socket_cannon_0
├ cruiser_01_FAR             MeshInstance3D: 먼 배
└ CollisionShape3D           Root Type이 물리 몸체일 때 (StaticBody3D 대신)
```

노드의 glTF extras는 `get_meta("extras")`로 읽어요.

```gdscript
# 배 장면에서 무기 소켓을 모두 찾기
func weapon_sockets(root: Node) -> Array:
	var out := []
	for n in root.find_children("socket_*", "", true, false):
		var x = n.get_meta("extras") if n.has_meta("extras") else {}
		if x.has("weapon"):
			out.append(n)   # x.weapon, x.mount, x.up, x.free_deg, x.arc
	return out

# 쏘는 자리와 방향 (shipkit/forward 기본)
var from: Vector3 = socket.global_position
var dir: Vector3 = -socket.global_transform.basis.z
```

`arc`는 `[시작, 끝, 시작, 끝, …]`의 펼친 목록이에요. 형식은 [06 출력 형식](06_output_format.md)에 있어요.

## 물리

- Root Type을 `RigidBody3D`로 가져오면 배가 곧 물리 몸체예요. 충돌 모양은 볼록 껍질 하나(점 50~253개)예요.
- **물리 엔진은 Jolt를 권해요**(프로젝트 설정 → Physics → 3D → Physics Engine). Godot 4.6.3 기본값(GodotPhysics3D)은 큰 볼록 껍질끼리 접촉점을 못 만들 때가 있어 몇 틱 동안 파고들어요. 키트 껍질이 아니라 Godot 쪽 문제예요(Godot가 만든 껍질로도 같았어요).
- 기본 무게는 1 kg이라 게임에서 `mass`를 정해요.
- 얇은 전투기는 빠르면 서로 지나칠 수 있어요. `continuous_cd`를 켜요(Jolt에서 150 m/s씩까지 막았어요).
- 80척이 엉켜 부딪히는 장면(15초)에서 프레임당 0.4~0.65 ms(Jolt), 3.0 ms(GodotPhysics3D)였어요.

## 안티에일리어싱

배 윤곽의 계단은 게임 프로젝트 설정 `rendering/anti_aliasing/quality/msaa_3d`(2x, 4x)로 줄여요. 세 렌더러 모두 돼요. Compatibility에는 FXAA가 없고, 알파 커버리지도 그리지 않아서(4.6.3) 키트는 마킹을 알파 블렌드로 그려요.

## 애드온 없이 쓰면

| | 애드온 있음 | 애드온 없음 |
|---|---|---|
| 앞 | -Z (옵션) | +X |
| 소켓 방향 | `-basis.z` | `basis.x` |
| LOD | 키트 LOD | Godot가 만든 LOD (선체는 거의 안 줄어요) |
| 먼 배 | `<배>_FAR` | 들어오지 않음 (장면 밖) |
| 충돌 | Root Type에 맞춰 옮김 | `StaticBody3D` |
| 마킹 재질 | 보통 알파, 그림자 없음 | 깊이 선패스 (+1 그리기 호출, 그림자) |
| 텍스처 밉맵 | 바로 켜짐 | 에디터가 3D에서 그릴 때 켜짐 |

## 알아 둘 것

- 고급 가져오기 창(Advanced Import Settings)의 미리보기는 애드온이 손대기 전 모습이라 앞이 +X로 보여요.
- 가져오기 스크립트에서 노드를 옮길 때는 owner를 먼저 비워야 "owner inconsistent" 경고가 안 나요(애드온이 이렇게 해요).
- 헤드리스(SceneTree) 스크립트에서는 루트가 `_initialize` 뒤에 트리에 들어가서, 먼저 `await process_frame`을 해요.

## 예제 스크립트 (`godot/examples`)

애드온의 일부가 아니라 게임이 고쳐 쓰라고 둔 스크립트예요. 시제품(`godot/prototype`)이 둘 다 써요.

### `turret_aim.gd`: 포탑 조준

가져온 배 장면 아래에 `Node`를 하나 넣고 붙여요. 포탑을 찾아(`turret_*` 노드의 extras) 목표 쪽으로 돌리고, 어느 소켓이 목표를 겨눴는지 알려 줘요. 쏘는 건 게임이 해요.

| 내보낸 값 | 기본 | 뜻 |
|---|---|---|
| `ship` | 부모 노드 | 배 노드 |
| `target` | 없음 | 목표 노드 |
| `yaw_speed`, `pitch_speed` | 90, 60 | 초당 도 |
| `min_pitch`, `max_pitch` | 0, 75 | 포신 각도 범위 |
| `tolerance` | 1 | 이 각도 안이면 겨눈 것으로 봄 |
| `forward` | `(0, 0, -1)` | 가져오기의 `shipkit/forward`에 맞춤 |

- `aim_at(위치)`: 목표 지점. `aim_at(null)`이면 정면으로 돌아와요.
- `sockets_on_target() -> Array[Node3D]`: 목표를 겨눴고 사격 범위 안인 포탑의 소켓.
- 목표가 사격 범위(`arc`) 밖이면 포탑은 정면으로 쉬어요. 포신 높이까지 계산해서 소켓에서 나가는 사격선이 목표를 지나요.
- 시험: 포탑 159개, 8,948번 겨눠 가장 크게 벗어난 게 0.0004도.

### `ship_lights.gd`: 불빛 플레어

배 노드 옆(배 장면의 루트 아래)에 `Node3D`를 넣고 붙여요. 배 노드 아래에 넣으면 먼 배로 바뀔 때 함께 숨어요. 불빛 소켓을 한 번 읽어 배마다 `MultiMesh` 하나(그리기 호출 1개)로 그려요.

| 내보낸 값 | 기본 | 뜻 |
|---|---|---|
| `ship` | 부모 아래에서 extras `shipkit`이 있는 노드를 찾음 | 배 노드 |
| `size_by_kind` | nav 5, stern 5, beacon 6, strobe 8 | 렌즈 크기의 배수 |
| `energy` | 3 | 밝기 |
| `min_px` | 3 | 화면에서 이보다 작아지지 않음 |
| `forward` | `(0, 0, -1)` | 가져오기의 `shipkit/forward`에 맞춤 |
| `lights_on` | true | 켜고 끄기 |

- 깜빡임은 셰이더가 `TIME`과 소켓의 `blink`로 계산해서 스크립트가 매 프레임 할 일이 없어요.
- 카메라를 보는 사각형을 가산 혼합으로 그려요. 항해등과 꼬리등은 반대쪽을 보면 흐려지고, 선체 뒤의 등은 가려져요.
