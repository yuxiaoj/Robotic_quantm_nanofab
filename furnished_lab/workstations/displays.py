"""Reference data and saved jobs for the four desktop displays."""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from rooms.artwork import face
from rooms.screens import acquisition, taskbar


def probe_image():
    """Reflected-light view of four probe tips over a patterned die."""
    image = Image.new("RGB", (1420, 810), "#625582")
    draw = ImageDraw.Draw(image)
    pad = "#cfb594"
    for x in range(-490, 1600, 600):
        for y in range(-115, 1110, 520):
            draw.rectangle((x-285, y-243, x+285, y+243), "#75639e", "#bcb0d8", 3)
            draw.rectangle((x-274, y-232, x+274, y+232), outline="#596985", width=5)
            for sign in (-1,1):
                for row in (-1,1):
                    a,b = x+151*sign, y+107*row
                    draw.line((a,b, x+116*sign,b, x+48*sign,y+14*row, x,y+14*row),
                              fill=pad, width=13)
                    draw.rectangle((a-45, b-41, a+45, b+41), pad, "#eadebf", 2)
                    draw.rectangle((a-32, b-30, a+32, b+30), outline="#bea17b", width=1)
                    for a,b in ((x+227*sign,y+179*row),(x+60*sign,y+86*row)):
                        draw.line((a-10,b,a+10,b),pad,3)
                        draw.line((a,b-10,a,b+10),pad,3)
            draw.rectangle((x-16,y-10,x+16,y+10), "#b8aaba", pad, 1)
    for tip, handle in (((548,300),(-60,96)), ((872,289),(1031,-305)),
                        ((570,502),(374,1133)), ((860,504),(1505,657))):
        v = np.subtract(handle,tip)
        side = np.array([-v[1],v[0]])/np.linalg.norm(v)
        base = np.array(handle)
        draw.polygon((tip, tuple(base-side*61), tuple(base+side*53)), "#3e344b")
        draw.polygon((tip, tuple(base-side*52), tuple(base+side*20)), "#252737")
        draw.polygon((tip, tuple(base-side*40), tuple(base-side*23)), "#838091")
    # Vignetting and spatially correlated focus falloff, followed by camera noise.
    y,x = np.mgrid[-405:405,-710:710]
    field = 1.13 - .23*((x/730)**2+(y/540)**2)
    pixels = np.asarray(image.filter(ImageFilter.GaussianBlur(1.8)), dtype=float)
    rng = np.random.default_rng(122)
    pixels = pixels*field[...,None] + rng.normal(0,2,field.shape)[...,None]
    image = Image.fromarray(pixels.clip(0,255).astype("uint8"))
    draw = ImageDraw.Draw(image)
    draw.line((1220,752,1375,752), "white", 6)
    draw.text((1375,736),"100 µm",font=face(20,"bold"),anchor="rb",fill="white")
    return image


