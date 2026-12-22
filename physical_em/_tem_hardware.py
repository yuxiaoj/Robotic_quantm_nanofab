"""Machined TEM fixtures, loose holders and the double-tilt flex cable."""
from math import cos, pi, sin, tan
from xml.etree.ElementTree import SubElement

import numpy as np
from scipy.spatial.transform import Rotation

from mobile_lab.native import install, numbers
from furnished_lab.workstations import add_body
from rooms.props import FRONT, screw
from rooms.scene import Room

SOCKET = np.array([-.0015, .045, 1.423])  # Front of an inserted D-sub shell
PLUG_REST = np.array([-.105, .158, 1.423])
KEY = -2*pi/3                             # Five o'clock from the knob
BORE = .00872
LIFT = .00355
GUIDE = dict(solref=".002 1", solimp=".999 .9998 .00008",
             priority="2", condim="3", friction=".095 .001 .00005")
GRIP = dict(solref=".005 1", solimp=".998 .999 .0002",
            priority="1", condim="6", friction=".78 .002 .0001")
PANEL = dict(solref=".004 1", solimp=".98 .995 .0005",
             condim="4", friction=".65 .001 .0001")


def geom(body, name, shape, pos, size, material=None, contact=None, **attrs):
    """One physical surface, a visual detail, or an invisible contact skin."""
    if contact:
        attrs.update(contact)
        attrs.setdefault("contype","1")
        attrs.setdefault("conaffinity","3")
    else:
        attrs.update(contype="0",conaffinity="0")
    if material:
        attrs["material"]="tem/"+material
    attrs["group"]="3" if material is None else "0" if contact else "2"
    if size:
        attrs["size"]=numbers(size)
    return SubElement(body,"geom",name=body.get("name")+"/"+name, type=shape,
                      pos=numbers(pos),density="0",**attrs)


def bolt(body, name, x, y, z, radius):
    geom(body,name,"cylinder",(x,y,z),(radius,.0008),"steel",zaxis="1 0 0")
    geom(body,name+"_socket","cylinder",(x-.0008,y,z),(radius*.45,.0001),
         "dsteel",zaxis="1 0 0")


def door(root,cabinet,leaf):
    # Closed: hinge is ahead of the fascia and the panel clears the rebate
    # by 2 mm. Both posts and the connecting rail can be held or pushed.
    geom(leaf,"escutcheon","box",(-.013,-.625,1.18),(.001,.091,.021),"black")
    for i,y in enumerate((-.691,-.559)):
        geom(leaf,f"post_{i}","cylinder",(-.051,y,1.18),(.010,.039),"steel",PANEL,zaxis="1 0 0")
        geom(leaf,f"foot_{i}","cylinder",(-.015,y,1.18),(.015,.0014),"dsteel",zaxis="1 0 0")
        bolt(leaf,f"fastener_{i}",-.099,y,1.18,.0038)
    geom(leaf,"pull","capsule",(-.090,-.625,1.18),(.0095,.066),"steel",GRIP,zaxis="0 1 0")
    geom(leaf,"sleeve","cylinder",(-.090,-.625,1.18),(.010,.048),"dsteel",GRIP,zaxis="0 1 0")
    # Edge trims and screw heads are inset from the swept perimeter.
    for i,y in enumerate((-.746,-.014)):
        geom(leaf,f"edge_{i}","box",(-.0122,y,1.55),(.0005,.002,.529),"dsteel")
        for k,z in enumerate((1.044,2.056)):
            bolt(leaf,f"corner_{i}_{k}",-.0126,y,z,.003)
    for side in (-1,1):
        for j,height in enumerate((.37,.70,1.04,1.76,2.47)):
            bolt(cabinet,f"frame_{side}_{j}",-.4803,.852*side,height,.0041)
    for j,z in enumerate((1.145,1.955)):
        geom(leaf,f"pivot_{j}","cylinder",(0,0,z),(.0091,.044),"steel",PANEL)
        geom(cabinet,f"plate_{j}","box",(-.4804,.406,z),(.0004,.026,.041),"steel")
        geom(leaf,f"gusset_{j}","box",(-.0122,-.028,z),(.0006,.021,.038),"steel")
        for k,dz in enumerate((-.029,.029)):
            geom(leaf,f"knuckle_{j}_{k}","cylinder",(0,0,z+dz),(.0092,.0014),"black")
            bolt(cabinet,f"pivot_anchor_{j}_{k}",-.481,.42,z+dz,.004)
            bolt(leaf,f"pivot_leaf_{j}_{k}",-.0136,-.041,z+dz,.004)
    fascia(root,cabinet)


