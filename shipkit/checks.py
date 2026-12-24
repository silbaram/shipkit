"""Two checks: role recipes still hold (build only), and exported GLBs read back cleanly."""
import os, re, glob, hashlib
import bpy, roles, balance, export, arcs, glb
import catalog
from geometry import mesh
from validation.design import design_problems, design_signatures, wear_problems
from profiles import ROLES

ASYM_COM = .12    # a corsair's one-sided boom/bay may move its centre at most this share of its width off the centre
                  # line (design_system/04_shipkit_blueprint.md: the asymmetric balance limit)

def check_roles(per_role=15, role_list=ROLES, contacts=None, variant=None, wear=False, look=None):
    """Build per_role ships of each role and test them against their recipe.
    Returns (ships built, failures, stats). A ship fails when it breaks its recipe, is out of proportion
    without being an allowed odd ship, has a weapon that can't fire, asked for weapons and got none, (a corsair's
    one-sided parts) has its centre more than ASYM_COM of its width off the centre line, has more game LOD0
    triangles than its recipe's "tris" budget (design_system game_lod0_tris_target) or has lamps but no nav pair
    (design_system checklist 5: port red, starboard green).
    Fewer weapons than asked (a short hull segment fits fewer guns) and ships under the tri target's low end are
    counted, not failed."""
    signatures = design_signatures()
    fails = []; total = 0; st = {'wild': 0, 'rebuilt': 0, 'fewer_weapons': 0, 'light': 0}
    for role in role_list:
        platforms = {}
        for k, seed, settings in roles.builds(role, per_role, variant, wear, look):
            sp, ob, s, res, bal = balance.build_role(role, seed, extra=settings)
            if contacts is not None:
                for hit in res['contacts']:
                    contacts.writerow((f'{role}_{k+1:02d}.glb', sp['seed'], *hit))
            got = len(arcs.weapons_of(res, s.get('symmetry_y'))); want = export.expected_weapons(sp)
            bad = roles.check(sp, mesh.measure(ob))
            bad += design_problems(sp, ob, s, res, signatures)
            if wear: bad += wear_problems(ob, s, res['names'])
            if variant:
                platform = (sp['hull'], sp['nose'], sp['size'], sp['engines'], s['proportions'], s['chamfer'],
                            sp['marks'].get('number'),
                            [p for p in sp['parts'] if p['use'].startswith(('nacelle', 'arm_'))])
                if platforms.setdefault(seed, platform) != platform: bad.append('family platform changed')
                if got != want: bad.append(f"variant lost a weapon ({got}/{want})")
                cells = sum(p['use'] == 'vls_cells' for p in sp['parts'])
                if sum(a.get('launcher') == 'vls' for a in res['arcs']) != cells:
                    bad.append('expected one VLS socket per launcher bank')
                if sp['variant'] in ('recon', 'survey', 'patrol') and not any(n.startswith('sensor@') for n in res['names']):
                    bad.append('missing sensor array')
            if want and not got: bad.append('weapons missing')
            if res.get('asym') and abs(res['com'].y) > ASYM_COM * ob.dimensions.y:
                bad.append(f"lopsided: centre {abs(res['com'].y) / ob.dimensions.y:.0%} of the width off the centre line")
            bad += [b + ' (unbalanced)' for b in (bal['bad'] if not bal['wild'] else [])]
            bad += [b + " (can't fire)" for b in bal['blocked']]
            bad += [b + ' (over budget)' for b in bal['heavy']]
            bad += bal['unlit']
            lo = (roles.recipe_for(role, s.get('look')).get('tris') or [0])[0]
            st['light'] += res['tris'] < lo
            total += 1; st['wild'] += bal['wild']; st['rebuilt'] += bal['tries'] - 1; st['fewer_weapons'] += 0 < got < want
            if bad: fails.append({'role': role, 'seed': seed, **settings, 'bad': bad})
    return total, fails, st

