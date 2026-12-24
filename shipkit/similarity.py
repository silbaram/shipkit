"""Read-only inspection of a game pack. Usage: python shipkit/similarity.py PACK REPORT_DIR."""
import argparse
import csv
import itertools
import json
from collections import Counter
from html import escape
from pathlib import Path

from silhouettes import load_pack, overlap, _thumbnail

LABEL = {'candidate': '유사 후보', 'family': '같은 계열의 다른 형식',
         'equipment': '같은 구성, 다른 윤곽', 'outline': '비슷한 윤곽, 다른 장비', 'other': '기타'}


def mounts(ship):
    # Include the mount, part and overrides. Keep repeated identical parts as separate installations.
    return Counter(json.dumps(p, sort_keys=True) for p in ship['parts'])


def changes(a, b):
    def label(key):
        part = json.loads(key)
        extra = ', '.join(f'{k}={v}' for k, v in part.items() if k not in ('use', 'at'))
        return f"{part['at']} {part['use']}" + (f' ({extra})' if extra else '')
    return ', '.join(label(key) for key in sorted((a - b).elements()))


def rank(ships, masks, contour=90, equipment=70):
    rows = []
    parts = {k: mounts(v) for k, v in ships.items()}
    for left, right in itertools.combinations(sorted(ships), 2):
        a, b = ships[left], ships[right]
        if a['role'] != b['role']: continue
        x, y = parts[left], parts[right]
        union = sum((x | y).values())
        score = 100 * sum((x & y).values()) / union if union else 100.0
        top, side = (overlap(masks[left][v], masks[right][v]) for v in ('top', 'side'))
        close = min(top, side) >= contour
        same = a['hull'] == b['hull'] and a['nose'] == b['nose'] and x == y
        siblings = (a.get('family') and a.get('family') == b.get('family') and a['faction'] == b['faction']
                    and a.get('family_seed') is not None and a.get('family_seed') == b.get('family_seed')
                    and a.get('variant') != b.get('variant'))
        if siblings: status = 'family'
        elif close: status = 'candidate' if score >= equipment else 'outline'
        else: status = 'equipment' if same else 'other'
        rows.append(dict(role=a['role'], left=left, right=right, category=status, top=top, side=side,
                         mounts=score, same_recipe=same, left_only=changes(x, y), right_only=changes(y, x)))
    return sorted(rows, key=lambda r: (-min(r['top'], r['side']), -r['mounts'], r['left'], r['right']))


def report(pack, out, contour=90, equipment=70):
    ships, masks = load_pack(pack)
    rows = rank(ships, masks, contour, equipment)
    if not rows: raise ValueError('At least two ships of the same role are required')
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'similarity.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    html = ['''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Shipkit · 유사한 함선 찾기</title><style>
body{margin:48px auto;width:min(94%,1160px);background:#0b131f;color:#dfe9f4;font:15px/1.65 system-ui,sans-serif}
h2,b{color:#55dec9}h2{margin-top:48px}small,p{color:#acbfd5}b:nth-of-type(2){color:#feb05d}
section{display:grid;grid-template-columns:2fr 1fr 1fr 2fr;align-items:center;gap:16px;padding:16px;border-top:1px solid #29374b}
figure{text-align:center;margin:0;font-variant-numeric:tabular-nums}img{width:144px;height:100px;object-fit:cover;image-rendering:pixelated}
article{overflow-wrap:anywhere}a{color:#8fc8ff}@media(max-width:800px){section{grid-template-columns:1fr 1fr}article{grid-column:1/-1}}
</style><body><small>SHIPKIT　 /　 12　 ·　 48 PX</small><h1>유사한 함선 찾기</h1>''',
            f'<p>{len(ships)}척 · 같은 함종 {len(rows):,}쌍　 <a href="similarity.csv">전체 비교표</a></p>',
            f'<p>위와 옆 모두 {contour:g}% 이상 겹치고 장착 구성이 {equipment:g}% 이상 일치하는 쌍을 먼저 봅니다. '
            '장착 구성은 두 함선에서 부품·위치·설정이 모두 같은 항목이 합집합에서 차지하는 비율입니다. '
            '윤곽은 각 방향에서 긴 축을 48픽셀에 맞추므로 실제 길이도 함께 확인하세요. '
            '같은 계열과 씨앗에서 장비만 바꾼 형식은 별도로 모았습니다. 모델을 다시 뽑지 않습니다.</p>',
            '<p>흰색은 공통 부분입니다. 민트색과 주황색은 각각 첫째 배와 둘째 배에서만 보이는 부분입니다. '
            '각 분류는 두 방향 중 낮은 겹침률이 큰 순으로 최대 30쌍을 표시합니다.</p>']
    for status, label in LABEL.items():
        if status == 'other': continue
        group = [r for r in rows if r['category'] == status]
        html.append(f'<h2>{label} · {len(group)}쌍</h2>')
        for r in group[:30]:
            html.append('<section><article>')
            for key in ('left', 'right'):
                k = r[key]
                s = ships[k]
                html.append(f'<b>{escape(k)} {escape(s.get("variant", ""))}</b><br>'
                            f'<small>{escape(s["hull"])} · {escape(s["nose"])} · {s["size_m"][0]:g} m</small><br>')
            html.append('</article>')
            for view, title in [('top', '상면'), ('side', '측면')]:
                img = _thumbnail(masks[r['left']][view], masks[r['right']][view])
                html.append(f'<figure>{img}<figcaption>{title} {r[view]:.1f}%</figcaption></figure>')
            html.append(f'<article>장착 구성 {r["mounts"]:.1f}%<br>')
            for key in ('left_only', 'right_only'):
                html.append(f'<b>{escape(r[key] or "—")}</b><br>')
            html.append('</article></section>')
    (out / 'similarity.html').write_text('\n'.join(html) + '</body></html>', encoding='utf8')
    print(len(rows), 'pairs', dict(Counter(r['category'] for r in rows)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--contour', type=float, default=90)
    parser.add_argument('--equipment', type=float, default=70)
    args = parser.parse_args()
    if not all(0 <= v <= 100 for v in (args.contour, args.equipment)):
        parser.error('thresholds must be percentages from 0 to 100')
    report(args.pack, args.out, args.contour, args.equipment)