def fascia(root,cabinet):
    """Equipment identification, service lamps and the existing isolation lever."""
    r = Room("TEM front panel")
    b = r.body("em/plate",(-.48,-.612,1.826),-pi/2)
    b.box((0,-.004,0),(.296,.009,.125),"steel",.003)
    b.box((0,-.009,0),(.290,.002,.118),"charcoal",.001)
    b.box((-.115,-.0104,.022),(.006,.001,.035),"ledblue",collide=False)
    b.text("TEAM 0.5",(-.019,-.0103,.022),.026,"white",FRONT,font="bold")
    b.text("TRANSMISSION ELECTRON MICROSCOPE",(0,-.0103,-.016),.0092,"white",FRONT)
    for x in (-.136,.136):
        for z in (-.052,.052):
            screw(b,(x,-.0101,z),direction=-1)
    for i,label in enumerate(("CONTROL","COLUMN","HV")):
        x = i*.09-.115
        b.cyl((x,-.0103,-.041),.004,.0018,"black",.0004,FRONT,False)
        b.cyl((x,-.0112,-.041),.0029,.0014,"ledgreen" if i<2 else "anodized",
              .0004,FRONT,False)
        b.text(label,(x+.028,-.0102,-.041),.0068,"white",FRONT,font="bold")
    add_body(root,b,r.materials,parent=cabinet)
    b = r.body("em/isolation",(-.48,-.47,.960),-pi/2)
    b.box((0,-.001,-.005),(.083,.003,.073),"charcoal",.001)
    b.cyl((0,-.005,0),.019,.007,"steel",.001,FRONT)
    b.cyl((0,-.012,0),.013,.009,"black",.001,FRONT)
    b.text("ISOLATOR",(0,-.0028,.024),.0062,"white",FRONT)
    add_body(root,b,r.materials,parent=cabinet)
    geom(cabinet,"spindle","cylinder",(-.502,-.470,.960),(.007,.022),contact=PANEL,zaxis="1 0 0")
    geom(cabinet,"lever","box",(-.510,-.470,.948),(.004,.006,.018),contact=PANEL)


def channel(root,base,name,x0,x1,apothem,outer,opening=None,material="dsteel"):
    """24 convex sectors with the bore, slot and bayonet cutouts left open.

    Each inner chord is tangent to the bore. On the slot sectors only
    the outer part of the wall remains. The angular spacing is 15°.
    """
    pitch=pi/12
    shapes={}
    for k in range(24):
        angle = (k-11.5)*pitch
        slot = opening is not None and opening[0] < angle < opening[1]
        if slot not in shapes:
            key = "tem/"+name+("_key" if slot else "_wall")
            vertices=[]
            for end,inner in zip((x0,x1),apothem):
                for radial in (max(inner,.012) if slot else inner, outer):
                    for sign in (-1,1):
                        vertices.extend((end,radial,sign*radial*tan(pitch/2)))
            SubElement(root.find("asset"),"mesh",name=key,vertex=numbers(vertices))
            shapes[slot]=key
        orientation=numbers((cos((KEY+angle)/2),sin((KEY+angle)/2),0,0))
        geom(base,f"{name}_{k}","mesh",(0.,0.,1.50),None,material,GUIDE,
             mesh=shapes[slot],quat=orientation)


