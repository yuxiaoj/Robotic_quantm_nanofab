"""Services and the neighbouring optical benches visible beyond the main tables."""
from collections import defaultdict
from math import atan2, cos, pi, sin

import numpy as np

from .architecture import socket
from .fabrication_props import hardware_box, hex_key, marker, palette, ring, shipping_box
from .optical_equipment import head, inventory, unit
from .optical_trim import flutes, rounded, scale, sticker, write
from .props import BACK, FRONT


def _floor_lines(r):
    """Ragged tape grid and marker hatching in photos 297 and 300.

    Each strip consists of hand-cut lengths. Chips remove the actual paper,
    exposing older strips at crossings and the adhesive left on the floor.
    """
    b = r.body("floor_tape")
    rng = np.random.default_rng(297)
    batches = defaultdict(lambda: ([],[]))

    def ribbon(left,right,mat):
        points,quads = batches[mat]
        start = len(points)
        n = len(left)
        points.extend(left)
        points.extend(right)
        quads.extend((i,i+1,i+1+n,i+n) for i in range(start,start+n-1))

    def strip(x,y,u,v,level,color="worn_tape",hatch=False):
        line = np.array((u-x,v-y,0))
        length = np.linalg.norm(line)
        axis = line/length
        side = np.array([-axis[1],axis[0],0.])
        origin = [x,y,r.floor+.00032+.000245*level]
        width = rng.uniform(.041,.048)
        at = 0
        while at+.025<length:
            span = min(length-at,.045+rng.random()**1.28*1.04)
            if level>=2:
                span = min(length-at,span+.37)
            n = max(4,int(span/.009))
            t = np.linspace(at,at+span,n)
            axis_path = origin+t[:,None]*axis
            wander = .0029*np.sin(t*7.53+x+y) + rng.uniform(-.0017,.0017)
            axis_path += wander[:,None]*side
            shear = rng.uniform(-1,1)**3*min(.54,.4*span/width)
            bias = np.linspace(.5,-.5,n)*width*abs(shear)
            edges = []
            for sign in (-1,1):
                extent = .5*width-rng.random(n)*.0011
                chips = rng.random(n)**32*(.008 if hatch else .018)
                # A series of small cuts followed by a longer peeled section.
                extent -= np.maximum(chips,.62*np.roll(chips,1))
                extent[[0,-1]] *= rng.uniform(.24,1,2)
                edge = axis_path+sign*extent[:,None]*side
                edge += (bias+shear*sign*extent)[:,None]*axis
                edges.append(edge)
            left,right = edges
            dust = (side+shear*axis)*(.00056+rng.random()*.0012)
            offset = [0,0,.000078]
            ribbon(left-dust-offset,right+dust-offset,"old_gum")
            ribbon(left,right,color)
            if hatch:
                for a in (.08,.823):
                    ribbon(left*(1-a)+right*a+offset,
                           left*(.90-a)+right*(a+.10)+offset,"marker_ink")
                for j in range(3,n-6,12):
                    if x<3.0 and .70<t[j]<1.05:
                        continue
                    tip = np.array([.9*left[j]+.1*right[j],.15*left[j+5]+.85*right[j+5]])
                    ribbon(tip+offset,tip+offset-axis*.0055,"marker_ink")
            at += span+rng.choice((0.,0.,.001,.008,.012,.061))
    for x in np.arange(-.62, 5.10, .298):
        strip(x,-1.13+rng.uniform(-.27,.29),x-.025+rng.uniform(-.015,.015),2.36,0)
    for y in np.arange(-.837, 2.37, .307):
        strip(-.61,y,5.034,y+rng.uniform(-.034,.046),1)
    for x in (4.025,4.094,4.226,4.297):
        strip(x+.045,-.092-rng.uniform(0,.14),x-.017,.57,2,hatch=True)
    strip(3.649,-.950,3.694,.476,2,hatch=True)
    strip(2.711,-.859,3.459,.527,2,hatch=True)
    strip(2.49,-1.13,2.876,-.427,3,"boundary")
    strip(2.878,-.426,3.608,.123,3,"boundary")
    strip(3.612,.125,3.66,1.69,3,"boundary")
    strip(3.66,1.692,5.20,1.73,3,"boundary")
    for mat,(verts,faces) in batches.items():
        b.mesh(verts,faces,mat)
    # The cold-head parking marks are offset from the original tile grid.
    for x,y,word in ((3.095,-.148,"COLD"),(3.152,-.042,"HEAD")):
        write(b,word,(x,y,r.floor+.00091),.016,atan2(1.386,.748))


