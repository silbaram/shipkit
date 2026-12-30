# 우주선 픽셀 그림 (shipkit.py pixel ships)

**한국어** · [English](README.en.md)

3D 함선(GLB)을 상면·사선 또는 아이소메트릭 격자에 맞춰 게임용 픽셀 시트로 만듭니다. 실시간 연속 회전이 필요하면 [게임용 슬라이스](#게임용-슬라이스)를 선택하세요.

```bash
GODOT=/path/to/godot python3 shipkit.py pixel ships out/game --out fleet
GODOT=/path/to/godot python3 shipkit.py pixel ships out/game --projection oblique --out fleet_oblique
```

한 척마다 다음 다섯 파일을 만듭니다.

- `이름.png`는 방향별 색상 시트입니다. 칸 `i`는 월드 평면에서 기수를 +X에서 +Z 방향으로 `i × 360° / 방향 수`만큼 돌립니다.
- `이름_normal.png`: 노멀맵(초록 = 위). 2D 조명을 받으면 해가 있는 쪽이 밝아집니다.
- `이름_glow.png`: 엔진, 불빛처럼 스스로 빛나는 곳(흰색). 그늘에서도 밝게 남습니다.
- `이름.json`에 칸 크기, 축척, 소켓 위치를 기록합니다. 첫 칸의 소켓 위치는 `sockets_px`입니다.
- `이름.tscn`은 Godot 장면입니다. 셰이더, 스크립트, JSON, 라이선스도 함께 옮기세요.

출력 폴더에 같은 이름의 스크립트나 셰이더가 있으면 내용을 비교합니다. 내용이 같으면 기존 파일을 그대로 사용합니다. 직접 수정했거나 이전 버전의 파일이라 내용이 다르면 변환을 중단합니다. 이때는 새 폴더를 지정하세요.

아래 옵션으로 렌더링을 조정합니다.

| 옵션 | 기본 | 뜻 |
| --- | --- | --- |
| `--mpp` | 0.3 | 1픽셀이 몇 미터인지. 모든 배에 같은 값을 써서 크기 차이가 그대로 남습니다. 0.3이면 6m 전투기는 약 22픽셀, 44m 전함은 약 147픽셀. |
| `--projection` | top | `top`, `oblique`, `isometric`, `dimetric` 중 하나를 고릅니다. 투영마다 출력 폴더를 분리하세요. |
| `--directions` | 상면 16, 나머지 32 | 시트에 그릴 방향 수(1~64)입니다. |
| `--colors` | 16 | 배 한 척에 쓰는 색 수. 모든 방향이 같은 팔레트를 씁니다. |
| `--no-outline` | | 테두리 선을 그리지 않습니다. |
| `--supersample` | 8 | 크게 그린 뒤 줄이는 배수(1..16). |

게임에서는 `heading`(라디안)을 바꾸면 가까운 방향의 칸으로 바뀝니다. 발사점은 `ship.to_global(ship.socket_position("socket_rotary_0"))`처럼 실제 소켓 이름으로 조회합니다. 구형 상면 시트에 쓰는 `turn_point()`는 높이를 반영하지 않습니다. [투영 규약](../../../docs/06_output_format.md#2d-함선-시트)을 참고하세요.

[전투 예제](../../examples/battle/make.py)의 세 번째 인수로 네 가지 시트 프리셋 중 하나를 지정할 수 있습니다.

## 투영 비교

![같은 전투기를 네 가지 투영으로 표시한 Godot 예제와 각 격자의 축, 카메라 각도](../../../docs/images/ship_projections.png)

세 축의 투영 길이가 같아야 하면 **아이소메트릭**, 64×32처럼 가로가 세로의 두 배인 타일에는 **2:1 픽셀 아이소메트릭**을 고르세요. 두 카메라 모두 방위각은 45°입니다. 기수의 각도가 0°일 때 +X는 오른쪽 아래, +Z는 왼쪽 아래를 향합니다. 청록색 점은 +X, 금색 점은 +Z를 표시합니다.

```bash
python shipkit.py pixel ships out/game/fighter_02.glb --projection isometric --out out/iso
python shipkit.py pixel ships out/game/fighter_02.glb --projection dimetric --out out/tile
python pixelplanets/examples/projections/make.py out/game/fighter_02.glb out/ship-projections
```

세 번째 명령은 새 폴더나 빈 폴더에 [독립 실행 비교 예제](../../examples/projections/make.py)를 만듭니다. Godot 4에서 예제의 `project.godot`을 열고 **F5**를 누르세요. **← / →**로 회전하고 **S**로 소켓을 표시하며 **Home**으로 초기화합니다. 원본 GLB와 같은 폴더의 `fleet.json`을 사용해 모든 칸을 검증하려면 `python tests/check_ship_projections.py out/game/fighter_02.glb out/ship-projections`를 실행하세요.

검증 도구는 두 타일 시트의 색상·노멀·발광 이미지를 원본 GLB와 대조합니다. 카메라 방위각을 0°로 두고 함선을 45° 더 돌려 기준 이미지를 만듭니다. 32방향 시트에서는 네 칸 차이입니다.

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

나머지 세 줄은 독립된 [전투 예제](../../examples/battle/make.py)를 만듭니다. GLB나 함대 폴더를 지정하세요. 마지막 인수로 시트 프리셋을 고르거나 연속 회전에는 `stack`, 슬라이스와 32방향 사선을 **Tab**으로 비교할 때는 `compare`를 사용하세요.
