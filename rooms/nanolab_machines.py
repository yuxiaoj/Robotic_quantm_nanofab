"""MLA150, XETCH and the bake rack. Native stage, wafer and lid remain live."""
import numpy as np

from . import fabrication_props as stock
from .cleanroom_equipment import bench
from .decals import decal
from .handling_lab import pinch_tool, plug, sample_dish
from .microscopy_details import plugged_lead
from .nanolab import COMPUTER, computer, live_fields, strip
from .props import FRONT, keyboard, mouse, screw, tower
from .fabrication_stock import tissues


def loading_tray(r, x, y, z):
    bench(r,"loading_station",x,y,.585,.697,z)
    stock.die_case(r,"sample_case",(x+.102,y-.157,z),.106,printed=True)
    stock.petri(r,"carrier_dish",(x-.151,y-.074,z),.345,marking="Si")
    stock.marker(r,"lab_pen",(x-.116,y-.254,z),-.106)
    stock.tape_roll(r,"kapton",(x+.188,y+.047,z),amber=True)
    stock.hardware_box(r,"carrier_box",(x-.115,y+.217,z),.126)
    pinch_tool(r,(x+.095,y-.061,z),-.185)
    tissues(r,(x+.143,y+.218,z),-.128)
    for j in range(2):
        bucket = r.body("loading_bin_"+str(j+1),(x+.223*(j-.5),y+.032,.19259),.044-j*.081,mass=.85)
        bucket.box((0,0,.096),(.195,.325,.192),"polymer",.014)
        bucket.box((0,0,.19),(.202,.33,.022),"mould_blue" if j else "white",.005)
        bucket.box((0,-.163,.104),(.125,.001,.042),"paper",.00035,collide=False)
        bucket.text("CARRIERS" if j else "MASK BOXES",(0,-.164,.103),.010,"black",FRONT,font="bold")


def mla(r):
    from . import nanolab_carrier
    nanolab_carrier.build(r)
    r.robot_station = (-.13,-.80,.94)
    computer(r,-1.113,-.32,.85)
    loading_tray(r,1.023,-.332,.91)
    # The original CAD has flat pictograms. Printed film sits on the
    # removable guide documentation plate visible in the close photograph.
    b = r.body("head_label")
    b.box((-.2105,-.2526,1.145),(.499,.0005,.1115),"black",.0002,collide=False)
    decal(r,b,"mla_load",lambda u,v:(-.2105+.499*u,-.25293,1.145+.110*v))
    decal(r,b,"mla_laser",lambda u,v:(.411+.089*u,-.2517,1.201+.039*v))
    decal(r,b,"mla_laser",lambda u,v:(.570+.072*u,-.651,1.260+.047*v))
    apron = r.body("stage_laser_label",parent="@stage_x")
    decal(r,apron,"mla_laser",lambda u,v:(.083*u,-.1979,.068+.027*v))
    r.hide.append("vacuum_reading")
    b.box((.341,-.419,.8913),(.065,.032,.0003),"nl_lcd",.00012,collide=False)
    b.text("MLA gauge",(.341,-.419,.8916),.0104,"cr_digits",font="mono",live=True)
    # External pressure line alongside the controller. Leave the whole
    # swept volume of the stage and the interlocked sash unobstructed.
    port = r.body("pressure_glands")
    for x,y,z in ((.364,-.357,.849),(.353,-.249,1.068)):
        port.cyl((x,y,z),.0083,.025,"steel",.0005,FRONT,False,n=6)
        port.cyl((x,y-.009 if z>1 else y+.009,z),.0051,.015,
                 "anodized",.00035,FRONT,False)
    plugged_lead(r,"vacuum_supply",[(.364,-.340,.849),(.343,-.269,.833),(.302,-.273,.859),
                                    (.292,-.282,.922),(.310,-.309,1.044),(.353,-.266,1.068)],
                 .0031,port.name,port.name,step=.027,bend_loss_s=.008)
    # Frame fasteners, cylinder heads, witness marks and the work light.
    for x in (-.472,.274,.469):
        for z in (1.058,1.231):
            screw(b,(x,-.2494,z),.0041,-1)
    for x,y in ((-.379,-.185),(-.324,-.192),(-.103,-.17),(.22,-.17)):
        b.cyl((x,y,1.255),.018,.012,"black",.0006,collide=False)
        b.cyl((x,y,1.268),.011,.015,"steel",.0006,collide=False,n=6)
        b.cyl((x,y,1.282),.0073,.015,"anodized",.0003,collide=False)
    b.box((0,-.492,1.448),(.784,.028,.014),"anodized",.002,collide=False)
    r.material("nl_bay_light","fddba2",style="flat",emission=1.7)
    b.box((0,-.493,1.441),(.751,.022,.004),"nl_bay_light",.001,collide=False)
    r.lights.append(((0,-.495,1.438),(.74,.022),(1.,.77,.43),4.5))
    r.camera("overview",(-.72,-3.79,1.61),(-.12,-.416,1.05),37.4,fstop=10)
    r.camera("room",(2.50,-3.37,1.59),(-.39,-.15,1.14),27,fstop=10)
    r.camera("detail",(.03,-1.58,1.241),(-.083,-.26,1.06),43.,fstop=12)
    r.camera("stage",(.271,-.863,1.326),(-.084,-.308,.914),45.,fstop=14)
    r.camera("console",(.263,-.773,1.345),(.364,-.427,.889),70,fstop=13)
    r.camera("sample",(-.186,-.993,1.159),(-.244,-.722,.947),82,fstop=15)
    r.camera("controls",(.901,-1.44,1.287),(.507,-.640,1.086),40,fstop=6.3)


