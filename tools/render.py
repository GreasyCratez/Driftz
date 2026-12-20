import sys, pathlib
base=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from studio import *
from layout import *
scene.cycles.samples=64
a=math.radians(15)
bpy.ops.object.camera_add(location=(0,-20*math.sin(a),20*math.cos(a)),rotation=(a,0,0))
cam=scene.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=12.8
def loc(x,y,z=0):
    return ((x-640)/100,(314-y)/100/math.cos(a),z)
pink=material("Rose enamel",srgb((237,150,169)),rough=.44,coat=.11)
dark=material("Plum anodised",srgb((44,31,43)),.45,.47)
black=material("Bakelite",(.008,.007,.01),.12,.33,.17)
ivory=material("Bone",(.84,.78,.66),.2,.34)
silver=material("Nickel",(.78,.73,.68),.98,.19)
matte=material("Alloy",(.49,.46,.44),.88,.31)
box('Enclosure',loc(640,180,-.25),(12.06,3.34,.50),pink,.065)
box('Seam',loc(640,180,-.49),(12,3.30,.06),black,.026)
box('Console',loc(640,492,-.1),(12.06,2.38,.20),dark,.055)
for x in [58,1222]:
    for y in [39,319,396,587]:
        cyl('Screw',loc(x,y,.004),.061,.02,matte,bevel=.008)
        box('Slot',loc(x,y,.015),(.082,.012,.004),black,.001).rotation_euler.z=x+y
for i,(x,y,r) in knobs.items():
    r/=100
    h=.46 if i==4 else .34
    X,Y,_=loc(x,y+h*26)
    cyl('Foot',(X,Y,.04),r*1.09,.08,black)
    fluted('Grip',X,Y,.065,r,h-.08,44,.055,black,.005)
    cyl('Lip',(X,Y,h-.025),r*.965,.05,black,bevel=.021)
    cyl('Cap',(X,Y,h),r*.706,.016,black if i in [0,1,4] else ivory,bevel=.007)
for x in feet.values():
    X,Y,_=loc(x,300)
    for z,r,h,mt,n in [(.013,.307,.026,black,96),(.035,.294,.03,matte,96),(.082,.274,.081,silver,6),(.144,.155,.09,black,96),(.21,.208,.105,silver,96),(.266,.171,.01,matte,96)]:
        cyl('Stomp',(X,Y,z),r,h,mt,n=n,bevel=min(.013,h*.4))
scene.render.filepath=str(base/'chassis/plate.png')
bpy.ops.render.render(write_still=True)
