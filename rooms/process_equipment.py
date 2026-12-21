"""Cleanroom plasma systems and vacuum-chuck spin coater.

The original instrument bodies, task joints and fixture coordinates are
also the reference frames for the room fittings. Readouts show measured
mechanism poses and standby process settings.
"""
import sys
from math import atan2, cos, degrees, hypot, pi, sin, tan, tau

import numpy as np

from .decals import decal
from .fabrication_pen import handwrite
from .fabrication_props import label
from .fabrication_stock import torn_tape
from .process_equipment_finish import customize
from .process_equipment_lab import (
    cabinet, desktop, door_services, lid_services, spin_hood, workbench,
)
from .scene import rotation


DESKTOP_POWER = ("pc_power", "display_power", "display_port")
PLASMA_POWER = ("plasma_power",)
SPIN_POWER = ("spin_power",)


def finishes(r):
    r.material("pe_shell","deddd3",.13,.292,"paint")
    r.material("pe_relay","9a9e9d",.25,.32,"powder")
    r.material("pe_cabinet","5278b4",.17,.34,"paint")
    r.material("pe_epoxy","aaa493",.04,.38,"plastic")
    r.material("pe_bellows","d3d1c9",.95,.225,"steel")
    r.material("pe_conduit","757675",.69,.32,"steel")
    r.material("pe_cloth","cbbfa4",.01,.43,"cloth")
    r.material("pe_warning","ce6f26",rough=.24)
    r.material("pe_stainless","bbbcb7",.92,.325,"brushed")
    r.material("pe_baffle","bcbcbc",.76,.405,"brushed")
    r.material("pe_ptfe","e4dcca",rough=.31,transmission=.36)
    r.material("pe_nylon","1b749e",rough=.29)
    r.material("pe_hammer","7894ab",.44,.304,"powder")
    r.material("pe_etched","c5c5c5",.90,.29,"brushed")
    r.material("pe_turned","cdceca",.94,.206,"steel")
    r.material("pe_oxide","2c2932",.59,.245,"steel")
    r.material("pe_filter","252228",.178,.261)
    r.material("pe_face","171a22",.084,.248)
    r.material("pe_mask","252425",.02,.45,"rubber")
    r.material("pe_hood","cecbc3",.11,.367,"powder")
    r.material("pe_coater","1c43ba",.145,.31,"powder")
    r.material("pe_window","dce3e9",rough=.053,style="glass",transmission=1.)
    r.material("pe_reading","baffd5",rough=.35,style="flat",emission=1.4)
    r.material("pe_digits","ff1534",rough=.24,style="flat",emission=2.55)
    r.material("pe_ink","252e4d",rough=.55,style="flat")
    r.material("pe_logo","193466",rough=.24,style="flat")
    r.material("pe_document","e6e2cf",rough=.54,style="paper")
    r.material("pe_tape","eadab7",rough=.26,transmission=.66)
    r.material("pe_tag","d5c488",rough=.52,style="paper")
    r.material("pe_wafer","504967",.79,.094,"flat")
    r.material("nickel","cfcdc4",.94,.213,"brushed")
    r.material("sample_ink","343365",rough=.51,style="flat")
    r.material("gum","baa276",rough=.278,transmission=.32)
    r.material("fb_teal","225443",rough=.43)
    r.material("fb_plastic","b9c9cb",rough=.25,transmission=.53)
    r.material("fb_ink","322f67",rough=.51,style="flat")
    r.material("fb_foam","202127",rough=.75,style="rubber")
    r.assign.update(brushed="pe_etched",steel="silver",alloy="pe_turned",glass="pe_window")


