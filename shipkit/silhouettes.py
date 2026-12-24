"""Compare two game packs by their FAR silhouettes. Run: python shipkit/silhouettes.py BEFORE AFTER OUT."""
import base64
import csv
from html import escape
import itertools
import json
import statistics
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
import glb


def positions(path):
    """Shipkit's FAR nodes are in ship space. Read positions directly from the GLB binary chunk."""
    js, rest = glb.read(path)
    node = next(n for n in js['nodes'] if n.get('name') == path.stem + '_FAR')
    if any(k in node for k in ('matrix', 'rotation', 'scale')):
        raise ValueError(f'{path}: expected an untransformed FAR mesh')
    return triangles(js, rest, node)


def triangles(js, rest, node):
    """Indexed triangles in node-local coordinates, including all material groups."""

    def array(index):
        a = js['accessors'][index]
        view = js['bufferViews'][a['bufferView']]
        dtype = np.dtype({5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']])
        width = {'SCALAR': 1, 'VEC3': 3}[a['type']]
        offset = 8 + view.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = view.get('byteStride', width * dtype.itemsize)
        return np.ndarray((a['count'], width), dtype=dtype, buffer=rest,
                          offset=offset, strides=(stride, dtype.itemsize))

    return np.concatenate([array(p['attributes']['POSITION'])[array(p['indices']).reshape(-1, 3)]
                           for p in js['meshes'][node['mesh']]['primitives']])


def project(points, pixels=48, samples=4):
    """Centre the bounding rectangle, fit its longer edge to 48 px and rasterise at 4x per axis."""
    lo, hi = points.min(axis=(0, 1)), points.max(axis=(0, 1))
    dim = pixels * samples
    triangles = ((points - (lo + hi) / 2) / max(hi - lo) + .5) * dim - .5
    mask = np.zeros((dim, dim), dtype=bool)
    for tri in triangles:
        a, b, c = tri
        x0, y0 = np.maximum(0, np.ceil(tri.min(axis=0)).astype(int))
        x1, y1 = np.minimum(dim - 1, np.floor(tri.max(axis=0)).astype(int))
        if x0 > x1 or y0 > y1: continue
        dx, dy = b - a
        ex, ey = c - a
        det = dx * ey - dy * ex
        if abs(det) < 1e-8: continue
        x = np.arange(x0, x1 + 1)[None, :] - a[0]
        y = np.arange(y0, y1 + 1)[:, None] - a[1]
        u, v = (x * ey - y * ex) / det, (dx * y - dy * x) / det
        mask[y0:y1 + 1, x0:x1 + 1] |= (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1.0000001)
    return mask.reshape(pixels, samples, pixels, samples).mean(axis=(1, 3))


def load_pack(root):
    ships, masks = {}, {}
    for row in json.loads((root / 'fleet.json').read_text(encoding='utf8')):
        path = root / row['file']
        spec = json.loads(path.with_suffix('.spec.json').read_text(encoding='utf8'))
        key = path.stem
        ships[key] = dict(file=row['file'], role=row['role'], faction=row['faction'], seed=spec['seed'],
                          hull=spec['hull'], nose=spec['nose'], size_m=row['size_m'], parts=spec['parts'])
        for field in ('family', 'family_seed', 'variant'):
            if field in spec: ships[key][field] = spec[field]
        tri = positions(path).astype(float)
        # glTF is Y up, +X forward. In plan view -Z points to port.
        masks[key] = {'top': project(tri[:, :, (0, 2)] * [1, -1]), 'side': project(tri[:, :, (0, 1)])}
    return ships, masks


def overlap(a, b):
    return 100 * float(np.minimum(a, b).sum() / np.maximum(a, b).sum())


def pairs(ships, masks):
    rows = []
    for left, right in itertools.combinations(sorted(ships), 2):
        a, b = ships[left], ships[right]
        if a['role'] != b['role']: continue
        factions = sorted((a['faction'], b['faction']))
        group = factions[0] if factions[0] == factions[1] else '/'.join(factions)
        for view in ('top', 'side'):
            scores = [overlap(m[left][view], m[right][view]) for m in masks]
            rows.append(dict(role=a['role'], group=group, view=view, left=left, right=right,
                             before=scores[0], after=scores[1], delta=scores[1] - scores[0]))
    return rows


def _thumbnail(a, b):
    """White overlap, teal left only, amber right only. Embed lossless images for offline viewing."""
    common = np.minimum(a, b)
    rgb = (np.array([17, 29, 43]) + common[..., None] * [206, 204, 201]
           + (a - common)[..., None] * [68, 193, 158] + (b - common)[..., None] * [237, 147, 50])
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))
    pixels = b''.join(b'\0' + row.tobytes() for row in rgb[::-1].astype('uint8'))
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', *a.shape, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(pixels)) + chunk(b'IEND', b''))
    return '<img alt="겹쳐 본 윤곽" src="data:image/png;base64,' + base64.b64encode(png).decode() + '">'


