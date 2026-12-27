"""Interference checks in mm. X points right, Z up and the wall is at Y=37."""
from itertools import combinations
import numpy as np
import trimesh


def turn(axis,angle):
    return trimesh.transformations.rotation_matrix(np.deg2rad(angle),np.eye(3)[axis])


def screw(length,radius,head,depth):
    profile = [[0,-length],[radius,-length],[radius,-depth],[head,0],[0,0]]
    return trimesh.creation.revolve(profile,sections=48)


def nut():
    shell = trimesh.creation.cylinder(5.5/np.sqrt(3),2.4,sections=6)
    hole = trimesh.creation.cylinder(1.6,4,sections=48)
    return trimesh.boolean.difference([shell,hole],engine="manifold").apply_transform(turn(1,90))


def fitted(folder,d):
    prints = [trimesh.load_mesh(folder/(p["source"]+".stl")) for p in d["printed_pieces"]]
    left,right,shelf = prints
    left.apply_transform(turn(1,180)).apply_translation([0,0,14])
    for arm,x in ((left,-41),(right,55)):
        arm.apply_transform(turn(0,90)).apply_transform(turn(2,-90))
        arm.apply_translation([x,0,-31.5])
    shelf.apply_transform(turn(2,-90)).apply_translation([0,0,-9])
    wall = screw(24,1.5,3,1.7) if d["wall"]=="m3" else screw(30,2.5,4.75,3.5)
    wall.apply_transform(turn(0,90))
    bolt = screw(16,1.5,3,1.6)
    nuts,bolts,walls = [],[],[]
    for i in (-1,1):
        for s in (-1,1):
            nuts.append(nut().apply_translation([42*i-1.375,15*s,0]))
            bolts.append(bolt.copy().apply_transform(turn(1,90*i)).apply_translation([55*i,15*s,0]))
        for z in (-46.5,-31.5):
            walls.append(wall.copy().apply_translation([48*i,23,z]))
    return dict(left=left,right=right,shelf=shelf,nut=trimesh.util.concatenate(nuts),
                bolt=trimesh.util.concatenate(bolts),wall=trimesh.util.concatenate(walls))


def interference(a,b):
    hit = trimesh.boolean.intersection([a,b],engine="manifold")
    return abs(float(np.einsum("ij,ij->",hit.triangles[:,0],hit.triangles_cross)/6)) if len(hit.faces) else 0


def check(folder,d):
    if d["kind"]!="mini_shelf":
        return {}
    bodies = fitted(folder,d)
    results = {}
    for (k,a),(l,b) in combinations(bodies.items(),2):
        results[f"{k}/{l}"] = interference(a,b)
    for z in range(1,13):
        lifted = bodies["nut"].copy().apply_translation([0,0,z])
        results[f"nut insertion {z}"] = interference(lifted,bodies["shelf"])
    for k,v in results.items():
        if v>.0002:
            raise ValueError((folder.name,k,v))
    for side in ("left","right"):
        assert np.isclose(bodies[side].bounds[1,1],37,atol=.001)
    assert np.allclose(bodies["shelf"].extents,[104,74,18])
    return results
