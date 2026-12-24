extends RefCounted
# On-screen text is Korean (the owner's language; Godot draws Hangul from a system font, as the default font has
# none); the --auto summary printed and saved stays English (measurements are compared against it).
const COMMAND_HELP := "클릭·끌기  선택     우클릭  이동·공격     H  정지     F  초점     Esc  해제"
const CAMERA_HELP := "T  추적    C  교전    WASD·QE·휠·가운데 끌기  카메라    Space  일시정지    + / −  배속    F3  통계"
const FLIGHT_HELP := "W S: 스로틀 (누르고 있기)   X: 멈춤   A D: 선회   R F: 오르기·내리기   N B: 다음·이전 배   Esc: 메뉴\n" + \
		"왼쪽 클릭·Ctrl 사격   오른쪽 클릭·T 과녁   G 자동 사격   M 소리   가운데 끌기 둘러보기   휠 확대   V 뒤에서"
const WORLD_NAMES := {"terran":"지구형", "gas":"가스", "ice":"빙하", "desert":"사막", "ocean":"해양", "lava":"용암"}
const MOON_NAMES := {"rock":"암석형", "ice":"얼음형", "volcanic":"화산형"}
const KO := {
	"fighter": "전투기", "corvette": "코르벳", "frigate": "호위함", "destroyer": "구축함", "cruiser": "순양함",
	"battleship": "전함", "carrier": "항모", "transport": "운송선", "miner": "채굴선", "freighter": "화물선",
	"regular": "이지스", "outlaw": "커세어", "sovereign": "소버린", "cannon": "포", "laser": "레이저", "railgun": "레일건",
	"missile": "미사일", "rail_cannon": "레일포", "rotary": "개틀링", "rocket": "로켓", "prism_beam": "프리즘 빔",
	"torpedo": "중어뢰", "vls": "수직 발사 미사일",
	"turret": "포탑", "fixed": "고정",
}
const SHOT_KO := {"regular": "하늘색", "outlaw": "주황", "sovereign": "청록"}    # shot colours (ship.gd SHOT)

static func camera(tracking, watch: bool) -> String:
	if tracking.touring:
		return "자동 시점"
	var ships: Array = tracking.subjects
	if ships.is_empty():
		return "자유 시점" if watch else ""
	var role := ko(ships[0].role)
	if tracking.opponent != null:
		var other = tracking.opponent
		return "교전   %s ↔ %s" % [role, ko(other.role)]
	if ships.size() > 1:
		return "편대 추적   %d척" % ships.size()
	return "함선 추적   %s" % role

static func clock(t: float) -> String:
	return "%d:%02d" % [floori(t / 60.0), floori(t) % 60]

static func moon_name(body) -> String:
	return "위성 %d" % body.moon_number if body.moon_number > 0 else "위성"

static func body_name(body) -> String:
	if body.spec.kind == "star":
		return "항성"
	if body.spec.kind == "moon":
		var host: String = WORLD_NAMES.get(body.moon_host_kind, "")
		return moon_name(body) if host.is_empty() else "%s 행성의 %s" % [host, moon_name(body)]
	return "%s 행성" % WORLD_NAMES[body.spec.kind]

static func ko(word: String) -> String:
	return String(KO.get(word, word))

static func side_ko(looks: Array) -> String:
	return "·".join(PackedStringArray(looks.map(func(l): return ko(l))))

# a Korean particle after a word: a (after a final consonant) or b (after a vowel), as 을/를, 이/가
static func josa(word: String, a: String, b: String) -> String:
	var c := word.unicode_at(word.length() - 1) if word != "" else 0
	var batchim := c >= 0xAC00 and c <= 0xD7A3 and (c - 0xAC00) % 28 != 0
	return word + (a if batchim else b)
