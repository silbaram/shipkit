# backdrop의 외부 코드와 라이선스

**한국어** · [English](LICENSES.md)

## wwwtyro/space-3d (Unlicense)
https://github.com/wwwtyro/space-3d — Rye Terrell이 만든 생성기의 로직과 셰이더를 이 프로젝트에 이식했습니다.
원작자는 Unlicense(https://unlicense.org)에 따라 코드를 퍼블릭 도메인으로 공개했습니다.

## space3d.gdshader에 사용한 webgl-noise의 4차원 고전 펄린 노이즈(MIT)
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
[pixelplanets/](../pixelplanets/README.md)에 렌더러가 포함되어 있습니다. [MIT 고지문](../pixelplanets/LICENSE)을 확인하세요.
examples/pixel_planets/shipkit-1/*.png는 silbaram/pixelplanets의 2f79024 버전으로 렌더링했습니다.
MIT 라이선스가 적용됩니다. 저작권은 Copyright (c) 2020 Deep-Fold이며 전문은 위 MIT 원문과 같습니다.

## 벤치마크 배경(godot/benchmark/backdrop/)
sky/는 위의 space-3d를 이식한 backdrop/space3d.py로 만들었습니다. 씨앗은 shipkit-1이며 --hide-sun과 --colors space를 사용했습니다.
생성기에는 Unlicense, 노이즈에는 위 webgl-noise의 MIT 라이선스가 적용됩니다. bodies/는 silbaram/pixelplanets의
2f79024 버전으로 렌더링한 PixelPlanets 스프라이트입니다. MIT 라이선스(Copyright (c) 2020 Deep-Fold, 위 원문 참조)가 적용됩니다.
색감은 backdrop/fleet_test.calm으로 조정했습니다.