def calibration(r,b,center,yaw=0,scale=1.):
    rot = rotation(yaw)
    def at(u,v):
        return center + rot @ np.array([u,v,.00020*max(0,u/.047-v/.020-.74)**2])
    decal(r,b,"clean_tag",lambda u,v:at(u*.052*scale,v*.0231*scale),cols=12,rows=5)
    for word,x,y in (("12/26",-.008,.0013),("06/27",-.008,-.0069),("MK",.018,.0014)):
        handwrite(b,word,.0039*scale,"pe_ink",
                  lambda u,v:at(u+x*scale,v+y*scale)+(0,0,.000039))


def print_strip(b,x,z,w,h,text,size,slant=0,mat="pe_document",font="sans"):
    b.box((x,.00899,z),(w,.00032,h),mat,.00007,(0,slant,0),False)
    b.text(text,(x,.00878,z),size,"black",(pi/2,slant,0),font=font)


def march_marks(r):
    r.assign.update(hammertone="pe_hammer",anodized="pe_oxide",trim="pe_face",
                    panel="pe_filter",lit="pe_digits")
    r.hide += ["Bench core","RF service loop","Side service line","Faceplate name",
               "Faceplate type","Name accent"]
    r.hide_geoms.update(("visual_base__bench","visual_base__wire","visual_base__red"))
    r.trim_mesh["base__graphite.obj"] = [((-.56,-.13,-.001),(.56,.65,.035))]
    r.trim_mesh["base__paper.obj"] = [((-.32,.007,.169),(-.027,.012,.204))]
    b = r.body("march_labels",parent="@base")
    def membrane(u,v):
        z = .160*v
        corner = max(0.,abs(z)-.069)
        width = .134 + max(0,.011**2-corner**2)**.5
        return .165+2*width*u,.009457,.148+z
    decal(r,b,"march_membrane",membrane,rows=81,metal=.03,rough=.278)
    for x,letter in ((-.251,"M"),(-.229,"Λ"),(-.21,"R"),(-.190,"C"),(-.169,"H")):
        label(b,letter,(x,.00926,.186),.029,"red" if letter=="Λ" else "paper","sans")
    label(b,"CS–1701",(-.102,.00926,.180),.0124,"paper")
    # Adhesive reminders visible on the two generations of this installation.
    print_strip(b,-.142,.208,.135,.013,
                "Do not leave glass slide inside chamber during cleaning.",.00445,.024)
    print_strip(b,-.138,.142,.045,.017,"Leave switch in\nAUTO position",.00435,-.016,font="bold")
    print_strip(b,-.082,.095,.073,.013,"DO NOT TOUCH C1 & C2",.00442,-.025,"pe_tag")
    b.box((-.152,.00916,.210),(.192,.00034,.021),"pe_tape",.0001,(0,.014,0),False)
    decal(r,b,"cs_data",lambda u,v:(-.221+.138*u,.142+.073*v,.2402-.00006*u),
          metal=.18,rough=.316)
    decal(r,b,"rf_warning",lambda u,v:(-.439+.106*u,.052+.033*v-.0006*u,.23616))
    calibration(r,b,(-.441,.296,.23626),-.023)
    calibration(r,b,(.109,.064,.24017),.048,1.21)
    torn_tape(b,(-.207,.291,.24008),-.071,.082,.013,"pe_tape",17)
    # Fine registration marks and the RF source manufacturer's type.
    label(b,"RFX–600",(-.506,.00826,.209),.0037,"paper")
    label(b,"ADVANCED ENERGY",(-.391,.00826,.209),.0036,"paper")
    b.box((-.418,.00887,.087),(.121,.00031,.014),"pe_document",.0001,(0,-.033,0),False)
    handwrite(b,"DO NOT TOUCH",.0057,"pe_ink",lambda u,v:(-.420+u,.00868,.087+v),tilt=.036)
    r.powered["pe_digits"] = PLASMA_POWER


def safety_mark(r,body,pos,legend,width):
    x,y,z = pos
    body.box(pos,(width,.00079,width*.46),"label",.00034,collide=False)
    decal(r,body,legend,lambda u,v:(x+(width-.00058)*u,y-.00043,z+width*.451*v),
          rough=.339)


