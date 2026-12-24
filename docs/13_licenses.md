# 13 게임 배포와 라이선스

**한국어** · [English](13_licenses.en.md)

[Shipkit](../README.md) · [문서 목차](README.md) · [Studio 화면 안내](12_studio_screen_guide.md)

**Shipkit으로 생성한 함선은 출처를 표시하고 상업 게임에 넣을 수 있어요.** Studio 상단의 **라이선스** 또는 `F1`에서 기본 문구를 복사하세요. 실제 배포에는 내보낸 묶음의 `CREDITS.txt`를 기준으로 삼으세요.

## 무엇을 배포하나요?

[디자인 참고 이미지 6장](../design_system/references/README.md)은 Shipkit 제작자 silbaram이 AI로 생성했습니다. 아래 표에서 생성 함선은 Shipkit의 절차적 생성기로 만든 모델과 그 변환 결과를 뜻합니다.

| 대상 | 적용 조건과 할 일 |
|---|---|
| Shipkit 코드, Studio, 자체 제작한 Godot 예제 코드 | [MIT](../LICENSE). 복제본이나 주요 부분을 배포할 때 저작권 표시와 허가문을 유지하세요. |
| SpaceshipGenerator를 기반으로 생성한 함선과 그 함선을 변환한 시트·슬라이스 | [원본 고지](../licenses/SpaceshipGenerator-LICENSE.txt)의 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/deed.ko)을 따릅니다. 원작자, 작품명, 출처, 라이선스 링크를 표시하고 각색 내용을 적으세요. |
| 직접 가져온 GLB, 외부 텍스처·배경 | 원본의 권리와 사용 조건을 확인해 직접 추가하세요. 파일을 변환해도 원본 권리는 유지돼요. |
| 행성·항성계와 배경 | 함께 배포하는 코드·이미지의 고지를 유지하세요. 아래 구성 요소 표와 [배경별 출처](../backdrop/LICENSES.ko.md)를 참고하세요. |

