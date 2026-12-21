"""Benchtop alignment apparatus and the photographed optical table."""
from math import pi

import numpy as np

from .fabrication_props import palette
from .optical import _materials
from .scene import rotation


def in_room(r,body,local):
    """A socket on a moving stage may be several rigid frames from world."""
    while body is not None:
        local = body.point(local)
        body = r.bodies.get(body.parent)
    return local


def connector(r, lead, side, body, socket, rot, kind):
    """A plug attached to the moving end link. Local Z points out of its jack."""
    w,h,length,relief = {
        "DP": (.018,.011,.030,.013), "USB": (.016,.0078,.024,.010),
        "IEC": (.024,.017,.030,.015), "AC": (.027,.024,.030,.013),
        "HV": (.017,.017,.032,.016), "DC": (.010,.010,.021,.011),
        "FC": (.009,.009,.019,.017), "BNC": (.014,.014,.026,.018),
        "DE9": (.035,.015,.032,.011),
    }[kind]
    local = np.asarray(socket) + rotation(rot)[:,2]*(length+relief)
    name = lead+"_"+side+"_plug"
    b = r.body(name,local,rot,mass=max(.004,1150*w*h*length),
               parent=body.name,terminal=(lead,side))
    z = -relief-.5*length
    neck = min(w,h)*.31
    if kind in ("BNC","FC"):
        from .optical_trim import flutes
        b.cyl((0,0,z),.42*w,length,"steel",.00035)
        flutes(b,(0,0,z-length*.19),.51*w,length*.47,"silver",teeth=36)
        b.cyl((0,0,z-length*.50),.35*w,.003,"chrome",.00026,collide=False)
        b.cyl((0,0,z-length*.51-.0015),.24*w,.001,"ivory",collide=False)
        b.cyl((0,0,z-length*.51-.002),.035*w,.003,"brass",collide=False)
    elif kind in ("HV","DC"):
        b.cyl((0,0,z),.5*w,length,"rubber",.00092)
        for j in range(6):
            b.cyl((0,0,z+(j-1)*.0018),.52*w,.00093,"black",.00018,collide=False)
        b.cyl((0,0,z-length*.52),.24*w,.012,"chrome",.00038,collide=False)
    else:
        b.box((0,0,z),(w,h,length),"rubber",.00168)
        b.box((0,0,z-.14*length),(w+.00022,h+.00022,.0011),"black",.00039,collide=False)
        if kind=="DE9":
            b.box((0,0,z-.5*length-.003),(.0174,.009,.0063),
                  "silver",.0011,collide=False)
            for s in (-1,1):
                b.cyl((s*.01245,0,z+length*.4),.0036,.018,"plastic",.0007,collide=False)
                b.cyl((s*.01245,0,z-length*.54),.00135,.006,"chrome",.0002,collide=False)
        elif kind=="AC":
            for s in (-1,1):
                b.box((s*.0063,-.004,z-.5*length-.007),
                      (.0013,.0059,.014),"brass",.00024,collide=False)
            b.cyl((0,.007,z-.5*length-.007),.0022,.017,"brass",.00042,collide=False)
        else:
            b.box((0,0,z-.5*length-.003),(.76*w,.59*h,.007),
                  "plastic" if kind=="IEC" else "silver",.00045,collide=False)
            b.text(kind,(0,-h*.5-.00004,z),.0024,"carbon",(pi/2,0,0),font="bold")
    b.cyl((0,0,-relief*.5),neck,relief,"rubber",.00037)
    for i in range(6):
        b.cyl((0,0,-(i+.5)*relief/6),neck*(1.06+.049*i),relief*.084,
              "plastic",.00018,collide=False)
    return in_room(r,body,local)


def wire(r, name, start, end, path, radius=.0028, mat="rubber", step=.062, ribbed=False):
    """Route a removable lead from two (body, local socket, orientation, kind) ends."""
    a = connector(r,name,"start",*start)
    b = connector(r,name,"end",*end)
    v0 = a-in_room(r,*start[:2])
    v1 = b-in_room(r,*end[:2])
    v0 /= np.linalg.norm(v0)
    v1 /= np.linalg.norm(v1)
    r.cable(name,[a,a+.027*v0,*path,b+.027*v1,b],radius,mat,
            start=start[0].name,end=end[0].name,step=step,
            lock_start=True,lock_end=True,boot_step=.013,ribbed=ribbed)