def port(root,base,loaded=False,interlock=True):
    # The pin center tracks x = holder travel - 124 mm. At the
    # circumferential groove it can traverse an arc through 120°.
    entry=(-pi/12,pi/12)
    exit=(KEY-pi/12,KEY+pi/12)
    wall=(BORE,BORE)
    channel(root,base,"lip",-.006,0.,(.0126,BORE),.0205,entry,"steel")
    channel(root,base,"entry",0.,.0379,wall,.020,entry)
    channel(root,base,"turn",.0379,.0445,wall,.016,(exit[0],entry[1]))
    channel(root,base,"exit",.0445,.0914,wall,.016,exit)
    channel(root,base,"inner",.0914,.206,wall,.016)
    geom(base,"liner_end","cylinder",(.209,0,1.50),(.014,.003),
         "dsteel",GUIDE,zaxis="1 0 0")
    # Match the original circular stage and its recessed violet flange.
    channel(root,base,"stage_face",0.,.074,(.050,.050),.1046,material=None)
    channel(root,base,"flange",.009,.074,(.016,.016),.050,material=None)
    geom(base,"bracket","box",(.039,-.085,1.355),(.035,.065,.100),contact=PANEL)
    hose = [(.020,-.073,1.299), (-.007,-.097,1.391), (-.013,-.106,1.476),
            (-.012,-.099,1.535), (.012,-.064,1.598), (.047,-.032,1.634)]
    for i,(a,b) in enumerate(zip(hose,hose[1:])):
        delta = np.subtract(b,a)
        geom(base,f"bellows_{i}","capsule",a+delta/2,(.014,np.linalg.norm(delta)/2),
             contact=PANEL,zaxis=numbers(delta))
    for i in range(12):
        a=KEY+i*pi/6.
        radius=.017
        mark="orange" if i==0 else "gold" if i==8 else "dsteel"
        geom(base,f"index_{i}","box",(-.0061,radius*cos(a),1.50+radius*sin(a)),
             (.00014,.0021 if i in (0,8) else .00115,.00050),mark,euler=numbers([a,0,0]))
    for k in range(6):
        a=2*pi*k/6+pi/6
        bolt(base,f"stage_{k}",.0084,.042*cos(a),1.50+.042*sin(a),.0028)
    socket(base,loaded)
    if interlock:
        keeper(root,base)


def keeper(root,base):
    """The airlock blocks the guide pin's turn using a retractable pawl.

    The keeper slides outward through the liner under valve power.
    Contact masks restrict it to the protruding key inside the bore.
    """
    angle = KEY - pi/9
    direction = np.array([0,cos(angle),sin(angle)])
    centre = np.array([.0412,0,1.50]) + direction*.01032
    stop = SubElement(base,"body",name="tem/interlock",pos=numbers(centre))
    SubElement(stop,"joint",name="tem/valve",type="slide",axis=numbers(direction),
               range=numbers([0,LIFT]),damping="8")
    SubElement(stop,"inertial",mass=".024",pos="0 0 0",diaginertia="2e-7 2e-7 2e-7")
    geom(stop,"pawl","box",(0,0,0),(.00329,.0016,.0010),"steel",
         dict(GUIDE,contype="16",conaffinity="32"),euler=numbers([angle,0,0]))
    SubElement(root.find("actuator"),"position",name="tem/keeper",joint="tem/valve",
               kp="12500",kv="18",ctrlrange=numbers([0,LIFT]),forcerange="-12 12")


def tube(base,side,name,x0,x1,r):
    # Radial slabs also restrain a rod through a wall when a user applies
    # sideways force to an exposed knob.
    wall = .0018
    mid = r+wall/2
    for k in range(16):
        a = k*pi/8
        geom(base,f"{side}_{name}_{k}","box",((x0+x1)/2,side*.07+mid*cos(a),.058+mid*sin(a)),
             ((x1-x0)/2,wall/2,(r+wall)*tan(pi/16)),contact=GUIDE,euler=numbers((a,0,0)))


def stand(root,base):
    for side in (-1,1):
        tube(base,side,"tube",-.1992,-.062,.01195)
        tube(base,side,"bush",-.062,-.046,.0081)
        for k,x in enumerate((-.18,-.098)):
            geom(base,f"pedestal_{side}_{k}","box",(x,.07*side,.034),
                 (.009,.013,.010),contact=PANEL)