def nordson_face(r):
    # The protected chamber liner has a finer finish than the stock cart.
    r.material("pe_liner","c7c7c4",.91,.304,"brushed")
    r.assign.update(cream="pe_shell",chamber="pe_liner")
    r.hide += ["Service loom","Cabinet legend","Cabinet type","Title bar",
               "Screen heading","Mode","Status","Readout field","Chamber icon","Port icon"]
    r.hide_geoms.update(("visual_base__wire","visual_base__purple"))
    r.trim_mesh["base__ink.obj"] = [((-.148,-.095,.615),(.047,-.039,.662))]
    angle = atan2(.148,.100)
    face = r.body("operator_console",(0,-.050,.656),rot=(angle,0,0),parent="@base")
    face.text("Nordson",(-.035,.008,.00045),.031,"pe_logo",font="hand")
    face.text("MARCH",(-.069,-.024,.00046),.020,"black",font="hand")
    # Tapered blue arc around the wordmark.
    vertices,quads = [],[]
    for i,t in enumerate(np.linspace(0,1,32)):
        for v in (0,1):
            x = -.141-.023*t+.148*t*t + v*.016*(1-t)
            y = -.002+.082*t-.037*t*t - v*.015*t*(1-t)
            vertices.append((x,y,.00046))
        if i:
            j = i*2
            quads.append((j-2,j-1,j+1,j))
    face.mesh(vertices,quads,"pe_logo")
    decal(r,face,"nordson_hmi",lambda u,v:(.147+.1297*u,.001+.088*v,.0097),emission=1.68)
    face.text("Cover feedback",(.160,.0244,.00987),.0063,"pe_reading",font="mono",live=True)
    r.powered["decal_nordson_hmi"] = PLASMA_POWER
    b = r.body("service_labels",parent="@base")
    safety_mark(r,b,(.177,-.104,.322),"pe_rf",.0749)
    safety_mark(r,b,(.177,-.104,.289),"pe_manual",.059)
    door = r.body("door_cautions",parent="@door")
    for x,z,word,w in ((-.270,.176,"pe_hot",.069),(-.270,-.173,"pe_rf",.069),
                       (-.454,-.016,"pe_pinch",.067),(-.454,-.047,"pe_manual",.063)):
        safety_mark(r,door,(x,-.01453,z),word,w)
    calibration(r,b,(.236,.089,1.3602),-.025,1.18)
    decal(r,b,"rf_warning",lambda u,v:(.32222,.28+.111*u,.463+.035*v),rough=.42)
    for material,color,strength in [("run","168876",.31),("warning","db6812",.03),
                                    ("stop","83112b",.02)]:
        lens = r.material("pe_"+material,color,rough=.174,style="glass",
                          transmission=.57,emission=strength)
        r.assign[material] = lens


def setcas_face(r):
    r.assign.update(coaterblue="pe_coater",stainless="pe_turned",machined="pe_etched",
                    silicone="pe_mask")
    r.hide += ["Bench top","Service line","Grommet","Inlet plug","Cable strain relief",
               "LCD ","Touch display","Chuck 1 inch","Chuck size.001","Chuck mat"]
    r.hide_geoms.update(("visual_base__benchtop","visual_base__lcd_blue","visual_base__lcd_white"))
    r.trim_mesh["base__rubber.obj"] = [((-.025,.159,.028),(.229,.258,.144))]
    r.trim_mesh["base__pneumatic.obj"] = [((.122,.176,.022),(.216,.25,.094))]
    for material in ("machined","darkmetal","silicone","paper"):
        r.trim_mesh[f"base__{material}.obj"] = [((-.30,-.22,.029),(-.063,-.073,.061))]
    r.hide_geoms.add("base__Spare_chuck")
    angle = atan2(.066,.020)
    panel = r.body("spin_panel",(.022,-.116,.091),(angle,0,0),parent="@base")
    decal(r,panel,"spin_hmi",lambda u,v:(.0768*u,.0468*v,.00252),emission=1.62)
    panel.text("Cover feedback",(-.0068,-.0068,.00261),.00405,
               "pe_reading",font="mono",live=True)
    panel.text("Chuck pressure",(-.0068,-.0175,.00261),.00392,
               "pe_reading",font="mono",live=True)
    panel.text("Chuck speed",(.0244,-.0092,.00261),.00512,
               "pe_reading",font="mono",live=True)
    r.powered["decal_spin_hmi"] = SPIN_POWER
    b = r.body("setcas_labels",parent="@base")
    label(b,"VAC",(.104,-.10014,.0808),.0039,"paper")
    label(b,"SETCAS",(.149,-.10016,.060),.006,"paper","hand")
    calibration(r,b,(.131,.141,.13809),.012,.78)
    from .process_vacuum import switch_and_chip
    switch_and_chip(r)


