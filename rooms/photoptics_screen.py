"""Measured spot coordinates and a calibrated field on the optical workstation."""
import numpy as np

from .props import FRONT


LABELS = {
    "mirror": ("HeNe","Target","Horizontal","Vertical","Spot radius","Path length"),
    "table": ("CMOS","Wave plate","Horizontal","Vertical","After ND3","Si head",
              "Sample X","Sample Y","Sample power"),
}
DISPLAY = {"mirror": (.522,.289,30.), "table": (.553,.300,6.)}
ORIGIN = (543,554)
EXTENT = 360


def row_y(name,i):
    return 196+41*i if name=="table" else 222+55*i


def position(name,x,y):
    width,height,_ = DISPLAY[name]
    return np.array((width*(x-960)/1920,-.02253,height+width*(540-y)/1920))


def overlay(room,display):
    name = room.name
    width,_,limit = DISPLAY[name]
    field = room.material("telemetry","bde0ec",emission=1.45,rough=.24,style="flat")
    for i,label in enumerate(LABELS[name]):
        display.text("Beam "+label,position(name,1559,row_y(name,i)),
                     .0131*width,field,FRONT,font="mono",live=True)
    spot = room.body("profile_spot",(0,0,-2))
    color = "ea3919" if name=="mirror" else "43e972"
    outer = room.material("profile_red" if name=="mirror" else "profile_green",color,
                          emission=2.4,style="flat")
    white = room.material("profile_white","ffffbe",emission=3.1,style="flat")
    radius = min(.0035,width/1920*EXTENT*.59/limit)
    for y,r,mat in ((0,1,outer),(-.000035,.43,white)):
        spot.cyl((0,y,0),radius*r,.000014,mat,rot=FRONT,collide=False,n=40)


def cursor(name,xy):
    x,y = 1000*np.asarray(xy)*EXTENT/DISPLAY[name][2]
    return position(name,ORIGIN[0]+x,ORIGIN[1]-y)


def screen(name):
    """Draw the stationary axes and software controls. Detectors update separately."""
    from PIL import Image,ImageDraw
    from .screens import RESOLUTION,font,taskbar

    image = Image.new("RGB",RESOLUTION,"#282d37")
    draw = ImageDraw.Draw(image)
    def box(coords,fill,line=None):
        draw.rectangle(coords,fill=fill,outline=line,width=2)

    def label(x,y,text,size=19,color="#e1e6ea",anchor="lm"):
        draw.text((x,y),text,font=font(size),fill=color,anchor=anchor)

    box((0,0,1919,40),"#354052")
    label(18,21,"Beam position   –   Alignment monitor")
    label(1787,21,"−      □      ×")
    label(22,68,"File       View       Instrument       Calibration       Window       Help")
    plane = "Camera sensor" if name=="table" else "Target plane"
    for x,w,title in ((16,994,plane+"     /     Centroid"), (1023,880,"Optical path")):
        box((x,103,x+w,981),"#1e232b","#454c58")
        box((x+2,105,x+w-2,155),"#414b58")
        label(x+17,130,title,22)
    x,y = ORIGIN
    span = EXTENT
    box((x-span,y-span,x+span,y+span),"#08111a","#7c8992")
    if name=="table":
        box((x-339,y-213,x+339,y+213),"#112230","#698594")
    for i in range(-6,7):
        v = int(span*i/6)
        value = f"{i*DISPLAY[name][2]/6:g}"
        tint = "#5c808f" if i==0 else "#33414d" if i%2==0 else "#1c2835"
        draw.line((x+v,y-span,x+v,y+span),tint,width=2)
        draw.line((x-span,y-v,x+span,y-v),tint,width=2)
        if not i%2:
            label(x+v,y+span+23,value,18,"#a3b2c2","mm")
            label(x-span-17,y-v,value,18,"#a3b2c2","rm")
    for r in (30,60,120,240):
        draw.ellipse((x-r,y-r,x+r,y+r),outline="#32657b",width=2)
    label(x,963,"X  (mm)",18,anchor="mm")
    label(72,y,"Y  (mm)",18,anchor="mm")
    height = 18 if name=="table" else 24
    for i,key in enumerate(LABELS[name]):
        yy = row_y(name,i)
        box((1067,yy-height,1851,yy+height),"#292f39")
        box((1356,yy-height+2,1762,yy+height-2),"#101922","#3c4c55")
        label(1092,yy,key,22)
    box((1024,562,1902,608),"#39424d")
    label(1040,585,"Normalized Gaussian profile      •      I / I₀",21)
    box((1116,652,1836,884),"#0a121b","#697986")
    for i in range(5):
        xx,yy = 1116+180*i,884-58*i
        draw.line((xx,652,xx,884),"#35414a",width=2)
        draw.line((1116,yy,1836,yy),"#35414a",width=2)
        label(xx,902,str(i-2),17,"#a3b2c2","mm")
        label(1102,yy,f"{i*.25:g}",16,"#a3b2c2","rm")
    x = np.linspace(-2,2,320)
    draw.line(list(zip(1476+180*x,883-230*np.exp(-2*x*x))),"#5cd8ef",width=3)
    label(1476,945,"Offset / beam radius",18,anchor="mm")
    footer = "Ray model   •   Cartesian target coordinates"
    if name=="table":
        footer = "11.3 × 7.1 mm CMOS      •      ND 3.0      •      Si reflection monitor      •      Sample pickoff 8 %"
    label(23,1000,footer,17)
    taskbar(draw,"Beam position")
    return image


