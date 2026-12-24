"""Orthographic preview scale shared by the Blender worker and the Tk viewer."""
import math
import struct

HULL_FACTOR = 1.15  # Also the framing used by older PNGs that have no note.
NOTE = 'shipkit_frame_m='


def read_frame_m(path):
    """Read Blender's PNG Note without loading pixel data or requiring an image library."""
    prefix = b'Note\0' + NOTE.encode('ascii')
    with path.open('rb') as src:
        if src.read(8) != b'\x89PNG\r\n\x1a\n':
            return None
        while len(header := src.read(8)) == 8:
            length, kind = struct.unpack('>I4s', header)
            if kind in (b'IDAT', b'IEND'):
                break
            if kind == b'tEXt' and length < 128:
                data = src.read(length)
                if data.startswith(prefix) and len(data) == length:
                    try:
                        width = float(data[len(prefix):])
                    except ValueError:
                        return None
                    return width if math.isfinite(width) and width > 0 else None
            else:
                src.seek(length, 1)
            src.seek(4, 1)  # CRC
    return None
