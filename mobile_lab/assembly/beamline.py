"""A fixed, powered-down beamline at the back of the Newport table."""
from collections import defaultdict
from math import pi, sqrt
from xml.etree.ElementTree import SubElement

import numpy as np

from rooms import optical_equipment, photoptics_layout, photoptics_sources
from rooms.dynamics import mesh_asset
from rooms.geometry import smooth_path, surface
from rooms.scene import Room, rotation
from .parts import DISPLAY, body, shape


def apparatus():
    r = Room("table")
    x,y = -.4826,1.0414
    photoptics_sources.jds(r)
    laser = r.bodies["laser"]
    laser.pos = (x,y,.0892)
    riser = r.body("pedestal_block",(x,y,0))
    riser.box((0,0,.0446),(.153,.125,.0892),"silver",.002)
    driver = r.bodies["jds_controller"]
    driver.pos,driver.rot = (-.43,.838,0),(0,0,0)

    # The two flats fold a horizontal path toward the delay rail.
    shift = .010/sqrt(2)
    x0,y0 = .127,.8382
    for i,(kind,u,v,yaw) in enumerate((
            ("lens",-.332,y,-90),("iris",-.196,y,-90),("plate",-.068,y,-90),
            ("mirror",x0+shift,y+shift,-45),("mirror",x0-shift,y0-shift,135),
            ("lens",.305,y0,-90))):
        photoptics_layout._optic(r,i,kind,u,v,yaw,-90)
    photoptics_layout._delay_line(r)
    rail = r.bodies["delay_line"]
    rail.pos,rail.rot = (.745,y0,0),(0,0,0)
    # Travel is fixed at the bench reference position.
    cart = r.bodies["delay_cart"]
    cart.pos = (.793,y0,.039)

    optical_equipment.unit(r,"drive_laser","laser",(-.926,.984,0))
    optical_equipment.unit(r,"monitor_scope","scope",(-.929,.923,.106))
    leads = r.body("leads")
    start,end = (-.750,.799,.034),(-.8705,.804,.1421)
    for cx,cy,cz in (start,end):
        leads.cyl((cx,cy-.005,cz),.0063,.014,"chrome",.0004,(pi/2,0,0))
        leads.cyl((cx,cy-.017,cz),.0046,.014,"rubber",.0004,(pi/2,0,0))
    paths = [
        (start,(-.750,.774,.034),(-.752,.710,.009),(-.786,.663,.0035),
         (-.861,.653,.006),(-.883,.681,.039),(-.872,.743,.129),(-.8705,.774,.1421),end),
        ((-.543,y,.14),(-.589,y,.14),(-.643,1.018,.073),(-.634,.902,.006),
         (-.592,.839,.034),(-.512,.838,.036)),
        ((-.431,.904,.031),(-.431,.923,.031),(-.418,.950,.029),(-.331,.946,.004),
         (-.275,1.052,.004),(-.386,1.166,.005),(-.761,1.187,.021),(-.801,1.152,.045)),
    ]
    for path in paths:
        points = smooth_path(path,6,radius=.0031)
        for a,b in zip(points,points[1:]):
            leads.rod(a,b,.0031,"rubber",False,n=12)
    return r


def beamline(root):
    """Merge fixed photo-guided hardware by finish so it adds no joints."""
    fixed = body(root.find("worldbody"),"beamline",(0,0,900))
    groups = defaultdict(list)
    palette = {
        "steel": ("chrome","post_chrome","steel","protected_silver"),
        "aluminum": ("silver","aluminum","bezel_silver"),
        "brass": ("brass","copper"),
        "satin_steel": ("label","brightprint","white","panel","cream","ivory"),
        "rubber": ("black","rubber","gasket","carbon","ld_enable"),
        "oxide": ("lcd","icy","bezel_lens","lcdbg"),
        "laser_red": ("red","laser_red"),
        "coated_glass": ("optic","waveplate_glass","pbs_coating"),
    }
    translated = {v:k for k,source in palette.items() for v in source}
    assets = root.find("asset")
    SubElement(assets,"material",name="laser_red",rgba=".51 .07 .057 1",metallic=".22",roughness=".48")
    SubElement(assets,"material",name="coated_glass",rgba=".153 .26 .42 1",metallic=".84",roughness=".11")
    for instrument in apparatus().bodies.values():
        limits = []
        for part in instrument.parts:
            if part.kind in ("text","readout") or not part.mat:
                continue
            vertices,faces,_ = surface(part,simple=True)
            points = vertices @ rotation(instrument.rot).T + instrument.pos
            limits.extend((points.min(axis=0),points.max(axis=0)))
            finish = translated.get(part.mat,"anodized")
            groups[finish].append((points,faces))
        if instrument.name!="leads":
            lo,hi = np.min(limits,axis=0),np.max(limits,axis=0)
            shape(fixed,"box",500*(hi+lo),500*(hi-lo))

    for material,parts in groups.items():
        vertices, polygons = [],[]
        for points,faces in parts:
            offset = len(vertices)
            polygons.extend([i+offset for i in face] for face in faces)
            vertices.extend(points)
        name = "beamline/"+material
        mesh_asset(assets,name,vertices,polygons,None)
        SubElement(fixed,"geom",type="mesh",mesh=name,material=material,**DISPLAY)
