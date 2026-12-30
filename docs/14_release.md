# Shipkit 0.2.0 릴리스 안내

**한국어** · [English](14_release.en.md)

[Shipkit](../README.md) · [설치 안내](guide/README.md#준비) · [Studio 화면](12_studio_screen_guide.md) · [크레딧](13_licenses.md)

Shipkit 0.2.0은 **Windows용 설치 스크립트를 포함한 소스 ZIP**입니다. 함종 10가지와 세력 3개를 조합해 함선을 만들고, 같은 모델을 2D 시트나 슬라이스로 변환할 수 있어요. 천체 12종과 항성계도 Studio에서 만들고 Godot 게임에 적용할 수 있습니다.

## 0.2.0에서 달라진 점

설치 전에 [웹 체험판](https://silbaram.github.io/shipkit/)을 열고 **Fleet tour**를 누르세요. ZIP을 풀었다면 `preview/index.html`을 열어 오프라인에서도 체험할 수 있습니다.

- [체험판](15_browser_preview.md)에서 10개 함종의 함선 12척을 회전·확대하고 네 투영의 방향별 시트를 확인할 수 있습니다.
- [Studio](12_studio_screen_guide.md)가 첫 실행 시 영어로 열립니다. 시작 화면과 상단에서 한국어로 전환하면 다음 실행에도 유지됩니다.
- [2D 함선 변환](../pixelplanets/tools/ships/README.md)에 아이소메트릭과 2:1 픽셀 아이소메트릭을 추가했습니다. 이전 상면·사선 시트도 열 수 있습니다. 기존 스크립트나 셰이더의 내용이 다르면 변환을 중단합니다.
- CLI에 근접 촬영용 실험 기능 `--profile ultra`를 추가했습니다. 4K 텍스처와 정교한 노즐, 포탑, 조종석을 사용합니다.

## 0.1.1에서 달라진 점

- 문서에 사용하는 이미지와 비행 애니메이션을 `docs/images/`에 모으고 개발 계획과 내부 검수 자료를 배포본에서 제외했습니다.
- 생성기와 파일 형식은 0.1.0과 같습니다. 이전에 만든 함선과 항성계는 그대로 사용할 수 있습니다.

## 받은 파일 확인

| 파일 | 내용 |
|---|---|
| `shipkit-0.2.0.zip` | Studio·CLI 소스, 레시피와 텍스처, Godot 예제와 애드온, PixelPlanets, 오프라인 체험판, 한영 문서, 테스트와 라이선스 |
| `shipkit-0.2.0.zip.sha256` | 위 ZIP의 SHA-256 값과 파일명 |

두 파일을 같은 폴더에 두고 PowerShell에서 아래 명령을 실행하세요. 결과가 `True`이면 ZIP이 확인 파일과 일치합니다. `False`이면 두 파일의 버전과 다운로드 상태를 확인하세요. GitHub가 자동 생성하는 소스 압축 파일은 이 확인 파일과 짝이 맞지 않습니다.

```powershell
$zip = 'shipkit-0.2.0.zip'
$expected = ((Get-Content -Raw -LiteralPath "$zip.sha256") -split '\s+')[0]
(Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash -eq $expected
```

## 처음 설치하기

1. Tcl/Tk가 포함된 **64비트 Python 3.13**을 준비하세요. ZIP 전체를 쓰기 가능한 새 폴더에 풀고 `setup.cmd`가 있는 폴더를 여세요. Git은 필요 없습니다.
2. `setup.cmd`를 실행하세요. 인터넷으로 패키지를 받아 이 폴더의 `bpyenv`에 설치합니다. 기존 GLB와 천체만 사용할 때는 PowerShell에서 `.\setup.cmd --2d`로 시작하세요. 나중에 전체 설치로 전환할 수 있어요.
3. `studio.cmd`를 열고 **한국어**로 전환한 다음 **3D 모델 열기 → 한 척 만들기**를 누르세요. 영어에서는 **Open 3D → Build ship**을 선택하세요. 2D 전용 설치라면 Godot을 준비하고 **천체 열기**를 선택하세요. `F2`로 작업별 도구 상태를 확인할 수 있습니다.

| 작업 | 추가로 준비할 것 |
|---|---|
| 새 3D 함선 만들기 | 전체 설치가 Blender Python 모듈 `bpy` 5.3.1을 설치합니다. |
| GLB를 방향별 시트로 변환, 천체 렌더링, 게임 실행 | Godot 4 실행 파일을 따로 준비하세요. 4.7.2에서 검증했습니다. |
| 새 슬라이스 만들기 | Node.js 20 이상과 ply2d 0.1.1을 설치하세요. 완성된 장면을 실행할 때는 Godot만 필요합니다. |

[Godot 경로와 ply2d 설치](10_dev_guide.md#환경) · [설치 상태 진단](guide/README.md#실행-환경-진단) · [첫 게임에 적용](12_studio_screen_guide.md#게임에-적용)

## 알려진 제약과 업데이트

- Studio는 Windows PC에서 검증했습니다. 웹 체험판의 3D 보기에는 WebGL 2가 필요합니다. 모바일은 터치 에뮬레이션으로 검증했습니다.
- 새 천체의 지형에는 확장 씨앗을 사용합니다. 기존 설정은 이전 모습으로 열립니다. [씨앗 호환성](../pixelplanets/README.md)을 확인하세요.
- 새 폴더에 업데이트를 설치하고 이전 `out/`을 보관하세요. Studio에서 만든 함선을 옮길 때는 `build.log`가 있는 `seed-번호/` 폴더 전체가 필요합니다. 2D 장면은 JSON과 함께 원본 에셋 폴더도 보관하세요.
- 새 설치에서 `Ctrl+O`로 [최근 작업](12_studio_screen_guide.md#최근-작업)을 여세요. 목록이 비어 있으면 **다른 결과 파일 열기**로 Studio 함선의 `game/fleet.json`이나 `hi/fleet.json`, 또는 저장한 장면 JSON을 선택하세요. 목록에 이미 있는 결과를 옮겼다면 해당 행을 선택하고 **이동한 결과 찾기**를 누르세요.
- 이전 버전의 `proto`·`bench`나 직접 편집한 프로젝트는 갱신이 중단될 수 있어요. 기존 폴더를 보존하고 [새 출력 폴더를 지정](08_godot_projects.md#출력-폴더-선택과-갱신)하세요.

## 크레딧과 배포

Shipkit 코드에는 [MIT 고지](../LICENSE)가, Shipkit 생성 함선과 이를 변환한 시트·슬라이스에는 Michael Davies의 [SpaceshipGenerator 원본 고지](../licenses/SpaceshipGenerator-LICENSE.txt)에 따른 CC BY 3.0이 적용됩니다. 게임에는 내보낸 `CREDITS.txt`와 동봉된 라이선스 파일을 유지하고 외부 GLB와 텍스처의 출처를 추가하세요.

[함선 출처 예시](13_licenses.md#함선-출처-예시) · [PixelPlanets, ply2d, 글꼴과 기타 구성 요소](13_licenses.md#외부-구성-요소) · [도구 재배포](13_licenses.md#도구-자체를-배포할-때)
