"""Helios sliding chamber service loop, dimensioned from the original hose path."""
from xml.etree.ElementTree import SubElement

import numpy as np
from scipy.interpolate import CubicSpline

from furnished_lab.workstations.cables import cable
from furnished_lab.workstations.surfaces import _visual
from mobile_lab.native import numbers
from ._sem_parts import SCOPE


def mount(body, x, z):
    for a,b,r,finish in ((.297,.309,.036,"dsteel"),(.309,.336,.028,"steel"),
                         (.332,.352,.0285,"black"),(.345,.349,.029,"steel")):
        SubElement(body,"geom",type="cylinder",material="sem/"+finish,zaxis="0 1 0",
                   pos=numbers((x,(a+b)/2,z)),size=numbers((r,(b-a)/2)),
                   mass="0",friction=".42 .00015 .00001")
    if _visual.get():
        for theta in np.arange(6)*np.pi/3:
            p = x+.032*np.cos(theta),.310,z+.032*np.sin(theta)
            SubElement(body,"geom",type="cylinder",size=".0026 .001",pos=numbers(p),
                       zaxis="0 1 0",material="sem/steel",mass="0",contype="0",conaffinity="0")


def add(root):
    base = root.find(".//body[@name='sem/base']")
    base.remove(base.find("geom[@mesh='sem/base__hose']"))
    asset = root.find("asset")
    asset.remove(asset.find("mesh[@name='sem/base__hose']"))
    door = base.find("body[@name='sem/door']")
    mount(door,-.068,.876)
    mount(base,.331,.934)
    # Both end tangents leave normal to their sealed flanges. The excess
    # length curls back across the deck while the drawer is closed.
    supports = np.array([[-.068,.346,.876],[-.119,.412,.862],
                         [-.202,.471,.846],[-.176,.552,.846],
                         [.100,.577,.846],[.250,.511,.860],[.331,.346,.934]])
    arc = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(supports,axis=0),axis=1))]
    curve = CubicSpline(arc,supports,bc_type=((1,[0,1,0]),(1,[0,-1,0])))
    dense = curve(np.linspace(0,arc[-1],250))
    s = np.r_[0,np.cumsum(np.linalg.norm(np.diff(dense,axis=0),axis=1))]
    x,y,z = [np.interp(np.linspace(0,s[-1],18),s,v) for v in dense.T]
    points = np.column_stack((SCOPE[0]-y,SCOPE[1]+x,z))
    links = cable(root,"sem/loop",points,start="sem/door",end="sem/base",radius=.023,
                  stiffness=.026,lock_start=True,lock_end=True)
    for i,(link,vector) in enumerate(zip(links,np.diff(points,axis=0))):
        length = np.linalg.norm(vector)
        geom = link.find("geom")
        # Hollow jacket with an effective mass per unit length of 0.55 kg/m.
        geom.set("mass",str(.55*length))
        geom.set("name",f"sem/hose/{i}")
        geom.set("group","3")
        geom.set("friction",".29 .0003 .00004")
        for joint in link.findall("joint"):
            joint.set("springref",str(.60*float(joint.get("springref"))))
        if _visual.get():
            SubElement(link,"geom", type="capsule",fromto=geom.get("fromto"),
                       size=".0204",material="sem/hose",mass="0",contype="0",conaffinity="0")
            # Raised folds travel with their span. Collision uses the outer diameter.
            for t in (.14,.31,.5,.69,.86):
                SubElement(link,"geom",type="cylinder",pos=numbers(t*vector),
                           zaxis=numbers(vector/length),size=".0229 .00255",mass="0",
                           material="sem/hose",contype="0",conaffinity="0")