def etcher_pc(r):
    # X3 in the reference has a 4:3 screen on a bracket and a beige keyboard.
    # Replace the welded screen with a swivel at the existing bracket.
    r.hide.extend(["LCD", "Screen", "Menu", "Load / Change Sample", "Maintenance", "System Status"])
    r.hide_geoms.update(("base__LCD","visual_base__teal"))
    for finish in ("black","ice","indigo","paper"):
        r.trim_mesh["base__"+finish+".obj"] = [((.269,.102,1.445),(.679,.160,1.767))]
    bracket = r.body("display_bracket")
    bracket.box((.418,.13,1.526),(.076,.070,.058),"anodized",.004,collide=False)
    panel = r.body("display",(.475,.077,1.606),mass=3.11,
                   joint=dict(type="hinge",pos=(-.056,.037,-.081),axis=(0,0,1),
                              frictionloss=.29,damping=.36,range=(-.38,.46)))
    panel.box((0,0,0),(.402,.048,.314),"black",.004)
    panel.box((0,-.021,0),(.403,.011,.315),"charcoal",.002,collide=False)
    panel.box((0,.020,.018),(.348,.021,.227),"plastic",.006,collide=False)
    for j in range(30):
        panel.box((-.15+j*.010,.031,.101),(.004,.0008,.048),"black",.00032,collide=False)
    for i in range(5):
        panel.cyl((.110+i*.017,-.0265,-.146),.0039,.004,
                  "ledgreen" if i==4 else "black",.00065,FRONT,False)
    panel.text("DELL",(0,-.0266,-.146),.0066,"silver",FRONT,font="bold")
    mat = r.material("display_etcher_2","c0cfdf",style="display_etcher_2")
    r.powered[mat] = COMPUTER
    panel.box((0,-.0265,.002),(.372,.001,.275),mat,.0004,collide=False)
    live_fields(r,panel,(0,-.02725,.002),.372,.275)
    bracket.box((.645,-.091,1.059),(.604,.274,.023),"charcoal",.008)
    bracket.box((.494,.075,1.052),(.217,.198,.016),"anodized",.004)
    for x in (.368,.773):
        bracket.cyl((x,-.21,1.071),.0042,.002,"steel",.0003,collide=False)
    mouse(r,"mouse",(.877,-.093,1.0706),-.263)
    keys = keyboard(r,"keyboard",(.592,-.119,1.0705),-.075)
    for name,color in (("keyboard_case","e4dfa7"),("keycap","dfdaae"),
                       ("key_shine","dfdcc7"),("keyink","282d32")):
        finish = r.material("x3_"+name,color,rough=.43)
        for part in keys.parts:
            if part.mat==name:
                part.mat=finish
    pc = tower(r,"computer",(.503,.031,.0001))
    outlet,ports = strip(r,"console_strip",(.542,.994,.373),3)
    name = "computer_power"
    a = plug(r,name,"start",pc,(.028,.191,.351),rear=True,ac=True)
    b = plug(r,name,"end",outlet,ports[1],ac=True)
    plugged_lead(r,name,[a,(.570,.362,.056),(.633,.542,.009),(.711,.649,.007),(.633,.784,.048),b],
                 .0034,pc.name,outlet.name)
    for name,source,socket,terminal,midpoints in (
        ("display_link",panel,(.103,.031,-.086),(-.055,.19,.22),
         [(.551,.279,1.389),(.449,.325,1.143),(.404,.362,.601),(.444,.301,.173)]),
        ("keyboard_usb",keys,(.035,.072,.011),(.038,.19,.271),
         [(.639,.064,1.077),(.677,.158,.886),(.624,.316,.458),(.565,.297,.241)])):
        a = plug(r,name,"start",source,socket,rear=True)
        b = plug(r,name,"end",pc,terminal,rear=True)
        plugged_lead(r,name,[a,*midpoints,b],.0025,source.name,pc.name,end_axis=(0,1,0))


