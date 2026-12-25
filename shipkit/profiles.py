"""Output profiles, in one place. A profile only changes how a ship is finished, never which ship is built."""
PROFILES = {
    # game: bevel only the main hull (vertex group 'hull'), so wings and greebles stay cheap
    'game': {'bevel_segments': 1, 'bevel_limit': 'VGROUP', 'image_format': 'JPEG', 'texture_px': 1024, 'lods': [.5, .25, .12], 'far_px': 48},
    # hi: bevel every edge sharper than ~30 degrees, for close-up renders
    'hi':   {'bevel_segments': 2, 'bevel_profile': .5, 'bevel_limit': 'ANGLE', 'image_format': 'JPEG', 'texture_px': 2048, 'lods': [.5, .25, .12], 'far_px': 48},
    # ultra (trial): the hi ship with two richer levels on top for looking at it up close: machinery, vents and hatches as
    # real geometry, armoured turrets, round engines, a cockpit, 4096 px textures; carriers, freighters and battleships
    # also wear armour plates all over (closeup.armoured, geometry/ultra.py)
    'ultra': {'bevel_segments': 2, 'bevel_profile': .5, 'bevel_limit': 'ANGLE', 'detail': 'ultra', 'image_format': 'JPEG', 'jpeg_quality': 92, 'texture_px': 4096, 'lods': [.5, .25, .12], 'far_px': 48},
}
FACTIONS = {'regular': 'vanguard', 'outlaw': 'corsair', 'sovereign': 'sovereign'}   # spec 'look' -> design_system faction
LOOK_OF = {**{k: k for k in FACTIONS}, **{v: k for k, v in FACTIONS.items()}}        # either name -> the look (CLI --look)
ROLES = ['fighter', 'corvette', 'frigate', 'destroyer', 'cruiser', 'transport', 'miner', 'carrier', 'battleship', 'freighter']   # what build and check use by default
# lods: share of LOD0 triangles kept by each LOD mesh (<ship>_LOD1, _LOD2, ...). They go into the GLB as MSFT_lod levels
# of the ship node, out of the scene, so a reader without MSFT_lod shows the ship alone. Below ~10% thin parts such as
# wings collapse. [] = no LOD meshes (then Godot makes its own on import, which barely reduce the boxy hull).
# far_px: the far mesh (<ship>_FAR: the whole ship, turrets at rest, in one mesh with two materials) takes over when the
# ship's longest side is this many pixels on a 1080 px tall screen with a 75 degree vertical field of view (Godot's
# default camera); the distance goes into the ship node's extras (far_m). 0 = no far mesh.
