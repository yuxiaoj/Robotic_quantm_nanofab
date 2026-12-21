"""Work surface, suspended instrument shelf and removable bench fittings."""
from math import pi

import numpy as np

from . import architecture, optical_auxiliary as spare, optical_bench as accessories
from . import optical_equipment as equipment, optical_interior as interior_props
from .fabrication_props import driver, hex_key, marker, reminder, shipping_box, tape_roll
from .optical_trim import rounded
from .photoptics import wire
from .photoptics_mirror import _glasses
from .photoptics_screen import overlay
from .props import BACK, FRONT, keyboard, monitor, mouse, tower


def _isolation(r):
    from .photoptics_sample import aperture
    from .fabrication_props import ring
    for name,x in (("isolation_table",.509),("laser_table",.844)):
        shell = r.bodies[name]
        base = r.body(name+"_legs",shell.point((0,0,r.floor)))
        for px in (-x,x):
            for py in (-.372,.372):
                # Cylindrical Newport Stabilizer cushions and support pistons.
                base.cyl((px,py,.266),.116,.532,"charcoal",.009, n=48)
                for z in (.026,.522):
                    ring(base,(px,py,z),.12,.112,.024,"black_al")
                base.cyl((px,py,.546),.093,.038,"steel",.003)
                base.cyl((px,py,.584),.086,.050,"rubber",.003)
                base.cyl((px,py-.113,.495),.008,.018,"brass",.0007,FRONT,False,n=6)
                for side in (1,-1):
                    yaw = pi if side>0 else 0
                    for row,label in enumerate(("Newport","Stabilizer","S-2000 Series")):
                        size = (.012,.008,.006)[row]
                        for i,char in enumerate(label):
                            a = yaw+(i-(len(label)-1)/2)*size*.68/.117
                            u,v = .11615*np.sin(a),-.11615*np.cos(a)
                            base.text(char,(px+u,py+v,.429-row*.018),size,
                                      "label",(pi/2,0,a),font="bold")
            base.rod((px,-.372,.123),(px,.372,.123),.017,"black_al")
        for y in (-.372,.372):
            base.rod((-x,y-.122,.495),(x,y-.122,.495),.0029,"copper")
        for direction in (-1,1):
            angle = FRONT if direction<0 else BACK
            edge = direction*.60963
            yy = -.029
            for label,z,sz,color in (("Newport",yy,.021,"brightprint"),
                                     ("RS 4000™",yy-.025,.0134,"bezel_silver"),
                                     ("Sealed Hole Table Top with Tuned Damping",yy-.041,.00757,"label")):
                shell.text(label,(direction*x,edge,z),sz,color,angle,font="bold",align="LEFT")
            for j in range(2):
                shell.box((direction*(x+.025+j*.016),edge,yy),(.007,.00014,.023),
                          "tape",rot=(0,.85,0),collide=False)
        for spot,angle in ((-.352,.052),(.303,-.019),(.622,-.151)):
            equipment.tape(shell,spot,-.6096,0,"red",angle,width=.019,drop=.058,top=.028)
    # The photographed dark transfer plate spans a gap between adjacent tops.
    bridge = r.body("transfer_plate",(.5715,.264,0))
    bridge.box((0,0,.0127),(.3048,1.053,.0254),"black_al",.0024)
    for i in (-2,0,2):
        for j in range(-10,11,2):
            aperture(bridge,i*.060,j*.049,.02547,collar=True)
            if abs(i)==2 and j in (-10,0,10):
                equipment.head(bridge,(i*.060,j*.049,.02575),.0047)
    for x,y in ((.098,.188),(-.041,.235),(-.092,-.099)):
        ring(bridge,(x,y,.02623),.011,.0084,.0013,"anodized")


RACK = 1.016
DESK = -.15