def etcher_2(r):
    r.robot_station = (.045,-.542,1.071)
    etcher_pc(r)
    loading_tray(r,-1.025,-.040,.948)
    r.hide.extend(["chamber_reading","pressure_state"])
    b = r.body("xetch_state")
    b.box((.28,-.10,1.09744),(.064,.024,.00031),"nl_lcd",.00011,collide=False)
    b.text("X3 gauge",(.28,-.10,1.09771),.0107,"nl_lcd_light",font="mono",live=True)
    decal(r,b,"xetch_card",lambda u,v:(-.242+.118*u,-.279,.825+.150*v))
    # Fire extinguisher in a wall bracket behind the boom. Empty storage
    # fittings, clipped piping and a regulator are visible through the hood.
    wall = r.body("xetch_services",(-.562,.773,0))
    wall.box((0,.058,.837),(.211,.063,1.671),"cr_frame",.006)
    wall.box((0,-.053,.628),(.188,.17,.011),"black",.002)
    red = r.body("extinguisher",(-.562,.722,.6337),.36,mass=4.6)
    red.cyl((0,0,.201),.067,.401,"nl_red",.018,n=48)
    red.cyl((0,0,.23),.0671,.171,"label",.0004,collide=False,n=48)
    red.cyl((0,0,.416),.022,.058,"brass",.002)
    for z,a in ((.438,.11),(.452,-.13)):
        red.box((.028,0,z),(.093,.020,.009),"black",.002,rot=(0,a,0))
    red.cyl((0,-.019,.426),.017,.026,"steel",.001,FRONT,False)
    red.cyl((0,-.033,.426),.014,.002,"paper",rot=FRONT,collide=False)
    red.text("CO₂",(0,-.0673,.236),.015,"nl_red",FRONT,font="bold")
    # A folded clear guard keeps the emergency stop accessible from the front.
    guard = r.body("emergency_stop_guard",(0,-.311,.891))
    for side in (-1,1):
        guard.box((side*.033,0,0),(.0044,.058,.106),"acrylic",.0014)
        screw(guard,(side*.056,.022,-.049),.0025,-1)
    cover = r.body("viewport_disc",parent="@viewport")
    r.material("x3_diffuser","e5e6e0",.0,.145,"glass",transmission=.845)
    cover.lathe((0,-.149,.0224),[(0,-.00028),(.1298,-.00028),(.1303,-.00020),
                                (.1303,.00018),(.1301,.00028),(.13,.00028),(0,.00028)],
                "x3_diffuser",n=144)
    r.material("x3_etch_marks","f3f5ed",rough=.254,style="glass",transmission=.294)
    for i in range(-6,7):
        for j in range(-6,7):
            if i*i+j*j <= 42:
                cover.cyl((i*.014,-.149+j*.014,.02278),.00185,.00014,
                          "x3_etch_marks",.00004,n=18,collide=False)
    # The rear-frame amber panel provides the warm reflection in the glass.
    wall.box((.53,.126,1.385),(.89,.012,.69),"amber_pc",.003)
    for x in (.064,1.008):
        wall.box((x,.131,1.16),(.040,.043,1.19),"aluminum",.002)
        wall.box((x,.107,1.16),(.008,.005,1.185),"black",.0006,collide=False)
        for z in (.575,1.044,1.724):
            screw(wall,(x,.102,z),.004,-1)
    for z in (1.037,1.732):
        wall.box((.53,.13,z),(.917,.036,.016),"aluminum",.002)
    for j in range(4):
        wall.cyl((.16+.145*j,.174,1.45),.014,1.816,"silver",collide=False)
        wall.cyl((.16+.145*j,.174,1.54),.019,.137,"brass",.006,collide=False,n=6)
    from .cleanroom_equipment import wipe
    wipe(r,"folded_wipe",(.06,-.048,1.52154),.146,.219,.113)
    r.lights.append(((.038,.924,1.961),(.719,.072),(1.,.725,.298),4.1))
    r.camera("overview",(.665,-2.779,1.68),(.068,.00,.89),30.5,fstop=10)
    r.camera("room",(-1.82,-3.24,1.638),(.11,.142,.852),32.,fstop=10)
    r.camera("front",(.052,-1.965,1.548),(.01,0,1.291),47,fstop=13)
    r.camera("detail",(.509,-1.155,1.598),(.005,-.025,1.265),42.,fstop=12)
    r.camera("chamber",(.173,-.669,1.644),(.00,-.036,1.126),61.,fstop=14)
    r.camera("focus",(-.886,-.794,1.492),(-.326,-.23,1.27),57,fstop=9)
    r.camera("console",(.794,-.777,1.582),(.477,.044,1.395),35.,fstop=10)


