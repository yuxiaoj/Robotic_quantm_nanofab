"""Glazed storage wall, gas cylinders, rolling cart and wet-side storage."""
from math import cos, pi, sin
from random import Random

import numpy as np

from ..cartons import skin
from ..decals import decal
from .litho import CABINET_BAY, HOOD_FRONT
from .litho_props import (FRONT, SIDE, basin, bend, bolt, bottle,
                          foil_scrap, hinge, print_label, pull, ribbed, ring, swatch, wrap_label)
from .litho_wet import box

GLAZING_X = .461
STORAGE_START = .077
STORAGE_END = STORAGE_START + 4*CABINET_BAY
SPLIT = 1.12


def shelf_heights(bay):
    # The last two bays have more headroom below the upper-middle shelf.
    extra = .032 if bay >= 3 else 0.
    return .109,.445,.796,SPLIT+.014,1.461+2*extra,1.803+extra


def build(r):
    from .litho_inventory import stock
    r.material("mint_tape","86bfaf",rough=.61,style="paper")
    r.material("cyan_tape","168597",rough=.63,style="paper")
    for k in range(4):
        pos=(GLAZING_X,STORAGE_START+(k+.5)*CABINET_BAY,0)
        case=r.body("glazed_bay_"+str(k+1),pos,pi/2)
        cabinet(r,case,k+1)
        stock(r,case,k)
    cylinders(r)
    cart(r)
    spill_station(r)


def cabinet(r,b,k):
    half=CABINET_BAY/2
    b.box((0,.263,.047),(2*half-.005,.344,.094),"cabinet",.0036)
    b.box((0,.44,1.08),(2*half-.005,.025,2.032),"cabinet",.003)
    for z in (*shelf_heights(k),2.128):
        b.box((0,.234,z-.011),(2*half-.031,.39,.022),"cabinet",.0019)
    b.box((0,.029,SPLIT),(2*half-.032,.034,.02),"cabinet",.0013)
    for s in (-1,1):
        b.box((s*(half-.0125),.227,1.095),(.021,.424,2.059),"cabinet",.0019)
        b.box((s*(half-.013),.016,1.098),(.021,.027,2.055),"cabinet",.0015,collide=False)
        b.box((s*(half-.131),.089,.042),(.035,.006,.044),"charcoal",.0034,collide=False)
        for y in (.064,.394):
            for z in np.arange(.147,2.056,.032):
                b.cyl((s*(half-.023),y,z),.0019,.00091,"charcoal",
                      rot=SIDE,collide=False,n=8)
        for level,(bottom,height) in enumerate(((.091,SPLIT-.095),(SPLIT+.004,2.117-SPLIT))):
            leaf(r,b,k,s,bottom,height,level==1)


def leaf(r,b,k,s,bottom,height,upper):
    suffix="left" if s<0 else "right"
    name=f"storage_{k}_{'upper' if upper else 'lower'}_{suffix}"
    width=CABINET_BAY/2-.018
    d=r.body(name,(s*(width+.003),-.022,bottom),mass=5.8,parent=b.name,
             joint=hinge((0,0,s),(0,1.797),.423,.261))
    x=-s*width/2
    t=.059
    for offset in (t/2,width-t/2):
        d.box((-s*offset,.014,height/2),(t,.026,height),"cabinet",.0014)
    for dz in (.0295,height-.0295):
        d.box((x,.014,dz),(width-2*t+.001,.026,.059),"cabinet",.001)
    d.box((x,.016,height/2),(width-.113,.0042,height-.111),"sash",.00084)
    for u in (.06,width-.06):
        d.box((-s*u,.013,height/2),(.004,.0036,height-.118),"charcoal",.00072,collide=False)
    for z in (.06,height-.06):
        d.box((x,.013,z),(width-.116,.004,.004),"charcoal",.0008,collide=False)
    grip_z=.116 if upper else height-.107
    pull(d,-s*(width-.035),.003,grip_z,.105,.032)
    for z in (.12,height-.118):
        for i in range(-2,3):
            d.cyl((0,0,z+i*.014),.0063,.0133,"steel",.00062,collide=False)
    if upper:
        text=("MASK BOXES","OPTICS","GLASSWARE","CHEMICAL CABINET")[k-1]
        mat="paper" if k>1 else "mint_tape"
        d.box((x,.00081,.031),(.119,.00038,.019),mat,rot=(0,.022*s,0),collide=False)
        d.text(text,(x,.00057,.031),.0072,"black",FRONT,font="bold")
        if k==1 and s==1:
            # Two torn pieces of tape wrapping over the bottom of the rail.
            for dx,length in ((.118,.098),(.224,.023)):
                vertices=[]
                for i in range(21):
                    u=-width+dx+length*(i/20-.5)
                    top=.014 if length<.05 else .045+.014*sin(i*.173)+.002*cos(i*4.55)
                    vertices.extend([(u,.013,-.0003),(u,.0014,-.0001),
                                     (u,.00071,.0017),(u,.00057-.00026*sin(i*4.14),top)])
                d.mesh(vertices,[(i+j,i+4+j,i+5+j,i+1+j)
                                 for i in range(0,80,4) for j in range(3)],"cyan_tape")
    if k>=2 and not upper:
        print_label(r,d,"barcode",(x+.015,.00084,height-.043),.032,.015)
        d.text("STOCK     "+str(k),(x+.012,.00064,height-.023),.0068,"black",FRONT)


