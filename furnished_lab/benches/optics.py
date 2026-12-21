"""An unpowered folded optical train, based on photos 2165–2167.

The carrier and tool positions at the south edge vary by task seed.
All the installed optics use the Newport hole pattern behind that edge.
"""
from math import pi, radians

import numpy as np

from mobile_lab.process_demo import shot
from rooms import fabrication_props as props
from rooms import fabrication_stock, optical_equipment as gear, photoptics_lab
from rooms import photoptics_layout, photoptics_sample, photoptics_sources, photoptics_table
from rooms.optical_trim import flutes, inventory
from rooms.photoptics_mirror import _glasses
from rooms.props import BACK, FRONT
from rooms.scene import rotation

from .hardware import conduit, oscilloscope, patch, spare_cords


PITCH = .0254
TOP = .900


def hole(column, row):
    return (column*PITCH, row*PITCH, TOP)


def cryostat(r):
    photoptics_sample._cryostat(r)
    b = r.bodies["cryostat"]
    b.pos = hole(-39, 22)
    # Loop the insulated helium lines over the back edge of the table.
    coupler = r.body("gas_couplings", (-1.096,1.328,.18))
    coupler.box((0,0,.057),(.22,.118,.115),"steel",.004)
    for side in (0,1):
        color = "blue" if side else "red"
        x = -.070 + .123*side
        q = b.point((x,.41,.708))
        a = coupler.point((x,0,.118))
        for host, offset in ((b,(x,.41,.708)),(coupler,(x,0,.115))):
            ox,oy,oz = offset
            host.cyl((ox,oy,oz+.011),.020,.022,"brass",.0013,n=6)
            flutes(host,(ox,oy,oz+.024),.018,.021,"silver",teeth=36)
            host.cyl((ox,oy,oz+.037),.016,.012,color,.001)
        u = q[0]
        points = [q+(0,0,.04),(u,.980,1.672),(u,1.060,1.698),
                  (u,1.218,1.694),(u,1.308,1.641),(u-.03,1.360,1.47),
                  (a[0],1.329,.578),a+(0,0,.04)]
        conduit(b,np.subtract(points,b.pos),.013,"post_chrome",rib_pitch=.0068)
        coupler.cyl((x,0,-.093),.018,.188,"copper",.002)
    # A periscope lifts the input to the height of the sample window.
    z = photoptics_table.WINDOW
    x,y,_ = hole(-27,22)
    shaft = photoptics_sample._tower(r,"periscope",x,y+.0508,.410)
    shaft.pos = (x,y+.0508,TOP)
    for h,angle in ((.140,pi/4),(z,-3*pi/4)):
        shaft.rod((0,0,h),(0,-.043,h),.00635,"post_chrome")
        photoptics_sources.fixed_optic(shaft,(0,-.0508,h),(0,angle,0))


def sources(r):
    # The compact OPO and VIS modules sit side by side at the laser end.
    photoptics_sources.chameleon(r)
    del r.bodies["chameleon"], r.bodies["pump_console"]
    y = PITCH*39 - .0835
    for name,x in (("vis",.789),("compact_opo",1.078)):
        b = r.bodies[name]
        b.pos = x,y,TOP
    # Stopped second source with its own controller and lead.
    photoptics_sources.jds(r)
    laser = r.bodies["laser"]
    laser.pos = hole(-22,34)
    unit = r.bodies["jds_controller"]
    unit.pos = (-.488,1.091,TOP+.00002)
    patch(r, "laser_head", (laser,(0,.062,.0508),BACK,"DE9"),
          (unit,(-.083,0,.036),(0,-pi/2,0),"DE9"),
          [(-.689,.883,.934),(-.693,.972,.911),(-.681,1.042,.918)], radius=.0038)
    gate = r.body("source_stop",hole(-17,34))
    gate.box((0,0,.006),(.036,.051,.012),"oxide",.0013)
    gate.box((0,0,.047),(.021,.050,.073),"black_al",.003)
    gear.head(gate,(0,0,.084),.0053)
    gate.cyl((-.0105,0,.0508),.013,.002,"black",.00061,(0,-pi/2,0),False)