def report(ships, masks, summary):
    """All strata, including unchanged pairs and regressions. The median example may be either neighbour."""
    names = dict(carrier='항모', transport='수송선', freighter='대형 화물선',
                 vanguard='이지스', corsair='커세어', sovereign='소버린', top='상면', side='측면')
    def name(key): return escape(names.get(key, key))
    def sample(stat, version, label):
        left, right = stat[version + '_' + label + '_pair'].split()
        view = stat['view']
        image = _thumbnail(masks[version][left][view], masks[version][right][view])
        return (f'<td>{image}<strong>{stat[version + "_" + label]:.1f}%</strong>'
                f'<a href="#{escape(left)}">{escape(left)}</a> · <a href="#{escape(right)}">{escape(right)}</a></td>')
    html = ["""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Shipkit · 함선 윤곽 비교</title><style>
body{background:#0b131f;color:#dfe9f4;font:15px/1.6 system-ui,sans-serif;margin:4vw auto;width:min(1180px,94%)}
small,a{color:#9ab2c9}a{text-decoration:none}a:hover{text-decoration:underline}a+a,.up{color:#feb05d}
a:first-of-type,.down,h2{color:#55dec9}h1{margin:.2em 0}h2{margin:2em 0 .5em}p{color:#b8cadd}
div{overflow:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{border-bottom:1px solid #24364b;padding:12px 6px;text-align:center;white-space:nowrap}
td{font-size:13px}th{background:#17263a}td:first-child{text-align:left}tr:target,tr:hover{background:#182c3b}
img{display:block;width:144px;height:100px;object-fit:cover;margin:0 auto;image-rendering:pixelated}
strong{display:block;font-size:17px}#ships td{text-align:left}#ships img{width:110px;height:80px}
</style><body><small>SHIPKIT　 /　 FAR　 ·　 48 PX</small><h1>함선 윤곽 비교</h1>""",
            f'<p>{len(ships)}척 중 {sum(s["rerolled"] for s in ships.values())}척의 최종 씨앗이 달라졌습니다. '
            '<a href="#ships">선체와 씨앗 목록</a></p>',
            '<p>흰색은 겹친 부분, <span class="down">민트색은 왼쪽 이름</span>, '
            '<span class="up">주황색은 오른쪽 이름</span>의 배에만 있는 부분입니다. '
            '마지막 두 열은 같은 파일 쌍의 겹침률이 낮아지거나 높아진 건수입니다. '
            '중앙값과 최대값의 대표 쌍은 전후에 따로 골랐습니다. 수치는 식별률과 다릅니다.</p>']
    for role, stats in itertools.groupby(summary, key=lambda s: s['role']):
        html.append(f'<h2>{name(role)}</h2><div><table><tr><th>세력 · 시점</th><th>중앙값 근처 · 전</th>'
                    '<th>중앙값 근처 · 후</th><th>최대 · 전</th><th>최대 · 후</th><th>감소</th><th>증가</th></tr>')
        for stat in stats:
            group = ' · '.join(name(f) for f in stat['group'].split('/'))
            html.append(f'<tr><td>{group}<br>{name(stat["view"])} · {stat["count"]}쌍</td>')
            html.extend(sample(stat, v, label) for label in ('median', 'max') for v in ('before', 'after'))
            html.append(f'<td class="down">{stat["lower"]}</td><td class="up">{stat["higher"]}</td></tr>')
        html.append('</table></div>')
    html.append('<h2>같은 번호의 배</h2><p>민트색은 수정 전, 주황색은 수정 후입니다. '
                '모든 장착 위치와 부품은 ships.json에 기록했습니다.</p><div><table id="ships">'
                '<tr><th>파일 · 세력</th><th>씨앗</th><th>선체 · 기수</th><th>상면</th><th>측면</th></tr>')
    for k, ship in ships.items():
        a, b = ship['before'], ship['after']
        seed = escape(str(a['seed'])) + (f'<br><span class="up">→ {escape(str(b["seed"]))}</span>' if ship['rerolled'] else '')
        parts = '<br>'.join(escape(f'{s["hull"]} · {s["nose"]}') for s in (a, b))
        html.append(f'<tr id="{escape(k)}"><td>{escape(k)}<br>{name(a["faction"])}</td><td>{seed}</td><td>{parts}</td>')
        for view in ('top', 'side'):
            html.append('<td>' + _thumbnail(masks['before'][k][view], masks['after'][k][view]) + '</td>')
        html.append('</tr>')
    return '\n'.join(html) + '</table></div></body></html>'