def build(r):
    # Blender consumes pre-generated, packed decals. Its Python has no PIL.
    if "bpy" not in sys.modules:
        from . import process_equipment_art  # registers the designs
    from .process_equipment_tools import lid_stock, door_stock, coating_stock
    finishes(r)
    r.floor = {"lid":-.860,"door":0.,"spin":-.870}[r.name]
    top = r.floor+.900
    # Leave room in front of the cabinet for the full 110-degree door
    # swing, including the plate on the right-hand Panda post.
    door_stand = (-.105,-.524,1.01) if r.profile == "panda" else (-.105,-.333,1.05)
    r.robot_station = {"lid":(0,-.165,top),"door":door_stand,
                       "spin":(0,-.357,top)}[r.name]
    if r.name=="lid":
        workbench(r,-1.28,1.316,-.165,.725,top)
        cabinet(r,"left_drawers",-.686,-.118,.558,"pe_cabinet",
                ["ELECTRODES","GASKETS","WAFER BOXES","CLEAN TOOLS"])
        cabinet(r,"right_drawers",.467,-.118,.566,"pe_cabinet",
                ["CARRIERS","SPARE PARTS","TWEEZERS","LOG BOOKS"])
        march_marks(r)
        lid_services(r)
        lid_stock(r,top)
        r.camera("room",(-.73,-3.96,1.05),(-.076,.157,.27),27,fstop=11)
        r.camera("overview",(-.607,-2.662,.967),(-.063,.213,.009),36,fstop=9)
        r.camera("detail",(.495,-.985,.697),(-.086,.192,.231),41,fstop=9)
        r.camera("opening",(-.649,-.949,.959),(-.01,.307,.450),55,fstop=8)
        r.camera("platen",(.329,-.416,1.034),(.005,.305,.420),64,fstop=8)
        r.camera("controls",(-.257,-1.079,.398),(-.090,.140,.238),46,fstop=8)
    elif r.name=="door":
        workbench(r,.409,1.316,.059,.913,top)
        cabinet(r,"stores",.85,.118,.600,"pe_shell",
                ["VACUUM PARTS","CLEAN TOOLS","GASKETS","SAMPLES"])
        nordson_face(r)
        door_services(r)
        door_stock(r)
        r.camera("room",(.367,-3.870,1.475),(.022,.040,1.058),25,fstop=11)
        r.camera("overview",(-.652,-2.893,1.472),(.004,.17,.866),35,fstop=9)
        r.camera("detail",(.263,-1.492,1.382),(.005,.021,1.047),37,fstop=8)
        r.camera("opening",(-.753,-1.624,1.437),(.046,-.084,1.047),39,fstop=7.1)
        r.camera("latch",(-.552,-.648,1.338),(-.160,-.043,1.031),68,fstop=8)
        r.camera("controls",(.159,-.862,1.304),(.011,-.034,.688),53,fstop=9)
        r.camera("inside",(-.328,-.953,1.187),(.012,.116,1.02),53,fstop=8)
    else:
        workbench(r,-1.050,1.316,-.357,.725,top)
        cabinet(r,"solvent_drawers",-.677,-.309,.567,"pe_shell",
                ["LINERS","CHUCKS","CARTRIDGES","TWEEZERS"])
        cabinet(r,"clean_drawers",.258,-.309,.553,"pe_shell",
                ["CLEAN WIPES","WAFER BOXES","TIPS","HAND TOOLS"])
        setcas_face(r)
        spin_hood(r)
        coating_stock(r,top)
        r.camera("room",(-.386,-3.870,1.083),(-.147,.012,.244),24,fstop=11)
        r.camera("overview",(.315,-1.883,.664),(.063,.021,.179),30,fstop=9)
        r.camera("detail",(.451,-.737,.425),(.037,-.014,.126),45,fstop=8)
        r.camera("opening",(.024,-.872,.567),(-.055,.019,.169),46,fstop=8)
        r.camera("chucks",(-.265,-.611,.659),(-.069,-.067,.113),42,fstop=8)
        r.camera("spindle",(.293,-.144,.320),(.070,.030,.176),73,fstop=32)
        r.camera("controls",(.273,-.513,.216),(.082,-.074,.103),59,fstop=11)
    desktop(r,top)
    screen = {"lid":"march_pc","door":"nordson_pc","spin":"spin_pc"}[r.name]
    r.powered["decal_"+screen] = DESKTOP_POWER
    r.camera("workstation",(1.13,-.853,top+.594),(.887,.333,top+.221),49,fstop=7.1)
    if r.profile and r.profile.startswith("yam7"):
        # Look past the central camera mast toward the working surface.
        eye, target, lens = {
            "lid": ((-.905,-1.188,1.538),(-.055,-.113,.379),37),
            "door": ((1.082,-1.983,1.823),(-.060,-.254,1.142),28.6),
            "spin": ((-.806,-1.291,1.477),(-.010,-.266,.271),37),
        }[r.name]
        r.camera("robot",eye,target,lens,fstop=9)
        if r.name == "spin":
            r.camera("vacuum_press",(-.1624,-.3836,.1822),(.092,-.101,.122),43,fstop=22)


