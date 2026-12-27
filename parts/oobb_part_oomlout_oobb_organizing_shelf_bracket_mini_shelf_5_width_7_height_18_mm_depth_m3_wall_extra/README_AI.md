# oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra · reproduction

<!-- workshop:start -->
## Recreate this design

[Design](README.md) · [Edit inputs](../../config/part_details/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/working.yaml) · [Resolved record](working.yaml) · [Populated record](../../parts_source/oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra/working.yaml) · [Project workflow](../../README_AI.md)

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

[Layout SCAD](3dpr.scad) · [Layout STL](3dpr.stl) · [Printer project](working.3mf) · [Plate assignments](plates.yaml) · [Assembly PDF](assembly/assembly_instructions.pdf) · [First of 3 indexed pieces](part_1/)
<!-- workshop:end -->
