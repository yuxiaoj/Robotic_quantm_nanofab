"""Control-panel legends and readouts shared by the desktop and wall LCD."""
import math

from .props import FRONT


LABELS = {
    "wafer": ("Wand vacuum","Button travel","Actuation force","Contact force","Cup sensor","Port A","Cycle time"),
    "beaker": ("Source","Receiver","Transfer","Loss","Surface tilt","Acceleration","Run time"),
    "squeeze": ("Rinse bottle","Pipette","Well 1","Well 2","Well 3","Collection","Run time"),
}
TITLES = {"wafer":"Cassette transfer", "squeeze":"Dispensing log", "beaker":"Transfer log"}


def readout_overlay(r,panel,width,z):
    for i,name in enumerate(LABELS[r.name]):
        x = width*(1555/1920-.5)
        h = z + width*(540-264-92*i)/1920
        panel.text(name,(x,-.02254,h),.0148*width,"event_log",FRONT,font="mono",live=True)


def screen(kind):
    """Printed scales and live-field backgrounds for both renderers."""
    from PIL import Image, ImageDraw
    from .screens import RESOLUTION, font, taskbar

    img = Image.new("RGB",RESOLUTION,"#414b56")
    draw = ImageDraw.Draw(img)
    ink = "#ced4d2"
    def label(x,y,text,size=22,color=ink,anchor="lm"):
        draw.text((x,y),text,font=font(size),fill=color,anchor=anchor)
    def rect(box,fill,edge=None,width=1):
        draw.rectangle(box,fill=fill,outline=edge,width=width)
    def disc(x,y,r,fill,edge=None,width=1):
        draw.ellipse((x-r,y-r,x+r,y+r),fill=fill,outline=edge,width=width)
    rect((0,0,1919,50),"#283448")
    label(21,25,TITLES[kind]+"    —    Acquisition",23)
    label(1760,24,"−     □     ×")
    label(28,88,"File       Monitor       View       Transfers       Sensors       Service       Preferences       Help")
    for x in (30,967):
        rect((x,143,x+916,909),"#262e37",edge="#0d131d",width=2)
        rect((x,143,x+916,201),"#536273",edge="#798793")
    label(51,172,"System overview     •     "+TITLES[kind])
    label(1006,172,"Device")
    label(1475,172,"Measured value")
    for i,name in enumerate(LABELS[kind]):
        y = 264+92*i
        rect((991,y-43,1857,y+43),"#303946",edge="#212732")
        disc(1024,y,7,"#76b1aa")
        label(1050,y,name,26)
        rect((1289,y-32,1821,y+32),"#131d28",edge="#425661",width=2)
    line = "#556371"
    if kind=="wafer":
        rect((193,255,766,807),"#333f48",edge=line,width=7)
        rect((250,291,697,565),"#515660",edge=ink,width=3)
        for x in (362,586):
            disc(x,418,97,"#78838d","#dee0dc",4)
            disc(x,418,77,"#17242c","#414e5b",7)
            disc(x,418,57,"#3c464f","#15191a",3)
            disc(x,418,46,"#343c45","#5c6b72",3)
            label(x,418,"CH 1" if x<400 else "PORT A",18,anchor="mm")
            rect((x-82,674,x+82,765),"#162735",edge="#758798",width=5)
            rect((x-68,683,x+68,756),"#568bb8",edge="#93b4ce",width=2)
            for y in range(683,747,6):
                draw.line((x-54,y,x+54,y),"#32495e",width=2)
            rect((x-38,707,x+38,735),"#0d406a")
            label(x,721,"A" if x<400 else "B",24,anchor="mm")
            draw.line((x,674,x,630,470,630,470,527),ink,width=3)
        rect((417,505,525,547),"#263a4a")
        label(470,524,"Load",20,anchor="mm")
        label(479,858,"150 mm     •     25 positions",21,anchor="mm")
    else:
        # Labeled diagram of the vessel geometry, independent of live column.
        for x,height,name in ((283,319,"250 mL"),(661,381,"400 mL")):
            if x>400 and kind=="squeeze":
                break
            top = 673-height
            draw.line([(x-133,top+13),(x-112,top+33),(x-112,657),(x-96,673),
                       (x+95,673),(x+113,657),(x+113,top+8)],ink,width=5)
            draw.ellipse((x-115,top-6,x+115,top+24),outline=ink,width=4)
            for j in range(1,10):
                y = 673-j*height//12
                draw.line((x-77,y,x-(32 if j%2==0 else 48),y),ink,width=3)
            label(x,732,name,26,anchor="mm")
        if kind=="beaker":
            draw.line((435,522,516,522),"#619cc1",width=5)
            draw.polygon(((499,511),(519,522),(499,533)),fill="#619cc1")
        else:
            rect((489,497,841,671),"#434e5a",edge=ink,width=3)
            for j in range(3):
                disc(556+111*j,562,42,"#1e2e37",ink,3)
                label(556+111*j,639,str(j+1),23,anchor="mm")
            label(660,732,"Spot plate",26,anchor="mm")
    disc(42,972,10,"#91ce9f")
    label(64,971,"Monitoring",19)
    label(1728,971,"Time base  •  s",19)
    taskbar(draw,TITLES[kind])
    return img