def cover_rim(lid,base):
    """Support the coater lid with planar contacts along the bowl wall."""
    import xml.etree.ElementTree as ET
    from .dynamics import numbers

    # The corners of the twelve native lip boxes protrude past the
    # 98 mm bowl bore. Split the facets to preserve the nominal lip
    # radius and remove the resulting preload on a centered cover.
    lips = [g for g in lid.findall("geom") if g.get("name","").startswith("lid__Lid_lip")]
    half_step = pi/len(lips)
    for i,lip in enumerate(lips):
        x,y,z = np.fromstring(lip.get("pos"),sep=" ")
        width,_,height = np.fromstring(lip.get("size"),sep=" ")
        radius = hypot(x,y)
        lip.set("size",numbers((width,radius*tan(half_step*.5),height)))
        a = atan2(y,x)+half_step
        extra = ET.SubElement(lid,"geom",attrib=dict(lip.attrib))
        extra.attrib.update(name="lid__Lid_lip_"+str(len(lips)+i+1),
                            pos=numbers((radius*cos(a),radius*sin(a),z)),euler=numbers((0,0,a)))

    # GJK can report a 54 mm penetration as the 2 mm disc leaves the
    # bowl, or 8 mm between the lip and the rest pad. Transfer the
    # outer 0.25 mm of the bearing surfaces to planar contacts.
    def rim(body,geom,inner,outer,z):
        count = 20
        edge = outer*cos(pi/count)
        radius = (edge+inner)/2
        x,y,_ = np.fromstring(geom.get("pos"),sep=" ")
        for i in range(count):
            angle = tau*i/count
            patch = ET.SubElement(body,"geom",attrib=dict(geom.attrib))
            patch.attrib.pop("zaxis")
            patch.attrib.update(name=f"{geom.get('name')}_rim_{i}",type="box",
                                pos=numbers((x+radius*cos(angle),y+radius*sin(angle),z)),
                                size=numbers((edge-radius,outer*sin(pi/count),.0008)),
                                euler=numbers((0,0,angle)))
    disc = lid.find("geom[@name='lid__Lid_disc']")
    rim(lid,disc,.092,.104,.0008)
    disc.attrib.update(pos="0 0 .001125",size=".104 .000875")
    pad = base.find("geom[@name='base__Lid_pad']")
    rim(base,pad,.072,.112,.0312)
    pad.attrib.update(pos="-.190 .105 .030875",size=".112 .000875")


