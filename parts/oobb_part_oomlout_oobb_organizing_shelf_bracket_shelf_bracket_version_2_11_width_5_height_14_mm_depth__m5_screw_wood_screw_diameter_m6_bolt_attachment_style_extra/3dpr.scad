width = 11;
height = 5;
depth = 14;
mount = "m6";
wall = "m5_screw_wood";
bores = [[-60, 20], [-45, 16], [-30, 16], [-15, 16], [0, 20], [15, 16], [30, 16], [45, 80], [60, 80], [75, 80]];
bed = true;

// Coordinates in mm. Wall at negative X, shelf at positive Y.
$fn = 50;
x = (width-1)*7.5;
y = (height-1)*7.5;
side = mount=="left" || mount=="right";

module slab(w,h) {
    hull() for (a=[-1,1],b=[-1,1])
        translate([a*(w/2-5),b*(h/2-5),0]) cylinder(h=depth,r=5);
}
module countersink(radius,mouth,seat) {
    translate([0,0,-14]) cylinder(h=14,r=radius);
    translate([0,0,-seat]) cylinder(h=seat,r1=radius,r2=mouth);
    cylinder(h=250,r=mouth);
}
module bracket() {
    difference() {
        union() {
            translate([0,y+(side ? 9 : 0),0]) slab(width*15-1,side ? 32 : 14);
            translate([-x,0,0]) slab(14,height*15-1);
            rotate([0,0,atan(y/x)]) slab(2*sqrt(x*x+y*y)+9,14);
            if(mount=="m6") translate([x-15,y-7.5,0]) slab(44,29);
        }
        for(v=[-y,y-15]) translate([7-x,v,depth/2]) rotate([0,90,0])
            if(wall=="m3") countersink(1.8,3.6,1.9);
            else countersink(2.75,5.5,4.2);
        if(side) {
            translate([0.5-width*7.5,y+7.5,mount=="left" ? 0 : 3])
                cube([width*15-1,18,depth-3]);
            for(u=[15-x,x-15])
                translate([u,y+16.5,mount=="left" ? depth : 0])
                    rotate([0,mount=="left" ? 0 : 180,0]) countersink(2.375,4.5,4.2);
        } else if(mount=="m6") {
            for(b=bores) translate([b[0],y+7.5,depth/2])
                rotate([0,90,-90]) cylinder(h=b[1],r=3.25);
        } else {
            for(u=[15-x,x-15]) translate([u,y-6.5,depth/2])
                rotate([0,90,-90]) countersink(2.375,4.5,4.2);
        }
    }
}
if (bed && mount=="left") translate([0,0,depth]) rotate([0,180,0]) bracket();
else bracket();