def _panels(r):
    """Foil-backed R-Max panels printed with the blue insulation table."""
    b = r.body("thermal_break", (.669,r.bounds[3],.427))
    for x in (0,1.20):
        b.box((x,-.026,0), (1.199,.052,2.365), "white", .004)
        for y in (-.055,.0):
            b.box((x-.599,y,0), (.051,.001,2.36), "foil", collide=False)
        for z in (-.575,.465):
            y = -.0522
            b.text("Rmax   PRO", (x,y,z+.318), .119, "navy", FRONT, font="bold")
            b.box((x,y,z+.207), (.938,.00024,.049), "navy", collide=False)
            b.text("POLYISO   CONTINUOUS   INSULATION", (x,y-.00018,z+.207), .019,
                   "paper", FRONT, font="bold")
            b.box((x+.278,y,z+.075), (.354,.00022,.073), "navy", collide=False)
            b.text("R-Matte®  Plus - 3", (x+.278,y-.00018,z+.081),
                   .021, "label", FRONT, font="bold")
            for i,row in enumerate(("THICKNESS     R-VALUE", '1/2 inch        R-3.2',
                                    '3/4 inch        R-5.0', '1 inch          R-6.0',
                                    '1 1/2 inch      R-9.6', '2 inch         R-13.1')):
                h = z+.011-.044*i
                b.text(row, (x+.278,y,h), .018, "navy", FRONT, font="mono")
                b.box((x+.278,y,h-.023), (.356,.00017,.002), "navy", collide=False)
            # Printed wall-section sketch on the reverse side of the panel.
            for i in range(5):
                u = x-.413+.018*i
                top = z+.104-.016*i
                b.box((u,y,top-.110), (.003,.00022,.22), "navy", collide=False)
                b.box((u+.131,y,top-.035), (.272,.00022,.003),
                      "navy", rot=(0,.26,0), collide=False)
                b.box((u+.265,y,top-.176), (.002,.00022,.206), "navy", collide=False)
            for i,word in enumerate(("ROOF", "WALL", "FLOOR")):
                u=x-.379+i*.161
                b.box((u,y,z-.339), (.142,.00025,.063), "navy", collide=False)
                b.text(word, (u,y-.0002,z-.337), .017, "paper", FRONT, font="bold")


