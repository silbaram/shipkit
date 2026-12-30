"""Read planet frames and ship headings, including ship_sprite.gd socket rotation."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import struct

from .spec import MAX_SHEET_PIXELS, MAX_TEXTURE, number
from ship_projections import PROJECTIONS

from studio_i18n import Labels, tr

LAYERS = Labels(('image', 'normal_map', 'glow_map'))


def sheet_image(folder, name, width, height):
    """Check a PNG's path and grid before decoding only the selected layer or size."""
    if not isinstance(name, str) or Path(name).name != name or not name.endswith('.png'):
        raise ValueError(tr('Check the sheet image name.'))
    image = (folder / name).resolve()
    if image.parent != folder.resolve():
        raise ValueError(tr('Use images inside the result folder.'))
    with image.open('rb') as source:
        header = source.read(24)
    if (not header.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR') or len(header) != 24 or
            struct.unpack('>II', header[16:]) != (width, height)):
        raise ValueError(tr('The image size and sheet layout do not match. {0}', name))
    return image


@dataclass(frozen=True)
class PlanetSheet:
    frames: int
    columns: int
    fps: float
    sizes: dict[int, tuple[Path, int]]

    @classmethod
    def read(cls, path):
        path = Path(path)
        data = json.loads(path.read_text('utf-8'))
        if not isinstance(data, dict) or not isinstance(data.get('sizes'), list) or not data['sizes']:
            raise ValueError(tr('The planet sheet has no size information.'))
        frames, columns, fps = (data.get(k) for k in ('frames', 'columns', 'fps'))
        if (type(frames) is not int or not 1 <= frames <= 256 or type(columns) is not int
                or columns < 1 or not number(fps) or not 0 < fps <= 60):
            raise ValueError(tr('Check the frame count, columns and FPS.'))
        rows = -(-frames // columns)
        sizes = {}
        folder = path.parent
        for item in data['sizes']:
            if not isinstance(item, dict):
                raise ValueError(tr('Invalid planet sheet data.'))
            px, cell = item.get('pixels'), item.get('cell')
            if (type(px) is not int or not 16 <= px <= MAX_SHEET_PIXELS or px in sizes
                    or type(cell) is not int or cell < px or max(rows, columns) * cell > MAX_TEXTURE
                    or type(data.get('rows')) is not int or data['rows'] != rows):
                raise ValueError(tr('The planet size and sheet layout do not match.'))
            sizes[px] = sheet_image(folder, item.get('image'), cell * columns, cell * rows), cell
        return cls(frames, columns, fps, sizes)


@dataclass(frozen=True)
class SpriteSheet:
    cell: int
    directions: int
    columns: int
    layers: dict[str, Path]
    sockets: dict[str, tuple[float, float]]
    mpp: float
    projection: str = 'top'
    frames: tuple = ()

    @classmethod
    def read(cls, path):
        return cls.read_with_metadata(path)[0]

    @classmethod
    def read_with_metadata(cls, path):
        """Use a single JSON snapshot for grid checks and GLB comparisons."""
        path = Path(path)
        data = json.loads(path.read_text('utf-8'))
        if not isinstance(data, dict):
            raise ValueError(tr('Invalid ship sheet data.'))
        if 'source_id' in data and (not isinstance(data['source_id'], str)
                                    or not re.fullmatch('[0-9a-f]{64}', data['source_id'])):
            raise ValueError(tr('Check the source ID of the ship sheet.'))
        center = data.get('center_m')
        if 'center_m' in data and (not isinstance(center, list) or len(center) != 3
                                   or not all(map(number, center))):
            raise ValueError(tr('Check the center coordinates of the source ship.'))
        cell, directions, columns = (data.get(k) for k in ('cell', 'directions', 'columns'))
        if (not all(type(v) is int for v in (cell, directions, columns))
                or not 1 <= columns <= directions <= 64 or not 1 <= cell <= MAX_TEXTURE):
            raise ValueError(tr('Check cell size, directions and columns.'))
        rows = -(-directions // columns)
        if (type(data.get('rows', rows)) is not int or data.get('rows', rows) != rows
                or max(rows, columns) * cell > MAX_TEXTURE):
            raise ValueError(tr('The direction count and sheet size do not match.'))
        mpp = data.get('metres_per_pixel')
        if not number(mpp) or not 0.01 <= mpp <= 10:
            raise ValueError(tr('Invalid meters per pixel.'))
        folder = path.parent
        layers = {}
        for key in LAYERS:
            layers[key] = sheet_image(folder, data.get(key), cell * columns, cell * rows)
        sockets = data.get('sockets_px', {})
        def valid(frame):
            return isinstance(frame, dict) and all(
                isinstance(p, list) and len(p) == 2 and all(number(v) and abs(v) < MAX_TEXTURE for v in p)
                for p in frame.values())

        if not valid(sockets):
            raise ValueError(tr('Check socket coordinates on the ship sheet.'))
        projection = data.get('projection', 'top')
        frames = data.get('sockets_by_frame_px', [])
        if not isinstance(projection, str) or projection not in PROJECTIONS:
            raise ValueError(tr('Check the projection of the ship sheet.'))
        preset = PROJECTIONS[projection]
        if preset.azimuth:
            expected = dict(squash=preset.squash, **preset.camera)
            if center is None or any(not number(data.get(k)) or not math.isclose(data[k], value, abs_tol=1e-8)
                                     for k, value in expected.items()):
                raise ValueError(tr('Check the camera angles and center of the isometric sheet.'))
        elif ('azimuth_deg' in data or 'elevation_deg' in data
              or not number(data.get('squash', 1)) or not math.isclose(data.get('squash', 1), preset.squash)):
            raise ValueError(tr('Check the projection of the ship sheet.'))
        if projection != 'top':
            if (not isinstance(frames, list) or len(frames) != directions or frames[0] != sockets
                    or any(not valid(f) or f.keys() != sockets.keys() for f in frames)):
                raise ValueError(tr('Check the projection and per-direction sockets on the ship sheet.'))
        elif frames != []:
            raise ValueError(tr('Check the projection of the ship sheet.'))
        sheet = cls(cell, directions, columns, layers, {k: tuple(v) for k, v in sockets.items()},
                    mpp, projection, tuple(frames))
        return sheet, data

    def origin(self, index):
        index %= self.directions
        return (index % self.columns) * self.cell, (index // self.columns) * self.cell

    def turned_sockets(self, index):
        if self.frames:
            return {k: tuple(v) for k, v in self.frames[index % self.directions].items()}
        angle = math.tau * (index % self.directions) / self.directions
        c, s = math.cos(angle), math.sin(angle)
        return {name: (x * c - y * s, x * s + y * c) for name, (x, y) in self.sockets.items()}