def foil_skirt(r, body, width, depth):
    """Ribbed edges folded over the rim of the foil-covered ceramic."""
    r.material("al_foil","ebeced",.97,.205,"steel")
    rng = np.random.default_rng(15)
    vertices,faces = [],[]
    for axis,span,across in ((0, width, depth), (1, depth, width)):
        for side in (-1,1):
            offset = len(vertices)
            count = round(span/.0036)
            peaks = rng.random(count)
            for i in range(count):
                u = span*(i/(count-1)-.5)
                crest = .65*peaks[i] + .35*peaks[i-1]
                for j,(v,h) in enumerate(((-.004,.0983),(-.001,.0981),
                                          (.0007,.096),(.00085,.089),(.001,.082),(-.0006,.0793))):
                    lift = (crest+.5*rng.random()) * (.00027 if j<2 else .00143)
                    v = side*(across/2+v+lift)
                    x,y = (u,v) if axis==0 else (v,u)
                    vertices.append((x,y+.021,h+lift))
                    if i and j:
                        k=offset+i*6+j
                        faces.extend(((k,k-1,k-6),(k-6,k-1,k-7)))
    body.mesh(vertices,faces,"al_foil")


def auxiliary_plate(r,name,pos,rot=0, w=.203,d=.227,foil=False):
    """Unnumbered, portable heater with an inclined face and a loose dial."""
    b = r.body(name,pos,rot,mass=2.85)
    for x in (-w*.404,w*.404):
        for y in (-d*.383,d*.383):
            b.cyl((x,y,.005),.009,.00985,"rubber",.00065)
    b.box((0,.018,.040),(w,d-.036,.060),"ivory",.009)
    b.box((0,0,.017),(w-.003,d,.014),"ivory",.006)
    b.box((0,.021,.075),(w-.029,d-.065,.010),"steel",.002)
    b.box((0,.021,.089),(w-.012,d-.053,.018),"foil" if foil else "nl_top",.005)
    if foil:
        foil_skirt(r,b,w-.012,d-.053)
        b.box((0,.021,.0982),(w-.018,d-.059,.0012),"charcoal",.0004,collide=False)
    face = r.body(name+"_panel",(0,-d/2+.016,.044),(.908,0,0),parent=b.name)
    face.box((0,0,-.006),(w-.001,.073,.026),"ivory",.009)
    key = r.material("warm_grey","d9e1d7",rough=.33)
    face.box((0,0,.00755),(w-.015,.061,.00143),key,.00063,collide=False)
    if not foil:
        face.box((0,-.020,.00831),(w-.015,.018,.00026),"navy_pp",.0001,collide=False)
    face.text("Thermo" if foil else "Fisherbrand",(.059,.017,.0085),
              .0067,"nl_red" if foil else "black",font="bold")
    face.text("SCIENTIFIC" if foil else "Isotemp",(.059,.010,.0085),.0042,"black")
    face.box((-.039,.018,.0084),(.027,.012,.001),"nl_lcd",.0004,collide=False)
    face.text(name+" target",(-.039,.018,.0091),.011,"nl_lcd_light",font="mono",live=True)
    face.text("SET °C",(-.011,.018,.0085),.0044,"black")
    face.cyl((-.061,.017,.009),.0025,.001,"red" if foil else "nl_unlit",
             .00035,collide=False)
    knob = r.body(name+"_dial",(-.039,-.008,.009),parent=face.name,mass=.018,
                  joint=dict(type="hinge",axis=(0,0,-1),range=(-1.6,3.1),
                             damping=.002,frictionloss=.014))
    finish = "ivory" if foil else "black"
    knob.cyl((0,0,.009),.0155,.017,finish,.0011,n=64)
    knob.cyl((0,0,.017),.0136,.0018,"steel",.00055,n=64,collide=False)
    knob.box((0,0,.0196),(.024,.0068,.005),"cream",.0017,rot=-.81 if foil else 1.12)
    for s in (-1,1):
        for j in range(8):
            b.box((s*w/2,.009*j,.043),(.0006,.0028,.024),"charcoal",.0002,collide=False)
    return b


