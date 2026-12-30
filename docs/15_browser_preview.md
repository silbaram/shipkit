# 브라우저에서 Shipkit 체험하기

**한국어** · [English](15_browser_preview.en.md)

[웹 체험판 열기](https://silbaram.github.io/shipkit/) · [데스크톱 버전 받기](https://github.com/silbaram/shipkit/releases/latest) · [Studio 화면 안내](12_studio_screen_guide.md)

링크를 누르면 설치 없이 바로 시작합니다. 오프라인에서 사용하려면 GitHub에서 [HTML 파일](../preview/index.html)을 열고 **Download raw file**을 선택한 뒤 저장한 파일을 브라우저로 여세요. 소스 폴더가 있으면 `preview/index.html`을 바로 열면 됩니다. 모델과 텍스처, 방향별 시트, 표시 프로그램이 모두 들어 있습니다. 오프라인에서도 회원가입이나 Python, Godot 설치 없이 실행할 수 있어요.

## 샘플 조작하기

소버린 전함 BB-38을 시작으로 세 세력, 10개 함종의 함선 12척을 둘러보세요. 아래 함대에서 배를 고르거나 화살표로 한 척씩 넘길 수 있습니다. 3D 모델과 2D 시트는 같은 Shipkit 게임용 GLB에서 만들었습니다. 배마다 화면에 맞춰 확대하므로 실제 크기는 **전장**으로 비교하세요. **삼각형 수**에는 선체와 움직이는 포탑, 포신이 포함됩니다.

| 조작 | 동작 |
|---|---|
| **3D 모델** | 마우스나 손가락으로 드래그해 회전합니다. 휠을 돌리거나 두 손가락을 벌리고 오므리거나 **−**, **+**를 눌러 확대·축소합니다. 둥근 화살표로 시점을 초기화합니다. |
| **자동 회전** | 자동 회전을 켜고 끕니다. 드래그하면 직접 회전할 수 있어요. |
| **함대 감상** | 3D에서 6초마다 다음 함선으로 넘어갑니다. 드래그하거나 배를 선택하면 멈춥니다. |
| **크게 보기** | 모서리 모양 버튼을 눌러 함선만 크게 봅니다. 같은 버튼이나 Esc로 돌아오세요. |
| **울트라 갤러리** | 울트라 품질로 렌더링한 전함과 세부 장면 9장을 화살표로 넘겨 보세요. |
| **2D 시트** | 상면, 사선, 아이소메트릭, 2:1 픽셀 아이소메트릭을 선택하세요. 좌우로 드래그하거나 슬라이더와 화살표로 방향을 바꿉니다. |
| **전체 시트** | 모든 방향을 한눈에 봅니다. 한 칸을 선택하면 확대됩니다. 상면은 16방향이고 나머지는 각각 32방향입니다. |
| 키보드 | 모델에 초점을 두고 방향키를 누르세요. 시트에서는 좌우 방향키를 사용합니다. |
| **한국어** | 한국어로 전환합니다. **English**를 누르면 영어로 돌아옵니다. |

3D 보기에는 WebGL 2가 필요합니다. 지원하지 않는 환경에서도 2D 시트를 볼 수 있어요. 3D를 보다가 그래픽 연결이 끊기면 2D로 전환하고 복구 시 3D로 돌아옵니다. 모델 로딩에 실패하면 **3D 모델**을 눌러 다시 시도하세요.

체험판에서는 정해진 샘플을 살펴볼 수 있습니다. 시드를 바꾸거나 함선을 생성하고 게임용 파일로 내보내려면 [Studio](guide/README.md)를 사용하세요.

페이지의 **출처 및 라이선스**에서 고지 전문을 볼 수 있습니다. 함선은 Michael Davies의 SpaceshipGenerator를 기반으로 한 Shipkit으로 생성했습니다. [에셋 크레딧](13_licenses.md)도 참고하세요. 3D 표시에는 Three.js를 사용합니다.

## 개발용 체험판 다시 만들기

샘플을 갱신하는 개발자용 절차입니다. [개발 환경](10_dev_guide.md#환경)에 전체 Python 환경과 Godot, Node.js 24, Chrome을 준비하세요. 새 함대 출력 폴더를 지정하고 저장소 루트에서 실행하세요. 빌드하면 생성된 체험판을 교체합니다. 화면을 바꾸려면 `preview/`의 템플릿과 CSS, JavaScript를 수정하세요.

```sh
python shipkit.py build --profile game --per-role 3 --out out/preview-fleet
python preview/make_samples.py out/preview-fleet/game
npm ci --prefix preview --ignore-scripts
npm run build --prefix preview
npm test --prefix preview
python -m zipfile -c out/shipkit-browser-preview.zip preview/index.html
```

테스트는 데스크톱 오프라인 실행과 로컬 HTTP 서버의 모바일 터치 에뮬레이션을 검사합니다. itch.io에는 루트에 `index.html`이 들어 있는 HTML5 ZIP을 사용하세요. 데스크톱 다운로드는 별도로 유지하고 게시 전에 페이지 안에서 체험판과 다운로드 링크를 확인하세요.

GitHub Pages는 `gh-pages` 브랜치의 루트에서 자동으로 배포합니다. 업데이트할 때는 검증한 `preview/index.html`을 해당 브랜치의 `index.html`로 복사하고 빈 `.nojekyll` 파일을 유지하세요. 푸시 후 공개 주소에서 3D 모델과 2D 시트를 확인하세요.
