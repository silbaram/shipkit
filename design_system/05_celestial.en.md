# Space backdrops and celestial bodies

[한국어](05_celestial.md) · **English**

The default backdrop, `shipkit-1`, combines warm dust with a blue nebula. Preserve the smooth sky gradients and pixel edges of celestial bodies. Keep saturated colors and bright whites to small areas so ships and targeting markers remain easy to spot.

| Destination | The form to read from the flight distance | Structures in Access |
|---|---|---|
| By Background | Mostly small, dark dots, rare warm stars and cold stars | Light spread only on bright stars. The color does not change with the camera. |
| Star | Center and edge to distinguish the color temperature, attenuating beam | A cluster of sunspots with a dark center and a pale edge, with both ends connected to the surface. |
| Gas Planet | Cream and tan band, large storm, slant ring according to seed | The eyes of a rotating storm, the lightning around it, and the outer asteroid belt, divided into three orbits, with cracks and shadows when there is a ring. |
| Geotype | Dark seas, turquoise coast, green land and broken white clouds | Spiral Typhoons and Shadows and Sea Reflections, Night Coast Lights and Polar Aurora |
| Glacier | Bright Blue White Ice Sheet and Blue Low Ground | Snowy highs and thin cracks, night polar aurora |
| Desert | Yellow sand dunes and red basins | Stairs, sand holes, and dust wires across the canyon |
| Marine | Deep blue seas, small islands and clouds | The eyes of the typhoon, the long-winded cloud band, the fords and the foam, and the reflected light that moves according to the time. |
| Lava | Orange crack on dark bedrock | Lava flows and basins that change brightness even in the shade |
| Rock Moon | Blue Rock, Dark Basin | Smaller lights are visible and the sun is shining. |
| The Ice Moon | Blue-white ice and blue bone | Frost reflects light and cracks between craters |
| volcanic moon | Brown volcanic rock and glowing orange cracks | The boundary between the crater and the lava is clear, and the gap in the dark shines. |

## Shared rules

- [Star System Seed](../plans/archive/17_seeded_systems.en.md) determines the type and arrangement of the celestial body. The star distinguishes between the red of 3,200 K, the yellow of 5,700 K, and the blue-white of 9,800 K, and reflects its light along with the hull and the planet.
- In [18's departure map](../plans/archive/18_planet_terrain.en.md), the apparent size and height of the planet to the left and right are different, leaving spaceships and wings empty. At the starting point, hold the orbital motion starting angle so that the moon is not hidden behind the parent planet. It looks exactly the same as the orbital motion.
- The glacial cracks, desert canyons, archipelago of the ocean and the emission department of lava must follow the type of terrain. The moons of the same star system do not repeat the placement of craters.
- The surface is reproduced under the same seed and generating conditions. Separates the celestial body-specific random number flow. Time and distance do not redraw the shape or arrangement of the surface.
- The planet’s rotation axis is fixed to the world, and the clouds move a little faster than the surface. The bright side is always towards the stars. There is no moonlight.
- The planet slowly orbital motions around the star in the existing starting scheme. The moon's orbit moves along the direction of the parent planet and the star, while the asteroid belt and ring maintain the parent planet's equatorial plane. When inspecting the starting map and the margins of 8 km around the fleet, it includes the full orbit of the moon and the asteroid belt range.
- During the test flight, planetary observation marks distinguish between the current surface distance and the orbital period. When the orbital motion is turned off, rotation, clouds and moons move. When the celestial body is stopped, only the observation point is changed.
- [Close-up](../plans/archive/18_planet_terrain.en.md#18-8--observation-mode-usability) hides the spacecraft and reticle. Place the selected celestial body in the center of the space except the list, and widen the field of view if there is an asteroid belt. The formulas and shadows that other celestial bodies create are maintained based on the same perspective. If you hide the operation instructions, re-focus the entire screen.
- The star system map projectes an orbital motion orbit of the actual game around the star. The same series of colors are used for lists, name tags, and orbital lines. The moon displays the type and number below the parent planet. Observation time and speed do not affect the flight and hide the lightning during the speed increase.
- At basic speed, the planet rotates once every 8 minutes and the moon every 20 minutes. If you change the time point during a stop, the topography and shadow must be attached to the celestial body. The sunspots and the tip of the red fever rotate with the photosphere. The long lines of light of the corona near the eruption, and the bright areas do not rotate along the screen when the point of view is rotated. Reduce the distance to the front.
- At night, the lights are only on land near the coast, covering it with ice and thick clouds. When the moon passes in front of the star, the surface darkens, and the moon in the shadow of the planet becomes red. Even if the color changes, the landscape must be read.
- [Planetary weather](../backdrop/weather.gdshaderinc) corresponds to surface seed and celestial body vision. The eyes of the storm are small, and the outer belt is drawn with a broken cloud. When it reaches high terrain, it weakens and the shadow fades along with it. The sandstorm distinguishes between the winding front boundary and the long scattering back to the wind.
- The lightning reveals only a small area of the storm. In the default settings, planets with a screen diameter of 96 pixels or less omit lightning. The night aurora is only in the high latitudes and overlaps purple light over a thin green band. Avoid ice cracks and coastal lights.
- The ring is fixed on the equator. The back ring appears to cover the planet, and the front appears to overlap over the planet. The farther away the asteroid belt, the smaller the stone is. The selection area corresponds to the planetary body.
- Asteroid patterns follow each surface. When separated, it weakens from the small pattern of the mineral and does not redraw the seed according to rotation and distance changes.
- Asteroids are distinguished by gray-brown rocks, warm metal lode, and blue ice cracks. There are more ice cubes around the glacier. The edge of the crater receives light, and the floor is painted dark.
- The inner orbit slowly precedes the outer. The stone is in the middle of the earth. The dust remains darker than the main ring and is omitted at a distance. Stones and dust hide behind the planets, passing through the shadow on the other side of the star, darkening together.
- In close flight, the bright edges of the Earth-like planets are blue, and the day and night boundaries are weakly orange. The outside of the atmosphere should disappear transparently. When the horizon crosses the screen, you should not see a square boundary.
- As the shadow of the planet passes, the direct sunlight of the hull slowly decreases. In the shade, the outline and navigation of the hull should be distinguished. When approaching or departing the celestial body, the surface pattern should not change suddenly.
- The standard is pixel art with a screen greater than about 2 pixels. If you move away, reduce the fine print first, and when you get closer, reveal the detail structure at the same location. The atmosphere and light reserve only outside the selectable sphere.
- The determination is made at the start of the test flight, towards the star, and from the center of each celestial body to the 2.8 spacecraft of the radius. See the [Default Background](../plans/archive/16_celestial_detail.en.md) and [Siding background](../plans/archive/18_planet_terrain.en.md) measurement conditions.