def rest(root,base,position):
    """Two unlatched saddle bearings next to the port. The knob is exposed."""
    x,y,z=position
    geom(base,"rest","box",(x-.091,y,z-.056),(.119,.018,.0045),
         "alu",PANEL)
    geom(base,"anchor","box",(-.006,y,z-.079),(.010,.016,.020),"dsteel",PANEL)
    for sign in (-1,1):
        bolt(base,f"rest_anchor_{sign}",-.017,y+sign*.010,z-.083,.003)
    # The tip saddle clears the proud seal at x=-.0522.
    for i,(offset,r) in enumerate(((-.188,.0082),(-.057,.0072))):
        head=z-r*2**.5
        geom(base,f"stem_{i}","box",(x+offset,y,(head-.005+z-.052)/2),
             (.004,.006,(head-.005-z+.052)/2),"steel",PANEL)
        for side in (-1,1):
            geom(base,f"saddle_{i}_{side}","box",(x+offset,y+side*.007,head+.004),
                 (.004,.009,.0021),"black",GRIP,euler=numbers((side*pi/4,0,0)))


def holder(root,kind,pos,yaw=0.,roll=0.):
    install(root,"tem_"+kind+"_holder",pos,prefix=kind+"/",yaw=yaw)
    body=root.find(f"worldbody/body[@name='{kind}/holder']")
    if roll:
        body.set("quat",numbers((cos(roll/2),sin(roll/2),0,0)))
    SubElement(body,"freejoint",name=kind+"/holder")
    # 029 estimates for the loaded holder, with the knob's mass included.
    com, moment = (-.16935,.00096) if kind=="st" else (-.17105,.0009)
    SubElement(body,"inertial",mass=".280",pos=numbers((com,0,0)),
               diaginertia=numbers((.000028,moment,moment)))
    for label,x0,x1,r in [
        ("knob",-.2252,-.2092,.020), ("neck",-.2092,-.1992,.012),
        ("barrel",-.1992,-.135,.0082),("shaft",-.135,-.062,.0056),
        ("bearer",-.062,-.044,.0072),("seal",-.0522,-.0502,.0079),
        ("tip_root",-.044,-.021,.0036),
    ]:
        geom(body,label,"cylinder",((x0+x1)/2,0,0),(r,(x1-x0)/2),contact=GRIP,zaxis="1 0 0")
    # Centering collar and raised key prevent an offset pin from bypassing
    # the bayonet in the gap between the thin brass rod and the port wall.
    geom(body,"collar","cylinder",(-.10,0,0),(.0082,.0032),"steel",GRIP,zaxis="1 0 0")
    radial=np.array([0,cos(KEY),sin(KEY)])
    geom(body,"pin","capsule",[-.10,0.,0.]+radial*.0092,(.001,.001),
         "steel",dict(GRIP,contype="33",conaffinity="19"),zaxis=numbers(radial))
    if kind=="dt":
        geom(body,"strain_relief","cylinder",(-.2332,0,0),(.0036,.008),
             contact=GRIP,zaxis="1 0 0")
    tip=SubElement(body,"body",name=kind+"/tip")
    if kind=="st":
        geom(tip,"tongue","box",(-.0085,0,-.0005),(.0145,.0037,.0017),contact=PANEL)
    else:
        geom(tip,"cradle","box",(-.009,0,0),(.0125,.0035,.0012),contact=PANEL)
    SubElement(body,"site",name=kind+"/grip",pos="-.2172 0 0",size=".001",rgba="0 0 0 0")
    return body


def socket(base,loaded):
    x,y,z=SOCKET
    # Female socket sits proud of the stage face. The pins fit in the
    # cavity in front of the floor. Two passive leaf contacts retain the shell.
    geom(base,"socket_floor","box",(x+.001,y,z),(.0006,.023,.011),"black",GUIDE)
    for sign in (-1,1):
        geom(base,f"socket_side_{sign}","box",(x-.0026,y+sign*.0162,z),(.0028,.0067,.011),
             "dsteel",PANEL)
        geom(base,f"socket_lip_{sign}","box",(x-.0026,y,z+sign*.008),(.0028,.0095,.0031),
             "steel",GUIDE)
        bolt(base,f"socket_bolt_{sign}",x-.006,y+sign*.0195,z,.0019)
        preload = .00035 if loaded else 0.
        spring=SubElement(base,"body",name=f"tem/contact_{sign}",
                          pos=numbers([x-.0029,y,z+sign*(.0052+preload)]))
        SubElement(spring,"joint",name=f"tem/spring_{sign}",type="slide",axis=numbers([0,0,sign]),
                   ref=str(preload),springref="0",range="0 .0018",stiffness="9200",
                   damping="4.5",armature=".011")
        SubElement(spring,"inertial",mass=".00035",pos="0 0 0",diaginertia="4e-9 4e-9 4e-9")
        geom(spring,"bead","capsule",(0,0,0),(.00135,.0048),"gold",
             dict(GUIDE,friction=".39 .0004 .0001",contype="4",conaffinity="8"),zaxis="0 1 0")