def complete_model(room, root, visual):
    from .dynamics import numbers
    import xml.etree.ElementTree as ET
    if visual and room.name=="spin":
        world = root.find("worldbody")
        root.find("visual/headlight").set("ambient",".490 .361 .202")
        for light in world.findall("light"):
            rgb = np.fromstring(light.get("diffuse"),sep=" ")
            light.set("diffuse",numbers(rgb*(1.,.865,.564)))
        for x,y in ((-.512,-.144),(.371,.421)):
            ET.SubElement(world,"light", pos=numbers((x,y,1.33)),
                          dir=numbers((-x,-y,-1.)), diffuse=".295 .261 .198",
                          specular=".72 .60 .42", cutoff="67",exponent="3",
                          castshadow="false")

    if room.name=="door":
        # The instrument uses a small zero-height floor for its standalone
        # viewer. The room supplies a single uninterrupted contact surface.
        g = root.find(".//geom[@name='base__Floor']")
        g.attrib.update(contype="0",conaffinity="0")
        return
    surface = room.bodies["process_bench"].parts[0]
    bench = "base__Bench_top" if room.name=="spin" else "base__Bench"
    g = root.find(".//geom[@name='"+bench+"']")
    g.attrib.update(pos=numbers(surface.pos),size=numbers(np.array(surface.size)*.5))
    if room.name=="spin":
        root.find(".//body[@name='room/hood_sash']").set("gravcomp","1")
        mat = room.bodies["chuck_liner"]
        support = root.find(".//geom[@name='base__Chuck_mat']")
        support.attrib.update(pos=numbers(mat.pos),size=numbers(np.array(mat.parts[0].size)*.5))
        lid = root.find(".//body[@name='lid']")
        if lid is None:
            # The process workflow has a different cover and its own switch.
            return
        from .process_vacuum import adhesion
        adhesion(root)
        # A cylinder against a nearly coplanar hub wall can report a
        # spurious deep penetration. Use planar patches on the seat
        # and an annular set on the moving seal, keeping their heights.
        base = root.find(".//body[@name='base']")
        seat = base.find("geom[@name='base__Chuck_seat']")
        shoulder = ET.SubElement(base,"geom",attrib=dict(seat.attrib))
        shoulder.attrib.update(name="base__Chuck_seat_edge",size=".015 .00295",
                               pos=".07 .03 .14295")
        seat.attrib.update(type="box",size=".0106 .0106 .003")
        seal = root.find(".//body[@name='seal_ring']")
        ring = seal.find("geom[@name='seal_ring__Ring']")
        seal.remove(ring)
        ring.attrib.pop("zaxis",None)
        for i in range(12):
            a = tau*i/12
            segment = ET.SubElement(seal,"geom",attrib=dict(ring.attrib))
            if i:
                segment.set("name",f"seal_ring__Ring_{i+1}")
            segment.attrib.update(type="box",
                                  size=".001625 .002468 .0015",
                                  pos=numbers((.00921*cos(a),.00921*sin(a),.0035)),
                                  euler=numbers((0,0,a)))
        cover_rim(lid,base)
        # Match the two-inch bore, cheeks and keyway end exactly, including
        # their local angles, friction and stiff contact response.
        chuck = root.find(".//body[@name='chuck']")
        for size in (1,4):
            name = f"room/spare_{size}_in"
            spare = root.find(f".//body[@name='{name}']")
            for geom in chuck.findall("geom"):
                if geom.get("name","").startswith(("chuck__Hub_wall","chuck__Keyway")):
                    shell = ET.SubElement(spare,"geom",attrib=dict(geom.attrib))
                    shell.set("name", name+"/"+geom.get("name"))
        return
    # Keep the outside dimensions of the clamshell while allowing movable
    # wafers to sit on the recessed electrode six millimetres below the rim.
    body = root.find(".//body[@name='base']")
    lower = body.find("geom[@name='base__Chamber_base']")
    lower.attrib.update(pos="0 .330 .2975",size=".157 .0075")
    def surface_geom(name, kind, pos, size, angle=0):
        ET.SubElement(body,"geom",name="base__"+name,type=kind,pos=numbers(pos),
                      size=numbers(size),euler=numbers((0,0,angle)),
                      attrib={"class":"contact"})
    surface_geom("Platen","cylinder",(0,.33,.322),(.091,.017))
    surface_geom("Insulator","cylinder",(0,.33,.32125),(.099,.01625))
    for j in range(32):
        a = j*tau/32
        surface_geom("Chamber_rim_"+str(j),"box",
                     (.144*cos(a),.33+.144*sin(a),.325),(.015,.0158,.02),a)


