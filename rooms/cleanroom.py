"""Panelled cleanroom bays. Positions are relative to the native instrument."""
from math import pi

import numpy as np

from .props import BACK
from .cleanroom_equipment import neighbours


AMBER = {"mla", "sink_1", "spin", "squeeze", "multi_hotplate"}
PANEL = 1.2192


def palette(r):
    r.floor_mat = r.material("cr_terrazzo", "c2baa8", rough=.31, style="vinyl")
    r.material("cr_shell", "deded9", .09, .225, "paint")
    r.material("cr_frame", "c6c7bf", .53, .29, "brushed")
    r.material("cr_gasket", "87867c", rough=.49, style="rubber")
    r.material("cr_grille", "b6b7ae", .12, .47, "acoustic")
    r.material("cr_glazing", "f9fbfa", rough=.036, style="glass", transmission=.99)
    r.material("cr_lamp", "ffcc69" if r.name in AMBER else "eef5ff",
               rough=.21, style="flat", emission=5.)
    r.material("cr_strip", "faf8e4", rough=.32, style="flat", emission=2.)
    r.material("cr_green", "1c615c", .2, .29, "paint")
    r.material("cr_teal", "537776", .2, .31, "paint")
    r.material("cr_ivory", "dbd5c3", .12, .38, "paint")
    r.material("cr_digits", "ff2039", .02, .23, "flat", emission=1.35)


def shell(r):
    """Flush aluminium reveals, glazed service chase and front airlock."""
    x0, x1, y0, y1 = r.bounds
    w, depth, h = x1-x0, y1-y0, r.ceiling-r.floor
    y = (y0+y1)/2
    b = r.body("walls", (0,0,r.floor))
    b.box((0,y+.37,-.08), (w+.17,depth+.82,.16), r.floor_mat)
    for side in (-1,1):
        x = side*(w/2+.035)
        b.box((x,y+.37,h/2),(.07,depth+.74,h),"cr_shell",.002)
        for t in np.arange(y1,y0,-PANEL):
            b.box((x-.038*side,t,h/2),(.008,.031,h),"cr_frame",.001,collide=False)
        for z in (.06,1.99):
            b.box((x-.038*side,y,z),(.008,depth,.103 if z<1 else .021),
                  "cr_frame",.001,collide=False)
    lower = 1.11 if r.name=="sink_1" else 1.02
    sill = 1.97
    for i in range(6):
        x = (i-2.5)*PANEL
        # Glazed strips in the left wall of the lithography bay.
        window = i in (0,1,4,5) or (i==2 and r.name=="sink_1")
        if window:
            for a,c in ((0,lower),(sill,h)):
                b.box((x,y1+.035,(a+c)/2),(PANEL,.07,c-a),"cr_shell",.001)
            b.box((x,y1+.018,(lower+sill)/2),
                  (PANEL-.008,.009,sill-lower),"cr_glazing",.0007)
        else:
            b.box((x,y1+.035,h/2),(PANEL,.07,h),"cr_shell",.001)
        for z in (lower,sill):
            b.box((x,y1-.005,z),(PANEL,.018,.029),"cr_frame",.001,collide=False)
            b.box((x,y1-.015,z),(PANEL,.002,.013),"cr_shell",.0004,collide=False)
        b.box((x-PANEL/2,y1+.015,h/2),(.038,.062,h),"cr_frame",.002,collide=False)
        b.box((x-PANEL/2,y1-.017,h/2),(.023,.003,h),"cr_shell",.0008,collide=False)
    b.box((0,y1+.719,h/2),(w,.045,h),"cream")
    b.box((0,y1+.37,h),(w,.74,.05),"cr_shell",collide=False)
    # Hard-plumbed services and pipe clamps behind the glazing.
    chase = r.body("service_chase",(0,y1,r.floor))
    for side in (-1,1):
        for k in range(4):
            x = side*(1.58+.144*k)
            radius = (.034,.029,.043,.025)[k]
            chase.cyl((x,.35,1.36),radius,2.72,("steel","copper","silver","steel")[k],
                      collide=False)
            chase.cyl((x,.35,1.61-.055*k),radius+.001,.077,
                      ("cr_green","blue","yellow","cr_teal")[k],collide=False)
            for z in (1.34,1.84):
                chase.cyl((x,.35,z),radius+.007,.022,"chrome",.001,collide=False)
        for z in (1.34,1.84):
            chase.box((side*1.77,.408,z),(.87,.042,.041),"steel",.001,collide=False)
        x = side*2.81
        chase.box((x,.44,1.1),(.71,.26,1.48),"cr_ivory",.007,collide=False)
        chase.box((x,.306,1.52),(.55,.007,.22),"black",.002,collide=False)
        for k in range(4):
            chase.box((x-.194+.124*k,.293,1.53),(.089,.019,.145),"charcoal",.002,collide=False)
            chase.box((x-.194+.124*k,.282,1.55),(.076,.003,.045),"lcd",.001,collide=False)
        r.lights.append(((x,y1+.33,r.ceiling-.075),(.85,.29),(1.,.74,.42),7.))
    for x in (-1,1):
        b.box((x*(w/4+.252),y0-.04,h/2),(w/2-.504,.08,h),"cr_shell")
        b.box((x*.503,y0,1.072),(.031,.089,2.144),"cr_frame",.002)
    b.box((0,y0-.042,(h+2.144)/2),(1.008,.084,h-2.144),"cr_shell")
    b.box((0,y0,2.14),(1.035,.089,.032),"cr_frame",.002)
    b.box((0,y0+.03,2.328),(.305,.06,.14),"white",.004,collide=False)
    b.text("EXIT",(0,y0+.0604,2.325),.082,"ledred",BACK,font="bold")
    door = r.body("airlock",(-.481,y0+.026,r.floor+.008),mass=38.,
                  joint=dict(type="hinge",axis=(0,0,1),range=(0,1.51),damping=5.,frictionloss=.8))
    door.box((.481,-.034,1.051),(.962,.054,2.102),"cr_shell",.003)
    door.box((.481,-.005,.164),(.941,.004,.29),"silver",.002,collide=False)
    door.box((.481,.039,1.05),(.818,.066,.085),"steel",.016)
    door.box((.481,.078,1.05),(.755,.019,.048),"anodized",.007,collide=False)
    door.box((.481,-.0066,1.482),(.264,.00072,.105),"paper",collide=False)
    door.text("AIRLOCK",(.481,-.0061,1.485),.035,"charcoal",BACK,font="bold")


