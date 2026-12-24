# 글 → PixelPlanets 사양

**한국어** · [English](text-to-spec.en.md)

PixelPlanets(Godot 4) 행성 12종을 사양 JSON 하나로 그린다. 다음은 글을 사양으로 옮기는 방법이다.
저장소 루트의 shipkit.py pixel 명령과 shipkit/pixels/planet_catalog.json을 사용한다.

## 순서

1. **종류 고르기.** `python3 shipkit.py pixel catalog`로 12종을 본다. 글에 맞는 종류를 하나 고른다.
   - 바다와 대륙, 강 → `Terran Wet` / 바다에 섬 → `Islands` / 사막·메마름 → `Terran Dry`
   - 얼음·눈 → `Ice World` / 용암·화산 → `Lava World` / 대기 없는 달, 크레이터 → `No atmosphere`
   - 가스 행성, 띠 → `Gas giant 1` / 고리 있는 가스 행성 → `Gas giant 2`
   - 소행성 → `Asteroid` / 블랙홀 → `Black Hole` / 은하 → `Galaxy` / 별·태양 → `Star`
   - 맞는 종류가 없는 부분(예: 극지방 만년설, 도시 불빛)은 버리지 말고 보고에 "못 넣은 것"으로 적는다.
2. **칸 확인.** `python3 shipkit.py pixel catalog "<종류>"`로 색 칸 수, 칸마다의 뜻, 조절값을 본다.
3. **색 정하기.** 칸마다 **밝은 색에서 어두운 색 순서**로 넣는다(앞쪽이 빛 받는 면, 뒤쪽이 그늘).
   - 기준 색 하나에서 여러 단계를 뽑을 때는 `python3 shipkit.py pixel ramp "#c8553d" 4`를 쓴다.
   - 그늘 쪽은 남색·보라 쪽으로 기울면 픽셀아트답게 보인다. 원본 기본 색(`default colours`)도 참고가 된다.
   - 글에 색이 없으면 그 종류의 기본 색을 쓰거나 비워 둔다(`colors`를 빼면 기본 색).
4. **조절값.** 글의 "구름 많음", "섬이 작음", "고리가 넓음" 같은 말은 catalog의 조절값으로 옮긴다. 값은 시험한 범위 안에서 고른다. 방향이 헷갈리는 값이 많으니 뜻 설명을 꼭 읽는다(예: `cloud_cover`는 클수록 구름이 **적다**).
5. **나머지.**
   - `seed`: 0..999. 모양만 바꾼다. 글이 같으면 같은 seed를 쓰고 싶을 때는 글의 해시를 1000으로 나눈 나머지.
   - `pixels`: 기본 100, 16..2048. "작은 아이콘"이면 50, "큰 그림"이면 200. 게임에서 다가가며 확대해 볼 행성이면 `[50, 100, 200]`처럼 목록으로 쓴다. 크기마다 `OUT_50.png`, `OUT_100.png`처럼 따로 나오고(노멀맵도 크기마다), 같은 행성이 큰 쪽일수록 더 잘게 그려진다. 카메라가 다가가면 더 큰 시트로 바꿔 끼운다.
   - `light`: [x, y], 0..1, (0,0)이 왼쪽 위. "왼쪽 위에서 빛" = [0.3, 0.3], "반쯤 그늘" = [0.0, 0.5]. 별(`Star`)은 빛 방향이 없다.
   - `rotation`: 라디안. 보통 0.
   - `export`: `{"frames": 프레임 수, "columns": 한 줄 칸 수, "margin": 0, "fps": 10}`. fps는 게임에서 재생할 빠르기(기본 10)로, 칸 정보와 Godot 장면에 들어간다. 회전 한 바퀴가 frames장으로 나뉘어 처음과 끝이 이어진다. 미리보기만이면 frames 1.
   - `layers`: `{"Cloud": false}`처럼 층을 숨길 수 있다(예: 구름 없는 행성, 고리 없는 가스 행성).
   - `normal_map`: 게임에서 조명을 움직여 쓰려면 `true`. 그림과 같은 크기의 `OUT_normal.png`가 함께 나온다. 이때 빛은 앞에서 고르게 칠해지고(`"lighting": "flat"`), 그늘은 게임 조명이 만든다. Galaxy, Star, Black Hole에는 쓸 수 없다.