def build(r):
    _materials(r)
    palette(r)
    r.material("black_al", "222328", .59, .30, "steel")
    r.material("post_chrome", "cac9c5", .98, .19, "steel")
    r.material("brightprint", "dadbda", .11, .41, "paper")
    r.material("tapped_surface", "b2b1ac", .98, .335, "brushed")
    r.material("beam_red", "ff1707", rough=.4, emission=18., style="flat")
    if r.name=="mirror":
        from .photoptics_mirror import build as furnish
    else:
        from .photoptics_table import build as furnish
    furnish(r)


def complete_model(r, root, visual):
    """Keep the mounted workcell's named contact datum at the actual work surface."""
    world = root.find("worldbody")
    if r.profile:
        surface = "room/assembly_desk/0" if r.name=="mirror" else "room/isolation_table/0"
        root.find(f".//geom[@name='{surface}']").set("name","bench")
        floor = world.find("geom[@name='lab_floor']")
        if floor is not None:
            floor.set("group","5")
    if r.name=="table":
        from .photoptics_table import actuators
        actuators(r,root)
    profile = world.find("body[@name='room/profile_spot']")
    if profile is not None:
        profile.set("mocap","true")
    if visual:
        from .native_finish import bench_lights, finish_material
        lights = world.findall("light")
        bench_lights(world,root.find("visual/headlight"),*lights[:2])
        for node in root.iter("geom"):
            mat = node.get("material")
            if mat in r.assign:
                node.set("material","room/"+r.assign[mat])
        for node in root.find("asset").findall("material"):
            finish_material(node,r.name)
        if r.name=="mirror":
            from .photoptics_finish import native_board
            native_board(root)
        else:
            from .photoptics_board import native_skin
            native_skin(root.find("asset"))


def attach(env):
    import mujoco as mj
    if env.name=="mirror":
        from .photoptics_trace import MirrorBeam as cls
    else:
        from .photoptics_trace import TableBeam as cls
        rates = {"half_wave":1.8, "camera_u":.012, "camera_v":.012, "shutter":.11,
                 "source_select":.074,"nd_wheel":3.,"vis_wheel":3.}
        for joint in env.sim.drives:
            if joint.startswith("room/"):
                env.sim.fixture_control_rates[joint] = rates.get(joint.removeprefix("room/"),12.)
    env.sim.beam = cls(env)
    env.sim.beam.show()
    mj.mj_kinematics(env.model,env.data)


def readouts(env):
    from .photoptics_screen import fields
    return fields(env.name,env.sim.beam.state())


def customize(r, state, objects, materials):
    from .photoptics_finish import metal, spot
    metal(r,materials)
    if r.name=="table":
        spot(materials["beam_red"], .0009, (241.,.16,.012,1.))
        spot(materials["beam_green"], .00056, (.39,38.,.11,1.))
    else:
        spot(materials["beam_red"], .00058)


def sync(r, state):
    import bpy
    from .photoptics_screen import fields
    from .studio import transform

    for key,value in fields(r.name,state["beam"]).items():
        bpy.data.objects["Inscription · "+key].data.body = value
    for finish,leads in r.powered.items():
        online = all(all(state["plugs"][lead].values()) for lead in leads)
        bsdf = bpy.data.materials["Room · "+finish].node_tree.nodes["Principled BSDF"]
        nominal = 1.24 if finish.startswith("display_") else r.materials[finish].emission
        bsdf.inputs["Emission Strength"].default_value = nominal if online else 0.
    for name,pose in state["props"].items():
        if name=="profile_spot" or name.startswith("glint_"):
            bpy.data.objects["room/"+name].matrix_world = transform(pose)
    if r.name=="table":
        from .photoptics_board import drilled_skin
        drilled_skin()
