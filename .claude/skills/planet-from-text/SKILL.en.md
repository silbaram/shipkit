# Turn a description into a planet specification

[한국어](SKILL.md) · **English**

Convert a description of a planet, star or galaxy into a PixelPlanets JSON specification for Shipkit. Validate the specification and generate a sprite sheet or Godot scene.

Follow the [text-to-spec workflow](../../../pixelplanets/text-to-spec.en.md). From the repository root, run `python shipkit.py pixel catalog` to see the available types and layers. Save the specification as a separate JSON file under `out/pixel/`, check it with `python shipkit.py pixel validate` and export it in the requested format. See [sample prompts and specifications](../../../pixelplanets/examples/text-to-spec/prompts.json) for examples from the original project.