def compare(before, after, out):
    a, ma = load_pack(before)
    b, mb = load_pack(after)
    if a.keys() != b.keys() or any((a[k]['role'], a[k]['faction']) != (b[k]['role'], b[k]['faction']) for k in a):
        raise ValueError('Compare packs with matching file names, roles and factions')
    rows = pairs(a, (ma, mb))
    if not rows: raise ValueError('At least two ships of the same role are required')
    out.mkdir(parents=True, exist_ok=True)
    ships = {k: dict(before=a[k], after=b[k], rerolled=a[k]['seed'] != b[k]['seed']) for k in sorted(a)}
    (out / 'ships.json').write_text(json.dumps(ships, indent=2), encoding='utf8')
    groups = {}
    for row in rows:
        key = row['role'], row['group'], row['view']
        groups.setdefault(key, []).append(row)
    summary = []
    for (role, group, view), entries in sorted(groups.items()):
        stats = dict(role=role, group=group, view=view, count=len(entries),
                     lower=sum(e['delta'] < -1e-6 for e in entries), higher=sum(e['delta'] > 1e-6 for e in entries))
        for version in ('before', 'after'):
            mid = statistics.median(e[version] for e in entries)
            for label, sample in [('median', min(entries, key=lambda e: abs(e[version] - mid))),
                                  ('max', max(entries, key=lambda e: e[version]))]:
                stats[version + '_' + label] = round(mid if label == 'median' else sample[version], 3)
                stats[version + '_' + label + '_pair'] = sample['left'] + ' ' + sample['right']
        summary.append(stats)
    for name, data in [('pairs', rows), ('summary', summary)]:
        with (out / (name + '.csv')).open('w', newline='', encoding='utf8') as f:
            writer = csv.DictWriter(f, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
    np.savez_compressed(out / 'masks.npz', **{f'{version}_{k}_{v}': image for version, masks in
                        [('before', ma), ('after', mb)] for k, views in masks.items() for v, image in views.items()})
    (out / 'index.html').write_text(report(ships, dict(before=ma, after=mb), summary), encoding='utf8')
    print(f'{len(ships)} ships, {sum(s["rerolled"] for s in ships.values())} changed seeds, {len(rows)} pair views')


if __name__ == '__main__':
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    compare(*(Path(p) for p in sys.argv[1:]))