def handled_jug(r,name,pos,yaw,scale=1.):
    h=.259*scale
    b=bottle(r,name,pos,h,.071*scale,"ldpe","white","",yaw,neck=.284)
    pts=[(.025,0,.206),(.083,0,.212),(.103,0,.198),(.105,0,.128),(.097,0,.094),(.061,0,.086)]
    bend(b,[np.asarray(p)*scale for p in pts],.0089*scale,"ldpe",collide=True)
    return b


def open_box(r,name,pos,yaw,w,d,h,flap=.069):
    b=r.body(name,pos,yaw,mass=.169)
    basin(b,(0,0,0),(w,d,h),"cardboard",.003,0)
    for s,angle in ((-1,.399),(1,.571)):
        b.box((s*(w+flap*sin(angle))/2,0,h+.5*flap*cos(angle)),
              (.003,d-.006,flap),"cardboard",.0012,rot=(0,s*angle,0))
    b.box((0,-d/2-.0014,h/2),(.056,.0004,h*.992),"fb_tape",.00013,collide=False)
    print_label(r,b,"barcode",(-.016,-d/2-.00168,h*.703),w*.552,.037)
    foil_scrap(r,name+"_film",b.point((0,0,.0034)),(w*.81,d*.82,h*.861),yaw,mat="pe_bag")
    return b


def cylinders(r):
    from .litho_cylinders import install
    install(r,STORAGE_END)
    open_box(r,"gas_box",(.445,STORAGE_END+.151,.0002),pi/2+.041,.167,.191,.308)
    water=r.body("water_carboy",(.639,STORAGE_END+.359,.0002),mass=13.2)
    water.cyl((0,0,.194),.131,.388,None)
    shape=[(0,.019),(.085,.004),(.102,0),(.122,.014),(.127,.047)]
    for z in (.068,.181,.283,.354):
        shape.extend([(.128,z-.012),(.133,z),(.128,z+.011)])
    shape.extend([(.121,.377),(.099,.393),(.047,.41),(.027,.425),(.026,.446),(0,.449)])
    water.lathe((0,0,0),shape,"water_jug",n=64)
    ribbed(water,(0,0,.451),.032,.029,"ultramarine",teeth=54)
    water.cyl((0,0,.4661),.02,.002,"red",.00044,collide=False)