def cable_points(a, b, length=.355, count=16):
    """Sample a slack rest curve at equal arc-length intervals."""
    t=np.linspace(0.,1.,161)[:,None]
    f=t*t*(3.-2.*t)
    lo,hi=0.,.4
    for _ in range(32):
        sag=(hi+lo)/2.
        p=a+f*(b-a)+4.*t*(1.-t)*sag*np.array([-.76,0.,-.65])
        distances=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        if distances[-1]<length:
            lo=sag
        else:
            hi=sag
    u=np.linspace(0.,distances[-1],count+1)
    return np.column_stack([np.interp(u,distances,col) for col in p.T])


def cable(root,base,body,position,roll,inserted):
    park=PLUG_REST
    # A shelf with a retaining lip supports the disconnected plug.
    geom(base,"connector_tray","box",park+[.045,0,-.012],(.091,.030,.004),
         "alu",PANEL)
    geom(base,"tray_foot","box",(-.032,park[1],1.281),(.024,.021,.006),"dsteel",PANEL)
    geom(base,"tray_standoff","cylinder",(-.032,park[1],1.347),(.012,.060),"steel",PANEL)
    for sign in (-1,1):
        geom(base,f"connector_lip_{sign}","box",park+[-.021,.024*sign,-.005],
             (.026,.002,.003),"black",PANEL)
    place=SOCKET if inserted else park
    points=cable_points(position+[-.2412,0,0],place+[-.054,0,0])
    parent=body
    previous = position
    for i,(start,end) in enumerate(zip(points,points[1:])):
        # The first body cancels the initial roll of the installed holder.
        offset=start-previous
        if i==0:
            offset=Rotation.from_rotvec([-roll,0,0]).apply(offset)
        link=SubElement(parent,"body",name=f"connector/wire_{i}",pos=numbers(offset))
        if i==0:
            link.set("quat",numbers([cos(roll/2),-sin(roll/2),0,0]))
        SubElement(link,"joint",name=f"connector/bend_{i}",type="ball",
                   damping=".00007",stiffness=".00024",armature=".000001")
        delta=end-start
        half=float(np.linalg.norm(delta))/2.
        radius=.0021
        mass=.036*half
        moment=mass*half**2/3
        SubElement(link,"inertial",mass=str(mass),pos=numbers(delta/2),
                   zaxis=numbers(delta),diaginertia=numbers((moment,moment,mass*radius**2/2)))
        geom(link,"jacket","capsule",delta/2,(radius,half),"black",
             dict(PANEL,condim="3",friction=".44 .0008 .00003"),zaxis=numbers(delta))
        previous,parent=start,link
    # Attach the plug to the cable with a passive ball at its strain relief.
    install(root,"tem_dt_plug",prefix="connector/")
    world=root.find("worldbody")
    plug=world.find("body[@name='connector/plug']")
    world.remove(plug)
    parent.append(plug)
    plug.set("pos",numbers(place-previous))
    SubElement(plug,"joint",name="connector/strain",type="ball",pos="-.054 0 0",
               damping=".0001",armature=".000001")
    SubElement(plug,"inertial",pos="-.024 0 0",mass=".023",diaginertia=".0000023 .000004 .0000055")
    geom(plug,"moulding","box",(-.0245,0,0),(.0175,.0154,.0077),contact=GRIP)
    geom(plug,"flange","box",(-.0065,0,0),(.0005,.0154,.0062),contact=GRIP)
    geom(plug,"shell","box",(-.003,0,0),(.003,.0085,.0042),
         contact=dict(GRIP,contype="9",conaffinity="7"))
    geom(plug,"strain_relief","capsule",(-.048,0,0),(.0031,.003),contact=PANEL,zaxis="1 0 0")
