"""Measure the original OOLC panel in mm. No kerf or stock thickness is assumed."""
from collections import Counter
import csv
import math

import ezdxf
from ezdxf import bbox
import pymupdf
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4,landscape
from reportlab.pdfgen.canvas import Canvas

from catalogue import ROOT
from working_populate import bores

LASER = "oolc_production/oolc_1_oomlout_oobb_organizing_shelf_bracket_shelf_67_12"


def measure(path):
    doc = ezdxf.readfile(str(path))
    if doc.units!=5:
        raise ValueError("Expected centimetres in the original DXF")
    space = doc.modelspace()
    limits = bbox.extents(space)
    if not (math.isclose(limits.size.x*10,1004) and math.isclose(limits.size.y*10,179)):
        raise ValueError(limits)
    holes = []
    for e in space.query("ELLIPSE"):
        if not math.isclose(e.dxf.ratio,1,abs_tol=.001) or abs(e.dxf.end_param-e.dxf.start_param-2*math.pi)>.001:
            raise ValueError(e)
        delta = (e.dxf.center-limits.extmin)*10
        holes.append((round(delta.x,2),round(delta.y,2),round(e.dxf.major_axis.magnitude*20,2)))
    if Counter(d for x,y,d in holes)!={6:804,3:1514}:
        raise ValueError("Panel hole counts changed")
    required = {(7+15*i,7+15*j) for i in range(67) for j in range(12)}
    if {(x,y) for x,y,d in holes if d==6}!=required:
        raise ValueError("Check the 67 x 12 grid")
    return sorted(holes,key=lambda r:(r[1],r[0]))


def offsets(width):
    return [x+(15*width-1)/2 for x,h in bores(dict(width=width,mount="m6"))]


def main():
    holes = measure(ROOT/LASER/"working.dxf")
    if measure(ROOT/"source_files/oolc_1.dxf")!=holes:
        raise ValueError("The source and production drilling grids differ")
    target = ROOT/"output/panel"
    target.mkdir(parents=True,exist_ok=True)
    with (target/"holes.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(("from_left_mm","from_bottom_mm","diameter_mm"))
        writer.writerows(holes)
    path = target/"panel.pdf"
    pdf = Canvas(str(path),pagesize=landscape(A4),invariant=True)
    pdf.setTitle("Shelf panel | Drawing reference")
    ink,teal = HexColor("#172B30"),HexColor("#00777C")

    def text(x,y,value,size=11,bold=False):
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica",size)
        pdf.setFillColor(ink)
        pdf.drawString(x,y,value)

    text(38,541,"Perforated shelf panel",25,True)
    text(38,514,"67 x 12 grid    /    1,004 x 179 mm    /    Original DXF units are centimetres",13)
    text(646,547,"REFERENCE ONLY",12,True)
    text(646,529,"Do not cut from this page.",11)
    scale = .755
    pdf.setLineWidth(.7)
    pdf.setStrokeColor(ink)
    pdf.roundRect(40,330,1004*scale,179*scale,4,stroke=1,fill=0)
    for x,y,d in holes:
        pdf.setFillColor(teal if d==6 else ink)
        pdf.circle(40+x*scale,330+y*scale,d*.5*scale,fill=1,stroke=0)
    text(40,308,"Hole map only. CSV origin is the lower left of the outline bounds. Lettering omitted.",10)
    text(40,268,"M6 rail positions",16,True)
    text(40,246,"With the back edge flush, these hole axes coincide with the 6 mm grid. Numbers give distance from the back in mm.")
    for j,w in enumerate((5,10,11)):
        positions = offsets(w)
        assert set(positions).issubset({y for x,y,d in holes if d==6})
        y = 211-30*j
        text(40,y,f"{w} wide",11,True)
        for i in range(12):
            at = 7+15*i
            pdf.setFillColor(teal)
            pdf.setStrokeColor(teal)
            pdf.circle(135+i*55,y+4,5,fill=int(at in positions))
            text(144+i*55,y,str(at),10)
    text(40,112,"Filled circles mark the rail holes. On the short arm the first hole is blind. Check access under the brace.",10)
    text(40,79,"804 holes at 6 mm    /    1,514 holes at 3 mm    /    15 mm main pitch    /    First main centre 7 mm from each edge",11,True)
    text(40,54,"Use the original production drawing. Verify stock, process, kerf and fastener clearance with a sample before cutting.",10)
    pdf.save()
    with pymupdf.open(path) as doc:
        doc[0].get_pixmap(matrix=pymupdf.Matrix(1.6,1.6)).save(target/"panel.png")


if __name__=="__main__":
    main()
