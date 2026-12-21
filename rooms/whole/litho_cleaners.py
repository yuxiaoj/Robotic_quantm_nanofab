"""Stainless sonicator tanks with removable baskets and live membrane panels."""
from math import cos, exp, pi, sin
from pathlib import Path

import numpy as np

from ..decals import decal
from ..fabrication_pen import handwrite
from .litho_props import (FRONT, SIDE, basin, bend, drawn_shell, hinge, print_label,
                          ribbed, slide, specks, swatch)

KEYS = ("up","down","heat","add_time","less_time","run")
COLUMNS = {"bath":(-.296,.002), "creworks":(-.137,.162)}


def bath(r,name,pos,size,lid=False,yaw=0.):
    """A double-walled tank and removable open-topped mesh basket."""
    w,d,h=size
    b=r.body(name,pos,yaw)
    mat="hood_enamel" if lid else name+"_case"
    if not lid:
        r.material(mat,"bdbbc0",.973,.193,"brushed")
    t=.026 if lid else .017
    for s in (-1,1):
        for y in (-d*.4,d*.4):
            b.cyl((w*s*.421,y,.008),.015,.016,"rubber",.0016)
    b.box((0,0,h*.242),(w-2*t,d-2*t,.426*h),mat,.0022)
    low=.038*h
    for s in (-1,1):
        span=h-.0018-low
        b.box((s*(w-t)/2,0,low+span/2),(t,d-2*t,span),mat,.00076)
        b.box((0,s*(d-t)/2,low+span/2),(w,t,span),mat,.0012)
        side_vents(b,s,w,d,h)
    basin(b,(0,0,.455*h),(w-2*t,d-2*t,.545*h),None,.002,0.)
    formed_pan(b,w,d,h,t)
    if lid:
        u=r.body(name+"_lid",b.point((0,0,h+.00024)),mass=.419)
        u.box((0,0,.0037),(w-.011,d-.012,.0074),"stainless",.0033)
        bend(u,[(-.051,0,.006),(-.051,0,.037),(-.044,0,.042),
                (.044,0,.042),(.051,0,.037),(.051,0,.006)],.0036,"steel",collide=True)
        print_label(r,u,"bath_reg",(0,-.05,.00749),.126,.017,0)
        u.cyl((-.103,-.046,.013),.009,.011,"red",.0017)
        front=-d/2
        b.box((0,front,h*.602),(.184,.008,.071),"shell",.0038,collide=False)
        print_label(r,b,"branson",(0,front-.00409,h*.602),.179,.065,rough=.388)
        b.box((0,front,h*.902),(.184,.005,.014),"black",.0012,collide=False)
        b.text("WARNING   •   TURN OFF BEFORE DRAINING",
               (0,front-.00262,h*.902),.0054,"paper",FRONT)
        for i in range(3):
            b.box((0,front-.0002,h*.782+i*.0054),(.232,.0027,.0028),"cap_white",.00068,collide=False)
        for x in np.linspace(-.086,.086,33):
            b.box((x,front-.00008,.084),(.0022,.00031,.0097),"black",.00015,collide=False)
        b.box((0,-d/2,.042),(.147,.004,.041),"charcoal",.0036,collide=False)
        toggle=r.body("branson_switch",(-.037,-d/2-.003,.041),(.21,0,0),mass=.009,parent=b.name,
                      joint=hinge((-1,0,0),(0.,.42),.00014,.0024))
        toggle.box((0,0,0),(.019,.014,.021),"plastic",.0014)
        ribbed(b,(.037,-d/2-.006,.041),.014,.014,"shell",FRONT)
    else:
        basket(r,name+"_basket",b.point((0,0,.455*h+.0022)),(w-2*t-.024,d-2*t-.024,.384*h),yaw)
        panel(r,b,w,d,h)
    return b


def formed_pan(b,w,d,h,t):
    """Deep-drawn bath with a rolled flange and rounded inner corners."""
    floor=.455*h+.002
    rows=((-.001,h-.003,.007),(-.001,h-.0011,.0075),
          (.0004,h,.008),(.0032,h,.009),(t-.003,h,.019),
          (t,h-.0012,.019),(t+.002,h-.0044,.019),
          (t+.002,h-.009,.019),(t+.002,floor+.018,.019),
          (t+.002,floor+.006,.019),(t+.0034,floor+.002,.018),
          (t+.006,floor+.00056,.016),(t+.011,floor,.014),(t+.014,floor,.013))
    drawn_shell(b,w,d,rows,"stainless",bottom=False)
    # The lid and other loose items bear on the turned flange.
    for s in (-1,1):
        b.box((s*(w-t)/2,0,h-.001),(t,d,.002),None)
        b.box((0,s*(d-t)/2,h-.001),(w-2*t,t,.002),None)


