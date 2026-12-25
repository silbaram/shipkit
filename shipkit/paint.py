"""Ship surfaces. Materials use the kit's shared tiling textures (textures/: plate detail, normal map, roughness, window
lights), so every ship of a pack shares the same image files. What makes a ship its own is painted per face corner
into the colour attribute 'Color' (glTF COLOR_0, which multiplies the base colour in every glTF reader):
  - its paint: hull colour on top and sides, a darker belly, gunmetal turrets and guns, an accent colour on one or two
    small zones (see paint), dark recessed panels, and a small tone change per panel;
  - ambient occlusion from its own shape (occlusion()), so seams, greeble bases and the hull under wings darken.
Colours come from the spec: colors.hull and colors.accent as [hue, lightness, saturation], colors.glow as [hue, lightness]."""
import os, math, json, hashlib, colorsys, random as R
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import spaceship_generator as sg

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures')
M = sg.Material
ACCENTS = [[0.0, .38, .7], [.07, .45, .8], [.13, .5, .75], [.5, .4, .6], [.6, .4, .65], [.35, .35, .5], [0, .8, 0]]
ZONES = ['nose', 'tips', 'fins', 'pods', 'bridge', 'nacelles']
CARGO = [[.02, .32, .45], [.1, .42, .5], [.58, .36, .3], [.33, .3, .28], [.1, .6, .08], [.07, .42, .6], [.5, .3, .25]]   # container paint (HLS): rust, ochre, steel blue, green, off-white, orange, teal
TANKS = [[.58, .62, .05], [.58, .5, .12], [.58, .36, .25], [.45, .4, .15]]   # vessels round a spine (HLS): cool white, light steel, steel blue, grey green (warm tones read as loaves)
ORE = [[[.06, .3, .3], [.05, .14, .08]], [[.11, .36, .28], [.58, .18, .06]], [[.1, .34, .12], [.05, .14, .08]], [[.06, .3, .3], [.58, .18, .06]]]   # ore heaps (HLS), a warm and a dark tone: rust/iron, ochre/basalt, khaki/iron, rust/basalt
PATCH = [[.06, .3, .4], [.02, .28, .3], [.18, .3, .22], [.12, .48, .2], [0, .22, 0], [.58, .36, .14]]   # outlaws' patched plates (HLS): rust, primer, olive, dull khaki, soot, blue-grey
PATCH_SHARE = .2                  # of an outlaw's plain hull faces (each side drawn on its own: salvage isn't symmetric)
GRIME = (.88, .8)                 # outlaws' hull lightness and saturation factors
TONE = {'regular': .025, 'outlaw': .065, 'sovereign': .015}   # per-panel tone jitter by look (spec 'look'); none: .04
# The three factions (design_system/tokens/palette.json, HLS): hull (sides), upper (tops and upper slopes), belly, metal
# (guns, belts, lamp housings), trim (the metal trim material: sovereign champagne gold; corsairs' copper radiators and
# silver cryo spheres), the accent drawn per ship (stripes, slash; marks), the glow (engines, discs, cores) and the
# outlaws' patch colours (no olive, no pastel). paint reads them from the spec's colors (roles.ship_from_role).
FACTIONS = {
    'regular': {'colors': {'hull': [.589, .27, .15], 'upper': [.59, .44, .1], 'belly': [.598, .167, .2], 'metal': [.597, .229, .162]},
                'accents': [[.995, .5, .57], [.586, .5, .65]], 'glow': [.519, .61], 'grime': (1, 1), 'patch': [], 'patch_share': 0,
                'cargo': [[.59, .66, .06], [.589, .34, .15], [.58, .42, .3], [.598, .2, .15]],   # light grey, slate, steel blue, charcoal
                'tanks': [[.58, .62, .06], [.59, .48, .1], [.589, .36, .15]]},                    # light grey, steel, slate
    # (vanguard's tops were the token 'Tactical Off-White' L .85, then .8 and .6: the colour attribute is linear and
    # multiplies the texture, so next to sovereign pearl all read white; the reference battleship is slate with light
    # grey panels: picked by eye, as were the other factions' L values)
    # (corsair graphite: the token L .247 read as light as vanguard's darkened slate (renders 117 v 133 of 255), so the
    # 48 px silhouettes of the two grey factions only differed by their orange glow: darkened in the same proportion.
    # Glow #FF8C1A: its linear value (2026-12-20; the token's sRGB HLS typed in read white-yellow in Godot). Copper
    # #B97C40 and accent #E46024 stay as typed: their linear values read dark red-brown and red in Godot (Filmic),
    # the typed ones copper and burnt orange there, as in the concept; Blender's AgX shows them tan and peach)
    'outlaw':   {'colors': {'hull': [.604, .17, .127], 'belly': [.606, .11, .136], 'metal': [.591, .3, .1],
                            'copper': [.083, .49, .49], 'silver': [.593, .74, .136]},
                 'accents': [[.052, .518, .78]], 'glow': [.042, .505], 'grime': (.92, .85),
                 'patch': [[.606, .11, .136], [.591, .42, .1], [.028, .3, .6]], 'patch_share': .12},   # forge iron, titanium, scorched rust
    'sovereign': {'colors': {'hull': [.593, .93, .33], 'upper': [.593, .95, .33], 'belly': [.607, .122, .226], 'metal': [.607, .16, .2],
                             'trim': [.112, .61, .568]},
                  'accents': [[.112, .61, .568]], 'glow': [.481, .47], 'grime': (1, 1), 'patch': [], 'patch_share': 0,
                  'cargo': [[.593, .9, .25], [.598, .76, .18], [.112, .55, .5], [.607, .16, .22]],   # pearl, silver, champagne gold, obsidian
                  'tanks': [[.593, .88, .25], [.598, .72, .18], [.112, .58, .42]]},                   # pearl, silver, champagne
}
# each faction's finish (design_system/tokens/palette.json pbr): hull metallic, a roughness factor on hull_mr.png's
# green (mean .58), mechanical parts (metal, roughness factor), glass tint,
# canopy and trim (metal, roughness). Faction-less ships keep the old materials (None).
# Glass: the tokens' tint_srgb as typed reads in Godot as teal (vanguard) and gold (sovereign) glass, as in their
# concepts; the corsair's typed in read as brown panels (hatches), so it is the token's linear value: a dark visor.
FINISH = {None:        {'metal': .15, 'rough': 1.0, 'mechanics': (.30, .75), 'glass': (.02, .035, .05),
                       'canopy': (.10, .08), 'trim': (.8, .3)},
          'regular':   {'metal': .2, 'rough': 1.0, 'mechanics': (.35, .86), 'glass': (.03, .06, .09),
                       'canopy': (.15, .08), 'trim': (.8, .3)},
          'outlaw':    {'metal': .32, 'rough': 1.0, 'mechanics': (.48, .86), 'glass': (.0039, .0031, .0023),
                       'canopy': (.22, .10), 'trim': (.78, .3), 'worn': True},
          'sovereign': {'metal': .08, 'rough': .48, 'mechanics': (.30, .67), 'glass': (.06, .05, .03),
                       'canopy': (.25, .05), 'trim': (.85, .24), 'decal_roughness': .85}}