def connected(state, leads):
    plugs = state.get("plugs",{})
    return all(all(plugs.get(cable,{}).values()) for cable in leads)


def values(state):
    """Values in the native units of the container, vacuum and dispenser models."""
    name = state["scene"]
    if not connected(state,("display_link","computer_power")):
        return dict.fromkeys(LABELS[name],"")
    if name=="beaker":
        liquid = state["liquid"]
        volumes = liquid["volumes_m3"]
        sent = liquid["transferred_m3"].get("beaker->receiver",0.)
        rows = [f"{v*1e6:.2f} mL" for v in
                (volumes["beaker"],volumes["receiver"],sent,liquid["spilled_m3"])]
        tilt = math.degrees(liquid["surface_tilt_rad"]["beaker"])
        rows += [f"{tilt:.1f}°",f'{liquid["acceleration_m_s2"]["beaker"]:.2f} m/s²']
    elif name=="squeeze":
        dispense = state["dispense"]
        tools,received = dispense["tools"],dispense["received_mL"]
        rows = [f'{tools[t]["reservoir_mL"]:.3f} mL' for t in ("wash","dropper")]
        rows += [f'{1000*received[f"well_{j}"]:.1f} µL' for j in (1,2,3)]
        rows.append(f'{received["beaker"]:.3f} mL')
    else:
        vacuum = state["vacuum"]
        held = next((k for k in vacuum["holding"] if k.startswith("wafer_")), None)
        cassette = state["poses"]["cassette_a"]
        # Datum at (-Y end, bottom centre) rotated H-bar-down into the nest.
        present = math.dist(cassette[:3],(.33,-.08565,.070)) < .003
        rows = ["ON" if vacuum["suction_on"] else "OFF",
                f'{1000*vacuum["button_travel_m"]:.2f} mm',f'{vacuum["button_force_N"]:.2f} N',
                f'{vacuum["cup_contact_N"]:.2f} N',held or "Clear","Present" if present else "Clear"]
    return dict(zip(LABELS[name],[*rows, f'{state["time"]:.2f} s']))


def readouts(env):
    state = dict(scene=env.name, time=env.data.time, plugs=env.plugs())
    if env.name=="wafer":
        state["poses"] = {"cassette_a": env.data.body("cassette_a").xpos}
        state["vacuum"] = env.sim.vacuum.state()
    elif env.name=="squeeze":
        state["dispense"] = env.sim.dispense.state()
    else:
        state["liquid"] = env.sim.liquid.state()
    fields = values(state)
    if env.name=="squeeze":
        for name in ("plate_one","plate_two"):
            angle = env.data.joint("room/"+name+"_dial").qpos[0]
            fields["Heat "+name] = setting(state,name,angle)
    return fields


def setting(state,name,angle):
    """Command indicated by the portable dial. No thermal dynamics in this prop."""
    if not connected(state,(name+"_lead",)):
        return ""
    scale = max(0., min(1., angle/(1.54*math.pi)))
    return str(round(300*scale)) if scale>.004 else "OFF"


def sync(room, state):
    import bpy
    from mathutils import Quaternion

    for key,value in values(state).items():
        bpy.data.objects["Inscription · "+key].data.body = value
    if room.name=="squeeze":
        # Derive the dial travel from its measured pose relative to the
        # portable case. The case itself can be turned on its shelf.
        for name in ("plate_one","plate_two"):
            case = Quaternion(state["props"][name][3:])
            dial = Quaternion(state["props"][name+"_dial"][3:])
            mount = case @ Quaternion((1.,0.,0.),.51)
            relative = (mount.inverted() @ dial).to_matrix()
            angle = math.atan2(-relative[1][0],relative[0][0])
            if angle < -.10:
                angle += 2*math.pi
            bpy.data.objects["Inscription · Heat "+name].data.body = setting(state,name,angle)
    for key,leads in room.powered.items():
        mat = bpy.data.materials["Room · "+key].node_tree.nodes["Principled BSDF"]
        mat.inputs["Emission Strength"].default_value = 1.19 if connected(state,leads) else 0.