def connected(plugs, cables):
    return all(all(plugs.get(name,{}).values()) for name in cables)


def feedback(name, joints, plugs, vacuum=None):
    if name=="spin":
        x,y,z,_,qx,qy,_ = joints["lid_free"]
        over = hypot(x-.070,y-.030)<.003
        aligned = qx*qx+qy*qy < .0003
        seated = over and aligned and abs(z-.190)<.001
        cover = "CLOSED" if seated else "OPEN"
        x,y = joints["chuck_free"][:2]
        vacuum = vacuum or {}
        pressure = f"{vacuum.get('kPa',0.):.1f} kPa"
        speed = f"{abs(vacuum.get('rpm',0.)):.0f}"
        rows = (cover, f"{hypot(x-.070,y-.030)*1000:.2f} mm",
                f"{degrees(joints['spindle_angle'])%360:.1f}°",pressure,speed+" rpm")
        power = SPIN_POWER
    else:
        rad = joints["lid_angle" if name=="lid" else "door_angle"]
        cover = "OPEN" if rad > .025 else "CLOSED"
        if name=="lid":
            height = 345+340*sin(rad)+89*cos(rad)
            aux = f"{height:.1f} mm"
        else:
            aux = f"{degrees(joints['latch_angle']):.1f}°"
        rows = (cover, f"{max(0.,degrees(rad)):.1f}°",aux)
        power = PLASMA_POWER
    on = connected(plugs,power)
    if not on:
        rows = ("OFFLINE",) + ("—",)*(len(rows)-1)
    if not connected(plugs,DESKTOP_POWER):
        rows = ("",)*len(rows)
    fields = {"Feedback "+str(i):value for i,value in enumerate(rows)}
    if name=="spin":
        fields["Bake plate"] = "24" if connected(plugs,("heater_power",)) else ""
        fields["Chuck pressure"] = pressure if on else ""
        fields["Chuck speed"] = speed if on else ""
    if name!="lid":
        fields["Cover feedback"] = cover if on else ""
    return fields


def readouts(env):
    vacuum = env.sim.vacuum.state() if env.name=="spin" and env.sim.vacuum else None
    return feedback(env.name,env.joints(),env.plugs(),vacuum)


def attach(env):
    if env.name == "spin" and "vac_key" in env.room.bodies:
        from .process_vacuum import ChuckVacuum
        env.sim.vacuum = ChuckVacuum(env)


