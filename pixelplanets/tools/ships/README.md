# 우주선 픽셀 그림 (shipkit.py pixel ships)

**한국어** · [English](README.en.md)

3D 함선(GLB)을 상면 또는 사선으로 촬영해 게임용 픽셀 시트를 만듭니다. 실시간 연속 회전이 필요하면 [게임용 슬라이스](#게임용-슬라이스)를 선택하세요.

```bash
GODOT=/path/to/godot python3 shipkit.py pixel ships out/game --out fleet
GODOT=/path/to/godot python3 shipkit.py pixel ships out/game --projection oblique --out fleet_oblique
```

배마다 나오는 것:

- `이름.png`: 방향마다 따로 그린 시트. 칸 i는 화면 오른쪽에서 시계 방향으로 i × 360/방향수 도를 향합니다(Godot 2D의 rotation과 같음).
- `이름_normal.png`: 노멀맵(초록 = 위). 2D 조명을 받으면 해가 있는 쪽이 밝아집니다.
- `이름_glow.png`: 엔진, 불빛처럼 스스로 빛나는 곳(흰색). 그늘에서도 밝게 남습니다.
- `이름.json`: 칸 크기, 길이와 폭(픽셀), 소켓 위치(`sockets_px`, 방향 0일 때 배 가운데에서 잰 값).
- `이름.tscn`: 끌어다 놓는 Godot 장면. 폴더의 `ship_sprite.gd`, `ship_lit.gdshader`를 씁니다.

설정:

| 옵션 | 기본 | 뜻 |
| --- | --- | --- |
| `--mpp` | 0.3 | 1픽셀이 몇 미터인지. 모든 배에 같은 값을 써서 크기 차이가 그대로 남습니다. 0.3이면 6m 전투기는 약 22픽셀, 44m 전함은 약 147픽셀. |
| `--projection` | top | 상면은 `top`, 사선은 `oblique`입니다. 두 투영 방식의 출력 폴더를 분리하세요. |
| `--directions` | 상면 16, 사선 32 | 시트에 그릴 방향 수(1..64). 방향마다 따로 그립니다. |
| `--colors` | 16 | 배 한 척에 쓰는 색 수. 모든 방향이 같은 팔레트를 씁니다. |
| `--no-outline` | | 테두리 선을 그리지 않습니다. |
| `--supersample` | 8 | 크게 그린 뒤 줄이는 배수(1..16). |

게임에서는 `heading`(라디안)을 바꾸면 가까운 방향의 칸으로 바뀝니다. 발사점은 `ship.to_global(ship.socket_position("socket_rotary_0"))`처럼 실제 소켓 이름으로 조회합니다. 구형 상면 시트에 쓰는 `turn_point()`는 높이를 반영하지 않습니다. [투영 규약](../../../docs/06_output_format.md#2d-함선-시트)을 참고하세요.

전투 예제의 세 번째 인수로 투영 방식을 지정합니다. 예를 들어 `pixelplanets/examples/battle/make.sh out/game out/battle_oblique oblique`는 사선 함대를 새 Godot 프로젝트에 넣습니다.

LOD와 충돌용 메시(`_LOD1`, `_LOD2`, `_FAR`, `-convcolonly`)는 건너뛰고 본체만 그립니다.

## 게임용 슬라이스

[ply2d 설치](../../README.md#자유-회전과-게임용-시트) 후 저장소 루트에서 실행합니다. GLB 한 척이나 한 폴더의 함대를 같은 축척으로 변환할 수 있습니다. 출력은 새 폴더 또는 빈 폴더로 지정하세요.

```powershell
& $py shipkit.py pixel stack-pack out/game --out out/pixel/stack_fleet --mpp 0.3
& $py pixelplanets/examples/battle/make.py out/game/fighter_02.glb out/battle_compare compare
& $env:GODOT --headless --path out/battle_compare --import
& $env:GODOT --path out/battle_compare
```

첫 줄은 게임에 넣을 함대를 만듭니다. 폴더를 통째로 옮겨 함선 장면을 배치하세요. `ship.heading = deg_to_rad(9.0)`으로 9°를 지정할 수 있습니다. `DirectionalLight2D`로 광원을 배치하면 선체는 회전 방향에 따라 명암이 변하고, 엔진의 발광은 유지됩니다. [출력 형식과 소켓](../../../docs/06_output_format.md#2d-함선-슬라이스)을 참고하세요.

나머지 세 줄은 독립된 [전투 예제](../../examples/battle/make.py)를 만듭니다. **Tab**으로 같은 함선의 슬라이스와 사선 32방향 시트를 바꿔 보세요. 여러 함종을 보려면 GLB 대신 `out/game`을 넣으세요. 마지막 인수는 상면 `top`(기본), 사선 `oblique`, 연속 회전 `stack`, 두 표현을 전환하는 `compare` 중 하나입니다. 셸에서는 같은 인수로 `make.sh`를 실행할 수 있습니다.