def component(r,index,kind,column,row,yaw,foot):
    # The original optics model has an elevated sub-table at +0.42 m.
    # Translate by an integer number of pitches to use only its flat deck.
    delta = 50*PITCH
    x,y,_ = hole(column,row)
    if kind=="mirror":
        offset = rotation(radians(yaw)) @ (0,.010,0)
        x += offset[0]
        y += offset[1]
    stand = photoptics_layout._optic(r,index,kind,x-delta,y,yaw,foot)
    stand.pos = (x,y,TOP + (.00002 if stand.mass else 0.))
    return stand


def optical_train(r):
    # Turning pair at (19,39) and (19,22). A second branch leaves the
    # polarizing cube at (-8,22) and terminates at the Si detector.
    components = (
        ("mirror",19,39,45,95), ("iris",19,35,0,175),
        ("lens",19,32,0,-180), ("mirror",19,22,-135,3),
        ("lens",14,22,90,-90), ("iris",10,22,90,-90),
        ("tube",5,22,-90,75), ("plate",0,22,-90,-100),
        ("lens",-14,22,-90,90), ("iris",-20,22,90,-97),
        ("lens",-23,22,90,121), ("tube",-8,32,0,90),
        ("mirror",-16,26,10,-82), ("mirror",-20,28,142,-169),
        ("mirror",4,36,-47,167), ("lens",10,33,58,118),
        ("iris",8,29,-118,45), ("tube",14,39,-85,0),
        ("LED",-14,37,-58,90), ("splitter",9,39,40,-96),
        ("mirror",24,25,44,173), ("iris",3,28,-18,None),
        ("mirror",30,20,161,None), ("empty",-26,16,-18,None),
        ("empty",-20,17,71,None), ("lens",15,17,38,None),
        ("iris",32,23,-9,None), ("empty",12,16,20,None),
    )
    for i,config in enumerate(components):
        component(r,i,*config)
    photoptics_table.cube(r,hole(-8,22),.140)
    for name,where in (("vis_wheel",hole(19,28)),("nd_wheel",hole(-8,27))):
        photoptics_sources.wheel(r,name,where)
        r.bodies[name+"_stand"].rot = (0.,0.,0.)
    photoptics_layout._delay_line(r)
    r.bodies["delay_line"].pos = (.267,1.126,TOP)
    photoptics_table.power_head(r)
    meter, head = r.bodies["power_meter"], r.bodies["power_head"]
    meter.pos = (.012,.814,TOP+.00004)
    head.pos = hole(-8,38)
    for p in meter.parts:
        if p.kind=="readout":
            label, align, font = p.data
            values = {"Si nm":"532 nm", "Si power":"0.00 μW", "Si range":"20 μW"}
            p.data = (values[label],align,font)
    patch(r, "sensor", (head,(.028,0,.140),(0,pi/2,0),"DC"),
          (meter,(0,.088,.019),BACK,"DE9"),
          [(-.083,1.041,.968),(-.045,1.053,.905),(-.032,1.012,.904)])
    panel = photoptics_lab._baffle(r,"light_trap",(-.150,1.154,TOP+.00002),.383,.281,-.035)
    gear.tape(panel,.149,-.0025,.290,"red",-.102,width=.017,top=.005,drop=.058)


