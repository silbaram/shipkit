"""Ship kit command line. Use bpy (Blender as a module) for 3D generation.
    python shipkit.py doctor                     # check Studio and optional tools
    python shipkit.py build                      # game + hi packs, 3 ships per role, into out/
    python shipkit.py build --profile game --per-role 5 --roles fighter,frigate
    python shipkit.py pixel --help                 # 2D planet editor, bundles, systems and ship sprites
    python shipkit.py studio                          # Korean desktop UI for one ship
    python shipkit.py build --roles fighter --seed 1    # fighter_02 in a fresh studio folder
    python shipkit.py build --embed-textures      # textures inside each GLB instead of a shared textures/ folder
    python shipkit.py build --look corsair --out out_cor   # every ship of one faction (vanguard, corsair, sovereign)
    python shipkit.py check                      # role recipes hold for 15 seeds per role
    python shipkit.py verify out/game            # GLBs read back: meshes, LOD levels, sockets, UVs
    python shipkit.py quality out/game --rebuild frigate_01  # geometry, similarity, single vs batch
    python shipkit.py bench                      # Godot benchmark project in bench/ (scene, add-on, ships, space backdrop)
    python shipkit.py bench --pack out/game --renderer gl_compatibility   # ships from a built pack, Compatibility renderer
    python shipkit.py proto                      # Godot fleet battle prototype in proto/ (6 per role: two of each faction)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'shipkit'))

from commands.cli import main
# Keep the existing backdrop helpers available to callers of shipkit.py.
from godot_pack.assets import backdrop_files, bench_backdrop

if __name__ == '__main__':
    sys.exit(main())