def side_vents(b,side,width,depth,height):
    """Stamped louvers and the recessed handhold on the short sides."""
    x=side*width/2
    for dy in (-depth*.225,depth*.225):
        for i in range(4):
            z=height*(.305-i*.049)
            b.rod((x,dy-.019,z),(x,dy+.019,z),.0039,"stainless",False,16)
            for y in (dy-.019,dy+.019):
                b.sphere((x,y,z),.0039,"stainless",collide=False)
            b.rod((x+side*.002,dy-.018,z-.0026),
                  (x+side*.002,dy+.018,z-.0026),.0014,"anodized",False)
    z=height*.57
    for offset,rad,mat in ((.001,.0185,"stainless"),(.0021,.0106,"black")):
        b.box((x+offset*side,0,z),(.002,.052,2*rad),mat,.0005,collide=False)
        for y in (-.026,.026):
            b.cyl((x+offset*side,y,z),rad,.00204,mat,.00071,SIDE,False)
    b.rod((x+side*.0032,-.027,z-.009),(x+side*.0032,.027,z-.009),.00154,"chrome",False)
    for y in (-.041,.041):
        b.sphere((x+.002*side,y,z),.0023,"steel",collide=False)
        b.cyl((x+.004*side,y,z),.00076,.00064,"anodized",rot=SIDE,collide=False,n=8)


def tank_labels(r, b, w, y, h):
    small = b.name == "bath"
    width, height, center = (.077, .049, .767) if small else (.068, .034, .90)

    def warning(u, v):
        peel = max(0., (u+v-.78)/.22)**2
        lift = (.0082 if small else .0029)*peel
        crease = exp(-((u+.33-.093*v)/.036)**2)
        return (-.361*w+width*u-.32*lift, y-.00023-lift-.00063*crease,
                center*h+height*v+.002*u-.52*lift)

    decal(r, b, "litho_bath_warning", warning, cols=41, rows=19, rough=.294)
    if not small:
        return

    # One strip of tape at the top. The bare lower corners pull away from
    # the warm steel, casting a thin shadow behind the handwritten reminder.
    def page(u, v, ink=0.):
        free = (.5-v)**2
        lift = free*(.00165+.00113*sin(10*u+3*v)+.0049*abs(2*u)**5)
        return (.002+.107*u+.0039*v, y-.00038-lift-ink,
                .166+.091*v-.0046*u+.135*lift)

    def tape(u, v):
        tear = sin(v*98.+u*7)*abs(2*u)**13
        return (.001+.081*u+.00086*tear, y-.00067-.00013*cos(u*26+v*4),
                .211+.011*v-.00167*u)

    swatch(b, "paper", page, 33, 18)
    swatch(b, "aged_label", tape, 24, 47)
    for i, line in enumerate(("RETURN", "TO", "DSK LAB")):
        handwrite(b, line, .0109, "char", lambda x, z: page(
            (x-.009)/.107, (z+.025-i*.017)/.091, .000115), tilt=-.041)


def panel(r,b,w,d,h):
    """Paired set/actual and minutes/seconds displays with spring-return keys."""
    name=b.name
    small=name=="bath"
    px,pz,cz=(.206,.092,.067) if small else (.246,.104,.077)
    y=-d*.5
    tank_labels(r,b,w,y,h)
    if small:
        specks(b,(-.117,.042),(.081,.044),lambda u,v:(u,y-.00016,v),213,15,
               ("oil","aged_label","char"),.00026,keep=lambda x,z,t:abs(x)<w/2 and .019<z<.112)
    b.box((0,y,cz),(px+.002,.003,pz+.002),"black",.001)
    print_label(r,b,"bath_panel" if small else name,(0,y-.00159,cz),px,pz,rough=.214)
    heat,timer=COLUMNS[name]
    for i,token in enumerate(KEYS):
        x=(heat if i<3 else timer)+(-.052,.052,0.)[i%3]
        dz=(-.11,-.11,-.292)[i%3]
        key=r.body(name+"_"+token,(x*px,y-.0025,cz+dz*pz),parent=name,
                   mass=.0038,joint={**slide((0,1,0),(0.,.0013),.27,.006),"stiffness":252.})
        key.box((0,0,0),(.052*px,.0026,.047*px),"crimson" if small else "paper",.0012)
        key.cyl((0,-.00132,0),.018*px,.00006,"black",rot=FRONT,collide=False)
        if i%3==2:
            a=np.linspace(.45,2*pi-.45,13)
            bend(key,[(.0021*np.sin(t),-.00135,.0021*np.cos(t)) for t in a],.000235,"white",6,2)
            key.rod((0,-.00135,0),(0,-.00135,.0028),.00024,"white",False,6)
        else:
            z=.00196 if i%3==0 else -.00196
            arrow=[(.00014,-.00139,z),(-.00014,-.00139,z),
                   (-.0026,-.00139,-.81*z),(.0026,-.00139,-.81*z)]
            key.mesh(arrow,[(0,1,2,3)],"paper")
    for x,suffix,n in ((heat-.043,"target",2),(heat+.043,"sensor",2),(timer,"remaining",4)):
        b.text("8"*n,(x*px,y-.00163,cz+.136*pz),px*.058,"segment_mask",FRONT,font="mono")
        b.text(name+"_"+suffix,(x*px,y-.00169,cz+.136*pz),px*.058,
               "bath_digits",FRONT,font="mono",live=True)
    for x,token in ((heat+.115,"heat"),(timer-.115,"run")):
        led=r.material(name+"_"+token+"_led","ab1d20",rough=.31,style="flat",emission=0.)
        b.sphere((x*px,y-.00164,cz+.074*pz),(.0013,.00018,.0013),led,collide=False)


