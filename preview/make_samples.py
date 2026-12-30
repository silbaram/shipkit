"""Bake the browser samples from a Shipkit game fleet. Run from a source checkout."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'shipkit'), str(ROOT / 'tests')]
import credits
from check_pixel_pack import verify
from commands.cli import main as shipkit
from pixels.sprite_sheet import SpriteSheet
from pixels.stack_source import check_source, read_model
from ship_projections import PROJECTIONS

# Choose a readable pixel scale per hull. Keep that scale across all four views.
SAMPLES = {
    'battleship_03.glb': .38, 'fighter_02.glb': .065, 'carrier_01.glb': .22,
    'freighter_03.glb': .34, 'corvette_02.glb': .066, 'battleship_01.glb': .42,
    'frigate_03.glb': .08, 'transport_02.glb': .17, 'miner_01.glb': .14,
    'battleship_02.glb': .43, 'destroyer_01.glb': .125, 'cruiser_03.glb': .18,
}


def encode(data):
    return b64encode(data).decode('ascii')


def sample(model, row, mpp, textures):
    data, _, images = read_model(model)
    if credits.document_origin(data) != 'shipkit':
        raise ValueError(f'Expected a Shipkit-generated GLB: {model}')
    for i, image in images.items():
        item = data['images'][i]
        uri = item['uri']
        value = 'data:' + item['mimeType'] + ';base64,' + encode(image)
        if textures.setdefault(uri, value) != value:
            raise ValueError(f'Conflicting texture: {uri}')
    views = {}
    with TemporaryDirectory() as tmp:
        for view in PROJECTIONS:
            folder = Path(tmp) / view
            code = shipkit(['pixel', 'ships', str(model), '--projection', view, '--out', str(folder),
                            '--mpp', str(mpp), '--supersample', '4', '--colors', '32'])
            if code:
                raise SystemExit(code)
            sheet, meta = SpriteSheet.read_with_metadata(folder / model.with_suffix('.json').name)
            if sheet.projection != view or sheet.directions != PROJECTIONS[view].directions:
                raise ValueError(f'Unexpected projection for {model}: {view}')
            check_source(model, meta)
            verify(model.parent, folder, row)
            views[view] = dict(cell=sheet.cell, columns=sheet.columns, count=sheet.directions,
                               png='data:image/png;base64,' + encode(sheet.layers['image'].read_bytes()))
    # fleet.json lists the moving turret heads and barrels separately from the hull.
    triangles = row['tris']['LOD0'] + sum(t['tris'] for t in row['turrets'])
    return dict(role=row['role'], faction=row['faction'], length=row['length_m'], seed=row['seed'],
                engines=row['sockets']['engine'], number=row['markings']['number'],
                triangles=triangles, mpp=mpp, glb=encode(model.read_bytes()), views=views)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fleet', type=Path, help='game folder containing fleet.json and textures/')
    args = parser.parse_args()
    pack = args.fleet.resolve()
    rows = {r['file']: r for r in json.loads((pack / 'fleet.json').read_text('utf8'))}
    if missing := SAMPLES.keys() - rows.keys():
        parser.error('Missing GLBs in fleet.json: ' + ', '.join(sorted(missing)))
    textures = {}
    ships = [sample(pack / name, rows[name], mpp, textures) for name, mpp in SAMPLES.items()]
    notices = credits.text(credits.parts('ships', ['shipkit']) | credits.parts('project'))
    target = ROOT / 'out/browser-samples.json'
    target.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / target.name
        stage.write_text(json.dumps(dict(ships=ships, textures=textures, credits=notices),
                                    separators=(',', ':')), encoding='utf8')
        stage.replace(target)
    print(target)


if __name__ == '__main__':
    main()