CANOPY = len(M)                   # cockpit glass, after the generator's five materials
LIGHTS = CANOPY + 1               # lamp lenses (shipspec.add_lights) and markings (decals): one atlas, decals.png
TRIM = LIGHTS + 1                 # metal trim (high metallic): sovereign gold, corsair copper radiators and cryo spheres
with open(os.path.join(TEX, 'decals.json')) as _fh: DECALS = json.load(_fh)   # its cells in UV (textures/make_decals.py)
WINDOWS = 4.0                     # emission strength of lit windows (hull_windows_emit.png; glTF KHR_materials_emissive_strength)
LAMP_GLOW = 8.0                   # and of lamp lenses: well over the windows, so a bloom pass rings them first
LAMP_UV = {k: tuple(v) for k, v in DECALS['lamps'].items()}   # lamp cell centres in decals.png
LAMP_RGB = {'red': (1, .08, .05), 'green': (.08, 1, .22), 'white': (1, .97, .9), 'amber': (1, .55, .1)}   # their colours (sRGB; make_decals.LAMPS)
INK = {'light': [.1, .86, .06], 'dark': [.6, .1, .08]}   # markings (HLS): off-white on darker hulls, near black on light ones
SOVEREIGN_NUMBER_INK = (.6071, .1216, .2258)  # palette.json: sovereign.markings.ink_dark_hls (obsidian)
OUTLAW_INK = [[.13, .62, .7], [.02, .42, .62], [.1, .86, .06]]   # outlaws' numbers and emblems: faded yellow, rust red, off-white
WINDOW_ROW = .625                 # v of the panoramic window row in a tile (make_textures DECKS/LONG): bridge bands sit on it

