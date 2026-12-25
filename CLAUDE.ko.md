# Shipkit — Claude Code 작업 안내

**한국어** · [English](CLAUDE.md)

## 프로젝트 소개
Shipkit은 게임용 우주선 제작 키트입니다. Blender 5.3에서 동작하도록 수정한 SpaceshipGenerator 애드온(shipkit/spaceship_generator.py)을 바탕으로 만들었습니다.
부품을 JSON 파일로 추가하고 함종별 레시피(fighter, corvette, frigate, destroyer, cruiser, transport, miner, carrier, battleship, freighter)로 조립합니다. design_system/에서 정의하는 세력은 이지스 네이비(regular),
커세어(outlaw), 소버린(sovereign)입니다.
한 번의 명령으로 GLB를 내보냅니다. 여기에는 본체 메시와 MSFT_lod에 연결된 단계별 메시, 볼록 충돌체, 엔진과 무기 소켓,
사격 범위, 베이크한 재질, 발광 창문, 항해등과 조명 소켓, 함번과 문장, 라벨 데칼이 포함됩니다.
먼 거리에서는 재질 두 개로 선체 전체를 표현합니다. godot/addons/shipkit은 Godot 편집기용 애드온입니다.
MSFT_lod를 메시 LOD로 변환하고 함선의 전방을 -Z로 맞춥니다. 루트 유형이 물리 바디면 루트 아래에 충돌체를 둡니다.
공유 텍스처에는 밉맵을 적용하며, 가시 거리 범위를 이용해 일정 거리부터 원거리 메시를 표시합니다.
소유자에게는 한국어로 답하세요. README.md는 사용자 안내서입니다. 코드 변경에 맞춰 함께 갱신하세요.
docs/의 개발 문서에는 빌드 과정, 부품과 레시피 필드, 함종, 출력 형식, Godot 애드온,
검사와 개발 규칙이 있습니다. 게임 코드가 의존하는 출력 규약인 docs/06_output_format.md를 특히 주의해서 갱신하세요.
내보내기 파이프라인은 버그, 검사 실패 또는 실제 게임 요구가 있을 때만 수정합니다.
Godot 전용 처리는 애드온에 두고 GLB는 표준 glTF 형식으로 유지합니다.

## 실행
bpy를 설치한 Python이 필요합니다. PyPI의 bpy 5.3.1에서 시험했습니다. bmesh보다 bpy를 먼저 가져오세요.
```
python shipkit.py check --per-role 15                 # 함종 레시피, 균형과 사격 범위 확인. 150 of 150 ok가 나와야 합니다.
python shipkit.py build --profile both --out out      # game과 hi 묶음을 함종마다 3척씩 총 30척 만들고 다시 읽어 검사합니다.
python shipkit.py verify out/game                     # GLB를 다시 읽어 fleet.json과 대조합니다.
python shipkit.py bench --pack out/game --out bench   # 장면, 애드온, 불빛, 함선과 배경이 포함된 Godot 벤치마크를 만듭니다.
python shipkit.py proto                               # proto/에 Godot 함대전 예제를 만듭니다. 함종마다 6척, 세력마다 2척으로 총 60척입니다.
```
수정 후에는 항상 `check`와 `build`를 실행하세요. 빌드에 검증이 포함됩니다. 같은 씨앗은 같은 배를 만들므로 변경 전후의 fleet.json을 비교하세요.
같은 코드로 두 번 빌드하면 GLB, 설계도, 텍스처는 바이트 단위로 같고 fleet.json의 seconds만 다릅니다.

## 폴더 구성
- `shipkit.py pixel`로 선택 기능인 PixelPlanets 도구를 실행합니다. Python 코드는 shipkit/pixels/에, Godot
  제작 프로젝트는 pixelplanets/에, Studio 진입점은 studio_views/pixel.py에 둡니다. 외부 저장소를 따로
  받을 필요가 없습니다. 2D system.json(centre/bodies)과 3D 하늘 데이터는 분리하고 Pillow는 선택 의존성으로 유지하세요.
  pixelplanets/README.md와 pixelplanets/tools/tests/README.md를 참고하세요.
- shipkit.py는 sys.path를 설정하고 shipkit/commands/cli.py에 처리를 넘깁니다. commands/fleet.py가 입력을 검증하고
  프로필별로 별도 프로세스를 실행합니다. commands/desktop.py는 Studio를 사용할 때만 Tk를 불러옵니다. studio_views/는
  studio_ui.py와 studio_gallery.py에서 공통으로 사용하는 위젯과 미리보기 그리기를 담당합니다.
- shipkit/rend.py는 계산이 끝난 선체와 보이는 자식 메시를 카메라 좌표계에서 화면에 맞춥니다. 하부 조명은
  검사용 렌더마다 별도로 관리하세요. preview_frame.py는 PNG의 Note에서 직교 카메라의 촬영 폭을 미터 단위로 읽습니다.
  Studio는 이 값으로 축척을 맞춥니다. 예전 PNG에서는 선체 기준의 기존 폭을 사용합니다.
- shipkit/godot_pack/에는 템플릿 목록과 설치기(project.py), 모델 동기화(ships.py),
  하늘 데이터(assets.py)가 있습니다. 원본 템플릿은 godot/benchmark/와 godot/prototype/에 있습니다.
  하위 디렉터리의 스크립트와 셰이더를 함께 배포하세요. tests/test_structure.py를 참고하세요.
  에셋을 준비하기 전에 실제 출력 경로를 확인하세요. 원본 템플릿과 예제, 애드온,
  배경 스크립트는 생성된 프로젝트와 분리하세요.
- shipkit/geometry/는 설계도 해석, 키별 난수열, 메시 연산, 기능별 생성기를 담당합니다.
  조립 순서는 shipspec.build에, 공통 설계 검사는 validation/design.py에 유지하세요.
  아래에서 다루는 선체 세부 구현은 geometry/hull.py에 있습니다.