def process_job(etch):
    """Recipe previews stay valid across load, run, unload and manual resets."""
    heading = "XACTIX   |   XETCH X3" if etch else "Heidelberg Instruments   |   MLA150"
    action = "Etch sequence" if etch else "Exposure job"
    accent = "#275895" if etch else "#ac2940"
    background, ink = "#c2cad1", "#253343"
    image = Image.new("RGB",(1920,1080),background)
    d = ImageDraw.Draw(image)

    def text(x,y,value,size=24,colour=ink,style="sans",anchor="lm"):
        d.text((x,y),value,font=face(size,style),fill=colour,anchor=anchor)

    d.rectangle((0,0,1919,53), accent)
    text(18,25,heading+"     –     "+action,25,"white","bold")
    text(1881,26,"−        □        ×",22,"white",anchor="rm")
    d.rectangle((0,54,1919,102), "#e7eaed")
    text(17,78,"File      Edit      View      Job      System      Service      Help",21)
    for i,title in enumerate(("System","Recipe","Journal","Diagnostics")):
        x=14+165*i
        d.rectangle((x,114,x+164,158),accent if i==1 else "#e5eaee",outline="#81909a")
        text(x+82,135,title,21,"white" if i==1 else ink,anchor="mm")
    d.rectangle((15,169,1205,961), "#132737",outline=ink)
    grid, faint, trace = "#315469", "#b4d7e8", "#88edf0"
    if etch:
        text(65,217,"Chamber pressure   |   Sequence preview",27,"white","bold")
        text(1158,217,"kPa",24,faint,anchor="rm")
        for i in range(6):
            y=801-i*98
            d.line((140,y,1140,y),grid,2)
            text(124,y,str(20*i),21,faint,"mono","rm")
        for i in range(9):
            x=140+i*125
            d.line((x,310,x,810),grid,2)
            text(x,834,str(5*i),20,faint,"mono","mm")
        times = np.linspace(0,40,700)
        pressure = (.8 + 100.5*np.exp(-np.maximum(0,times-1)/.7)
                    + 100.5*(1-np.exp(-np.maximum(0,times-35)/.7)))
        d.line(list(zip(140+25*times,801-4.9*pressure)),trace,4)
        for x,label in ((174,"Pump"),(265,"Etch"),(1015,"Vent")):
            text(x,269,label,21,faint)
            for y in range(296,793,18):
                d.line((x,y,x,y+6),"#8bacb7",2)
        text(619,894,"Elapsed time  (s)",22,faint,anchor="mm")
        values = (("Carrier","100 mm wafer"),("Material","Silicon"),("Cycles","1"),
                  ("Duration","30.0 s"),("Pump target","0.8 kPa"))
        sequence = ("Pump chamber","Run etch cycle","Vent chamber")
    else:
        text(45,210,"Alignment grid   |   Field preview",27,"white","bold")
        text(1147,212,"1 : 1",22,faint,"mono","rm")
        for i in range(11):
            y = 289+i*56
            x = 318+i*56
            d.line((84,y,1144,y),grid)
            d.line((x,261,x,865),grid)
            text(x,890,str(i-5),18,faint,"mono","mm")
            text(78,y,str(5-i),18,faint,"mono","rm")
        d.rectangle((318,289,878,849),outline=trace,width=3)
        for i in range(5):
            for j in range(5):
                x,y=374+112*i,345+112*j
                d.rectangle((x-48,y-48,x+48,y+48),outline="#4792ba",width=3)
                for sign in (-1,1):
                    d.line((x+sign*6,y,x+sign*27,y),trace,3)
                    d.line((x,y+sign*6,x,y+sign*27),trace,3)
        d.line((596,272,596,860),"#ec6474",2)
        d.line((307,569,891,569),"#ec6474",2)
        text(1055,891,"X / mm",22,faint)
        values = (("Pattern","Alignment grid"),("Substrate","10 × 10 mm"),
                  ("Fields","1"),("Write time","10.0 s"),("Stage X, Y","150, 150 mm"))
        sequence = ("Load substrate","Align field","Expose pattern")
    d.rectangle((1220,169,1904,961), "#e2e7eb",outline="#8596a0")
    text(1255,210,action,32,ink,"bold")
    text(1255,257,"Saved recipe",22)
    for i,(key,label) in enumerate(values):
        y = 331+i*65
        text(1257,y,key)
        d.rectangle((1502,y-23,1865,y+23),"#ffffff","#99a6b2")
        text(1521,y,label,23)
    text(1257,676,"Sequence",23,ink,"bold")
    for i,label in enumerate(sequence):
        y=739+55*i
        d.rectangle((1255,y-25,1865,y+25), "#f7f8f9" if i%2==0 else "#ecf0f2")
        text(1275,y,str(i+1),20,accent,"mono")
        text(1320,y,label,22)
    text(24,997,heading,20)
    text(1882,997,"Recipe loaded        |        Local panel control",21,ink,anchor="rm")
    taskbar(d,"XETCH X3" if etch else "MLA150")
    return image


@lru_cache(maxsize=4)
def desktop(software):
    if software in ("tem","sem"):
        from physical_em.room import display
        return display(software)
    if software == "probe":
        image = acquisition()
        image.paste(probe_image(), (31,134))
        d = ImageDraw.Draw(image)
        d.rectangle((5,94,710,123),"#20252c")
        d.text((22,106),"Reference image     •     Probe station",font=face(18),anchor="lm")
        return image
    if software == "optics":
        return acquisition(spectrum=True)
    if software in ("xetch","mla"):
        return process_job(software=="xetch")
    raise ValueError(f"Unknown console software {software}")
