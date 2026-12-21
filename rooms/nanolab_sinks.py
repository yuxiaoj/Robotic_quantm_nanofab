"""MSINK 1 and MSINK 18 in their distinct solvent and polypropylene bays."""
from math import pi, sin, cos

import numpy as np

from . import fabrication_props as stock
from .cleanroom_equipment import castor, wipe
from .decals import decal
from .handling_lab import jar, pinch_tool, plug, sample_dish
from .handling_wet import face_shield, pipe
from .microscopy_details import plugged_lead
from .nanolab import computer, strip
from .nanolab_machines import auxiliary_plate
from .props import FRONT, screw


TOP = .914
CANOPY = 1.802


def streams(state, sides):
    """Draw recently emitted DI-water bursts along the swept parcel paths."""
    from .handling_liquid import outflow
    water = state.get("extra", {}).get("jets", {}).get("water", {})
    curves = water.get("paths", [])
    for index in range(4):
        visible = index < len(curves) and bool(curves[index])
        path = np.asarray(curves[index] if visible else [[0., 0., 0.]])
        radius = water.get("radius_m", .0015)
        if len(path)==1:
            path = np.vstack((path, path[0]-(0,0,radius)))
        length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
        u = np.linspace(0, length[-1], 28)
        center = np.column_stack([np.interp(u,length,axis) for axis in path.T])
        radii = radius * np.linspace(1., .94, len(center))
        v, f = outflow(center,radii,sides//4)
        yield f"rinse{index}", "base", v, f, visible


def extract(r, x, tag):
    """Band-clamped spiral duct bolts to the rear utility plenum."""
    b = r.body(tag)
    mat = "nl_burnished" if r.name=="sink_1" else "duct_pvc"
    # Quarter bend into a short horizontal run. The two legs meet
    # tangentially to avoid a visible crease in the spiral jacket.
    R = .302
    pts = [(x,.247,1.851),(x,.247,1.902)]
    pts += [(x,.247+R*(1-cos(t)),1.938+R*sin(t)) for t in np.linspace(0,pi/2,28)]
    pts += [(x,y,2.24) for y in (.671,.879,1.006)]
    pipe(b,pts,.103,mat)
    for u in np.arange(.009, .087+pi/2*R+.456,.017):
        angle = max(0,min((u-.087)/R,pi/2))
        height = 1.851+min(u,.087)+R*sin(angle)
        y = .247+R*(1-cos(angle))+max(0,u-.087-pi/2*R)
        b.lathe((x,y,height),[(.1029,-.004),(.1065,-.0017),(.1069,.0002),
                              (.1063,.0015),(.1029,.004)],mat,rot=(-angle,0,0),n=52)
    b.box((x,1.006,2.24),(.287,.016,.287),"cr_frame",.002)
    stock.ring(b,(x,.986,2.24),.121,.102,.029,"silver",FRONT)
    for u in (-.123,.123):
        for v in (-.123,.123):
            screw(b,(x+u,.997,2.24+v),.004,-1)
    for z in (1.834,1.880):
        stock.ring(b,(x,.247,z),.112,.108,.011,"chrome")
        b.box((x,.135,z),(.025,.009,.013),"steel",.001,collide=False)


def canister(r,name,x,y,z,cap,yaw):
    """Gallon jug lying in a shuttle. Use the flattened side for contact."""
    b = r.body(name,(x,y,z+.0691),yaw,mass=2.63)
    b.box((0,.027,0),(.138,.207,.138),None)
    b.lathe((0,0,0),[(0,-.134),(.063,-.134),(.069,-.128),(.069,.066),
             (.066,.086),(.058,.100),(.038,.119),(.024,.123),(.021,.137),
             (0,.137)],"polymer",rot=FRONT,n=48)
    b.cyl((0,-.135,0),.0235,.022,cap,.0019,FRONT)
    for y in (.108,-.063):
        b.cyl((0,y,0),.0692,.002,"polymer",.00062,FRONT,False)
    for a,bp in (((0,-.104,.037),(0,-.110,.085)),((0,-.110,.085),(0,-.033,.085)),
                 ((0,-.033,.085),(0,-.023,.061))):
        b.rod(a,bp,.006,"polymer")
        b.sphere(bp,.006,"polymer",collide=False)


def trolleys(r):
    """Separate loose bottles and caster trays, parked between the plinths."""
    groups = ([(-.80,2),(-.338,2),(.227,1),(.539,2),(.872,1)]
              if r.name=="sink_1" else [(-.758,1),(-.442,2),(.338,1),(.683,2)])
    for i,(x,n) in enumerate(groups):
        w = .350 if n==2 else .186
        y = (-.339,-.404,-.326,-.37,-.354)[i]
        if r.profile and r.name=="sink_1":
            # Push the solvent carts in to clear the stand's anchor plate.
            y += .154
        tag = f"shuttle_{i+1}"
        b = r.body(tag,(x,y,0),mass=2.6,friction=.40)
        b.box((0,0,.057),(w,.402,.013),"nl_pp",.0024)
        for side in (-1,1):
            b.box((side*(w/2-.004),0,.128),(.008,.40,.149),"nl_pp",.002)
            castor(b,side*(w/2-.029),-.153,.022)
            castor(b,side*(w/2-.029),.153,.022)
        b.box((0,.193,.127),(w-.015,.013,.136),"nl_pp",.0015)
        b.box((0,-.191,.084),(w-.014,.008,.044),"nl_pp",.002)
        label = ("PRS 3000","1165","CLEAN","DEVELOPER","DI WATER")[i] if r.name=="sink_1" else (
            "MSINK18","COLLECTION","MSINK18","LIFT-OFF")[i]
        b.text(label,(0,-.1951,.087),.009,"black",FRONT,font="bold")
        caps = ("white","charcoal","white","white","white") if r.name=="sink_1" else ("white","red","green","black")
        for j in range(n):
            canister(r,f"jug_{i+1}_{j+1}",x+(j-(n-1)*.5)*.163,y-.010*(j+1),
                     .06351,caps[i],(-1)**i*.036)


def tote(r,tag,p,yaw,w,d,h,color,legend):
    b = r.body(tag,p,yaw,mass=.26)
    b.box((0,0,.0025),(w,d,.005),color,.001)
    for side in (-1,1):
        b.box((side*(w/2-.002),0,h/2),(.004,d,h),color,.0013)
        b.box((side*w/2,0,h-.008),(.008,d,.009),color,.0012,collide=False)
    for s in (-1,1):
        z = h if s==1 else h*.72
        b.box((0,s*(d/2-.002),z/2),(w-.006,.004,z),color,.0013)
        b.box((0,s*d/2,z-.009),(w,.008,.009),color,.0012,collide=False)
    if legend:
        b.box((0,-d/2-.0003,.32*h),(.12,.0005,.018),"wall_label",collide=False)
        b.text(legend,(0,-d/2-.00062,.32*h),.0058,"nl_ink",FRONT,font="bold")
    return b


def canopy(r, metal):
    for i,x in enumerate((-.772,.772)):
        extract(r,x,f"exhaust_{i+1}")
    if metal:
        groups = [
            (-.985,"yellow","CASSETTE HANDLES",.191,.106,.08),
            (-.734,"yellow","MSINK 1",.228,.129,-.012),
            (-.444,"cr_green","METAL CLEAN",.244,.191,.123),
            (-.169,"cr_green","MSINK 1",.184,.146,-.090),
            (.098,"steel","",.246,.115,-.014),
            (.377,"polymer","",.207,.162,.126),
            (.711,"polymer","",.247,.154,-.088),
            (.985,"polymer","",.196,.131,.123)]
        for i,(x,c,l,w,h,a) in enumerate(groups):
            b = tote(r,f"stock_bin_{i+1}",(x,-.232+.028*sin(5*i),CANOPY+.00008),
                     a,w,.198,h,c,l)
            if c=="polymer":
                for s in (-1,1):
                    b.rod((s*w/2,0,h-.009),(s*w/2,.013,h+.079),.0053,"polymer",False)
                b.rod((-w/2,.013,h+.079),(w/2,.013,h+.079),.0053,"polymer")
    else:
        locations = [(-1.030,.385),(-.634,.218),(-.322,.093),(-.029,-.030),
                     (.268,.063),(.591,-.245),(1.030,-.36)]
        for i,(x,yaw) in enumerate(locations):
            face_shield(r,f"visor_{i+1}",(x,-.305+.017*sin(i),CANOPY+.00011),
                        yaw,label="MSINK 18")
        for j,x in enumerate((-1.102,1.102)):
            log = r.body(f"waste_record_{j+1}",(x,-.520,1.56),mass=.16,
                         joint=dict(type="hinge",axis=(1,0,0),range=(-1.03,.02),
                                    damping=.17,frictionloss=.018))
            log.box((0,0,-.155),(.220,.006,.318),"navy_pp",.002)
            log.box((0,-.005,-.160),(.211,.002,.277),"label",.0007,collide=False)
            decal(r,log,"msink_log",lambda u,v:(u*.211,-.00614,-.16+.275*v))
            log.box((0,-.008,-.015),(.109,.012,.034),"silver",.002)
            log.cyl((0,-.017,-.022),.005,.109,"chrome",rot=(0,pi/2,0),collide=False)
            mount = r.body(f"log_mount_{j+1}",(x,-.49,1.57))
            mount.box((0,0,0),(.073,.020,.036),"black",.002,collide=False)
            mount.rod((0,0,0),(0,-.031,-.011),.0031,"silver",False)
    b = r.body("canopy_latches")
    for x in (-.811,0,.811):
        for z in (-1,1):
            u = x+.257*z
            b.box((u,-.446,1.416),(.013,.010,.047),"anodized",.002,rot=(0,-.17*z,0))
            screw(b,(u,-.451,1.438),.003,-1)
        tint = (1.,.734,.110) if metal else (1.,.910,.824)
        r.lights.append(((x,-.296,1.446),(.641,.039),tint,2.80 if metal else 1.40))
    b.text("Aprons / Faceshields →",(.78,-.4775,1.779),.014,"navy_pp",FRONT,font="hand")
    for j in (-1,1):
        b.box((j*.378,-.4762,.847),(.123,.001,.049),"yellow",.0003,collide=False)
        b.text("Keep all work at least\n6 inches inside hood",
               (j*.378,-.47677,.848),.0062,"black",FRONT,font="bold")


def fascia(r,metal):
    b = r.body("hood_labels")
    x = .615 if metal else -.242
    b.lathe((x,-.498,1.631),[(.051,-.0022),(.062,-.0022),(.065,-.0004),
                              (.064,.0025),(.056,.0041),(.052,.0024),(.051,-.0022)],
            "plastic",rot=FRONT,n=80)
    # Barcode stickers, red readouts, legends and posted logs occupy the
    # gaps in the original panels. The controls here are fixed indicators.
    for side in (-1,1):
        x = .144*side
        b.box((x,-.477,1.771),(.108,.001,.039),"label",.0003,collide=False)
        xpos = x-.038
        for j in range(27):
            w = .00056*(1+(j*197+j*j)%4)
            b.box((xpos,-.4777,1.777),(w,.00015,.017),"black",collide=False)
            xpos += w+.00091
        tag = "MSINK   1" if metal else "MSINK   18"
        b.text(tag,(x,-.47768,1.760),.0047,"black",FRONT,font="mono")
    if metal:
        for i,(x,title) in enumerate(((-.239,"LONG SOAK"),(.203,"FRONT"),(.313,"REAR"))):
            tall = i==0
            z = 1.623 if tall else 1.664
            b.box((x,-.490,z),(.112 if tall else .083,.026,.170 if tall else .059),
                  "anodized",.003,collide=False)
            b.box((x,-.505,z),(.108 if tall else .079,.005,.164 if tall else .054),
                  "cr_ivory",.003,collide=False)
            for j,digits in enumerate(("80.8","30:00") if tall else (("5:00" if i==1 else "1:00"),)):
                h = 1.678-.034*j
                b.box((x,-.508,h),(.074,.002,.026),"black",.001,collide=False)
                b.text(digits,(x,-.5092,h),.0122,"cr_digits",FRONT,font="mono")
            for row in range(3 if tall else 1):
                h = 1.609-row*.024 if tall else 1.651
                for j in range(4):
                    u = x+(j-1.5)*.018
                    b.box((u,-.508,h),(.016,.003,.013),"charcoal",.001,collide=False)
                    b.text(("▲","▼","◉","◀")[j],(u,-.5098,h),.0063,"white",FRONT)
            b.text(title,(x,-.481,1.514 if tall else 1.61),.0065,"black",FRONT,font="bold")
        for x,label in ((-.88,"METAL CLEAN"),(-.532,"1165"),(-.127,"1165"),(.298,"AMBIENT-BACK")):
            b.text(label,(x,.32786,1.084),.024,"navy_pp",FRONT)
            if label=="1165":
                b.text("SHORT SOAK" if x<-.20 else "LONG SOAK",
                       (x,.32786,1.02),.022,"navy_pp",FRONT)
        for x,y,z in ((.859,-.481,1.620),(.802,-.476,.798)):
            decal(r,b,"face_protection",lambda u,v:(x+.127*u,y,z+.093*v))
        # Manual pull station on the apron.
        b.box((1.01,-.493,.811),(.121,.035,.119),"nl_red",.003)
        b.box((1.01,-.515,.810),(.084,.012,.054),"steel",.002,collide=False)
        b.box((1.01,-.524,.810),(.073,.011,.048),"nl_red",.002)
        b.text("FIRE",(1.01,-.511,.854),.014,"label",FRONT,font="bold")
        b.text("PULL",(1.01,-.530,.811),.011,"white",FRONT,font="bold")
        b.box((-.227,-.47645,.797),(1.151,.0006,.122),"nl_face",.00026,collide=False)
        b.text("NO ACID USE ALLOWED",(-.804,-.47701,.801),.062,"black",FRONT,align="LEFT")
        for x1,y1,z1,w,h,tag in ((-1.061,-.477,.797,.238,.118,"wafab"),
                                  (.018,-.478,.750,.273,.203,"storage_map"),
                                  (-.398,-.4812,1.618,.132,.170,"storage_map")):
            decal(r,b,tag,lambda u,v:(x1+u*w,y1,z1+v*h))
        for z in (.65,.851):
            b.box((.017,-.4783,z),(.121,.00045,.012),"label",collide=False)
        decal(r,b,"stop_hand",lambda u,v:(-.701+u*.145,.316,1.306+v*.113))
        decal(r,b,"face_protection",lambda u,v:(.899+u*.154,.319,1.319+v*.101))
        # The dark access panel is flush with the vinyl floor.
        b.box((0,-.846,.00015),(2.46,1.23,.00027),"nl_face",.0001,collide=False)
    else:
        decal(r,b,"stop_hand",lambda u,v:(.578+.172*u,-.481,1.627+.144*v))
        decal(r,b,"face_protection",lambda u,v:(-.584+.147*u,-.481,1.625+.118*v))
        decal(r,b,"collection",lambda u,v:(-1.059+.133*u,-.4814,1.632+.180*v))
        decal(r,b,"wafab",lambda u,v:(1.122+.142*u,-.4767,.779+.071*v))
        b.box((1.192,.020,1.149),(.001,.185,.253),"cr_teal",.00045,collide=False)
        decal(r,b,"wet_work",lambda u,v:(1.1913,.02-.183*u,1.149+.25*v))
        for side in ("left","right"):
            cover = r.body("cap_detail_"+side,parent="@cap_"+side)
            for a in np.linspace(0,2*pi,4,endpoint=False):
                cover.box((.050*cos(a),-.108+.050*sin(a),.0044),
                          (.096,.0017,.0027),"nl_red",.00064,rot=a,collide=False)
            cover.box((0,-.222,-.009),(.029,.008,.019),"plastic",.0016,collide=False)
            cover.box((0,-.222,.007),(.043,.006,.004),"anodized",.0014,collide=False)
        for u in (-.721,-.405,.336,.644):
            decal(r,b,"collection",lambda x,z:(u+.152*x,-.4685,.392+.109*z))
        for i in (-1,1):
            b.box((i*.97,-.478,1.748),(.249,.001,.019),"wall_label",collide=False)
            b.text("HOTPLATES ON FRONT RECEPTACLES ONLY",
                   (i*.97,-.4786,1.748),.0056,"black",FRONT,font="bold")
    points = [(-.822,1.667,"green","RUN"),(-.822,1.563,"red","STOP"),
              (-.534,1.65,"teal","DI"),(.237,1.558,"green","DRAIN")] if metal else [
              (.20,1.676,"green","ON"),(.20,1.578,"green","DRAIN"),(.092,1.678,"black","ALARM")]
    for x,z,color,key in points:
        b.cyl((x,-.482,z),.017,.010,"chrome",.0018,FRONT,False)
        b.cyl((x,-.490,z),.0135,.011,color,.0023,FRONT,False)
        b.box((x,-.4812,z+.031),(.046,.001,.012),"label",.0004,collide=False)
        b.text(key,(x,-.48174,z+.031),.0056,"black",FRONT,font="bold")


def squeeze_bottle(r,tag,pos,mat,text,yaw):
    b = r.body(tag,pos,yaw,mass=.238)
    b.cyl((0,0,.064),.034,.128,None)
    b.lathe((0,0,0),[(0,0),(.032,0),(.034,.003),(.034,.114),(.033,.126),
                     (.028,.133),(.023,.136),(.023,.147),(0,.147)],"polymer",n=64)
    b.cyl((0,0,.149),.0262,.020,mat,.002,n=44)
    from .optical_trim import flutes
    flutes(b,(0,0,.15),.0265,.014,mat,teeth=36)
    pts = [(0,0,.158),(0,0,.188),(0,-.004,.204),(0,-.011,.210),
           (0,-.025,.212),(0,-.046,.213),(0,-.065,.212)]
    pipe(b,pts,.0031,mat)
    b.cyl((0,-.066,.212),.003,.006,"white",.0004,FRONT,False)
    for z in (.043,.098):
        stock.ring(b,(0,0,z),.03416,.0338,.0011,mat)
    b.text(text,(0,-.03426,.073),.0082,"black",FRONT,font="bold")
    b.text("500 mL",(0,-.03429,.058),.0042,"black",FRONT)


def deck(r, metal):
    z = TOP+.000055
    if metal:
        tote(r,"deck_tray",(-.999,-.284,z),.27,.199,.132,.09,"yellow","TOOLS")
        for i in range(3):
            stock.vial(r,f"vial_{i+1}",(-1.057+.056*i,-.296+.011*i,z+.005),.263*i)
        pinch_tool(r,(-.604,-.335,z),-.212)
        sample_dish(r,"specimen_pan",(-.799,-.307,z),.057)
        jar(r,"glass_stock",(.095,.169,z),-.202,"DI")
        squeeze_bottle(r,"wash_stock",(.645,.16,z),"yellow","RINSE",.954)
        squeeze_bottle(r,"solvent_stock",(1.100,.068,z),"nl_red","IPA",-.591)
        stock.die_case(r,"chip_box",(.781,-.152,z),-.197,printed=True)
        wipe(r,"bench_wipe",(.748,-.284,z),-.17,.166,.128)
        stock.marker(r,"wafer_marker",(-.443,-.251,z),-.153)
    else:
        auxiliary_plate(r,"stirrer",(.719,.018,z),.027)
        sample_dish(r,"rinse_pan",(-.792,-.022,z+.105),.083)
        sample_dish(r,"warming_pan",(.723,.034,z+.098),.078)
        sample_dish(r,"specimen_pan",(.968,-.173,z),.122)
        jar(r,"glass_stock",(-.974,-.129,z),.238,"DI")
        squeeze_bottle(r,"wash_stock",(-1.081,-.225,z),"nl_red","RINSE",.574)
        squeeze_bottle(r,"solvent_stock",(.522,.074,z),"green","IPA",-.358)
        pinch_tool(r,(.569,-.223,z),-.174)
        for i in range(3):
            stock.vial(r,f"vial_{i+1}",(-.595+.06*i,.116-.071*(i%2),z),.389*i)
        stock.die_case(r,"chip_box",(.733,-.225,z),.188,printed=True)
        stock.tape_roll(r,"tape_stock",(.801,-.295,z),amber=False)
        wipe(r,"bench_wipe",(.528,-.326,z),.029,.241,.093)
        stock.marker(r,"wafer_marker",(-.623,-.287,z),-.127)
        stock.petri(r,"spare_lid",(.994,.017,z),-.26)
        sample_dish(r,"rinse_cup",(-.929,-.307,z),.037)
    # An appliance lead drops in a loose arc from each protected outlet.
    x = .998 if metal else -.792
    entry = r.body("plate_cord_entry",(x,-.091 if metal else .089,.955))
    entry.box((0,.003,0),(.032,.007,.024),"black",.001,collide=False)
    sources = [(entry,(0,.007,0),x)]
    if not metal:
        sources.append((r.bodies["stirrer"], (.014,.114,.036),.719))
    for i,(src,port,x) in enumerate(sources):
        u = 1.057 if x>0 else -1.032
        sockets,ports = strip(r,f"hood_strip_{i}",(u,.30,1.219),2)
        wire = f"hotplate_power_{i+1}"
        a = plug(r,wire,"start",src,port,rear=True,ac=True)
        b = plug(r,wire,"end",sockets,ports[1],ac=True)
        path = [a,(x,.226,.93),((x+u)*.5,.224,.935),(u,.147,.938),
                (u+.077,.159,1.103),b]
        plugged_lead(r,wire,path,.0037,src.name,sockets.name,step=.038)


def rinse_tube(r):
    """The narrow white handpiece in IMG_2067 sits beside the MSINK18 basin."""
    dock = r.body("rinse_clip",(-.144,.043,TOP+.123))
    dock.box((-.041,0,-.111),(.025,.019,.025),"steel",.002)
    dock.box((-.026,0,-.095),(.026,.013,.012),"silver",.0017)
    stock.ring(dock,(0,0,-.094),.016,.010,.010,"silver")
    tip = r.body("rinse_wand",mass=.029,parent=dock.name,terminal=("rinse_tube","end"))
    tip.cyl((0,0,-.058),.008,.107,"polymer",.00125)
    tip.cyl((0,0,-.004),.0105,.012,"white",.0011,n=48,collide=False)
    tip.cyl((0,0,-.116),.005,.009,"silver",.0011)
    pipe(tip,[(0,0,-.119),(0,-.004,-.151),(.012,-.015,-.178)],.00215,"polymer")
    base = r.body("rinse_feed",(.126,.254,TOP+.009))
    base.cyl((0,0,-.004),.011,.009,"silver",.0008,n=24)
    r.cable("rinse_tube",[base.pos,(.126,.254,1.063),(.100,.249,1.168),
                           (.044,.234,1.214),(-.060,.213,1.225),(-.138,.139,1.201),
                           (-.149,.063,1.140),(-.144,.043,1.078),dock.pos],
            .0043, "polymer", start=base.name, end=dock.name, lock_start=True,
            lock_end=True, step=.031, stiffness=23.,bend_loss_s=.02)


def wash_lines(r,meta):
    for i,spray in enumerate(meta["sprays"]):
        key = spray["key"]
        x = spray["anchor"][0]
        # A service loop runs through a feedthrough below the gripper well.
        # Its depth leaves the original 1.1 m tendon as the travel stop.
        y = -.366
        route = [(x,y,.870),(x,y,.734),(x,y,.648),(x,y+.020,.599),
                 (x,-.199,.57),(x,.073,.56),(x+.018,.16,.56),
                 (x+.061,.182,.56),(x+.105,.129,.56),
                 (x+.114,-.193,.57),(x+.116,-.257,.586)]
        r.cable(key+"_line",route,.00355,mat="polymer" if i==0 else "rubber",
                start="@"+key, end="@base",step=.041,boot_step=.016,
                stiffness=.24,lock_start=True,lock_end=True,bend_loss_s=.013)
        r.hide_geoms.add(f"base__Basin_floor_{i+2}")
        # The head cannot pass through the 30 mm grommet.
        bed = r.body(key+"_feedthrough",(x,y,.657))
        for s in (-1,1):
            bed.box((s*.0275,0,0),(.025,.127,.014),None)
            bed.box((0,s*.03925,0),(.030,.0485,.014),None)
        stock.ring(bed,(0,0,.011),.024,.015,.006,"rubber")


def build(r,meta):
    metal = r.name=="sink_1"
    x = .359 if metal else 0.
    r.robot_station = (x,-.603,.914)
    r.material("duct_pvc","d3cdb4",.25,.36)
    canopy(r,metal)
    fascia(r,metal)
    trolleys(r)
    deck(r,metal)
    wash_lines(r,meta)
    if metal:
        computer(r,2.434,-.041,.878)
    else:
        rinse_tube(r)
        computer(r,2.452,-1.863,.868)
    r.camera("overview",(.042,-2.901,1.628),(.002,-.24,1.167),24.45 if metal else 27.,fstop=11)
    r.camera("room",(-2.39,-3.421,1.601),(0,-.109,1.129),29.,fstop=11)
    r.camera("deck",(-.334,-2.025,1.595),(-.071,-.03,1.036),28.7,fstop=11)
    r.camera("detail",(x+.327,-1.027,1.447),(x,-.07,.989),42.,fstop=12)
    r.camera("controls",(-.302,-1.624,1.807),(.029,-.455,1.62),42.,fstop=11)
    r.camera("nozzles",(x+.228,-.844,1.43),(x,-.269,.967),35.,fstop=14)
    r.camera("shuttles",(-.681,-1.837,.445),(.015,-.418,.264),32.,fstop=8)
    if metal:
        r.camera("filling",(.772,-.685,1.286),(.283,-.334,1.035),57.,fstop=12)
        r.camera("baths",(-1.077,-1.293,1.537),(-.58,.006,.958),47.,fstop=13)
        r.camera("dryers",(1.163,-1.876,1.292),(1.559,-.146,.961),38.,fstop=9)
    else:
        r.camera("supplies",(.433,-.956,1.479),(.772,-.082,.995),43.,fstop=13)
        r.camera("ppe",(-1.212,-1.446,2.181),(-.240,-.244,1.878),42.,fstop=9)