- shipkit/shipspec.py: 사양 (JSON) -> 메쉬. 얼굴 당 태그가 지정된 부분('addr' 속성)은 얼굴 주소 당 키 임의 스트림으로 지정됩니다.
  chamfer(): 척추의 긴 가장자리를 베벨한다 (특정 '챔퍼', 교차 가장자리의 공유,. 15 -. 스트림 '챔퍼'에서 3; 0 = 상자)
  따라서 단면은 팔각형이며, 다시 만들어진 얼굴은 교체 한 얼굴의 이름을 취합니다 (정상적이고 가장 가까운 중심).
  컷 strips/small 패치 ('벌거벗은')와 얇은 갈비뼈 조각 ('얇은')은 부품, 포드 또는 세부 사항을 얻지 못합니다.
  cowl_seams (bm, bare) (사우디어, 모따기 직후): 위쪽으로 기울어진 베어 쿼드 () n.x | <. 5, | n.y | >. 05,
  n.z >. 05; 넓은 선체 방향 ()에서 '상단'이라고 부릅니다. 각 교차점 2 개 스트립 공유가 두 번 절단됩니다.
  (bmesh.utils. edge_split; subdivide_edges는 "BMVert 제거되었습니다"를) 그것의 길이의 SEAM (. 4,. 6)에, 각 지구 올렸습니다
  두 끝 모두 절단 결합 (connect_verts)과 중간 조각 hull_dark (그림: 주권 어두운 얼굴 = 배)
  흑요석: 각 어깨를 따라 하나의 얇은 솔기, 흰색 cowl 플레이트 회의. 전체 스트립을 그리는 것은 넓은 어두운 석판을 주었고,
  선체에 의해 불균등. Bow/stern 스트립은 외부 끝을 전체적으로 유지합니다. 새로운 얼굴은 "벌거벗음"에 합류합니다.
  Spine/nose segment "scale" = [width, height] 끝면의, 그것의 중심에 대한 세계 y/z에 적용된 (sg. scale_face 작품
  얼굴 자체 프레임에서 x = edge v 0 -> v 1 = world z이므로 2026-12이 떨어질 때까지 높이가 가늘어지지 않습니다.
  코 세그먼트에 임의 파드가 없습니다 ('nose_segments '을 설정합니다. 코 부분없이 마지막 앞 세그먼트).
  add_canopy (): 부품 종류 '캐노피'(전투기, F 0 상단): 두 단계 유리 계층 (측면과 상단), 재료 '캐노피';
  part 'tiers' [[up, sx, sy, back],...], 'frame' (canopy_visor: 모든 패널 inset_individual, 링 선체: 프레임
  어두운 창유리; 3 개의 짧은 층은 louvred 환기 상자, 캐노피로 2 개의 키가 큰 상자로 읽습니다.)
  add_sight (): part kind 'sight' (sight_red on 'tip', corsair fighter): 활 모양의 아래쪽에 있는 선체 하우징
  가장자리, 두 개의 램프 렌즈 (작은 이상 큰) 열린 어두운 후드, 부분 'lgt@sight' (lamp_uv: 레드 셀, 라이트 소켓 없음).
  add_band () (표 악센트 '밴드', 세부 사항 및 패널 후, 선체 무게 정리 전에): 모든 선체 부분 얼굴
  (계획된 표하기 얼굴 너무: bisect_plane는 y에 관하여 기우는 밴드 당 2개의 비행기에 의해 삭감된 1개 조각으로 유효한 얼굴을 지킵니다,
  faces between get int layer 'band' = 1 -> 액센트를 칠합니다 (그리고 그 배에 무법자 패치가 없습니다).
  세부사항의 앞에 자르는 것은 각 조각에게 그것의 자신의 세부사항 (선체 tris x 3)를 주었다. 'band' 레이어는 빌드 시작 시에 만들어집니다.
  ('turret' 포함): bm.faces.layers.int.new은 파이썬에 있는 모든 BMFace를 무효화합니다 (plan_marks '면: 숫자가 없음).
  밴드 '에서'/ '폭'은 코에서 선체 부품의 길이의 주식이다 (붐의 gatling 활 과거 도달:
  모든 점에 걸쳐 측정, 밴드는 코 끝에 착륙); 기울기 + = 더 뒤로 가기, - = 앞으로.
  (가)와 (가)는 (가)와 (가)가 합쳐진 글자로, (가)는 (가)와 (가)가 합쳐진 글자이다.
  H 크기, 상부 구조 ("단위": "선체") 및 U 벨트, 그래서 주문 부품에 내장 된 크기를 변경 하지 않습니다.
  add_bridge (): 부분 종류 '다리': frustum 층 [h, 수축] (오래된 교량) 또는 [h, sx, sy, 뒤, 선반] (ledge = 편평한
  단계, 몫 또는 [x, y, 시), 선택적인 날개 (밴드는 밖으로 확 타오릅니다), 창 밴드 (그것의 벽 hull_lights, 그것의 최고 선체),
  지붕, 돛대; "얼굴": "바닥"은 아래로 자랍니다 (ventral_keel); 전함 command_*는 '다리'에 앉아 있습니다.
  _walls(f): 측면이 압출된 상단의 둘레에 면합니다. sg. extrude_face 의 list 인자는 새로운 top 을 단독으로 얻는다.
  2026-12 다리는 밴드 대신 지붕 (상단, 오버행, 지붕 벽)에 불을 붙였으며 캐노피의 낮은 벽은 선체였습니다.
  add_belt (): 부분 종류 '벨트': 세그먼트의 측면 당 가장 큰 측면면에 경사진 가장자리 판; 결국 내장
  다른 부분 (옆면이 필요합니다). 나셀이 얼굴을 가져 가거나 측면이 경사진 곳을 건너 뛰었습니다.
  add_cargo (): 부품 종류 '화물' (운송): 측면 당 가장 큰 측면의 랙 플레이트 (벨트처럼 마지막으로 제작)
  또는, "얼굴"과 함께: "상단", 가장 큰 위쪽 얼굴; 그것에 용기의 격자 (상자, 양쪽 끝의 도어 프레임 삽입물) 또는
  tanks (shape 'tank'); 각 컨테이너는 자체 부품 'cgo@ <face> # <n> ' (탱크 '# 탱크 <n> '), 그래서 페인트 색상 각
  (3 페인트에서 배 당 색깔. CARGO; 탱크 하나 색깔; 포금을 선반에 얹습니다). 외부 T.run없이 호출 (그것은 자체 태그).
  add_hold (): 화물 모양 HOLDS ('ring', 'sphere'; 화물선): 전체 척추 세그먼트 둘레에 구축 (제품 이름으로 발견
  그것의 가장 큰 +y 측 얼굴에서; 그것의 얼굴은 '점령'으로 들어갑니다: 짐의 밑에 pods 또는 세부사항 없음). '링': 카운트 선박
  척추 둘레 (측면: 둥근 또는 6 = 육각형 포드; 간격; 비율: x에 따라서 n개 조각; 끝: 2개의 족답된 끝 [len, 수축]),
  오직 y >= 0 (거울이 나머지를 만든다), 각 'cgo@ <face> #pod <i> '; clamp collars (_collar, gunmetal)
  'cgo@ <face> ', y = 0에 걸쳐 전체 내장: k * ceil(8 /k) 측 선박의 외부에 플랫 (육각형 라운드 여섯
  홀드의 양쪽 끝 (k 스포크가 척추에 있음) 근처 광장 비계로 읽기, 그래서 오래된 상자 농구를했다
  틈을 통해서), 각 합동에 (똑바른 부속 사이 간격 처럼 넓이) 및 각 ~ 6 반경에 따라서 긴
  배. '구': 척추 (반경 x 척추 높이)의 1-2 uv 구, 밴드 및 척추 칼라, 프레임 없음. 소유자: 컨테이너 스택은 "나무 상자를 제공하는 우주선"으로 읽습니다. 탱크 링
  (9-ship sheet의 # 6)은 이제 모든 보류가 그 가족의 것입니다 (상자는 운송 랙에 머물러 있습니다).
  add_hopper (): cargo shape 'hopper' (miner, "face": "top", cargo와 같이 마지막으로 제작): 가장 큰 상단에 열린 광석
  얼굴: 단단한 벽 (얼굴의 덮개 [x, y] 몫, 벽 = 고도 x 평균 측, 발적), 편평한 변죽 (삽입물) 및 a hull_dark
  lid, part 'hpr@ <face>'; 뚜껑에 들쭉날쭉한 힙 시트 'hpr@ <face> #ore' (grid ~ 2 x ruble cells across, edges at the
  림, 중앙선 y = 0, 높이 힙 x 벽: 평평한, (1 - (2 u) ^ 6)(1 - (2 v) ^ 6), `mounds` (3) 낮은 가우시안
  범프와 지터; 첫 번째 힙, 큰 패싯의 하나의 능선 (쓰레기 2), 멀리서 텐트 지붕으로 읽습니다. 매몰된 구덩이의 칼날 테두리와 분리된 광석 덩어리(icospheres)
  심하게 파괴됨 (LOD1. 3 -. 8 m, far mesh = LOD0); 솔리드 빈은 LOD1를. 3 -. 5% 길이로 유지합니다. 페인트: '#ore' one of
  페인트. ORE (배 당 온난하고 어두운 음색, 덩어리 위치 당), 그것에 램프, 표 또는 무법자 헝겊 조각 없음.
  "밀봉" (전위 ore_hopper_sealed, 주권 ore_store_sealed): 힙 없음; 뚜껑은 cover_h (. 14) x 벽,
  스케일. 98 /. 94, 상단 선체 (벽이 어둡게 유지), `hatches` (3) 패널로 X를 따라 분할, 각 삽입물 (t. 35, 깊이 -. 08)
  hull_dark 반지로: 닫히는 승강구 갑판 (디자인 시스템: 전위 단정한 기업, 군주는 상점을 밀봉했습니다;
  열린 쓰레기통은 해적의 것입니다. ore_hopper_deep).
  add_drill (): part kind 'drill' (miner, slot 'tip': 활의 마지막 부분, +x 면): _revolve (12 -사이드 클로즈
  혁명의 표면) 고리 'drl@ <face> #ring' (선체), 머리 'drl@ <face> ': 방위, a를 가진 `tiers` frustums 각각
  hull_dark 단계, 치아 (상자) 라운드 모든 단계 (첫 번째 두 계층에 추가 행), 포인트 잘라; 크기 = 반지름의 공유
  얼굴, 길이; 총과 같은 포금 (칼라가 선체 페인트를 취함); 그 얼굴은 '점령'됩니다. 목걸이와 머리는
  _drill(bm, T, a, x 0, zc, R, Lf, nt, kt, yc= 0, m= 12, rows= 2) (그리고 _revolve의 yc: y = 0 떨어져 축; yc 0는
  낡고 오래된 수레, 그래서 그것은 바이트 동일시하기 전에 구축 된 훈련).
  add_cutter (): part kind 'cutter' (마이너 마이닝 암: mining_arm, 'cutter'라는 이름의 날개 부분, 'head'의 50%):
  팔의 끝 얼굴 선체 포드 'cut@ <face> ' (상자 반경 x 길이, 가늘게 하는 후방 끝. 7) 침몰하는. 끝으로 1 r, 그 후에
  _drill 그것의 자신의 축선 (8 측, 2 층, 6 이, 옆 줄 없음)에 포드의 정면에: a로 읽히는 나란히 3개의 교련
  광산 기계 (한 드릴과 자갈 상자). 'cut@' 는 파드나 세부사항을 얻지 못한다. 첫번째 절단기 (12 측,
  사이드 행, 길이 1) 추가 ~ 1.2의 K tris 및 두 배 LOD3 오류; 빛 하나 여전히 LOD3에서 붕괴 (12 -선 시험,
  7 무장하는: LOD3 과실. 34 -. 67 ->. 66 -. 85 m), 그래서 무장한 광부의 멀리 메시는 a입니다 더 정밀한 수준 (. 46-1.42 k -> 1.18-2.48 k tris).
  "빔"(주권 cutter_beam, 광학 광산): 드릴 대신 _revolve 렌즈 하우징 'cut@ <face> #beam'
  (10 측; 포드의 정면에 손질 고리, hull_dark 인후, 선체 발적, glow_disc 렌즈). Corsair 광부는 없습니다.
  마이닝 암: boom_drill (add_boom "드릴")은 _drill (10 측면, 2 계층, 7 치아, 1 행을 자체 축 yc =
  붐의 프론트 엔드에 붐의 y); one_sided은 붐 ('tur@'/drl@'라는 이름의 조각)으로 유지합니다.
  add_hangar (): 부분 종류 '행어' (운반자, 측면면, 마지막으로 내장): `count` 베이에 낮은 판 컷 (_split),
  각 _bay (): 프레임 삽입물, 그 다음 피트 (음의 깊이가있는 삽입물: 벽이 구덩이로 향함) hull_dark 벽; 뒤쪽
  z의 맞은편에 잘리는 벽: 아래에 hull_dark, glow_disc 밴드 (. 그것의 고도의 2 -. 6), 상기의 hull_lights. _bay(트림=참)
  (add_hangar / add_deck는 빌드에서 w [ 'look ']를 얻습니다. 주권) 프레임 링 페인트를 만듭니다. TRIM: 골드 베이 프레임.
  add_deck (): part kind 'deck' (carrier, top face like a bridge): 경사진 판, 중간에 가라앉은 활주로 스트립 (_split)
  y를 가로 질러), glow_disc 마커 박스, 앞면이 활주로를 마주 보는 격납고 블록
  (블록 상단 가장자리에서 찾기: sg. extrude_face 의 list 인수는 벽이 아니라 새로운 상단을 가져옵니다.
  2026-12 이 블록은 블록의 지붕에 설치됩니다.)
  _split(bm, 면, 축, 컷, dist= 0): bisect_plane a flat face into pieces in order a axis (직선을 따라 평평한 면을 조각으로)
  비행기에 가까이 다가서면 이렇게 계산이 됩니다.)
  add_lights () (spec 'lights', 기본값 켜짐, 세부 사항 및 패널 후, 대칭화 전): BVH 광선에 의해 발견되는 램프
  그리드 하나의 렌즈 떨어져 (그래서 plating/machinery 윤곽을 숨기지 않는다): NAV = 최외각 + Y 사이드 히트, 또는 팔의 상단
  또는 nacelle (종류 wing/nac) 그것의 끝의 가까이에, y에 의하여; beacon/beacon_low = 가장 높은 top/lowest 바닥은 y에 = 명중했습니다. 02 e
  (lamp at y = 0); stern = remost top hit there (비컨의 8 e 내에 떨어짐). fits(): a의 히트 페이스 LAMP_ON
  부분 (총 없음, '#'부하 없음), hull/hull_lights 물자, 기초. 3 e +. 그것의 가장자리 (베벨)에서 2 x 얼굴 넓이,
  무료 8 앞서 그리고 2 e 둥근 그것, 각 포탑의 청소 이상으로 (yaw 총구 x 1.1 + 2 e) 그리고 3 Muzzle에서 왔습니다.
  nav hit fit 없음 -> 각 후보자 얼굴은 한 번 중앙 (centres (): 경계 센터의 x / z, a에 의해 얼굴에 놓임
  후보자의 방향을 따라 광선; 해적의 붐은 측면의 대부분을 숨기고 도금은 나머지를 작게 자릅니다.
  기본 팩의 destroyer_02 / cruiser_02에는 nav 램프가 없을 때까지 2026-12-19). fits()는 2 e 링을 광선으로 테스트합니다.
  시작됨. 05 e가 표면에서 벗어나서 ~ 4 deg가 축을 벗어나면 실패합니다 (경계 중심, 기울어 진 부분 제외).
  face's plane, once passed by floating; balance는 nav pair (unlit)가 없는 배를 다시 만든다. 단일 부품은 그들의
  검색 (add_lights 스폿, 부품 키 "램프"대신 자신의 네비게이션 램프: 붐의 바깥 쪽에 boom_fighter, 녹색,
  bay_fighter 케이지의 뒤쪽 벌크 헤드, 빨간색: 개념의 램프; 해적 전투기 붐, gatling 및 케이지 커버
  양쪽, 그리고 상단의 가장자리에 폴백은 센터 라인 옆에 쌍을 넣어, 몇 미터 떨어져 하나의 램프:
  'lgt@ nav/boom '/'lgt@ nav/bay ', one_sided에 의해 부분과 함께 유지됨, resolved['lights'] kind 'nav 1' (내보내기: not
  ,, 는 글자이다.)
  _lamp (): 8 편들어진 포금 기초. 높은 5 e, 돔 렌즈 (반 uv 구체, r. 44 e의 페인트. LIGHTS), 정상 LAMP_TOP
  (. 94) e out, ~ 46 tris, part 'lgt@ <kind>' (포스트, 정사각형 머리와 원뿔: 덩어리 가까이). 렌즈 E = 1.2%
  사양 크기. 08 -. 35 m. resolved['lights'] = (종류, 렌즈 상단, 면, e). 아크. free_at 스킵 램프 얼굴 (lamp_faces).
  Spec 'windows' False (전투기): hull_lights faces -> 전등 앞에 선체.
  마킹 (spec 'marks', roles.marks; False = none): plan_marks (선체 꼭짓점 그룹과 디테일 앞에; 면
  join 'occupied', so they stay plain)은 선체 번호의 옆면 (선체 부분, 앞면 선호; 그렇지 않으면
  nac@/blt@/pod@ sides; 우선 [emblem]+number (side_emblem) 또는 number+[tally], t > 에만 유지됨. 7; 다음 수;
  그런 다음 '-', 두 개의 텍스트 줄로 숫자 위에 접두사)와 엠블럼의 얼굴 (팔의 맨 위에 먼저 팔이있는 배,
  그렇지 않으면 hull/nacelle은 y = 0를 중심으로 꼭대기에 오릅니다. _fit: 볼록한 면 안의 블록의 가장 큰 몫 (>=. 45)
  off its edges; _clear: 그리드의 블록에 대한 광선이 모두 일반 도금에 도달해야합니다 (_ mark_ok: 재료 선체, a
  MARK_ON 그것의 높이에서(at its height) add_marks 램프의 앞에 세부사항 후에 그(것)들을, 건축하십시오; 램프 후에 add_labels: 잠기는 당 얼굴
  기회 (marks.labels), 위험 (marks.hazard) 4:1 스트립 다른 2:1 라벨, 캡 ~ 크기 / 4, y = 0 또는 전체적으로 중심
  +y. _decal: glyph/item 당 1개의 뜨 쿼드 (자신 점, 물자 LIGHTS, mark_off =. 밖으로 0008 Lb), 부분
  'mrk@ <kind> ' (num/emb/lbl/haz), 문자에 대한 face int layer 'decal' = 셀 인덱스 + 1, 또는 -(텍스트 라인 + 1)
  (해결된['표시'] 줄; 각 면의 순서를 읽어 문자를 내보내므로 미러의 복사본이 앞으로 읽힙니다.)
  _frame(n): v up (world z; +x on tops/bottoms), u = v x n (외부에서 보이는 읽기 방향; number_at 상단
  반올림 번호: 해결 된 줄 '플립'). 글리프에는 틈이 있습니다.
  y = 문자 가장자리가 없음 0. build는 끝에 느슨한 점과 가장자리를 삭제합니다 (거울이 한 번 가운데를 떠났을 때).
  라벨의 컷 엣지는 두 번; sub_mesh은 모든 터렛 조각에이를 운반 하 고, LOD 오류는 5-19 m을 읽습니다).
  악센트 마크 (marks.accent, 숫자 및 상징 후): 전위 '스트라이프'(str), 주권 '라인'(린), 해적
  슬래시 (슬라): 선체면 먼저 nac@ / blt@ / pod @면, 높이에서 각 계층 최소 (. 11 크기,. 85 x 가장 높은
  면) x 1,. 7,. 5 (t >=. 55): 파드 계층 이전에 단면 선체의 코사어는 하나도 없었다(현재 모든 팩의).
  '밴드'(코르세어 전투기)는 데칼이 아닌 페인트입니다 (add_band). marks ' number_at ' 'top': 숫자의 첫 번째 계층은
  위쪽 면은 y = 0 (emblem/tally 옆에 없음: 중앙 블록이 미러링됨), 엠블럼은 측면에, 그리고
  tolly (recipe marks.tally: its chance, default. 45) +y 선체 측면에 자신의 블록, 전면 선호
  (kind 'tally', part 'mrk@tally'; fleet.json markings.built 'tally'): 2026-12-20이 만들어지기 전에는 존재하지 않았다.
  선체 JSON은 "챔퍼"(cargo/carrier 선체:. 1 -. 14, 랙 및 베이의 평평한면); 'face': 'top'/'bottom'
  is read for cargo only (다른 종류는 종류별로 위쪽 면을 선택). 선체 버텍스 그룹: 또한 hgr@/dck@, glow_disc 면이 아니다.
  Grid 상세보기 및 add_engine skip the 이웃 얼굴 그 subdivide_edges 또한 'geom' (업스트림 버그)을 반환합니다.
  그것은 전체 이웃 얼굴을 밀어, 하나에 장착 터렛을 매장). 그리드 블록 상승. 02 -. 07 빌드 단위
  (spaceship_generator grid_length; 이었다. 025 -. 15: 무법자 선체의 LOD 오류가 두 배로, 멀리 메쉬만큼 무거운 LOD0).
  add_plates (): 세부 '판' (전투 스타일; 나셀 부분 "판": 네 개의 긴 얼굴에 사실): 플러시 삽입물
  구조, bisect_plane는 2-6 판으로 얼굴의 긴 축선 (정상에서 도끼, 이렇게 n gons 일)의 맞은편에, 각각 자릅니다
  제기. 03 -. 림 하나 간격 짧은 측면의 09, 22%는 hull_dark 통풍구로 침몰, `machinery` (모양으로) 침몰 트레이
  (_cut)을 임의의 높이의 1-4 x 2-5 작은 블록으로 자릅니다 (그리드로 측면 면에 불이 켜짐); 판 순서로 그립니다.
  LOOKS (spec 'look': 없음 또는 파벌, roles.look): 기계 공유 (. 28 없음 /. 08 일반 /. 35 무법자 /. 04 주권)
  선택한 '그리드'가 (모든 파벌에 대해 '판'이됩니다: 상자 그리드 없음), 자세한 top/side/bottom 얼굴
  (팁이 아닌) 하나 더 가져옵니다 (무법자. 35, 그 얼굴의 세부 스트림에서 여분의 무승부), 모따기 범위, 노즐 스타일
  (NOZZLES), swap: 선택한 세부 항목 카테고리 -> 추첨 후 다른 것 (streams stay; 일반 antenna/sphere -> none,
  무법 안테나 -> 실린더, 주권 antenna/sphere/cylinder -> 없음; none이되는 전면 안테나는 창입니다.
  band 'lights': design_system은 돛대와 첨탑을 금지합니다.); add_plates와 nacelles에게 w ['기계']로 전달됩니다.
  Faction 부속 (design_system /): add_prow (종류 'prow' 에 'tip', 활의 앞면이 프롱 슬롯 채널
  구멍 견인삭, 수로에 있는 쐐기, 낮은 지면에 성장되는 견인삭; 작풍 가로장: 코일과 railgun 소켓 (전위
  prow_rail 에 hull_split _*), 랜스: 빛나는 채널과 prism_beam 소켓 (주권 prow_lance), 전투기: 작은
  cannon/laser 소켓으로 코를 분할; 그것의 커트는 _split dist 1 e -5를 사용합니다: 모따기 구석을 통해서 커트, 것과 같이
  prow_needle_short은 hull_ace_twin_needle_wide에 있고, 길이가 0이고 get_aspect_ratio을 0으로 나눈 값입니다. Corsair add_boom (종류 '붐': a에서 두 스트럿에 기갑 빔
  세그먼트의 가장 큰 +y 측면, weapons.mount가 빌드하는 top/front/bottom의 무기 및 add_bay (종류 '베이':
  측은 암흑, 포금 트러스 감금소, 손질 cryo 구체 "#cryo", 빛나는 핵심, 구리 방열기 "rad@"를 벗겼습니다;
  "cage"가없는 "pod": _ rad_pod 대신 측면의 두 스트럿에 선체 드럼, 구리 핀 링 'rad@', 빛나는
  뒤의 코어 링 'bay@ <face> /core'; bay_fighter (케이지 + 갑옷 + 포드, design_system type2_corsair_fighter.jpg,
  2026-12-20의 5 렌즈 검토: 선체에 설정된 케이지: 선체 재료의 포스트, 중괄호 및 상단 리브 (페인트
  포금 티타늄; 까만 크레이트로 읽는 hull_dark), 너무 열리는 정상에 X 버팀대, 바닥 늑골 또는 가로장 없음,
  그것의 정면에 구체, 그것의 뒤에 중핵 (core_r. 62, core_h. 78, 가득 차있 고도 막대기), '지붕' = 가로 건너서 구리 판금
  back roof_len; 'armour' ('bay@ <face> /armour', 도색된 선체): 케이지 뒤의 선미 블록, 그 이상의 높이, 선반
  그 위에, 그 위에,
  Stern Block 근처 오락거리 포드 (_ rad_pod 정지, 드롭 0: 없음, 선반에 대한 스트럿, cowl: 플레어 전면 라운드 a
  깊은 어두운 입구, 그것의 바닥에 놀, 구리 소매, 핵심 반지 없음, 'bay@ <face> /pod'는 선체를 그렸습니다). 기타
  Corsair Bays (No Armour)는 변함이 없습니다. boom_fighter (out -. 04: 선체에 대하여, 밖 > 때만 스트럿. 05):
  gatling/rockets 키 = 플랫 전면 플레이트 + 상단 플레이트를 제기 + '눈' (총 위에 기갑 블록),
  weapons.gatling (크기. 26의 배럴 1.15 x 붐의 길이: 개념으로 길고 그리고 호리호리하다; 에. 3/. 75 그것은 웅크리기를 읽었습니다; 6개의 열려있는 배럴, 드럼, shroud/clamp 반지, 끝의 둘레에 열려있는 총구 브레이크 드럼 R x 1.1; 소켓
  회전하는, 조정) 높은 선체 밖 및 무기. rocket_box (3 x 4 열려있는 관, 어두운 얼굴; 소켓 로켓트, 조정) 낮은 선체내,
  sunk. 길이의 8, 부분 'tur@ <face> /boom 3 ', '/boom 4 '):
  둘 다 거울 앞에 +y로 제작되었습니다 ('점령 된'면: 파드, 세부 사항, 램프, 표시가 없음; 그들의 부품 bom@/bay@/rad@ in
  FINISHED: 2026-12 'rad@'가 없을 때까지, 파드와 플레이트는 carrier_02 의 3.3 k-tri 파드인 베인에서 자랐고,
  one_sided 파드의 -y 복사본이 날개가 갔던 곳에 떠 있는 것을 유지한 다음, one_sided()이 삭제된다
  붐의 +y와 베이의 -y를 복사하여 붐의 sockets/turrets을 -y로 이동시킵니다 (ASYM; 아크는 소켓 만 미러합니다.
  y > 0); res['asym']: com.y를 0, make_lods로 강제하지 않음 use_symmetry. add_bridge 밴드는 어두워 (The Band Is Dark)
  유리, 캐노피 소재: corsair/sovereign) 및 '트림'(지붕의 오버행, 주권 라운드 골드 림).
  add_engine (): 후면 셀 당 침전물 프레임 라운드는 침몰 hull_dark 플레이트, 다음 add_nozzle (): 12-측면 벨 쉘
  (프로파일 NOZZLE: 칼라, 목, 종, 입술; 어두운 라이너 벽과 반경의 절반에 단계 내부, 다음 exhaust_burn
  벽 + 인후 = 정확하게 엔진 소켓과 분사구 체크 조사 분사구 당 1개의 exhaust_burn 섬; 까지
  2026-12 빛은에서 시작. 반지름의 68: 평면 디스크 뒤에서); 선체에 다시 침몰 열기; 1.6:1까지 타원형;
  엔진 블록 당 하나의 sg.uniform에서 종소리 길이; 면은 플레이트의 'addr'를 취한다.
  NOZZLES (LOOKS 'nozzle'): outline (_ ROUND 12 면, _ OCT 모따기 광장), 프로필, 립 링, 밴드 당 종류
  (trim, glow, plug: 어두운 가운데 몸체가 밖으로 향하게 하고, 반지름 0의 마지막 고리는 목이 없는 점이다): halo = trim collar,
  어두운 중앙 콘 (빛의 반지 둥근 빛나는 깔때기, 거의 평면 빛나는 디스크였다); 하나의 exhaust_burn 섬 각. add_engine: 'ring' (corsair) 짝수 개수 >= A에 4
  h/w >= 로 직면합니다. 3은 2 행으로 이동합니다. add_nacelle 파벌 옵션: 측면 8, 섭취량 '할로'(골드 림, 글로우 링, 어두운
  코어), 루버 n (판 대신 긴 얼굴의 어두운 슬롯; 모든 얼굴은 한 번에 두 조각: 왼쪽 당 얼굴 컷
  제로 길이 가장자리), 노즐 K 또는 [K, 행] (역할. expected_engines 그들을 계산).
  후방 캡은 모따기가 '얇은'에 넣어 경우에도 강제 엔진 얼굴입니다 (편평한 캡 이상 3:1: hull_delta,
  hull_broadstern2026-12까지 그런 모자는 아무 엔진도 얻지 않으며 체크는 분사구에 실패했다).
  Spine segment ' rot_y ' (도) y에 대한 끝면을 기울이면 나중에 세그먼트가 그런 식으로 성장합니다 (전면 세그먼트에서 +)
  보우 The Bow, hull_hook). H는 처진 코를 포함, 그래서 총이 성장하고 적은 적합: 한 세그먼트에 굴곡을 유지.
  reset_scene ()은 모든 빌드 전에 개체와 고아 데이터를 지 웁니다 (물자 이름을 평범하게 유지합니다).
  원점은 표면의 중심입니다 (centre_of_surface: 면적 가중치, 메쉬 순서로 합산; y = 0 정확히 a
  미러링 된 배); Blender 의 ORIGIN_CENTER_OF_MASS는 빌드 사이에 마지막 비트에서 다양합니다 (메시 순서 참조).
  canonical_order (bm): 빌드가 끝날 때 하나의 고정된 요소 순서(컨벤션 참조).
- shipkit/roles.py: recipe -> ship spec; 슬롯 앵커는 선택한 hull/nose 세그먼트 카운트와 날개 "이름"에서 왔으며,
  여기에 'base'(중앙 블록)가 더해집니다. 슬롯의 "at" 값은 목록일 수도 있습니다. 한 번 뽑은 부품을 존재하는 각 앵커에 동일하게 배치합니다.
  Named anchors: recipe "anchors" {name: segment or list}는 기본값이며, 선체의 "anchors"가 이 값을 무시합니다.
  실제 세그먼트 이름을 가져옵니다 (전투: main/second/third/drive/bridge/keel/flank; hull_hammer는 F 3에 메인을 둔다).
  내장 앵커 '팁' = 활의 마지막 세그먼트 (F <front + nose segments - 1>), recipe/hull 앵커 전에.
  expected_engines (sp): 모자 엔진 + 종류 나셀 (nacelle, nacelle_heavy)의 부분 당 2; 체크와 fleet.json는 그것을 사용합니다.
  export. expected_weapons (sp)은 슬롯의 'set'도 읽습니다 (캐리어 및 코르벳 포탑에서 1 카운트).
  크기별 역할: 전투기 5-8 m (캐노피, 팔; 개념이 아닌 느낌 (소유자, 2026-12-20): 모든 파벌 슬롯,
  선체와 코는 개념 부분을 두 번 나열하고 1-2 변형은 한 번 나열합니다 (vanguard hull_split_interceptor_long /_wide,
  prow_fighter_long /_blunt, arm_canted_long /_short; 코르세어 hull_corsair_fighter_long /_무거운, nose_chisel_short /_long,
  canopy_visor_long, boom_fighter_gatling (하나의 큰 걸링) / _rockets (큰 포드를 통해 슬림 걸링), bay_fighter_open
  (파드 없음, 2 구); 주권 hull_ace_twin_needle_long /_wide, prow_needle_short, arm_cantilever_wide /_short):
  2-3 12의 파벌 당 모든 개념이다; 윙팁 'set'은 nacelle 크기를 수정하므로 nacelle 변형이 없습니다.
  Corsair: hull_corsair_fighter (넓은, 편평한 화살촉: [. 7, 1.2,
  . 48], 짧은 테이퍼, 선미 플레어; 그것의 닻은 기초에 F 0 그리고 만에 붐을 뒀다; 선체 "챔퍼" 없음:. 3
  간신히 개략을 바꾸고 닫집의 뒤에 코 수를 밀었습니다,. 38는 붐과 만을 위한 아무 방도 남겨두지 않았습니다) 그리고 nose_chisel_fighter
  (떨어지는 끌), 엔진 [ 2, 2] (선미의 맞은편에 2개의 큰 분사구), 호박색 등대, 낮은 긴 canopy_visor (구조
  페인트 건메탈), boom_fighter = 앞면에 gatling + 로켓 포드, bay_fighter, 팁 sight_red, 붐해야합니다 _ +
  bay_ + sight_, 표시 number_at 상단 + 집계. 8 + 악센트 밴드 ([. 24,. 36], 폭. 08, 기울기 -20), 스타일 진정과 조리법
  "거친"/"기계". 1 (역할은 사양에 전달; LOOKS 무법자. 35 /. 35는 4200 위에 넣어 - 트라이 예산), 코르벳 9-12 (bridge_small 낮고 긴: 깔때기로 읽히는 키 큰 것; 크기 2.1에 1개의 F 0 포탑 또는 railgun; 팔, 끝 무기 크기. 6)의 frigate
  12-18, 전송 18-28 (앵커 '홀드'에화물 = F0/base/R0, 승무원에 bridge_cab F 2, 후미에 터렛 50% R 2; hull_barge: 승무원 F 1, 캐리어 28-40 (F 0 갑판, 격납고)
  베이 '베이', 드라이브 블록에 명령), 전함 60-80 (함대에서 가장 큰; 30-45 때까지 2026-12-19, 소유자가 요청했을 때
  더 큰 전함: 조리법 "크기"혼자, 같은 모양, 무기 및 tris, far_m 595-645 -> 1085-1155 m; 현장 테스트
  아래는 옛 크기로 실행되었다; 주권 전함 및 순양함 (2026-12-20까지 하나의 선체, 모든 배) 목록
  hull_sovereign_blade / prow_lance 두번와 hull_sovereign_blade_long (더 긴 정면, 동일한 폭: 넓게 1.15에
  전함의 후광 나셀 통과. 선체의 십자가와 균형의 7 그것을 재건) / _broad, prow_lance_long / _short,
  전함 드라이브 nacelle_halo_out (pylon. 36) / _aft (shift_x -. 55), 순양함 드라이브 arm_sponson_swept / _long),
  순양함 20-30 (단계 5: 프리깃과 전함 사이;
  기초에 낮은 bridge_cruiser/bridge_ridge, 포탑 고정되는 크기 1.8의 '둘째로' (선체 닻, F1/F2) laser/missile/railgun,
  aft 포탑 (미사일 포드 없음: 다리 뒤에 고정 된 무기가 차단됩니다), '드라이브'arm_sponson + 윙팁 나셀 또는
  nacelle_heavy 21; hull_stepped는 R 0에 드라이브를 매핑, 화물선 40-60 (단계 5: 승무원 블록, 2-4화물 모듈
  얇은 벌거벗은 등뼈에 의해 결합하는 (. 5 x. 5, 똑바른 파악 세그먼트를 가진. 2 간격), 작은 대원 및 큰 드라이브 구획은 밖으로 확 타올랐습니다;
  선체 앵커 hold/crew/drive; cargo_tank_ring /_ring 8, cargo_pod_ring 또는 cargo_sphere 모든 홀드 (소유자: 선체
  콘테이너, 그 후에 콘테이너 더미를 가진 단위는 화물선으로, 읽지 않았습니다), nacelle_heavy 반경. 균형을 가진 25
  NAC 크로스. 8, nacelle 그것을했다 때 드라이브 블록에 벨트; 호박색 비콘 (레시피 "비콘").
  단계 7 (프리깃과 순양함 사이, 그리고 민간 선박): 구축함 16-22 (기지의 낮은 다리, 포탑 세트 크기 1.6,
  'second' torpedo_tubes (미사일, "launcher": "torpedo": weapons._torpedo, 두 개의 긴 튜브) 또는 missile_pod (항상:
  . 9 기본 팩의 세 가지 놓친), 후미 터렛 85% 크기 1.4, '드라이브'70%: 드라이브 블록을 포옹하는 나셀
  (pylon. 04) 3의 2, 그렇지 않으면 arm_stub (짧은 두꺼운 팔) + wingtip nacelle; 30% 없음 (보통 바늘): 때까지
  정제 항상 팔 포드, 모든 구축함은 작은 순양함 (튜닝 포크)로 읽기, 선체 구축함, 레이피어
  (긴 얇은 활, 넓은 드라이브), forecastle (상승된 활 구획: 앞 F 1), 칼 (넓은 편평한 잎); 없는 accent_zones
  nacelles (큰 포드 앞면은 큰 패치로 읽습니다); keel_dorsal (정리 2: 얇은 선체에서 돛대로 읽거나
  꼬리 탄미익); 표 DD-), 광부 20-32
  (drill_head / drill_long on 'tip' (nose_mount: 드릴이 평평한 얼굴에 앉도록 짧은 일반 블록), ore_hopper (_deep)
  보류 F0/base/R0에 bridge_cab 승무원 R 2에 터렛 35% '가드'에 1 카운트 (헤드 블록 F 2; 승무원 세그먼트는
  택시: 세그먼트 당 1개의 최고 부분), 드라이브에 nacelle_heavy 35%/벨트 40%, ‘머리’에 mining_arm 50% (F 2; 준설선 F 1)
  'cutter' 팁에 cutter_head을 사용 (정리 2: arm_*으로 명명되지 않음, 레시피의 must-not은 'arm_'을 금지함); 선체
  광부, 준설 (큰 선미 타워, 그 머리는 직선 블록 F 1 + 짧은 테이퍼 F 2입니다, 그래서 팔과 가드 터렛 앉아
  편평한 측에: 오래된 가늘게 한 머리에 팔은 얇은 스트럿으로 읽었습니다), 의장
  (넓은 머리에 짧은 줄기); 호박색 신호등, 표 MN-/OR-의 위험. 4; 겨자, 녹 갈색을 착색하십시오 (무딘 빨강이었습니다
  그것은 무법자 헝겊 조각의 밑에 분홍색을 읽었습니다), 회색, 올리브 갈색; nacelles 없는 accent_zones).
  선체 가족 (단계 6, JSON 만 해당): 실루엣 오래된 '코에 테이퍼 긴 상자'가 부족 선체: 델타, 붐,
  망치의 대가리, 잎, broadstern, 걸이, 다이아몬드, twinblock, carrier_twin, carrier_stepped의 밴의 미는 사람, 모루 (전투
  세 번째 가족: 메인 총을 들고 넓은 낮은 머리). nose_chisel. 선체의 "앵커"도 일반 세그먼트를 다시 매핑 할 수 있습니다.
  이름 (hull_boom "F 0 ": "F 3 " 앞 포드에 캐노피를 둔다) 또는 [] (hull_broadstern "R 1 ": [])와 함께 슬롯을 놓습니다.
  세그먼트 당 하나의 상단 부분 (bridge/turret/deck/command: 가장 큰 상단면), 그래서 명령 블록을 들고 블록과
  두 개의 선이 있는 선().hull_carrier_twin, hull_carrier_stepped, hull_pusher).
- shipkit/balance.py: 새로운 변형 시드를 가진 함선을 재생성합니다. 어떤 부분이 비례하지 않을 때, 무기가 차단됩니다.
  그것은 램프가 있지만 nav 쌍 (unlit: design_system 체크리스트 5)이 없거나 무겁습니다: game_tris (게임 프로필의 베벨이있는 LOD0 트리는 프로필 빌드, 선체 + 포탑 + 마크;
  레시피의 "tris" [하한, 예산]을 기준으로 GLB의 삼각형 수를 확인합니다(design_system/tokens/silhouettes.json의 game_lod0_tris_target).
  배의 무게는 늘 무겁지만 결코 무겁지 않다. 수표는 TRIES ('예산 초과') 이후에 여전히 무거운 배를 실패하고 그 계산
  낮은 끝 ('세 가지 대상 아래': 150의 22, 대부분 5-6 k의 60-80 m 전함, 유지: 예산은
  천장). 그것은 Corsair frigates/transports (기계 + 거친 판 전에: Corsair 전송의 판
  2.4 k tris, a vanguard's. 3 k); fleet.json balance.heavy, balance.unlit (체크: '네이비 램프 없음').
- shipkit/weapons.py, arcs.py: 무기 메시 + 소켓; BVH 광선에 의하여 발사 아크 매 5 정도. 회전 총
  (대포, 레이저): 키트 조각 태그 머리 (주거) / 총 (배럴) 얼굴 레이어 'turret'에 (2 t +1 / 2 t +2), 반지 유지;
  res['turrets'] = 소켓 인덱스, 무기, 위, 요 포인트(주거 피트), 피치 포인트(주거 센터).
  mount(..., H, skip): rmin = max(fy *. 2, H *. 16); raised() 는 더 큰 선체 또는
  '건너 뛰기'를 무시한 이전 터렛 (초화): 브리지 포인트와 모든 터렛 부품이 뒷면에 장착되었습니다.
  이 것 (shipspec 'mounted': 제품 이름 -> 얼굴 x). 총선에 출마한 후보가 당선되자,
  그 배럴을 계산 (버텍스 X에 의해) 키가 큰 열에 앞서 총을 서; 총은 지금 배럴 아래에 앉아
  뒤에 하나는 아크 0을 읽고 균형은 배를 재건합니다. 전함의 앵커는 superfiring을 방지: 각 상단 포탑 슬롯
  앞이나 뒤나 앞이나 앞이나 뒤가 보이지 않는
  모양: Kit.block (더 작은 정상을 가진 상자: 경사진 주거), Kit.tube 축선 x/y/z의 숨겨지은 배럴 끝을 위한 caps=False.
  대포: 사면 주거. 28 -. 8 r의 포이 (축 y) + 둥근 배럴 (소매, 관, 브레이크); 레이저: 판 + 뺨, 드럼,
  축전기, 소매, 배럴, 놀 반지. 소켓 아래에있는 모든 회전 부분을 유지 (대포. 85 r, 레이저. 8 r): 아크 광선
  거기에서 시작하여 지오메트리 내부에서 시작하는 경우 0을 읽으십시오. 조각은 y에서 대칭을 유지합니다 (배 포탑은 z에서 미러링됩니다).
  미사일 "실행기": "torpedo"(_torpedo, 구축함): 튜브 [ 0] 긴 튜브 (3.4 r, 기껏해야. 얼굴의 9)
  안장, breech 블록, 클램프 밴드, 어두운 총구 반지와 각 입에 어뢰 코; 코 앞에 소켓.
  짧은 튜브 (_missile)의 박스형 포드는 몇 미터 떨어진 곳에서 작은 상자로 읽습니다.
  세력별 무기는 w['look']으로 구분합니다. 시제품에서 쓰는 수치는 design_system/tokens/weapons.json에 있습니다. rail_cannon
  (_ rail_cannon의 전위 포탑: 편들어진 주거, 빛나는 코일을 가진 한 쌍이 된 가로장 배럴), 회전하는 (_rotary, corsair
  gatling: 상자 하우징, 뒤쪽을 가로 지르는 탄약 드럼은 y, 6 배럴 클러스터를 중심으로합니다. 수의사 SIDES ['ring']:
  '브레이크'는 2 레벨을 가지고 있으며 d >= 2에서 IndexError, 로켓 (_rocket, 짧은 튜브의 corsair 고정 포드),
  미사일 발사기 'vls'(_vls, 뱅가드 플러시 해치 블록), prism_beam (고정, prow_lance의 소켓; 의 메쉬 없음
  본인의) Corsair 대포 주거는 방패 판을 나릅니다; 주권 반지는 손질입니다 (_ ring_mat). 선회: 대포,
  레이저, rail_cannon, 회전 (PIVOTS; 부품의 "고정 된": 진정한 마운트는 Corsair 전투기의 붐 걸링);
  FIXED railgun, 미사일, 로켓, prism_beam; 역할. FIXED_AHEAD (레일 건,
  prism_beam) 앞으로 가기 포탑 앞서 스왑 (fixed_forward).
- shipkit/paint.py: 8 물자 (캐노피 유리, 그 후에 램프 렌즈 LIGHTS, 그 후에 TRIM: 군주 금, 금속. 8, 거친. 위에 3,
  hull_base.png의 먼 메시의 선체 물자에서 손질 부속을 가진 배에 1개의 끌기 외침; 방법을 타전하는 공유한 기와 짜임새 glTF
  수출상은 그(것)들을 읽습니다; hull_lights 방출 WINDOWS 4, 빛 LAMP_GLOW 8, KHR_materials_emissive_strength) 및 페인트:
  코너 색상 속성 '색상' (-> COLOR_0, 기본 색상 곱셈) = 부분당 hull/belly/gunmetal/dark/accent + 면당
  그리고 shipspec.build 으로 설정된 부분별 톤; export 에서 AO (BVH rays, 32 Fibonacci dirs) 로 occlusion() 을 곱합니다.
  FACTIONS (spec 보기에 의하여): 색깔 hull/upper/belly/metal (+ 손질), 악센트, 놀 (exhaust_burn/glow_disc 방출 색깔,
  paint.materials), 찡그림, 헝겊 조각 + patch_share의 cargo/tanks 명부; faction_colors ()는 spec를 '색깔' 채웁니다 (roles.py, 악센트
  ). COLOR_0 선형이고 텍스처를 곱하므로 design_system의 sRGB 토큰 번호
  너무 가벼운 읽기: 선봉 선체 l. 27, 상단. 44는 눈으로 선택되었습니다 (. 33 /. 8는 주권처럼 흰색으로 읽습니다).
  Corsair 선체 l. 17의 아랫배. 11의 금속. 3 (더 가볍습니다: 그것의 루마를 뱅가드, 109-117 v 120-146도 일치하는 만듭니다;
  이제 85-95: 어두운 흑연). Corsair glow [. 042,. 505]: 토큰의 선형 값 (2026-12-20까지 sRGB HLS,
  흰색-노란색 Godot). 구리와 억양은 토큰의 sRGB HLS를 유지합니다: 선형 값은 진한 빨간색 갈색과 빨간색을 읽습니다.
  Godot (호환성, Filmic)에서, 개념 (closeup.py의 AgX 쇼에서 것과 같이 타자가 쳐진 그들은 주황색 구리로 싸고 점화했습니다
  그들 황갈색과 복숭아: 판사 색상에 Godot). FINISH paint.materials (색깔, 보기)를 위한 (보기에 의하여): 금속 hull/hull_lights
  소밀 요인 (전위. 2/1 광택이 없는 티타늄, corsair. 32/1는 흑연, 주권자를 위조했습니다. 08/. 48 공단 세라믹,
  없음. 15/1), 캐노피 유리 색조, 트림 metal/rough (주권 금. 85 /. 24), '착용' (코르세어: _worn 텍스처). hull_dark 배의 얼굴 (안)
  총, 훈련) 배 흑요석 (콜 솔기, 베이 구덩이), 다른 기본 색상 X를. 35 (총 X. 75).
  당 얼굴 음색 TONE (정규병. 025의 무법자. 065의 군주. 015, 아무도. 04); 무법자: 선체 l/s x 때를 (. 92,. 85),
  patch_share (. 12) 열쇠로 잠그는 파벌의 헝겊 조각 색깔의 한에서 보통 M.hull 얼굴의 (총, 벨트, 화물, 악센트 아닙니다)
  by signed y (미리 보지 않음); 색이 '배'가없는 무법자 사양 (파벌 전에 만들어짐)은 GRIME / PATCH를 유지합니다.
  화물 색상: 컨테이너당 sample(faction 'cargo' 또는 CARGO, 3), '#tank' cargo[ 0]; '#pod' (보유) 선박당 TANKS 컬러 1개(쿨 톤:
  따뜻한 것들은 빵으로 읽습니다); 덩어리 당 '#ore' (호퍼) 배의 ORE pair (스트림 f'{seed} ore'). 드릴 헤드
  ('drl@', '#ring'이 아님) 포금; 커터 포드 ('cut@') 선체. 램프 하우징 ('lgt@') 포금, 렌즈 흰색 페인트 (UV의 색상), 없음 AO.
  표하기: 물자 빛 = decals.png (아틀라스, RGBA: 알파 -> 알파, 이렇게 glTF alphaMode BLEND와 PNG; 까지 2026-12
  alpha -> Math ROUND -> MASK: 계단을 밟은 글자를 가까이서 작은 조각으로 나눕니다.
  명확한 texels의 밑에, 그래서 혼합 그리고 mips는 아무 가장자리도 어둡게 하지 않습니다) + decals_emit.png (램프 세포 전용); 에서 LAMP_UV decals.json. mark_colors (stream f'{seed} marks'): 정규 숫자
  선체 가벼움 (INK, 선체 색조)에 대한 잉크 light/dark, 악센트 (50%이 눈에 띄는 경우) 기타 잉크; 무법자
  OUTLAW_INK의 각 것; 선체로 잉크 30%를 레테르를 붙이십시오; 위험 백색. occlusion(): decals는 아무것도 포함하지 않고 가져옴 AO.
  Sovereign 선체 수는 HLS 가벼움 >=를 가진 선체에 SOVEREIGN_NUMBER_INK (palette.json ink_dark_hls)를 사용합니다. 5.
  mrk@num의 음의 데칼 IDs만이 텍스트입니다. 기호, 크레스트 및 라인을 원래 잉크에 보관하십시오.
  geometry/markings.py 나셀(nacelles)을 지나는 넓은 시야를 확인하세요. 컴퓨팅 후 사이드 번호 변환 적용
  Decimate 입력을 안정적으로 유지하기 위해 shipspec.build의 표면 센터. 양쪽에 tests/test_paint.py이 있습니다.
- shipkit/validation/mesh.py glTF 내보내기 직전에 Blender 의 메쉬 유효성 검사를 실행합니다. 구운 선체 LOD과 FAR
  메쉬는 중복된 면이나 가장자리를 잃을 수 있습니다. 꼭짓점 위치, 고유 루프, 에지 및 생존 비교 winding/material
  쌍. [사설] [사설] ‘조선일보’에 보도하라 tests/test_export_mesh.py 및 테스트 tests/check_far.gd.
  자료와 렌더링 세계는 기본 노드 트리를 사용합니다. bpy 5.3.1. 더 이상 사용되지 않는 use_nodes 스위치를 피하십시오.
- shipkit/export.py: bake bevel, split_turrets ('turret' 속성에 의한 head/gun 메쉬, 나란히 미러링된 복사본), AO, box UV (TILE_M = 4 m 당 하나의 타일),
  smooth_round (베이크 후: set_sharp_from_angle 50 deg, ROUND 부품 '#pod'/ '#tank'및 램프의 use_smooth
  혼자 'lgt@': set_sharp_from_angle 모든 얼굴을 부드럽게 (Smooth) Blender 4.1 +) 까지 2026-12 전화 후 use_smooth,
  그것은 베벨과 모따기 및 LOD 레벨 80-100%에 걸쳐 전체 선박을 부드럽게 왼쪽 부드러운: 음영은 각 점프 LOD
  스위치), round_uv (box_uv 후: 선박 u = x, v = 아크 자신의 축 라운드, 섬 당 발견
  y-z에서 옆면의 normals meet; 끝 n.x | >. 7 상자 유지 UV),
  lamp_uv (decals.png 자신의 색상의 셀에 렌즈: y + com, 선미 흰색, 비콘 사양 '비콘'의 측면에 의해 NAV;
  'brg@' hull_lights 면은 v에서 파노라마 행 페인트로 이동했습니다. WINDOW_ROW), 미터로 스케일, 소켓 (엔진,
  무기, lights_of: socket_light_N)의 LOD 메시 (make_lods: 선체
  decimated, 포탑 조각 재건; 미터로 오류), 파 메쉬 (make_far, 협약 참조), 충돌, GLB + fleet.json.
  표시: decal_uv(속성 이동 전)은 _frame의 위치에 따라 각 데칼 섬을 셀 위로 확장합니다.
  (세포 90 deg, 상단 얼굴에 걸쳐 놓여 라벨 add_labels 같은 모양의 섬: 프레임에서
  같은 방식으로, (v, -u); 2026-12까지, 약 절반의 라벨과 위험 스트립이 4-16 x에 스쿼시되었습니다.
  기본 개체 (데칼 얼굴, sub_mesh 없는 배)는 make_lods / make_far 데시 메이트 및 측정입니다 (base=)
  그리고 충돌 선체; 다음 LOD0의 데칼 포인트는 decal_lift로 이동 (D 1) = 2 D 1 ^ 2 / (. 05 * 2 ^ 24) (d 1 = LOD1 오류)
  x PX_PER_RAD: 24 - 비트 깊이, 근처. 05 m; Godot 호환성의 반전 z (GEQUAL)는 D24 unorm에서 아무것도 얻지 못합니다.)
  2 음... 길이의 3% (DECAL_ *). mark_lods (make_far 이후: 먼 메쉬가 없음) 레벨에 표시를 넣습니다.
  (2026-12 LOD0 만 가질 때까지: 3-21 px 키, 63는 LOD1 스위치에서 사라졌습니다.) decal_groups
  (한쪽에 하나의 섬, 또는 텍스트 라인), 동안 레벨 k에 보관 >= MARK_LOD [ 0] (2) 시작시 px err[k] x
  PX_PER_RAD; 그것의 정상의 아래 광선 (조각 당 5 x 5, 그것의 부속의 뒤에의 밑에 가는: 천장) 플러스
  그 위에 레벨의 포인트는 decimated 도금을 찾습니다. 리프트 = 상단 + 2 단계 (레벨 끝, MARK_LOD [ 1] = 3 px
  거리), 그렇지 않으면 (수준의 끝에 1 단계) 가장 떠있을 수 있습니다, MARK_LOD [ 2] = 4 PX는 레벨의 시작에서
  가장 낮은 지점(장갑판이 있는 ultra LOD1은 광선의 4분의 1이 더 낮은 높이. 가장 낮은 지점이 판 사이 틈의 바닥이라
  65 px 문장이 53 m에서 사라졌습니다); 광선이 놓친 경우 그 수준에서 떨어 뜨리거나, 레벨의 표면 아래에서 시작하거나, 맞지 않습니다.
  레벨의 '빛'표면 아래에 남아 LOD0 s (가장 작은 것부터 시작) Godot 보다 짧지 않은 레벨 리스트를 거부한다.
  서페이스의 소유). 유지 된 레벨은 구운 (new_from_object)과 들어 올린 데칼 얼굴이 추가됩니다. 기본 팩: 표시
  중앙값 1.25의 PX에서 사라 (3.9이었다), 최대 3.5 (21.4이었다; 안녕 62.8); +0.8% LOD1 -3 트리스 (안녕하세요 +0.3%).
  fleet.json 'markings' {number, 엠블럼, 스타일, built, tris, offset_m, items, lods: [kept, tris, highest lift] 단위당 표시
  level}; 각 레벨의 'lights' tris >= 표시와 < LOD0 's를 확인합니다. 아크. lamp_faces 'mrk@' 도 건너 니다.
  shipkit/glb.py: GLB을 재작성한다. (off_scene: 우주선의 변환으로 멀리 떨어진 노드; LOD 노드 ->
  MSFT_lod 노드당, COLOR_0 floats -> Normalized RGBA bytes, images -> textures/)를 읽어서 검증한다.
- shipkit/closeup.py, geometry/ultra.py: 시험 중인 'ultra' 프로필입니다(2026-12, 사용자 요청. profiles.py의 'detail': 'ultra').
  --profile both에는 들어가지 않습니다. 이름은 하나이고 함종에 따라 방식이 둘입니다(2026-12-25 사용자 결정.
  closeup.armoured: 레시피 size[0] >= PLATED_M 28). 항공모함, 화물선, 전함은 선체 전체에 장갑판을 깝니다(finish_cells).
  나머지 일곱 함종은 선체를 그대로 두고('sites') 오목한 곳, 포탑, 엔진, 조종석만 꾸민 뒤 소품 몇 개를 얹습니다
  (Dresser.props: 앞뒤 분사구, 이어서 환기구·해치·정비 상자). 소품 크기는 S / STYLE size라서 세력마다 같습니다.
  seat()는 좁은 면에서 0.4배까지 줄이고, 들어갈 자리가 없는 소품은 다른 종류로 바꿉니다.
  export_fleet은 hi 과정을 그대로 실행하고, closeup이 그 앞에 두 단계를 붙입니다.
  LOD0은 모든 판·환기구·배관과 판이 없는 모서리의 모따기(BEVEL: 장갑 3단, 매끈한 선체 2단), LOD1은 모따기와 작은 부품을 뺀 같은 형상, LOD2는 hi 메시이고
  그 뒤는 hi의 단계입니다. 포탑 머리와 포신도 같습니다. prepare()는 balance 직후에 spec 'round'(ROUND: 장갑 4, 매끈한 선체 3)로 배를 다시 짓고
  (geometry.mesh.ROUND: revolve, 관, 등의 변 수. 빌드마다 되돌림) 소켓이 hi와 같은지 확인합니다. ultra.flatten은 휜 면을
  삼각형으로 나누어 판과 구운 메시를 맞춥니다. Dresser.layout은 판이 덮인 면에 닿는 모서리와 꼭짓점에서 모따기를 뺍니다.
  그렇게 하지 않으면 0.4 m 가시가 생깁니다. 이어서 dress, 배열 AO(Soup.occlude, 유리는 그늘을 만들지 않음)를 실행하고
  보통 배를 다시 짓습니다(reset_scene이 모두 지우기 때문입니다).
  round_spec: 둥근 배는 원래 배의 중심(spec 'origin')에 맞춰 짓습니다. paint.paint가 면의 자리로 수리 자국과 색조를 정하므로,
  제 중심으로 지으면 커세어 전함 면적의 31%가 LOD2로 바뀔 때 다시 칠해졌습니다.
  --wear: _wear가 모따기한 hi 메시의 마모를 가져오고 _lend가 둥근 배에 옮깁니다(weather()를 따로 쓰면 다른 판과 모서리를 골라
  선체의 11%가 닳았다가 LOD2에서 1%가 됩니다). _touching: 장식이 회전 범위 안에서 다른 포탑에 닿는 포탑(커세어 cruiser_02)은
  장식을 뺍니다. quality는 LOD1을 모따기 없는 둥근 배와 비교합니다(assembly.inspect). apply()는 make_far 뒤에 단계와 오차(COCKPIT, THROAT 제외),
  판 위로 옮긴 마킹, 먼 배 오차를 처리합니다. 충돌, 소켓, 사격 범위, 먼 배 메시는 hi의 것입니다. 같은 씨앗은 바이트까지 같습니다.
  STYLE(모습별)의 'mix'는 큰·중간·작은 판 구역의 비율입니다. 작은 판은 어느 세력에도 쓰지 않습니다. 몰리면 벽돌처럼,
  커세어 전함에서는 'ㅁㅁ' 줄처럼 보입니다. cells()는 삼각형에 가까운 면을 긴 쪽으로만 가로질러 자릅니다. 두 방향으로
  자르면 긴 변을 따라 조각이 남습니다(면마다 삼각형 4개, 지금은 1.2개).
  Dresser.marked는 마킹 밑의 판을 평평하게 둡니다. 숫자 사이 틈이 판 중앙에 오면 놓치던 오류("33" 위의 분사구)는
  tests/test_ultra.py가 검사합니다. 텍스처는 closeup.textures가 make_textures.main(4096, 폴더)로 shipkit/textures/4096에
  한 번 그립니다(gitignore. 'done'에 make_textures.py의 해시를 적어 두고 바뀌면 다시 그립니다. 완성한 파일을 통째로 옮기므로
  여러 빌드를 함께 돌려도 됩니다). paint.MAPS가 TEX보다 우선합니다. JPEG 품질(92)은 export_jpeg_quality가 아니라
  export_image_quality로 정합니다. 전투기의 canopy는 BLEND(closeup.GLASS)이며 애드온이 'lights'처럼 보통 알파로 바꿉니다.
  그대로 두면 유리 그림자가 조종석을 어둡게 합니다. 시험(Godot 4.6.3, Compatibility): 10함종 x 3세력
  30척에서 검증기 오류 0, 가져오기 경고 0. 실제 GPU의 프레임 속도는 재지 않았습니다.
- shipkit/checks.py: role check 그리고 re-import check (GLB 의 인덱스 접근자에서 삼각수를 확인한다: Blender 의
  수입업자는 얼굴을 다른 얼굴에 두 배로 떨어 뜨립니다. Decimate가 만듭니다. 표시: alphaMode BLEND, 충분한 tris).
  check_roles 그러나 배의 무게는 배의 무게보다 더 무겁고, 배의 무게는 배의 무게보다 더 크다. ASYM_COM
  (. 12, design_system 04 '의 비대칭 균형 제한) 중앙 라인 ('lopped'; corsairs 도달. 097).
  profiles.py: game/hi(와 시험 중인 ultra) 설정, LOD 비율, 기본 역할, FACTIONS / LOOK_OF.
- shipkit/parts/*.jsonshipkit/roles/*.json: 키트 내용물입니다. 부품 종류 = JSON "종류" (없음 = 날개: arm_* 부품; 벨트 = 측면 갑옷; 드릴 = 광부의 활 드릴; 커터 = 광산 팔의 팁에 드릴; 화물 모양: 상자, 탱크, HOLDS, 호퍼). 레시피 "스타일" (선택 사항) = 방향 당 상세 표. 조리법에는 색상이 없습니다 (그림 FACTIONS
  있습니다.) "looks" {look: {share, any recipe keys}}: roles. recipe_for (이름, 모양)은 공유된 것 위에 look's 키를 놓습니다.
  그리고 "looks" 목록이 있는 슬롯만 유지한다; roles.shares (각각 디폴트 1); roles.look: 역할의 ship k
  (숫자 시드) 공유에 의해 차례대로 파벌 소요 (부드러운 가중치 라운드 로빈: _ 01 일반, _ 02 무법자, _ 03
  다른 씨앗은 f'{role} {seed} look'; balance에서 가져옵니다. build_role 기본 시드의 모습을 전달, 그래서
  keep it; ~을 유지하다 --look 오버라이드 (override) LOOK_OF: vanguard‐corsair‐sovereign, 디자인 시스템의 이름,
  또는 regular‐outlaw); fleet.json 'look' 과 'faction' (프로파일. FACTIONS: look -> vanguard/corsair/sovereign, None for
  스펙이 없는 경우). 교리 (design_system 토큰):
  선봉 레일 포탑, VLS의 척추 railgun; 해적 cannon/twin mains/rotary/rocket/torpedo; 금에 주권 레이저
  링과 프리즘 빔을 사용합니다. 커세어 전투기는 design_system/references/type2_corsair_fighter.jpg가 기준입니다(2026-12-20,
  그 전에, 두 참조의 작성 된 병합 사양: 스타 보드 gatling + 붐의 전면에 로켓 포드, 포트 트 러 스
  a를 가진 선체 (정면에 구체, 큰 호박색 핵심, 뒤에 구리 판금, 키 큰 선미 구획)로 놓이는 감금소
  그것의 밑에 cowled 관 포드는, 어두운 닫집, 활의 밑에 빨간 광경, 코 끝의 뒤에 2개의 점화한 주황색 밴드를 짜맞췄습니다,
  노즈 탑의 숫자 (오프 화이트: mark_colors, 밴드가있는 배; 컨셉으로 전면에서 읽기
  ' 44 ': plan_marks는 반 라운드 상단 번호의 프레임을 켜고 그 라인 '플립', 수출을 표시합니다. decal_uv 그렇게 매핑;
  _frame alone reads from behind), 코의 옆쪽에 있는 탤리 마크. Corsair 유리 (페인트 FINISH)는 토큰의
  선형 값 (. 0039 /. 0031 /. 0023): 입력 (. 05 /. 04 /. 03)은 해치와 같은 갈색 패널로 읽습니다. 전위 및
  주권 유리는 입력으로 유지 (Godot의 눈물과 금 유리, 자신의 개념에서와 같이). hull_boom: nav 램프가 장착되어 있지 않습니다 (붐과 베이가 측면을 덮음).
  그것을 사용하십시오.
- shipkit/textures: hull_normal, hull_base (_worn), hull_lights_base (_worn), hull_mr, hull_windows_emit, hull.json 제작
  textures/make_textures.py (committed, rerun only to change them): hull_lights_diffuse는 원래의 기능을 다시 실행합니다.
  generator의, 단지 그것의 자신의 사용되지 않는을 위해 create_materials). layout(): 창 갑판 당 패널 한 줄 (1 m, 솔기
  갑판 사이), 패널. u (줄 당 무작위 시작)를 따라서 4-2 m, 창 밴드 이상으로 잘린 30% (BAND
  . 36 -. 줄의 64), 송이 20%; 특징: 승강구, 환풍, 놀이쇠 줄, 접근 판, 정밀한 솔기 (~ 패널의 50%는, 결코 안으로
  밴드) 4096 px (1 mm)에서 높이 (12 mm V 솔기 3 mm 깊이, 1.2 mm 패널의 18% 자랑스럽게) -> 일반지도,
  평균 2명 2048. 패널. 955-1 음색 (10%는, 대체했습니다. 885 -. 925) 의 평균 MEAN. 82 (오래된 짜임새 처럼 밝은 연출합니다
  . 그것의 울퉁불퉁한, 기우는 정상을 가진 8877). 2026-12까지 정상 지도는 본래 발전기이었다: 부분적으로 덮기
  각 선체의 직사각형, 각 판 자체의 음색 (큰 배의 벽돌) 및 문자와 같은 삽입물 (' ', ' ').
  wear(): corsair 변형 (페인트. FINISH 'worn': 선체, hull_lights, hull_dark, 트림), 동일한 normal/mr: 솔기 얼룩,
  seams/slots (줄기), 블로치, 솔기 떨어져 치핑 페인트, 스크래치, 6% 교체 누출에서 아래로 실행 어두운
  패널 (12% 및 넓은 솔기 헤일로와 함께 해적 전함의 1 m 행이 벽돌로 읽혀짐). hull.json far_uv
  (내보내기. FAR_UV): 두 창 짜임새 전부에 있는 평균에 편평한 패널 점 편평하 소밀 FAR_ROUGH (. 6: a
  shinier. 51 포인트, 착용 된 텍스처가 변경되면 선택되어 Godot 메쉬가 5/255을 더 어둡게 읽습니다.
  windows(): DECKS = 4 m 타일당 4 행 (1 m
  떨어져: 표준, 둥근, LONG 파노라마, 호리호리한), 점화하는의 방 (~ 75%, warm/white/cool/amber LIGHT) 및 어두운 창, 씨
  33 (Light Row에서 넘어옴) textures/make_decals.py (make_textures 그것을 부르십시오): decals.png (2048 RGBA 지도책), decals_emit
  (512, 램프 세포), decals.json (UV 상자로 세포, v 높은 쪽으로): 램프 칸(빨강, 초록, 흰색, 호박색), 위험 빗금, 단색 칸은
  아래쪽 한 줄에 두고 다른 모든 칸과 make_decals.GAP(128 px)만큼 떨어뜨립니다. 아틀라스 가장자리를 돌아 이어지는 쪽도 같습니다(마킹은
  칸의 맨 끝까지 매핑됩니다. 2026-12-25 이전에는 램프 칸이 숫자 0-2, navy.0, 가장자리를 돌아 navy.6과 맞닿아 그 테두리가 초록, 호박색,
  빨강으로 빛났고, 위험 빗금은 낡은 라벨에 줄을 그었습니다. tests/test_finish.py), 스텐실
  글리프 0-9 A-Z - (4 x 6 그리드의 8각형 펜, 깨끗하고 마모 된 행), 엠블럼 해군. 0-7 / 무법자. 0-5 (착용),
  레이블 0-7 (깨끗한, 착용), Hazard(_worn) (U를 따라 타일), tally, solid; wear(): 노이즈 홀 + 스크래치.
- godot/addons/shipkit: msft_lod_gltf.gd (GLTFDocumentExtension, 모든 glTF에 대해 사전 비행 OK)는 오프 장면을 유지합니다. LOD
  노드 메타데이터로 메쉬하고, 엑스트라 far_node / far_m와 노드에 대한 멀리 ImporterMesh, 그 거리와 자신의
  MSFT_lod 레벨 (메타 _ shipkit_far).
  ship_import.gd (EditorScenePostImportPlugin), 자신의 배 노드가 가지고있는 파일에 대한 extras.shipkit:
  _ pre_process (Godot 만든 후 -convcolonly StaticBody3D, 그림자 메쉬 / LODs) 전에 + Y에 대한 모든 것을 돌립니다.
  (가져오기 옵션 shipkit/forward: -Z 기본값, +Z, +X = 꺼짐): ImporterMesh 데이터 (지우기 + 다시 추가), 유지된 LOD 메쉬,
  ConvexPolygonShape3D 점과 모든 노드는 T -> R*T*R^ -1을 변환한다(따라서 소켓의 old +X는 -Z이다).
  _ post_process: LODs (모든 MSFT_lod 파일) - 각 표면에 LOD 꼭짓점을 추가하고 레벨당 하나의 인덱스 목록을 설정합니다.
  lod_error_m에 의해 키됨 (Godot의 generate_lods이 LODs를 지우기 때문에 두 단계); 루트 유형이 만들어진 경우
  루트 a CollisionObject3D, StaticBody3D의 모양을 루트 바로 아래로 이동하고 StaticBody3D.
  _decals (shipkit 파일): Godot은 glTF BLEND을 TRANSPARENCY_ALPHA_DEPTH_PRE_PASS (gltf_document.cpp)로 가져옵니다.
  depth/opaque에 있는 '빛' 표면은 너무 (배 당 +1 끌기)와 전사술 (도금 떨어져 드는) 주물 통과합니다
  shadows; the add-on sets that material (resource_name 'lights', no resource_path: 사용자가 교환한 자료가 아닌,
  여전히 ALPHA_DEPTH_PRE_PASS) TRANSPARENCY_ALPHA (알파 패스 만, 그림자 없음) 및 render_priority MIN: 먼저 그려짐
  투명한 것들 중 (약탈은 불투명 한 선체에 놓여 있으므로 앞면의 모든 것이 플레어 후에 나옵니다).
  plugin.gd에서 두 항목을 모두 등록하고 공유 텍스처의 밉맵을 켭니다. 알려진 문제를 참고하세요.
  _ with_lods은 그림자 메쉬 (용접 된 위치, 동일한 LOD 키)도 다시 작성합니다. 렌더러는 메쉬의 레벨을 선택합니다.
  그리고 섀도 메쉬에서 그 인덱스를 그립니다, 그래서 Godot의 자신의 섀도 메쉬 (자신의 수준, 종종 없음) 충돌
  먼 배의 그림자가 그려지면 호환성 렌더러 (범위 밖).
  Far mesh: _turn turn it and its levels; _walk (선박의 아이들을 따라 걷다) builds it with _ with_lods (그림자 메쉬 경우
  배에는 것이 있습니다; ImporterMesh. create_shadow_mesh는 원본에 드러내지 않습니다), 배 메시의 지상 물자를 가지고 갑니다
  이름으로 MeshInstance3D <ship> _ FAR을 배 옆에 추가합니다 (동일한 변형, cast_shadow /layers/gi_mode).
  visibility_range_begin = far_m * 가져오기 옵션 shipkit/far_distance(기본값 1, 0 = 없음), begin_margin 5%(포함)
  마진을 페이드 오프 히스테리시스입니다: 1.05에서, 0.95에서, 그리고 (전체)에 우주선의 visibility_parent를 설정
  서브트리, 포탑 포함, 뒤에 숨음; 렌더러는 부모를 한 번 평가하므로, 함께 배와 멀리 뒤집기).
- godot/examples/turret_aim.gd: example 노드 (부가 기능의 일부가 아님): 추가, 회전으로 포탑을 찾습니다. heads/guns
  target/aim_at 향해 () 속도와 피치 제한, 소켓의 아크 외부 휴식, sockets_on_target (). 피치는
  피치 축선의 위 소켓의 고도를 위해 해결하는; `forward`는 수입품 선택권과 일치해야 합니다 shipkit/forward.
- godot/examples/ship_lights.gd: 선 노드 옆의 Node3D 예 (그것 아래, 먼 스위치는 조명을 숨길 것):
  배 당 사진기 직면 quads의 1개의 MultiMesh (1개의 끌기 외침), 인스턴스 색깔 = 여분 색깔, 관례 = 눈 깜짝할 사이
  [주기, 켜짐, 상] + 방향 플래그; 쉐이더가 TIME에서 깜박이고 플레어를 유지합니다. > = min_px, nav/stern 램프 페이드
  앞면을 마주보고 선체 앞에 blend_add을 추가합니다. Godot 4.6.3 호환성 테스트: 8 배송, +1 무승부 호출 각각.
- godot/benchmark (project.godot, bench.tscn, bench.gd): 소유자의 장치에 대한 프레임 벤치 마크. `shipkit.py bench`
  (--pack가있는 bpy 없음) 복사, 추가 기능, ship_lights.gd 및 게임 팩 (내장 또는 --pack가 제자리에 복사 됨)
  그래서 변경되지 않은 파일은 Godot의 가져 오기를 유지합니다. ships /.import 파일을 지우고 비 편집기 실행을 찾지 못했습니다.
  로더; 부가 기능도 그 자리에 복사됩니다. 삭제하면 Godot의.uid 파일이 손실됩니다.
  open) bench/ (가칭); --renderer은 두 rendering_method 라인을 다시 씁니다. 부가 기능이 활성화됨
  project.godot 첫 번째 가져오기에서 활성화되어 있습니다(확인됨: LODs, far meshes, mipmaps). bench.gd배 from
  ResourceLoader. list_directory (내보낸 작품), 종류 차례로 시드 지터 그리드 (셀 1.25 x 가장 긴, 몇 가지
  층), 멀리 떨어져 배 당 빛 = visibility_parent는 + 맑게 했다 _ FAR는 해방했다; 첫번째 각 통행의 측정되지 않은 투어
  (쉐이더 컴파일), far/mid/near (가장자리를 넘어 1200/300/100 m, 궤도) 및 내부 (두 층 사이);
  시간 프레임 시간. get_ticks_usec (부드러운 델타가 아님), GPU / CPU 렌더링 시간, draws/tris/objects 모니터.
  영어 UI 코드에 내장 (아니 글꼴이 필요), 복사 결과, 사용자: //shipkit_bench.txt; `-- --auto --count= --lights=
  --shadows= --far= --sky= --msaa= --seconds= --warmup= --out= --shots=` 에 대한 스크립트 도망쳐 MSAA (VERSION 3): 메뉴 또는
  --msaa=0 / 2/4/8는 화면 라인에 표시된 시작시 뷰포트의 msaa_3d를 설정합니다(기본 해제). 여기서 테스트 (llvmpipe/lavapipe):
  호환성, 모바일, 100 배송으로 모두 완료됨; 첫 번째 시간에 몇 분 동안 지연 된 용암 파이프에 모바일
  () () () ()
  Space background (VERSION 2; 기본적으로 --sky=0 또는 메뉴: 일반 배경에서 꺼짐): godot/benchmark/backdrop
  (소유자의 선택, bodies_test.py 출력: 씨앗 shipkit -1 부드러운 하늘, 공간 색상, 태양 숨겨진; 진정 star/gas/
  terran/moon 스프라이트 16-512 px; 2.4 MB) 또는 `bench --backdrop DIR` (sky/ 또는 sky_nosun/+ bodys/). shipkit.py
  backdrop_files 아무것도 복사하기 전에 모든 파일을 검사; bench_backdrop 그들을 복사 (이전 배경 파일의 파일)
  이동) backdrop/sky_body.gd 및 skybox_faces.gdshader와.import 파일을 누락 된 곳에만 씁니다 (Godot이 채워집니다)
  uid, paths, deps): 하늘은 VRAM에 고품질 (BPTC / ASTC 4x4, 1 MB의 얼굴; 일반 S3TC / ETC2은 어둠을 어둡게합니다.
  별과 별과 bench.gd _ set_sky: load()를 통해 여섯 면의 스카이 셰이더
  (내보낸 게임에는 PNGs 이 없으며, 가져오기 후에도 PNGs가 삭제된 프로젝트), 하늘에서 주변
  . 45의 태양 색깔 = 백색에 params.json 별 색깔 절반, cam.far 400 km; bodies_shot.gd로 두는 몸 (BODIES,
  MOON). 태양은 두 가지 모드 (오른쪽에 낮은에서 별에서 온다: 오래된 (-38, -32) 태양은 패스에 별을 넣어;
  이제 행성은 far/mid에 표시, 스타와 빛에 mid/near). 여기서 확인 (50 배): 모든 3 렌더러
  하늘; 호환성은 +3 far/mid/near, VRAM 67 -> 91 MB를 그립니다. llvmpipe는 소프트웨어에서 BPTC을 디코딩하므로 프레임 시간
  여기서 하늘은 아무 의미가 없다.

- godot/prototype (계획 단계 8, 2026-12-19; `shipkit.py proto`: godot_project () 벤치와 공유, PROJECTS는 각각 나열
  프로젝트의 폴더와 예제; 폴더의 최상위.gd/.tscn/project.godot, turret_aim.gd, ship_lights.gd,
  배경과 게임 팩, 기본 --per-role 6, 그래서 모든 역할은 각 진영의 두 배를 가지고; 프로토 / gitignored): 함대 전투
  게임처럼 키트를 사용하며, 절대로 shipkit/ 또는 애드온을 건드리지 않습니다. main.gd 게임을 조정합니다.
  battle/formation.gd 양쪽 함대를 배치하십시오. UI/는 패널, 메뉴, HUD 및 라벨을 소유합니다. 비행 / 먼지와 소리를 소유합니다.
  sky_system.gd는 레이아웃에서 moon_host_kind와 moon_number를 할당합니다. 라벨 및 예약에 대 한 사용
  그림자 계산을 위한 블록 스프라이트 위성은 다른 동적 시스템에 블로커를 가질 수 없습니다.
  플레이어는 컴퓨터를 마주하고,
  각 파벌의 side_looks (메뉴 " ": MATCHUPS, 기본 뱅가드 + 주권 interleaved v 해적; CLI
  --player= / --enemy=는 vanguard/corsair/sovereign 또는 regular/outlaw를 가지고 갑니다; side_names 'Vanguard+Sovereign'/'Corsair' 에서
  요약 및 콘솔, 화면에 side_ko, 노드 이름 Player_/Enemy_ fleet.json role/look에서 (
  side's looks takes the other side's; 함선은 반대편을 취한다.
  먼저 무장 종류: carrier_03 4 팩에는 총이 없습니다. 측면 당 ROWS 1 (소형, 25) 또는 2 (대형, 50), 전면
  700 중간에서 m; 형성. even_sides ()은 함대의 균형을 잡습니다. 모든 무장한 배의 dps (x 배. LANDS)와 모든 배의 마력은 그 역할의 평균으로 설정된다.
  양측 (4 팩의 무법 선박은 더 많은 포탑을 운반합니다: AI v AI는 이전에 7의 8를 획득했습니다). LANDS 공유 = Share
  그것의 dps의 그것의 배는 약혼하는 동안 진짜로 거래하는 무기의 (1.2 x 범위 내의 표적), 종류와 산, 측정
  '무기'에 대한 검색 결과입니다. 총 적립 피해를 dmg / reload x의 합으로 나눕니다. w.up.
  고정 단계 매치업에 tests/profile_combat.gd을 사용하고 GLB 런처와 히트에 tests/check_missiles.gd를 사용하십시오.
  tests/profile_battle.gd을 렌더러와 함께 사용하여 고정 단계의 프레임 시간을 설정하고 명령 간에 호출을 그립니다.
  구경꾼과 시험 비행 전망. tests/profile_command.gd 명령을 프레임 단계로 분리합니다.
  tests/profile_endurance.gd가 반복 전투와 메뉴로 복귀할 때의 정리 상태를 검사합니다. docs/09_quality.md를 참고하세요.
  위상 19-5 보정 rail_cannon, 로터리 (터렛 및 고정), 로켓, prism_beam 및 어뢰는 별도로.
  표준 미사일과 VLS은 이전을 유지합니다. 41 계수. 이전 측정은 두 가지 모양을 사용했습니다. 첫번째 guess
  (. 4 /. 5 /. 9, 고정 = 터렛) 해군의 종류의 더 많은 운반 레이저와 고정 총을 과대 평가: 12의 해군 2-3;
  측정된, 24의 9 (측정하기 위하여 이용되지 않는 씨 13-24: 의 6 12). 왼쪽: 해군의 유일한 순양함 종류는 작은 짧은있다
  레이저 (순양함 피해 80 k v 115 k over 24); 무장한 함선이 없는 쪽은 패배한다 (그의 민간 함선은 포기한다).
  첫째로; 조정 1/60 s 단계 (STEP에서 게임 시간 (쉼, 속도); 누산기, 기껏해야 1 s 구조); a에 간격 강요
  10 Hz에서 그리드; 스크린 거리로 선택 (가져 오기의 StaticBody3D는 해제됩니다); --auto: 양쪽 AI, 카메라 투어
  (무장한 배의 중간 75%의 개관; 1.7 x 그것의 길이에 태양 측에서 배에 잘린 클로즈업, 그것의
  3 길이 내에서만 프레임 대상, 장비 우주선의 속도에 의해 이동: 그것은 그것의 목표에 용이성), --shots, 요약
  shots/damage 및 생존자와 함께. 동일한 --seed = 모든 프레임 속도, 속도, 렌더러 또는 카메라에서 동일한 전투
  (확인됨: 속도 8 및 3, 동일한 요약): 게임은 시드 스트림에서만 그립니다 (주요 RNG, 각 선박의, fx.rng;
  카메라 투어는 view_rng을 가지고 있으며, 나머지 (ship._muzzle에서 총을 읽습니다: 내장 된 소켓의 변환,
  _rel(); 보이는 총구는 슛만, 볼트는 게임의 시간을 비행합니다; 그 때까지 프레임 당 나머지 단계,
  시드되지 않은 randf()와 포탑은 3 렌더러에서 동일한 시드 엔드 3:28 / 3:12 / 6:27를 만들었습니다. ship.gd: ROLES
  (속도, 회전, 가속, 갑옷, strafe/standoff), WEAPONS (cannon/railgun 볼트, 레이저 빔, 호밍 미사일), 마력 =
  HP_PER_M2 (1.6) X 갑옷 X length^ 2, 머리 크기에 의해 터렛 피해 (헤드 박스 /. 8), 길이 / 14로 고정 (> =. 8);
  스탠드 오프 선박 가까이. 8 X 가장 짧은 총 범위 (미사일 제쳐두고; 그들의 가장 긴 유지 구축함을 사용하여
  총의 범위), 그리고 더 가까운, 그것의 절반에 그 거리 아래로 원 (그것에 밖으로 백업은 더 이상 총을 유지하자
  범위를 벗어난 레이저); 코의 20 deg 내의 고정 cannon/laser 화재 (12 왼쪽은 전투기 '총 유휴), 타격 공예는 다른 타격 공예를 두 배까지 계산합니다. 포탑은 무기 당 요를 유지합니다 (TRAVERSE 70
  deg/s, AIMED 8 deg 내의 불) 각 배를 위해 비슷하게: 사진기의 가까이에만 turret_aim.gd에 게이팅은 측을 만들었습니다
  카메라는 손실 뒤에 시작; turret_aim.gd는 카메라 근처에 보이는 포탑을 돌립니다 (far_m 지원하다 1.15 (자신의
  _프로세스 해제 및 게임 시간 (시각적 만); 미사일: 빠른 배송 피하다 (v - 20) / 100, 최대. 6. fx.gd모든 샷 및
  두 개의 MultiMeshes(버퍼 행: 3x4 변환 행-장조, 색상, 사용자 정의; 실제 렌더러에서 확인:
  헤드리스 더미 MultiMesh은 아무것도 읽지 않는다), 폭은 >= 1.8-2 px (1.3 px 빔은 점선으로 읽힌다)를 유지했다. cam.gd (focus/yaw/pitch/distnear = 가까운
  dist x. 004), overlay.gd (프로젝션 된 반경의 10 논리 픽셀 아래의 아이콘, ui/contact_groups.gd,
  파일럿 브래킷, HP 바 및 주문. 그것은 큰 예상 때문에 멀리 화면에서 포인트를 건너 니다
  다각형 삼각측량(polygon triangulation) 테스트 비행 (메뉴 "비행", --flight= <ship>; 소유자의 추가 2026-12-19
  요청: 팩 (main.catalog: ROLE_ORDER, 다음 봐)의 한 배는 손으로 비행 (ship.piloted: _fly 스틱에서 =
  turn/climb/throttle, 역할의 speed/turn/accel; _ pick_target: 클릭 / T 대상, 그렇지 않으면 도달 범위가 가장 가깝습니다.
  총 토글), cam.gd 체이스 (배에 초점, yaw = 제목 + yaw_off; 바퀴와 중간 드래그 이동),
  TARGETS3은 여전히 불법 배송 (ship.dummy: 인공 지능 없음, 불 없음)을 폭파 한 후 RESPAWN 4 s로 돌아옵니다 (죽은 사람).
  비행에서 해방됩니다; 전투는 통계를 위해 그(것)들을 지킵니다); N/B 교환 배 제자리에; 오바레이 부류 표적 및
  --auto --flight는 직조를 날고, 모든 8 s를 교환하고, --limit 후에 종료합니다.40).
  먼지 (DUST_SHADER, 하나의 MultiMesh, INSTANCE_ID의 해시에서 장소: MODEL_MATRIX는 모든 점 한 자리를 주었다)
  눈 둥근 상자에 싸여 (길이 8, 80-240 m), 우주선의 속도를 따라 줄무늬 (최고 속도로 2.5 m):
  그것없이 무한대에서 하늘 위에 체이스 카메라는 움직임을 보이지 않았다 (소유자: "앞으로 이동?"). 키 읽기
  physical_keycode / is_physical_key_pressed에 의해 (주 및 캠), 그래서 한국 입력 모드는 그들을 중지하지 않습니다.
  수동 화재 (소유자: "촬영을 느끼게하십시오", 테스트 비행의 기본값, G = 자동 화재, --auto는 자동으로 날아갑니다):
  ship.manual/trigger/aim_point; _ fire_manual: 포탑이 (TRAVERSE)를 아크와 화재 내부의 마우스 지점으로 돌립니다.
  AIMED 내에서, 코를 따라 고정 총, 그들의 콘 내부 지점에 구부러진; _ shoot_free: 확산, _ ray_hit (첫 번째
  적의 구. 75 반경) -> bolt/beam/missile 그 안타 또는 비행. main: 트리거 = 마우스 왼쪽 또는
  Ctrl, aim_point () = 포인터 아래의 적 (450 m / s에 대해 주도) 그렇지 않으면 포인터의 광선; `mouse`는 모션에서 온다.
  get_mouse_position이 아닌 events (_input), 그래서 테스트 스크립트가 목표로 할 수 있습니다. 마우스 오른쪽 버튼으로 클릭하면 대상을 잠급니다 (T도; 미사일은 집에 있습니다).
  그것). 수동 촬영은 체이스 카메라를 걷어차. 두 발사 경로는 총구와 무기로 shot_fired을 호출합니다.
  Ship.damage 하나의 충격 또는 파괴 사운드를 방출합니다. audio/weapon_bank.gd 10개의 발포 큐, 5를 종합합니다
  충격과 선체 파열. audio/combat_sounds.gd 여러 모드에서 12 공간 플레이어를 공유합니다. M 토글 소리,
  --sound=0 음소거 시작 및 --auto 오디오를 건너 니다. tests/check_sounds.gd. 오버레이 _sights 참조:
  포인터에서 반지 (적을 통해 빨간색), 십자가 어디 코 포인트; 종류 당 HUD 무기 ready/total.
  체크: 260 m에서 개최 된 Ctrl, 프리깃에 대한 포인터: 전투기 6 샷, 48 dmg; 전함 레이저 24 샷, 337 dmg;
  자동 전투 (시드 3) 변경되지 않습니다.
  전함의 크기와 전투: 마력 = 갑옷 x 길이 ^ 2 및 포탑 피해가 머리 크기이므로 60-80 m 전함
  (2026-12-19)은 3.2 X 히트 포인트 (6.4 K -> 20 K)와 1.4 X 피해를 가지고; 전투는 이제 두 개의 결투입니다
  전함과 무법자는 7의 7을 획득했습니다 (씨드 1-7; LANDS와 24의 9는 30-45m 전함으로 측정되었습니다).
  19-5 단계 전에 얼라이언스는 7의 7를 3 팩 60 팩 (X 8, 종자 1-7).
  소켓 무기 "미사일"을 유지하십시오.
  발사기로만 TORPEDO을 선택하고 쿨다운을 누르고 함선 스케일을 적용합니다. VLS 당신의 엘리베이터를 유지하십시오.
  화면 텍스트(메뉴, 도움말, HUD, end panel)은 한국어 (소유자 요청, KO 이름)입니다. roles/looks/weapons,
  ; _josa piccks /, 이/; 한글은 시스템 글꼴에서 온다: Windows에서 확인); --auto 요약
  (_summary(), file 및 console)은 영어로 유지됩니다.
  세력별 사격 색상은 design_system/tokens/weapons.json과 ship.SHOT에 있습니다(이지스 #38E8FF, 커세어 #FF8C1A, 소버린
  #00F0D4를 사용합니다. main.faction_color는 양측에 같은 세력이 있거나 함선에 세력 외형이 없으면 해당 진영의 COLORS를 사용합니다. VFX도 이에 맞춰
  " <weapon> ", " <weapon> fixed", " <look> <weapon> " 각 무기에 병합 _ find_weapons: 줄무늬 len / w (레일 건 38 /. 36
  총구 반지 놀로, corsair 대포 9/. 45), 광속 dur (fx.beam의 5 th 논쟁, beam_dur: 레이저 포탑. 고쳐지는 14
  . 1, 프리즘. 백색 핵심 광속을 가진 55, 추적자 col (회전하는 호박색), 길 (미사일: 뱅가드 창백한 파랑, corsair 어뢰
  오렌지), 폭발 (fx.impact: 해적 대포 1.4, 로켓 1.6, 2.2에서 하나의 어뢰 폭발, 살보 (로켓: 2 더
  볼트, 히트 null, 고정 오프셋). 그리기 전용: 아무 rng 무승부, 통계는 손길이 닿지 않은; 씨 3 8는 동일한 요약을 제공합니다
  이름/주소 (현지 언어) 사진: “Checking 2026-12-19).
  전투 경로는 변경되지 않습니다 (시드 3, 속도 8, 120 s: 이전과 동일한 요약). 여기서 확인 (2026-12-19, 4 -pack, x 2, seed 3): 호환성, 모바일,
  순방향 +와 헤드리스는 동일한 전투, 0 스크립트 오류를 재생합니다. 14의 새로운 프로젝트 가져 오기, 0 경고; 그립니다
  mean/max 소형 155/414 (Compat), 71/199 (Mobile), 155/620 (Forward+), 대형 (100 선박, Compat) 234/724.
  팩션 (60 -팩, 8, 시드 3): 헤드리스 및 모든 3 렌더러와 동일한 전투 (해군 승리 3:03, 6 왼쪽), 0 스크립트
  오류, 가져오기 21 s, 0 경고; mean/max 137/315를 그립니다 (비교), 70/179 (모바일), 128/277 (포워드 +). 모바일 켜짐
  첫 번째 부하에서 두 번 멈 춥니 다. (작업자 스레드 모두 하나의 뮤텍스에, ~ 3% CPU, 25 그리고 15 분); 적재 후에
  그리고 각 배를 SceneTree 스크립트 (파이프라인 캐시가 가득 찬)로 한 번 그립니다. 디자인 검토 후 (방사선)
  수정, 트라이 예산: 일부 해적선 변경) 60 팩, 씨 3 8: 머리와 모든 3 렌더러 동일한 전투
  (해군 승리 2:39, 5 왼쪽), 0 스크립트 오류, 수입 15의, 0 경고, mean/max 167/313를 그립니다 (비교), 90/177
  (이번에는 모바일, 실속 없음), 173/280 (포워드 +). Corsair 전투기와 nav fix (같은 씨앗과 팩 크기):
  네 개의 동일한 (해군 승리 2:26, 6 왼쪽), 0 스크립트 오류, 가져오기 14의, 0 경고, 무승부 mean/max 180/320
  (비교), 91/180 (모바일, 노점), 173/266 (포워드 +). 전투기와 주권 battleship/cruiser 변종 (머리없는 만):
  해군은 2:17, 6 왼쪽, 0 스크립트 오류, 수입 0 경고를 승리.
- backdrop/은 2026-12-18에 벤치마크에 채택했습니다. godot/benchmark를 참고하세요.
  shipkit/과 애드온은 건드리지 않습니다. space-3d의
  sky port (space3d.py -> 6 faces + params.json, Godot 세계 축의 태양 위치; render_faces.gd; xvfb-Linux에서만 실행
  전시 없이), pixelate_sky.py (320 px/24 색깔: 수축이 그들의 첨단에 지켜진 멀리 평균할 별, 1/6의
  별에 대한 팔레트, 얼굴 당 플로이드 - Steinberg: 6 디더링 - 얼굴 스트립은 얼굴 가장자리, 솔기 라인을 통해 오류를 실행),
  스카이 쉐이더 f_front.. f_bottom. fleet_test.py: 하나의 씨앗, smooth/pixel/pixel + 행성, `shipkit.py bench` 프로젝트
  fleet_shot.gd, sheet.png + draws.json 를 실행하는 (부가 기능에 의해 가져온 선박); --planets 렌더링
  examples/pixel_planets/*.json PixelPlanets (PIXELPLANETS): 행성 픽셀 = 하늘 픽셀, 태양 색조의 별,
  giant/galaxy 가장 밝은 두 개의 성운. 런타임에 ship_shot.gd/pp_shot.gd 짐 GLBs (가져오기 힌트 없음): 그들은 해방합니다
  '-convcolonly' 충돌 메쉬. 하늘은 계산된 무승부 호출을하지 그립니다; 각 보이는 행성 1.
  소유자는 기본으로 부드러운 하늘을 설정; 당신이 비행하고 클릭 시체는 2D (시험): bodies_test.py (재사용)
  fleet_test.py project()/shot()/sheet(); godot() 함수를 종료합니다. Godot 시간 초과 후: a SceneTree 스크립트 오류만 중지
  코루틴)은 star/gas/terran/moon을 16-512로 PixelPlanets을 OUT/bodies로 렌더링하고 bodies_shot.gd를 실행
  (fleet.gd: fleet_shot.gd가 사용하는 공유 플릿 빌더; --texels 2 기본적으로 (소유자의 선택 4/2/1
  스크린 px 당 스프라이트 px). sky_body.gd: 쿼드를 통해
  POSITION 크기의 R/sqrt (1 -(R/d)^ 2) (화면의 어느 곳에서나 구의 윤곽을 정확히 마주보고 있습니다.
  구체가 스크린 가장자리로 뻗는 동안 전망 비행기 게시판은 원을 체재합니다, 그래서 원판 이상으로 누르기
  hit), Area3D 구 'Pick' (메타 본체, 마우스 선택을위한 뷰 포트 physics_object_picking), 프레임 당 가장 큰 스프라이트
  >= px_per_texel 화면 px 당 스프라이트 px, DirectionalLight에 의해 조명 정상 매핑 스프라이트, 별 첨가제
  글로우. Area3D children exist only after _ready: SceneTree 스크립트 다음에만 연결 `await process_frame`.
  성운 색은 space3d.py --colors space(기본값, 소유자 선택), raw(기존 출력과 바이트 단위로 동일), muted, mono 중에서 고릅니다.
  사용자 지정 된 사용자 지정 된 사용자 raw_color 에 보관 params.json [중고] 행성은 따라다닌다: 없는 하늘 아래
  --colors 원시 모든 몸 하지만 별은 진정 (fleet_test.calm: 팔레트의 최고 크로마, RGB 최대-분, 아래로
  . 28, 다른 요소들은 같은 인자로; HLS 채도로 측정하면, 거의 흰색인 구름(s. 83)이 인자를 설정하고
  테란 행성 회색: "죽은 행성"; 원시 하늘은 오래된 생생한 행성을 유지합니다. nebula_test.py: 씨앗 x 모드, panoramas.png (얼굴
  -> equiret) + fleet.png (fleet_shot.gd --look=x,y,z: 씨앗의 가장 다채로운 패치에 대한 하나의보기).

## 개발 규칙
- 길이 단위는 미터, 전방은 +X입니다. glTF와 Godot에서 Blender의 +Y는 -Z에 해당합니다. 요 각도 0은 전방, +90은 왼쪽입니다. 함선 노드 extras에 shipkit = 1을 넣어
  이 키트의 파일임을 표시합니다. 애드온은 이 표시로 미터 단위와 기수 +X를 식별하며 verify가 이를 확인합니다. 기본 애드온을 사용하면 Godot에서
  전방은 -Z, 오른쪽은 +X이고, 소켓에서 발사하거나 분사하는 방향은 -basis.z입니다.
- 소켓: socket_engine_N, 소켓_ <weapon> _N (유형별 번호) 엑스트라 무기, 마운트, 최대, free_deg, 호;
  socket_light_N (앞으로 = 램프가 빛나는 곳) 엑스트라 라이트 (nav/stern/beacon/strobe), 색상 (sRGB), size_m,
  깜박임 [주기, 켜기, 페이 비콘 (1.2 /. 12, 상단 및 하단 반주기 간격) 및 스트로브 (1.5 /. 05, 흰색
  각 nav 램프의 앞에 스트로브; f'{seed}−lights'에서 단계. fleet.json 'lights', sockets.light; 검사하십시오.
- 포탑: 배 > turret_ <weapon> _N (국부적으로 +Z Blender/+Y glTF에 관하여 yaw; extras 소켓, 무기, 높은 쪽으로) >..._gun (피치
  로컬 Y Blender / X glTF > 소켓에 대해. 벨리 터렛은 180 deg를 앞으로 돌린 동일한 노드입니다. 선체 AO
  머리없이 구운; heads/guns는 폐색으로 선체와 AO를 얻을. 충돌: 휴식 선체 + 포탑.
  터렛 LODs: 헤드와 건은 자신의 MSFT_lod + lod_error_m를 가지고 (LOD 노드는 노드의 로컬 변환을).
  레벨은 파괴되지 않습니다: 무기. build_turret은 1-3 (SIDES: 적은 측면, 배럴 가입 세부 사항 포탑을 재건
  d >= 2; d 0 = bevelled, hi에서 사용됨), copy_paint은 페인트 + AO를 LOD0에서 전달하며 make_lods은 레벨 만 유지합니다.
  만약 그것이 이전 것보다 적은 트리를 가지고 있고 >= LOD_MIN_TRIS (12), 대부분의 len(lods) 레벨에서 (대포 머리: 없음).
  split_turrets 미러 스텝의 반쪽을 병합합니다(sub_mesh 병합). fleet.json 'turrets'(노드, 총, 소켓,
  tris = LOD0 head+gun, lod_tris / lod_error_m {head, gun}) 및 무기.turret; 체인, 레벨, 트리, 오류를 확인합니다.
- 발사 자체는 키트가 아닌 게임에 속합니다.
- 얇고 삼각형의 비행기 날개 또는 꼬리 지느러미 (소유자: 우주선에 맞지 않습니다). 옆 부분은 두꺼운 팔입니다.
  (소중한 날개, arm_*: 두껍게. 75 -. 95, 작은 스, 코드 거의 상수) 누구의 팁 'wingtip'앵커를 제공합니다; 핀
  kind 는 low dorsal block 에 대해서만 사용됩니다. keel_dorsal. 역할의 슬롯이 (앵커 후)에 위치하는 세그먼트는
  플랫 스트레이트 블록 sides/top 또는 [확인]을 클릭하거나 [확인]을 클릭합니다.
- 메쉬 순서: Blender 의 bmesh ops 는 요소 순서를 메모리 주소(포인터 키 해시, 재사용된 슬롯)에 남긴다.
  그래서 그것은 달리기에서 달리기로 바뀌었고, 질량의 중심 인 Decimate (Hull LODs), 볼록 껍질과 GLB가 그것을 따릅니다.
  geometry.mesh. canonical_order (위치에 따라 점, 각 얼굴은 가장 낮은 지점에서 시작, 자신의 포인트에 의해 얼굴과 가장자리)
  구조의 끝에, 구워진 메시 (수출) 및 sub_mesh에서, 각각에 orient_edges (나)에 선행된 뛰기 (모든 가장자리
  낮은 지점에서: BMesh은 가장자리를 돌릴 수 없으며, 베벨은 메모리 순서로 방향을 떠났고, Decimate는 중단됩니다.
  그에 따라 일부 선박의 LODs이 달리기 사이에 뒤집혔다.) 파이썬의 BMesh 요소 집합을 절대로 걷지 마십시오.
  순서가 중요합니다(해시는 주소입니다): 메쉬 순서, 목록 또는 dict.fromkeys를 사용하십시오. 얼굴의 저장된 정상은 변화한다
  첫 번째 루프를 가진 마지막 비트에서 (다시 메모리 순서): sg. extrude_face은 1 e -6 아래의 구성 요소를 0으로 만듭니다.
  축 정렬 얼굴은 축을 따라 정확하게 움직입니다 (2026-12 홀드 탱크 캡 및화물 랙이 1 e -9로 이동 할 때까지).
  포인트 재정렬 과정마다 다르게: 8의 freighter_07 및 transport_07 -롤 팩당 차이가 있음
  두 개의 전체 빌드 사이에 LOD1 2 tris). 같은 이유로 weapons.Kit._recess(포구, 렌즈)는 덮개 면의 방향을 축 그대로 정합니다
  (create_cone은 덮개 면을 메모리 순서로 고른 꼭짓점에서 시작합니다. 커세어 cruiser_02의 ultra 포신이 네 번에 한 번 달랐습니다).
  res['nozzles']도 자리 순서로 정렬합니다(엔진 칸은 메모리 순서로 나오므로 freighter_01의 ultra 노즐 조각 순서가 절반의 빌드에서 달랐습니다). 질량의 중심에 대한 동일한: Blender의 origin_set는에 의해 배를 이동
  빌드마다 ±1e-8 정도 달라져 반올림 후 서로 다른 점이 되었습니다. 미러 처리에서는 symmetrize가 각 모서리를 자릅니다.
  첫 번째 점과 dissolve_degenerate에서 y = 0을 교차하면 짧은 가장자리의 두 번째 점이 유지되므로 중심점이
  마지막 비트에 의해 이동됨 (freighter_04은 4 프로세스 각각에서 다르며 혼자 제작됨): cut_centre은 이러한 가장자리를 분할합니다.
  먼저 낮은 지점에서 중심점이 y = 0로 스냅되고 recanon (canonical_order + orient_edges에서 a를 통해
  메쉬) 전에 실행 dissolve_degenerate. 체크: 2개의 가득 차있는 구조 나란히, GLBs 및 specs 바이트 동일.
- --seed 또는 --only가 없는 빌드는 선택한 프로필 팩을 대체합니다. 오래된 키트 이름 파일만 제거합니다.
  (<role> _NN.glb /.spec.json, 미리 보기_ <role> _ NN_ *.png). --only 쓰기 전에 모든 항목을 확인하고 병합합니다. fleet.json.
  --seed 새 프로필 폴더를 예약합니다. Studio 설정은 입력 시드와 수동 부분을 유지합니다.
- 페인트: 총과 같은 벨트 포금; 아래쪽으로 자란 다리 (아래쪽)는 맨 끝에 '다리'액센트를 얻습니다. 악센트 영역 nose/tips/fins (keel_dorsal) /pods/bridge/nacelles (배 당 1-2, 사양 paint.accent 재정의; 조리법의
  " accent_zones "은 windows/lights/beacon와 같은 역할로 전달되는 선택을 제한합니다. fleet.json '페인트'.
  모든 non-collision primitive에 대해 COLOR_0을 확인합니다. 재료는 배의 색을 지니지 않으므로 텍스처는 모든 사람에게 동일합니다.
- 텍스처: glb. images_out은 모든 이미지를 GLB에서 <pack> /textures/ <name without ship prefix>로 이동합니다. _<md 5 [: 6]>.jpg
  (.png for decals: alpha; relative URI; 동일한 콘텐츠 = 동일한 파일, 모든 팩 -> 7 파일, 해적선이있는 9: 착용 된 hull_base / hull_lights_base) 및 이진 청크 압축. fleet.json 그들을 나열
  ('textures'); verify는 파일이 존재하는지 확인하고 해시와 일치시킨다; full build는 kit-named textures를 배에서 사용하지 않는다.
  빌드 --embed-textures 스킵 images_out (GLB 이름 * Blender 그것을 썼다, byte-identical 전에): fleet.json '텍스처' [],
  ' textures_embedded ' 사실, 그리고 확인 내부 이미지를 기대. 배 당, 그래서 --only는 1 팩에서 둘 다 섞을 수 있습니다.
- Collision은 LOD0 포인트의 볼록한 선체이므로 (배면이 유지되지 않음) 수출 업체의 메쉬 검사는 조용합니다.
- 먼 메시 (수출. make_far의 단면도 far_px 48; 0 = 아무도): <ship> _ FAR = 나머지에 선체 + 포탑 heads/guns는 배에서 합병했습니다
  space (merged(): 아니오 canonical_order 즉, 동일한 지점에 두 개의 얼굴을 가질 수 있습니다.) 2 물자: 선체
  (선체, hull_lights, hull_dark의 닫집, 손질; 닫집 구석 x CANOPY_FAR)와 exhaust_burn (exhaust_burn, glow_disc,
  조명). 창문이 있는 배에서 (레벨별로 결정되지 않는 LOD0 /베이스로 결정됨: 낮은 플러시 브릿지의 얇은 창 밴드가 사라졌습니다.)
  거친 수준과 먼 물자에 실패한 검증에서) 첫번째는 창 물자 hull_lights입니다: 창 얼굴은 그들의 UVs를 지킵니다 (그들은으로 빛납니다
  배의 자신의), 나머지 읽힌 2개의 창 줄 사이 1개의 편평판 (textures/hull.json에서 FAR_UV, hull_base의 평균 처럼 밝은; UVs x
  FAR_UV_SCALE, 몇 texels, 그래서 최고의 MIP는 읽기 및 창에 출혈이 없습니다). 선체 물자로 점화된 창
  (WINDOWS 4 단계 5)가 스위치에 어둡게 된부터: 배 화소의 중앙값 5%, frigates 까지 32%. Blender의 materials.clear() 0은 소재 인덱스를 나타냅니다. 스위치 거리 far_m = 가장 긴 측 x
  PX_PER_RAD / far_px (1080의 PX, 75는 수직 Fov를 deg). 조각: 각 사람의 가장 거친 수준 오류 <= 픽셀 당 미터
  에서 (far_m - 대각선의 절반) (Godot 측정 LOD 멀리 있는 The AABB 가장 가까운 지원 지점). 그것의 수준
  <ship> _ FAR_LODn: 각 조악한 선체 오류에서 동일한 선택 (통합 된 메쉬의 데시메이트가 정규식을 변경하고
  switch flickered: 최대 23% 배 픽셀; 이제 <= 3.3%). 전체 선박 (LOD0 + 헤드)에 대한 오류, 엄격하게
  성장. far_node, far_m; far node extras lod_error_m / MSFT_screencoverage; 오프 장면, 해당 레벨
  MSFT_lod. fleet.json 'far' {node, distance_m, px, tris, error_m, lod_tris, lod_error_m }; 자료 확인
  [ hull_lights 또는 선체 (배에 창문이 있는지 여부), exhaust_burn], 트리스, 레벨, 오류, 오프 장면, 엑스트라. 세 번째
  창 조명에 대 한 자료는 오래 된 희미 한 창 (강도 1)와 함께 시도 했다: 더 가까이, 한 번 더 그리기 호출. GLBs: 게임 +7-50% (9 배송 6.3 -> 8.1 MB 텍스처 없음), 안녕 +6-7%.
  화물선이 심하게 데시메이트를 보유하고 있습니다 (얇은 고리가 중공 링을 둥글게: 조악한 레벨이 틈을 메우고, LOD2 -3 오류 1-2 m),
  그래서 그들의 먼 메쉬는 더 미세한 수준입니다: 게임에서 1.7-3.2 k tris (다른 역할. 4-3 k, 기본 팩 2026-12-18). 스포크 또는 6면 칼라 없음
  오류는 아래로가 아니라 약 이동; 스무딩 및 라운드 UVs 그들을 변경 하지 않습니다.
- LODs: 프로필 `lods` = 수준 당 LOD0 삼각형의 공유 ([. 5,. 25,. 12]; 아래 ~ 10% 날개 붕괴). LOD 노드
  <ship> _ LODn는 우주선 노드의 MSFT_lod에 나열 된 장면에서 선박의 변환. 선박 노드 엑스트라:
  lod_error_m (가장 큰 간격 꼭지점, 가장자리 중간 및 얼굴 센터에서 두 방법 다; Godot 필요에 따라 엄격히 성장
  구별 키) 및 MSFT_screencoverage (1 px 오류의 1080 p; 마지막 값 0 = 결코 culled). 이 모든 것을 확인하십시오.
- 게임 프로파일은 'hull' 꼭짓점 그룹 (헐 에지), 1 직선 세그먼트 (bevel_profile. 25 = 선형);
  하이 베벨보다 날카로운 모든 가장자리 ~ 30도 2 라운드 세그먼트 (프로필. 5) 및 2048 PX 텍스처. 빌드()
  symmetrize 후 형상을 퇴화시킵니다 (중앙 선 지느러미 왼쪽 0 영역 은색 라운드 베벨 만든 NaN).

## 알려진 문제와 남은 작업
- 2026-12-21 15-6단계에서 45개 검사를 통과했습니다. game과 hi가 쌍으로 있는 폴더에 tests/check_profiles.py를 실행하세요.
  Godot 4.7.2 헤드리스 모드에서 편집한 결과 2척을 포함해 140척을 검사했습니다. 첫 사용 절차는 자동화해 확인했습니다.
- Godot 4.6.3에서 게임용 묶음을 기본 설정으로 가져왔을 때 오류와 경고가 없었습니다. 재질, 발광
  강도, 노멀 맵, 소켓(get_meta("extras"))과 볼록 충돌체가 유지됩니다. Godot이 접선 벡터를 생성합니다.
  COLOR_0은 glTF 규약대로 선형값을 사용합니다. FLAG_ALBEDO_FROM_VERTEX_COLOR를 켜고 sRGB 플래그를 끕니다. metallicRoughness 텍스처의 G와 B 채널을 읽습니다.
  시험은 큰 편평한 정상에 여기 (llvmpipe, 겸용성) 쇼 그림자 여드름을 렌더링한다: 의장 artefact (또한 culling에).
  LODs: Godot은 MSFT_lod 를 읽지 않습니다; 부가기능이 없으면 LOD0만 가져오고 (경고 없이) 자체적으로 만듭니다. LODs,
  '헐'표면을 거의 줄이지 않는 (tris의 77-85%; fighter_01 / frigate_01 none, battleship_02 67%). 원인
  (importer_mesh.cpp generate_lods의 수입된 표면에 재 뛰기): 편평한 셰이딩 + 상자 UVs는 얼굴 당 각 점을 나누었습니다
  normal 및 UV seam; Godot는 lods/normal_merge_angle (20 deg) 내에서만 복사본을 동일한 UVs와 병합하므로 49-55%의
  선체 점 체재 구석 (3 + 사본); meshoptimizer는 16-33%를 삭감하고 Godot는 어떤 단계든지 >=를 지키는 떨어뜨립니다 75%.
  추가 기능 (Godot 4.6.3, 1280x720, 기본 1 픽셀 임계 값): fighter_01는 3252을 최대 ~ 70 픽셀 너비로 그립니다.
  806 위치 35 px입니다. 392 위치 18 px;에 대한 battleship_02 1804 또는 3624 위치 121 px입니다. 모든 표면은 3 레벨, 가져 오기 경고가 없습니다.
  섀도우 메쉬는 동일한 레벨로 재구축됩니다. 배 픽셀의 뒤집힌 얼굴 <= 0.2%에서 볼 수 있습니다. 표면은 a를 가지고 간다
  인덱스 목록이 자신의 인덱스 목록보다 짧은 수준 (Godot 의 규칙: RenderingServer mesh_create_surface_data_from_arrays;
  레벨은 거리로만 선택되며, 표면을 잃은 레벨은 하나의 퇴화한 삼각형을 얻습니다(무를 그립니다).
  2026-12까지 추가 기능은 이전 수준보다 짧은 수준을 건너 뛰고 이전 수준을 유지했습니다.
  표면이 손실되었으므로 오래된 조각 (렌즈, 글로우, 이제 표시)은 더 거친 선체 (64 - 배 팩) 위에 그려져있었습니다. 63
  손실 및 38 비 수축 표면 수준). GLBs
  (텍스트 옆으로) ~ 2 X 크기없이 LODs.
  추가 기능 forward/collision (Godot 4.6.3, 게임 팩): 루트 유형이 있는 가져오기 경고 없음 Node3D, RigidBody3D,
  CharacterBody3D 또는 Area3D 및 각 shipkit/forward 값; 소켓은 예상대로 점; 표면 당 LODs 변경되지 않음;
  -90 deg가 일반 가져 오기 (5-45 k 배 픽셀의 20-40, 가장자리를 다시 일치시킨 후에 렌더링 된 배송);
  RigidBody3D 우주선이 바닥에 떨어졌을 때 그 모양에 달려 있습니다. 부가 기능 없이는 아무것도 바뀌지 않습니다(+X). StaticBody3D).
  고급 가져오기 설정 미리 보기는 pre_process을 실행하지 않으므로 +X를 향하는 우주선을 보여줍니다.
  터렛 (Godot 4.6.3, 게임팩): 가져오기 경고 없음, 루트 타입 RigidBody3D 포함; 헤드 돌리기 +60 deg
  (rotate_object_local +Y)와 그 총 +20 deg (+X)는 소켓의 -Z를 왼쪽과 위로 돌립니다 (배 포탑: 오른쪽과 아래쪽).
  가져오기 플러그인에서 노드 이동: 소유자를 먼저 지우거나 add_child은 "owner consistent"라고 경고합니다.
  텍스처: Godot은 해당 경로에서 가져온 텍스처 파일에서 상대적인 URI로 GLB 이미지를 로드하므로 배송이 공유됩니다.
  it (9 ships: 5 texture objects); 렌더링은 임베디드 팩에 픽셀 동일. 텍스트 파일
  imported with project defaults (editor가 3D 을 그릴 때까지 mipmaps를 끕니다.; 추출된 glTF 이미지는 다음 위치에서 mipmaps를 가져옵니다.)
  once): plugin.gd, resources_reimported에서 (가져오기 = false로 설정하면 reimport_files이 허용됨)
  shipkit GLB 의 텍스쳐에 대한 mipmaps를 켜고 다시 가져옵니다.
- 새로운 역할: 캐리어는 해군 모양을 피합니다 (오프셋 섬 없음, 없음
  전체 길이 플랫 데크: 활주로 + 격납고 블록 전면 세그먼트, 사이드 베이, 낮은 중앙 명령 블록.
  캐리어 포탑은 '세트'카운트 1 (짧은 세그먼트에 하나의 총을 맞는 두 개의 총 포탑; '적은 무기'의 14이었다 15).
- 전함: 소유자는 단계 -2 전함 (탑, 돛대, 누적 총,
  긴 낮은 선체) 해군 및 두 공간 개념 다 쑤셨습니다: 쐐기 (hull_wedge, hull_arrow)와 등뼈 (hull_hammer, hull_drive),
  낮은 명령 구획, 복부 용골, 아랫배 주포, 벨트 중앙 측. 전함 포탑은 크고, 그래서 종종 짧은 세그먼트입니다
  부품이 두 가지 ('요청보다 무기가 적음'- 12 전함의 15; 계산되지 않음)를 묻는 하나의 총에 맞습니다.
  Refinement (owner: "더보기"): battleship style has no antenna (thin spikes read as masts) (전함 스타일에 안테나가 없습니다.
  top/side (계란 상자 행); 대신 판; nacelle_heavy (파드를 도금). Fighters/frigates byte-동일체.
- 현장 테스트 (단계 4, Godot 4.6.3, 36 선박의 게임 팩, 역할 당 12; lvmpipe: 그리기 호출 및 tris 전용, 프레임
  요금은 실제 하드웨어가 필요): 수입 9의, 아니 errors/warnings; 그리기 호출 = 표면 = 재료 + 터렛 heads/guns:
  파이터 5-8, frigates, 아마추어 4-11, 전함 11-20, 343 모두 포함 36 보기에서 (심지어 몇 PX). 눈에 보이는 tris with
  LODs vs 없음: 21-24 k 대 158 에 k 2500-540 에 대 한 29 k 대 94 에 k 236 m, 16k 103m에서의 21k와 비교하면 LOD on/off 사진
  50 m 내의 선박 픽셀의 <= 0.4%, 70-100 m (텍스처 쉬머, ~ 1 px 가장자리)의 전함의 경우 3-4% 차이: 없음
  팝업창이 보입니다. 호환성과 Forward+ (Vulkan lavapipe)는 동일한 카운트를 제공합니다. 그림자 (100 m 기본값)
  103 m: 73 객체, 28 k tris. 호환성 + 그림자가 그림자 메쉬 수정 전에 충돌했습니다 (위의 godot/addons 참조).
  물리학 (루트 타입 RigidBody3D, gravity/damping 없음): 졸트를 사용합니다. GodotPhysics3D (4.6.3 의 기본값; 새 프로젝트
  스위치) 때때로 겹쳐지는 2개의 큰 선체를 찾아내고 그러나 접촉점을 (얼굴 클리핑) 만들지 않습니다, 그래서 안으로 침몰합니다
  진드기에 대한: battleship_01 대 _ 02 25 m/s에서 정면 각 침몰 5.5 m 및 미끄러진 과거; 20 m/s에서 임의의 쌍: 1-2 의
  120 싱크대 > 1.5 장비 선체 또는를 가진 m Godot 의 발음을 [zh] [zh] 0 (최대 0.7 m)입니다.
  얇은 전투기 (0.8-1.6 m) 회의 평면 패스에서 통해 ~ 75 m/s 각; continuous_cd (Jolt) 그들을 중지 150 m/s.
  36 함선, 15의 군중: 0.3 ms/frame 졸트, 0.6 MS GodotPhysics3D (이 CPU), 아니 NaN, 더 오버랩 왼쪽. 기본 질량
  1 kg입니다: 게임은 질량을 설정합니다. Jolt는 테스트에서 "작업 시스템이 최대 작업 수를 초과했습니다"라고 한 번에 한 번 경고합니다.
  spawn/free이 짝을 이루고 collide_shape에게 매 틱마다 쿼리하는 스크립트; 일반 군중 장면이 아닙니다.
  터렛 목표 예: 74 선박의 36 포탑, 무작위로 배치 된 선박의 4029 무작위 목표: 최악의 0.0002 deg;
  out-of-arc는 모든 rest를 타겟으로 한다; forward +Z/+X imports와 같다.
  헤드리스 SceneTree 스크립트: 루트는 _initialize 후에 트리에 들어가므로 `await process_frame`가 먼저 들어갑니다.
- 먼 메시 (Godot 4.6.3의 36 배 3 = 108, 1600x1000): 끌기 외침 멀리 on/off 700-1500 m (모든 먼 거리):
  겸용성 216/1029 (3000 m에 그림자: 648/3087), 이동할 수 있는 108/552 (그림자 108/552), Forward+ 72/343 (그림자
  170/798; Mobile/Forward + 사례 동일한 메시, 36 종류); 400 m에 500, 318, 183. 변경되지 않은 트리스 (63 k).
  스위치 (1920x1080)에서 멀리 대 거의 선박 픽셀 (> 24/255)의 0-3.3%에 차이가, 포탑은 90 deg를 돌렸다: 5-11%
  휴게소에서의 포탑 동결(Turrets freeze at rest) 36의 수입품: 9-10 s의 0 경고; 앞으로 +Z/+X의 뿌리 유형 RigidBody3D,
  far_distance 0 2은 모두 깔끔하게 임포트됩니다.
- 현장 테스트 다시 (단계 4 3 후 다시 실행: 48 배송, 역할 당 8, 28 일반 / 20 무법자, 동일한 스크립트): 가져오기
  12 s, 0 경고, 504는 shadow-mesh 레벨 = 메쉬 레벨로 서페이스합니다. 선박 당 그리기 전화: 전투기 5-8, 코르벳
  5-10, frigate 5-11의 수송 4-8의 운반대 5-10의 전함 13-20; 96를 가진 모든 48, 179 540 m. 트리스 LOD
  on/off (둘 다에 먼 메시 위에): 29 k/44 k 1100-2500 m, 35 k/83 k에에 540 m의 19 k/55 k에 236 m, 103 m에서 14 k / 24 k.
  LOD on/off 픽셀: <= 0.8% 65 m 이내, 1.2% 72-81 m, 7-8% at 92-103 m, A에서 9-14% 몇 PX (산란 1 PX
  가장자리, 빛, 얇은 세부사항; blocky 아무것도). 96 배 (48 x 2, 그림자 3000 m까지), 1500 m에서 (떨어져) 멀리:
  호환성 576 포함. 그림자 (2448), 이동할 수 있는 96 (400), Forward+ 104 (428), 그림자 214 (908); 700/400/150에서 m:
  768/1437/2556, 96/170/239, 98/164/221. 스위치: 배 화소의 중앙값 0.7-0.8%, 3의 96 전망 > 3.3% (최대 6.5%,
  수송 엔진 놀). 물리 (볼트): 헤드 온 쌍 포함. carrier/transport/corvette 25 m/s에서 내부 정지
  0.8 m; 무작위 120: 0 수채 > 1.5 m (최대 0.8 m), GodotPhysics3D 1 (1.8 m); 군중의 48: 0.5 MS 졸트, 1.6 MS
  GodotPhysics3D. 조준: 76 포탑, 4202 목표, 최악의 0.0003 deg, 357 out-of-arc 모든 휴식.
  발견: 무법 그리드 블록 (발생기 grid_length. 025 -. 15 빌드 단위, 전투기의 2.7%까지) 배 선체 LOD
  오류와 LOD0 (전투기 멀리 1.6-3.7 k tris)만큼 무거운 메쉬를 만들었습니다. grid_length은 이제. 02 -. 07 (fighter_02
  멀리 1644 -> 419, 무법자 LOD1 오류 0.8-3.3% -> 0.6-1.5% 길이; 일반 배송 바이트 동일).
- 필드 테스트 3 (2026-12-18, 모든 8 역할: 64, 역할 당 8의 게임 팩, 둘 다 보인다; 필드 테스트와 동일한 스크립트 2):
  가져오기 0 경고, 773 표면, 그림자 메쉬 수준 = 메쉬 수준 (어떤 수준: 85 대포 머리, 60 멀리 표면).
  선박 당 그리기 전화: 전투기 5-8, 코르벳 6-11, 프리깃 6-12, 전송 5-9, 캐리어 6-11, 순양함 12-20,
  전함 14-21 화물선 5-8; 128 모두 포함 64 멀리 (1280x720). Tris LOD on/off (둘 다 멀리): 47.6 k / 75.0 k에서
  1500-2500 m, 606 m에 49.2 k/107.1 k, 236 m에 20.7 k/55.6 k, 21.7 k/ 33.5 k에서 147 m, 9.6k/12.6k 92 m에서, 7.3 k/ 7.8 k에서 57 m.
  LOD on/off 픽셀: <= 0.8% 내 92 m, 6% 내 147 m, 12-15% 내 몇 px. 128 배 (64 x 2의 3000 m에 그림자,
  1280x720), 1500 m에서 멀리 켜짐(꺼짐): 호환성 768 포함. 그림자 (3870), 이동할 수 있는 128 (612), Forward+ 144 (707),
  섀도우 282 (1425); 700/400/150에서 m: 1092/2029/3797, 128/199/298, 140/213/330.
  발견 및 고정: smooth_round는 전체 선박을 부드럽게 음영 (수출 참조):
  픽셀은 첫 번째 LOD 스위치에서 변경, 역할 중앙값, 7-18% -> 5-9.5%; 멀리 메쉬 창 어두운 갔다 (파 메쉬 참조):
  중앙값을 전환하십시오 5.1% -> 2.0%, 최대 32% -> 12.7% (128 전망의 33 > 3.3%: 산란 1-2 ~ 250의 px, 램프 렌즈 색깔,
  캐노피 색조, 가장자리 행; 필드 테스트 2 's 팩은 동일한 스크립트로 0.76%를 제공합니다: 새로운 작은 세부 사항); 두 개의 전체
  빌드가 다릅니다 (메시 순서 참조), 이제 바이트 동일. 물리학: 25 m/s에 졸트 정면 쌍은 0.63 m 안에 멈춥니다,
  랜덤 120: 0 싱크 > 1.5 m (최대 0.69 m), GodotPhysics3D 0 (1.48 m) 64, 15의 S: 졸트 0.48-0.55 ms/frame,
  GodotPhysics3D 3.0 ms, NaN 0, 오버랩 없음. 조준: 121 포탑, 6783 목표, 가장 나쁜 0.0003 deg, 전부에 아크의 밖으로 477
  쉬다. glTF 검사기: 모든 0 오류 64.
- 필드 테스트 4 (2026-12-19, 모든 10 역할: 80, 역할 당 8의 게임 팩, 46 일반 / 34 outlaw; 필드 테스트 3의 스크립트,
  인형의 레이아웃은 10 역할을 위해 확대, 160 선박 3 레이어 스택: 빌드 354의, 재건 10, 적은 무기 7;
  검사기 0 오류; 가져오기 13 s, 0 경고, 984 서페이스, shadow-mesh 레벨 = 메쉬 레벨 (레벨 없음: 108 캐논
  앞면, 70까지). 배 당 끌기 외침: 구축함 12-19의 광부 5-8 (현장 시험 3로 다른 사람); 멀리 모든 80를 가진 160, 223
  606 M 입니다. 트리스 LOD on/off: 2000-2500 m에서 56.4 k/ 94.6 k, 55.2 k/ 115.0 k에서 606 m, 24.4 k/ 65.4 k에서 236 m, 22.8k/38.2k
  147 m에서 9.6 k/ 12.6 k에서 92 m, 7.3 k/ 7.8 k에서 57 m에서. LOD on/off 픽셀: <= 1% 64 m 이내, 3% 72-103 m (a ~ 100 px)
  뒤에 운반대: 램프, 창, 작은 세부사항), 147 m.에 8%. 첫번째 LOD 스위치: 역할 4.9-10%에 의하여 중앙값 (파괴자
  6.3, 광부 8.1). 160 1500 m에서 (꺼짐) 멀리 배송: 호환성 960 (4624), 모바일 160 (796), 앞으로 + 176 (992),
  섀도우 392 (1824); 700/400/150에서 m: 1362/2236/4595, 166/232/330, 217/306/563. 먼 스위치: 중앙값 최대 2.9% 9.7%
  (69 의 160 보기 > 3.3%): 최대에서 2.0% 표시는 이제 남아 있기 때문에 LOD 레벨 (mark_lods)에서 사라지고
  먼 스위치; 128 old-role 뷰의 먼 그림은 필드 테스트 3와 일치합니다. 124. 물리 (볼트): 18
  0.75 m 내의 25 m/s에 쌍 (디스트로이어, 추가되는 광부 쌍); 무작위 120: 0 수채 > 1.5 m (최대 1.14 m),
  GodotPhysics3D 0 (0.79 m); 80의 군중 (군중 상자 185 m), 15의 s: Jolt 0.40-0.65 ms/frame, GodotPhysics3D의 3.0 MS,
  NaN 0, 오버랩 없음. 조준: 159 포탑, 8948 목표, 최악의 0.0004 deg, 592 out-of-arc 모두 휴식. 버그를 찾을 수 없습니다.
- 표시 (단계 6, Godot 4.6.3 호환성, 24의 게임 팩): 가져오기 0 경고, 일치 279 표면
  그림자 메시 수준. freighter_03 (오프셋 11 cm), battleship_01 (7.8 cm), frigate_01 (3.4 mm)의 가장 큰 표하기
  그리고 좁은 시야를 가진 40-230 m에서 보이는 carrier_02 (그 거리의 깊이 정밀도, 큰 그림
  가까운 높은 쪽으로): z 싸움 없음, 3.4 mm에 조차, 그래서 llvmpipe에는 DECAL_DEPTH가 추측한다 보다는 깊이 정밀도가 더 있습니다;
  24 -비트 모델은 실제 GLES3 장치에 대해 유지됩니다(테스트되지 않음). 9 m 및 75 deg 정상에서 11 cm 오프셋 하지 않습니다.
  쇼. 표시 된 측면에 햇빛에 데칼 그림자: 확인 하지. 기본 팩: 모든 요청 번호 (23) 및 엠블럼
  (19) 내장; LOD0 트리스 -3.5% 게임, -6.4% hi (표시 된 얼굴은 세부 사항을 얻을 수 없음); 멀리 메쉬 이동 + -50-100% 4 선박에
  (계산값은 혼돈입니다), 총 29.3 k -> 28.9 k.
- 안티 앨리어싱 및 블렌디드 마킹(2026-12-18, Godot 4.6.3): MSAA 3D는 모든 3 렌더러에서 작동합니다(게임의 프로젝트).
  setting, not the kit; bench --msaa); 호환성은 FXAA / TAA이 없으며 범위의 알파는 no-op입니다.
  (rasterizer_scene_gles3.cpp BLEND_MODE_ALPHA_TO_COVERAGE: "지금 아무것도 하지 않음"; 0 픽셀 변경); 이방성
  [잡담] 걍 걍 걍 빡친거 MASK 데칼 MSAA 아래 계단을 유지 하 고 파산
  떨어져 몇 PX 작은 (CV -31은 "[ U ] 읽기:"), 그래서 조명은 BLEND. 100 -배 벤치 그립니다 MASK -> BLEND (추가 기능): Compat
  far/mid/near/inside 302/589/885/494 -> 302/587/867/464 (데칼 그림자 없음), 모바일 202/358/492/196 -> 202/358/492 /
  193, Forward+ 189/334/496/430 -> 189/343/501/410 (더 이상 인스턴스화된 서페이스가 아닙니다. 실행은 ~ 2%에 따라 다릅니다.) 플레어 오버
  렌즈 변경 (렌즈 클로즈업: 엠블럼 가장자리 만 다릅니다). MSAA 4 x: 호환성 VRAM 70 -> 98 MB에서 1280x720.
- Draco 압축 없음: Godot 4는 읽을 수 없습니다.
- glTF 유효성 검사기 (크로노스, 2.0.0 -dev. 3.10): 모든 48 GLBs에 대한 0 오류 디폴트 팩 (24 배 x game/hi). 목적: tangents 없음
  (MESH_PRIMITIVE_GENERATED_TANGENT_SPACE 경고; 그들을 내보내는 것은 파일을 만들었습니다 ~ 50% 더 크고 비 단위 탄젠트를주었습니다.
  삼각형을 타락시키십시오; 엔진은 수입품에 접선을 만듭니다), 빈 소켓 마디, untextured 놀 물자에 사용되지 않는 UVs.
  정보 만: UNSUPPORTED_EXTENSION (MSFT_lod), UNUSED_OBJECT (오프 장면 LOD 노드),
  URI_GLB (텍스트에서 이미지 / 로 URI).
