# Godot에서 함대 성능 측정하기

**한국어** · [English](benchmark.en.md)

[Shipkit](../../README.md) · [사용 안내](../README.md#작업별로-찾아보기) · [Studio 화면](../12_studio_screen_guide.md)

같은 함대와 카메라로 렌더러, 그림자, 배경을 바꾸며 비교하세요. [3D 항성계 설정](space.md)은 벤치마크와 시험 비행 양쪽에 적용돼요.

[벤치마크](#벤치마크) · [측정 예시](#측정-예시) · [전투 성능 측정](prototype.md#전투-성능-측정-예시)

## 벤치마크

[12단계 PC 100척 실측](../../plans/archive/12_generator_expansion.md#실제-기기-검증)에 Godot 4.7.2의 Forward+와 Compatibility 결과가 있어요. 기존 프로젝트는 최신 애드온을 복사하고 GLB를 다시 가져와야 선체 색상 수정이 적용돼요.

내 PC나 휴대폰에서 배 100척을 띄웠을 때 프레임이 얼마나 나오는지 재는 Godot 프로젝트를 명령 하나로 만들어요.

> 이전 `bench/`에 `.shipkit-project.json`이 없다면 생성 명령에 `--out out/bench-32`를 붙이고 Godot에서도 `--path out/bench-32`로 여세요. [출력 폴더 선택과 갱신](../08_godot_projects.md#출력-폴더-선택과-갱신)을 참고하세요.

```
python shipkit.py bench                                   # bench/ 에: 장면, 애드온, 불빛 예제, 우주 배경, game 판 30척(함종마다 3척)
python shipkit.py bench --pack out/game                   # 이미 뽑은 묶음을 복사 (이때는 bpy 없는 파이썬도 돼요)
python shipkit.py bench --renderer gl_compatibility       # 모든 기기에서 Compatibility 렌더러로
python shipkit.py bench --backdrop 폴더                    # 다른 우주 배경으로 (backdrop/bodies_test.py 결과 폴더)
python shipkit.py bench --body-seed eclipse-16             # 같은 하늘 아래 새 천체 4개
```

**PC에서:** Godot 4.6으로 `bench/project.godot`를 열어요(처음 열 때 배를 가져와요, 10초쯤). F5(실행)를 누르고, 배 수(50/100/200), 안티에일리어싱(MSAA 끔/2x/4x/8x), 불빛, 해 그림자, 먼 배 메시, 우주 배경(Space sky and planets)을 고른 뒤 Start를 눌러요. 45초쯤 뒤에 결과 표가 나오면 Copy results를 눌러 붙여 넣어 주세요. 결과는 `user://shipkit_bench.txt`에도 저장돼요(화면에 경로가 나와요). 에디터 없이 명령줄로도 돼요: 처음 한 번 `godot --headless --import --path bench`로 배를 가져온 뒤, `godot --path bench -- --auto`는 바로 재고 결과를 출력한 뒤 끝나요. `--count=200 --msaa=4 --lights=0 --shadows=0 --far=0 --sky=0 --seconds=8 --out=결과.txt`를 붙일 수 있어요.

**휴대폰에서(안드로이드):** Godot 에디터에서 한 번만 준비해요. 편집기 → 내보내기 템플릿 관리에서 템플릿을 내려받고, 편집기 설정 → 내보내기 → Android에 Android SDK와 JDK 경로를 넣어요. 그다음 프로젝트 → 내보내기에서 Android 프리셋을 더해 APK로 내보내 휴대폰에 설치하거나, 휴대폰의 USB 디버깅을 켜고 연결해 에디터 오른쪽 위의 원클릭 실행(안드로이드 아이콘)을 눌러요. 텍스처의 모바일 압축(ETC2/ASTC)은 프로젝트에 미리 켜 뒀어요. 아이폰은 Mac과 Xcode가 있어야 해요(Xcode 프로젝트로 내보내기). 자세한 건 Godot 문서 "Exporting for Android"를 보세요.

**렌더러:** 따로 정하지 않으면 PC는 Forward+, 휴대폰은 Mobile 렌더러예요(Godot 기본값). 게임을 Compatibility(GLES3, 오래된 휴대폰과 웹까지 돌아요)로 만들 거면 그것으로 재야 해요: `--renderer gl_compatibility`로 만들거나, PC에서는 `godot --path bench --rendering-method gl_compatibility`로 실행해요. 결과 첫머리에 렌더러가 적혀요.

**재는 것:** 배는 `ships/game`의 모든 종류를 번갈아 놓고(100척이면 종류마다 4~5척), 씨앗을 고정한 격자에 흩어 둬요. 매번 같은 함대예요. 카메라는 네 구간을 돌며 구간마다 1.5초 몸풀기 뒤 8초를 재요. 재기 전에 네 구간을 한 번씩 훑어서 처음 쓰는 셰이더를 미리 컴파일해요.

| 구간 | 카메라 | 보이는 것 |
|---|---|---|
| far | 함대 가장자리에서 1,200 m | 모든 배가 먼 배 메시 |
| mid | 가장자리에서 300 m | 20 m 넘는 배는 LOD, 작은 배는 먼 배 메시 |
| near | 가장자리에서 100 m | 앞쪽 배는 가장 고운 단계 |
| inside | 함대 층 사이를 날며 | 배가 20~130 m 거리, 불빛과 그림자가 가까이 |

결과 표의 열: `fps`(평균), `ms_avg`·`ms_med`(프레임 시간 평균과 가운데 값), `ms_p95`·`ms_p99`(프레임의 95%·99%가 이보다 빨라요. 크면 끊김), `ms_worst`, `gpu_ms`(GPU가 한 프레임에 쓴 시간, 드라이버가 알려 줄 때만. 아니면 `-`), `cpu_ms`(렌더링에 쓴 CPU 시간), `draws`(그리기 호출), `tris`(삼각형), `objects`(그린 물체), 모두 프레임당이에요. 60 fps는 16.7 ms, 30 fps는 33.3 ms예요. 첫머리에는 기기, GPU, 렌더러, 화면 크기, 수직 동기화, 불러오기 시간, 비디오 메모리가 적혀요.

- 휴대폰은 수직 동기화를 끄지 못할 때가 많아요. 그러면 fps가 화면 주사율(60/90/120)에서 멈추니 `gpu_ms`와 `ms_p95`를 보세요.
- 휴대폰은 뜨거워지면 느려져요. 두세 번 돌려서 비교해 보세요.
- 같은 폴더에 다시 `bench`를 돌리면 키트 파일(장면, 스크립트, `project.godot`, 애드온, 배)만 바꾸고 나머지(내보내기 설정, `.godot`)는 그대로 둬요. 같은 배는 다시 가져오지 않아요.
- `bench`와 `proto`의 `--out`에는 생성본을 둘 폴더를 지정하세요. 예를 들어 `--out out/flight`를 쓸 수 있어요. `godot/benchmark`나 `godot/prototype` 같은 원본 폴더를 지정하면 파일을 쓰기 전에 중단하고 다른 경로를 안내해요.

- 처음 실행은 셰이더를 컴파일하느라 느릴 수 있어요. 재기 전 훑기가 대부분을 막지만, 숫자가 이상하면 한 번 더 돌려 보세요.

**안티에일리어싱:** 기본은 꺼져 있어요. 메뉴의 Anti-aliasing (MSAA)이나 `--msaa=4`로 켜고 끈 두 결과를 비교하면 그 기기에서 MSAA의 비용이 보여요. 결과 첫머리의 screen 줄 끝에 `MSAA off`/`4x`가 적혀요. 이 컨테이너(Compatibility, 1280×720, 100척)에서 MSAA 4x는 비디오 메모리를 28 MB 더 썼어요(70 → 98 MB). 프레임 비용은 소프트웨어 렌더링이라 여기서는 잴 수 없어요.

**우주 배경:** 소유자가 고른 배경이 기본으로 켜져 있어요. 매끈한 하늘(우주 색 성운)과 차분한 색의 픽셀 별, 행성, 위성이에요(시드 `shipkit-1`, `backdrop/`로 만든 것). 게임처럼 배경을 그린 채로 재는 거예요. 배경의 비용을 보려면 같은 기기에서 한 번은 켜고 한 번은 끄고(메뉴의 Space sky and planets 또는 `--sky=0`) 돌려 두 결과를 비교해 주세요. 결과 첫머리의 fleet 줄 끝에 `space backdrop on`/`off`가 적혀요.

- 하늘: 1024px 6면을 하늘 셰이더로 그리고, 주변광도 하늘에서 받아요. 면 텍스처는 게임처럼 VRAM 압축해요(PC는 BPTC, 휴대폰은 ASTC, 면마다 1 MB). 더 작은 S3TC/ETC2(면마다 0.5 MB)는 어두운 성운을 더 어둡게 하고 별을 초록빛으로 바꿔서 쓰지 않았어요.
- 기본 항성계에는 항성(150 km), 가스 행성(55 km), 지구형 행성(12 km)과 위성이 있어요. 옆으로 비행하면 가까운 지구형 행성이 먼 가스 행성보다 화면에서 더 많이 움직여요. 지표에 다가가면 구름 아래의 그림자와 지평선의 노을이 보여요. [비행 화면 비교](../../plans/archive/30_planet_depth.md#비행-화면-비교)에서 확인할 수 있어요.
- 결과 첫 줄은 `shipkit benchmark 12`예요. 기본 배치에서 배경을 끄더라도 함선에 비치는 빛의 방향은 같아요. 결과의 `system` 줄에 항성계 씨앗과 행성·위성 수가 표시돼요. [같은 100척으로 측정한 전후 결과](../../plans/archive/16_celestial_detail.md#pc-측정)를 참고하세요.
- 다른 배경으로 재려면 `--backdrop 폴더`(`backdrop/bodies_test.py` 결과)를 붙여요. `godot/benchmark/backdrop/`에서 기본 배경과 해당 항성계에 필요한 지형만 복사해요. 필수 파일이 빠지면 복사 전에 멈춰요.

## 측정 예시

당시 측정 환경(GPU 없음, llvmpipe·lavapipe 소프트웨어 렌더링, 1280×720, game 판 24종 100척, 모두 켬)에서 세 렌더러 모두 끝까지 돌았어요. 여기서 잰 프레임 수치는 의미가 없고, 그리기 호출과 삼각형(그림자 포함, 프레임당)만 참고하세요. 우주 배경을 켜면(50척, Compatibility) 그리기 호출이 far·mid·near에서 3개 늘고(155/318/500, 끄면 152/315/497) 비디오 메모리가 24 MB 늘어요(67 → 91 MB). 당시 측정 환경는 BPTC를 소프트웨어로 풀어서 배경을 켜면 프레임이 몇 배 느려지는데, 실제 GPU는 이 형식을 하드웨어로 풀어요. 기기에서 재 봐야 알아요.

| 구간 | Compatibility | Mobile | Forward+ |
|---|---|---|---|
| far (가운데까지 1,409 m) | 302 / 8.1만 | 202 / 8.1만 | 189 / 8.1만 |
| mid (509 m) | 582 / 9.9만 | 354 / 10.0만 | 332 / 10.0만 |
| near (309 m) | 894 / 16.6만 | 498 / 16.6만 | 491 / 16.6만 |
| inside | 542 / 19.9만 | 209 / 20.0만 | 481 / 20.1만 |

Compatibility의 302개는 먼 배 메시 200개(배마다 재질 2개)와 불빛 100개(배마다 하나)예요. 먼 배 메시를 끄면(불빛과 그림자도 끔) far 구간이 1,003개로 늘어요. 200척이면 Compatibility에서 602~1,406개, 삼각형 16만~27만 개예요. 이 컨테이너의 Mobile 렌더러는 처음 몇 번 배를 불러오다 몇 분씩 멈췄다가 그 뒤로는 잘 돌았어요(소프트웨어 Vulkan, 실제 기기에서는 다를 수 있어요).
