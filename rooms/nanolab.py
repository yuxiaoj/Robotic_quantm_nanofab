"""Nanolab stations in their instrument frames, with local controls and leads."""
import json
import xml.etree.ElementTree as ET

import numpy as np

from . import fabrication_props as stock
from . import handling_lab, microscopy_details
from .cleanroom_equipment import bench
from .handling_lab import plug
from .handling_screen import connected
from .microscopy_details import plugged_lead
from .nanolab_art import DESIGNS, FIELDS
from .props import FRONT, keyboard, monitor, mouse, screw, tower
from .scene import ROOT


ASSETS = {"mla":"016_mla","etcher_2":"017_etcher_2","sink_1":"018_sink_1",
          "sink_2":"019_sink_2","multi_hotplate":"020_multi_hotplate"}
COMPUTER = ("display_link","computer_power")
# Camera fits to cabinet corners, rails and controls in the user's images.
# 020 uses a different shelf depth, so its reference framing is approximate.
# (eye, aim, lens in mm, frame ratio, camera roll)
PHOTO_CAMERAS = {
    "mla": ((-.2701,-2.,1.4651),(-.0937,-.6496,1.1915),37.12,.75,-.0169),
    "etcher_2": ((-.0091,-.9711,1.5142),(-.0185,-.2053,1.0317),35.20,.75,-.0069),
    "sink_1": ((.0712,-1.9754,1.36),(.0713,-.4802,1.1043),14.41,4/3,-.0058),
    "sink_2": ((-.1185,-1.6436,1.4748),(-.112,-.4106,1.1968),14.78,4/3,-.0001),
    "multi_hotplate": ((-.025,-1.682,.643),(-.039,-.02,.137),49.,4/3,0.),
}


def palette(r):
    stock.palette(r)
    microscopy_details.materials(r)
    handling_lab.palette(r)
    r.material("nl_shell","dfdcd3",.11,.286,"paint")
    r.material("nl_pp","e4e7e5",.02,.237)
    r.material("nl_burnished","b9b7b0",.91,.31,"brushed")
    r.material("nl_face","adaca4",.83,.37,"brushed")
    r.material("nl_top","f1ebda",.012,.31,"flat")
    r.material("nl_slate","292b2d",.25,.235,"steel")
    r.material("nl_sash","9c836c",.01,.067,"glass",transmission=.93)
    r.material("nl_red","bd1724",.12,.318,"paint")
    r.material("nl_ink","141519",rough=.64,style="paper")
    r.material("nl_lcd","151d23",rough=.292,style="flat")
    r.material("nl_lcd_light","d7f5fb",rough=.29,style="flat",emission=1.16)
    r.material("nl_unlit","253b33",.08,.20)
    r.assign.update({"ivory":"nl_shell","clean_white":"nl_pp","satin":"nl_burnished",
                     "brushed":"nl_face","steel":"steel","alloy":"aluminum","polish":"chrome",
                     "ceramic":"nl_top","graphite":"nl_slate","darkmetal":"anodized",
                     "signal":"nl_red","amber":"amber_pc","acrylic":"clear_pc","smoked":"nl_sash",
                     "rubber":"rubber","chip":"silicon","ink":"nl_ink","charcoal":"charcoal",
                     "display":"nl_lcd","coral":"cr_digits","led":"ledgreen","gold":"brass"})


def strip(r, name, pos, count):
    """Vertical NEMA strip. Return the receptacle coordinates for the mouldings."""
    b = r.body(name, pos)
    sockets = []
    b.box((0,0,0),(.091*count+.072,.037,.069),"aluminum",.004)
    u = -.0455*count
    b.box((u,-.018,0),(.029,.011,.052),"black",.001,collide=False)
    b.box((u,-.025,0),(.020,.009,.039),"stop_red",.002,collide=False)
    b.text("I",(u,-.0297,.008),.0061,"paper",FRONT)
    for k in range(count):
        x = u+.072+k*.091
        b.box((x,-.019,0),(.062,.003,.048),"ivory",.001,collide=False)
        b.box((x,-.021,0),(.037,.003,.039),"white",.0012,collide=False)
        for i in (-1,1):
            b.box((x+i*.006,-.02265,.004),(.0018,.0002,.008),"black",collide=False)
        b.cyl((x,-.02265,-.008),.00245,.00029,"black",rot=FRONT,collide=False)
        screw(b,(x-.025,-.021,0),.0015,-1)
        sockets.append((x,-.023,.004))
    return b,sockets


