"""Regenerate the original layouts and align each printable component on Z zero."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
import trimesh

from working_populate import bores,members,identity
from working_oomp import write_text
from catalogue import records


ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compile_mesh(code):
    exe = os.getenv("OPENSCAD_EXE") or shutil.which("openscad") or "C:/Program Files/OpenSCAD (Nightly)/openscad.exe"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/"part.scad").write_text(code,encoding="utf-8")
        cmd = [exe,"--hardwarnings","--export-format","binstl","-o","part.stl","part.scad"]
        result = subprocess.run(cmd,cwd=root,capture_output=True,timeout=75,
                                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if result.returncode or b"ERROR:" in result.stderr or b"WARNING:" in result.stderr:
            raise RuntimeError(result.stderr.decode(errors="replace")[-550:])
        mesh = trimesh.load_mesh(root/"part.stl")
        if not mesh.is_volume:
            mesh.update_faces(mesh.area_faces>0)
            mesh.remove_unreferenced_vertices()
        if not mesh.is_volume:
            raise ValueError("OpenSCAD produced an open mesh")
        return mesh


def compare(a,b):
    if (a.euler_number!=b.euler_number or not np.allclose(a.bounds,b.bounds,atol=.001)
            or not np.isclose(a.volume,b.volume,rtol=.0001) or not np.isclose(a.area,b.area,rtol=.0001)):
        raise ValueError((a.euler_number,b.euler_number,round(a.volume-b.volume,4),round(a.area-b.area,4),a.bounds,b.bounds))


def source(d,bed=True):
    kind = d["kind"]
    if kind in ("shelf_bracket","shelf_version_2"):
        code = (ROOT/"source_file"/(kind+".scad")).read_text(encoding="utf-8")
        if kind=="shelf_version_2" and bed:
            code = code.replace("difference() {","translate([0,0,9]) difference() {",1)
        return code
    values = dict(width=d["width"],height=d["height"],depth=d["depth"],mount=d["mount"],
                  wall=d["wall"],bores=bores(d),bed=bed)
    return "".join(f"{k} = {json.dumps(v)};\n" for k,v in values.items())+"\n"+(ROOT/"source_file/bracket.scad").read_text(encoding="utf-8")


def orient(mesh,d):
    if d.get("mount")=="left":
        mesh.apply_transform(np.diag([-1,1,-1,1]))
        mesh.apply_translation([0,0,d["depth"]])
    if d["kind"]=="shelf_version_2":
        mesh.apply_translation([0,0,9])
    return mesh


def designs(d):
    return members(d["wall"]) if d["kind"]=="mini_shelf" else [d]


def layout(d):
    if d["kind"]!="mini_shelf":
        return source(d)
    scripts = []
    for i,part in enumerate(designs(d)):
        scripts.append(f"module item_{i}() {{\n{source(part)}}}\ntranslate([{80*(i-1)},0,0]) item_{i}();\n")
    return "\n".join(scripts)


def main(**kwargs):
    kwargs.setdefault("filter","")
    kwargs.setdefault("rebuild_stl",False)
    kwargs.setdefault("workers",3)
    production = json.loads((ROOT/"config/production.json").read_bytes())

    def make(record):
        folder,p = record
        d = p["oobb_details"]
        placed = []
        for i,(part,spec) in enumerate(zip(designs(d),d["printed_pieces"],strict=True)):
            key = identity(part)
            code = source(part)
            old = ROOT/"scad_output"/key/"3dpr.stl"
            hashes = production.get(key,{})
            reuse = (old.exists() and hashes.get("stl")==hashlib.sha256(old.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                     and hashes.get("source")==hashlib.sha256(code.encode()).hexdigest())
            if reuse:
                body = orient(trimesh.load_mesh(old),part)
                if kwargs["rebuild_stl"]:
                    compare(body,compile_mesh(code))
            else:
                body = compile_mesh(code)
            if not body.is_volume or body.body_count!=1 or abs(body.bounds[0,2])>.0001:
                raise ValueError(key)
            target = folder/spec["source"]
            write_text(target.with_suffix(".scad"),code)
            body.export(target.with_suffix(".stl"))
            placed.append(body.copy().apply_translation([80*(i-1),0,0]))
        if len(placed)>1:
            write_text(folder/"3dpr.scad",layout(d))
            trimesh.util.concatenate(placed).export(folder/"3dpr.stl")

    with ThreadPoolExecutor(max_workers=kwargs["workers"]) as pool:
        list(pool.map(make,records(ROOT,kwargs["filter"])))


if __name__=="__main__":
    main()