def basket(r,name,pos,size,yaw):
    w,d,h=size
    a,b=w/2,d/2
    k=r.body(name,pos,yaw,mass=w*d*2.75)
    basin(k,(0,0,0),(w,d,h),None,t=.002,rim=0.)
    for z in (.002,h-.004):
        for s in (-1,1):
            k.rod((-a,b*s,z),(a,b*s,z),.0023,"steel",False)
            k.rod((a*s,-b,z),(a*s,b,z),.0023,"steel",False)
    for x in np.linspace(-a,a,round(w/.009)):
        k.rod((x,-b,.0012),(x,b,.0012),.0007,"stainless",False,8)
        for side in (-1,1):
            k.rod((x,side*b,.002),(x,side*b,h-.004),.0007,"stainless",False,8)
    for y in np.linspace(-b,b,round(d/.009)):
        k.rod((-a,y,.0018),(a,y,.0018),.0007,"stainless",False,8)
        for side in (-1,1):
            k.rod((side*a,y,.002),(side*a,y,h-.004),.0007,"stainless",False,8)
    for x in (-a+.007,a-.007):
        bend(k,[(x,-.039,h-.019),(x,-.039,h+.023),(x,-.031,h+.028),
                (x,.033,h+.028),(x,.039,h+.024),(x,.039,h-.019)],.0024,"chrome",collide=True)
        for y in (-.039,.039):
            k.box((x+np.sign(x)*.0035,y,h-.006),(.008,.015,.012),
                  "stainless",.0011,collide=False)
    return k


def numeral_font():
    """Pack a matching face for the inactive LED mask and live digits."""
    import bpy
    if bpy.data.objects["Inscription · bath_sensor"].data.font.name=="Lab Numerals":
        return
    path=Path(__file__).with_name("litho_textures")/"digits.ttf"
    font=bpy.data.fonts.load(str(path),check_existing=True)
    font.name="Lab Numerals"
    if not font.packed_file:
        font.pack()
    for name in ("bath","creworks","corning"):
        for obj in bpy.data.objects["room/"+name].children:
            if (obj.type=="FONT" and obj.data.font!=font and obj.active_material.name in
                    ("Room · bath_digits","Room · segment_mask","Room · monitor_led")):
                obj.data.font=font
                obj.data.size*=.495


def case_finish(materials):
    """Thin scratched stainless on the small bath, embossed steel on the large one."""
    for name,low,high in (("bath_case",.047,.215),("creworks_case",.089,.225)):
        tree=materials[name].node_tree
        nodes,link=tree.nodes,tree.links.new
        nodes["Noise Texture.001"].inputs["Scale"].default_value=26.
        nodes["Bump"].inputs["Distance"].default_value=.0000031
        nodes["Map Range"].inputs["To Min"].default_value=low
        nodes["Map Range"].inputs["To Max"].default_value=high
    # Crosshatched calender finish on the large cleaner. The grain inside
    # each 3 mm cell has a different specular response from its neighbors.
    tree=materials["creworks_case"].node_tree
    nodes,link=tree.nodes,tree.links.new
    check=nodes.new("ShaderNodeTexChecker")
    check.location=(-201,-473)
    pitch = .003
    coords = nodes["Texture Coordinate"].outputs["Object"]
    check.inputs["Scale"].default_value=1./pitch
    link(coords,check.inputs["Vector"])
    response=nodes.new("ShaderNodeMath")
    response.location=(54,-42)
    response.operation="MULTIPLY_ADD"
    response.inputs[1].default_value=.047
    link(check.outputs["Fac"],response.inputs[0])
    link(nodes["Map Range"].outputs[0],response.inputs[2])
    bsdf=nodes["Principled BSDF"].inputs
    bsdf["Metallic"].default_value=.838
    link(response.outputs[0],bsdf["Roughness"])
    # Each shallow embossing catches a glint on the lip facing the light.
    # Cosines have zero slope at the edges of the tool marks.
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 2*pi/pitch
    link(coords,scale.inputs[0])
    cells = nodes.new("ShaderNodeVectorMath")
    cells.operation = "COSINE"
    link(scale.outputs[0],cells.inputs[0])
    height = nodes.new("ShaderNodeVectorMath")
    height.operation = "DOT_PRODUCT"
    height.inputs[1].default_value = (.21,.21,.29)
    link(cells.outputs[0],height.inputs[0])
    emboss = nodes.new("ShaderNodeBump")
    emboss.inputs["Distance"].default_value = .000036
    link(height.outputs["Value"],emboss.inputs["Height"])
    link(nodes["Bump"].outputs[0],emboss.inputs["Normal"])
    link(emboss.outputs[0],bsdf["Normal"])
    for i,node in enumerate((scale,cells,height,emboss)):
        node.location = (-640+200*i,1000)