def live_fields(r, face, center, width, height):
    x,y,z = center
    for i,name in enumerate(FIELDS[r.name]):
        point = x+width*.354,y,z+height*(.5-(322+117*i)/1080)
        face.text("LCD "+name,point,width*.014,"nl_lcd_light",FRONT,font="mono",live=True)


def computer(r, x, y, z):
    """Keyboard, mouse, screen and tower can all move independently."""
    bench(r,"console",x,y,.818,.760,z)
    r.camera("workstation", (x-.247,y-1.217,z+.576), (x-.028,y-.112,z+.189),
             35.,fstop=9.)
    pc = tower(r,"computer",(x+.279,y+.045,z))
    keyboard(r,"keyboard",(x-.142,y-.236,z),.024)
    mouse(r,"mouse",(x+.170,y-.226,z),-.199)
    screen = monitor(r,"display",(x-.132,y+.052,z),.515,-.043,r.name,.299)
    live_fields(r,screen,(0,-.02265,.304),.502,.502*9/16)
    rail, ports = strip(r,"console_strip",(x-.08,y+.35,z+.0345),4)
    name = "computer_power"
    a = plug(r,name,"start",pc,(.028,.191,.351),rear=True,ac=True)
    b = plug(r,name,"end",rail,ports[1],ac=True)
    plugged_lead(r,name,[a,(x+.298,y+.338,z+.184),(x+.199,y+.306,z+.034),
                         (x+.108,y+.204,z+.009),(x-.017,y+.209,z+.011),b],
                 .0034,pc.name,rail.name,step=.05)
    name = "display_link"
    a = plug(r,name,"start",screen,(.070,.0353,.254),rear=True)
    b = plug(r,name,"end",pc,(-.055,.19,.220),rear=True)
    plugged_lead(r,name,[a,(x+.042,y+.191,z+.066),(x+.104,y+.261,z+.014),
                         (x+.180,y+.304,z+.111),b],
                 .0029,screen.name,pc.name,end_axis=(0,1,0))
    r.powered["display_"+r.name] = COMPUTER


def attach(env):
    if env.name == "mla":
        env.sim.vacuum_sockets = env._socket_ids("vacuum_supply")
    if env.name.startswith("sink_"):
        env.sim.spray_sockets = {key:env._socket_ids(key+"_line") for key in ("water","gas")}
    if env.sim.station.dials:
        env.sim.heater_sockets = [env._socket_ids("hotplate_power_"+str(i))
                                  for i in range(1,len(env.sim.temperatures)+1)]


def reset_props(room, sim):
    import mujoco as mj
    if room.name=="mla":
        from . import nanolab_carrier
        nanolab_carrier.reset(sim)
        mj.mj_forward(sim.m,sim.d)
    elif room.name=="etcher_2":
        # X3.close starts with the hood retracted. Start the loose wipe
        # on its roof, then rely on friction throughout the episode.
        wipe = sim.d.joint("room/folded_wipe")
        wipe.qpos[1] = room.bodies["folded_wipe"].pos[1] + sim.q("hood")
        mj.mj_forward(sim.m,sim.d)


def build(r):
    from . import nanolab_machines
    r.floor = -.864 if r.name=="multi_hotplate" else 0.
    # The standalone catch plane sits at deck height on the bake rack.
    # Physical room flooring and the stainless table replace that collider.
    r.hide_geoms.add("base__Floor")
    meta = json.loads((ROOT/ASSETS[r.name]/"asset.json").read_text())
    palette(r)
    if r.name.startswith("sink"):
        from .nanolab_sinks import build
        from .handling_liquid import configure
        build(r,meta)
        configure(r)
    else:
        getattr(nanolab_machines, r.name)(r)
    eye, aim, lens, aspect, roll = PHOTO_CAMERAS[r.name]
    r.camera("reference", eye, aim, lens, aspect=aspect, roll=roll, fstop=13)


