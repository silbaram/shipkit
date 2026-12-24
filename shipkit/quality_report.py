"""Self-contained, offline inspection report. All pack text is escaped."""
from collections import Counter
from html import escape
from silhouettes import _thumbnail

LABEL = dict(kept='기존 후보', new='새 후보', candidate='유사 후보', resolved='후보 해제', duplicate='형상 중복',
             collision='동시 선회 간섭', feature='필수 장비 누락', design='세력 규칙', detached='접합 끊김',
             rebuild='단독 빌드 차이', side='좌우 배치', geometry='조립 형상과 GLB 차이')
STYLE = """<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Shipkit · 생성 품질 검사</title><style>
body{background:#0b1420;color:#e3edf5;font:15px/1.6 system-ui,sans-serif;margin:4vw auto;width:min(1180px,94%)}
a,small,summary,p{color:#a8bed1}a:hover,summary:hover,h2,b{color:#51debf}summary{cursor:pointer;padding:10px 0}
h1,h2{margin:10px 0}section{margin:3em 0;border-top:1px solid #466274;padding-top:1em}
div{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:10px 12px;text-align:left;border-bottom:1px solid #26384a;white-space:nowrap}
th{background:#182a3e}tr:target,tr:hover{background:#183245}strong{color:#ffb564}.fail{color:#ff8d8d}
code{font-size:13px;color:#bdd3e5}img{width:96px;vertical-align:middle;image-rendering:pixelated}
nav{display:flex;gap:1em;flex-wrap:wrap}td.wrap{white-space:normal;min-width:250px}
</style><body><small>SHIPKIT　 /　 QUALITY　 ·　 LOD0 + FAR</small><h1>함선 생성 품질</h1>"""


def table(head, rows):
    return ('<div><table><tr>' + ''.join(f'<th>{s}</th>' for s in head) + '</tr>' + ''.join(rows) + '</table></div>')


def score(now, old=None):
    return f'{old:.1f} → <b>{now:.1f}</b>' if old is not None else f'{now:.1f}'