def folded_stack(cloth):
    """Three folded wipes bearing the dispenser. Round returns at the front,
    open edges at the back. Only the unloaded margin lifts and ruffles.
    """
    cloth.box((0,0,.0105),(.183,.189,.021),None)
    # A folded YZ section from the back, around the nose and back again.
    arm = np.r_[np.linspace(.093,-.048,8), np.linspace(-.053,-.090,9)]
    turn = np.linspace(0,pi,9)[1:-1]

    def layer(radius):
        y = np.r_[arm,arm[-1]-radius*np.sin(turn),arm[::-1]]
        z = np.r_[np.full(len(arm),radius),radius*np.cos(turn),np.full(len(arm),-radius)]
        return y, z

    outside, inside = layer(.00345), layer(.00042)
    y, z = (np.r_[a,b[::-1]] for a,b in zip(outside,inside))
    free = np.clip((-y-.031)/.061,0.,1.)**2
    n = len(y)
    for j,mat in enumerate(("aged_label","paper","paper")):
        vertices,faces = [],[]
        for i,u in enumerate(np.linspace(-.5,.5,31)):
            x = .182*u + .0029*sin(j*3.74) + .0013*np.sin(y*96+j+11*u)
            edge = .0048*sin(7*u+j*.52)+.0017*sin(19*u+.24)
            depth = y + free*(edge+.0061*u*(j-1))
            height = .0035+.007*j+z
            height *= 1.+free*(.134*sin(11*u)+.068*sin(31*u)+.296*abs(2*u)**5)
            vertices.extend(zip(x,depth,height))
            if i:
                for k in range(n):
                    a, b = i*n+k, i*n+(k+1)%n
                    faces.append((a-n,b-n,b,a))
        for k in range(n//2-1):
            section = (k,k+1,n-2-k,n-1-k)
            faces.append(section[::-1])
            faces.append(tuple(len(vertices)-n+p for p in section))
        cloth.mesh(vertices,faces,mat,True)


def cart(r):
    floor=0.
    low,high=.282,1.011
    b=r.body("reagent_cart",(1.193,4.522,floor),.012,mass=10.2,friction=.58)
    for j,y in enumerate((-.214,.214)):
        for i,x in enumerate((-.38,.38)):
            b.box((x,y,(high+low)/2),(.047,.049,high-low),"cart",.007)
            b.box((x,y,low-.047),(.061,.063,.024),"steel",.0043)
            caster(r,b,2*j+i,x,y)
    for z in (low,high):
        b.box((0,0,z-.025),(.829,.491,.05),"cart",.008)
        for s in (-1,1):
            b.box((s*.4,0,z+.013),(.029,.479,.04),"cart",.008)
            b.box((0,s*.232,z+.013),(.82,.025,.04),"cart",.008)
    bend(b,[(.38,-.201,high),(.483,-.2,high),(.497,-.18,high),
            (.497,.175,high),(.486,.196,high),(.399,.199,high)],.022,"cart",collide=True)
    for j,(x,y) in enumerate(((-.234,-.092),(-.114,.105),(-.045,-.092))):
        bottle(r,f"cart_reagent_{j}",b.point((x,y,low+.0001)),.338,.087,
               "dark_glass","black","acetone",2.79-.248*j,neck=.305)
    handled_jug(r,"cart_jug",b.point((.185,-.042,low+.0001)),-1.021,1.09)
    # Flat kraft stock with a loose cream cover in the cart close-up.
    w,d,h = .19,.217,.055
    stock = r.body("cart_stock",b.point((-.259,.048,high+.0002)),.152,mass=75*w*d*h)
    skin(stock,(w,d,h),"parcel_buff",Random(stock.name),False)
    stock.box((0,0,h*.5),(w,d,h),None)
    swatch(stock,"aged_label",lambda u,v:(w*u-.0023*v,d*v+.0021*u,
                                         h+.00016+.0045*(.5-v)**9*(u+.5)**7),20,21)
    print_label(r,b,"cart_tray",(0,0,high+.000052),.782,.44,0,rough=.513)
    blue=box(r,"cart_kimwipe",b.point((-.062,.067,high+.0002)),
             (.249,.116,.089),"cart_stock",-1.686)
    def blue_side(u,v):
        crease = np.exp(-((u+.425-.079*v)/.034)**2)
        belly = (.25-v*v)*(.007+.0015*sin(9*u)-.0042*crease)
        return -.248*u, .05809+belly, .0445+.0879*v
    decal(r,blue,"litho_cart_stock",blue_side,cols=63,rows=12,rough=.38)
    cloth=r.body("duster",b.point((.122,.05,high+.0002)),-.068,mass=.065)
    folded_stack(cloth)
    box(r,"cart_kimtech",b.point((.123,.099,high+.0213)),(.14,.113,.088),"kimwipe",-.177)
    dab=foil_scrap(r,"duster_scrap",b.point((.289,.12,high+.0002)),
                   (.127,.119,.055),.273,"aged_label")
    dab.box((0,0,.0042),(.078,.064,.008),"paper",.0037,collide=False)
    slide=r.body("cart_clip",b.point((.328,-.172,high+.0002)),.346,mass=.024)
    slide.box((0,0,.004),(.054,.031,.008),"amber",.0021)
    slide.box((-.005,0,.009),(.042,.034,.002),"steel",.0007)
    for x in (-.022,.014):
        slide.box((x,0,.0109),(.0031,.034,.002),"aluminum",.00087,collide=False)
    r.material("nitrile","3993be",rough=.439,style="rubber")
    glove=foil_scrap(r,"glove",b.point((.295,-.018,high+.0002)),
                     (.117,.152,.084),-.143,"nitrile")
    for j in range(4):
        x=.022*j-.042
        length=.046+.016*cos(j-.76)
        bend(glove,[(x,-.026,.019),(x+.003,-length,.008),
                    (x+.012,-length-.012,.011),(x+.017,-length-.011,.026)],
             .0079,"nitrile",sides=14)
        glove.sphere((x+.017,-length-.011,.026),(.0079,.0081,.0062),"nitrile",collide=False)


def caster(r,b,k,x,y):
    # The axle trails the vertical spindle. Rolling contact steers each
    # caster when a push changes the direction of travel.
    angle=(-.283,.253,.077,-.176)[k]+(pi if k%2 else 0)
    hub=r.body(f"cart_swivel_{k}",(x,y,.216),angle,parent=b.name,mass=.394,
               joint=hinge((0,0,1),(-pi,pi),.004,.036))
    hub.cyl((0,0,0),.041,.017,"stainless",.003)
    hub.box((-.011,0,-.012),(.065,.066,.014),"steel",.0038)
    for side in (-1,1):
        hub.box((-.022,.029*side,-.063),(.043,.006,.105),"steel",.002,
                rot=(0,.23,0))
        hub.cyl((-.034,.029*side,-.117),.021,.006,"steel",.0015,FRONT)
    hub.cyl((-.034,0,-.117),.006,.084,"steel",.00072,FRONT,False)
    bolt(hub,(-.034,-.033,-.117),.0071,front=True)
    wheel=r.body(f"cart_wheel_{k}",(-.034,0,-.117),parent=hub.name,mass=.537,
                 joint=hinge((0,1,0),(-pi,pi),.001,.058))
    # A crowned tire contacts the floor in one spot, letting the caster
    # pivot there. A cylinder would scrub along the entire axle width.
    wheel.sphere((0,0,0),(.0989,.022,.0989),None)
    wheel.cyl((0,0,0),.0989,.044,"warm_grey",.009,FRONT,False,n=56)
    wheel.cyl((0,0,0),.071,.046,"lid",.003,FRONT,False)
    for side in (-1,1):
        ring(wheel,(0,side*.023,0),.077,.066,.0013,"steel",FRONT)
        ring(wheel,(0,side*.023,0),.032,.011,.0031,"steel",FRONT)


def spill_station(r):
    for i,(x,y) in enumerate(((.25,HOOD_FRONT-.242),(.625,HOOD_FRONT-.26))):
        b=r.body("spill_kit_"+str(i),(x,y,.00023),rot=-.613+.432*i,mass=3.945)
        b.cyl((0,0,.201),.144,.402,None)
        b.lathe((0,0,0),[(0,.009),(.128,0),(.138,.012),(.149,.358),(.153,.385),
                         (.152,.407),(0,.404)],"cap_white")
        for z in (.328,.37,.399):
            ring(b,(0,0,z),.155,.146,.009,"cap_white")
        b.cyl((0,0,.402),.144,.012,"white",.0019)
        wrap_label(r,b,"warning",(0,0,.225),.146,.127,1.39)
        if not i:
            b.box((0,0,.41),(.201,.204,.003),"aged_label",.001,rot=.182)
            print_label(r,b,"spill",(0,0,.41164),.197,.202,.182)
    h=r.bodies["hood_1"]
    for k in range(2):
        t=r.body("bath_tray_"+str(k),h.point((-.21,.367,.081*k)),mass=1.16)
        t.box((0,0,.04),(.378,.33,.08),"steel",.0046)
        t.box((0,0,.074),(.394,.34,.013),"stainless",.0031,collide=False)
    v=r.body("waste_bin",h.point((.253,.301,0)),.06,mass=.625)
    basin(v,(0,0,0),(.318,.393,.22),"ldpe",.007,.012)
    handled_jug(r,"waste_bottle",v.point((.021,.019,.0071)),.84,1.328)
