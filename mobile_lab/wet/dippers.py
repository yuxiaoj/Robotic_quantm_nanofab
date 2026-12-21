"""PTFE carriers with open wells, edge grooves and wafer supports."""
from math import pi, sin, cos

from .geometry import annulus, body, box, cylinder, perforated, shape, turned


CHIP = "wet/dipper0"
SLOT = "wet/dipper1"
SMALL = "wet/dipper2"
WAFER = "wet/dipper3"
DIPPERS = (CHIP,SLOT,SMALL,WAFER)
NAMES = dict(zip(DIPPERS,('Style 11 basket','Style 2 slots','3 inch wafer','4 inch wafer')))
SLOTS = [(x,y) for x in (-.013,0.,.013) for y in (-.008,0.,.008)]
PTFE = dict(priority='2',friction='.10 .00001 .000001',condim='3',
            solimp='.9998 .9999 .00002',solref='.002 1')


def slotted(world,pos):
    """Three open channels with three pairs of opposing grooves in each."""
    obj=body(world,SLOT,(pos[0],pos[1],pos[2]+.0003),.022,
             (.008,0,.024),(.000029,.000033,.000005))
    for x in (-.013,0.,.013):
        for side in (-1,1):
            box(obj,(x+side*.005775,0,.004),(.00145,.028,.008),'ptfe',**PTFE)
            edge=x+side*.00454
            box(obj,(edge,0,.00075),(.00102,.028,.0015),'ptfe',**PTFE)
            low=-.014
            for high in (-.00833,-.00033,.00767,.014):
                box(obj,(edge,(low+high)/2,.00475),(.00102,high-low,.0065),'ptfe',**PTFE)
                low=high+.00066
    for side in (-1,1):
        box(obj,(0,side*.016,.004),(.039,.004,.008),'ptfe',**PTFE)
        for x in (-.017,.017):
            shape(obj,'sphere',(x,side*.016,.0002),(.0005,),'ptfe',**PTFE)
    box(obj,(.0215,0,.004),(.004,.036,.008),'ptfe',**PTFE)
    cylinder(obj,(.022,0,.061),.003,.108,'ptfe')


def dipper(root,name,pos):
    world=root.find('worldbody')
    if name==SLOT:
        slotted(world,pos)
        return
    small=name==CHIP
    r={CHIP:.0175,SMALL:.0445,WAFER:.056}[name]
    inner=.0162 if small else r-.003
    floor=.002 if small else .004
    rim=.0072 if small else .013
    stem=.0136 if small else r+.0028
    handle_radius=.00235 if small else .00475
    length=.118 if small else .236
    mass={CHIP:.009,SMALL:.084,WAFER:.111}[name]
    moments=(.000014,.000014,.0000013) if small else (.00058,.00051,.00021)
    obj=body(world,name,pos,mass,(0,stem*.39,length*.20),moments)
    if small:
        # A planar central contact patch supports all four chip corners.
        # Box-on-cylinder edge contacts can otherwise rock a thin loose chip.
        box(obj,(0,0,floor-.0003),(.024,.024,.0006),name='wet/basket_floor',**PTFE)
        cylinder(obj,(0,0,.001),r,.0016,**PTFE)
        for i in range(3):
            t=(i/3+.25)*2*pi
            shape(obj,'sphere',(.014*cos(t),.014*sin(t),.0006),(.0006,),**PTFE)
    else:
        cylinder(obj,(0,0,.0022),r,.0036,**PTFE)
        for i in range(3):
            t=(i/3+.25)*2*pi
            shape(obj,'sphere',(.83*r*cos(t),.83*r*sin(t),.001),(.001,),**PTFE)
    perforated(root,obj,r,floor,.0045 if small else .014,.00125 if small else .0041)
    gap=0. if small else .113
    turned(root,obj,'lip',[(inner,floor),(r,floor),(r,rim-.0006),(r-.0004,rim),
           (inner+.0004,rim),(inner,rim-.0006)],'ptfe',gap=gap)
    annulus(obj,inner,r,floor,rim,20,gap,**PTFE)
    if small:
        box(obj,(0,.0125,.0046),(.018,.006,.0052),'ptfe',**PTFE)
    else:
        cylinder(obj,(0,stem,.0062),.0062,.0116,'ptfe',**PTFE)
        # Three raised pads leave a gap for the lower blade of a wafer gripper.
        for i in range(3):
            t=(i/3+.25)*2*pi
            at=(inner*.67*cos(t),inner*.67*sin(t),.0055)
            cylinder(obj,at,.0023,.003,'ptfe',False)
            shape(obj,'sphere',at,(.0015,),**PTFE)
    cylinder(obj,(0,stem,floor+length/2),handle_radius,length,'ptfe',
             name=name+'/handle',friction='.62 .0004 .000012',solref='.003 1')