def _lockin(r,i):
    """Twin rack units with red seven-segment readouts at 9 s in IMG_2173."""
    b = equipment.unit(r,"lockin_"+str(i),"delay",(1.133,.691,RACK+.093*i),.008*i)
    # Keep the enclosure and rear services and exchange the front control panel.
    b.parts[:] = [p for p in b.parts if p.pos[1]>-.163]
    b.box((0,-.166,.048),(.447,.006,.087),"cream",.0012,collide=False)
    for j,title in enumerate(("CHANNEL  1","CHANNEL  2","REFERENCE")):
        x = -.118+j*.111
        b.box((x,-.169,.071),(.095,.001,.024),"meter_face",.001,collide=False)
        value = (("+9.304","+4.142","408.2"),(" 0.090","12.77","425.9"))[i][j]
        b.text(value,(x,-.16959,.071),.0109,"digit",FRONT,font="mono")
        b.text(title,(x,-.16915,.053),.0031,"black",FRONT,font="bold")
    for j in range(18):
        x = -.162+j*.0175
        for z in (.02,.035):
            equipment._face_key(b,x,-.1686,z,.012,.0062,
                                ("+","−","X","Y","◀","▶")[j%6])
    equipment._knob(b,.191,-.169,.040,.022,"bezel_silver")
    for x in (-.199,.159):
        equipment._socket(b,x,-.169,.021)
    b.text("DSP   LOCK-IN AMPLIFIER",(.18,-.16912,.081),.00357,"carbon",FRONT)


def _shelf(r):
    b = equipment._shelf(r,"instrument_shelf",-.43,2.947,.489,.452,RACK,r.ceiling,"steel")
    equipment._carrier(r,-1.356,-1.256,2.255,1.398)
    for x,power in ((.081,4.1),(1.192,4.7),(2.354,4.7)):
        b.box((x,.643,RACK-.052),(.856,.052,.076),"ivory",.0034)
        b.box((x,.643,RACK-.094),(.82,.045,.012),"diffuser",.003,collide=False)
        r.lights.append(((x,.643,RACK-.101),(.82,.041),(.875,.934,1.),power))
    b.box((1.252,.902,.874),(3.124,.052,.133),"panel",.002)
    for n,x in enumerate((.068,.67,1.189,1.536,1.954,2.683)):
        architecture.socket(r,"outlet_"+str(n),(x,.928,.874),pi)
    for x,color,angle in ((.308,"red",.107),(.994,"tape",-.214),(1.878,"black",.047)):
        equipment.tape(b,x,.489,RACK,color,angle)
    control = equipment.unit(r,"drive_laser","laser",(.07,.679,RACK))
    rounded(control,(.098,.172,.035),(.034,.012,.0036),.0034,"silver",BACK)
    control.box((.098,.1736,.035),(.019,.0014,.009),"black",.001,collide=False)
    control.text("HEAD",(.098,.1706,.048),.0036,"label",BACK)
    dmm = equipment.unit(r,"driver_meter","dmm",(.559,.655,RACK))
    dmm.text("Drive voltage",(-.053,-.14793,.052),.00842,"backlight",FRONT,font="mono",live=True)
    equipment.unit(r,"calibration_panel","patch",(.581,.666,RACK+.091),.035)
    for i in (0,1):
        _lockin(r,i)
    equipment._stack(r,"rf","dmm scope",1.609,.521,RACK)
    equipment.unit(r,"stored_dmm","dmm",(2.045,.696,RACK),-.058)
    spare._parts(r,"adapters",(2.051,.64,RACK+.091),-.146)
    shipping_box(r,"shelf_tray",(2.556,.747,RACK),(.363,.284,.131),"OPTICS",-.052)
    shipping_box(r,"shelf_box",(2.59,.766,RACK+.131),(.229,.221,.17),"SM1",.142)
    for i,(x,radius,turns) in enumerate(((-.231,.106,4),(.137,.098,3),(2.317,.088,6))):
        b.box((x,.785,.953),(.021,.006,.094),"steel",.0011)
        b.box((x,.754,.906),(.018,.068,.006),"steel",.0012)
        b.box((x,.724,.914),(.018,.005,.017),"steel",.0012)
        coil = r.body("coax_roll_"+str(i),(x,.754,.9135-radius),mass=.24)
        spare._coil(coil,radius,turns,"ivory" if i==2 else "rubber")