# ---- materials ---------------------------------------------------------------------
MAPS = None                       # a folder whose textures replace the kit's of the same name (ultra: 4096 px, closeup.py)

def _img(name, data=False):
    own = MAPS and os.path.join(MAPS, name)
    img = bpy.data.images.load(own if own and os.path.exists(own) else os.path.join(TEX, name), check_existing=True)
    if data: img.colorspace_settings.name = 'Non-Color'
    return img

def _material(name, base=None, metal=0.0, rough=.5, mr=False, emit_tex=None, emit=None, strength=1.0, normal=True, color=(.8, .8, .8), blend=False):
    """Principled material wired the way the glTF exporter reads it: base colour = texture x colour attribute,
    metallic/roughness = factor x texture channel, tangent-space normal map; all textures on the UV map.
    blend: the base texture's alpha is the surface's (glTF alphaMode BLEND): decals. Was an alpha test (Round: MASK);
    its hard cut made stair-stepped letters up close and broke them into pieces from a few metres off."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    sh = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); uv = N.new('ShaderNodeTexCoord')
    sh.inputs['Specular IOR Level'].default_value = .5
    def tex(img):
        t = N.new('ShaderNodeTexImage'); t.image = img; L.new(uv.outputs['UV'], t.inputs['Vector']); return t
    if base:
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        ca = N.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
        bt = tex(_img(base)); L.new(ca.outputs['Color'], mix.inputs['A']); L.new(bt.outputs['Color'], mix.inputs['B'])
        L.new(mix.outputs['Result'], sh.inputs['Base Color'])
        if blend:
            L.new(bt.outputs['Alpha'], sh.inputs['Alpha'])
    else:
        sh.inputs['Base Color'].default_value = (*color, 1)
    if mr:
        sep = N.new('ShaderNodeSeparateColor'); L.new(tex(_img('hull_mr.png', True)).outputs['Color'], sep.inputs['Color'])
        for out, inp, fac in (('Green', 'Roughness', rough), ('Blue', 'Metallic', metal)):
            m = N.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = fac
            L.new(sep.outputs[out], m.inputs[0]); L.new(m.outputs[0], sh.inputs[inp])
    else:
        sh.inputs['Metallic'].default_value = metal; sh.inputs['Roughness'].default_value = rough
    if normal:
        nm = N.new('ShaderNodeNormalMap'); L.new(tex(_img('hull_normal.png', True)).outputs['Color'], nm.inputs['Color'])
        L.new(nm.outputs['Normal'], sh.inputs['Normal'])
    if emit_tex:
        L.new(tex(_img(emit_tex)).outputs['Color'], sh.inputs['Emission Color']); sh.inputs['Emission Strength'].default_value = strength
    elif emit:
        sh.inputs['Emission Color'].default_value = emit; sh.inputs['Emission Strength'].default_value = strength
    return mat

def materials(colors, look=None):
    """The ship materials: sg.Material order (hull, hull_lights, hull_dark, exhaust_burn, glow_disc), then canopy glass
    and lamp lenses. hull_lights: rows of cabin windows (textures/make_textures.py), lit ones glowing WINDOWS strong.
    lights: one atlas (decals.png) for every lamp and marking: each lens UV-mapped onto its colour's cell (export.lamp_uv),
    each marking onto its stencil (export.decal_uv), blended by the atlas' alpha (lamp cells opaque); only they glow
    (decals_emit.png). So lamps and markings are one material and one draw call. trim: the plate texture with high
    metallic and low roughness (design_system: metallic .75-.85, roughness .24-.3), coloured like the rest by 'Color';
    only ships with trim parts use it (one more draw call), and the far mesh paints it into the hull. look: the
    faction's finish (FINISH): sovereign satin hulls, corsair and vanguard metal, glass tints."""
    gh, gl = colors['glow']; glow = (*colorsys.hls_to_rgb(gh, gl, 1), 1); fin = FINISH.get(look, FINISH[None])
    w = '_worn' if fin.get('worn') else ''                      # corsair: the weathered plates (make_textures.worn)
    return [_material('hull', f'hull_base{w}.png', metal=fin['metal'], rough=fin['rough'], mr=True),
            _material('hull_lights', f'hull_lights_base{w}.png', metal=fin['metal'], rough=fin['rough'], mr=True, emit_tex='hull_windows_emit.png', strength=WINDOWS),
            _material('hull_dark', f'hull_base{w}.png', metal=fin['mechanics'][0], rough=fin['mechanics'][1], mr=True),
            _material('exhaust_burn', emit=glow, strength=3, normal=False),
            _material('glow_disc', emit=glow, strength=3, normal=False),
            _material('canopy', metal=fin['canopy'][0], rough=fin['canopy'][1], normal=False, color=fin['glass']),
            _material('lights', 'decals.png', rough=fin.get('decal_roughness', .45), normal=False,
                      emit_tex='decals_emit.png', strength=LAMP_GLOW, blend=True),
            _material('trim', f'hull_base{w}.png', metal=fin['trim'][0], rough=fin['trim'][1])]

