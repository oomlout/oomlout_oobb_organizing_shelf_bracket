"""Audit fitted meshes, print projects, assembly books and individual downloads."""
import argparse
import base64
import csv
import json
import math
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import fitz
import numpy as np
from PIL import Image
import trimesh

from catalogue import ROOT,records,read_yaml
from oomp_labels import printed_codes,digest_for
from working_printed_pieces import links
from working_scad import digest,compare,source,compile_mesh,designs,layout,orient
from working_fit import check
import working_readmes as docs
from working_navigation import leaf


def metadata(node):
    return {m.get("key"):m.get("value") for m in node.findall("metadata") if m.get("key")}


def projects(folder,items,required):
    index = read_yaml(folder/"plates.yaml")
    assert index["template_sha256"]==digest(ROOT/index["template"])
    assert len(items)==index["total_plates"]
    assert len(index["files"])==math.ceil(len(items)/9)
    reports = {r["file"]:r for r in index.get("slice_validation",[])}
    count = 0
    for vol in index["files"]:
        path = folder/vol["file"]
        assert digest(path)==vol["sha256"]
        with ZipFile(path) as archive:
            model = archive.read("3D/3dmodel.model")
            settings = ET.fromstring(archive.read("Metadata/model_settings.config"))
            printer = json.loads(archive.read("Metadata/project_settings.config"))
        assert printer["filament_type"][0]=="PLA" and float(printer["layer_height"])==.2
        bodies = re.findall(rb"<mesh>(.*?)</mesh>",model,re.S)
        objects = {x.get("id"):metadata(x) for x in settings.findall("object")}
        build = ET.fromstring(model[model.index(b"<build>"):model.index(b"</build>")+8])
        length = len(vol["plates"])
        assert sum(r['printed_pieces'] for r in vol['plates'])==len(bodies)==len(objects)==len(build)
        if required or reports:
            report = reports[path.name]
            assert report["sha256"]==vol["sha256"] and len(report["plates"])==length
        cols = math.ceil(math.sqrt(length))
        for n,(row,plate) in enumerate(zip(vol["plates"],settings.findall("plate"),strict=True)):
            base,p = items[count]
            count += 1
            assert row["part_id"]==base.name and row["plate"]==n+1==int(metadata(plate)["plater_id"])
            assert metadata(plate)["plater_name"]==p["name_proper"]==row["name"]
            assert row["printed_pieces"]==len(p["oobb_details"]["printed_pieces"])
            bounds = []
            for j,(obj,spec) in enumerate(zip(plate.findall("model_instance"),p["oobb_details"]["printed_pieces"],strict=True)):
                k = sum(r["printed_pieces"] for r in vol["plates"][:n])+j
                oid = metadata(obj)["object_id"]
                assert oid==build[k].get("objectid") and objects[oid]["name"]==spec["name"]
                assert objects[oid]["extruder"]=="1" and build[k].get("printable")=="1"
                file = base/(spec["source"]+".stl")
                assert row["source_stls"][j]==file.relative_to(ROOT).as_posix()
                assert row["source_sha256"][j]==digest(file)
                mesh = trimesh.load_mesh(file)
                vertices = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',bodies[k]),dtype=float)
                faces = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',bodies[k]),dtype=int)
                assert np.allclose(vertices,mesh.vertices-mesh.bounds[0],rtol=0,atol=.00001),file
                assert np.array_equal(faces,mesh.faces)
                tr = list(map(float,build[k].get("transform").split()))
                assert tr[:9]==[1,0,0,0,1,0,0,0,1] and tr[11]==0
                low = np.array(tr[9:11])-256*1.2*np.array([n%cols,-(n//cols)])
                high = low+mesh.extents[:2]
                assert min(low)>=2.999 and max(high)<=253.001 and (low[0]>=18 or low[1]>=28)
                bounds.append((low,high))
            from itertools import combinations
            for (a,b),(c,d) in combinations(bounds,2):
                assert np.any(b<=c) or np.any(d<=a)
            if required or reports:
                result = report["plates"][n]
                assert result["plate"]==n+1 and result["objects"]==len(bounds) and result["filament_slots"]==[1]
                assert not result["warnings"] and result["gcode_bytes"]>0
    assert count==len(items)
    return len(index["files"])


def book(folder,p):
    out = folder/"assembly"
    data = json.loads((out/"assembly_manifest.json").read_bytes())
    report = json.loads((out/"validation.json").read_bytes())
    for file,sha in data["source_sha256"].items():
        assert digest(folder/file)==sha
    assert data["printed_piece_count"]==3
    assert max(data["intersections_mm3"].values())<.0002
    steps = p["assembly_details"]["steps"]
    assert [s["action"] for s in steps]==[s["action"] for s in data["steps"]]
    assert sorted(key for step in steps for key in step["add"])==sorted(data["parts"])
    with (out/"parts.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows)==len(data["parts"])
    for r in rows:
        item = data["parts"][r["key"]]
        assert int(r["quantity"])==item["quantity"] and int(r["step"])==item["step"]
        assert r["identity"]==item["id"] and r["short_url"]==item.get("short_url","")
    pdf = out/"assembly_instructions.pdf"
    html = out/"assembly_instructions.html"
    assert digest(pdf)==report["pdf_sha256"] and digest(html)==report["html_sha256"]
    viewer = json.loads(html.read_text(encoding="utf-8").split('<script id="viewer-data" type="application/json">')[1].split('</script>')[0])
    assert [x["steps"] for x in viewer["slides"] if x["kind"]=="instructions"]==[list(range(1,len(steps)+1))]
    assert len(viewer["slides"])==len(viewer["images"])==8
    assert {x["name"]:base64.b64decode(x["base64"]) for x in viewer["downloads"]}=={pdf.name:pdf.read_bytes(),"parts.csv":(out/"parts.csv").read_bytes()}
    with fitz.open(pdf) as document:
        assert len(document)==8
        assert folder.name in "".join(document[0].get_text().split()),folder.name
        for i,page in enumerate(document,1):
            assert abs(page.rect.width-842)<1 and abs(page.rect.height-595)<1
            with Image.open(out/f"pages/page_{i:02d}.png") as im:
                im.verify()
        for i in (2,3):
            assert {link["uri"] for link in document[i].get_links()}=={item["identity_source"] for item in data["parts"].values() if "short_url" in item}
    for i in range(1,len(steps)+2):
        assert (out/f"cards/step_{i:02d}.png").is_file()


def main(**kwargs):
    if not __debug__:
        raise RuntimeError("Run without -O")
    selected = kwargs.get("filter","")
    required = kwargs.get("require_slice",False)
    items = records(ROOT,selected)
    codes = set()
    pages = []
    for f,p in items:
        d = p["oobb_details"]
        assert p["md5"]==digest_for(f.name)
        alpha,words = printed_codes(p)
        assert alpha==p["md5_6_alpha"] and alpha not in codes and words==p["bip_39_4_word_underscore"]
        codes.add(alpha)
        ET.parse(f/"label_oomp.svg")
        assert read_yaml(ROOT/"parts_source"/f.name/"working.yaml")["oobb_details"]==d
        assert (f/"README.md").read_text(encoding="utf-8")==docs.guide(p)
        assert (leaf(p)/"oomp_id.txt").read_text().strip()==f.name
        path = leaf(p)
        pages.extend([f/"README.md",path/"README.md"])
        mesh = trimesh.load_mesh(f/"3dpr.stl")
        assert (f/"3dpr.scad").read_text()==layout(d)
        assert mesh.is_volume and mesh.body_count==len(d["printed_pieces"])
        assert abs(mesh.bounds[0,2])<.0001
        with Image.open(f/"3dpr_presentation.png") as preview:
            assert preview.size==(1440,808)
            preview.verify()
        if kwargs.get("scad"):
            compare(mesh,compile_mesh(layout(d)))
        if d["kind"]=="mini_shelf":
            rows = json.loads((f/"pieces.json").read_bytes())
            bodies = sorted(mesh.split(),key=lambda m:m.centroid[0])
            for i,(child_d,body,row) in enumerate(zip(designs(d),bodies,rows,strict=True),1):
                child = f/f"part_{i}"
                body.apply_translation([-80*(i-2),0,0])
                compare(body,trimesh.load_mesh(child/"3dpr.stl"))
                assert row==read_yaml(child/"piece.yaml") and row["links"]==links(p,i)
                assert row["parent"]==f.name and row["index"]==i and row["role"]==d["printed_pieces"][i-1]["role"]
                for ext in ("png","scad","stl"):
                    assert digest(child/("3dpr."+ext))==row[ext+"_sha256"]
                assert (child/"3dpr.scad").read_text()==source(child_d)
                if kwargs.get("scad"):
                    compare(body,compile_mesh(source(child_d)))
                if not selected:
                    single = ROOT/"parts"/d["printed_pieces"][i-1]["design"]
                    for ext in ("stl","scad"):
                        assert digest(child/("3dpr."+ext))==digest(single/("3dpr."+ext))
                pages.append(child/"README.md")
            assert len(check(f,d))==27
            book(f,p)
        else:
            original = ROOT/"scad_output"/f.name/"3dpr.stl"
            if original.exists():
                compare(mesh,orient(trimesh.load_mesh(original),d))
            if d.get("mount")=="m6":
                from working_populate import bores
                for x,length in bores(d):
                    origin = [x,15*d["height"]/2,d["depth"]/2]
                    hits = mesh.ray.intersects_location([origin],[[0,-1,0]])[0]
                    first = min((origin[1]-v[1] for v in hits),default=float("inf"))
                    assert first>=length-.001,(f,x,first)
                    if d["width"]==5 and x==-30:
                        assert abs(first-16)<.001
        projects(f,[(f,p)],required)
    volumes = 0
    if not selected:
        assert (ROOT/"readme.md").read_text(encoding="utf-8")==docs.selector(items)
        assert (ROOT/"sizes.csv").read_text(encoding="utf-8")==docs.csv_text(items)
        from working_laser import measure,LASER
        original = measure(ROOT/LASER/"working.dxf")
        assert original==measure(ROOT/"source_files/oolc_1.dxf")
        with (ROOT/"output/panel/holes.csv").open() as stream:
            lines = list(csv.reader(stream))
            assert [tuple(map(float,r)) for r in lines[1:]]==original
        with fitz.open(ROOT/"output/panel/panel.pdf") as pdf:
            assert len(pdf)==1 and "1,004 x 179" in pdf[0].get_text()
        volumes = projects(ROOT/"output/main",items,required)
        pages.extend(ROOT/p for p in ("readme.md","navigation_oobb/README.md","output/main/README.md","CATALOGUE_BUILD.md","README_AI.md"))
    count = 0
    for file in pages:
        for url in re.findall(r'(?:\]\(|(?:src|href)=")([^)"]+)',file.read_text(encoding="utf-8")):
            if not url.startswith(("http:","https:","#")):
                assert (file.parent/url.split("#")[0]).exists(),(file,url)
                count += 1
    print(len(items),"designs,",sum(len(p["oobb_details"]["printed_pieces"]) for _,p in items),"pieces,",volumes,"combined projects,",count,"local links")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--filter",default="")
    parser.add_argument("--require-slice",action="store_true")
    parser.add_argument("--scad",action="store_true")
    main(**vars(parser.parse_args()))
