---
name: planet-from-text
description: 행성·별·은하에 대한 설명을 Shipkit의 PixelPlanets 사양 JSON으로 옮겨 검사하고 시트나 Godot 장면으로 만듭니다.
---

**한국어** · [English](SKILL.en.md)

[글을 천체 사양으로 옮기는 절차](../../../pixelplanets/text-to-spec.md)를 따릅니다. 저장소 루트에서 `python shipkit.py pixel catalog`로 종류와 레이어를 확인합니다. 사양은 `out/pixel/` 아래 별도 JSON으로 저장하고 `python shipkit.py pixel validate`로 검사한 다음 요청한 형식으로 내보냅니다. 원본의 작성 예시는 [입력과 사양 모음](../../../pixelplanets/examples/text-to-spec/prompts.json)에 있습니다.
