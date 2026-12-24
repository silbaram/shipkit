# Third-party code in backdrop/

[한국어](LICENSES.ko.md) · **English**

## wwwtyro/space-3d (Unlicense)
https://github.com/wwwtyro/space-3d — Rye Terrell. The generator logic and shaders here are a port of it.
Released into the public domain under the Unlicense (https://unlicense.org).

## webgl-noise classic 4D Perlin noise (MIT), in space3d.gdshader
https://github.com/ashima/webgl-noise

Copyright (c) 2011 Stefan Gustavson. All rights reserved.
Copyright (C) 2011 Ashima Arts. All rights reserved.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

## PixelPlanets (MIT, Deep-Fold)
The renderer is included in [pixelplanets/](../pixelplanets/README.en.md). See its [MIT notice](../pixelplanets/LICENSE).
examples/pixel_planets/shipkit-1/*.png were rendered with silbaram/pixelplanets 2f79024 (MIT License,
Copyright (c) 2020 Deep-Fold; the full text is the MIT text above).

## Benchmark backdrop (godot/benchmark/backdrop/)
sky/ was made with backdrop/space3d.py (seed shipkit-1, --hide-sun, --colors space), the space-3d port above
(Unlicense; its noise is the MIT webgl-noise above). bodies/ are PixelPlanets sprites rendered with silbaram/pixelplanets
2f79024 (MIT License, Copyright (c) 2020 Deep-Fold; the full text is the MIT text above), colours calmed by
backdrop/fleet_test.calm.
