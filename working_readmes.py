"""Generate shelf design notes, the matrix and downloadable size data."""
import csv
import io
from catalogue import ROOT,records
from working_populate import PROJECT,URL,identity,title,kit,WALLS
from working_oomp import write_text
from working_assembly import print_note,NOTICE
from working_laser import offsets,LASER

RAW = f"https://raw.githubusercontent.com/oomlout/{PROJECT}/main/parts"
PLANNER = "https://github.com/oomlout/oomlout_oobb_part_organize_shelf_unit_version_5"


def numbers(values):
    return ", ".join(f"{x:g}" for x in values)


def dimensions(d):
    kind = d["kind"]
    if kind=="mini_shelf":
        return "110 across x 74 projection x 62.49 high"
    if kind=="shelf_version_2":
        return "104 across x 74 projection x 18 thick"
    h = 15*d["height"]-1+(18 if d.get("mount") in ("left","right") else 0)
    return f"{15*d['width']-1} projection x {h} high x {d['depth']} thick"


def rail_note(d):
    if d["width"]==5:
        return "The opening at 7 mm is blind. The centreline stops about 15.5 mm below the top. Check access at 22 mm before choosing a bolt."
    if d["width"]==11:
        return "Only the last three axes (127, 142 and 157 mm) run clear through the nose. Check the brace under the remaining holes."
    return "The diagonal brace passes under the rail holes. Check clearance for the head, washer, nut and tool."


def description(d):
    if d["kind"]=="mini_shelf":
        return "One printed shelf and two handed brackets. Four nuts slide in from the top. The wall fixing choice changes the back rails only."
    if d["kind"]=="shelf_version_2":
        return "Use the short 5 x 3 handed brackets. There are two 3.6 mm holes per edge on 30 mm centres. The four top slots hold M3 nuts."
    if d["kind"]=="shelf_bracket":
        return "Stepped grid face with 12 mm thickness. Two horizontal 4.75 mm wall bores on 30 mm centres and two 6.5 mm shelf paths on 30 mm centres."
    mount = d["mount"]
    if mount=="m6":
        return "6.5 mm shelf openings. "+rail_note(d)
    if mount=="under":
        return "Two shelf screw seats face down. Both wall variants have 4.75 mm shelf passages with 9 mm mouths."
    pitch = (d["width"]-3)*15
    return (f"{mount.title()} lip viewed from the front. Pair with the opposite hand. The 3 mm lip fits outside an 18 mm shelf. "
            f"Side screws are {pitch} mm apart, 9 mm above the ledge. The 4.75 mm side passages have 9 mm mouths.")


def positions(d):
    if d["kind"]=="shelf_bracket":
        return [52,82]
    if d["kind"]!="shelf_bracket_version_2":
        return []
    if d["mount"]=="m6":
        return offsets(d["width"])
    return [22,15*d["width"]-23]


def row(p):
    d = p["oobb_details"]
    key = p["id"]
    pair = d["kind"]=="mini_shelf"
    pitch = (d["height"]-2)*15 if d["kind"]=="shelf_bracket_version_2" else dict(shelf_bracket=30,mini_shelf=15).get(d["kind"],"")
    bore = {"m3":3.6,"m5_screw_wood":5.5}.get(d.get("wall"),4.75 if d["kind"]=="shelf_bracket" else "")
    return dict(id=key,design=title(d),print_count=len(d["printed_pieces"]),nominal_mm=dimensions(d),
                wall_bore_mm=bore,vertical_pitch_mm=pitch,from_back_mm=numbers(positions(d)),
                notes=description(d),guide=p["link_github"],project=f"{RAW}/{key}/working.3mf",
                stl=f"{RAW}/{key}/3dpr.stl",pdf=f"{RAW}/{key}/assembly/assembly_instructions.pdf" if pair else "",
                offline=f"{RAW}/{key}/assembly/assembly_instructions.html" if pair else "")


def csv_text(items):
    stream = io.StringIO()
    writer = csv.DictWriter(stream,fieldnames=list(row(items[0][1])),lineterminator="\n")
    writer.writeheader()
    for _,p in items:
        writer.writerow(row(p))
    return stream.getvalue()


def kit_links():
    return " | ".join(f"[{name} wall kit]({URL}/tree/main/parts/{identity(kit(wall))})" for wall,name in WALLS.items())


