"""Check assembled surfaces against faction signatures, markings and wear constraints."""
import os
import bpy
import catalog
import paint
import spaceship_generator as sg


def design_problems(sp, ob, s, res, signatures):
    """Faction signatures in the chosen parts, and details that must survive assembly."""
    bad = []
    for prefix in signatures.get(s['look'], {}).get(sp['role'], []):
        if not any(p['use'].startswith(prefix) for p in sp['parts']):
            bad.append(f"{s['look']} missing {prefix}")
    lit = any(p.material_index == sg.Material.hull_lights for p in ob.data.polygons)
    if lit != s.get('windows', True): bad.append('missing cabin windows' if not lit else 'unexpected cabin windows')
    if sp['role'] == 'fighter':
        if lit or res['turrets'] or any(p['use'].startswith('bridge') for p in sp['parts']):
            bad.append('fighter has cabin windows, a turret or a bridge')
    mk = s.get('marks') or {}
    if mk.get('number') and 'num' not in res['marks_built']: bad.append('missing hull number')
    if mk.get('emblem') and 'emb' not in res['marks_built']: bad.append('missing emblem')
    accent = {'stripes': 'str', 'slash': 'sla', 'line': 'lin'}.get(mk.get('accent'))
    if accent and accent not in res['marks_built']: bad.append('missing ' + mk['accent'])
    if mk.get('number_at') == 'top' and 'num' in res['marks_built']:
        me = ob.data
        tags = me.attributes['addr'].data
        def coords(prefix):
            return (me.vertices[i].co.x for p in me.polygons
                    if res['names'][tags[p.index].value].startswith(prefix) for i in p.vertices)
        if min(coords('mrk@num')) < max(coords('cpt@'), default=-float('inf')):
            bad.append('number behind canopy')
    for part, launcher in [('vls_cells', 'vls'), ('torpedo_tubes', 'torpedo'), ('boom_torpedo', 'torpedo')]:
        if any(p['use'] == part for p in sp['parts']) and not any(a.get('launcher') == launcher for a in res['arcs']):
            bad.append(f'{part} missing {launcher} socket')
    return bad

def wear_problems(ob, s, names):
    """Exercise wear on the bevelled mesh without changing the source or the scene."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        colors = me.color_attributes['Color'].data
        before = [tuple(c.color) for c in colors]
        paint.weather(me, names, s)
        changed = {i for i, c in enumerate(colors) if tuple(c.color) != before[i]}
        if not changed: return ['wear did not affect any surface']
        band = me.attributes.get('band')
        for p in me.polygons:
            if p.material_index in (sg.Material.hull, sg.Material.hull_dark) and not (band and band.data[p.index].value):
                continue
            if not changed.isdisjoint(p.loop_indices): return ['wear affected a protected surface']
        return []
    finally:
        ev.to_mesh_clear()

def design_signatures():
    path = os.path.join(catalog.HERE, '..', 'design_system', 'tokens', 'silhouettes.json')
    factions = catalog.load_json(path, 'silhouettes.json')['factions']
    return {f['shipkit_look']: f['required_part_prefixes'] for f in factions.values()}