def rack(r):
    table = 1.850
    shelf = gear._shelf(r,"instrument_shelf",-1.115,1.115,.659,.505,table,3.003,"steel")
    for x in (-.522,.522):
        shelf.box((x,.721,table-.059),(.984,.047,.059),"ivory",.003)
        shelf.box((x,.721,table-.093),(.941,.041,.012),"tasklight",.0028,collide=False)
    for x,color,rot in ((-.410,"tape",.132),(.452,"black",-.251),(.647,"red",.027)):
        gear.tape(shelf,x,.659,table,color,rot,width=.032)
    props.reminder(shelf,(-.640,.655,table-.018),["DARK","FIRST!"],.061,.008)
    # Independent cases retain their feet, vent slots, rotary dials, and ports.
    for i in (0,1):
        photoptics_lab._lockin(r,i)
        r.bodies["lockin_"+str(i)].pos = (-.822,.849,table+.093*i+.0001)
    piezo = gear.unit(r,"alignment","piezo",(-.274,.842,table+.0001))
    controller = gear.unit(r,"drive_laser","laser",(-.276,.843,table+.1512),-.012)
    for part in controller.parts:
        if part.kind=="readout":
            text,align,font = part.data
            values = {"DPSS nm":"532.0 nm", "DPSS power":"0.00 mW", "DPSS mode":"STANDBY"}
            part.data = (values[text],align,font)
    clock = gear.unit(r,"rf","counter",(.251,.842,table+.0001))
    scope = oscilloscope(r,(.259,.823,table+.0942),-.051)
    gear.unit(r,"aux_supply","supply",(.640,.850,table+.0001),.015)
    box = props.shipping_box(r,"filters",(.920,.875,table+.00004),(.201,.248,.126),"FILTERS",-.061)
    props.shipping_box(r,"polarizers",box.point((-.014,.011,.12605)),
                       (.149,.135,.073),"POL",.129)
    # Cross-patches hang in front of the shelf. They are separate bodies
    # between independently movable instruments.
    lower = r.bodies["lockin_0"]
    upper = r.bodies["lockin_1"]
    patch(r,"reference",
          (lower,(.159,-.1824,.021),FRONT,"BNC"),
          (controller,(.176,-.187,.034),FRONT,"BNC"),
          [(-.647,.561,1.784),(-.565,.533,1.649),(-.447,.531,1.577),
           (-.283,.536,1.595),(-.147,.553,1.765),(-.101,.572,1.946)])
    patch(r,"trigger",(upper,(.159,-.1824,.021),FRONT,"BNC"),
          (scope,(.1365,-.120,.0361),FRONT,"BNC"),
          [(-.631,.534,1.874),(-.448,.479,1.717),(-.216,.459,1.628),
           (.012,.472,1.646),(.258,.482,1.792),(.376,.567,1.957)],
          radius=.0024)
    patch(r,"monitor",(piezo,(.193,-.187,.067),FRONT,"BNC"),
          (scope,(.0585,-.120,.0361),FRONT,"BNC"),
          [(-.054,.572,1.783),(.071,.573,1.653),(.216,.565,1.677),(.291,.575,1.845)],
          mat="fb_cable_ivory")
    vis = r.bodies["vis"]
    vis.cyl((.130,-.165,.191),.0064,.012,"silver",.00054,n=12)
    vis.text("SYNC",(.130,-.182,.18507),.0042,"label",font="bold")
    patch(r,"sync_out",(vis,(.130,-.165,.197),0.,"BNC"),
          (clock,(.1768,-.1728,.0213),FRONT,"BNC"),
          [(.886,.645,1.193),(.798,.549,1.170),(.678,.540,1.224),
           (.602,.525,1.318),(.501,.527,1.514),(.432,.553,1.757)],
          radius=.00305)
    cryo = r.bodies["cryostat"]
    cryo.cyl((.018,-.017,.374),.0065,.014,"silver",.0005,n=6)
    patch(r,"sample_read",(cryo,(.018,-.017,.380),0.,"BNC"),
          (upper,(-.199,-.1824,.021),FRONT,"BNC"),
          [(-1.063,.480,1.385),(-1.135,.496,1.452),
           (-1.144,.514,1.566),(-1.078,.541,1.830)])
    spare_cords(r,shelf,table,[(.649,.908,.104,6,"rubber"),(.916,.806,.081,4,"ivory"),
                                (-.364,.980,.130,3,"rubber")])