# ---- paint ---------------------------------------------------------------------------
def hls(c): return Vector(colorsys.hls_to_rgb(*c))

def faction_colors(lk, r):
    """A role ship's colors (spec 'colors') for faction look lk: the faction's palette, one of its accents (from r, the
    ship's own accent stream) and its glow."""
    f = FACTIONS.get(lk) or FACTIONS['regular']
    return {**{k: list(v) for k, v in f['colors'].items()}, 'accent': list(r.choice(f['accents'])), 'glow': list(f['glow'])}

def _jitter(key, amount):
    """A tone factor 1 +- amount from a stable key (the same for a face and its mirror image)."""
    h = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) / 0xffffffff
    return 1 + amount * (2 * h - 1)

def _pick(key, n):
    """A stable choice 0..n-1 from a key (a container's part name: the same for it and its mirror image)."""
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % n

def _part(n):
    """Part kind of a face's part name: spine, pod, wing, fin, tur, gun, nac, brg."""
    if '@' not in n: return 'spine'
    k = n.split('@')[0]
    if k == 'wing' and ('.top.' in n or '.bottom.' in n): return 'fin'
    return k

def paint(me, names, s):
    """Fill the corner colour attribute 'Color' with the ship's paint (see module doc). Faces are found by the part
    they were built by (mesh attribute 'addr' -> names), so this runs on the built mesh before the bevel is applied.
    Accent zones (1-2 per ship, keyed by the seed, or the spec's paint.accent): nose (the tip's front cap), tips
    (outer third of wings and fins), fins, pods, bridge (its roof), nacelles (their front); a recipe's accent_zones
    limits the choice (destroyers: their big drive pods' fronts read as loud patches of colour).
    Look (spec 'look'): regular ships get an even tone (TONE), outlaws a rougher one and a share of their plain hull
    faces in one of 2 patch colours (per ship; each side on its own) and a grimier hull colour (GRIME).
    Factions (colors from FACTIONS: upper, belly, metal, trim...): tops and upper slopes in 'upper' (vanguard off-white),
    sides 'hull', the belly 'belly'; no accent zones (their accent is a marking: stripes, slash, gold line); sovereign
    turret housings in hull white over a gold ring; faces of the trim material gold (sovereign), copper (corsair
    radiators, 'rad@') or silver (cryo spheres, '#cryo'). Sovereign dark faces (shipspec.cowl_seams' slits down the
    chamfer strips, vents, bays; not guns) are obsidian ('metal'): the white cowl opening on the dark inner frame
    (design_system 02)."""
    cs = s['colors']; h, l, sat = cs['hull']; look = s.get('look'); fac = FACTIONS.get(look) if 'belly' in cs else None
    gl, gs = fac['grime'] if fac else GRIME if look == 'outlaw' else (1, 1)
    l, sat = l * gl, sat * gs
    hull = hls([h, l, sat])
    accent = hls(cs.get('accent', ACCENTS[0]))
    belly = hls(cs['belly']) if 'belly' in cs else hls([h, l * .6, sat * .8])
    metal = hls(cs['metal']) if 'metal' in cs else hls([h, min(max(l * .8, .18), .45), sat * .5])
    upper = hls([cs['upper'][0], cs['upper'][1] * gl, cs['upper'][2] * gs]) if 'upper' in cs else hull
    trim = {k: hls(cs[k]) for k in ('trim', 'copper', 'silver') if k in cs}
    tl = me.attributes.get('turret'); tl = tl.data if tl else None
    bd = me.attributes.get('band'); bd = bd.data if bd else None          # bands round the bow (shipspec.add_band)
    a = me.attributes['addr'].data; V = me.vertices
    cargo = [hls(c) for c in R.Random(f"{s['seed']}|cargo").sample((fac or {}).get('cargo', CARGO), 3)]   # containers: 3 colours
    pod = hls(R.Random(f"{s['seed']}|tank").choice((fac or {}).get('tanks', TANKS)))         # vessels round a spine: one colour
    ore = [hls(c) for c in R.Random(f"{s['seed']}|ore").choice(ORE)]                 # ore heaps (miners): two rock tones
    tone = TONE.get(look, .04)
    plist, pshare = (fac['patch'], fac['patch_share']) if fac else (PATCH, PATCH_SHARE) if look == 'outlaw' else ([], 0)
    patch = [hls(c) for c in R.Random(f"{s['seed']}|patch").sample(plist, 2)] if plist else []
    if me.attributes.get('band'): patch = []           # a banded ship (the corsair fighter) wears its bands, no odd plates
    tip = f"F{len(s['spine']['front']) - 1}"
    # bounds per part name (x, |y|, z), for 'front of', 'outer part of' and 'top of'
    box = {}
    for p in me.polygons:
        n = names[a[p.index].value]; b = box.setdefault(n, [[1e9] * 3, [-1e9] * 3])
        for v in p.vertices:
            co = V[v].co; q = (co.x, abs(co.y), co.z)
            for k in range(3): b[0][k] = min(b[0][k], q[k]); b[1][k] = max(b[1][k], q[k])
    def share(n, k, x):                                 # where x lies along axis k of part n's box, 0..1
        lo, hi = box[n][0][k], box[n][1][k]; return (x - lo) / (hi - lo) if hi > lo else 0
    def zone(n, kind, c):
        if kind == 'spine' and n == tip and share(n, 0, c.x) > .85: return 'nose'
        if kind == 'wing' and share(n, 1, abs(c.y)) > .65: return 'tips'
        if kind == 'fin': return 'tips' if share(n, 2, c.z) > .65 else 'fins'
        if kind == 'pod': return 'pods'
        if kind == 'brg' and (share(n, 2, c.z) < .3 if '.bottom.' in n else share(n, 2, c.z) > .7): return 'bridge'   # the end away from the hull
        if kind == 'nac' and share(n, 0, c.x) > .8: return 'nacelles'
        return None
    found = []
    for p in me.polygons:
        n = names[a[p.index].value]; z = zone(n, _part(n), p.center)
        if z and z not in found and p.material_index in (M.hull, M.hull_lights): found.append(z)
    if 'accent_zones' in s: found = [z for z in found if z in s['accent_zones']]   # a recipe's allowed zones
    if 'accent' in s.get('paint', {}): want = set(s['paint']['accent'])
    elif fac: want = set()                              # factions: the accent is a marking (stripes, slash, gold line)
    else:
        found.sort(key=ZONES.index); r = R.Random(f"{s['seed']}|paint")
        want = set(r.sample(found, min(len(found), r.choice([1, 2, 2]))))
    col = [None] * len(me.polygons); marks = mark_colors(s, l)
    for p in me.polygons:
        n = names[a[p.index].value]; c = p.center; mi = p.material_index
        if n.startswith('mrk@'):
            kind = n[4:]
            # A number block can also carry an emblem or tally. Only text has a negative decal ID.
            if kind == 'num' and me.attributes['decal'].data[p.index].value > 0:
                kind = 'num_symbol'
            col[p.index] = marks[kind]
            continue
        if mi in (M.exhaust_burn, M.glow_disc, CANOPY, LIGHTS): col[p.index] = Vector((1, 1, 1)); continue   # their colour is the material's
        kind = _part(n)
        if mi == TRIM:                                   # metal trim: copper radiators, silver cryo spheres, gold
            col[p.index] = (trim.get('copper') if kind == 'rad' else trim.get('silver') if '#cryo' in n else None) \
                or trim.get('trim') or trim.get('silver') or metal
            col[p.index] = col[p.index] * _jitter(n, .02); continue
        if kind == 'tur' and look == 'sovereign' and tl is not None and tl[p.index].value % 2 == 1: base = hull   # white housings
        elif kind in ('tur', 'gun', 'blt', 'lgt') or kind == 'bay' and not n.endswith(('/armour', '/pod')) or kind == 'drl' and '#ring' not in n: base = metal   # guns, armour belts, lamp housings, drill heads, truss: gunmetal
        elif kind == 'cgo' and '#cowl' in n: base = hull
        elif kind == 'cgo':                                                  # containers: a colour each, tanks one, racks metal
            base = metal if '#' not in n else cargo[0] if '#tank' in n else pod if '#pod' in n else cargo[_pick(n, len(cargo))]
        elif '#ore' in n: base = ore[_pick(f'{round(c.x, 2)}|{round(abs(c.y), 2)}|{round(c.z, 2)}|ore', 2)]   # ore heaps (miners' hoppers): two rock tones by facet
        elif kind == 'cpt' and look == 'outlaw' and mi == M.hull: base = metal          # the corsair canopy's titanium frame
        else: base = belly if p.normal.z < -.3 and kind != 'fin' else upper if p.normal.z > .5 and kind not in ('cgo',) else hull
        if mi == M.hull_dark and look == 'sovereign' and fac and kind not in ('tur', 'gun', 'drl'): base = metal   # obsidian under the white
        elif mi == M.hull_dark: base = base * (.75 if kind in ('tur', 'gun', 'drl') else .35)
        elif bd is not None and bd[p.index].value and mi in (M.hull, M.hull_lights): base = accent    # its belly too
        elif zone(n, kind, c) in want and p.normal.z >= -.3: base = accent
        key = f'{round(c.x, 2)}|{round(abs(c.y), 2)}|{round(c.z, 2)}'; side = f'{round(c.x, 2)}|{round(c.y, 2)}|{round(c.z, 2)}'
        if patch and mi == M.hull and base is not accent and not (bd is not None and bd[p.index].value) and kind not in ('tur', 'gun', 'blt', 'cgo', 'lgt', 'drl') and '#ore' not in n \
                and _pick(side + '|patch', 1000) < pshare * 1000:          # outlaws: salvaged plates in odd paint
            base = patch[_pick(side + '|pc', len(patch))] * (.85 if base is belly else 1)
        col[p.index] = base * _jitter(key, tone) * _jitter(n, .03)          # per panel, and per part
    ca = me.color_attributes.get('Color') or me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
    me.color_attributes.active_color = ca; me.color_attributes.render_color_index = me.color_attributes.find('Color')
    data = [0.0] * (4 * len(me.loops))
    for p in me.polygons:
        c = col[p.index]
        for li in p.loop_indices: data[4 * li:4 * li + 4] = (c.x, c.y, c.z, 1.0)
    ca.data.foreach_set('color', data)
    return sorted(want, key=ZONES.index)