def section(i, data, images):
    sample, base, ships = data['sample'], data['baseline'], data['ships']
    counts = Counter(p['status'] for p in data['pairs'])
    html = [f'<section id="pack{i}"><h2>{i} · {escape(data["pack"])}</h2>',
            f'{len(ships)}척 · 비교 {len(data["pairs"]):,}쌍 · 같은 계열의 다른 형식 {counts["family"]}쌍 · '
            f'포탑 {sum(s["turret_pairs"] for s in ships.values())}쌍 · 단독 재생성 {sum(s["rebuilt"] for s in ships.values())}척']
    if base:
        changed = sum(row[-1] != base['roster'][k][-1] for k, row in sample['roster'].items())
        html.append(f'<p>기준 {len(base["candidates"])}쌍 → 현재 {len(sample["candidates"])}쌍　'
                    f'기존 {counts["kept"]} · <strong>신규 {counts["new"]}</strong> · 해제 {counts["resolved"]}　'
                    f'최종 씨앗 변경 {changed}척</p>')
    failures, roster = [], []
    for key, ship in ships.items():
        name, seed = escape(ship['file']), escape(ship['seed'])
        if base and base['roster'][key][-1] != ship['seed']:
            seed = escape(base['roster'][key][-1]) + ' → ' + seed
        for kind, where in ship['issues']:
            failures.append(f'<tr><td>{name}<br>{seed}</td><td class="fail">{LABEL[kind]}</td>'
                            f'<td class="wrap">{escape(where)}</td><td><code>{escape(ship["command"])}</code></td></tr>')
        result = '차이' if any(k == 'rebuild' for k, _ in ship['issues']) else '일치' if ship['rebuilt'] else '—'
        roster.append(f'<tr id="s{i}-{escape(key)}"><td>{name}<br>{escape(ship["faction"])} · {escape(ship["variant"] or "기본")}</td>'
                      f'<td>{seed}</td><td>{ship["turret_pairs"]}</td><td>{result}</td><td><code>{escape(ship["command"])}</code></td></tr>')
    if failures:
        html.append(table(['파일 · 씨앗', '실패', '문제 위치', '재현 명령'], failures))
    else:
        html.append('<p><b>검사 실패 0건</b></p>')
    for statuses in (('duplicate', 'new', 'kept', 'candidate'), ('resolved',)):
        rows = []
        for pair in data['pairs']:
            if pair['status'] not in statuses: continue
            left, right = pair['left'], pair['right']
            names = '<br>'.join(f'<a href="#s{i}-{escape(k)}">{escape(k)}</a> · {escape(ships[k]["seed"])}' for k in (left, right))
            nums = [score(pair[k], pair['previous'][j] if pair['previous'] else None)
                    for j, k in enumerate(('top', 'side', 'mounts'))]
            views = ''.join('<td>' + _thumbnail(images[left][v], images[right][v]) + ' ' + nums[j] + '</td>'
                            for j, v in enumerate(('top', 'side')))
            rows.append(f'<tr><td><strong>{LABEL[pair["status"]]}</strong></td><td>{names}</td>{views}<td>{nums[2]}</td></tr>')
        if rows:
            block = table(['구분', '함선 · 씨앗', '상면 %', '측면 %', '장비 %'], rows)
            html.append(f'<details><summary>후보 해제 {len(rows)}쌍</summary>{block}</details>' if 'resolved' in statuses else block)
    stats = []
    for group, values in sample['stats'].items():
        before = base['stats'].get(group) if base else None
        nums = ''.join('<td>' + score(n, before[j] if before else None) + '</td>' for j, n in enumerate(values[1:], 1))
        stats.append(f'<tr><td>{escape(group)}</td><td>{values[0]}</td>{nums}</tr>')
    if stats:
        html.append('<details open><summary>함종 · 세력별 겹침률 (%)　same은 같은 세력, cross는 다른 세력입니다.</summary>'
                    + table(['표본', '쌍', '상면 중앙', '상면 P95', '상면 최대', '측면 중앙', '측면 P95', '측면 최대'], stats) + '</details>')
    html.append('<details><summary>함선별 씨앗과 재현 명령</summary>' +
                table(['파일 · 형식', '최종 씨앗', '포탑 쌍', '단독 빌드', '재현 명령'], roster) + '</details></section>')
    return ''.join(html)


def page(reports, images):
    ships = [s for d in reports for s in d['ships'].values()]
    failures = sum(len(s['issues']) for s in ships)
    verdict = f'<strong class="fail">실패 {failures}건</strong>' if failures else '<b>통과</b>'
    links = ''.join(f'<a href="#pack{i}">{escape(d["pack"])}</a>' for i, d in enumerate(reports, 1))
    return (STYLE + f'{verdict}　{len(reports)}개 묶음 · 총 {len(ships)}개 파일 · 단독 재생성 {sum(s["rebuilt"] for s in ships)}개'
            '<p>접합·필수 특징·선회·원본 형상 중복·재생성 차이는 실패입니다. 포탑 쌍은 좌우 5°, 상하 15° 간격에서 시작해 간섭 가능 구간을 2.5°·7.5° 이하로 좁혀 검사합니다.<br>'
            '같은 함종에서 두 윤곽이 각각 90% 이상 겹치고 장비가 70% 이상 같으면 검토 후보입니다. 같은 계열의 다른 형식은 분포에서 뺍니다.<br>'
            '흰색은 겹치는 부분, <b>민트색은 첫 번째 배</b>, <strong>주황색은 두 번째 배</strong>에만 있는 부분입니다.</p>'
            f'<nav>{links}<a href="issues.csv">실패 CSV</a><a href="quality.json">전체 JSON</a></nav>'
            + ''.join(section(i, d, m) for i, (d, m) in enumerate(zip(reports, images), 1)) + '</body></html>')