함선의 CC BY 조건만으로 게임 소스 공개를 요구하지는 않아요. [CC BY 3.0 원문](https://creativecommons.org/licenses/by/3.0/legalcode.en)은 조건을 지키는 상업적 공유와 각색을 허용해요. 원작자는 모델의 직접 판매에 우려를 밝혔습니다. 모델 자체를 상품으로 판매할 계획이라면 [원작자의 안내](https://github.com/a1studmuffin/SpaceshipGenerator/blob/master/LICENSE)와 판매처의 약관을 함께 확인하세요.

## 배포 직전 점검

1. **고지를 찾으세요.** `build`는 `game/`과 `hi/`의 해당 프로필 폴더, `proto`와 `bench`는 프로젝트 루트에 저장해요. 2D 변환·행성·항성계와 Studio 게임용 묶음은 결과 폴더, 기존 게임에 연결한 2D 장면은 `res://shipkit/<장면 ID>/`에 저장해요. `pixel stack`은 작업용 캐시이므로 배포할 때 `pixel stack-pack`을 사용하세요.
2. **원본을 대조하세요.** 2D 함선 묶음의 `ships.json`에서 `ship_origin`을 확인하세요. `shipkit`은 GLB에 생성기 표시가 있고 `unmarked`는 표시가 없다는 뜻입니다. 편집 중 표시가 지워지거나 오래된 파일에 정보가 없을 수 있어요. 원본이 Shipkit 함선이면 표시가 없어도 함선 출처를 유지하세요. 여러 원본이 섞인 묶음에서는 각각의 파일명을 출처에 연결하세요.
3. **내용을 확인하세요.** 아래 예시처럼 실제로 바꾼 내용과 외부 자료의 고지를 추가하세요. 기존 크레딧과 내용이 다른 경우 일반 에셋 내보내기는 `Shipkit-CREDITS.txt` 등 별도 이름을 사용해요. 관리되는 Godot 프로젝트는 사용자 파일과 충돌하면 [갱신을 중단](08_godot_projects.md#출력-폴더-선택과-갱신)해요.

   `Shipkit-CREDITS.txt`도 이미 사용 중이면 `Shipkit-2-CREDITS.txt`처럼 번호가 붙어요. `PixelPlanets-LICENSE.txt`와 `ply2d-LICENSE.txt`는 파일명이 고정돼 있어요. 기존 고지 내용이 다르면 해당 에셋의 내보내기를 중단하므로 다른 폴더를 선택하세요.

4. **최종 배포본을 열어 보세요.** 게임의 크레딧 화면이나 함께 제공하는 문서에 고지를 넣고 `PixelPlanets-LICENSE.txt`, `ply2d-LICENSE.txt` 등 제공된 원문도 유지하세요. Godot은 일반 텍스트를 자동으로 내보내지 않을 수 있어요. 배포 폴더에 직접 넣거나 내보내기 필터에 `*.txt`를 추가하세요. [Godot 배포 안내](https://docs.godotengine.org/en/stable/about/complying_with_licenses.html)에 따라 사용한 엔진 버전의 고지와 서드파티 목록도 확인하세요.

### 함선 출처 예시

> 함선은 Michael Davies의 [SpaceshipGenerator](https://github.com/a1studmuffin/SpaceshipGenerator)를 기반으로 [Shipkit](https://github.com/silbaram/shipkit)에서 생성했습니다. [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) 적용. 선체 도색을 바꾸고 2D 방향 시트로 변환했습니다.

## 외부 구성 요소

| 구성 요소 | 출처와 고지 |
|---|---|
| SpaceshipGenerator · Michael Davies | [코드 MIT와 생성물 CC BY 3.0 원본](../licenses/SpaceshipGenerator-LICENSE.txt) |
| PixelPlanets · Deep-Fold | [MIT](../pixelplanets/LICENSE) |
| GIF 내보내기와 LZW · Igor Santarek | [GIF MIT](../pixelplanets/addons/gdgifexporter/LICENSE) · [LZW MIT](../pixelplanets/addons/gdgifexporter/gif-lzw/LICENSE) |
| ply2d · Daniel White | [MIT](../pixelplanets/tools/ships/ply2d-LICENSE.txt) |
| space-3d · Rye Terrell, webgl-noise · Stefan Gustavson과 Ashima Arts | [Unlicense와 배경 출처](../backdrop/LICENSES.ko.md) · [노이즈 MIT](../licenses/webgl-noise-LICENSE.txt) |
| Silkscreen Expanded · Jason Kottke | [글꼴 제작자의 OFL 안내](https://kottke.org/plus/type/silkscreen/) · [SIL OFL 1.1](../pixelplanets/Silkscreen-OFL.txt). 글꼴을 재배포할 때 고지와 원문을 동봉하세요. |

저장소의 `slkscre.ttf`는 1999년 Expanded 1.0입니다. [이전 4종 배포본](https://www.dafont.com/silkscreen.font)의 파일과 SHA-256 값이 같습니다. 당시 `readme.txt`는 개인·기업 사용과 웹사이트를 통한 원본 재배포를 허용하고, 수정본의 재배포를 삼가 달라고 요청합니다. 제작자의 현재 안내는 Silkscreen 글꼴군에 OFL을 명시합니다. Shipkit은 해당 파일을 수정 없이 제공하고 두 안내를 함께 기록합니다.

## 도구 자체를 배포할 때

이 저장소는 Blender와 [`bpy`](https://pypi.org/project/bpy/) 바이너리를 포함하지 않습니다. `bpy`는 GPL-3.0으로 배포됩니다. Shipkit의 MIT 표시는 Blender에 적용되지 않아요. Blender 또는 `bpy`를 묶어 배포하거나 결합 프로그램을 제공하기 전에는 [GPL 3.0](https://opensource.org/license/gpl-3.0)의 적용 범위, 라이선스 제공, 대응 소스 제공 조건을 확인하세요. Godot, Node.js 등 실행 환경을 직접 동봉하는 경우에도 해당 버전의 고지를 별도로 점검하세요.

자동 크레딧은 출처 확인을 돕는 자료입니다. 외부 입력의 이용 권한과 배포 방식에 따른 법적 판단까지 보장하지는 않습니다.
