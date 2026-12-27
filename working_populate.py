"""Editable shelf bracket definitions. The old SCAD folder names are the OOMP IDs."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
PROJECT = "oomlout_oobb_organizing_shelf_bracket"
URL = "https://github.com/oomlout/"+PROJECT
WALLS = {"m3":"M3", "m5_screw_wood":"M5 wood"}
NAMES = {"left":"Left edge", "right":"Right edge","under":"Underside","m6":"M6 rail"}


def fields(d):
    kind = d["kind"]
    extra = ""
    if kind=="shelf_bracket":
        extra = "m6_holes_extra"
    elif kind=="shelf_bracket_version_2":
        side = d["mount"]
        prefix = f"attach_{side}_side_18_mm_depth_shelf" if side in ("left","right") else ""
        suffix = "_m6_bolt_attachment_style" if side=="m6" else ""
        extra = f"{prefix}_{d['wall']}_screw_diameter{suffix}_extra"
    elif kind=="mini_shelf":
        extra = d["wall"]+"_wall_extra"
    result = ("oobb","part",PROJECT,kind,f"{d['width']}_width",f"{d['height']}_height",f"{d['depth']}_mm_depth")
    return result+(extra,) if extra else result


def identity(d):
    return "_".join(fields(d))


def title(d):
    if d["kind"]=="shelf_version_2":
        return "Printed shelf 74 x 104 x 18 mm"
    if d["kind"]=="shelf_bracket":
        return "Original grid bracket 7 x 7 x 12 mm"
    if d["kind"]=="mini_shelf":
        return "Mini shelf / "+WALLS[d["wall"]]+" wall"
    return f"{NAMES[d['mount']]} {d['width']} x {d['height']} / {d['depth']} mm / {WALLS[d['wall']]} wall"


def kit(wall):
    return dict(kind="mini_shelf",width=5,height=7,depth=18,wall=wall)


def members(wall):
    parts = []
    for side in ("left","right"):
        parts.append(dict(kind="shelf_bracket_version_2",width=5,height=3,depth=14,wall=wall,mount=side))
    parts.append(dict(kind="shelf_version_2",width=5,height=7,depth=18))
    return parts


def bores(d):
    # Preserve actual intersections only. On the short arm three old cutters missed the solid.
    if d.get("mount")!="m6":
        return []
    if d["width"]==5:
        return [[-30,16],[-15,20]]
    if d["width"]==10:
        return [[-52.5,20],[-37.5,16],[-22.5,16],[-7.5,20],[7.5,16]]
    return [[-60,20],[-45,16],[-30,16],[-15,16],[0,20],[15,16],[30,16],[45,80],[60,80],[75,80]]


def instructions(d):
    steps = []
    hardware = {}
    if d["kind"]=="mini_shelf":
        hardware["nut"] = dict(quantity=4,name="M3 nut")
        hardware["bolt"] = dict(quantity=4,name="M3 x 16 countersunk")
        hardware["wall"] = dict(quantity=4,name=WALLS[d["wall"]]+" fixing (example)")
        steps.append(dict(title="Load the shelf",add=["shelf","nut"],
                          action="Face the slots up. Slide four M3 nuts in from above. Align each nut with the screw hole in the edge."))
        steps.append(dict(title="Fit the two lips",add=["left","right"],
                          action="Hold the back edges flush. Put the two upright lips outside the shelf. Both diagonal braces go below it."))
        steps.append(dict(title="Join the shelf",add=["bolt"],
                          action="Start all four M3 x 16 screws from the sides. Check thread engagement on both ends. Stop if a nut moves or a screw bottoms out."))
        steps.append(dict(title="Check the back",add=["wall"],
                          action="Mark both rear rails on the support. Check their spacing and the head seats. Select fixings for your support. No load rating is established."))
    return dict(hardware=hardware,steps=steps)


def definition(path):
    d = yaml.safe_load(path.read_bytes())
    kind = d["kind"]
    if identity(d)!=path.parent.name:
        raise ValueError(path)
    dims = (d["width"],d["height"],d["depth"])
    if kind=="shelf_bracket_version_2":
        if d["mount"] not in NAMES or d["wall"] not in WALLS:
            raise ValueError(path)
        options = {"under":((5,3,14),(5,3,21),(10,5,14)),"m6":((5,3,21),(10,5,14),(11,5,14))}
        if dims not in options.get(d["mount"],((5,3,14),(10,5,14))):
            raise ValueError(path)
    elif kind=="mini_shelf":
        if d["wall"] not in WALLS or dims!=(5,7,18):
            raise ValueError(path)
    elif dims!={"shelf_bracket":(7,7,12),"shelf_version_2":(5,7,18)}.get(kind):
        raise ValueError(path)
    pieces = d["printed_pieces"]
    if kind=="mini_shelf":
        specs = zip(["left","right","shelf"],["Left bracket","Right bracket","Printed shelf"],members(d["wall"]),strict=True)
    else:
        specs = [("shelf" if kind=="shelf_version_2" else "bracket",title(d),d)]
    for i,(spec,(role,label,part)) in enumerate(zip(pieces,specs,strict=True),1):
        if spec!=dict(index=i,role=role,quantity=1,plate=1,slot=1) or type(spec["index"])!=int:
            raise ValueError(path)
        spec.update(name=label,design=identity(part),source=f"part_{i}/3dpr" if kind=="mini_shelf" else "3dpr")
    segments = fields(d)
    item = dict(name=kind,classification="oobb",type="part",size=PROJECT,color=kind,
                description_main="_".join(segments[4:7]),description_extra=segments[7] if len(segments)>7 else "",
                width=d["width"],height=d["height"],depth=d["depth"],thickness=d["depth"],
                manufacturer="",part_number="",full_rotations=[0,0,0],full_shift=[0,0,0],
                oobb_details=d,assembly_details=instructions(d))
    for i,segment in enumerate(segments,1):
        item[f"taxonomy_{i}"] = segment
    return item


def definitions(**kwargs):
    kwargs.setdefault("root",ROOT)
    kwargs.setdefault("filter","")
    parts = []
    for p in sorted((Path(kwargs["root"])/"config/part_details").glob("*/working.yaml")):
        if kwargs["filter"] in p.parent.name:
            parts.append(definition(p))
    if not parts:
        raise ValueError("No matching shelf designs")
    return parts