def sync(room,state):
    import bpy
    plugs = state.get("plugs",{})
    vacuum = state.get("vacuum") or {}
    for field,text in feedback(room.name,state["joints"],plugs,vacuum).items():
        line = bpy.data.objects["Inscription · "+field].data
        if line.body != text:
            line.body = text
    for name,cables in room.powered.items():
        surface = bpy.data.materials["Room · "+name].node_tree.nodes["Principled BSDF"]
        strength = room.materials[name].emission if connected(plugs,cables) else 0.
        surface.inputs["Emission Strength"].default_value = strength
    if "vac_key" in room.bodies:
        pilot = bpy.data.materials["Room · pe_vac_key"].node_tree.nodes["Principled BSDF"]
        pilot.inputs["Emission Color"].default_value = (.035,.80,1.,1.)
        pilot.inputs["Emission Strength"].default_value = 2.4 if vacuum.get("pump") else 0.


def touring_view(name, seconds):
    """Frame the working mechanism as the native fixture traverses it."""
    def move(start, stop, eye, end_eye, target, end_target, lens, end_lens, fstop):
        u = min(1., max(0., (seconds-start)/(stop-start)))
        t = u*u*(3.-2.*u)
        return dict(eye=[x+t*(y-x) for x,y in zip(eye,end_eye)],
                    target=[x+t*(y-x) for x,y in zip(target,end_target)],
                    lens=lens+t*(end_lens-lens),fstop=fstop)
    if name == "lid":
        # The handle rises faster than the camera as the hinge approaches vertical.
        rise = .070*sin(pi*min(1.,seconds/4.32))
        return move(.18,4.31,(-.564,-.912,.604),(.257,-.732,1.143),
                    (-.042,.238,.287+rise),(.006,.326,.498+rise),46,50,9)
    if name == "door":
        if seconds < 1.04:
            return move(0.,1.38,(-.470,-.669,1.291),(-.516,-.637,1.331),
                        (-.161,-.046,1.029),(-.190,-.046,1.037),64,61,9)
        return move(1.08,5.59,(.124,-1.417,1.331),(-.763,-1.489,1.414),
                    (.005,.014,1.009),(.071,-.089,1.020),38,40,9)
    if seconds < 7.18:
        return move(1.1,5.96,(-.285,-.618,.677),(-.217,-.581,.541),
                    (-.071,-.058,.110),(-.027,-.017,.156),44.5,47.1,10)
    return move(9.3,12.89,(.160,-.227,.345),(.156,-.169,.404),
                (.070,.030,.189),(.070,.030,.166),60,56,21)


def tour(name, path):
    """Record the scored fixture at 25 Hz and return the native task result."""
    from .recording import trajectory
    from .runtime import RoomEnv
    task = "spin.chuck_mount" if name == "spin" else name+".open"
    seed = 37 if name == "spin" else 0
    with RoomEnv(name,task=task,seed=seed) as env, trajectory(path) as save:
        def record():
            pose = env.snapshot()
            pose["view"] = touring_view(name, round(pose["time"],5))
            save(pose)
            return pose
        record()
        while True:
            _,_,done,truncated,result = env.task.step(env.task.baseline_action(),observe=False)
            if env.data.warning.number.any():
                raise RuntimeError(f"MuJoCo warning in {task} after {env.data.time:.3f} s")
            if done or truncated:
                break
            if env.task.steps % 2 == 0:
                record()
        if not env.task.success:
            raise RuntimeError(f"{task} failed after {env.data.time:.3f} s: {result}")
        last = record()
        # Finish the camera move over the measured final chamber state.
        if name != "spin":
            for frame in range(1,26):
                last["view"] = touring_view(name,last["time"]+frame/25.)
                save(last)
        return dict(task=task,controller="fixture",seed=seed,success=True,
                    time_s=last["time"],measurements=result)