def fields(name,b):
    instruments = {}
    if name=="table":
        power = b["meter_W"]
        energy = f"{1e3*power:.3f} mW" if power is not None else "No head"
        # A nominal 800 mV current-monitor signal denotes full CW drive.
        voltage = "+0.800 V" if b["jds_online"] and b["current_monitor"] else "+0.000 V"
        instruments = {
            "Si power":energy, "Si range":"10 mW" if power is not None else "CONNECT SENSOR",
            "Si nm":str(b["wavelength_nm"])+" nm",
            "Drive voltage":voltage if b["dmm_online"] else "",
            "DPSS nm":"532.0 nm" if b["controller_online"] else "",
            "DPSS power":"8.0 mW" if b["jds_online"] else "",
            "DPSS mode":"CW   ON" if b["jds_online"] else "NO HEAD" if b["controller_online"] else "",
        }
    if not b["monitor_online"]:
        values = [""]*len(LABELS[name])
    elif name=="table":
        if not b["camera_online"]:
            status = "Disconnected"
        elif b["blocker"] or b["camera_blocker"]:
            status = "Blocked"
        else:
            status = "Detected" if b["on_target"] else "No signal"
        values = [status,f"{.01*round(100*b['half_wave_deg']):.2f}°"]
        values += [f"{round(v*1e6)*.001:.3f} mm" for v in b["spot_uv_m"]] if b["on_target"] else ["—","—"]
        values += [f"{1e6*b['camera_W']:.3f} µW" if b["camera_online"] else "—",
                   energy if b["meter_usb"] else "No USB"]
        values += [f"{.1*round(1e7*v):.1f} µm" for v in b["sample_uv_m"]] if b["sample_W"] else ["—","—"]
        values.append(f"{1e6*b['sample_W']:.2f} µW")
    elif name=="mirror":
        status = "Detected" if b["on_target"] else "Blocked" if b["blocker"] else "No signal"
        values = ["632.8 nm" if b["powered"] else "Off",status]
        measured = [*(b["spot_uv_m"] or (None,None)), b["spot_radius_m"], b["path_length_m"]]
        values += [f"{round(v*1e6)*.001:.3f} mm" if b["on_target"] and v is not None else "—"
                   for v in measured]
    instruments.update({"Beam "+key:value for key,value in zip(LABELS[name],values)})
    return instruments