def lighting(r):
    x0,x1,y0,y1 = r.bounds
    depth = y1-y0
    n = round(depth/.61)
    h = depth/n
    b = r.body("ffu_grid",(0,y1,r.ceiling))
    b.box((0,-depth/2,.033),(x1-x0,depth,.066),"cr_shell")
    color = (1.,.545,.083) if r.name in AMBER else (.90,.936,1.)
    if r.name in ("multi_hotplate","mla","sink_1"):
        color = (1.,.664,.155)
    station = r.name in ("multi_hotplate","mla","sink_1","sink_2","etcher_2")
    for col in range(6):
        x = (col-2.5)*PANEL
        b.box((x-PANEL/2,-depth/2,-.002),(.033,depth,.009),"cr_frame",.001,collide=False)
        for row in range(n):
            y = -(row+.5)*h
            if col==0:
                b.box((0,y-h/2,-.004),(x1-x0,.028,.008),"cr_frame",.001,collide=False)
            if (row==2 or row==5 or row==7 and col in (1,4) or station and row==0 and col in (1,2,3,4)):
                b.box((x,y,-.009),(1.173,.251,.023),"cr_frame",.003,collide=False)
                for j in (-1,1):
                    b.box((x,y+j*.061,-.021),(1.121,.082,.016),"cr_lamp",.006,collide=False)
                watts = 15 if r.name in AMBER else 11.
                if station:
                    watts *= 1.14 if row<3 else .9
                r.lights.append(((x,y+y1,r.ceiling-.031),(1.122,.201),color,watts))
            elif (row+col)%3!=0:
                b.box((x,y,-.003),(PANEL-.057,h-.065,.009),"cr_gasket",.001,collide=False)
                b.box((x,y,-.006),(PANEL-.071,h-.079,.007),"cr_grille",.001,collide=False)
    # Local pressure sockets and escutcheons break up the panel grid.
    for x,y in ((-.49,-1.89),(2.02,-3.13),(-2.25,-2.61)):
        b.cyl((x,y,-.010),.041,.011,"white",.002,collide=False)
        b.cyl((x,y,-.028),.012,.032,"steel",.002,collide=False)
        b.cyl((x,y,-.048),.024,.006,"aluminum",.001,collide=False)


def interior(r):
    back = 1.42 if r.name=="door" else 1.02
    r.bounds = (-3*PANEL,3*PANEL,-4.12,back)
    r.ceiling = r.floor+2.74
    palette(r)
    shell(r)
    lighting(r)
    neighbours(r)