6. **검사.** `python3 shipkit.py pixel validate spec.json`. error가 있으면 고친다. warning은 읽고 판단한다.
7. **그리기.** `python3 shipkit.py pixel render spec.json out.png`. 칸 정보 `out.json`(칸 크기, 프레임, 줄 칸 수, fps, 크기별 파일)도 함께 나온다. 게임에 바로 넣을 거면 `python3 shipkit.py pixel bundle spec.json 폴더 [이름]`을 쓴다. 그림, 노멀맵, 칸 정보와 함께 `이름.tscn`과 `planet_sprite.gd`가 그 폴더에 나와서, 폴더째 Godot 4 프로젝트에 넣고 장면을 끌어다 놓으면 돈다. Godot 4가 `godot`로 깔려 있지 않으면 `GODOT=<바이너리 경로>`를 앞에 붙인다. 화면이 없는 서버에서는 xvfb-run으로 알아서 돈다.
8. **눈으로 확인.** 그림을 직접 열어 글과 맞는지 본다. 안 맞으면 색이나 조절값을 하나씩 바꿔 다시 그린다. 두세 번 안에 끝낸다.
9. **보고.** 그림, 사양 JSON, 글에서 못 넣은 것을 함께 낸다.

## 태양계 (별에 행성 붙이기)

한 번에 다 만들지 않고, 별을 먼저 만든 뒤 행성을 하나씩 붙인다.

1. **별로 시작.** 별(Star, 또는 Black Hole) 사양을 위 순서대로 만들고 `python3 shipkit.py pixel system new 폴더 별.json 이름`. 폴더에 별 묶음, `system.json`, `system.tscn`이 생긴다.
2. **행성 붙이기.** 행성 사양을 만든 뒤 사용자에게 어느 태양계에 붙일지 묻거나 글에서 읽는다("붉은 별 태양계에 붙여 줘"). 붙이지 않으면 지금처럼 `bundle`로 따로 뽑는다. 붙일 때는 `python3 shipkit.py pixel system add 폴더 행성.json 이름 --orbit 거리`.
   - `--orbit`: 중심에서의 거리(게임 픽셀). 안쪽부터 별 크기의 1.5배쯤에서 시작해 행성 지름의 2~3배씩 띄운다. 겹치면 warning이 나온다.
   - `--period`: 한 바퀴 초. 빼면 거리에 맞춰 바깥일수록 느리게 정한다.
   - `--around 이름`: 별 대신 이미 붙인 행성을 고르면 그 행성의 위성이 된다. 위성 거리는 행성 반지름 + 위성 지름 정도부터.
   - `--phase 각도`, `--diameter 크기`도 쓸 수 있다.
   - normal_map은 따로 안 써도 켜진다(별빛 방향으로 밝아지게).
3. **바꾸기와 빼기.** 같은 이름으로 다시 `add`하면 그 천체만 다시 그린다(궤도 값을 안 주면 전에 쓴 값 유지). `system remove 폴더 이름`으로 뺀다(위성이 있으면 위성부터). `system show 폴더`로 구성을 본다.
4. **게임에서.** 폴더째 Godot 4 프로젝트에 넣고 `system.tscn`을 장면에 놓는다. 별빛은 이 태양계 천체에만 닿고(light mask 2), 밤 쪽 어둡기는 행성마다 `planet_lit.gdshader`의 ambient로 정해서 게임의 다른 그림은 바뀌지 않는다. 궤도는 `orbit.gd`의 radius, period, squash(1보다 작으면 비스듬히 본 타원), show_path로 바꾼다.

