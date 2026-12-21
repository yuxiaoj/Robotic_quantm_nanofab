"""One of two WAFAB stations, a ventilated chemical cabinet and a glassware rack."""
from math import pi
from xml.etree.ElementTree import SubElement

import numpy as np

from ..native import install
from ..room import bench
from .dippers import DIPPERS, dipper
from .geometry import body, box, cylinder, shape
from .vessels import CUPS, BOTTLES, beaker, bottle


DECK = .914
TRAY_FLOOR = .007
RACK_X = -1.915
HOOD_X = 1.915
DROP_COUNT = 48


def station(task):
    return 'sink_2' if task in ('fab.etch_rinse','fab.bake_etch') else 'sink_1'


def tray_center(task):
    return (.586,-.276) if station(task)=='sink_2' else (-.141,-.302)


def rack(root,rng):
    world=root.find('worldbody')
    support=bench(world,RACK_X,-.059,1.30,.842,DECK)
    for x in (-.633,.633):
        box(support,(x,0,DECK+.018),(.023,.824,.036),'brushed')
    box(support,(0,.385,DECK+.08),(1.238,.046,.16),'brushed')
    box(support,(0,.014,DECK+.039),(1.24,.32,.078),'satin')
    for x in (-.595,.595):
        for y in (-.115,.142):
            cylinder(support,(x,y,DECK+.078),.004,.001,'steel',False)
    # Shuffling positions avoids indexing the choice by a fixed shelf location.
    for i,name in enumerate(rng.permutation(list(CUPS))):
        beaker(root,str(name),(RACK_X+(i-2.5)*.199,-.342,DECK+.00001),CUPS[name])
    for i,name in enumerate(rng.permutation(DIPPERS)):
        dipper(root,str(name),(RACK_X+(i-1.5)*.264,-.095,DECK+.07801))


def hood(root,rng):
    world=root.find('worldbody')
    cabinet=body(world,'wet/cabinet',(HOOD_X,0,0))
    box(cabinet,(0,.03,.438),(1.184,.825,.875),'clean_white')
    box(cabinet,(0,0,.895),(1.215,.924,.038),'brushed')
    for side in (-1,1):
        box(cabinet,(side*.29,-.391,.481),(.568,.019,.733),'white',False)
        box(cabinet,(side*.064,-.413,.699),(.016,.031,.142),'darkmetal',False)
        box(cabinet,(side*.577,.001,1.476),(.066,.894,1.124),'clean_white')
        box(cabinet,(side*.563,-.454,1.447),(.035,.015,1.064),'graphite',False)
    box(cabinet,(0,.407,1.414),(1.091,.084,1.),'white')
    for z in (1.017,1.205,1.393):
        box(cabinet,(0,.293,z),(1.089,.013,.173),'brushed')
    box(cabinet,(0,.049,1.808),(1.12,.716,.467),'clean_white')
    box(cabinet,(0,-.413,1.807),(1.096,.016,.463),'white')
    box(cabinet,(0,-.422,1.799),(1.025,.003,.234),'graphite',False)
    for j in range(10):
        box(cabinet,(0,-.433,1.695+j*.023),(.99,.012,.017),'brushed',False,euler='.34 0 0')
    cylinder(cabinet,(0,.14,2.51),.125,.983,'brushed',False)
    # Front sash slides in its own channel, clear of the head box and grille.
    sash=body(cabinet,'wet/sash',(0,-.368,DECK+.001))
    sash.set('gravcomp','1')
    SubElement(sash,'joint',name='wet/sash',type='slide',axis='0 0 1',
               range='0 .455',damping='5',frictionloss='2.4')
    SubElement(sash,'inertial',mass='3.3',pos='0 0 .31',diaginertia='.118 .439 .323')
    box(sash,(0,0,.34),(1.085,.007,.646),'glassware')
    box(sash,(0,0,.015),(1.085,.024,.030),'steel')
    for x in (-.235,.235):
        box(sash,(x,-.040,.043),(.014,.086,.05),'steel')
    cylinder(sash,(0,-.087,.060),.012,.496,'graphite',euler=f"0 {pi/2} 0")
    for i,name in enumerate(rng.permutation(list(BOTTLES))):
        bottle(root,str(name),(HOOD_X+(i-1)*.185,-.216,DECK+.00001),BOTTLES[name])


def build(root,task,seed):
    install(root,station(task),prefix='wet/',omit=('receiver',))
    # In the closed position the hinge stop carries the lid. Counting all
    # 24 planar rim segments as supports adds redundant coplanar constraints.
    for lid in ('wet/cap_left','wet/cap_right'):
        joint=root.find(f'.//joint[@name="{lid}"]')
        if joint is not None:
            joint.set('solreflimit','.002 1')
            SubElement(root.find('contact'),'exclude',body1='wet/base',body2=lid)
    asset=root.find('asset')
    for label,rgba in [('glassware','.83 .92 .97 .235'),('water','.32 .69 .79 .38'),
                       ('amberglass','.51 .173 .026 .87'),('ptfe','.88 .885 .867 1')]:
        SubElement(asset,'material',name='wet/'+label,rgba=rgba,shininess='.63',specular='.49')
    rng=np.random.default_rng(seed)
    rack(root,rng)
    if task in ('fab.develop', 'fab.write_develop'):
        # A nearly rigid floor caused spurious bounce on release of the 0.126 g chip.
        # Retain the PTFE friction and use a compliant chip-to-floor contact.
        SubElement(root.find('contact'), 'pair', geom1='sample_surface', geom2='wet/basket_floor',
                   condim='3', friction='.10 .10 .00001 .000001 .000001',
                   solref='.002 1', solimp='.90 .95 .00002')
    hood(root,rng)
    world=root.find('worldbody')
    tray=body(world,'wet/tray',(*tray_center(task),DECK+.0001),.68,
              (0,0,.008),(.0037,.0076,.0111))
    box(tray,(0,0,TRAY_FLOOR/2),(.357,.224,TRAY_FLOOR),'clean_white')
    for sign in (-1,1):
        box(tray,(sign*.176,0,.020),(.005,.224,.026),'clean_white')
        box(tray,(0,sign*.110,.020),(.347,.004,.026),'clean_white')
    for i in range(DROP_COUNT):
        shape(world,'sphere',(0,0,-.1),(.001,),'water',False,
              name=f'wet/fluid/drop{i}',rgba='.36 .68 .73 0')
