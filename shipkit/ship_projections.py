"""Orthographic ship cameras shared by the CLI, Studio and sheet readers."""
from dataclasses import dataclass
import math

from studio_i18n import tr


@dataclass(frozen=True)
class Projection:
    name: str
    squash: float  # sine of elevation above the XZ plane
    azimuth: int = 0  # camera position from +Z towards +X, in degrees
    directions: int = 32

    @property
    def label(self):
        return tr(self.name)

    @property
    def script(self):
        return 'ship_iso.gd' if self.azimuth else 'ship_sprite.gd'

    @property
    def camera(self):
        """Only the two grid presets add fields to the original sheet format."""
        if not self.azimuth:
            return {}
        return dict(elevation_deg=round(math.degrees(math.asin(self.squash)), 9),
                    azimuth_deg=self.azimuth)

    def screen_angle(self, heading):
        """World yaw in radians to the direction of the projected bow."""
        a = heading + math.radians(self.azimuth)
        return math.atan2(math.sin(a) * self.squash, math.cos(a))


PROJECTIONS = {
    'top': Projection('Top', 1, directions=16),
    'oblique': Projection('Oblique', .68),
    'isometric': Projection('Isometric', 1 / math.sqrt(3), 45),
    'dimetric': Projection('2:1 Pixel Isometric', .5, 45),
}