def work_surface(r):
    fascia = r.body("table_fascia",(0,0,TOP))
    fascia.box((-.921,-.00064,-.094),(.280,.0013,.076),"stock",.0006,collide=False)
    fascia.text("Newport",(-.921,-.00137,-.090),.047,"fb_navy",FRONT,font="bold")
    fascia.text("OPTICAL   TABLE   SYSTEMS",(-.923,-.00137,-.117),.0083,"navy",FRONT)
    inventory(fascia,(.834,-.00018,-.048),"OT  84771",.101,rot=FRONT)
    for x in (-1.085,1.075):
        for z in (-.079,-.222):
            gear.head(fascia,(x,-.00028,z),.0041,FRONT)
    for i,(x,y) in enumerate(((-.12,.411),(.284,.381),(.741,.658))):
        fabrication_stock.torn_tape(fascia,(x,y,.00003),.25*i,.061,.014,
                                     ("black","worn_tape","security")[i],300+i)
    # Fine outlines left in marker around old bases, visible in IMG_2166.
    # The broken lines stay between the tap rows and behind the carriers.
    ink = r.material("old_ink","49444b",.10,.51)
    outlines = [
        [(-.372,.421),(-.372,.458),(-.369,.471),(-.316,.471)],
        [(-.309,.470),(-.294,.471),(-.292,.431)],
        [(-.336,.523),(-.309,.521),(-.291,.520),(-.287,.538)],
        [(.268,.483),(.266,.489),(.263,.495),(.204,.495)],
        [(.522,.477),(.521,.432),(.529,.421),(.582,.418)],
        [(.645,.477),(.647,.436),(.644,.422),(.596,.418)],
        [(.522,.488),(.530,.495),(.567,.494)],
        [(.877,.512),(.877,.548),(.902,.551)],
    ]
    for line in outlines:
        props.path_strip(fascia,[(x,y,.00006) for x,y in line],.00092,ink)
    # Low loose hardware between the rack and the carriers.
    props.hex_key(r,"key_long",(-.195,.300,TOP+.00002),.619,.109)
    props.hex_key(r,"key_short",(-.140,.296,TOP+.00003),.822,.066)
    props.die_case(r,"backup_die",(.191,.352,TOP+.00002),-.23,True)
    props.marker(r,"layout_pen",(-1.164,.211,TOP+.00002),1.41,"red")
    props.hardware_box(r,"wrench_set",(1.065,.505,TOP+.00002),.193,.174)
    props.tape_roll(r,"kapton",(.991,.416,TOP+.00002),True)
    props.driver(r,"bench_driver",(.990,.601,TOP+.00002),-.164,color="red")
    _glasses(r,(1.128,.387,TOP+.0001),-.362)
    for i,(x,y,a) in enumerate(((-.122,.429,.141),(.176,.452,-.372),(.845,.434,-.632))):
        b = r.body("lens_cell_"+str(i),(x,y,TOP+.00003),a,mass=.019)
        b.cyl((0,0,.0055),.01524,.011,None)
        props.ring(b,(0,0,.0055),.01524,.0127,.011,"black_al")
        b.cyl((0,0,.0051),.01268,.003,"optic",.00041,collide=False,n=48)
        props.ring(b,(0,0,.0084),.0127,.0119,.0016,"silver")
    for i, (pos,size,mark,yaw) in enumerate((
          ((-.265,.418,.0001),(.431,.392,.253),"OPTICS",-.136),
          ((-.221,.448,.25319),(.300,.330,.159),"SM1",-.071),
          ((.316,.369,.0001),(.358,.412,.282),"FIBER",.153))):
        props.shipping_box(r,"carton_"+str(i),pos,size,mark,yaw)


def build(r):
    cryostat(r)
    sources(r)
    optical_train(r)
    rack(r)
    work_surface(r)


def shots():
    return {
        "optical_table": shot("Sample chamber and folded optics", (1.921,-1.426,1.762),(-.137,.531,1.238),37),
        "cryostat": shot("Cryostat viewport and periscope",(.225,-.423,1.586),(-.79,.58,1.234),51),
        "optics": shot("Filter wheels and mirror mounts",(.838,-.203,1.674),(.060,.718,1.024),39),
        "electronics": shot("Lock-in amplifiers and timing electronics",(-1.46,-1.16,2.12),(-.311,.73,1.872),37),
    }