def interior(r):
    r.floor_mat = r.material("vinyl_tile","b4b0a4",rough=.347,style="vinyl")
    _isolation(r)
    _shelf(r)
    architecture.stockroom(r)
    interior_props._curtain(r,(3.523,1.426,0),-pi/2)
    interior_props._rack(r,(-1.38,1.454,r.floor),.147)
    interior_props._documents(r,(.227,2.965,.586),0)
    interior_props._supply_shelf(r,(1.338,2.965,.594),0)
    equipment._bench(r,"prep_bench",(.736,2.462,-.118),0,2.683)
    equipment._parts_cabinet(r,(.231,2.452,-.118),.024)
    accessories._cover(r,"dark_cover",(1.304,2.446,-.118),(.926,.474,.314),-.068)
    shipping_box(r,"returns",(.012,2.38,r.floor),(.557,.445,.604),"ISOLATORS",-.047)
    shipping_box(r,"shelf_stock",(.776,2.461,r.floor),(.751,.46,.38),"TRAY",.049)
    shipping_box(r,"shelf_spares",(.635,2.492,r.floor+.38),(.436,.353,.24),"OPTICS",-.101)
    equipment._bench(r,"acquisition_desk",(2.046,-1.398,DESK),pi,1.64)
    equipment._chair(r,(2.195,-.734,r.floor),-.285)
    rail = r.body("desk_bus",(2.08,-1.898,-.46))
    rail.box((0,0,0),(1.696,.054,.133),"panel",.002)
    for i,x in enumerate((1.399,1.836,2.363,2.646)):
        architecture.socket(r,"desk_outlet_"+str(i),(x,-1.871,-.46),pi)
    for x in (-.57,.537):
        rail.rod((x,0,0),(x,.224,0),.015,"aluminum")


def _baffle(r,name,at,width,height,angle):
    panel = r.body(name,at,angle,mass=.53+7.1*width*height)
    panel.box((0,0,height/2+.009),(width,.005,height),"abs_screen",.001)
    for x in (-.39*width,.39*width):
        panel.box((x,0,.0045),(.037,.083,.009),"black_al",.0013)
        for side in (-1,1):
            panel.box((x,side*.006,.029),(.027,.007,.04),"black_al",.001)
            equipment.head(panel,(x,side*.01,.034),.0038,FRONT)
            equipment.head(panel,(x,side*.03,.0095),.0034)
    return panel


