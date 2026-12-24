"""Read planet frames and ship headings, including ship_sprite.gd socket rotation."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import struct

from .spec import MAX_SHEET_PIXELS, MAX_TEXTURE, number

LAYERS = ('image', 'normal_map', 'glow_map')


def sheet_image(folder, name, width, height):
    """Check a PNG's path and grid before decoding only the selected layer or size."""
    if not isinstance(name, str) or Path(name).name != name or not name.endswith('.png'):
        raise ValueError('시트 이미지 이름을 확인하세요.')
    image = (folder / name).resolve()
    if image.parent != folder.resolve():
        raise ValueError('결과 폴더 안의 이미지만 사용할 수 있습니다.')
    with image.open('rb') as source:
        header = source.read(24)
    if (not header.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR') or len(header) != 24 or
            struct.unpack('>II', header[16:]) != (width, height)):
        raise ValueError(f'시트의 칸 배치와 이미지 크기가 다릅니다. {name}')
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
            raise ValueError('천체 시트 크기 정보가 없습니다.')
        frames, columns, fps = (data.get(k) for k in ('frames', 'columns', 'fps'))
        if (type(frames) is not int or not 1 <= frames <= 256 or type(columns) is not int
                or columns < 1 or not number(fps) or not 0 < fps <= 60):
            raise ValueError('시트의 프레임 수, 한 줄 칸 수와 FPS를 확인하세요.')
        rows = -(-frames // columns)
        sizes = {}
        folder = path.parent
        for item in data['sizes']:
            if not isinstance(item, dict):
                raise ValueError('천체 시트 정보가 올바르지 않습니다.')
            px, cell = item.get('pixels'), item.get('cell')
            if (type(px) is not int or not 16 <= px <= MAX_SHEET_PIXELS or px in sizes
                    or type(cell) is not int or cell < px or max(rows, columns) * cell > MAX_TEXTURE
                    or type(data.get('rows')) is not int or data['rows'] != rows):
                raise ValueError('천체 크기와 시트의 칸 배치가 맞지 않습니다.')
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
            raise ValueError('함선 시트 정보가 올바르지 않습니다.')
        if 'source_id' in data and (not isinstance(data['source_id'], str)
                                    or not re.fullmatch('[0-9a-f]{64}', data['source_id'])):
            raise ValueError('함선 시트의 원본 식별값을 확인하세요.')
        center = data.get('center_m')
        if 'center_m' in data and (not isinstance(center, list) or len(center) != 3
                                   or not all(map(number, center))):
            raise ValueError('함선 시트의 원본 중심 좌표를 확인하세요.')
        cell, directions, columns = (data.get(k) for k in ('cell', 'directions', 'columns'))
        if (not all(type(v) is int for v in (cell, directions, columns))
                or not 1 <= columns <= directions <= 64 or not 1 <= cell <= MAX_TEXTURE):
            raise ValueError('칸 크기, 방향 수와 한 줄 칸 수를 확인하세요.')
        rows = -(-directions // columns)
        if (type(data.get('rows', rows)) is not int or data.get('rows', rows) != rows
                or max(rows, columns) * cell > MAX_TEXTURE):
            raise ValueError('방향 수와 시트 크기가 맞지 않습니다.')
        mpp = data.get('metres_per_pixel')
        if not number(mpp) or not 0.01 <= mpp <= 10:
            raise ValueError('시트의 픽셀당 길이가 올바르지 않습니다.')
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
            raise ValueError('함선 시트의 소켓 좌표를 확인하세요.')
        projection = data.get('projection', 'top')
        frames = data.get('sockets_by_frame_px', [])
        if projection == 'oblique':
            if (not isinstance(frames, list) or len(frames) != directions or frames[0] != sockets
                    or not number(data.get('squash')) or not 0 < data['squash'] < 1
                    or any(not valid(f) or f.keys() != sockets.keys() for f in frames)):
                raise ValueError('사선 시트의 방향별 소켓과 투영 정보를 확인하세요.')
        elif (projection != 'top' or frames != [] or not number(data.get('squash', 1))
              or data.get('squash', 1) != 1):
            raise ValueError('함선 시트의 투영 방식을 확인하세요.')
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