def _duct(r):
    """Permanent foil-lagged ventilation trunk with spiral seams and hung collars."""
    b = r.body("hvac_trunk")
    points = np.array([(2.78,3.129,.025), (2.78,3.117,.521),
                       (2.627,3.054,.721), (1.585,2.912,.951),
                       (.483,2.936,1.022), (.244,2.957,1.24), (.244,2.957,r.ceiling)])
    from .geometry import smooth_path
    centers = smooth_path(points, 18)
    tangents = np.gradient(centers, axis=0)
    tangents /= np.linalg.norm(tangents,axis=1,keepdims=True)
    n = 56
    vertices, faces = [], []
    for i,t in enumerate(tangents):
        e1 = np.cross(t,[0,1,0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(t,e1)
        for j in range(n):
            angle = 2*pi*j/n
            radius = .15+.002*sin(.612*i-18*angle) + .0025*sin(2.24*i+11*angle)
            radius += .0023*sin(3.1416*i-3*angle)
            vertices.append(centers[i]+radius*(cos(angle)*e1 + sin(angle)*e2))
            if i:
                a = (i-1)*n+j
                z = (i-1)*n+(j+1)%n
                faces.append((a,z,z+n,a+n))
    b.mesh(vertices, faces, "foil", True)
    for j in range(0,len(centers)-1,9):
        b.rod(centers[j], centers[j+9], .153, None)
    for i in (7,41,68,91):
        b.rod(centers[i]-.013*tangents[i], centers[i]+.013*tangents[i],
              .1585, "steel", False, n=56)
        if i in (41,68):
            x,y,z=centers[i]
            b.rod((x,y,z+.150),(x,y,r.ceiling),.006,"steel")
    b.box((2.778,3.116,-.39), (.484,.547,1.01), "cream", .024)
    b.box((2.778,2.839,-.479), (.411,.009,.661), "oxide", .003, collide=False)
    for z in np.arange(-.796,-.169,.033):
        b.box((2.778,2.832,z), (.413,.024,.023), "panel", .003, (-.345,0,0),False)
    b.box((2.778,2.837,-.034), (.301,.013,.144), "black", .004, collide=False)
    b.text("18.0   °C",(2.778,2.829,-.023),.028,"ledamber",FRONT,font="mono")


def _curtain(r, pos, yaw):
    """Blue light curtain on a channel above the service bay."""
    b = r.body("laser_curtain", pos, yaw)
    b.box((0,0,1.547), (1.638,.048,.059), "aluminum", .004)
    for x in (-.67,.67):
        b.rod((x,0,1.58),(x,0,r.ceiling),.006,"steel")
    b.box((0,0,.306), (1.48,.13,2.32), None)
    vertices, faces = [], []
    n = 193
    for j in range(13):
        v = j/12
        for i in range(n):
            u = i/(n-1)
            a = u*26*pi+.57*sin(v*5+u*11)
            dz = v*v*.008*sin(u*71+2)
            vertices.append((1.49*(u-.5), (.029+.018*v)*sin(a)+.012*cos(a*1.65),
                             1.49-2.341*v+dz))
            if i and j:
                k=j*n+i
                faces.append((k-1,k,k-n,k-n-1))
    b.mesh(vertices,faces,"curtain",True)
    for x,y,z in vertices[:n:12]:
        b.rod((x,0,1.52),(x,y,z-.012),.0028,"steel",False)
        b.cyl((x,y,z-.015),.008,.005,"brass",rot=FRONT,collide=False)


def _entry_screen(r):
    """Cover the door swing and leave a sliding, right-angle entrance.

    The hinge-side return and front stay in place while the latch-side
    panels telescope on parallel rails. The second slider is relative
    to the first so the panels stay lapped throughout their travel.
    """
    from . import blackout, curtain

    left, right, front, _ = r.bounds
    x = (left + right) / 2
    fold_seed = 5 if r.name == "montana" else 0
    r.material("curtain", "ffffff", rough=.83, style="decal_entrance_twill")
    r.designs = {"decal_entrance_twill": blackout.entrance_twill}
    fixed = r.body("laser_curtain", (x,front,r.floor))
    blackout.panel(fixed, (-.70,0.), (-.70,1.055), .036, 137+fold_seed, wall=True)
    blackout.panel(fixed, (-.70,1.055), (1.155,1.055), .043, 85+fold_seed)
    blackout.panel(fixed, (1.155,1.055), (1.155,.753), .019, 174+fold_seed)

    # A light-tight canopy and lips over the tracks shade the gap above
    # the fabric. The carrier bolts to the wall and hangs from the ceiling grid.
    fixed.box((.276,.551,2.443), (2.028,1.102,.018), "flock", .003)
    fixed.box((.192,1.068,2.416), (1.856,.06,.036), "aluminum", .003)
    fixed.box((.192,1.096,2.364), (1.856,.004,.068), "anodized", .001)
    fixed.box((-.707,.519,2.416), (.056,1.038,.036), "aluminum", .003)
    fixed.box((-.733,.519,2.365), (.004,1.038,.066), "anodized", .001)
    fixed.box((1.21,.633,2.416), (.176,1.266,.036), "aluminum", .003)
    fixed.box((1.296,.633,2.365), (.004,1.266,.066), "anodized", .001)
    fixed.box((1.124,.514,2.365), (.004,1.028,.066), "anodized", .001)
    fixed.box((1.124,1.175,2.365), (.004,.182,.066), "anodized", .001)
    columns = round((right-left)/.61)
    for i in range(columns):
        post = (i/columns - .5)*(right-left)
        if -.69 < post < 1.15:
            z = r.ceiling - r.floor - .003
            fixed.rod((post,1.055,2.452), (post,1.055,z), .005, "steel")
            fixed.cyl((post,1.055,2.456), .010,.008,"silver",n=6,collide=False)
    for post in (-.70, 1.212):
        fixed.box((post,.004,2.475),(.049,.008,.046),"steel",.002)
        head(fixed,(post,.009,2.479),.0038,BACK)
    blackout.sign_shade(fixed)
    # Screws on the track cover and stops at the two open ends.
    for y in (.045,.423,.815,1.218):
        head(fixed, (1.299,y,2.388), .0036, (0,pi/2,0))
    for x in (-.66,-.19,.3,.91):
        head(fixed, (x,1.099,2.387), .0036, BACK)
    for x in (1.21,1.265):
        fixed.box((x,1.26,2.38), (.037,.012,.032), "rubber",.002)
        head(fixed,(x,1.266,2.385), .0032, BACK)

    def rail(name, parent, mass):
        return r.body(name, parent=parent.name, mass=mass,
                      joint=dict(type="slide",axis=(0,1,0),range=(0.,.375),
                                 damping=2.5,frictionloss=.68,solreflimit=(.004,1),
                                 solimplimit=(.985,.9925,.001),
                                 solimpfriction=(.985,.9925,.001)))

    inner = rail("curtain_return", fixed, 1.12)
    outer = rail("curtain_pull", inner, 1.23)
    for panel, start, end, seed in (
            (inner, (1.21,.378), (1.21,.872), 212),
            (outer, (1.265,.011), (1.265,.499), 122)):
        blackout.panel(panel, start, end, .019, seed+fold_seed)
        curtain.hang(r, panel, start, end, .019)
    # Recess the leading hem between wall flanges to close the light gap.
    for post in (1.235,1.295):
        fixed.box((post,.018,1.228),(.003,.036,2.22),"anodized",.001)
    outer.box((1.265,.022,1.2),(.023,.022,2.39),"flock",.005)
    # Padded pull bow with finger space behind the grip.
    for z in (1.012,1.19):
        outer.rod((1.277,.029,z),(1.323,.108,z),.006,"steel")
    outer.rod((1.323,.108,1.012),(1.323,.108,1.19),.010,"rubber")
    for z in (1.024,1.178):
        outer.cyl((1.323,.108,z),.011,.008,"steel",.0008,collide=False)
        head(outer,(1.334,.108,z),.0021,(0,pi/2,0))
    for z in np.arange(1.037,1.17,.013):
        outer.cyl((1.323,.108,z),.01065,.003,"black",.0012,collide=False)


def _clamps(r, station):
    """Wall-mounted rack for spare posts and clamps."""
    x = station.pos[0]+.499
    rack = r.body("wall_rack",(x,r.bounds[3],.737))
    rack.box((0,-.024,.025), (.777,.047,.494), "flock", .003)
    rack.box((0,-.095,-.224), (.78,.187,.025), "charcoal", .004)
    for i in range(9):
        u = -.311+i*.075
        rack.rod((u,-.041,.103),(u,-.149,.103),.0038,"silver")
        if i not in (1,6):
            z = .20 - .025*(i%3)
            rack.cyl((u+.012,-.089,(z-.21)/2),.014,z+.21,"silver",.0017,collide=False)
            rack.cyl((u+.012,-.089,z-.04),.026,.051,"black",.0019,collide=False)
            rack.cyl((u+.012,-.124,z-.04),.012,.029,"charcoal",.002,FRONT,False)
    rack.box((0,-.049,.227), (.147,.001,.033), "paper", collide=False)
    rack.text("POST CLAMPS",(0,-.04961,.227),.010,"black",FRONT,font="bold")


def walls_and_floor(r):
    if r.name!="montana":
        _floor_lines(r)
        _panels(r)
        _duct(r)
    _entry_screen(r)
    anchor = r.bodies["operator_bench"].pos[0]
    b = r.body("power_rail", (anchor,r.bounds[3],.053))
    b.box((0,-.032,0), (2.218,.069,.126), "ivory", .004)
    for i in range(7):
        socket(r, "rail_socket_"+str(i), b.point((-.977+.32*i,-.067,0)))
    for i in range(2):
        x = -.905+.014*i
        b.rod((x,-.022,.062),(x,-.022,r.ceiling-.053),.0058,"steel")


def test_laser(r, name, pos, angle=0):
    """SuperK source with a two-tone anodised front (photo 305)."""
    b = r.body(name,pos,angle,mass=15.8)
    b.box((0,0,.136),(.473,.474,.272),"anodized",.004)
    for x,w,color in ((-.080,.318,"cream"),(.159,.156,"pump_paint")):
        b.box((x,-.239,.136),(w,.004,.266),color,.0017,collide=False)
        for a in (x-w*.456,x+w*.456):
            for z in (.021,.246):
                head(b,(a,-.242,z),.0031,FRONT)
    b.text("N K T",(-.173,-.2412,.218),.010,"laser_red",FRONT,font="bold")
    b.text("Photonics",(-.116,-.2412,.218),.0061,"charcoal",FRONT)
    inventory(b,(-.175,-.24136,.240),"LS  6998",.048,rot=(pi/2,.039,0))
    for x,width,flag,color in ((-.114,.032,"CLASS  4","security"),(-.03,.103,"LMS  6998","warning")):
        sticker(b,(x,-.2413,.242),width,.0138,color,(pi/2,.025,0))
        b.text(flag,(x,-.24142,.242),min(.00634,.109*width),"carbon",(pi/2,.025,0))
    b.text("SuperK  EXTREME",(-.127,-.2412,.073),.01137,"carbon",FRONT,font="hand")
    b.text("High Power Supercontinuum White Light Laser",(-.116,-.24125,.061),.00347,"carbon",FRONT)
    b.box((.013,-.2412,.166),(.079,.002,.043),"black",.0005,collide=False)
    b.box((.013,-.2425,.166),(.070,.0007,.032),"icy",collide=False)
    b.text("RATE    80.0 MHz",(.013,-.243,.175),.00471,"navy",FRONT,font="mono")
    b.text("PWR       58.0 %",(.013,-.243,.166),.00471,"navy",FRONT,font="mono")
    b.text("█████████░░░░░░░",(.013,-.243,.157),.00471,"navy",FRONT,font="mono")
    for j in range(31):
        b.box((-.199+.0081*j,-.241,.04),(.0031,.001,.025),"black",.00044,collide=False)
    b.cyl((.147,-.250,.156),.0187,.019,"black",.0016,FRONT,False,n=52)
    b.cyl((.147,-.2596,.156),.0167,.0015,"plastic",.00063,FRONT,False)
    b.cyl((.152,-.26034,.145),.0043,.00023,"black",rot=FRONT,collide=False)
    for x,z,col,label in ((.205,.226,"ledgreen","Power"),(.105,.163,"black","↻"),
            (.105,.136,"black","Enter"),(.203,.118,"ledamber","Emission"),(.203,.095,"black","On")):
        ring(b,(x,-.2418,z),.0053,.0037,.0019,"black",FRONT)
        b.sphere((x,-.2428,z),.0038,col,collide=False)
        b.text(label,(x,-.24127,z+.0089),.0029,"label",FRONT)
    b.cyl((.201,-.244,.056),.015,.008,"chrome",.0018,FRONT,False)
    b.cyl((.201,-.248,.056),.012,.004,"black",.00087,FRONT,False)
    b.box((.201,-.256,.056),(.003,.017,.011),"silver",.00063,collide=False)
    rounded(b,(.201,-.272,.056),(.012,.019,.003),.004,"steel",(0,pi/2,0),.00047)
    ring(b,(.201,-.279,.045),.0134,.0124,.0018,"silver",(pi/2,.13,.24))
    for side in (-1,1):
        for k in range(34):
            b.box((.23653*side,-.119+k*.0094,.109),(.00034,.0046,.103),"gasket",collide=False)
        for y in (-.202,.193):
            for z in (.034,.230):
                head(b,(.2365*side,y,z),.0037,(0,pi/2,0))
    inventory(b,(.151,-.192,.2723),"LSR 6998",.083)
    return b


def secondary_equipment(r, other, station):
    from .optical_bench import spare_mount, lens_case
    _clamps(r,station)
    palette(r)
    a=other.rot[-1]
    box = test_laser(r,"supercontinuum",other.point((-.821,-.009,0)),a)
    unit(r,"test_dmm","dmm",box.point((-.039,-.038,.272)),a+.065)
    # Small translation experiment on a perforated metric breadboard.
    b=r.body("test_board",other.point((.021,-.011,0)),a,mass=8.42)
    b.box((0,0,.022),(.685,.472,.044),"aluminum",.004)
    for i in range(-13,14):
        for j in range(-8,9):
            b.cyl((.025*i,.025*j,.0441),.0032,.00036,"gasket",collide=False,n=12)
    for j,(x,y,t) in enumerate(((-.266,.084,2.34),(-.247,-.121,-.82),
                                (-.053,-.116,-1.54),(.122,-.123,.789),(.136,.080,.02))):
        spare_mount(r,"bench_mirror_"+str(j),b.point((x,y,.044)),a+t,height=.131)
    unit(r,"test_supply","supply",other.point((.683,.096,0)),a-.023)
    unit(r,"signal_scope","scope",other.point((.703,.087,.124)),a-.031)
    lens_case(r,"packaged_wp",other.point((.449,-.192,0)),a+.441)
    marker(r,"blue_marker",other.point((-.474,-.061,0)),a+1.43,"blue")
    hex_key(r,"test_bench_allen",other.point((.055,-.298,0)),a-.26,.103)
    hardware_box(r,"driver_case",other.point((.87,-.229,0)),a-.07)
    shipping_box(r,"optics_parcel",other.point((-.547,.097,r.floor-other.pos[2])),
                 (.755,.36,.44),"OPTICS",a+.061)
    deskpos = .847 if r.name=="montana" else .46
    lens_case(r,"packaged_bs",station.point((deskpos,-.222,0)),.097)
    marker(r,"log_pen",station.point((deskpos-.213,-.232,0)),.436)
    if r.name=="montana":
        _supply_shelf(r,(r.bounds[0],2.188,.706),pi/2)
        _documents(r,(r.bounds[0],.875,.579),pi/2)
        _rack(r,(-1.144,-.261,r.floor),pi/2)
        _outlet_panel(r,(r.bounds[1],2.515,.357),-pi/2)
    else:
        _supply_shelf(r,(3.764,r.bounds[3],.651),0)
        _documents(r,(r.bounds[1],1.819,.570),-pi/2)
        _rack(r,(-.865,1.933,r.floor),pi/2)
        _outlet_panel(r,(r.bounds[1],.602,.365),-pi/2)

def _rack(r, origin, yaw):
    """An enclosed UPS and instrument server bolted into a wheeled case."""
    b=r.body("logging_rack",origin,yaw,mass=68.,friction=.32)
    b.box((0,0,.741),(.566,.602,1.482),None)
    b.box((0,0,.773),(.555,.577,1.415),"rail",.009,collide=False)
    for x in (-.247,.247):
        for y in (-.246,.246):
            b.cyl((x,y,.032),.032,.022,"rubber",.003,(0,pi/2,0),False)
            b.box((x,y,.065),(.032,.026,.036),"silver",.005,collide=False)
        b.box((x,-.289,.798),(.031,.022,1.35),"black",.002,collide=False)
        for i in range(31):
            head(b,(x,-.301,.128+i*.043),.003,FRONT)
    for i in range(7):
        h = .171+i*.177
        color = "panel" if i in (3,4,6) else "charcoal"
        b.box((0,-.292,h),(.456,.019,.171),color,.003,collide=False)
        if i<3 or i==5:
            b.box((-.072,-.302,h),(.265,.003,.136),"plastic",.001,collide=False)
            for j in range(14):
                b.box((-.073,-.304,h-.061+.009*j),(.251,.002,.004),
                      "black",.00083,collide=False)
        else:
            b.box((-.077,-.302,h),(.172,.002,.092),"lcd",.00094,collide=False)
            b.text(" I      V      T  ",(-.074,-.3032,h+.031),.006,"icy",FRONT,font="mono")
            for j,row in enumerate((" 1.6   20.6   24.0", " 2.4   36.1   23.8")):
                b.text(row,(-.080,-.3032,h+.008-j*.020),.0062,"label",FRONT,font="mono")
            b.text("DUAL    POWER",(-.085,-.302,h+.065),.0061,"black",FRONT,font="bold")
        b.box((.164,-.309,h),(.026,.011,.033),"black",.002,collide=False)
        for j in range(4):
            b.cyl((.097,-.304,h+.045-.027*j),.0033,.006,
                  "ledamber" if i==j or i==j+2 else "gasket",rot=FRONT,collide=False)
    b.box((0,-.290,1.388),(.453,.019,.117),"cream",.003,collide=False)
    b.text("SEQUENCE    /    AC POWER",(-.099,-.2997,1.401),.007,"charcoal",FRONT,font="bold")
    b.text("S E R V I C E    •    120 VAC",(-.099,-.2997,1.367),.006,"charcoal",FRONT)
    for j in range(5):
        b.box((.038+.031*j,-.302,1.397),(.023,.013,.044),"gasket",.0014,collide=False)
        b.box((.038+.031*j,-.307,1.403),(.016,.006,.025),"red",.0014,collide=False)
    shipping_box(r,"mounted_parcel",b.point((-.015,-.041,1.48203)),
                 (.289,.435,.167),"FRAGILE",.125)


def _supply_shelf(r, origin, yaw):
    b=r.body("supply_shelf",origin,yaw)
    b.box((0,-.243,-.013),(.969,.368,.026),"ivory",.0019)
    for x in (-.32,.32):
        b.box((x,-.032,-.154),(.039,.064,.261),"aluminum",.0013)
        b.box((x,-.225,-.041),(.035,.344,.031),"aluminum",.0013)
        b.rod((x,-.377,-.056),(x,-.062,-.247),.012,"steel")
        head(b,(x,-.065,-.262),.004,FRONT)
    unit(r,"stored_counter","counter",b.point((.23,-.248,0)),yaw+.071)
    outer = shipping_box(r,"stock_box",b.point((-.265,-.23,0)),(.346,.244,.181),"FILTERS",yaw-.086)
    shipping_box(r,"small_stock",outer.point((-.048,.013,.181)),(.198,.191,.116),"LASER",yaw+.015)
    shipping_box(r,"ship_slot",b.point((.226,-.20,.094)),(.214,.258,.168),"EXC.",yaw+.187)


def _documents(r, origin, yaw):
    """Pinned service records, reference charts and a fiber inspection print."""
    from .decals import decal
    from .fabrication_pen import handwrite

    base = r.body("reference_board",origin,yaw)
    base.box((0,-.014,0),(.951,.028,.668),"aluminum",.003)
    base.box((0,-.0277,0),(.927,.006,.647),"cardboard",.002,collide=False)
    decal(r,base,"board_cork",lambda u,v:(.925*u,-.031,.645*v), rough=.82)
    tiles = ((-.28,.099,-.042),(-.046,.14,.021),(.245,.099,-.085),
             (.10,-.156,.039),(-.328,-.151,.174))
    sheets = (("optics_check_sheet",.216,.279), ("lamp_chart",.210,.297),
              ("filter_scan",.279,.216), ("fiber_face",.198,.149),
              ("grid_paper",.134,.187))

    def pin(body, at, color, rot=0):
        # A mushroom-shaped map pin, including the exposed metal neck.
        body.cyl(at,.00064,.008,"steel",rot=rot,collide=False,n=12)
        body.lathe(at,[(0,.001),(.0051,.001),(.0053,.003),(.0027,.0047),
                       (.0023,.0085),(.0047,.0104),(.0046,.012),(0,.0123)],
                   color,rot=rot,n=16)

    for i,(x,z,angle) in enumerate(tiles):
        note = r.body("chart_"+str(i), (x,-.0314-i*.00044,z),
                      (pi/2,angle,0),parent=base.name)
        design,w,h = sheets[i]
        def page(u,v):
            # Loose lower corners curl away from the board. The top edge
            # remains flat under the pushpin or tape.
            lower = (.5-v)**3
            side = u if i%2 else -u
            curl = lower*(.013*(.5+side)**4+.003*(1+sin(11*u+i)))
            y = v*h + .12*curl
            if design=="grid_paper" and v==.5:
                y -= .002*abs(sin(123*u))
            return np.array((u*w,y,curl))
        decal(r,note,design,page,cols=24,rows=14,rough=.31 if i==3 else .64)
        if i==3:
            tape_at = (0,h*.49,.00033)
            sticker(note,tape_at,.091,.024,"worn_tape",-.067)
            write(note,"FIBER 04",(0,tape_at[1],.00052),.0072,-.067,"carbon")
        elif i==2:
            pin(note,page(-.45,.432),"ivory")
            pin(note,page(.439,.424),"laser_red")
        else:
            color = {0:"blue",1:"plastic",4:"yellow"}[i]
            pin(note,page(-.054,.459),color)
        if i==4:
            for y,line in ((.050,"ORDER"),(.016,"FLIP MOUNTS"),(-.005,"2X  ND 1"),
                           (-.027,"FC / PC CAPS")):
                def stroke(x,v):
                    return page((x-.049)/w,(y+v)/h) + (0,0,.00019)
                handwrite(note,line,.009 if y>.02 else .0077,"marker_ink",stroke,left=True)

    for x,z,c in ((.373,-.215,"red"),(.399,-.224,"green"),
                  (.362,-.246,"yellow"),(.423,-.190,"ivory")):
        pin(base,(x,-.031,z),c,FRONT)


def _outlet_panel(r, origin, yaw):
    """Air/vacuum drops and the emergency interlock above the service trolley."""
    b = r.body("services_panel",origin,yaw)
    b.box((0,-.013,.131),(.56,.027,.38),"ivory",.004)
    b.box((-.16,-.031,.13),(.125,.047,.205),"panel",.009)
    b.box((-.16,-.054,.137),(.101,.006,.123),"warning",.005,collide=False)
    b.cyl((-.16,-.078,.132),.041,.045,None,.007,FRONT)
    b.cyl((-.16,-.066,.132),.026,.025,"black",.003,FRONT,False)
    flutes(b,(-.16,-.081,.132),.039,.012,"maroon",FRONT,teeth=18)
    b.cyl((-.16,-.092,.132),.0408,.017,"red",.0054,FRONT,False,n=60)
    ring(b,(-.16,-.1005,.132),.0326,.0312,.0005,"maroon",FRONT)
    b.text("↻",(-.16,-.10068,.132),.034,"maroon",FRONT,font="bold")
    b.text("INTERLOCK",(-.16,-.05741,.186),.0071,"carbon",FRONT,font="bold")
    b.text("PUSH TO STOP",(-.16,-.05742,.083),.0043,"carbon",FRONT)
    inventory(b,(-.16,-.05483,.053),"ILK   2",.055,rot=(pi/2,.065,0))
    for x in (-.257,.257):
        for z in (-.032,.141,.295):
            head(b,(x,-.0265,z),.0056,FRONT)
    for x in (-.208,-.112):
        for z in (.045,.213):
            head(b,(x,-.0544,z),.0037,FRONT)
    sticker(b,(.088,-.02689,-.027),.157,.034,"thermal",(pi/2,.022,0))
    write(b,"AIR   /   VAC",(.088,-.02698,-.028),.0125,FRONT)
    for x,color,label in ((-.006,"green","AIR"),(.151,"red","VAC")):
        b.rod((x,-.048,.113),(x,-.048,r.ceiling-b.pos[2]),.011,"copper")
        for z in (.289,.612,1.144):
            b.box((x,-.018,z),(.078,.015,.032),"steel",.002,collide=False)
            b.cyl((x,-.047,z),.013,.026,"silver",.002,collide=False)
            head(b,(x+.027,-.026,z),.0036,FRONT)
        b.cyl((x,-.048,.137),.023,.109,None,.003,n=6)
        b.cyl((x,-.048,.062),.013,.044,None,.001,n=8)
        b.cyl((x,-.048,.137),.0168,.093,"brass",.003,collide=False)
        for z in (.093,.182):
            b.cyl((x,-.048,z),.023,.019,"brass",.0011,collide=False,n=6)
            for side in (-1,1):
                ring(b,(x,-.048,z+side*.0094),.018,.014,.002,"steel")
        for z in (.115,.146,.165):
            b.cyl((x,-.048,z),.021,.005,"brass",.0011,collide=False)
        b.lathe((x,-.048,0),[(.007,.040),(.012,.040),(.013,.043),(.013,.066),
                            (.0085,.068),(.0085,.089),(.007,.089)],"chrome")
        flutes(b,(x,-.048,.056),.014,.0136,"steel")
        b.cyl((x,-.071,.128),.018,.033,"steel",.002,FRONT,False)
        b.box((x+.04,-.091,.128),(.101,.024,.012),color,.005)
        b.cyl((x,-.104,.128),.009,.003,"silver",.00051,FRONT,False,n=6)
        head(b,(x,-.106,.128),.00343,FRONT)
        b.text("ON       ↺       OFF",(x+.049,-.10334,.128),.00268,"label",FRONT)
        b.text(label,(x+.049,-.0268,.187),.0082,"charcoal",FRONT,font="bold")
        b.cyl((x,-.070,.226),.016,.025,"brass",.001,FRONT,False,n=6)
        b.cyl((x,-.090,.226),.033,.020,"steel",.0019,FRONT,False)
        ring(b,(x,-.101,.226),.033,.0286,.006,"chrome",FRONT)
        b.cyl((x,-.1004,.226),.0288,.001,"stock",rot=FRONT,collide=False,n=56)
        scale(b,(x,-.101,.226),.026,1.26*pi,-.26*pi,50,"carbon",FRONT)
        scale(b,(x,-.101,.226),.013,1.26*pi,-.26*pi,25,"laser_red",FRONT)
        for j,a in enumerate(np.linspace(1.26*pi,-.26*pi,6)):
            value = j*2 if label=="AIR" else 20*(j-5)
            b.text(str(value),(x+.0185*cos(a),-.101,.226+.0185*sin(a)),.00243,"carbon",FRONT)
        b.text("bar" if label=="AIR" else "kPa",(x,-.101,.211),.0033,"carbon",FRONT)
        a = .434*pi if label=="AIR" else 1.16*pi
        b.box((x+.009*cos(a),-.1017,.226+.009*sin(a)),(.026,.00062,.0011),
              "black",rot=(0,-a,0),collide=False)
        b.cyl((x,-.102,.226),.0033,.001,"black",.00038,FRONT,False)
        b.cyl((x,-.1034,.226),.0285,.001,"bezel_lens",rot=FRONT,collide=False,n=60)