def verify_dir(d):
    """Re-import every GLB in d and compare with fleet.json. Returns (rows, problems)."""
    path = os.path.join(d, 'fleet.json')
    if not os.path.exists(path): raise SystemExit(f'no fleet.json in {d}: is this a pack folder made by "shipkit.py build"?')
    man = {m['file']: m for m in catalog.load_json(path, 'fleet.json')}; rows = []; problems = []
    for f in sorted(glob.glob(os.path.join(d, '*.glb'))):
        mesh.reset_scene()
        bpy.ops.import_scene.gltf(filepath=f)
        meshes = [o for o in bpy.data.objects if o.type == 'MESH']; socks = [o for o in bpy.data.objects if o.name.startswith('socket_')]
        col = lambda o: o.name.endswith('-convcolonly'); lod = lambda o: re.search(r'_(LOD\d+|FAR)$', o.name)   # out-of-scene meshes
        main = [o for o in meshes if not col(o) and not lod(o) and o.parent is None][0]
        js = glb.read(f)[0]; lods, lods_in_scene = glb.ship_lods(js, main.name)   # MSFT_lod levels, in order
        uris = [im.get('uri') for im in js.get('images', [])]           # None: the image is inside the GLB
        ntris = {n['name']: sum(js['accessors'][p['indices']]['count'] // 3 for p in js['meshes'][n['mesh']]['primitives'])
                 for n in js['nodes'] if 'mesh' in n and 'name' in n}      # triangles as stored: Blender's importer drops a
        tris = lambda o: ntris.get(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))   # face doubled back on another (Decimate)
        m = man.get(os.path.basename(f), {})
        tur = m.get('turrets', []); up = {}                         # turning guns: ship > turret > gun > socket
        for t in tur: up.update({t['node']: main.name, t['gun']: t['node'], t['socket']: t['gun']})
        r = {'file': os.path.basename(f), 'meshes': len(meshes), 'sockets': len(socks), 'lods': len(lods), 'textures': len(uris), 'embedded': None in uris,
             'uv': all(len(o.data.uv_layers) > 0 for o in meshes if not col(o)),
             'paint': all('COLOR_0' in p['attributes'] for g in js['meshes'] if not g.get('name', '').endswith('_col')
                          for p in g['primitives']),                    # the ship's paint and occlusion, per vertex
             'len_m': round(main.dimensions.x, 2),
             'turrets': len(tur),
             'parented': all(o.parent and o.parent.name == up.get(o.name, main.name) for o in meshes + socks if o != main and not lod(o))
                         and not any(o.parent for o in meshes if lod(o))}   # LOD meshes stand alone, out of the scene
        bad = []
        windows = main.data.materials.find('hull_lights')
        if windows >= 0 and not export.lit_windows(main.data, windows):
            bad.append('cabin UVs miss the lit windows')
        tl = sum(len(v) for t in tur for v in t.get('lod_tris', {}).values())   # turret heads' and guns' own LODs
        r['turret_lods'] = tl
        nf = 1 + len(m['far'].get('lod_tris', [])) if 'far' in m else 0   # the far mesh and its own LODs
        if m and r['meshes'] != len(m['tris']) + 2 * len(tur) + tl + nf:   # tris: LOD0, the LOD meshes, COL; a head and a gun per turret
            bad.append(f"meshes {r['meshes']}!={len(m['tris']) + 2 * len(tur) + tl + nf}")
        if nf:                                                     # far mesh: out of the scene, named in the ship's extras
            fm = m['far']; fo = bpy.data.objects.get(fm['node']); r['far_tris'] = tris(fo) if fo else None
            if fo is None or fo.type != 'MESH': bad.append(f"far mesh {fm['node']} missing")
            else:
                if tris(fo) != fm['tris']: bad.append(f"far mesh tris {tris(fo)} != {fm['tris']}")
                fn = [n for n in js['nodes'] if n.get('name') == fm['node']][0]   # one primitive each: hull, glow (engines)
                fmat = [js['materials'][p['material']]['name'] for p in js['meshes'][fn['mesh']]['primitives']]
                mn = [n for n in js['nodes'] if n.get('name') == main.name][0]  # hull: the window material on a ship with windows
                want = ['hull_lights' if any(js['materials'][p['material']]['name'] == 'hull_lights' for p in js['meshes'][mn['mesh']]['primitives'])
                        else 'hull', 'exhaust_burn']
                if fmat != want: bad.append(f"far mesh materials {fmat} != {', '.join(want)}")
                if fo.parent: bad.append('far mesh parented')
                fl, fl_in = glb.ship_lods(js, fm['node']); fe = fo.get('lod_error_m'); fe = list(fe) if fe is not None else []
                if fl_in: bad.append('far LOD meshes in the scene')
                ft = [tris(bpy.data.objects[n]) if n in bpy.data.objects else None for n in fl]
                if ft != fm.get('lod_tris', []): bad.append(f"far LOD tris {ft} != {fm.get('lod_tris')}")
                if [round(x, 4) for x in fe] != fm.get('lod_error_m', []) or any(b <= a for a, b in zip([fm['error_m']] + fe, fe)):
                    bad.append(f"far lod_error_m {fe} (from {fm['error_m']}) not growing or != fleet.json {fm.get('lod_error_m')}")
            if glb.in_scene(js, fm['node']): bad.append('far mesh in the scene: drawn over the ship')
            if main.get('far_node') != fm['node'] or abs(main.get('far_m', 0) - fm['distance_m']) > 1e-3:
                bad.append(f"ship extras far_node/far_m {main.get('far_node')}/{main.get('far_m')} != fleet.json")
        for t in tur:
            two = [bpy.data.objects.get(t[k]) for k in ('node', 'gun')]
            if any(o is None or o.type != 'MESH' for o in two): bad.append(f"turret {t['node']} or its gun missing"); continue
            if sum(tris(o) for o in two) != t['tris']: bad.append(f"turret {t['node']} tris differ from fleet.json")
            for k, o in zip(('head', 'gun'), two):                 # MSFT_lod levels of their own, out of the scene
                ls, ins = glb.ship_lods(js, o.name); want = [f'{o.name}_LOD{i + 1}' for i in range(len(t['lod_tris'][k]))]
                if ls != want: bad.append(f"{o.name}: MSFT_lod levels {ls} != {want}")
                if ins: bad.append(f'{o.name}: LOD meshes in the scene')
                got = [tris(bpy.data.objects[n]) for n in ls if n in bpy.data.objects]
                if got != t['lod_tris'][k]: bad.append(f"{o.name}: LOD tris {got} != {t['lod_tris'][k]}")
                e = list(o.get('lod_error_m', []))
                if [round(v, 4) for v in e] != t['lod_error_m'][k] or any(b <= a for a, b in zip(e, e[1:])):
                    bad.append(f"{o.name}: lod_error_m {e} != {t['lod_error_m'][k]} or not growing")
        if m:
            want = [f'{main.name}_LOD{i}' for i in range(1, len(m['tris']) - 1)]
            if lods != want: bad.append(f"MSFT_lod levels {lods} != {want}")
            if lods_in_scene: bad.append('LOD meshes in the scene: drawn over the ship')
            got = {'LOD0': tris(main), **{f'LOD{i + 1}': tris(bpy.data.objects[n]) for i, n in enumerate(lods) if n in bpy.data.objects}}
            for k, v in got.items():
                if v != m['tris'].get(k): bad.append(f"{k} tris {v}!={m['tris'].get(k)}")
        if m:
            want = {f'socket_engine_{i}' for i in range(m['expected_engines'])} | {w['socket'] for w in m['weapons']}
            want |= {l['socket'] for l in m.get('lights', [])}
            have = {o.name for o in socks}
            if have != want: bad.append(f"sockets {sorted(have ^ want)} differ from fleet.json")
            for w in m['weapons']:
                o = bpy.data.objects.get(w['socket'])
                if o is None: continue
                if list(o.get('traverse', [])) != w.get('traverse', []):
                    bad.append(f"{w['socket']}: traverse differs from fleet.json")
                if 'arc' in w and list(o.get('arc', [])) != [a for pair in w['arc'] for a in pair]:
                    bad.append(f"{w['socket']}: arc differs from fleet.json")
                if o.get('launcher') != w.get('launcher') or abs(o.get('launch_lift_m', 0) - w.get('launch_lift_m', 0)) > 1e-4:
                    bad.append(f"{w['socket']}: launcher or lift differs from fleet.json")
                if w.get('launcher') == 'vls' and o.get('launch_lift_m', 0) <= 0:
                    bad.append(f"{w['socket']}: missing VLS clearance")
            for l in m.get('lights', []):                          # lamps: flare points with their light, colour, blink
                o = bpy.data.objects.get(l['socket'])
                if o is None: continue
                if o.get('light') != l['light'] or o.get('color') is None or ('blink' in l) != (o.get('blink') is not None):
                    bad.append(f"{l['socket']}: extras light/color/blink differ from fleet.json")
            mats = {mt['name'] for mt in js.get('materials', [])}
            if m.get('lights') and 'lights' not in mats: bad.append("lamps listed but no 'lights' material")
            mk = m.get('markings') or {}                           # decals: blended by the atlas' alpha, in LOD0
            if mk.get('tris'):
                lm = [mt for mt in js['materials'] if mt['name'] == 'lights']
                if not lm or lm[0].get('alphaMode') != 'BLEND': bad.append("markings, but no 'lights' material with alphaMode BLEND")
                else:
                    li = js['materials'].index(lm[0]); mn = [n for n in js['nodes'] if n.get('name') == main.name][0]
                    n0 = sum(js['accessors'][p['indices']]['count'] // 3 for p in js['meshes'][mn['mesh']]['primitives'] if p.get('material') == li)
                    if n0 < mk['tris']: bad.append(f"markings: {mk['tris']} tris listed, the ship's 'lights' surface has {n0}")
                    for k, (_, t, _) in enumerate(mk.get('lods', [])):   # markings kept in the LOD levels
                        if not t: continue
                        ln = [n for n in js['nodes'] if n.get('name') == f'{main.name}_LOD{k + 1}']
                        nk = sum(js['accessors'][p['indices']]['count'] // 3 for p in js['meshes'][ln[0]['mesh']]['primitives']
                                 if p.get('material') == li) if ln else 0
                        if nk < t: bad.append(f"markings: LOD{k + 1} lists {t} tris, its 'lights' surface has {nk}")
                        elif nk >= n0: bad.append(f"markings: LOD{k + 1}'s 'lights' surface ({nk} tris) not under LOD0's ({n0}): Godot drops it")
            r['lights'] = len(m.get('lights', []))
            if abs(r['len_m'] - m['length_m']) > .02 * m['length_m']: bad.append(f"length {r['len_m']}!={m['length_m']}")
        else: bad.append('not in fleet.json')
        if main.get('shipkit') != 1: bad.append('no extras.shipkit on the ship node')
        if m.get('textures_embedded'):
            if any(uris): bad.append('textures_embedded, but the GLB points to texture files')
        elif None in uris: bad.append('image inside the GLB (textures belong in textures/)')
        for u in uris:
            if u and not os.path.exists(os.path.join(d, u)): bad.append(f'missing {u}')
            elif u and hashlib.md5(open(os.path.join(d, u), 'rb').read()).hexdigest()[:6] != os.path.splitext(u)[0][-6:]:
                bad.append(f'{u} changed after the build')
        if m and [u for u in uris if u] != m.get('textures'): bad.append(f"textures {uris} != fleet.json {m.get('textures')}")
        if not r['uv']: bad.append('missing UVs')
        if not r['paint']: bad.append('missing paint (COLOR_0)')
        if not r['parented']: bad.append('not parented')
        r['bad'] = bad; rows.append(r)
        if bad: problems.append(r)
    for name in sorted(set(man) - {r['file'] for r in rows}):
        r = {'file': name, 'bad': ['in fleet.json but no GLB']}; rows.append(r); problems.append(r)
    return rows, problems
