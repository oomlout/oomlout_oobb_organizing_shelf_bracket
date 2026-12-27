"""Arrange this project in millimetres. The studio supplies the Blender primitives."""
PART = ROOT / "parts" / "oobb_part_oomlout_oobb_organizing_shelf_bracket_mini_shelf_5_width_7_height_18_mm_depth_m3_wall_extra"


def arrange(**kwargs):
    bench(262,-80,pad=False)
    box("Wall","white",(0,44,-5),(550,14,320))
    for key in ("left","right","shelf"):mesh(ROOT/"build/showcase"/(key+".stl"))
    for s in (-1,1):
        for y in (-15,15):hardware("cs16",(s*55,y,0),(0,s*90,0),"black")
    for x in (-21,20):
        disc("Parts pot","dark",(x,0,25),17,32,bevel=1)
        disc("Lid","nickel",(x,0,41),17.6,4,bevel=.9)
        box("Label","paper",(x,-16.7,25),(15,.6,11),.2)
    camera(224,(0,0,-3),(.78,-1.5,.58))