def hardware(r):
    from .photoptics_layout import equipment as photo_layout
    photo_layout(r)
    for name,x,w,height in (("sample_baffle",-.021,.904,.283),
                             ("switch_baffle",1.120,.559,.427),
                             ("vis_baffle",1.902,.975,.352)):
        back = _baffle(r,name,(x,.889,0),w,height,pi)
        if name=="switch_baffle":
            equipment.tape(back,-.44*w,-.0025,height+.009,"charcoal",-.057,
                           width=.052,top=.005,drop=.105)
            back.box((-.435*w,-.00315,height-.073),(.048,.00026,.013),
                     "red",rot=(0,-.21,0),collide=False)
        elif name=="vis_baffle":
            back.box((0,-.00261,height+.003),(w-.004,.00019,.006),"carbon",collide=False)
            equipment.tape(back,.481*w,-.0027,height+.009,"charcoal",.031,
                           width=.022,top=.005,drop=.042)
        else:
            equipment.tape(back,.27*w,-.0025,height+.009,"red",-.077,
                           width=.026,top=.005,drop=.061)
    _baffle(r,"delay_stop",(1.854,-.234,0),.63,.173,0)
    _baffle(r,"wheel_screen",(1.472,.642,0),.371,.201,pi/2)
    _baffle(r,"return_screen",(.806,.697,0),.288,.261,pi/2)
    _baffle(r,"pump_screen",(2.501,.041,0),.281,.224,pi/2)
    cover = accessories._cover(r,"light_box",(1.038,-.149,0),(.502,.199,.276))
    for side in (-1,1):
        equipment.extrusion(cover,(side*.24,-.093,.136),(.024,.024,.272),"steel")
    spare._blackout_cloth(r,(1.022,-.16,.276),-.045)
    equipment.tape(cover,.098,-.0995,.276,"red",.104,drop=.098)
    screen = monitor(r,"monitor",(2.104,-1.573,DESK),.566,pi+.07,
                     height=.295,display="table")
    overlay(r,screen)
    reminder(screen,(.217,-.0237,.131),["CMOS","ND 3","VIS"],.052,.0049)
    pc = tower(r,"computer",(1.38,-1.336,DESK),pi)
    pc.box((.037,.1867,.326),(.031,.002,.024),"black",.0004,collide=False)
    keyboard(r,"keyboard",(2.107,-1.228,DESK),pi-.039)
    mouse(r,"mouse",(1.745,-1.194,DESK),pi+.063)
    stop = r.body("beam_stop",(.189,.037,0),-.126,mass=.228)
    stop.box((0,0,.004),(.059,.064,.008),"black_al",.0016)
    stop.box((0,0,.086),(.054,.004,.156),"black_al",.0013)
    stop.box((0,-.002,.14),(.044,.00029,.036),"paper",.0001,collide=False)
    stop.text("ALIGNMENT", (0,-.00206,.11),.0036,"label",FRONT)
    stop.text("THORLABS",(0,-.00205,.022),.0048,"label",FRONT,font="bold")
    for x in (-.017,.017):
        equipment.head(stop,(x,-.009,.0084),.00245)

    spare._parts(r,"tray_parts",(2.616,-1.573,DESK),-.213)
    spare._extension(r,"tube_sm1",-.377,.014,.25,.0548)
    spare._extension(r,"tube_short",.327,.658,-.428,.027)
    spare._fork(r,"clamping_fork",-.256,.086,-.29)
    spare._pin(r,"post",-.713,-.138,.051)
    spare._dust_cap(r,0,(.35,.752,0),-.631)
    spare._dust_cap(r,1,(2.684,-.076,0),.21)
    spare._dust_cap(r,2,(.594,.344,.0254),.076)
    spare._extension(r,"tube_spare",.636,.294,-.681,.029)
    r.bodies["tube_spare"].pos = (.636,.294,.0254)
    spare._pin(r,"spare_post",.533,.218,1.36)
    r.bodies["spare_post"].pos = (.533,.218,.0254)
    spare._bnc(r,"bnc_spare",(.576,.133,.0254),-.224)
    spare._spanner(r,(-.822,-.16,0),1.173)
    for i,(x,y,z,a) in enumerate(((-.872,-.049,0,-.164),(2.618,-1.316,DESK,.064),
                                  (2.601,-1.32,DESK+.021,-.27),(2.70,-1.344,DESK,-.142))):
        accessories.lens_case(r,"filter_"+str(i),(x,y,z),a)
    spare._loose_coax(r,(2.777,.06,0))
    tape_roll(r,"masking_tape",(2.47,-1.46,DESK))
    tape_roll(r,"kapton",(-.909,-.181,0),amber=True)
    marker(r,"marker",(.394,.42,0),1.55,cap="tape")
    hex_key(r,"ball_key",(-.592,-.101,0),.812,length=.079)
    driver(r,"hex_driver",(-.625,-.208,0),-.127,color="yellow")
    driver(r,"driver_2",(2.201,-.151,0),-.116)
    _glasses(r,(2.525,-1.193,DESK),pi+.092)
    r.powered["display_table"] = ("display_port","pc_power","screen_power")
    r.powered["icy"] = ("laser_input",)


