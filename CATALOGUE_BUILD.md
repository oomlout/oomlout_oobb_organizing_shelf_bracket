# Building shelf brackets

[Design picker](readme.md) | [Definitions](config/part_details/) | [Print projects](output/main/) | [Measurements](sizes.csv)

## Environment

Use Python 3.12 on Windows with [OOMP](https://github.com/oomlout/oomlout_oomp_version_5) and oomp_populate_helper on the Python path. Install OpenSCAD Nightly with Manifold, Blender and Bambu Studio. Put them on PATH or set OPENSCAD_EXE, BLENDER_EXE and BAMBU_STUDIO_EXE. Use a short checkout path with long paths enabled.

~~~powershell
python -m pip install -r requirements-catalogue.txt
python -m playwright install chromium
python -B -m unittest discover -s tests
python action_make_all.py --filter mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra --slice
python action_make_all.py --slice
python -B working_verify.py --require-slice --scad
python -B action_check_viewers.py
~~~

The filtered command rebuilds matched designs and their assembly documents. The full command also generates the picker, size CSV, panel map, navigation index and combined printer projects. Use --workers 1 to reduce resource use. Omit --slice for iteration. The same pipeline runs from working.py and action_generate_all_no_click.py.

## Editing

1. Edit a working.yaml under config/part_details. Its folder must equal identity() in [working_populate.py](working_populate.py). Each printed role appears once in printed_pieces. Keep the piece index stable. The two three-piece kits take their dimensions from members() so their individual files can be built independently.
2. The populate and OOMP stages create parts_source and parts with the original full IDs. Labels use the shared OOMP identifiers. Short links require an OOMP redirect refresh.
3. The [v2 bracket](source_file/bracket.scad) takes width, height, depth, wall, mount and rail positions from the definitions. The stepped bracket and printed shelf retain their original OpenSCAD models. The geometry stage reuses original STL triangles only if the source and production hashes agree. With --rebuild-stl it also compiles and compares the retained sources. The assembly coordinates in scad_output are preserved. The left bracket turns 180 degrees about Y and the top moves up 9 mm for printing.
4. [Print projects](working_3mf.py) use one plate per design. The kit has three separate editable objects. Choose the kit or its component plates as needed. The three combined files contain all 24 alternatives.
5. Blender renders actual meshes in the OOBB studio. The assembly stage uses the shared OOBB booklet layout and offline viewer. Both kits include parts CSV, eight A4 pages, step cards and a single-file HTML viewer with the PDF and CSV embedded. The individual parts have standalone print guides.
6. [Panel measurement](working_laser.py) checks the hole maps from both original DXFs in centimetres and exports a reference PDF, PNG and millimetre CSV. Preserve source_files, oolc_production and the root drawings. The original artwork remains the manufacturing reference.

## Verification

The verifier compares watertight solids, bounds, volume, area and Euler number, checks the blind short-arm bore and compares every 3MF mesh with its source. The complete build also checks that the six kit pieces match their individual print downloads. The fit test uses the original nut slot positions on both edges, checks a series of insertion heights and measures intersections with simplified unthreaded screws. The two wall fastener models are illustrative. Stock, mounting strength, support fixings and physical fit remain unverified.

Use [the shelf planner](https://github.com/oomlout/oomlout_oobb_part_organize_shelf_unit_version_5) separately for cubby layouts and planner YAML. Its clamp IDs and its cut lists do not describe these wall brackets.
