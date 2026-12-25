# shipkit — notes for Claude Code

[한국어](CLAUDE.ko.md) · **English**

## What this is
A game-ready spaceship kit built on the SpaceshipGenerator Blender add-on (shipkit/spaceship_generator.py, patched for Blender 5.3).
Goal: a kit that grows by adding parts (JSON files); role recipes (fighter, corvette, frigate, destroyer, cruiser, transport, miner, carrier, battleship, freighter) assemble ships, each in one of three factions (design_system/ concepts: look 'regular' =
vanguard navy, 'outlaw' = corsairs, 'sovereign'), and one
command exports GLBs for a game (one ship mesh with LOD meshes in MSFT_lod, convex collision, engine/weapon sockets
with firing arcs, baked materials, lit windows and nav lamps with light sockets, markings (hull numbers, emblems, labels: decals),
a far mesh: the whole ship in 2 materials). godot/addons/shipkit is a Godot editor
add-on: MSFT_lod -> mesh LODs, ships turned to face -Z, collision shape under the root when Root Type is a physics body,
mipmaps for the shared textures, the far mesh shown beyond its distance (visibility ranges).
Reply to the owner in Korean. README.md (Korean) is the user guide; keep it in step with the code.
docs/ (Korean) is the developer documentation (pipeline, part/recipe fields, roles, output format, Godot add-on,
checks, dev rules); keep it in step too, above all docs/06_output_format.md (the contract game code relies on).
Limit pipeline changes to fixes for bugs, failed checks or concrete game requirements.
Keep Godot-specific logic in the add-on and the GLB compliant with glTF.

## Run
Needs a Python with bpy (Blender as a module, tested with PyPI bpy 5.3.1). Import bpy before bmesh.
```
python shipkit.py check --per-role 15                 # role recipes, balance, firing arcs: expect 150 of 150 ok
python shipkit.py build --profile both --out out      # game + hi packs, 3 ships per role (30), then re-import check
python shipkit.py verify out/game                     # GLBs read back against fleet.json
python shipkit.py bench --pack out/game --out bench   # Godot benchmark project (scene, add-on, lights, ships, space backdrop)
python shipkit.py proto                               # Godot fleet battle prototype in proto/ (6 per role, two per faction, 60 total)
```
Always run `check` and a `build` (it verifies) after a change. Same seed -> same ship, so compare fleet.json before/after
(two builds of the same code give byte-identical GLBs, specs and textures; only fleet.json 'seconds' differs).

## Layout
- `shipkit.py pixel` runs the optional PixelPlanets tools. Keep Python in shipkit/pixels/, the Godot
  authoring project in pixelplanets/ and the Studio entry in studio_views/pixel.py. No external project
  checkout is needed. Never mix 2D system.json (centre/bodies) with 3D sky data. Keep Pillow optional.
  See pixelplanets/README.md and pixelplanets/tools/tests/README.md.
- shipkit.py sets sys.path and delegates to shipkit/commands/cli.py. commands/fleet.py validates inputs and runs
  profiles in separate processes. commands/desktop.py loads Tk only for Studio. studio_views/ shares widgets
  and preview drawing between studio_ui.py and studio_gallery.py.
- shipkit/rend.py frames the evaluated hull and visible child meshes in camera space. Keep the keel light local
  to each inspection render. preview_frame.py reads the PNG Note containing the orthographic width in metres.
  Studio uses this for same-scale comparisons and falls back to the original hull-based width for older PNGs.
- shipkit/godot_pack/ contains the template registry and installer (project.py), model synchronization
  (ships.py) and sky data (assets.py). The template sources live in godot/benchmark/ and godot/prototype/.
  Ship scripts in subdirectories together with their shaders. See tests/test_structure.py.
  Check the resolved output path before preparing assets. Keep the source templates, examples, add-on
  and backdrop scripts separate from generated project output.
- shipkit/geometry/ contains blueprint resolution, keyed streams, mesh operations and individual feature builders.
  Keep assembly order in shipspec.build and common design checks in validation/design.py.
  The hull details described below live in geometry/hull.py.