def _exposed_edge(me, edge, faces):
    """Only convex folds collect scuffs. A recess stays dark on both faces."""
    if len(faces) != 2:
        return False
    a, b = faces
    if a.normal.dot(b.normal) >= .70:
        return False
    point = me.vertices[edge.vertices[0]].co
    return a.normal.dot(b.center - point) < 0 and b.normal.dot(a.center - point) < 0


def weather(me, names, s):
    """Apply local wear after bevel, so color seams cannot influence its material assignments."""
    strength, heat, replacement = {
        'regular': (.60, (.24, .135, .09), (.34, .40, .45)),
        'outlaw': (1.0, (.32, .095, .035), (.32, .17, .095)),
        'sovereign': (.32, (.16, .19, .32), (.70, .76, .82)),
    }.get(s.get('look'), (.5, (.22, .14, .1), (.36, .38, .41)))
    heat, replacement = Vector(heat), Vector(replacement)
    tags = me.attributes['addr'].data
    band = me.attributes.get('band')
    length = max(v.co.x for v in me.vertices) - min(v.co.x for v in me.vertices)
    hot = {i: 1.0 for p in me.polygons if p.material_index == M.exhaust_burn for i in p.vertices}
    # The throat and lip are connected. Nearby detached weapons or lamps never inherit heat.
    for weight in (.85, .62, .36, .16):
        ring = {i for e in me.edges if any(v in hot for v in e.vertices) for i in e.vertices if i not in hot}
        hot.update(dict.fromkeys(ring, weight))
    adjacent = {}
    for p in me.polygons:
        for li in p.loop_indices: adjacent.setdefault(me.loops[li].edge_index, []).append(p)
    colors = me.color_attributes['Color'].data
    for p in me.polygons:
        name = names[tags[p.index].value]
        if (p.material_index not in (M.hull, M.hull_dark) or (band and band.data[p.index].value)
                or _part(name) not in ('spine', 'nac', 'pod', 'blt', 'wing', 'bay', 'dck')): continue
        key = f"{s['seed']}|wear|{name}|{p.index}"
        edges = [me.loops[li].edge_index for li in p.loop_indices]
        framed = p.material_index == M.hull and all(
            any(q.material_index == M.hull_dark for q in adjacent[e]) for e in edges)
        replaced = framed and _pick(key, 100) < 65 * strength
        rubbed = set()
        if p.area < .002 * length**2:
            for e in edges:
                # The same edge gets the same decision on both neighbouring plates.
                if (_pick(f"{s['seed']}|rub|{e}", 100) < 23 * strength
                        and _exposed_edge(me, me.edges[e], adjacent[e])):
                    rubbed.update(me.edges[e].vertices)
        for li in p.loop_indices:
            i = me.loops[li].vertex_index
            if not replaced and i not in hot and i not in rubbed: continue
            color = Vector(colors[li].color[:3])
            if replaced: color = color.lerp(replacement, .65 * strength)
            if i in hot: c = color.lerp(heat, .88 * strength * hot[i])
            elif i in rubbed: c = color.lerp(Vector((.55, .56, .57)), .28 * strength)
            else: c = color
            colors[li].color = (*c, 1.0)


