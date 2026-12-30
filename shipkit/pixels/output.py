"""Publish one completed export, keeping the last successful files on failure."""
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from file_publish import destination, publish_files

from studio_i18n import tr


def check_scene(folder, name, script):
    """Keep a live planet, a baked sprite and a ship from replacing one another."""
    scene = destination(folder, Path(name + '.tscn'))
    if scene.exists() and f'path="{script}"' not in scene.read_text('utf-8-sig'):
        raise ValueError(f'choose a different name or folder for this scene: {scene}')


def _image_owners(image):
    """An earth_48_normal.png may belong to earth, earth_48 or earth_48_normal."""
    stem = image.stem
    yield image.with_suffix('.json')
    if stem.lower().endswith(('_normal', '_glow')):
        stem = stem.rsplit('_', 1)[0]
        yield image.with_name(stem + '.json')
    base, _, size = stem.rpartition('_')
    if base and size.isdecimal():
        yield image.with_name(base + '.json')


def _check_shared_image(folder, image, changing):
    for relative in _image_owners(image):
        if relative in changing:
            continue
        path = destination(folder, relative)
        if not path.is_file():
            continue
        try:
            meta = json.loads(path.read_text('utf-8-sig'))
        except ValueError:
            continue
        if not isinstance(meta, dict):
            continue
        sizes = meta.get('sizes')
        layers = sizes if isinstance(sizes, list) else [meta]
        for layer in layers:
            if not isinstance(layer, dict):
                continue
            for key in ('image', 'normal_map', 'glow_map'):
                name = layer.get(key)
                if isinstance(name, str) and Path(name) == Path(image.name):
                    raise ValueError(tr('{0} uses this image. Choose another name. {1}', relative, image))


def _same_text(target, source):
    """Allow BOM and newline differences. Treat undecodable user files as conflicts."""
    if not source.is_file():
        return False
    content = source.read_text('utf-8-sig')
    try:
        with target.open(encoding='utf-8-sig') as stream:
            return stream.read(len(content) + 1) == content
    except UnicodeDecodeError:
        return False


def _existing_runtime(target, source):
    if not target.exists():
        return False
    if not _same_text(target, source):
        raise FileExistsError(tr('Choose another folder to keep the existing script or shader. {0}', target))
    return True


@contextmanager
def staged_output(folder, *, remove=(), protect=(), shared=(), expected=None, on_commit=None):
    """Only replace named files, never swap or clear a user's whole directory."""
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder, prefix='.pixel-') as tmp:
        stage = Path(tmp)
        # Check shared runtime files before rendering. Never replace a user's copy.
        create_only = set()
        for source in shared:
            rel = Path(source.name)
            _existing_runtime(destination(folder, rel), source)
            shutil.copyfile(source, stage / rel)
            create_only.add(rel)
        yield stage
        new = {p.relative_to(stage) for p in stage.rglob('*') if p.is_file()}
        changing = new | set(remove)
        files = sorted(changing)
        protected = {Path(p).resolve() for p in protect}
        updates = {}
        for rel in files:
            target = destination(folder, rel)
            if target in protected:
                raise ValueError(f'output would overwrite the input: {rel}')
            if rel in create_only and _existing_runtime(target, stage / rel):
                continue
            # Studio verifies owned notices via expected. Other exports may only add notices.
            if expected is None and (rel.name.endswith('CREDITS.txt') or
                                     rel.name in ('PixelPlanets-LICENSE.txt', 'ply2d-LICENSE.txt')):
                if target.exists():
                    if _same_text(target, stage / rel):
                        continue
                    raise FileExistsError(tr('Choose another folder to keep the existing notices. {0}', target))
                create_only.add(rel)
            if rel.suffix.lower() == '.png' and target.is_file():
                _check_shared_image(folder, rel, changing)
            updates[rel] = rel in new
        publish_files(folder, stage, updates, expected=expected, on_commit=on_commit, create_only=create_only)