def leads(r):
    from .photoptics_sources import HEAD_HEIGHT
    b = r.bodies
    def outlet(i):
        return b["outlet_"+str(i)],(0,-.010,.021),FRONT,"AC"

    drive,dmm = b["drive_laser"],b["driver_meter"]
    wire(r,"laser_input",(drive,(.178,.173,.026),BACK,"IEC"),outlet(0),
         [(.231,1.029,1.04),(.245,1.152,.714),(.165,1.167,.586),(.076,1.124,.69)],.00319)
    wire(r,"laser_drive",(drive,(.098,.176,.035),BACK,"DE9"),
         (b["jds_controller"],(0,.068,.031),BACK,"DE9"),
         [(.208,1.036,1.04),(.46,1.036,.615),(.755,.982,.512),
          (1.044,.838,.477),(1.29,.827,.29)],.00336)
    wire(r,"shg_head",(b["jds_controller"],(-.085,0,.036),(pi/2,0,-pi/2),"DE9"),
         (b["laser"],(0,.064,HEAD_HEIGHT),BACK,"DE9"),
         [(1.083,.748,.019),(.932,.751,.008),(.891,.638,.008),(.926,.557,.032)],.00345,step=.043)
    wire(r,"pump_input",(b["chameleon"],(.306,0,.043),(pi/2,0,pi/2),"IEC"),outlet(5),
         [(3.085,.684,-.132),(3.103,.911,-.241),(2.936,1.047,.033),(2.804,1.115,.554)],.00344)
    wire(r,"pump_data",(b["pump_console"],(.126,.013,.098),(pi/2,0,pi/2),"DC"),
         (b["chameleon"],(-.269,-.154,.068),FRONT,"DC"),
         [(2.321,.564,.211),(2.336,.459,.181),(2.383,.399,.114)],.00231,step=.037)
    wire(r,"sync_out",(b["jds_controller"],(.041,-.067,.052),FRONT,"BNC"),
         (b["compact_opo"],(.003,-.228,.159),FRONT,"BNC"),
         [(1.427,.557,.158),(1.473,.557,.232),(1.687,.483,.207),(1.825,.475,.197),
          (1.999,.532,.202),(2.221,.48,.195),(2.266,.32,.207),(2.211,.295,.144)],
         .00257,step=.038)
    wire(r,"delay_trigger",(b["delay_cart"],(-.026,-.043,.008),FRONT,"DC"),
         (b["compact_opo"],(-.074,-.229,.121),FRONT,"BNC"),
         [(2.134,.306,.053),(2.307,.265,.012),(2.345,.176,.013),(2.342,.032,.013),
          (2.115,.02,.034),(2.142,.13,.186)],.00224,"tape",step=.039)
    wire(r,"dmm_power",(dmm,(.114,.146,.026),BACK,"IEC"),outlet(1),
         [(.698,1.003,1.045),(.827,1.176,.79),(.718,1.177,.739)],.00312)
    wire(r,"current_monitor",(drive,(.176,-.1857,.034),FRONT,"BNC"),
         (dmm,(.05544,-.1559,.02065),FRONT,"BNC"),
         [(.239,.344,.822),(.281,.335,.733),(.417,.247,.582),(.588,.286,.741)],.00249)
    for i in (0,1):
        port = -.038+.052*i
        wire(r,"patch_"+str(i),(b["calibration_panel"],(port,-.141,.032),FRONT,"BNC"),
             (b["lockin_"+str(i)],(-.199,-.181,.021),FRONT,"BNC"),
             [(.522,.411-.059*i,.887),(.541,.402-.071*i,.602-i*.12),(.715,.39-.064*i,.518-i*.138),
              (.852,.393-.068*i,.601-i*.12),(.952,.416-.064*i,.791)],.00255)
    wire(r,"si_detector",(b["power_head"],(.028,0,.14),(0,pi/2,0),"DC"),
         (b["power_meter"],(0,.089,.019),BACK,"DE9"),
         [(.159,.274,.101),(.184,.227,.029),(.181,.156,.006),
          (.315,.088,.015),(.459,.029,.057)],.00246,step=.036)
    pc,screen = b["computer"],b["monitor"]
    wire(r,"camera_usb",(b["camera_v"],(.002,.035,0),BACK,"USB"),
         (pc,(-.045,-.191,.274),FRONT,"USB"),
         [(.471,-.12,.105),(.476,-.238,.056),(.627,-.303,.048),(.881,-.335,-.214),
          (1.166,-.614,-.625),(1.423,-.956,-.402),(1.438,-.994,.011)],.00273)
    wire(r,"meter_usb",(b["power_meter"],(.038,.089,.022),BACK,"USB"),
         (pc,(-.023,-.191,.274),FRONT,"USB"),
         [(.652,.038,.035),(.727,-.078,.034),(.739,-.296,.031),(.916,-.417,-.292),
          (1.148,-.644,-.488),(1.35,-.878,-.385),(1.377,-1.003,.044)],.00214)
    wire(r,"display_port",(screen,(.093,.0354,.25),BACK,"DP"),
         (pc,(-.035,.1885,.112),BACK,"DP"),
         [(1.931,-1.703,-.048),(1.8,-1.664,-.115),(1.608,-1.71,-.143),(1.479,-1.648,-.063)],
         .00324)
    wire(r,"screen_power",(screen,(.07,.0354,.25),BACK,"DC"),
         (b["desk_outlet_1"],(0,-.010,.021),FRONT,"AC"),
         [(2.126,-1.792,-.002),(2.112,-1.783,-.271),(2.032,-1.671,-.526),
          (1.867,-1.72,-.502)],.00252)
    wire(r,"pc_power",(pc,(.037,.1885,.326),BACK,"IEC"),
         (b["desk_outlet_0"],(0,-.010,-.021),FRONT,"AC"),
         [(1.288,-1.772,.032),(1.222,-1.836,-.235),(1.251,-1.795,-.617),
          (1.352,-1.788,-.589)],.00334)
    wire(r,"lamp_input",(b["fiber_lamp"],(.036,.122,.041),BACK,"IEC"),
         (b["outlet_0"],(0,-.010,-.021),FRONT,"AC"),
         [(.274,.732,.088),(.22,.798,.214),(.163,.847,.345),(.103,1.047,.382),
          (-.002,1.093,.474),(.022,1.101,.776)],.00311)
    wire(r,"lamp_guide",(b["fiber_lamp"],(-.035,-.141,.063),FRONT,"FC"),
         (b["inspection_lens"],(0,.026,.14),BACK,"FC"),
         [(.761,.517,.056),(.688,.409,.037),(.686,.17,.037),(.559,.093,.037),
          (.458,.225,.037),(.421,.386,.041),(.409,.528,.048),(.402,.643,.084),
          (.351,.648,.128)],.00386,step=.034,ribbed=.0032)
    _umbilicals(r)