## 전투 화면 뒤의 큰 행성 (backdrop)

우주선이 싸우는 화면 뒤에 화면을 가득 채우는 행성을 깔 때 쓴다. 시트로 굽지 않고 게임 안에서 셰이더로 바로 그린다.

- `python3 shipkit.py pixel backdrop spec.json 폴더 [이름] [--turn 초]`. 폴더에 `이름.tscn`과 `planet_live.gd`가 나온다. `--turn`은 한 바퀴 도는 초(기본 120, 0이면 멈춤).
- 사양의 `pixels`는 숫자 하나, 16..4096이고 **화면에 보일 크기**로 정한다. 노드 크기(scale)는 1로 둔다. 그래야 행성의 한 픽셀이 우주선 한 픽셀과 같아서 그림이 어긋나 보이지 않는다. `export`와 `normal_map`은 쓰지 않는다. 빛 방향은 `light`로 정하고, 게임의 해 방향과 맞춘다.
- 출력 폴더 안에 필요한 `Planets/`가 포함된다. 폴더째 옮겨 사용한다.
- 회전 시작점은 시트의 첫 칸에 해당한다. 크기가 아주 크면 무늬가 매끈해져 픽셀 느낌이 줄어든다. 더 거친 느낌을 원하면 `pixels`를 줄이고 노드를 키운다(대신 행성 픽셀이 우주선보다 굵어진다).
- 시트(`render`, `bundle`)는 2048까지 되지만, 칸 크기 × 줄 칸 수가 16384를 넘으면 error, 8192를 넘으면 warning이 나온다(웹·휴대폰 한도).

우주선 그림은 [함선 변환](tools/ships/README.md) 명령 `python3 shipkit.py pixel ships`로 만든다.

## 사양 예시

```json
{
  "type": "Islands",
  "seed": 412,
  "pixels": 100,
  "light": [0.35, 0.35],
  "dither": true,
  "colors": ["#e08fd0", "#a35bb8", "#4a2a6b",
             "#f5d76e", "#d99b48", "#9c5a3c", "#5e3433",
             "#ffffff", "#e6d9f2", "#a78bc9", "#6b4f8f"],
  "extra": {"Land": {"land_cutoff": 0.55}, "Cloud": {"cloud_cover": 0.6}},
  "export": {"frames": 16, "columns": 8, "margin": 0}
}
```

## 알아둘 점

- 모양은 seed 1,000가지뿐이다. 더 다양한 모양이 필요하면 `size` 같은 조절값을 함께 바꾼다.
- `Gas giant 2`는 그림이 행성 크기의 3배, `Star`와 `Black Hole`은 2배다(고리와 빛 때문).
- 노멀맵은 Godot(OpenGL) 방식이라 초록이 위쪽이다. Godot 2D에서는 Sprite2D의 텍스처를 CanvasTexture로 바꿔 diffuse에 그림, normal에 노멀맵을 넣고, PointLight2D(height 값을 줌)와 어둡게 한 CanvasModulate를 둔다. `tools/tests/lit_test.gd`가 예시다. bundle로 만든 장면은 이 연결을 알아서 한다.
- bundle 장면(`planet_sprite.gd`)의 값: `fps`, `speed_scale`(0이면 멈춤, 음수면 반대로 돎), `diameter`(게임 안 행성 지름, 기본은 가장 작은 크기), `auto_size`(카메라가 다가가면 더 큰 시트로 바꿔 끼움).
- 노멀맵은 행성 공 모양 기준이다. 고리는 평평하게 두고, 소행성은 테두리에서 안쪽으로 부드럽게 솟은 모양으로 만든다. Terran Dry는 flat이어도 앞쪽이 조금 밝게 남는다.
- catalog의 `advanced`에 있는 다른 값도 쓸 수 있지만 시험하지 않은 값이라 그림으로 꼭 확인한다.