- shipkit/shipspec.py: spec (JSON) -> mesh. Parts tagged per face ('addr' attribute) with keyed random streams per face address.
  chamfer(): bevels the spine's long edges (spec 'chamfer', share of the cross edge, .15-.3 from stream 'chamfer'; 0 = box),
  so the cross-section is an octagon; remade faces take the name of the face they replaced (same normal, nearest centre);
  cut strips/small patches ('bare') and pieces of thin rib faces ('thin') get no parts, pods or detail.
  cowl_seams(bm, bare) (sovereign, right after chamfer): the upward slanted bare quads (|n.x| < .5, |n.y| > .05,
  n.z > .05; on wide hulls direction() calls them 'top'); each cross edge two strips share is cut twice
  (bmesh.utils.edge_split; subdivide_edges raised "BMVert has been removed") at SEAM (.4, .6) of its length, each strip
  with both ends cut joined (connect_verts) and its middle piece hull_dark (paint: sovereign dark faces = belly
  obsidian): one thin seam along each shoulder, white cowl plates meeting. Painting whole strips gave broad dark slabs,
  uneven by hull. Bow/stern strips keep their outer end whole. The new faces join 'bare'.
  Spine/nose segment "scale" = [width, height] of the end face, applied in world y/z about its centre (sg.scale_face works
  in the face's own frame, x = edge v0->v1 = world z, so until 2026-12 the height was dropped and heights never tapered).
  No random pods on nose segments (assemble sets 'nose_segments'; without a nose part, the last front segment).
  add_canopy(): part kind 'canopy' (fighters, F0 top): two stepped glass tiers (sides and top), material 'canopy';
  part 'tiers' [[up, sx, sy, back], ...], 'frame' (canopy_visor: every pane inset_individual, its ring hull: framed
  dark panes; three short tiers read as a louvred vent box, two tall ones as a canopy).
  add_sight(): part kind 'sight' (sight_red on 'tip', the corsair fighter): a hull housing under the bow face's lower
  edge, two _lamp lenses (big over small) in open dark hoods, part 'lgt@sight' (lamp_uv: the red cell; no light socket).
  add_band() (marks accent 'band', after detail and panels, before the hull weight cleanup): every hull-part face
  (planned marking faces too: bisect_plane keeps a face valid as one piece) cut by two planes per band tilted about y,
  faces between get int layer 'band' = 1 -> paint accent (and no outlaw patches on that ship); export drops the layer.
  Cutting before detail gave every piece its own detail (hull tris x3). The 'band' layer is made at the start of build
  (with 'turret'): bm.faces.layers.int.new invalidates every BMFace held in Python (plan_marks' faces: no numbers).
  band 'at'/'width' are shares of the hull parts' length from their nose (the boom's gatling reaches past the bow:
  measured over every point, the bands landed on the nose tip); tilt + = top further back, - = forward.
  H (bare hull height) and U (mean of its height and width) are measured after the chamfer, before any part: guns are
  sized by H, superstructures ("unit": "hull") and belts by U, so the order parts are built in doesn't change sizes.
  add_bridge(): part kind 'bridge': frustum tiers [h, shrink] (old bridges) or [h, sx, sy, back, ledge] (ledge = flat
  step, share or [x, y, shift]), optional wings (band flares out), window band (its walls hull_lights, its top hull),
  roof, mast; "face": "bottom" grows down (ventral_keel); battleship command_* sit on 'bridge'.
  _walls(f): the side faces round an extruded top. sg.extrude_face's list argument gets the new top alone, so until
  2026-12 the bridge lit its roof (top, overhang, roof walls) instead of the band, and canopies' lower walls were hull.
  add_belt(): part kind 'belt': a sloped-edged plate on the biggest side face per side of a segment; built after all
  other parts (they need the side faces); skipped where a nacelle took the face or the side is sloped.
  add_cargo(): part kind 'cargo' (transport): a rack plate on the biggest side face per side (built last, like belts)
  or, with "face": "top", the biggest top face; on it a grid of containers (boxes, door-frame insets at both ends) or
  tanks (shape 'tank'); each container is its own part 'cgo@<face>#<n>' (tanks '#tank<n>'), so paint colours each
  (3 colours per ship from paint.CARGO; tanks one colour; racks gunmetal). Called without an outer T.run (it tags itself).
  add_hold(): cargo shapes HOLDS ('ring', 'sphere'; freighter): built round a whole spine segment (found by part name
  from its biggest +y side face; its faces go into 'occupied': no pods or detail under the load). 'ring': count vessels
  round the spine (sides: round or 6 = hex pods; gap; ratio: n pieces along x; ends: two stepped ends [len, shrink]),
  only those with y >= 0 (the mirror makes the rest), each 'cgo@<face>#pod<i>'; clamp collars (_collar, gunmetal
  'cgo@<face>', built whole across y = 0): k * ceil(8/k) sides with flats on the vessels' outsides (a hexagon round six
  read as square scaffolding, so did the old box hoops), near both ends of the hold (with k spokes into the spine
  through the gaps), over each joint (as wide as the gap between straight parts) and every ~6 radii along a long
  vessel. 'sphere': 1-2 uv spheres on the spine (radius x spine height), a band and spine collars, no frames. The owner: container stacks read as "a spaceship delivering wooden boxes"; the tank ring
  (#6 of the 9-ship sheet) had the feel, so every hold is now of that family (boxes stay on transports' racks).
  add_hopper(): cargo shape 'hopper' (miner, "face": "top", built last like cargo): an open ore bin on the biggest top
  face: solid walls (cover [x, y] share of the face, wall = height x mean side, flare), flat rim (inset) and a hull_dark
  lid, part 'hpr@<face>'; on the lid a jagged heap sheet 'hpr@<face>#ore' (grid ~2 x rubble cells across, edges at the
  rim, centre line y = 0, height heap x wall: flat-topped, (1 - (2u)^6)(1 - (2v)^6), with `mounds` (3) low gaussian
  bumps and jitter; the first heap, one ridge of big facets (rubble 2), read as a tent roof from afar). A sunk pit's knife-edge rim and separate ore lumps (icospheres)
  decimated badly (LOD1 .3-.8 m, far mesh = LOD0); the solid bin keeps LOD1 at .3-.5% of length. Paint: '#ore' one of
  paint.ORE (a warm and a dark tone per ship, per lump position), no lamps, marks or outlaw patches on it.
  "sealed" (vanguard ore_hopper_sealed, sovereign ore_store_sealed): no heap; the lid extruded cover_h (.14) x wall,
  scaled .98/.94, top hull (walls stay dark), _split along x into `hatches` (3) panels, each inset (t .35, depth -.08)
  with a hull_dark ring: a closed hatch deck (the design system: vanguard tidy industry, sovereign sealed stores; the
  open bin of rubble is the corsair's ore_hopper_deep).
  add_drill(): part kind 'drill' (miner, slot 'tip': the bow's last segment, its +x face): _revolve (12-sided closed
  surface of revolution) collar 'drl@<face>#ring' (hull), head 'drl@<face>': bearing, `tiers` frustums each with a
  hull_dark step, cut teeth (boxes) round every step (extra row on the first two tiers), point; size = radius share of
  the face, length; gunmetal like guns (the collar takes hull paint); its face joins 'occupied'. The collar and head are
  _drill(bm, T, a, x0, zc, R, Lf, nt, kt, yc=0, m=12, rows=2) (and _revolve's yc: an axis off y = 0; yc 0 keeps the
  old floats, so drills built before it are byte-identical).
  add_cutter(): part kind 'cutter' (miner mining arms: mining_arm, a wing part named 'cutter', 50% on 'head'): on the
  arm's tip face a hull pod 'cut@<face>' (box radius x length, rear end tapered .7) sunk .1 r into the tip, then
  _drill at the pod's front on its own axis (8 sides, 2 tiers, 6 teeth, no side rows): three drills abreast read as a
  mining machine (a box of gravel with one drill did not). 'cut@' gets no pods or detail. The first cutter (12 sides,
  side rows, length 1) added ~1.2k tris and doubled LOD3 errors; the light one still collapses at LOD3 (12-ship trial,
  7 armed: LOD3 error .34-.67 -> .66-.85 m), so an armed miner's far mesh is a finer level (.46-1.42k -> 1.18-2.48k tris).
  "beam" (sovereign cutter_beam, optical mining): instead of the drill a _revolve lens housing 'cut@<face>#beam'
  (10 sides; trim collar, hull_dark throat, hull flare, glow_disc lens) on the pod's front. The corsair miner has no
  mining arm: boom_drill (add_boom "drill") puts a _drill (10 sides, 2 tiers, 7 teeth, rows 1, on its own axis yc =
  the boom's y) on the boom's front end; one_sided keeps it with the boom ('tur@'/'drl@' pieces named '/boom').
  add_hangar(): part kind 'hangar' (carrier, side faces, built last): a low plate cut (_split) into `count` bays,
  each _bay(): frame inset, then a pit (inset with negative depth: walls face into the pit) hull_dark walls; the back
  wall cut across z: hull_dark below, a glow_disc band (.2-.6 of its height), hull_lights above. _bay(trim=True)
  (add_hangar/add_deck get w['look'] from build; sovereign) makes the frame ring paint.TRIM: gold bay frames.
  add_deck(): part kind 'deck' (carrier, top face like a bridge): sloped plate, runway strip sunk in the middle (_split
  across y), glow_disc marker boxes along it, hangar block at the back whose front face gets a _bay facing the runway
  (found from the block top's edges: sg.extrude_face's list argument gets the new top alone, not the walls, so until
  2026-12 the bay was cut into the block's roof).
  _split(bm, face, axis, cuts, dist=0): bisect_plane a flat face into pieces in order along an axis (dist: points that
  close to a plane count as on it).
  add_lights() (spec 'lights', default on; after detail and panels, before symmetrize): lamps found by BVH rays over a
  grid one lens apart (so plating/machinery don't hide the outline): nav = outermost +y side hit, or the top of an arm
  or nacelle (kinds wing/nac) near its tip, by y; beacon/beacon_low = highest top/lowest bottom hit at y = .02 e
  (lamp at y = 0); stern = rearmost top hit there (dropped within 8 e of the beacon). fits(): hit face of a LAMP_ON
  part (no guns, no '#' loads), hull/hull_lights material, base .3 e + .2 x face extent from its edges (the bevel),
  free 8 e ahead and 2 e round it, outside every turret's sweep (yaw-muzzle x 1.1 + 2 e) and 3 e from muzzles.
  No nav hit fits -> each candidate face once at its centre (centres(): the bounds centre's x/z, put on the face by a
  ray along the candidate's direction; a corsair's boom hides much of the side and plating cuts the rest small:
  destroyer_02/cruiser_02 of the default pack had no nav lamps until 2026-12-19). fits() tests its 2 e ring with rays
  started .05 e off the surface, so a face tilted more than ~4 deg off its axis fails (the bounds centre, off a tilted
  face's plane, once passed by floating); balance rebuilds a ship with no nav pair (unlit). One-sided parts carry their
  own nav lamp instead of the search (add_lights spots, part key "lamp": boom_fighter on the boom's outer side, green,
  bay_fighter on the cage's rear bulkhead, red: the concept's lamps; on the corsair fighter boom, gatling and cage cover
  both sides, and a fallback onto the top's edge put the pair beside the centre line, one lamp from a few metres off):
  'lgt@nav/boom'/'lgt@nav/bay', kept by one_sided with their part, resolved['lights'] kind 'nav1' (export: not
  mirrored, written as nav).
  _lamp(): eight-sided gunmetal base .5 e high, dome lens (half a uv sphere, r .44 e, paint.LIGHTS), top LAMP_TOP
  (.94) e out, ~46 tris, part 'lgt@<kind>' (was a post, square head and cone: a lump up close). Lens e = 1.2% of
  spec size, .08-.35 m. resolved['lights'] = (kind, lens top, facing, e). arcs.free_at skips lamp faces (lamp_faces).
  Spec 'windows' False (fighters): hull_lights faces -> hull before the lamps.
  Markings (spec 'marks', roles.marks; False = none): plan_marks (before the hull vertex group and detail; its faces
  join 'occupied', so they stay plain) picks the hull number's side face (hull parts, the front preferred; else
  nac@/blt@/pod@ sides; first [emblem]+number (side_emblem) or number+[tally], kept only at t > .7; then the number;
  then, with a '-', prefix over digits as two text lines) and the emblem's face (arms' tops first on ships with arms,
  else hull/nacelle tops centred on y = 0, else a side). _fit: largest share (>= .45) of the block inside a convex face,
  off its edges; _clear: rays down onto the block on a grid must all hit plain plating (_mark_ok: material hull, a
  MARK_ON part) at its height. add_marks builds them after detail, before lamps; add_labels after lamps: per-face keyed
  chance (marks.labels), hazard (marks.hazard) 4:1 strips else a 2:1 label, cap ~size/4, centred on y = 0 or wholly on
  +y. _decal: one floating quad per glyph/item (own points, material LIGHTS, mark_off = .0008 Lb out), part
  'mrk@<kind>' (num/emb/lbl/haz), face int layer 'decal' = cell index + 1, or -(text line + 1) for letters
  (resolved['marks'] lines; export maps letters by reading order per side, so the mirror's copy reads forward).
  _frame(n): v up (world z; +x on tops/bottoms), u = v x n (reading direction seen from outside; a number_at top
  number turned half round: resolved line 'flip'). Glyphs have gaps, so
  no letter edge sits on y = 0. build deletes loose points and edges at the end (the mirror once left a centred
  label's cut edge twice; sub_mesh carried it into every turret piece, whose LOD errors then read 5-19 m).
  Accent marks (marks.accent, after the number and emblem): vanguard 'stripes' (str), sovereign 'line' (lin), corsair
  'slash' (sla): hull sides first, then nac@/blt@/pod@ sides, each tier at height min(.11 size, .85 x its tallest
  face) x 1, .7, .5 (t >= .55): before the pod tier, corsairs on short-sided hulls had none (now all of the pack's).
  'band' (corsair fighter) is paint, not a decal (add_band). marks 'number_at' 'top': the number's first tier is
  top faces across y = 0 (no emblem/tally beside it: a centred block is mirrored), emblem then on a side, and the
  tally (recipe marks.tally: its chance, default .45) a block of its own on a +y hull side, the front preferred
  (kind 'tally', part 'mrk@tally'; fleet.json markings.built 'tally'): before 2026-12-20 it was never built there.
  A hull JSON may set "chamfer" (cargo/carrier hulls: .1-.14, flat sides for racks and bays); 'face': 'top'/'bottom'
  is read for cargo only (other kinds choose top faces by kind). Hull vertex group: also hgr@/dck@, not glow_disc faces.
  Grid detail and add_engine skip the neighbouring faces that subdivide_edges also returns in 'geom' (an upstream bug
  that pushed out whole neighbour faces, burying a turret mounted on one). Grid blocks rise .02-.07 build units
  (spaceship_generator grid_length; was .025-.15: outlaw hulls' LOD errors doubled, far meshes as heavy as LOD0).
  add_plates(): detail 'plates' (battleship style; nacelle part "plates": true on its four long faces): flush inset
  frame, bisect_plane cuts across the face's long axis (axes from the normal, so n-gons work) into 2-6 plates, each
  raised .03-.09 of the short side with a rim one gap in, 22% sunk as hull_dark vents, `machinery` (by look) a sunk tray
  cut (_cut) into 1-4 x 2-5 small blocks of random height (lit tops on side faces, as grid); draws in plate order.
  LOOKS (spec 'look': None or a faction, roles.look): machinery share (.28 none/.08 regular/.35 outlaw/.04 sovereign),
  what a picked 'grid' becomes ('plates' for every faction: no box grid), chance an undetailed top/side/bottom face
  (not the tip) gets one more (outlaw .35, an extra draw from that face's detail stream), chamfer range, nozzle style
  (NOZZLES), swap: a picked detail category -> another after the draws (streams stay; regular antenna/sphere -> none,
  outlaw antenna -> cylinder, sovereign antenna/sphere/cylinder -> none; a front antenna that becomes none is a window
  band 'lights': design_system bans masts and spires); passed to add_plates and to nacelles as w['machinery'].
  Faction parts (design_system/): add_prow (kind 'prow' on 'tip', the bow's front face cut into prong | slot | channel |
  slot | prong, prongs grown to a wedge, a low floor in the channel; style rail: coils and a railgun socket (vanguard
  prow_rail on hull_split_*), lance: glowing channel and a prism_beam socket (sovereign prow_lance), fighter: a small
  split nose with a cannon/laser socket; its cuts use _split dist 1e-5: a cut through a chamfer corner, as
  prow_needle_short's on hull_ace_twin_needle_wide, made zero-length edges and get_aspect_ratio divided by zero). Corsair add_boom (kind 'boom': an armoured beam on two struts from a
  segment's biggest +y side face, weapons on its top/front/bottom as weapons.mount builds them) and add_bay (kind 'bay':
  the side stripped dark, a gunmetal truss cage, trim cryo spheres '#cryo', a glowing core, copper radiators 'rad@';
  "pod" without "cage": _rad_pod instead, a hull drum on two struts off the side, copper fin rings 'rad@', a glowing
  core ring at its back 'bay@<face>/core'; bay_fighter (cage + armour + pod, design_system type2_corsair_fighter.jpg,
  the five-lens review of 2026-12-20): the cage set into the hull: posts, braces and top ribs in hull material (paint
  gunmetal-titanium; hull_dark read as a black crate), X braces over the open top too, no bottom ribs or rails, the
  sphere at its front, the core behind it (core_r .62, core_h .78, full-height bars), 'roof' = copper slats across the
  back roof_len; 'armour' ('bay@<face>/armour', painted hull): a stern block behind the cage, taller than it, a ledge
  under it (ledge share) reaching past its outer face, front sloped back, a heavy top edge; the port nav lamp on the
  stern block's outer face. The pod (_rad_pod hang, drop 0: no struts, against the ledge; cowl: flared front round a
  deep dark intake, glow at its bottom, copper sleeves, no core ring, 'bay@<face>/pod' painted hull) under it. Other
  corsair bays (no armour) are unchanged. boom_fighter (out -.04: against the hull, struts only when out > .05):
  gatling/rockets keys = flat front plate + raised top plate + 'brow' (an armoured block over the guns),
  weapons.gatling (size .26, barrel 1.15 x the boom's length: long and slim as the concept's; at .3/.75 it read squat; six open barrels, drum, shroud/clamp rings, an open muzzle brake drum R x 1.1 round the tips; socket
  rotary, fixed) high outboard and weapons.rocket_box (3 x 4 open tubes, dark face; socket rocket, fixed) low inboard,
  sunk .8 of its length, parts 'tur@<face>/boom3', '/boom4'):
  both built on +y before the mirror (faces in 'occupied': no pods, detail, lamps, marks; their parts bom@/bay@/rad@ in
  FINISHED: until 2026-12 'rad@' was missing, pods and plates grew on the vanes, a 3.3k-tri pod on carrier_02's, and
  one_sided kept the pod's -y copy floating where the vanes went), then one_sided() deletes
  the boom's +y and the bay's -y copy and moves the boom's sockets/turrets to -y (ASYM; arcs mirrors only sockets with
  y > 0); res['asym']: com.y not forced to 0, make_lods without use_symmetry. add_bridge 'visor' (the band is dark
  glass, canopy material: corsair/sovereign) and 'trim' (a gold rim round the roof's overhang, sovereign).
  add_engine(): per rear cell an inset frame round a sunk hull_dark plate, then add_nozzle(): a 12-sided bell shell
  (profile NOZZLE: collar, neck, bell, lip; inside a dark liner wall and a step in to half the radius, then exhaust_burn
  walls + throat = exactly one exhaust_burn island per nozzle, which engine sockets and the nozzle check count; until
  2026-12 the glow began at .68 of the radius: from behind a flat disc); open back sunk in the hull; oval up to 1.6:1;
  bell length from one sg.uniform per engine block; faces take the plate's 'addr'.
  NOZZLES (LOOKS 'nozzle'): outline (_ROUND 12 sides, _OCT chamfered square), profile, lip ring, kind per band
  (trim, glow, plug: a dark centre body facing out; a last ring of radius 0 is a point, no throat): halo = trim collar,
  glowing funnel round a dark centre cone (a ring of light; was a nearly flat glowing disc); one exhaust_burn island each. add_engine: 'ring' (corsair) with an even count >= 4 on a
  face with h/w >= .3 goes in 2 rows. add_nacelle faction options: sides 8, intake 'halo' (gold rim, glow ring, dark
  core), louver n (dark slots on the long faces instead of plates; all faces bisected at once: per-face cuts left
  zero-length edges), nozzles k or [k, rows] (roles.expected_engines counts them).
  The rear cap is the forced engine face even if the chamfer put it in 'thin' (a flat cap over 3:1: hull_delta,
  hull_broadstern; until 2026-12 such a cap got no engine and check failed on nozzles).
  Spine segment 'rot_y' (degrees) tilts the end face about y and later segments grow that way (+ on a front segment
  droops the bow, hull_hook). H then includes the drooping nose, so guns grow and fewer fit: keep the bend in one segment.
  reset_scene() clears objects and orphan data before every build (keeps material names plain).
  The origin is the centre of surface (centre_of_surface: area-weighted, summed in mesh order; y = 0 exactly on a
  mirrored ship); Blender's ORIGIN_CENTER_OF_MASS varied in its last bits between builds (see Mesh order).
  canonical_order(bm): one fixed element order (see Conventions), at the end of build.
- shipkit/roles.py: recipe -> ship spec; slot anchors come from the chosen hull/nose segment counts and wing "name",
  plus 'base' (the middle block); a slot's "at" may be a list (one draw, the same part at each anchor that exists).
  Named anchors: recipe "anchors" {name: segment or list} are defaults, a hull's own "anchors" override them, and parts
  get the real segment name (battleship: main/second/third/drive/bridge/keel/flank; hull_hammer puts main on F3).
  Built-in anchor 'tip' = the bow's last segment (F<front + nose segments - 1>), before recipe/hull anchors.
  expected_engines(sp): cap engines + 2 per part of kind nacelle (nacelle, nacelle_heavy); check and fleet.json use it.
  export.expected_weapons(sp) reads a slot's 'set' too (count 1 on carrier and corvette turrets).
  Roles by size: fighter 5-8 m (canopy, arms; the concept's feel, not a copy (owner, 2026-12-20): every faction slot,
  hull and nose lists its concept part twice and 1-2 variants once (vanguard hull_split_interceptor_long/_wide,
  prow_fighter_long/_blunt, arm_canted_long/_short; corsair hull_corsair_fighter_long/_heavy, nose_chisel_short/_long,
  canopy_visor_long, boom_fighter_gatling (one big gatling) / _rockets (slim gatling over a big pod), bay_fighter_open
  (no pod, 2 spheres); sovereign hull_ace_twin_needle_long/_wide, prow_needle_short, arm_cantilever_wide/_short):
  2-3 of 12 per faction are all-concept; the wingtip 'set' fixes nacelle size, so no nacelle variants;
  corsair: hull_corsair_fighter (wide, flat arrowhead: [.7, 1.2,
  .48], a short taper, a stern flare; its anchors put the boom on F0 and the bay on base; no hull "chamfer": .3
  barely changed the outline and pushed the nose number behind the canopy, .38 left no room for boom and bay) and nose_chisel_fighter
  (drooped chisel), engines [2, 2] (two big nozzles across the stern), amber beacons, low long canopy_visor (frame
  painted gunmetal), boom_fighter = gatling + rocket pod on its front, bay_fighter, sight_red on tip, must boom_ +
  bay_ + sight_, marks number_at top + tally .8 + accent band ([.24, .36], width .08, tilt -20), style calm and recipe
  "rough"/"machinery" .1 (roles passes them into the spec; LOOKS outlaw .35/.35 put it over its 4200-tri budget)), corvette 9-12 (bridge_small low and long: a tall one read as a funnel; one F0 turret or railgun at size 2.1; arms, tip weapons size .6), frigate
  12-18, transport 18-28 (cargo on anchors 'hold' = F0/base/R0, bridge_cab on crew F2, turret 50% on aft R2; hull_barge: crew F1), carrier 28-40 (deck on F0, hangar
  bays on 'bays', command on the drive block), battleship 60-80 (the fleet's biggest; 30-45 until 2026-12-19, when the owner asked for
  bigger battleships: recipe "size" alone, same shapes, weapons and tris, far_m 595-645 -> 1085-1155 m; the field tests
  below were run with the old size; sovereign battleship and cruiser (one hull until 2026-12-20, every ship alike) list
  hull_sovereign_blade/prow_lance twice and hull_sovereign_blade_long (longer front, same width: at 1.15 wide the
  battleship's halo nacelles passed .7 of the hull's cross and balance rebuilt it) / _broad, prow_lance_long / _short,
  battleship drive nacelle_halo_out (pylon .36) / _aft (shift_x -.55), cruiser drive arm_sponson_swept / _long),
  cruiser 20-30 (step 5: between frigate and battleship;
  low bridge_cruiser/bridge_ridge on base, fore turret set size 1.8, 'second' (hull anchor, F1/F2) laser/missile/railgun,
  aft turret (no missile pods: a fixed weapon behind the bridge is blocked), 'drive' arm_sponson + wingtip nacelle or
  nacelle_heavy at radius .21; hull_stepped maps drive to R0), freighter 40-60 (step 5: crew block, 2-4 cargo modules
  joined by a thin bare spine (.5 x .5, straight hold segments with .2 gaps), small crew and big drive blocks flared out;
  hull anchors hold/crew/drive; cargo_tank_ring/_ring8, cargo_pod_ring or cargo_sphere on every hold (the owner: hull
  modules with containers, then container stacks, didn't read as a freighter), nacelle_heavy radius .25 with balance
  nac cross .8, belt on the drive block when no nacelle took it; amber beacons (recipe "beacon").
  Step 7 (between frigate and cruiser, and a civil ship): destroyer 16-22 (low bridge on base, fore turret set size 1.6,
  'second' torpedo_tubes (missile, "launcher": "torpedo": weapons._torpedo, two long tubes) or missile_pod (always: at
  .9 the default pack's three missed it), aft turret 85% size 1.4, 'drive' 70%: nacelle hugging the drive block
  (pylon .04) 2 of 3, else arm_stub (short thick arm) + wingtip nacelle; 30% none (a plain needle): until the
  refinement always arm pods, and every destroyer read as a small cruiser (tuning fork); hulls destroyer, rapier
  (long thin bow, wide drive), forecastle (raised bow block: fore F1), knife (wide flat blade); accent_zones without
  nacelles (big pod fronts read as loud patches); no keel_dorsal (refinement 2: on a thin hull it read as a mast or
  tail fin); marks DD-), miner 20-32
  (drill_head/drill_long on 'tip' (nose_mount: a short plain block so the drill sits on a flat face), ore_hopper(_deep)
  on hold F0/base/R0, bridge_cab on crew R2, turret 35% count 1 on 'guard' (head block F2; the crew segment has the
  cab: one top part per segment), nacelle_heavy 35% / belt 40% on drive, mining_arm 50% on 'head' (F2; dredge F1)
  with cutter_head on its 'cutter' tip (refinement 2: not named arm_*, the recipe's must-not bans 'arm_'); hulls
  miner, dredge (tall stern tower; its head is a straight block F1 + a short taper F2, so arms and the guard turret sit
  on flat sides: on the old tapered head the arms read as thin struts), rig
  (short stalk to a wide head); amber beacons, marks MN-/OR-, hazard .4; colours mustard, rust brown (was a dull red
  that read pink under outlaw patches), grey, olive brown; accent_zones without nacelles).
  Hull families (step 6, JSON only): silhouettes the old 'long box tapering to the nose' hulls lacked: delta, boom,
  hammerhead, blade, broadstern, hook, diamond, twinblock, carrier_twin, carrier_stepped, van, pusher, anvil (battleship
  third family: wide low head carrying the main guns), nose_chisel. A hull's "anchors" may also remap a plain segment
  name (hull_boom "F0": "F3" puts the canopy on the front pod) or drop a slot with [] (hull_broadstern "R1": []).
  One top part per segment (bridge/turret/deck/command: the biggest top face), so a block carrying a command block and
  a turret is two straight segments (hull_carrier_twin, hull_carrier_stepped, hull_pusher).
- shipkit/balance.py: rebuilds a ship with a new variant seed when a part is out of proportion, a weapon is blocked,
  it has lamps but no nav pair (unlit: design_system checklist 5) or it is heavy: game_tris (LOD0 tris with the game profile's bevel whatever profile builds, hull + turrets + marks; the
  GLB's count) over the recipe's "tris" [low, budget] (design_system/tokens/silhouettes.json game_lod0_tris_target).
  Wild ships keep proportions, never heavy. check fails a ship still heavy after TRIES ('over budget') and counts those
  under the low end ('under the tri target': 22 of 150, mostly the 60-80 m battleships at 5-6k, kept: a budget is a
  ceiling). Before it corsair frigates/transports went over (machinery + rough plates: a corsair transport's plates
  2.4k tris, a vanguard's .3k); fleet.json balance.heavy, balance.unlit (check: 'no nav lamps').
- shipkit/weapons.py, arcs.py: weapon meshes + sockets; firing arcs by BVH rays every 5 degrees. Turning guns
  (cannon, laser): Kit pieces tagged head (housing) / gun (barrels) in face layer 'turret' (2t+1 / 2t+2), the ring stays;
  res['turrets'] = socket index, weapon, up, yaw point (housing foot), pitch point (housing centre).
  mount(..., H, skip): rmin = max(fy * .2, H * .16); raised() puts a gun on a pedestal level with taller hull or an
  earlier turret ahead (superfiring), ignoring 'skip': bridge points and every turret part mounted on a face behind
  this one (shipspec 'mounted': part name -> face x). Counting a gun behind stacked guns towards a tapering bow, and
  counting its barrels (by vertex x) stood the guns ahead on tall columns; a gun ahead now sitting under the barrels
  of one behind reads arc 0 and balance rebuilds the ship. Battleship anchors avoid superfiring: each top turret slot is
  mounted ahead of or far from the ones before (no stacked naval look).
  Shapes: Kit.block (box with a smaller top: sloped housings), Kit.tube axis x/y/z, caps=False for hidden barrel ends.
  Cannon: sloped housing .28-.8 r, trunnion (axis y) + round barrels (sleeve, tube, brake); laser: plate + cheeks, drum,
  capacitor, sleeve, barrel, glow rings. Keep every turning piece below the socket (cannon .85 r, laser .8 r): arc rays
  start there and read 0 if they start inside geometry. Pieces stay symmetric in y (belly turrets are mirrored in z).
  Missile "launcher": "torpedo" (_torpedo, destroyers): tubes[0] long tubes (3.4 r, at most .9 of the face) on a
  saddle, breech block, clamp bands, dark muzzle ring and a torpedo nose in each mouth; socket ahead of the noses.
  The boxed pod of short tubes (_missile) read as a small crate from a few metres off.
  Faction weapons (w['look']; stats in design_system/tokens/weapons.json, used by the prototype): rail_cannon
  (_rail_cannon, vanguard turret: faceted housing, paired rail barrels with glowing coils), rotary (_rotary, corsair
  gatling: box housing, ammo drum across its back centred in y, six-barrel cluster; shroud segs SIDES['ring'][d]:
  'brake' has 2 levels and raised an IndexError at d >= 2), rocket (_rocket, corsair fixed pod of short tubes),
  missile launcher 'vls' (_vls, vanguard flush hatch block), prism_beam (fixed, the socket of prow_lance; no mesh of
  its own). Corsair cannon housings carry a shield plate; sovereign rings are trim (_ring_mat). Turning: cannon,
  laser, rail_cannon, rotary (PIVOTS; a part's "fixed": true mounts one fixed: the corsair fighter's boom gatling);
  FIXED railgun, missile, rocket, prism_beam; roles.FIXED_AHEAD (railgun,
  prism_beam) swap ahead of a top turret further forward (fixed_forward).
- shipkit/paint.py: the 8 materials (canopy glass, then lamp lenses LIGHTS, then TRIM: sovereign gold, metal .8, rough .3, on
  hull_base.png, one more draw call on ships with trim parts, in the far mesh's hull material; shared tiling textures, wired the way the glTF
  exporter reads them; hull_lights emission WINDOWS 4, lights LAMP_GLOW 8, KHR_materials_emissive_strength) and the paint:
  corner colour attribute 'Color' (-> COLOR_0, multiplies base colour) = hull/belly/gunmetal/dark/accent per part + per-face
  and per-part tone, set in shipspec.build; occlusion() multiplies in AO (BVH rays, 32 Fibonacci dirs) at export.
  FACTIONS (by spec look): colors hull/upper/belly/metal (+ trim), accents, glow (exhaust_burn/glow_disc emission colour,
  paint.materials), grime, patch + patch_share, cargo/tanks lists; faction_colors() fills spec 'colors' (roles.py, accent
  from f'{role}|{seed}|accent'). COLOR_0 is linear and multiplies the texture, so design_system's sRGB token numbers
  read too light: vanguard hull l .27, upper .44 were picked by eye (with .33/.8 it read white like sovereign).
  Corsair hull l .17, belly .11, metal .3 (was lighter: in renders its luma matched the vanguard's, 109-117 v 120-146;
  now 85-95: dark graphite). Corsair glow [.042, .505]: the token's linear value (until 2026-12-20 its sRGB HLS,
  white-yellow in Godot). Copper and accent stay the tokens' sRGB HLS: their linear values read dark red-brown and red
  in Godot (Compatibility, Filmic), the typed ones copper and burnt orange as in the concept (closeup.py's AgX shows
  them tan and peach: judge colours in Godot). FINISH (by look) for paint.materials(colors, look): hull/hull_lights metallic and
  roughness factors (vanguard .2/1 matte titanium, corsair .32/1 forged graphite, sovereign .08/.48 satin ceramic,
  none .15/1), canopy glass tint, trim metal/rough (sovereign gold .85/.24), 'worn' (corsair: the _worn textures). hull_dark faces of a sovereign ship (not
  guns, drills) take the belly obsidian (cowl seams, bay pits), others the base colour x .35 (guns x .75).
  Per-face tone TONE (regular .025, outlaw .065, sovereign .015, none .04); outlaws: hull l/s x grime (.92, .85),
  patch_share (.12) of plain M.hull faces (not guns, belts, cargo, accent) in one of the faction's patch colours, keyed
  by signed y (not mirrored); an outlaw spec whose colors lack 'belly' (made before factions) keeps GRIME/PATCH.
  Cargo colours: sample(faction 'cargo' or CARGO, 3) per container; '#tank' cargo[0]; '#pod' (holds) one TANKS colour per ship (cool tones:
  warm ones read as loaves); '#ore' (hoppers) per lump one of a ship's ORE pair (stream f'{seed}|ore'). Drill heads
  ('drl@', not '#ring') gunmetal; cutter pods ('cut@') hull. Lamp housings ('lgt@') gunmetal, lenses white paint (colour from their UV), no AO.
  Markings: material lights = decals.png (atlas, RGBA: alpha -> Alpha, so glTF alphaMode BLEND and PNG; until 2026-12
  alpha -> Math ROUND -> MASK: stair-stepped letters up close, broken into pieces a few px small; the atlas is white
  under clear texels, so blending and mips darken no edge) + decals_emit.png (lamp cells only); LAMP_UV from decals.json. mark_colors (stream f'{seed}|marks'): regular number
  ink light/dark against hull lightness (INK, hull hue), emblem the accent (if it stands out, 50%) else ink; outlaw
  each one of OUTLAW_INK; labels ink 30% towards the hull; hazard white. occlusion(): decals occlude nothing and get AO.
  Sovereign hull numbers use SOVEREIGN_NUMBER_INK (palette.json ink_dark_hls) on hulls with HLS lightness >= .5.
  Only the negative decal IDs in mrk@num are text. Keep the symbols, crest and line in their original inks.
  geometry/markings.py checks the broadside sightline past the nacelles. Apply side-number transforms after computing
  the surface centre in shipspec.build to keep Decimate inputs stable. See tests/test_paint.py for both sides.
- shipkit/validation/mesh.py runs Blender's mesh validation just before glTF export. Only baked hull LOD and FAR
  meshes may lose duplicate faces or edges. Compare vertex positions, unique loops, edges and surviving winding/material
  pairs. Keep the [mesh] diagnostics in the build log. Test with tests/test_export_mesh.py and tests/check_far.gd.
  Materials and the render world use the default node trees in bpy 5.3.1. Avoid the deprecated use_nodes switch.
- shipkit/export.py: bake bevel, split_turrets (head/gun meshes by the 'turret' attribute, mirrored copies by side), AO, box UV (one tile per TILE_M = 4 m),
  smooth_round (after the bake: set_sharp_from_angle 50 deg, then use_smooth on ROUND parts '#pod'/'#tank' and lamps
  'lgt@' alone: set_sharp_from_angle shades every face smooth (Blender 4.1+), so until 2026-12, called after use_smooth,
  it left whole ships smooth across bevels and chamfers and LOD levels 80-100% smooth: the shading jumped at each LOD
  switch), round_uv (after box_uv: vessels u = x, v = arc round their own axis, found per island where
  the side faces' normals meet in y-z; ends |n.x| > .7 keep box UV),
  lamp_uv (lenses onto their colour's cell of decals.png: nav by side of y + com, stern white, beacons spec 'beacon';
  'brg@' hull_lights faces shifted in v onto the panoramic row paint.WINDOW_ROW), scale to metres, sockets (engines,
  weapons, lights_of: socket_light_N), LOD meshes (make_lods: hull
  decimated, turret pieces rebuilt; error in metres), far mesh (make_far, see Conventions), collision, GLB + fleet.json.
  Markings: decal_uv (before the attributes go) stretches each decal island over its cell, by position in _frame
  (an island shaped like its cell turned 90 deg, a label add_labels laid across a top face: in the frame turned the
  same way, (v, -u); until 2026-12 those, about half the top labels and hazard strips, were squashed 4-16x).
  A base object (the ship without decal faces, sub_mesh) is what make_lods/make_far decimate and measure (base=)
  and collision hulls; then LOD0's decal points move out to decal_lift(d1) = 2 d1^2 / (.05 * 2^24) (d1 = LOD1 error
  x PX_PER_RAD: 24-bit depth, near .05 m; Godot Compatibility's reversed z (GEQUAL) on D24 unorm gains nothing),
  2 mm .. .3% of length (DECAL_*). mark_lods (after make_far: the far mesh has none) puts markings into the levels
  (until 2026-12 LOD0 alone had them: a number 3-21 px tall, 63 in hi, vanished at the LOD1 switch): decal_groups
  (one island, or a text line per side), kept in level k while >= MARK_LOD[0] (2) px at its start err[k] x
  PX_PER_RAD; rays down its normal (5 x 5 per piece, going on under the back of a part over it: a ceiling) plus the
  level's points over it find the decimated plating; lift = top + 2 steps to min(level end, MARK_LOD[1] = 3 px
  distance), else (1 step to the level's end) the most it may float, MARK_LOD[2] = 4 px at the level's start off the
  lowest point (ultra's plated LOD1: the height a quarter of the rays lie under; the lowest point was the bottom of a
  seam between plates, and 65 px emblems went at 53 m); dropped from that level on if a ray misses, starts under the level's surface, or it won't fit; each
  level's 'lights' surface stays under LOD0's (smallest go first: Godot rejects a level list not shorter than the
  surface's own). Kept levels are baked (new_from_object) and the lifted decal faces appended. Default pack: marks
  vanish at median 1.25 px (was 3.9), max 3.5 (was 21.4; hi 62.8); +0.8% LOD1-3 tris (hi +0.3%).
  fleet.json 'markings' {number, emblem, style, built, tris, offset_m, items, lods: [kept, tris, highest lift] per
  level}; verify checks each level's 'lights' tris >= its markings and < LOD0's. arcs.lamp_faces skips 'mrk@' too.
  shipkit/glb.py: rewrites the GLB (off_scene: far node out of the scene with the ship's transform; LOD nodes ->
  MSFT_lod per node, COLOR_0 floats -> normalized RGBA bytes, images -> textures/), reads it for verify.
- shipkit/closeup.py, geometry/ultra.py: the trial 'ultra' profile (2026-12, asked for by the owner; profiles.py 'detail': 'ultra';
  not in --profile both). One name, two ways by class (the owner, 2026-12-25; closeup.armoured: recipe size[0] >=
  PLATED_M 28): carrier, freighter and battleship wear armour plates all over (finish_cells); the other seven keep the
  hull clean ('sites': only recesses, turrets, engines and cockpit are dressed) and get a few props (Dresser.props:
  thruster blocks near bow and stern, then vents, hatches, service boxes; sized by S / STYLE size, so alike in every
  faction; seat() shrinks one to .4 of its size on narrow faces, and one that fits nowhere gives way to another kind).
  export_fleet runs the hi flow unchanged and closeup puts two levels in front: LOD0 (every plate,
  vent, pipe, bevels where no plate lies: BEVEL 3 segments plated, 2 clean), LOD1 (the same without bevels and small parts), then the hi
  mesh (LOD2) and its own levels; turret heads/guns the same. prepare() right after balance: builds the ship again with
  spec 'round' (ROUND 4 plated, 3 clean; geometry.mesh.ROUND: sides of revolve, tubes, lamps; reset after every build), checks its sockets
  against the hi build, ultra.flatten (triangulates bent faces: plates and the baked mesh must agree), Dresser.layout
  (bevel weights: no edge or corner touching a plated face is bevelled, the bevel threw .4 m spikes there), dress,
  AO on arrays (Soup.occlude, no shadow from glass), then the ordinary build again (reset_scene clears everything).
  round_spec: the round build stands on the plain build's centre (spec 'origin'), because paint.paint draws patches and
  tones by a face's place (about its own centre 31% of a corsair battleship was painted anew at the LOD2 switch).
  --wear: _wear takes the wear of the bevelled hi mesh, _lend lays it on the round build (weather() there picked other
  plates and edges: 11% of the hull worn, 1% at LOD2). _touching: a turret whose fittings reach another turret in its
  travel (corsair cruiser_02) loses them. quality compares LOD1 with the unbevelled round build (assembly.inspect).
  apply() after make_far: levels, errors (sources COCKPIT and THROAT are left out), decals moved onto the plates,
  far errors + the hi level's. Collision, sockets, arcs, far mesh stay hi's. Same seed -> byte-identical.
  STYLE (by look): 'mix' = share of regions with big/medium/small plates (no small ones in any faction: their clusters
  read as brickwork, on a corsair battleship as rows of 'ㅁㅁ'); cells(): a triangle or nearly one is cut across its
  length only (cuts both ways left shards along its long edge: 4 triangles a face, now 1.2). Dresser.marked: plates under a marking stay plain; a number wholly inside a plate with the gap between
  its digits at the plate's centre was missed once (a thruster block on "33"): tests/test_ultra.py.
  Textures: closeup.textures draws make_textures.main(4096, folder) once into shipkit/textures/4096 (gitignored; 'done'
  holds the hash of make_textures.py: drawn again when it changes; files are moved in whole, builds may run side by side),
  paint.MAPS overrides TEX; export_image_quality (not export_jpeg_quality) sets the exporter's JPEG quality (92).
  The fighters' canopy is BLEND (closeup.GLASS); the add-on makes it plain alpha as 'lights', or its shadow darkens the cockpit.
  Trial (Godot 4.6.3, Compatibility): 30 ships, 10 classes x 3 factions: validator 0 errors, import 0 warnings.
  Frame rates on a real GPU: not measured.
- shipkit/checks.py: role check and re-import check (verify counts triangles from the GLB's index accessors: Blender's
  importer drops a face doubled back on another, which Decimate makes; markings: lights alphaMode BLEND, enough tris).
  check_roles also fails a ship with one-sided parts (res['asym']) whose centre (res['com'].y) is more than ASYM_COM
  (.12, design_system 04's asymmetric balance limit) of its width off the centre line ('lopsided'; corsairs reach .097).
  profiles.py: game/hi (and trial ultra) settings, LOD ratios, default roles, FACTIONS / LOOK_OF.
- shipkit/parts/*.json, shipkit/roles/*.json: the kit content. Part kind = JSON "kind" (none = wing: the arm_* parts; belt = side armour; drill = miner's bow drill; cutter = drill on a mining arm's tip; cargo shapes: boxes, tank, the HOLDS, hopper). Recipe "style" (optional) = detail table per direction. Recipes hold no colours (paint.FACTIONS
  does). "looks" {look: {share, any recipe keys}}: roles.recipe_for(name, look) lays a look's keys over the shared ones
  and keeps only slots whose "looks" list (if any) holds it; roles.shares (default 1 each); roles.look: ship k of a role
  (number seed) takes the factions in turn by share (smooth weighted round robin: _01 regular, _02 outlaw, _03
  sovereign), other seeds draw from f'{role}|{seed}|look'; balance.build_role passes the base seed's look on, so
  rebuilds keep it; build --look overrides (profiles.LOOK_OF: vanguard|corsair|sovereign, the design system's names,
  or regular|outlaw); fleet.json 'look' and 'faction' (profiles.FACTIONS: look -> vanguard/corsair/sovereign, None for
  a spec with no look). Doctrine (design_system tokens):
  vanguard rail turrets, VLS, spinal railgun; corsair cannon/twin mains/rotary/rocket/torpedo; sovereign lasers on gold
  rings and a prism beam. The corsair fighter follows design_system/references/type2_corsair_fighter.jpg (2026-12-20;
  before it, a written merge spec of two references): starboard gatling + rocket pod on the boom's front, port truss
  cage set into the hull (sphere at the front, big amber core, copper slats at the back, a tall stern block) with a
  cowled pipe pod under it, framed dark canopy, red sight under the bow, two burnt-orange bands behind the nose tip,
  the number on the nose top (off-white: mark_colors, a ship with a band; reading from the front as the concept's
  '44': plan_marks turns the top number's frame half round and marks its line 'flip', export.decal_uv maps it so;
  _frame alone reads from behind), tally marks on the nose's side. The corsair glass (paint.FINISH) is the token's
  linear value (.0039/.0031/.0023): typed in (.05/.04/.03) it read as brown panels, like hatches; vanguard and
  sovereign glass stay as typed (teal and gold glass in Godot, as in their concepts). hull_boom: no nav lamp fitted (boom and bay cover its sides), so no look
  uses it.
- shipkit/textures: hull_normal, hull_base(_worn), hull_lights_base(_worn), hull_mr, hull_windows_emit, hull.json made
  by textures/make_textures.py (committed; rerun only to change them; hull_lights_diffuse/_emit are the original
  generator's, only for its own unused create_materials). layout(): one row of panels per window deck (1 m, seams
  between the decks), panels .4-2 m along u (random start per row), 30% cut across outside the window band (BAND
  .36-.64 of a row), 20% a cluster; features: hatch, vent, bolt row, access plate, fine seam (~50% of panels, never in
  the band). Drawn at 4096 px (1 mm) as height (12 mm V seams 3 mm deep, 18% of panels 1.2 mm proud) -> normal map,
  averaged to 2048. Panels .955-1 tone (10% replaced, .885-.925), mean MEAN .82 (renders as bright as the old texture's
  .8877 with its bumpy, tilted normals). Until 2026-12 the normal map was the original generator's: overlapping
  rectangles, each plate its own tone (brickwork on big ships) and letter-like insets ('ㅁㅁ', 'コ') on every hull.
  worn(): the corsair variant (paint.FINISH 'worn': hull, hull_lights, hull_dark, trim), same normal/mr: seam grime,
  dark runs down from leaking seams/slots (streaks), blotches, chipped paint off the seams, scratches, 6% replaced
  panels (with 12% and a broad seam halo a corsair battleship's 1 m rows read as brickwork). hull.json far_uv
  (export.FAR_UV): a plain-panel point flat and at the mean in both window textures, roughness FAR_ROUGH (.6: a
  shinier .51 point, picked once the worn texture changed, made Godot far meshes read 5/255 darker).
  windows(): DECKS = 4 rows per 4 m tile (1 m
  apart: standard, round, LONG panoramic, slim), rooms of lit (~75%, warm/white/cool/amber LIGHT) and dark windows, seed
  33 (picked for lit rows). textures/make_decals.py (make_textures calls it): decals.png (2048 RGBA atlas), decals_emit
  (512, lamp cells), decals.json (cells as UV boxes, v up): lamp cells (red, green, white, amber), hazard and solid
  in a row near the bottom, make_decals.GAP (128 px) clear of every other cell, round the atlas' edges too (a marking is
  mapped to its cell's very edge: until 2026-12-25 the lamps touched the digits 0-2, navy.0 and, round the edge, navy.6,
  whose borders glowed green, amber or red; hazard drew lines on worn labels; tests/test_finish.py), stencil
  glyphs 0-9 A-Z - (octagonal pen on a 4 x 6 grid, clean and worn rows), emblems navy.0-7 / outlaw.0-5 (worn),
  label0-7 (clean, worn), hazard(_worn) (tiles along u), tally, solid; wear(): noise holes + scratches.
- godot/addons/shipkit: msft_lod_gltf.gd (GLTFDocumentExtension, preflight OK for every glTF) keeps the off-scene LOD
  meshes as node metadata, and for a node with extras far_node/far_m the far ImporterMesh, its distance and its own
  MSFT_lod levels (meta _shipkit_far).
  ship_import.gd (EditorScenePostImportPlugin), for files whose ship node has extras.shipkit:
  _pre_process (after Godot made -convcolonly a StaticBody3D, before shadow meshes/LODs) turns everything about +Y
  (import option shipkit/forward: -Z default, +Z, +X = off): ImporterMesh data (clear + re-add), the kept LOD meshes,
  ConvexPolygonShape3D points, and every node transform T -> R*T*R^-1 (so a socket's old +X is its -Z).
  _post_process: LODs (any MSFT_lod file) - appends LOD vertices to each surface and sets one index list per level,
  keyed by lod_error_m (two steps because Godot's own generate_lods clears LODs in between); then, if Root Type made
  the root a CollisionObject3D, moves the StaticBody3D's shapes straight under the root and frees the StaticBody3D.
  _decals (shipkit files): Godot imports glTF BLEND as TRANSPARENCY_ALPHA_DEPTH_PRE_PASS (gltf_document.cpp): the
  'lights' surface in the depth/opaque passes too (+1 draw per ship) and decals (lifted off the plating) casting
  shadows; the add-on sets that material (resource_name 'lights', no resource_path: not a material the user swapped in,
  still ALPHA_DEPTH_PRE_PASS) to TRANSPARENCY_ALPHA (alpha pass only, no shadow) and render_priority MIN: drawn first
  among transparent things (decals lie on an opaque hull, so everything transparent in front comes after: flares).
  plugin.gd registers both and turns mipmaps on for the shared textures (see Known).
  _with_lods also rebuilds the shadow mesh (positions welded, same LOD keys): the renderer picks the level on the mesh
  and draws that index from the shadow mesh, so Godot's own shadow mesh (its own levels, often none) crashed the
  Compatibility renderer (out of range) once a far ship's shadow was drawn.
  Far mesh: _turn turns it and its levels; _walk (after the ship's children) builds it with _with_lods (shadow mesh if
  the ship has one; ImporterMesh.create_shadow_mesh is not exposed to scripts), takes the ship mesh's surface materials
  by name, adds MeshInstance3D <ship>_FAR beside the ship (same transform, cast_shadow/layers/gi_mode),
  visibility_range_begin = far_m * import option shipkit/far_distance (default 1, 0 = none), begin_margin 5% (with
  fade off the margin is hysteresis: out at 1.05, in at 0.95), and sets the ship's visibility_parent to it (the whole
  subtree, turrets included, hides beyond; the renderer evaluates the parent once, so ship and far flip together).
- godot/examples/turret_aim.gd: example Node (not part of the add-on): finds turrets by extras, turns heads/guns
  towards target/aim_at() with speed and pitch limits, rest outside the socket's arc, sockets_on_target(). Pitch is
  solved for the socket's height above the pitch axis; `forward` must match the import option shipkit/forward.
- godot/examples/ship_lights.gd: example Node3D beside the ship node (under it, the far switch would hide the lights):
  one MultiMesh of camera-facing quads per ship (one draw call), instance colour = extras color, custom = blink
  [period, on, phase] + directional flag; the shader blinks from TIME, keeps flares >= min_px, fades nav/stern lamps
  facing away, adds (blend_add) in front of the hull. Tested Godot 4.6.3 Compatibility: 8 ships, +1 draw call each.
- godot/benchmark (project.godot, bench.tscn, bench.gd): frame benchmark for the owner's devices. `shipkit.py bench`
  (no bpy with --pack) copies it, the add-on, ship_lights.gd and a game pack (built, or --pack copied over in place
  so unchanged files keep Godot's import; a wipe of ships/ lost the .import files and a non-editor run found no
  loader; the add-on is copied in place too: deleting it lost Godot's .uid files, a warning per script on every
  open) into bench/ (gitignored); --renderer rewrites both rendering_method lines. The add-on is enabled in
  project.godot and is active on the very first import (checked: LODs, far meshes, mipmaps). bench.gd: ships from
  ResourceLoader.list_directory (works exported), kinds in turn on a seeded jittered grid (cell 1.25 x longest, a few
  layers), lights per ship, far off = visibility_parent cleared + _FAR freed; an unmeasured tour of every pass first
  (shader compiles), then far/mid/near (1200/300/100 m beyond the edge, orbiting) and inside (between two layers);
  frame times from Time.get_ticks_usec (not the smoothed delta), GPU/CPU render time, draws/tris/objects monitors.
  English UI built in code (no font needed), Copy results, user://shipkit_bench.txt; `-- --auto --count= --lights=
  --shadows= --far= --sky= --msaa= --seconds= --warmup= --out= --shots=` for scripted runs. MSAA (VERSION 3): menu or
  --msaa=0/2/4/8 sets the viewport's msaa_3d at Start (default off), shown on the screen line. Tested here (llvmpipe/lavapipe):
  Compatibility, Mobile, Forward+ all complete with 100 ships; Mobile on lavapipe stalled for minutes in the first
  loads, then ran (seen only here).
  Space backdrop (VERSION 2; on by default, off with --sky=0 or the menu: the plain background): godot/benchmark/backdrop
  (the owner's pick, a bodies_test.py output: seed shipkit-1 smooth sky, space colours, sun hidden; calm star/gas/
  terran/moon sprites 16-512 px; 2.4 MB) or `bench --backdrop DIR` (sky/ or sky_nosun/ + bodies/). shipkit.py
  backdrop_files checks every file before anything is copied; bench_backdrop copies them (files of an earlier backdrop
  go) with backdrop/sky_body.gd and skybox_faces.gdshader and writes .import files only where missing (Godot fills in
  uid, paths, deps): sky faces VRAM high quality (BPTC / ASTC 4x4, 1 MB a face; plain S3TC/ETC2 darkened the dark
  nebulae and tinted stars green), sprites lossless. bench.gd _set_sky: sky shader on the six faces via load()
  (exported games have no PNGs; a project whose PNGs were deleted after import still draws it), ambient from the sky
  .45, sun colour = params.json star colour half to white, cam.far 400 km; bodies placed as bodies_shot.gd (BODIES,
  MOON). The sun comes from the star in both modes (low on the right: the old (-38, -32) sun put the star in no pass;
  now the planets show in far/mid, the star and glow in mid/near). Checked here (50 ships): all 3 renderers with the
  sky; Compatibility draws +3 in far/mid/near, VRAM 67 -> 91 MB; llvmpipe decodes BPTC in software, so frame times
  with the sky mean nothing here.

- godot/prototype (plan step 8, 2026-12-19; `shipkit.py proto`: godot_project() shared with bench, PROJECTS lists each
  project's folder and examples; copies the folder's top-level .gd/.tscn/project.godot, turret_aim.gd, ship_lights.gd,
  the backdrop and a game pack, default --per-role 6 so every role has two ships of each faction; proto/ gitignored): a fleet battle
  that uses the kit as a game would; never touches shipkit/ or the add-on. main.gd coordinates the game.
  battle/formation.gd lays out both fleets. ui/ owns panels, menu, HUD and labels. flight/ owns dust and sound.
  sky_system.gd assigns moon_host_kind and moon_number from the layout. Use those for labels and reserve
  blockers for shadow calculations. Sprite moons can have no blockers in an otherwise dynamic system.
  The player faces the computer,
  each of the factions in side_looks (menu "세력": MATCHUPS, default vanguard + sovereign interleaved v corsair; CLI
  --player=/--enemy= take vanguard/corsair/sovereign or regular/outlaw; side_names 'Vanguard+Sovereign'/'Corsair' in
  the summary and console, side_ko on screen, node names Player_/Enemy_) from fleet.json role/look (a role lacking a
  side's looks takes the other side's; warships take
  armed kinds first: carrier_03 of the 4-pack has no guns); ROWS per side x1 (small, 25) or x2 (large, 50), fronts
  700 m from the middle; Formation.even_sides() balances the fleets. every armed ship's dps (x ship.LANDS) and every ship's hp set to its role's mean
  over both sides (the outlaw ships of the 4-pack carry more turrets: AI v AI it won 7 of 8 before). LANDS = the share
  of its dps a weapon really deals while its ship is engaged (target within 1.2 x reach), by kind and mount, measured
  from the summary's "weapons" lines. Divide total credited damage by the sum of dmg / reload x w.up.
  Use tests/profile_combat.gd for fixed-step matchups and tests/check_missiles.gd for GLB launchers and hits.
  Use tests/profile_battle.gd with a renderer for fixed-step frame times and draw calls across command,
  spectator and test flight views. tests/profile_command.gd separates the command opening into frame phases.
  tests/profile_endurance.gd checks repeated battles and cleanup on return to the menu. See docs/09_quality.md.
  Phase 19-5 calibrated rail_cannon, rotary (turret and fixed), rocket, prism_beam and torpedo separately.
  Standard missiles and VLS keep the earlier .41 coefficient. Earlier measurements used two looks. The first guesses
  (.4/.5/.9, fixed = turret) overrated lasers and fixed guns, which the navy's kinds carry more of: navy 2-3 of 12;
  measured, 9 of 24 (seeds 13-24 not used to measure: 6 of 12). Left: the navy's only cruiser kind has small short
  lasers (cruiser damage 80k v 115k over 24); a side with no armed ships left loses (its civil ships give up); sides alternate who ticks
  first; game time (pause, speed) in fixed 1/60 s steps (STEP; an accumulator, at most 1 s a frame); spacing push on a
  grid at 10 Hz; picking by screen distance (the import's StaticBody3D are freed); --auto: both sides AI, camera tour
  (overview of the armed ships' middle 75%; close-ups cut to a ship from the sun's side at 1.7 x its length, its
  target framed only within 3 lengths, the rig moved by the ship's velocity: it eases to its goal), --shots, summary
  with per-role shots/damage and survivors. Same --seed = same battle at any frame rate, speed, renderer or camera
  (checked: speed 8 and 3, identical summaries): the game draws only from seeded streams (main rng, each ship's, fx.rng;
  the camera tour has view_rng) and reads guns at rest (ship._muzzle: the socket's transform in the ship as built,
  _rel(); the visible muzzle only draws shots, bolts fly the game's time); until then a remainder step per frame, an
  unseeded randf() and turrets turned near the camera made the same seed end 3:28 / 3:12 / 6:27 on 3 renderers. ship.gd: ROLES
  (speed, turn, accel, armour, strafe/standoff), WEAPONS (cannon/railgun bolts, laser beams, homing missiles), hp =
  HP_PER_M2 (1.6) x armour x length^2, turret damage by head size (head box / .8), fixed by length / 14 (>= .8);
  standoff ships close to .8 x the shortest gun range (missiles aside; using the longest kept destroyers out of their
  guns' range) and, nearer, circle at that distance down to half of it (backing out to it let longer guns keep
  lasers out of range); fixed cannon/laser fire within 20 deg of the nose (12 left strafing fighters' guns idle); strike craft count other strike craft as twice as far; turrets keep a yaw per weapon (TRAVERSE 70
  deg/s, fire within AIMED 8 deg) for every ship alike: gating on turret_aim.gd only near the camera made the side
  the camera started behind lose; turret_aim.gd only turns the visible turrets near the camera (far_m x 1.15), its own
  _process off and called in game time (visual only); missiles: fast ships dodge (v - 20) / 100, at most .6. fx.gd: all shots and
  glows in two MultiMeshes (buffer rows: 3x4 transform row-major, colour, custom; checked under a real renderer:
  the headless dummy MultiMesh reads back nothing), widths kept >= 1.8-2 px (1.3 px beams read as dotted lines). cam.gd (focus/yaw/pitch/dist, near =
  dist x .004), overlay.gd (icons below 10 logical pixels of projected radius, same-side groups in ui/contact_groups.gd,
  pilot brackets, hp bars and orders. It skips points far off screen because huge projected
  coordinates broke polygon triangulation). Test flight (menu "Fly", --flight=<ship>; added 2026-12-19 at the owner's
  ask): one ship of the pack (main.catalog: ROLE_ORDER, then look) flown by hand (ship.piloted: _fly from stick =
  turn/climb/throttle, the role's speed/turn/accel; _pick_target: the clicked/T target, else the nearest in reach;
  guns toggle), cam.gd chase (focus on the ship, yaw = heading + yaw_off; only wheel and middle drag move it),
  TARGETS: 3 still outlaw ships (ship.dummy: no AI, no fire) that come back RESPAWN 4 s after they blow up (the dead
  are freed in flight; a battle keeps them for statistics); N/B swap ship in place; overlay brackets the target and
  points to it from the window's edge; --auto --flight flies a weave, swaps every 8 s, quits after --limit (40).
  Dust (DUST_SHADER, one MultiMesh, places from a hash of INSTANCE_ID: MODEL_MATRIX gave every speck one place)
  wrapped in a box round the eye (length x 8, 80-240 m), streaks along the ship's velocity (2.5 m at top speed):
  without it a chase camera over a sky at infinity showed no motion (owner: "no forward movement?"). Keys are read
  by physical_keycode / is_physical_key_pressed (main and cam), so a Korean input mode doesn't stop them.
  Manual fire (owner: "let me feel the shooting"; default in a test flight, G = auto fire, --auto flies with auto):
  ship.manual/trigger/aim_point; _fire_manual: turrets turn (TRAVERSE) to the mouse's point inside their arcs and fire
  within AIMED, fixed guns along the nose, bent to the point inside their cone; _shoot_free: spread, _ray_hit (first
  enemy sphere of .75 radius on the way) -> bolt/beam/missile that hits it or flies on. main: trigger = left mouse or
  Ctrl, aim_point() = enemy under the pointer (led for 450 m/s) else the pointer's ray; `mouse` comes from motion
  events (_input), not get_mouse_position, so test scripts can aim; right click locks a target (T too; missiles home on
  it). Manual shots kick the chase camera. Both firing paths call shot_fired with the muzzle and weapon.
  Ship.damage emits a single impact or destruction sound. audio/weapon_bank.gd synthesizes ten firing cues, five
  impacts and a hull rupture. audio/combat_sounds.gd shares 12 spatial players across modes. M toggles sound,
  --sound=0 starts muted and --auto skips audio. See tests/check_sounds.gd. overlay _sights:
  a ring at the pointer (red over an enemy), a cross where the nose points; HUD weapons ready/total per kind.
  Checked: Ctrl held at 260 m, pointer on the frigate: fighter 6 shots, 48 dmg; battleship lasers 24 shots, 337 dmg;
  auto battle (seed 3) unchanged.
  Battleship size and the battle: hp = armour x length^2 and turret damage by head size, so the 60-80 m battleships
  (2026-12-19) have 3.2 x the hit points (6.4k -> 20k) and 1.4 x the damage; the battle is now a duel of the two
  battleships and the outlaws won 7 of 7 (seeds 1-7; LANDS and the 9 of 24 were measured with 30-45 m battleships).
  Before phase 19-5 the alliance won 7 of 7 on the three-faction 60-pack (x8, seeds 1-7).
  Keep the socket weapon "missile".
  Select TORPEDO by launcher only, before rolling cooldown and applying ship scale. VLS retains its lift.
  On-screen text (menu, help, HUD, end panel) is Korean (owner's ask; KO names roles/looks/weapons: 이지스, 커세어,
  소버린; _josa picks 을/를, 이/가; Hangul comes from a system font: checked on Windows); the --auto summary
  (_summary(), file and console) stays English.
  Shots by faction (design_system/tokens/weapons.json): ship.SHOT (vanguard #38E8FF, corsair #FF8C1A, sovereign
  #00F0D4; main.faction_color: the side's COLORS when a faction is on both sides or a ship has no look) and VFX keyed
  "<weapon>", "<weapon> fixed", "<look> <weapon>" merged into each weapon at _find_weapons: streak len/w (railgun 38/.36
  with a muzzle ring glow, corsair cannon 9/.45), beam dur (fx.beam's 5th argument, beam_dur: laser turret .14, fixed
  .1, prism .55 with a white core beam), tracer col (rotary amber), trail (missiles: vanguard pale blue, corsair torpedo
  orange), blast (fx.impact: corsair cannon 1.4, rocket 1.6, one torpedo explosion at 2.2), salvo (rocket: 2 more
  bolts drawn, hit null, fixed offsets). Drawing only: no rng draws, stats untouched; seed 3 x8 gives the same summary
  apart from the side names (checked 2026-12-19).
  The battle path is unchanged (seed 3, speed 8, 120 s: summary identical to before). Checked here (2026-12-19, 4-pack, x2, seed 3): Compatibility, Mobile,
  Forward+ and headless play the identical battle, 0 script errors; a fresh project imports in 14 s, 0 warnings; draws
  mean/max small 155/414 (Compat), 71/199 (Mobile), 155/620 (Forward+), large (100 ships, Compat) 234/724.
  Factions (60-pack, x8, seed 3): headless and all 3 renderers the identical battle (navy wins 3:03, 6 left), 0 script
  errors, import 21 s, 0 warnings; draws mean/max 137/315 (Compat), 70/179 (Mobile), 128/277 (Forward+). Mobile on
  lavapipe stalled twice in the first load (worker threads all on one mutex, ~3% CPU, 25 and 15 min); after loading
  and drawing each ship once in a SceneTree script (pipeline cache filled) it ran. After the design review (radiator
  fix, tri budget: some corsair ships changed) the 60-pack, seed 3 x8: headless and all 3 renderers the identical battle
  (navy wins 2:39, 5 left), 0 script errors, import 15 s, 0 warnings, draws mean/max 167/313 (Compat), 90/177
  (Mobile, no stall this time), 173/280 (Forward+). With the corsair fighter and the nav fix (same seed and pack size):
  all four identical (navy wins 2:26, 6 left), 0 script errors, import 14 s, 0 warnings, draws mean/max 180/320
  (Compat), 91/180 (Mobile, no stall), 173/266 (Forward+). With the fighter and sovereign battleship/cruiser variants (headless only):
  navy wins 2:17, 6 left, 0 script errors, import 0 warnings.
- backdrop/ (adopted 2026-12-18 for the benchmark, see godot/benchmark, never
  touches shipkit/ or the add-on): space-3d
  sky port (space3d.py -> 6 faces + params.json, sun pos in Godot world axes; render_faces.gd; xvfb-run only on Linux
  with no display), pixelate_sky.py (320 px / 24 colours: stars the shrink would average away kept at their peak, 1/6 of
  the palette for stars, Floyd-Steinberg per face: dithering the 6-face strip ran error over face edges, a seam line),
  sky shaders f_front..f_bottom. fleet_test.py: one seed, smooth/pixel/pixel + planets, a `shipkit.py bench` project
  (ships imported by the add-on) running fleet_shot.gd, sheet.png + draws.json; --planets renders
  examples/pixel_planets/*.json with PixelPlanets (PIXELPLANETS): a planet pixel = a sky pixel, star in the sun's hue,
  giant/galaxy in the two brightest nebulae's. ship_shot.gd/pp_shot.gd load GLBs at run time (no import hints): they free
  the '-convcolonly' collision mesh. The sky draws no counted draw call; each visible planet 1.
  The owner set the smooth sky as the default; bodies you fly to and click are 2D (trial): bodies_test.py (reuses
  fleet_test.py project()/shot()/sheet(); godot() kills Godot after a timeout: a SceneTree script error stops only its
  coroutine) renders star/gas/terran/moon at sizes 16-512 with PixelPlanets into OUT/bodies and runs bodies_shot.gd
  (fleet.gd: the shared fleet builder, also used by fleet_shot.gd); --texels 2 by default (the owner's pick of 4/2/1
  screen px per sprite px). sky_body.gd: a quad through the
  centre facing the camera POSITION sized R/sqrt(1-(R/d)^2) (exactly the sphere's outline anywhere on screen; a
  view-plane billboard stays round while the sphere stretches towards the screen edges, so clicks outside the disc
  hit), Area3D sphere 'Pick' (meta body; viewport physics_object_picking for mouse picks), per frame the largest sprite
  with >= px_per_texel screen px per sprite px, normal-mapped sprites lit by the DirectionalLight, stars an additive
  glow. Area3D children exist only after _ready: SceneTree scripts connect them after `await process_frame`.
  Nebula colours: space3d.py --colors space (default, the owner's pick) | raw (byte-identical to before) | muted | mono,
  applied to the raw draws (shapes stay; raw_color kept in params.json); planets follow: under a sky not made with
  --colors raw every body but the star is calmed (fleet_test.calm: the palette's top chroma, RGB max - min, down to
  .28, the others by the same factor; measured as HLS saturation, a near-white cloud (s .83) set the factor and
  greyed the terran planet: "a dead planet"; a raw sky keeps the old vivid planets); nebula_test.py: seeds x modes, panoramas.png (faces
  -> equirect) + fleet.png (fleet_shot.gd --look=x,y,z: one view toward the seed's most colourful patch).

## Conventions
- Units metres, forward +X; glTF/Godot: Blender +Y = -Z. Yaw 0 = forward, +90 = left. Ship node extras shipkit = 1
  (format: metres, nose +X) marks kit files for the Godot add-on; verify checks it. With the add-on (default) Godot
  gets forward -Z, right +X, sockets fire/blow along -basis.z.
- Sockets: socket_engine_N, socket_<weapon>_N (numbered per type) with extras weapon, mount, up, free_deg, arc;
  socket_light_N (forward = where the lamp shines) with extras light (nav/stern/beacon/strobe), color (sRGB), size_m,
  blink [period, on, phase] s on beacons (1.2/.12, top and bottom half a period apart) and strobes (1.5/.05, one white
  strobe in front of each nav lamp); phases from f'{seed}|lights'. fleet.json 'lights', sockets.light; verify checks them.
- Turrets: ship > turret_<weapon>_N (yaw about local +Z Blender / +Y glTF; extras socket, weapon, up) > ..._gun (pitch
  about local Y Blender / X glTF) > socket. Belly turrets are the same nodes turned 180 deg about forward. Hull AO is
  baked without heads; heads/guns get AO with the hull as occluder. Collision: hull + turrets at rest.
  Turret LODs: heads and guns have MSFT_lod + lod_error_m of their own (LOD nodes take that node's local transform).
  Levels are not decimated: weapons.build_turret rebuilds the turret at detail 1-3 (SIDES: fewer sides, barrels joined
  at d >= 2; d 0 = unbevelled, used by hi), copy_paint carries paint+AO over from LOD0, make_lods keeps a level only
  if it has fewer tris than the one before and >= LOD_MIN_TRIS (12), at most len(lods) levels (cannon heads: none).
  split_turrets merges the mirror step's coplanar halves (sub_mesh merge). fleet.json 'turrets' (node, gun, socket,
  tris = LOD0 head+gun, lod_tris/lod_error_m {head, gun}) and weapons[].turret; verify checks chain, levels, tris, errors.
- Firing itself belongs to the game, not the kit.
- No thin, triangular airplane wings or tail fins (owner: they don't fit spaceships). Side parts are thick arms
  (kind wing, arm_*: thick .75-.95, little sweep, chord nearly constant) whose tip gives the 'wingtip' anchor; the fin
  kind is used only for the low dorsal block keel_dorsal. The segments a role's slots land on (after anchors) must be
  straight blocks with flat sides/top, or the part there is silently skipped (and a skipped nacelle fails check).
- Mesh order: Blender's bmesh ops leave the element order to memory addresses (pointer-keyed hashes, reused slots),
  so it changed from run to run, and Decimate (hull LODs), the centre of mass, the convex hull and the GLB follow it.
  geometry.mesh.canonical_order (points by position, each face starting at its lowest point, faces and edges by their points)
  runs at the end of build, on the baked mesh (export) and in sub_mesh, each followed by orient_edges(me) (every edge
  from its lower point: a BMesh can't turn an edge, the bevel left the direction to memory order, and Decimate breaks
  ties by it, so some ships' far LODs flipped between runs). Never walk a Python set of BMesh elements where
  the order matters (its hash is the address): use mesh order, lists or dict.fromkeys. A face's stored normal varies
  in its last bits with its first loop (memory order again): sg.extrude_face zeroes components under 1e-6, so an
  axis-aligned face moves along its axis exactly (until 2026-12 hold tank caps and cargo racks moved off it by 1e-9
  differently per process, which reordered points: freighter_07 and transport_07 of an 8-per-role pack differed
  between two full builds, LOD1 by 2 tris). weapons.Kit._recess (muzzles, lenses) sets the cap's normal to its axis for
  the same reason (create_cone starts a cap at a corner picked by memory order: corsair cruiser_02's ultra gun differed
  in 1 of 4 builds), and res['nozzles'] is sorted by place (an engine block's cells come in memory order: freighter_01's
  ultra petals changed order in half the builds). The same for the centre of mass: Blender's origin_set moved a ship by
  +-1e-8 differently from build to build, which rounded points apart. And for the mirror: symmetrize cuts each edge
  crossing y = 0 from its first point and dissolve_degenerate keeps a short edge's second point, so centre points
  moved by their last bit (freighter_04 differed in each of 4 processes, built alone): cut_centre splits those edges
  first from their lower point, centre points snap to y = 0, and recanon (canonical_order + orient_edges through a
  Mesh) runs before dissolve_degenerate. Check: two full builds side by side, GLBs and specs byte-identical.
- A build without --seed or --only replaces the selected profile pack. It removes old kit-named files only
  (<role>_NN.glb/.spec.json, preview_<role>_NN_*.png). --only validates every entry before writing and merges into fleet.json.
  --seed reserves fresh profile folders. Studio settings keep the input seed and optional manual part.
- Paint: belts gunmetal like guns; a bridge grown down (face bottom) gets its 'bridge' accent at the far end; accent zones nose/tips/fins (keel_dorsal)/pods/bridge/nacelles (1-2 per ship, spec paint.accent overrides; a recipe's
  "accent_zones" limits the choice, passed on by roles like windows/lights/beacon); fleet.json 'paint'.
  verify checks COLOR_0 on every non-collision primitive. Materials carry no ship colour, so textures are the same for all.
- Textures: glb.images_out moves every image out of the GLB to <pack>/textures/<name without ship prefix>_<md5[:6]>.jpg
  (.png for decals: alpha; relative URI; same content = same file, every pack -> 7 files, 9 with corsair ships: their worn hull_base/hull_lights_base) and compacts the binary chunk. fleet.json lists them
  ('textures'); verify checks the files exist and match their hash; a full build removes kit-named textures no ship uses.
  build --embed-textures skips images_out (GLB as Blender wrote it, byte-identical to before): fleet.json 'textures' [],
  'textures_embedded' true, and verify expects the images inside. Per ship, so --only can mix both in one pack.
- Collision is the convex hull of the LOD0 points alone (no ship faces kept), so the exporter's mesh check stays quiet.
- Far mesh (export.make_far, profile far_px 48; 0 = none): <ship>_FAR = hull + turret heads/guns at rest merged in ship
  space (merged(): no canonical_order, a decimated level can hold two faces on the same points), 2 materials: hull
  (hull, hull_lights, hull_dark, canopy, trim; canopy corners x CANOPY_FAR) and exhaust_burn (exhaust_burn, glow_disc,
  lights). On a ship with windows (decided on LOD0 / base, not per level: a low flush bridge's thin window band vanished
  from coarse levels and verify failed on far materials) the first is the window material hull_lights: window faces keep their UVs (they glow as the
  ship's own), the rest read one flat plate between two window rows (FAR_UV from textures/hull.json, as bright as hull_base's mean; UVs x
  FAR_UV_SCALE, a few texels, so the finest mip is read and no window bleeds in). With the hull material the lit windows
  (WINDOWS 4 since step 5) went dark at the switch: median 5% of ship pixels, frigates up to 32%. Blender's materials.clear() zeroes face material indices: set them after. Switch distance far_m = longest side x
  PX_PER_RAD / far_px (1080 px, 75 deg vertical fov). Pieces: each one's coarsest level with error <= metres per pixel
  at (far_m - half the diagonal) (Godot measures LOD distance to the AABB's nearest support point). Its levels
  <ship>_FAR_LODn: the same pick at each coarser hull error (a Decimate of the merged mesh changed normals and the
  switch flickered: up to 23% of ship pixels; now <= 3.3%). Errors against the full ship (LOD0 + heads), strictly
  growing. Ship extras far_node, far_m; far node extras lod_error_m/MSFT_screencoverage; off-scene, its levels in its
  MSFT_lod. fleet.json 'far' {node, distance_m, px, tris, error_m, lod_tris, lod_error_m}; verify checks materials
  [hull_lights or hull (as the ship has windows or not), exhaust_burn], tris, levels, errors, off-scene, extras. A third
  material for window lights was tried with the old dim windows (strength 1): no closer, one more draw call. GLBs: game +7-50% (9 ships 6.3 -> 8.1 MB without textures), hi +6-7%.
  Freighter holds decimate badly (thin collars round a hollow ring: coarse levels bridge the gaps, LOD2-3 errors 1-2 m),
  so their far mesh is a finer level: 1.7-3.2k tris in game (other roles .4-3k, default pack 2026-12-18). Without spokes or with 6-sided collars
  the errors moved about, not down (Decimate is chaotic there); the smoothing and round UVs don't change them.
- LODs: profile `lods` = share of LOD0 triangles per level ([.5, .25, .12]; below ~10% wings collapse). LOD nodes
  <ship>_LODn are out of the scene, listed in MSFT_lod on the ship node, with the ship's transform. Ship node extras:
  lod_error_m (largest gap both ways from vertices, edge middles and face centres; strictly growing, as Godot needs
  distinct keys) and MSFT_screencoverage (1 px of error at 1080p; last value 0 = never culled). verify checks all this.
- game profile bevels only the 'hull' vertex group (hull edges), 1 straight segment (bevel_profile .25 = linear);
  hi bevels every edge sharper than ~30 degrees with 2 round segments (profile .5) and 2048 px textures. build()
  dissolves degenerate geometry after symmetrize (a centre-line fin left zero-area slivers the round bevel made NaN).

## Known / open
- 2026-12-21 phase 15-6: 45 tests passed. Use tests/check_profiles.py on folders containing game/hi pairs.
  Godot 4.7.2 headless checked 140 ships including two edits. The first-use walkthrough was automated.
- Opened in Godot 4.6.3 (game pack, default import settings): imports with no errors or warnings; materials, emission
  strength, normal maps, sockets (get_meta("extras")) and convex collision come through; Godot makes tangents.
  COLOR_0 -> FLAG_ALBEDO_FROM_VERTEX_COLOR, linear (no sRGB flag), as glTF means it. metallicRoughness texture read (G/B).
  Test renders here (llvmpipe, Compatibility) show shadow acne on big flat tops: a rig artefact (also with culling on).
  LODs: Godot doesn't read MSFT_lod; without the add-on it imports LOD0 alone (no warnings) and makes its own LODs,
  which barely reduce the 'hull' surface (77-85% of tris; fighter_01/frigate_01 none, battleship_02 67%). Cause
  (importer_mesh.cpp generate_lods, re-run on the imported surfaces): flat shading + box UVs split each point per face
  normal and UV seam; Godot merges copies only within lods/normal_merge_angle (20 deg) with equal UVs, so 49-55% of
  hull points stay corners (3+ copies); meshoptimizer cuts 16-33% and Godot drops any step keeping >= 75%.
  With the add-on (Godot 4.6.3, 1280x720, default 1 px threshold): fighter_01 draws 3252 tris up to ~70 px wide,
  806 at 35 px, 392 at 18 px; battleship_02 1804 of 3624 at 121 px. Every surface gets 3 levels, no import warnings,
  shadow mesh rebuilt with the same levels, see-through from flipped faces <= 0.2% of ship pixels. A surface takes a
  level whose index list is shorter than its own (Godot's rule: RenderingServer mesh_create_surface_data_from_arrays;
  levels are picked by distance alone); a level that lost the surface gets one degenerate triangle (draws nothing).
  Until 2026-12 the add-on also skipped a level not shorter than the level before and kept the level before where a
  surface was lost, so stale pieces (lenses, glow, now markings) stayed drawn over a coarser hull (64-ship pack: 63
  lost and 38 not-shrinking surface levels). GLBs
  (textures aside) ~2x the size without LODs.
  Add-on forward/collision (Godot 4.6.3, game pack): no import warnings with Root Type Node3D, RigidBody3D,
  CharacterBody3D or Area3D and with each shipkit/forward value; sockets point as expected; LODs per surface unchanged;
  turned ships rendered after a -90 deg turn back match the plain import (5-45 of 20-40k ship pixels differ, edges);
  a RigidBody3D ship dropped on a floor rests with its shape on it. Without the add-on nothing changes (+X, StaticBody3D).
  The Advanced Import Settings preview doesn't run pre_process, so it shows the ship facing +X.
  Turrets (Godot 4.6.3, game pack): no import warnings, also with Root Type RigidBody3D; turning a head +60 deg
  (rotate_object_local +Y) and its gun +20 deg (+X) turns the socket's -Z left and up (belly turrets: right and down).
  Moving a node in an import plugin: clear its owner first, or add_child warns "owner inconsistent".
  Textures: Godot loads a GLB image with a relative URI from the imported texture file at that path, so ships share
  it (9 ships: 5 texture objects); renders are pixel-identical to the embedded pack. A texture file is
  imported with project defaults (mipmaps off until the editor draws it in 3D; extracted glTF images get mipmaps on at
  once): plugin.gd, on resources_reimported (emitted after importing = false, so reimport_files is allowed there),
  turns mipmaps on for a shipkit GLB's textures still in that state and reimports them.
- New roles: carrier avoids the naval look (no offset island, no
  full-length flat deck): runway + hangar block on the front segment, side bays, low centred command block.
  Carrier turrets are 'set' count 1 (two-gun turrets fit one gun on the short segments; 'fewer weapons' was 14 of 15).
- Battleships: the owner found the step-2 battleships (towers, masts, stacked guns,
  long low hulls) naval and picked both space concepts: wedge (hull_wedge, hull_arrow) and spine (hull_hammer, hull_drive),
  low command blocks, ventral keel, belly main guns, belts mid-side. Battleship turrets are big, so short segments often
  fit one gun where the part asks two ('fewer weapons than asked' ~12 of 15 battleships; counted, not failed).
  Refinement (owner: "더 다듬기"): battleship style has no antenna (thin spikes read as masts) and no box grid on
  top/side (egg-crate rows); plates instead; nacelle_heavy (plated pods). Fighters/frigates byte-identical.
- Field test (step 4, Godot 4.6.3, game pack of 36 ships, 12 per role; llvmpipe: draw calls and tris only, frame
  rates need real hardware): import 9 s, no errors/warnings; draw calls = surfaces = materials + turret heads/guns:
  fighters 5-8, frigates 4-11, battleships 11-20, 343 with all 36 in view (even when a few px). Visible tris with
  LODs vs without: 21-24k vs 158k at 2500-540 m, 29k vs 94k at 236 m, 16k vs 21k at 103 m. LOD on/off pictures
  differ in <= 0.4% of ship pixels within 50 m, 3-4% for battleships at 70-100 m (texture shimmer, ~1 px edges): no
  visible popping. Compatibility and Forward+ (Vulkan lavapipe) give the same counts; shadows (100 m default) at
  103 m: 73 objects, 28k tris. Compatibility + shadows crashed before the shadow mesh fix (see godot/addons above).
  Physics (Root Type RigidBody3D, no gravity/damping): use Jolt. GodotPhysics3D (4.6.3's default; new projects don't
  switch) sometimes finds two big hulls overlapping but makes no contact points (face-face clipping), so they sink in
  for ticks: battleship_01 vs _02 head-on at 25 m/s each sank 5.5 m and slid past; random pairs at 20 m/s: 1-2 of
  120 sink > 1.5 m with kit hulls or with Godot's own mesh hulls alike (so not the kit's hull); Jolt 0 (max 0.7 m).
  Thin fighters (0.8-1.6 m) meeting flat pass through from ~75 m/s each; continuous_cd (Jolt) stops them to 150 m/s.
  Crowd of 36 ships, 15 s: 0.3 ms/frame Jolt, 0.6 ms GodotPhysics3D (this CPU), no NaN, no overlap left. Default mass
  is 1 kg: the game sets masses. Jolt warns once per run "job system exceeded the maximum number of jobs" in test
  scripts that spawn/free pairs and query collide_shape every tick; not in a plain crowd scene.
  Turret aiming example: 74 turrets of 36 ships, 4029 random targets on randomly placed ships: worst 0.0002 deg off;
  out-of-arc targets all rest; same with forward +Z/+X imports.
  Headless SceneTree scripts: root enters the tree after _initialize, so `await process_frame` first.
- Far mesh (Godot 4.6.3, 36 ships x 3 = 108, 1600x1000): draw calls far on/off at 700-1500 m (all far):
  Compatibility 216/1029 (shadows to 3000 m: 648/3087), Mobile 108/552 (shadow 108/552), Forward+ 72/343 (shadow
  170/798; Mobile/Forward+ instance identical meshes, 36 kinds); at 400 m 500, 318, 183. Tris unchanged (63k).
  At the switch (1920x1080) far vs near differ in 0-3.3% of ship pixels (> 24/255), turrets turned 90 deg: 5-11% for
  battleships (turrets freeze at rest). Import of 36: 9-10 s, 0 warnings; forward +Z/+X, Root Type RigidBody3D,
  far_distance 0 and 2 all import cleanly.
- Field test again (step 4 re-run after step 3: 48 ships, 8 per role, 28 regular / 20 outlaw, same scripts): import
  12 s, 0 warnings, 504 surfaces with shadow-mesh levels = mesh levels. Draw calls per ship: fighter 5-8, corvette
  5-10, frigate 5-11, transport 4-8, carrier 5-10, battleship 13-20; 96 with all 48 far, 179 at 540 m. Tris LOD
  on/off (far mesh on in both): 29k/44k at 1100-2500 m, 35k/83k at 540 m, 19k/55k at 236 m, 14k/24k at 103 m.
  LOD on/off pixels: <= 0.8% within 65 m, 1.2% at 72-81 m, 7-8% at 92-103 m, 9-14% at a few px (scattered 1 px
  edges, lights, thin detail; nothing blocky). 96 ships (48 x 2, shadows to 3000 m), far on (off) at 1500 m:
  Compatibility 576 incl. shadows (2448), Mobile 96 (400), Forward+ 104 (428), shadow 214 (908); at 700/400/150 m:
  768/1437/2556, 96/170/239, 98/164/221. Switch: median 0.7-0.8% of ship pixels, 3 of 96 views > 3.3% (max 6.5%,
  transport engine glow). Physics (Jolt): head-on pairs incl. carrier/transport/corvette at 25 m/s stop within
  0.8 m; random 120: 0 sink > 1.5 m (max 0.8 m), GodotPhysics3D 1 (1.8 m); crowd of 48: 0.5 ms Jolt, 1.6 ms
  GodotPhysics3D. Aiming: 76 turrets, 4202 aims, worst 0.0003 deg, 357 out-of-arc all rest.
  Found: outlaw grid blocks (generator grid_length .025-.15 build units, up to 2.7% of a fighter) doubled hull LOD
  errors and made far meshes as heavy as LOD0 (fighter far 1.6-3.7k tris); grid_length is now .02-.07 (fighter_02
  far 1644 -> 419, outlaw LOD1 error 0.8-3.3% -> 0.6-1.5% of length; regular ships byte-identical).
- Field test 3 (2026-12-18, all 8 roles: game pack of 64, 8 per role, both looks; same scripts as field test 2):
  import 0 warnings, 773 surfaces, shadow-mesh levels = mesh levels (no levels: 85 cannon heads, 60 far surfaces).
  Draw calls per ship: fighter 5-8, corvette 6-11, frigate 6-12, transport 5-9, carrier 6-11, cruiser 12-20,
  battleship 14-21, freighter 5-8; 128 with all 64 far (1280x720). Tris LOD on/off (far on in both): 47.6k/75.0k at
  1500-2500 m, 49.2k/107.1k at 606 m, 20.7k/55.6k at 236 m, 21.7k/33.5k at 147 m, 9.6k/12.6k at 92 m, 7.3k/7.8k at 57 m.
  LOD on/off pixels: <= 0.8% within 92 m, 6% at 147 m, 12-15% at a few px. 128 ships (64 x 2, shadows to 3000 m,
  1280x720), far on (off) at 1500 m: Compatibility 768 incl. shadows (3870), Mobile 128 (612), Forward+ 144 (707),
  shadow 282 (1425); at 700/400/150 m: 1092/2029/3797, 128/199/298, 140/213/330.
  Found and fixed: smooth_round shaded whole ships smooth (see export):
  pixels changed at the first LOD switch, median by role, 7-18% -> 5-9.5%; far mesh windows went dark (see Far mesh):
  switch median 5.1% -> 2.0%, max 32% -> 12.7% (33 of 128 views > 3.3%: scattered 1-2 px of ~250, lamp lens colours,
  canopy tint, an edge row; field test 2's pack gives 0.76% with the same scripts: the new small details); two full
  builds differed (see Mesh order), now byte-identical. Physics: Jolt head-on pairs at 25 m/s stop within 0.63 m,
  random 120: 0 sink > 1.5 m (max 0.69 m), GodotPhysics3D 0 (1.48 m); crowd of 64, 15 s: Jolt 0.48-0.55 ms/frame,
  GodotPhysics3D 3.0 ms, NaN 0, no overlap. Aiming: 121 turrets, 6783 aims, worst 0.0003 deg, 477 out-of-arc all at
  rest. glTF Validator: 0 errors on all 64.
- Field test 4 (2026-12-19, all 10 roles: game pack of 80, 8 per role, 46 regular / 34 outlaw; field test 3's scripts,
  the dolly's layout widened for 10 roles, 160 ships stack in 3 layers): build 354 s, rebuilt 10, fewer weapons 7;
  validator 0 errors; import 13 s, 0 warnings, 984 surfaces, shadow-mesh levels = mesh levels (no levels: 108 cannon
  heads, 70 far). Draw calls per ship: destroyer 12-19, miner 5-8 (others as field test 3); 160 with all 80 far, 223
  at 606 m. Tris LOD on/off: 56.4k/94.6k at 2000-2500 m, 55.2k/115.0k at 606 m, 24.4k/65.4k at 236 m, 22.8k/38.2k
  at 147 m, 9.6k/12.6k at 92 m, 7.3k/7.8k at 57 m. LOD on/off pixels: <= 1% within 64 m, 3% at 72-103 m (a ~100 px
  carrier behind: lamps, windows, small detail), 8% at 147 m. First LOD switch: median by role 4.9-10% (destroyer
  6.3, miner 8.1). 160 ships far on (off) at 1500 m: Compatibility 960 (4624), Mobile 160 (796), Forward+ 176 (992),
  shadow 392 (1824); at 700/400/150 m: 1362/2236/4595, 166/232/330, 217/306/563. Far switch: median 2.9%, max 9.7%
  (69 of 160 views > 3.3%): up from 2.0% because markings now stay in the LOD levels (mark_lods) and vanish at the
  far switch; the far pictures of the 128 old-role views match field test 3's in 124. Physics (Jolt): 18 head-on
  pairs (destroyer, miner pairs added) at 25 m/s within 0.75 m; random 120: 0 sink > 1.5 m (max 1.14 m),
  GodotPhysics3D 0 (0.79 m); crowd of 80 (crowd box 185 m), 15 s: Jolt 0.40-0.65 ms/frame, GodotPhysics3D 3.0 ms,
  NaN 0, no overlap. Aiming: 159 turrets, 8948 aims, worst 0.0004 deg, 592 out-of-arc all at rest. No bugs found.
- Markings (step 6, Godot 4.6.3 Compatibility, game pack of 24): import 0 warnings, 279 surfaces with matching
  shadow-mesh levels. The biggest marking of freighter_03 (offset 11 cm), battleship_01 (7.8 cm), frigate_01 (3.4 mm)
  and carrier_02 seen at 40-230 m with a narrow field of view (that distance's depth precision, the picture as big as
  up close): no z-fighting, not even at 3.4 mm, so llvmpipe has more depth precision than DECAL_DEPTH assumes; the
  24-bit model stays for real GLES3 devices (not tested). At 9 m and 75 deg off the normal an 11 cm offset doesn't
  show. Decal shadows in sunlight on the marked side: not checked. Default pack: every asked number (23) and emblem
  (19) built; LOD0 tris -3.5% game, -6.4% hi (marked faces get no detail); far meshes moved +-50-100% on 4 ships
  (Decimate is chaotic), total 29.3k -> 28.9k.
- Anti-aliasing and blended markings (2026-12-18, Godot 4.6.3): MSAA 3D works in all 3 renderers (a game's project
  setting, not the kit's; bench --msaa); Compatibility has no FXAA/TAA, and its alpha to coverage is a no-op
  (rasterizer_scene_gles3.cpp BLEND_MODE_ALPHA_TO_COVERAGE: "Do nothing for now"; 0 pixels changed); anisotropic
  filtering only sharpened sloped plating a little (left out). MASK decals stayed stair-stepped under MSAA and broke
  apart a few px small (CV-31 read "[ U ]:"), so lights is BLEND. 100-ship bench draws MASK -> BLEND (add-on): Compat
  far/mid/near/inside 302/589/885/494 -> 302/587/867/464 (no decal shadows), Mobile 202/358/492/196 -> 202/358/492/
  193, Forward+ 189/334/496/430 -> 189/343/501/410 (that surface no longer instanced; runs vary ~2%). Flares over
  lenses unchanged (lens close-ups: only emblem edges differ). MSAA 4x: Compatibility VRAM 70 -> 98 MB at 1280x720.
- No Draco compression: Godot 4 can't read it.
- glTF Validator (Khronos, 2.0.0-dev.3.10): 0 errors on all 48 GLBs of the default pack (24 ships x game/hi). Left on purpose: no tangents
  (MESH_PRIMITIVE_GENERATED_TANGENT_SPACE warnings; exporting them made files ~50% bigger and gave non-unit tangents on
  degenerate triangles; engines make tangents on import), empty socket nodes, unused UVs on untextured glow materials.
  Infos only: UNSUPPORTED_EXTENSION (MSFT_lod), UNUSED_OBJECT (the off-scene LOD nodes),
  URI_GLB (images in textures/ by URI).