def _umbilicals(r):
    """Braided light guides, cooling lines and suspended loop service leads."""
    b = r.bodies
    rack = b["instrument_shelf"]
    for i,y in enumerate((.482,.713)):
        z = .613
        x = -.921
        metal = "steel" if not i else "rubber"
        r.cable("return_"+str(i),[(x,y,z),(-1.089,y,.543),(-1.142,y+.081,.776),
                                   (-1.351,y+.19,1.087),(-1.362,y+.183,1.392)],
                .014,metal,"cryostat","ceiling_tray",step=.059,stiffness=.21,
                ribbed=.0049,lock_start=True,lock_end=True)
    for i,y in enumerate((.616,.723)):
        b["chameleon"].cyl((.305,y-.664,.122),.011,.031,"silver",
                           .001,(0,pi/2,0),False,n=12)
        top = 2.629+.057*i
        rack.cyl((top,.81,1.),.013,.058,"post_chrome",.002,collide=False,n=6)
        r.cable("coolant_"+str(i),[(2.952,y,.122),(3.06,y,.122),(3.158,1.041+i*.059,-.136),
                                    (2.823,1.092+i*.059,-.44),(2.597+i*.024,1.013,.136),
                                    (top,.827,.799),(top,.81,.962),(top,.81,.982)],
                .0042,"ivory","chameleon",rack.name,step=.081,lock_start=True,lock_end=True)
    for i in (0,1):
        x,y = (1.164,.687) if i==0 else (.984,.707)
        sleeve = r.body("guide_"+str(i),(x,y,0))
        sleeve.cyl((0,0,.022),.019,.044,"black_al",.00087)
        sleeve.cyl((0,0,.058),.011,.031,"chrome",.00033)
        sleeve.cyl((0,0,.074),.009,.018,"black_al",.00065)
        sleeve.cyl((0,0,.086),.0046,.018,"rubber",.00084)
        sleeve.cyl((0,0,.087),.0047,.015,"warning",collide=False)
        sleeve.box((.011,-.001,.087),(.022,.0009,.01),"warning",.00033,collide=False)
        sleeve.text("FIBRE",(.013,-.00049,.087),.0031,"black",BACK,font="bold")
        rack.cyl((.486+i*.053,.807,1.),.011,.044,"anodized",collide=False)
        r.cable("light_guide_"+str(i),[(x,y,.094),(x,y,.133),
                                       (x-.018,y-.043,.201),(x-.132,.621,.267),
                                       (.758,.586+.066*i,.451),(.57+i*.047,.785,.805),
                                       (.486+i*.053,.807,.921),(.486+i*.053,.807,.985)],
                .00254,"post_chrome",sleeve.name,rack.name,step=.042,ribbed=.00184,
                lock_start=True,lock_end=True)


