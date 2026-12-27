# Shelf bracket editing notes

<!-- workshop:start -->
## Recreate the featured design

[Design](parts/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/README.md) · [Part notes](parts/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/README_AI.md) · [Edit inputs](config/part_details/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/working.yaml) · [Resolved record](parts/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/working.yaml) · [Populated record](parts_source/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/working.yaml)

Full ID `oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra`

Input | Value
---|---
`kind` | `mini_shelf`
`width` | `5`
`height` | `7`
`depth` | `18`
`wall` | `m3`

Run from the repository root with Python 3.12 and OpenSCAD on PATH. The output goes to `build/recreate/` under this ID. This exports the committed geometry. Use the source workflow below after changing parameters.

```python
from pathlib import Path
import subprocess
import shutil

part = Path("parts") / "oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra"
output = Path("build") / "recreate" / part.name
output.mkdir(parents=True, exist_ok=True)
cad = shutil.which("openscad")
if not cad:
    raise FileNotFoundError("OpenSCAD")
files = ['3dpr.scad', 'part_1/3dpr.scad', 'part_2/3dpr.scad', 'part_3/3dpr.scad']
for name in files:
    dst = output / Path(name).with_suffix(".stl")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([cad, "-o", str(dst), str(part / name)], check=True)
    assert dst.stat().st_size > 84, dst
```

To rebuild from the editable definition, run `python action_make_all.py --filter oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra` from the repository root. This updates published files and can also refresh shared indexes.

**Check the result** — Compare the shelf width with the inside span and check that countersunk join screws seat without protruding. Check the wall fixing access and the bracket spacing. The example does not establish a load rating.

[Layout SCAD](parts/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/3dpr.scad) · [Layout STL](parts/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/3dpr.stl) · [Printer project](parts/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/working.3mf) · [Plate assignments](parts/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/plates.yaml) · [Assembly PDF](parts/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/assembly/assembly_instructions.pdf) · [First of 3 indexed pieces](parts/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/part_1/)

## Rebuild the documentation

Edit the full-ID YAML in `config/part_details/` and preserve its taxonomy.

Edit [working_ai.yaml](working_ai.yaml) for descriptions, links and individual design notes. The [templates](showcase/templates/) control the layout. Install the documentation dependencies with `python -m pip install -r showcase/requirements.txt`.

Each design has its own `parts/<full-id>/README_AI.md`. Run `python working_showcase.py` to refresh the workshop sections and `python working_showcase.py --check` to detect drift. Run `python working_showcase.py --render` to rebuild the [Blender scene](showcase/workshop.blend).
<!-- workshop:end -->

Use [the documented build](CATALOGUE_BUILD.md). Edit the populate data or the source templates and regenerate all affected files. Keep legacy drawing files, scad_output IDs, and the unrelated hardware catalogue intact. Only the two short 14 mm handed pairs match the 74 x 104 x 18 mm printed top. Keep wall fixing styles separate from shelf screw and bolt patterns. Preserve the short M6 model's blind rear hole unless a new version explicitly changes it.