def values(name, extra, joints, plugs):
    local = {}
    online = connected({"plugs":plugs},COMPUTER)
    if name=="mla":
        local["MLA gauge"] = f"{extra['pressure']:.1f}"
        status = [f"{joints[k]*1000:.2f} mm" for k in ("stage_x","stage_y")]
        status.extend([local["MLA gauge"]+" kPa","Closed" if joints["sash"]>.634 else "Open",
                       "E-stop" if extra["stop"] else "Ready"])
    elif name=="etcher_2":
        local["X3 gauge"] = f"{extra['pressure']:.1f}"
        status = ["Pump" if extra["pump"] else "Vent",local["X3 gauge"]+" kPa",
                  "Open" if joints["hood"]>.002 else "Closed",
                  "Open" if joints["viewport"]>.02 else "Closed"]
    else:
        status = []
        auxiliary = {"sink_2": (("stirrer",2,24),),
                     "multi_hotplate": (("auxiliary_rear",5,24),("auxiliary_front",6,100))}
        for tag,index,initial in auxiliary.get(name, ()):
            if tag=="stirrer" and "hotplate_power_2" not in plugs:
                continue
            powered = connected({"plugs":plugs},("hotplate_power_"+str(index),))
            angle = joints.get("room/"+tag+"_dial", 0.)
            setpoint = round(max(24,initial+80*angle))
            local[tag+" target"] = str(setpoint) if powered else ""
        for i,temp in enumerate(extra["surface_C"],1):
            on = connected({"plugs":plugs},("hotplate_power_"+str(i),))
            local[f"Temp {i}"] = str(round(temp)) if on else ""
            status.append(f"{temp:.1f} °C" if on else "Off")
        if name.startswith("sink"):
            status.append(f"{extra['setpoint_C'][0]:.0f} °C")
            for key in ("water","gas"):
                flow = extra.get("jets",{}).get(key,{}).get("flow",0.)
                status.append("Open" if flow>0 else "Closed")
    local.update({"LCD "+k:v if online else "" for k,v in zip(FIELDS[name],status)})
    return local


def readouts(env):
    return values(env.name, env.sim.station.state(), env.joints(room_controls=True), env.plugs())


def complete_model(r, root, visual):
    """Approximate the filtered ceiling and under-canopy lights for RGB cameras."""
    from .cleanroom import AMBER
    from .dynamics import numbers
    from .native_finish import bench_lights
    world = root.find("worldbody")
    headlight = root.find("visual/headlight")
    key,fill = world.findall("light")[:2]
    bench_lights(world,headlight,key,fill)
    if r.name=="mla":
        from . import nanolab_carrier, nanolab_probe
        nanolab_carrier.constrain(root)
        nanolab_probe.constrain(root)
    if r.name.startswith("sink"):
        for x in (-.58,.58):
            ET.SubElement(world,"light",pos=numbers((x,-.28,1.439)),
                          dir="0 .32 -1", cutoff="80",exponent="1.3", attenuation=".62 0 2.1",
                          diffuse=".191 .182 .17",specular=".73 .70 .672", castshadow="true")
    if r.name in AMBER:
        tint = (1., .823, .412)
        for light in (headlight,*world.iter("light")):
            for color in ("ambient","diffuse","specular"):
                if light.get(color):
                    rgb = np.fromstring(light.get(color),sep=" ")
                    light.set(color,numbers(rgb*tint))
    if visual:
        grey = root.find("asset/material[@name='room/display_etcher_2']")
        if grey is not None:
            grey.set("emission",".18")
        for name in ("clear_pc","cr_glazing"):
            mat = root.find(f"asset/material[@name='room/{name}']")
            mat.set("rgba",".72 .80 .82 .112")
            mat.set("specular",".86")


def customize(r,state,objects,materials):
    from . import nanolab_finish
    nanolab_finish.customize(r,objects,materials)


def sync(r,state):
    import bpy
    from . import nanolab_finish
    for key,value in values(r.name,state["extra"],state["joints"],state.get("plugs",{})).items():
        target = "surface_display_"+key[5:] if key.startswith("Temp ") else "Inscription · "+key
        bpy.data.objects[target].data.body = value
    for name,leads in r.powered.items():
        screen = bpy.data.materials["Room · "+name].node_tree.nodes["Principled BSDF"]
        screen.inputs["Emission Strength"].default_value = 1.12 if connected(state,leads) else 0.
    nanolab_finish.sync(r,state)
    if r.name.startswith("sink") and "aqueous" in r.materials:
        from . import handling_liquid
        handling_liquid.sync(r,state)