def views(r):
    # Picture 2165 looks across the pump table. The reverse sweep in
    # 2173 faces the OptiCool from the short side of its optical deck.
    r.camera("overview",(-.51,-2.577,1.491),(.822,.336,.176),26,fstop=11)
    r.camera("reference",(1.478,1.123,.853),(1.466,.364,.002),28.65,
             fstop=10,aspect=4/3)
    r.camera("optical_path",(.551,-.047,1.936),(.551,.288,.088),22,
             fstop=14,aspect=16/9)
    r.camera("transfer",(1.041,.904,.775),(.817,.315,.096),24,fstop=10,aspect=4/3)
    r.camera("sample_bench",(.052,.712,.860),(-.028,.260,.077),24,
             fstop=12,roll=.14,aspect=4/3)
    r.camera("cryostat",(.494,-.856,.826),(-.570,.318,.318),35,fstop=12)
    r.camera("towers",(.687,-.46,.581),(-.045,.203,.108),39,fstop=13)
    r.camera("pump",(2.553,1.865,.827),(2.43,.62,.035),38,fstop=11)
    r.camera("filter_wheels",(1.394,.834,.396),(1.41,.508,.145),32,fstop=13)
    r.camera("mirror_pair",(-.568,-.301,.241),(-.33,-.087,.1),59,fstop=24)
    r.camera("waveplate",(-.334,-.19,.195),(-.138,-.078,.139),61,fstop=32)
    r.camera("detectors",(-.213,-.405,.42),(.132,.064,.124),36,fstop=15)
    r.camera("readout",(.302,-.519,.363),(.523,-.123,.069),52,fstop=15)
    r.camera("laser",(1.364,.349,.331),(1.116,.548,.051),46,fstop=19)
    r.camera("workstation",(1.572,-.401,.442),(2.086,-1.402,.078),38,fstop=10)
    r.camera("service",(.979,-1.351,1.137),(1.013,.518,.595),27,fstop=11)
    r.camera("room",(2.94,2.094,1.03),(.945,.485,.107),24,fstop=8)
    if r.profile=="yam7-sharpa":
        r.camera("robot",(-.884,-1.307,1.418),(-.092,-.112,.235),34,fstop=9)
        r.camera("waveplate_turn",(-.289,-.023,.166),(-.166,-.077,.154),34,fstop=27)
    elif r.profile:
        r.camera("robot",(1.1,-1.936,1.128),(.069,-.029,.238),32,fstop=9)
    if r.profile=="panda":
        r.camera("beam_hold",(-.08,-.146,.156),(.027,.022,.142),58,fstop=28)
