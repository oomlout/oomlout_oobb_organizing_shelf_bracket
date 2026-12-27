"""Render only changed assembly views in the shared OOBB Blender studio."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import copy
import hashlib
import json
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory
from PIL import Image

from catalogue import ROOT,records
from working_fit import fitted

TOOLS = ROOT/"components/wire_assembly"
CACHE = ROOT/"build/brackets"


def stage_for(folder):
    return CACHE/hashlib.sha256(folder.name.encode()).hexdigest()[:16]


def scene(folder,d):
    stage = stage_for(folder)
    raw = stage/"raw"
    raw.mkdir(parents=True,exist_ok=True)
    jobs = []

    def job(name,objects,eye=(1.15,-1.55,1.45),size=690):
        jobs.append(dict(target=str(raw/(name+".png")),objects=objects,eye=list(eye),size=size))

    if d["kind"]!="mini_shelf":
        file = str(folder/"3dpr.stl")
        # Show both the screw access and the selected print orientation.
        job("bed",[[file,"teal",[0,0,0],[0,0,0]]],(.45,-1,2.1))
        rotation = [0,180,0] if d.get("mount")=="left" else [0,0,0]
        view = (.85,1.5,1.25) if d.get("mount")!="right" else (.85,1.5,-1.25)
        job("face",[[file,"teal",[0,0,0],rotation]],view)
        return jobs

    meshes = fitted(folder,d)
    for key,mesh in list(meshes.items()):
        if key in ("bolt","wall","nut"):
            pieces = list(mesh.split())
            meshes["one_"+key] = pieces[0]
            if key=="bolt":
                for i,body in enumerate(pieces):
                    meshes[f"loose_{i}"] = body.apply_translation([24 if body.centroid[0]>0 else -24,0,0])
    for key,mesh in meshes.items():
        mesh.export(stage/(key+".stl"))

    def obj(key,x=0,y=0,z=0):
        role = dict(nut="steel",bolt="fastener",wall="steel").get(key.removeprefix("one_"),"teal")
        if key.startswith("loose_"):
            role = "fastener"
        return [str(stage/(key+".stl")),role,[x,y,z],[0,0,0]]

    for key in ("nut","bolt","wall","shelf","left","right"):
        name = "one_"+key if key in ("nut","bolt","wall") else key
        job("part_"+key,[obj(name)],(-1.15,-1.55,1.2) if key=="left" else (1.15,-1.55,1.2),390)
    top = [obj("shelf"),obj("nut")]
    fitted_shelf = top+[obj("left"),obj("right")]
    joined = fitted_shelf+[obj("bolt")]
    final = joined+[obj("wall")]
    job("step_01",[obj("shelf"),obj("nut",z=21)],(.45,-1.6,1.65))
    job("step_02",top+[obj("left",x=-23),obj("right",x=23)],(.9,-1.45,1))
    job("step_03",fitted_shelf+[obj(f"loose_{i}") for i in range(4)],(1.1,-1.7,.85))
    job("step_04",joined+[obj("wall",y=-38)],(.75,-1.6,-.83))
    job("book_cover",final,(1.15,-1.55,.8),880)
    job("winding",final,(.6,1.6,-.95))
    job("routing",top,(0,0,1))
    return jobs


def main(**kwargs):
    jobs = []
    for folder,p in records(ROOT,kwargs.get("filter","")):
        jobs.extend(scene(folder,p["oobb_details"]))
    exe = os.getenv("BLENDER_EXE") or shutil.which("blender")
    if not exe:
        raise FileNotFoundError("Set BLENDER_EXE or add Blender to PATH")
    cachefile = CACHE / "render_hashes.json"
    previous = json.loads(cachefile.read_bytes()) if cachefile.exists() else {}
    worker = hashlib.sha256((TOOLS / "render.py").read_bytes()).hexdigest()

    def sig(job):
        return hashlib.sha256(
            (
                worker
                + json.dumps(job, sort_keys=True)
                + "".join(
                    hashlib.sha256(Path(i[0]).read_bytes()).hexdigest()
                    for i in job["objects"]
                )
            ).encode()
        ).hexdigest()

    hashes = {job["target"]: sig(job) for job in jobs}

    def current(target):
        return dict(
            source=hashes[target],
            image=hashlib.sha256(Path(target).read_bytes()).hexdigest(),
        )

    pending = [
        job
        for job in jobs
        if not Path(job["target"]).is_file()
        or previous.get(job["target"]) != current(job["target"])
    ]
    print(f"Rendering {len(pending)} of {len(jobs)} views", flush=True)

    def run(batch):
        selected = pending[batch::2]
        if not selected:
            return
        # Blender and its STL importer have narrower path limits than Python.
        # Render a short, self-contained batch and publish only complete files.
        with TemporaryDirectory(prefix="shelf-") as temp:
            scratch = Path(temp)
            staged = copy.deepcopy(selected)
            inputs = {}
            for i, job in enumerate(staged):
                job["target"] = str(scratch / f"view_{i}.png")
                for item in job["objects"]:
                    name = item[0]
                    if name not in inputs:
                        source = scratch / f"mesh_{len(inputs)}.stl"
                        shutil.copyfile(name, source)
                        inputs[name] = str(source)
                    item[0] = inputs[name]
            file = scratch / "jobs.json"
            file.write_text(json.dumps(staged), encoding="utf-8")
            with (CACHE / f"blender_{batch}.log").open("w") as log:
                subprocess.run(
                    [exe, "--background", "--factory-startup", "--python-exit-code", "1",
                     "--python", str(TOOLS / "render.py"), "--", str(file)],
                    stdout=log, stderr=subprocess.STDOUT, check=True,
                )
            for job, destination in zip(staged, selected, strict=True):
                with Image.open(job["target"]) as rendered:
                    if not rendered.getchannel("A").getbbox():
                        raise ValueError(f"Blank assembly view {destination['target']}")
                shutil.copyfile(job["target"], destination["target"])

    with ThreadPoolExecutor(max_workers=min(2,kwargs.get("workers",2))) as pool:
        list(pool.map(run, range(2)))
    previous.update({p: current(p) for p in hashes})
    cachefile.write_text(json.dumps(previous, indent=2), encoding="utf-8")

if __name__=="__main__":
    main()