def guide(p):
    d = p["oobb_details"]
    r = row(p)
    text = f"""# {title(d)}

[Picker]({URL}) | [3MF](working.3mf) | [STL](3dpr.stl) | [OpenSCAD](3dpr.scad) | [Label](label_oomp.svg)

![Two views of {title(d)}](3dpr_presentation.png)

**Nominal dimensions in mm** · {dimensions(d)}

{description(d)}

## Print

{print_note(d)}
"""
    if r["pdf"]:
        text += f"""
## Assemble

[Illustrated PDF](assembly/assembly_instructions.pdf) | [Save offline HTML]({r['offline']}) | [Parts CSV](assembly/parts.csv) | [All pages](assembly/contact_sheet.png)

| Print one of each | Bed-aligned STL | Single design |
| --- | --- | --- |
"""
        for spec in d["printed_pieces"]:
            i = spec["index"]
            text += f"| [{spec['name']}](part_{i}/) | [Download](part_{i}/3dpr.stl) | [Open]({URL}/tree/main/parts/{spec['design']}) |\n"
        text += "\n"
        for spec in p["assembly_details"]["hardware"].values():
            text += f"- {spec['quantity']} x {spec['name']}\n"
        text += "\n"
        for i,step in enumerate(p["assembly_details"]["steps"],1):
            text += f"{i}. **{step['title']}**. {step['action']}\n"
        text += f"""
Rear fixing centres form a 96 x 15 mm rectangle. The through holes measure {r['wall_bore_mm']} mm. Allow for 14 mm of bracket before reaching the support. The wall screws in the illustrations are examples. Verify how the heads seat before mounting.

The two rows of nut slots are slightly asymmetric. The 16 mm screws reach both in the nominal model. Check the actual screws, head seating and thread engagement on a loose assembly.
"""
    elif d["kind"]=="shelf_version_2":
        text += "\n## Matching kits\n\n"+kit_links()+"\n"
    else:
        text += f"""
## Hole positions

Place the short upright against the support. Its two wall holes have {r['wall_bore_mm']} mm through bores on {r['vertical_pitch_mm']} mm vertical centres. Select fixings for the actual support.

The shelf hole centres are {r['from_back_mm']} mm from the rear face, measured towards the front in the installed orientation.
"""
        if d.get("mount")=="m6":
            text += f"\n[67 x 12 panel and matching grid rows]({URL}/blob/main/output/panel/panel.pdf). Check clearance in the nominal 6 mm panel holes.\n"
        if d.get("mount") in ("left","right"):
            other = "left" if d["mount"]=="right" else "right"
            text += f"\n[Matching {other} bracket]({URL}/tree/main/parts/{identity(dict(d,mount=other))}). "
            if d["width"]==5:
                text += kit_links()
            else:
                text += "Use a separate 18 mm board. The short printed top has a different screw spacing."
    return text.strip()+"\n\n"+NOTICE+"\n"


def selector(items):
    kits = [(f,p) for f,p in items if p["oobb_details"]["kind"]=="mini_shelf"]
    example = kits[0][0].name
    text = f"""# OOBB shelf brackets

Print a complete mini shelf or choose one bracket for a separate board. Each design has its own print project, STL and OpenSCAD source.

[![Mini shelf with rear mounting view](parts/{example}/3dpr_presentation.png)](parts/{example}/)

[All print plates](output/main/README.md) | [Dimensions and file links](sizes.csv) | [Laser panel](#laser-panel) | [Rebuild](CATALOGUE_BUILD.md)

## Mini shelf kits

Each kit includes a left bracket, a right bracket and the printed top on one plate. The top is 104 mm wide, 74 mm front to back and 18 mm thick. Use four M3 nuts and four M3 x 16 countersunk screws. Choose the rear hole style for your support. Save the HTML file and open it locally to use the viewer offline.

| Kit and parts | Wall bore | Print | Assembly |
| --- | --- | --- | --- |
"""
    for f,p in kits:
        r = row(p)
        text += f"| [{r['design']}](parts/{f.name}/) | {r['wall_bore_mm']} mm | [3MF]({r['project']}) | [PDF](parts/{f.name}/assembly/assembly_instructions.pdf) / [HTML]({r['offline']}) |\n"
    text += """
## Individual prints

- **Left and right** hold the sides of an 18 mm shelf. The 5 x 3 pair matches the printed top. The 10 x 5 pair needs a longer board.
- **Underside** brackets take two shelf screws from below. M3 and M5 wood refer to the wall holes.
- **M6 rails** have 6.5 mm openings along the top. Check clearance below the arm. The short arm has a blind hole at the back.
- The **original grid bracket** has a stepped outline and a different fixing pattern.

| Design and measurements | Nominal mm | Print |
| --- | --- | --- |
"""
    def order(item):
        d = item[1]["oobb_details"]
        return (d["kind"],d.get("mount",""),d["width"],d["depth"],d.get("wall",""))
    for f,p in sorted(items,key=order):
        r = row(p)
        if not r["pdf"]:
            text += f"| [{r['design']}](parts/{f.name}/) | {r['nominal_mm']} | [3MF]({r['project']}) / [STL]({r['stl']}) |\n"
    return text+f"""
## Laser panel

[![Panel hole map and rail offsets](output/panel/panel.png)](output/panel/panel.pdf)

[Original production DXF]({LASER}/working.dxf) | [Drawing folder]({LASER}/) | [Grid reference PDF](output/panel/panel.pdf) | [2,318 hole centres](output/panel/holes.csv)

The original 67 x 12 grid spans a 1,004 x 179 mm panel. The DXF uses centimetres. The main holes are 6 mm on 15 mm centres. The M6 rail positions match grid rows when the back edges align. Check bolt clearance, stock, thickness, kerf and access with a sample. The drawing does not specify a full shelf assembly.

## Related projects

The [shelf planner]({PLANNER}) makes cubbies from sheet stock and uses its own clamps. Use the planner for divider layouts and cut lists. These triangular wall brackets belong to a separate design.

[Original print layouts](scad_output/) | [Original drawing](working.pdf) | [Build notes](CATALOGUE_BUILD.md)

{NOTICE} Short codes depend on the separate OOMP redirect index. The PDF links on indexed parts open their GitHub records.
"""


def main(**kwargs):
    selected = kwargs.get("filter","")
    items = records(ROOT,selected)
    for f,p in items:
        write_text(f/"README.md",guide(p))
    if not selected:
        write_text(ROOT/"readme.md",selector(items))
        write_text(ROOT/"sizes.csv",csv_text(items))


if __name__=="__main__":
    main()