def multi_hotplate(r):
    r.robot_station = (0,-.535,.078)
    bench(r,"bake_table",-.094,-.031,1.474,.966,0.)
    computer(r,1.093,.008,0.)
    rear = r.body("vented_splashback")
    rear.box((-.11,.568,.394),(1.462,.052,.782),"nl_burnished",.006)
    for x in (-.72,.516):
        rear.box((x,.503,.021),(.031,.106,.038),"steel",.005)
    for x in np.arange(-.673,.51,.034):
        rear.box((x,.538,.624),(.016,.006,.104),"anodized",.002,collide=False)
    for x in (-.790,-.402,-.012,.363,.584):
        for z in (.318,.724):
            screw(rear,(x,.542,z),.0038,-1)
    auxiliary_plate(r,"auxiliary_rear",(.251,.193,.21),-.098,w=.226,d=.302)
    auxiliary_plate(r,"auxiliary_front",(.263,-.133,.056),.038,w=.268,d=.19,foil=True)
    r.material("heater_yellow","ffc049",rough=.323,style="paint")
    r.assign["ivory"] = "heater_yellow"
    tag = r.body("calibration_tag",parent="@panel3")
    tag.box((.039,.012,.0058),(.018,.052,.00023),"paper",.0001,collide=False)
    tag.box((.039,.031,.00597),(.017,.005,.00011),"charcoal",collide=False)
    tag.text("TESTED",(.039,.031,.00606),.0025,"paper",font="bold")
    tag.text("QC\nTEMP.\nN° 03",(.039,.015,.00606),.0033,"nl_ink",font="mono")
    for i in range(12):
        tag.box((.032+.00123*i,.000,.00606),(.00044+.00026*(i%2),.009,.00008),
                "black",collide=False)
    batch = r.body("used_ceramic")
    for x,y,z,size,finish in ((-.314,-.155175,.158,.241,"plate_sear"),
                               (-.046,-.198075,.161,.168,"plate_ring")):
        decal(r,batch,finish,lambda u,v:(x+size*u,y+size*v,z+.000025),rough=.43)
    # The compact laminator visible below the hotplates rests on the
    # utility shelf. Its keys and slot are part of a single loose housing.
    b = r.body("laminator",(-.246,-.176,r.floor+.19259),-.029,mass=4.2)
    b.box((0,0,.051),(.507,.209,.102),"ivory",.010)
    b.box((0,-.105,.046),(.392,.002,.010),"charcoal",.0007,collide=False)
    b.box((-.010,-.146,.037),(.407,.092,.006),"white",.002)
    for j in range(32):
        b.box((-.196+j*.011,.029,.1022),(.004,.091,.00045),"charcoal",.0002,collide=False)
    b.box((.209,-.020,.1025),(.053,.147,.002),"plastic",.0008,collide=False)
    for j in range(9):
        b.box((.193+.015*(j%3),-.070+.014*(j//3),.105),(.011,.011,.003),
              "red" if j==2 else "cr_ivory",.001,collide=False)
    b.text("SKY",(-.036,-.062,.103),.013,"navy_pp",font="bold")
    tissues(r,(.336,-.144,r.floor+.19259), .043)
    sample_dish(r,"dispensing_pan",(-.654,-.095,.00006),.123)
    stock.tape_roll(r,"masking_tape",(.564,.137,0),amber=True)
    stock.marker(r,"scribe",(-.611,-.32,0),.336)
    stock.vial(r,"sample_vial",(-.613,.260,0))
    stock.die_case(r,"die_box",(-.71,.182,0),-.159,printed=True)
    pinch_tool(r,(.539,-.199,0),1.36)
    outlets,ports = strip(r,"heater_strip",(-.186,.523,.446),6)
    for i,x in enumerate((-.314,-.046,-.314,-.046),1):
        wire = f"hotplate_power_{i}"
        source = r.body(f"heater_entry_{i}",(x,.342 if i<=2 else (-.011 if i==3 else -.092),
                                             .251 if i<=2 else .100))
        source.box((0,.003,0),(.034,.009,.024),"black",.002,collide=False)
        a = plug(r,wire,"start",source,(0,.008,0),rear=True,ac=True)
        b = plug(r,wire,"end",outlets,ports[(2,4,0,5)[i-1]],ac=True)
        if i<=2:
            route = [(x+.072,.432,.226),(x+.123,.387,.27),(b[0]+.050,.412,.360)]
        else:
            u = -.360 if i==3 else .066
            route = [(x,.213,.072),(u,.383,.085),(u,.487,.109),(u,.492,.309),
                     (b[0],.411,.384)]
        plugged_lead(r,wire,[a,*route,b],.00345,source.name,outlets.name,step=.048)
    # The two loose units at the right return to a separate low socket strip.
    outlets, ports = strip(r,"auxiliary_strip",(.301,.521,.295),2)
    for i,name,depth in ((5,"auxiliary_rear",.302),(6,"auxiliary_front",.190)):
        wire = "hotplate_power_"+str(i)
        heater = r.bodies[name]
        a = plug(r,wire,"start",heater,(0,depth/2,.037),rear=True,ac=True)
        b = plug(r,wire,"end",outlets,ports[i-5],ac=True)
        if i==5:
            route = [(.199,.432,.238),(.163,.397,.220),(.228,.381,.271)]
        else:
            route = [(.323,.153,.081),(.373,.332,.059),(.392,.466,.139),(.373,.459,.252)]
        plugged_lead(r,wire,[a,*route,b],.0031,heater.name,outlets.name,step=.039)
    r.camera("overview",(.44,-1.799,1.066),(-.015,-.03,.143),42.,fstop=11)
    r.camera("room",(-1.71,-2.677,1.01),(.10,0,.075),31.,fstop=10)
    r.camera("detail",(.071,-1.379,.823),(-.049,.0,.181),47.,fstop=14)
    r.camera("controls",(-.616,-.762,.33),(-.295,-.379,.109),61.,fstop=10)
    r.camera("sample",(.289,-.545,.288),(.177,-.318,.061),86.,fstop=13)
    r.camera("services",(.380,.035,.745),(-.182,.441,.306),47.,fstop=12)
