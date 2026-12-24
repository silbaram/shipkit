"""Copy a prebuilt pack into a fresh project staging area."""
from pathlib import Path
import shutil


def copy_pack(pack, dest, glbs):
    dest.mkdir(parents=True)
    for name in glbs:
        shutil.copyfile(pack / name, dest / name)
    textures = pack / 'textures'
    if textures.is_dir():
        (dest / 'textures').mkdir()
        for file in textures.iterdir():
            if file.is_file() and not file.name.startswith('.') and file.suffix not in ('.import', '.uid'):
                shutil.copyfile(file, dest / 'textures' / file.name)
    if (pack / 'fleet.json').is_file():
        shutil.copyfile(pack / 'fleet.json', dest / 'fleet.json')


def ship_files(pack):
    source = Path(pack).resolve()
    files = sorted(f.name for f in source.glob('*.glb') if f.is_file())
    if not files:
        raise ValueError(f'no .glb files in {pack} (a game pack folder, e.g. out/game)')
    return files