def _number_ink(ink, hull):
    """Keep small Corsair digits legible without repainting the adjacent emblem.

    Both inputs are linear vertex colours. Compare their brightness before the
    common texture and lighting, and keep the original ink when it stands out.
    """
    weights = Vector((.2126, .7152, .0722))
    background = hull.dot(weights)
    def contrast(color):
        value = color.dot(weights)
        return (max(value, background) + .05) / (min(value, background) + .05)
    if contrast(ink) >= 2.5:
        return ink
    return max((hls(INK['light']), hls(INK['dark'])), key=contrast)


def mark_colors(s, l):
    """Paint of the markings (shipspec.plan_marks, add_labels), by kind: num(ber), emb(lem), lbl (labels), haz(ard, the
    atlas' own colours), tally, and the faction accents: str (vanguard stripes), lin (sovereign gold line), sla (corsair
    slash). Ink contrasts with the hull (lightness l): off-white on darker hulls, near black on light ones; regular
    emblems in ink or the accent (when it stands out), labels a little softer; outlaws' numbers and emblems in a faded
    yellow, rust red or off-white, each its own; sovereign emblems in gold, numbers in obsidian on pearl."""
    r = R.Random(f"{s['seed']}|marks"); cs = s['colors']; h = cs['hull'][0]; mk = s.get('marks') or {}
    ink = hls(INK['light'] if l < .5 else [h, *INK['dark'][1:]])
    acc = cs.get('accent', ACCENTS[0]); accent = hls(acc)
    if s.get('look') == 'outlaw':
        num, emb = (hls(r.choice(OUTLAW_INK)) for _ in range(2))
        if mk.get('band'): num = hls(OUTLAW_INK[2])           # the corsair fighter's number on its nose bands: off-white, the concept's '44'
    elif s.get('look') == 'sovereign' and 'trim' in cs:
        num = emb = hls([cs['trim'][0], cs['trim'][1] * .85, cs['trim'][2]])
    else:
        num = ink; emb = accent if abs(acc[1] - l) > .2 and r.random() < .5 else ink
    hull = hls([h, l, cs['hull'][2]])
    gold = hls(cs['trim']) if 'trim' in cs else accent
    number = num
    if s.get('look') == 'sovereign' and l >= .5:
        number = hls(SOVEREIGN_NUMBER_INK)
    elif s.get('look') == 'outlaw' and not mk.get('band'):
        number = _number_ink(num, hull)
    return {'num': number, 'num_symbol': num, 'emb': emb, 'lbl': ink.lerp(hull, .3), 'tally': num, 'haz': Vector((1, 1, 1)),
            'str': accent, 'lin': gold, 'sla': accent, 'svc': ink, 'unit': emb}

# ---- ambient occlusion -----------------------------------------------------------------
def _dirs(n):
    """n cosine-weighted directions over the +z hemisphere (Fibonacci spiral: even, and the same every run)."""
    g = math.pi * (3 - math.sqrt(5)); out = []
    for i in range(n):
        r = math.sqrt((i + .5) / n); t = g * i
        out.append(Vector((r * math.cos(t), r * math.sin(t), math.sqrt(max(0, 1 - r * r)))))
    return out

def occlusion(me, radius, rays=32, strength=.75, others=()):
    """Multiply 'Color' by ambient occlusion: per corner (a point and its face normal), the share of rays over the
    hemisphere that hit the ship within radius, nearer hits counting more (so crevices darken, open plating hardly).
    Corners with the same point and normal share one value, so flat-shaded copies stay consistent. Glowing faces
    (exhaust, discs, lamps) are left as they are; markings (face attribute 'decal') are shaded but cast nothing.
    others: more meshes (same coordinates) that cast occlusion on me, e.g. the hull under a turret head; the hull
    itself is done without the heads, which turn."""
    def decal(m):                                       # markings: shaded like the plating under them, but they
        d = m.attributes.get('decal')                   # float over it, so they cast no occlusion on it
        return [v.value != 0 for v in d.data] if d else [False] * len(m.polygons)
    dm = decal(me)
    co = [v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons if not dm[p.index]]
    for o in others:
        n = len(co); od = decal(o); co += [v.co for v in o.vertices]; polys += [tuple(i + n for i in p.vertices) for p in o.polygons if not od[p.index]]
    bvh = BVHTree.FromPolygons(co, polys, epsilon=0.0)
    D = _dirs(rays); cache = {}; ca = me.color_attributes['Color']
    data = [0.0] * (4 * len(me.loops)); ca.data.foreach_get('color', data)
    eps = radius * 1e-3
    for p in me.polygons:
        if p.material_index in (M.exhaust_burn, M.glow_disc) or (p.material_index == LIGHTS and not dm[p.index]): continue
        n = p.normal; rot = n.to_track_quat('Z', 'Y')
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index; key = (vi, round(n.x, 3), round(n.y, 3), round(n.z, 3))
            if key not in cache:
                co = me.vertices[vi].co; o = co + n * eps + (p.center - co) * 1e-3    # just off the face, a hair inside it
                occ = 0.0
                for d in D:
                    hit = bvh.ray_cast(o, rot @ d, radius)
                    if hit[0] is not None: occ += (1 - hit[3] / radius) ** 2
                cache[key] = 1 - strength * occ / rays
            ao = cache[key]
            for k in range(3): data[4 * li + k] *= ao
    ca.data.foreach_set('color', data)
    return len(cache)
