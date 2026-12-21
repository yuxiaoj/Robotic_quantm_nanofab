"""Bench fittings on the 180 mm polypropylene sink and 30 mm dispensing deck."""
from math import cos, pi, sin, tau

import numpy as np

from .decals import decal
from .fabrication_pen import handwrite
from .fabrication_props import bolt, ring
from .handling_lab import cabinet, hollow_wall, jar, plug, sample_dish
from .microscopy_details import plugged_lead
from .optical_trim import flutes, led_digits, rounded, scale, sticker
from .props import FRONT, screw


def pipe(b, stations, radius, mat):
    """Continuous bent pipe in the YZ plane. Short rods follow its centreline."""
    p = np.asarray(stations)
    t = np.gradient(p,np.linalg.norm(np.diff(p,axis=0,prepend=p[:1]),axis=1).cumsum(),axis=0)
    t /= np.linalg.norm(t,axis=1,keepdims=True)
    n = 48
    a = np.arange(n)*tau/n
    vertices = p[:,None,:] + radius*(np.outer(np.cos(a),(1,0,0)) +
                np.sin(a)[None,:,None]*np.cross(t,(1,0,0))[:,None,:])
    faces = []
    for k in range(0,len(stations)-1):
        for j in range(n):
            i,u = n*k+j,n*k+(j+1)%n
            faces.append((i,u,u+n,i+n))
    b.mesh(vertices.reshape(-1,3),faces,mat,smooth=True)
    chain = [p[0],*p[1:-1:3],p[-1]]
    for q,v in zip(chain,chain[1:]):
        b.rod(q,v,radius,None)


def di_tap(r):
    """Lever and swivelling spout with a true annular outlet over the sink."""
    fixed = r.body("di_tap",(.32,.298,.18))
    fixed.cyl((0,0,.003),.024,.006,"white",.001)
    fixed.cyl((0,0,.010),.020,.010,"polymer",.00076,n=8)
    fixed.cyl((0,0,.06295),.012,.0959,"polymer",.001)
    fixed.cyl((0,0,.058),.017,.038,"white",.0016)
    for z in (.031,.085):
        fixed.cyl((0,0,z),.018,.014,"laminated_pp",.001, n=8)
        ring(fixed,(0,0,z+.0077),.0132,.011,.002,"silver")
    fixed.rod((.010,0,.058),(.0229,0,.058),.0065,"steel")
    lever = r.body("di_lever",(.030,0,.058),parent=fixed.name,mass=.031,
                   joint=dict(type="hinge",axis=(-1,0,0),range=(0,pi/2),
                              damping=.016,frictionloss=.051))
    lever.cyl((0,0,0),.014,.014,"blue",.0018,rot=(0,pi/2,0))
    lever.box((0,-.034,0),(.014,.067,.010),"blue",.0034)
    lever.cyl((.007,0,0),.011,.0012,"white",.00045,rot=(0,pi/2,0),collide=False)
    lever.text("DI",(.00764,0,0),.009,"blue",(pi/2,0,pi/2),font="bold")
    spout = r.body("di_spout",(0,0,.111),parent=fixed.name,mass=.128,
                   joint=dict(type="hinge",axis=(0,0,1),range=(-.948,.948),
                              damping=.031,frictionloss=.11))
    ring(fixed,(0,0,.114),.013,.009,.007,"navy_pp")
    stations = [(0,0,0)]
    stations += [(0,.071*(cos(a)-1),.099+.071*sin(a)) for a in np.linspace(0,pi,40)]
    stations.append((0,-.142,.079))
    pipe(spout,stations,.0083,"white")
    spout.cyl((0,-.142,.0856),.0102,.018,"white",.0008)
    flutes(spout,(0,-.142,.086),.0107,.016,"polymer",teeth=40)
    ring(spout,(0,-.142,.0744),.0096,.0063,.0057,"silver")
    spout.cyl((0,-.142,.0764),.0061,.00042,"black",collide=False)
    for y in np.arange(-.004,.005,.001):
        dx = (.0058**2-y*y)**.5
        spout.rod((-dx,y-.142,.0761),(dx,y-.142,.0761),.000098,"silver",False,n=8)


def nitrogen(r):
    """A removable blow-off nozzle with shoulders held in an open fork."""
    x,y,z = -.402,.277,.440
    rack = r.body("nozzle_holder",(x,y,z))
    rack.box((0,.047,0),(.066,.012,.054),"silver",.0022)
    for s in (-1,1):
        bolt(rack,(s*.025,.04,.016),.003,front=True)
        rack.box((s*.021,.012,-.004),(.016,.063,.008),"anodized",.0017)
        rack.box((s*.022,-.019,.001),(.015,.006,.015),"black",.0016)
        rack.box((s*.026,.006,.0035),(.004,.046,.007),"rubber",.001)
    gun = r.body("nitrogen_gun",(x,y,z+.00013),mass=.187)
    gun.cyl((0,0,-.047),.0119,.094,None)
    gun.lathe((0,0,0),[(0,-.094),(.010,-.094),(.0119,-.091),(.0118,-.088),
              (.0105,-.082),(.0117,-.068),(.0114,-.043),(.0103,-.025),
              (.0113,-.014),(.0119,-.005),(.0114,0),(0,0)],"mould_blue",n=72)
    gun.box((0,0,.005),(.041,.025,.010),"navy_pp",.0019)
    gun.cyl((0,0,.022),.0091,.025,"silver",.0013)
    gun.cyl((0,0,.030),.0109,.013,"steel",.001,n=6)
    gun.cyl((0,0,.058),.003,.043,"chrome",.0005)
    gun.lathe((0,0,0),[(.003,.076),(.003,.082),(.0021,.086),(.0015,.087),
              (.00092,.087),(.001,.083),(.001,.079)],"steel")
    for z0 in np.arange(-.078,-.045,.0048):
        ring(gun,(0,0,z0),.01196,.010,.00074,"blue")
    gun.cyl((0,0,-.099),.0076,.011,"chrome",.00061,n=6)
    gun.cyl((0,0,-.110),.0051,.012,"blue",.00066)
    gun.box((0,-.012,-.005),(.017,.009,.013),"anodized",.0012)
    finger = r.body("nozzle_trigger",(0,-.015,-.008),parent=gun.name,mass=.009,
                    joint=dict(type="hinge",axis=(1,0,0),range=(0,.20),
                               stiffness=.88,damping=.004,armature=.00001))
    finger.box((0,-.005,-.026),(.014,.004,.053),"navy_pp",.0017,rot=(-.20,0,0))
    finger.cyl((0,0,0),.003,.022,"silver",.00042,rot=(0,pi/2,0))
    # Sufficient slack for a lift out of the holster and travel to the deck.
    outlet = r.body("n2_supply",(-.314,.33,.395))
    outlet.cyl((0,-.010,0),.012,.020,"steel",.00061,FRONT,n=6)
    outlet.cyl((0,-.026,0),.008,.015,"navy_pp",.001,FRONT)
    start = gun.point((0,0,-.116))
    end = outlet.point((0,-.034,0))
    plugged_lead(r,"nitrogen",[start,(-.452,.259,.207),(-.43,.165,.185),
                  (-.374,.192,.184),(-.277,.241,.184),(-.254,.268,.224),
                  (-.288,.239,.345),end],.00325,gun.name,outlet.name,step=.036,
                  start_axis=(0,0,-1),mat="cable_blue",stiffness=.58)


def face_shield(r,name,pos,yaw,label="WB 1"):
    """Curved polycarbonate shield, arched brow and adjustable rear strap."""
    b = r.body(name,pos,yaw,mass=.263,friction=.72)
    # Continuous sheet, with round bottom corners and a gently rolled edge.
    theta = np.linspace(-1.91,1.91,105)
    vertices,faces = [],[]
    for i,a in enumerate(theta):
        cut = .022*max(0,(abs(a)-1.65)/.26)**2
        for radius,z in ((.1266,cut),(.12694,cut+.00036),(.12694,cut+.00104),
                         (.12694,.178),(.12694,.179),(.12590,.179),
                         (.12590,.178),(.12590,cut+.00104),(.12590,cut+.00036),(.12624,cut)):
            vertices.append((radius*sin(a),-radius*cos(a),z))
        if i:
            j = i*10
            for q in range(10):
                lo,hi = j+q,j+(q+1)%10
                faces.append((lo-10,lo,hi,hi-10))
    faces += [tuple(range(9,-1,-1)),tuple(range(len(vertices)-10,len(vertices)))]
    b.mesh(vertices,faces,"clear_pc",smooth=True)
    for a in np.linspace(-1.74,1.74,11):
        cut = .002 if abs(a)>1.65 else 0.
        b.box((.126*sin(a),-.126*cos(a),(.178+cut)/2),(.0435,.0018,.178-cut),None,rot=a)
    # Re-entrant rim around the forehead. The upper sweep is narrower at
    # the temples so the visor pivots can enter the moulded strip.
    vertices,faces = [],[]
    for i,a in enumerate(theta):
        open_height = .009+.045*cos(.813*a)
        section = [(.1283,.162),(.131,.164),(.131,.187),(.129,.191),
                   (.126,.193+open_height*.33),(.119,.193+open_height*.63),
                   (.107,.193+open_height*.89),(.093,.193+open_height),
                   (.091,.190+open_height),(.108,.19+open_height*.79),
                   (.119,.186+open_height*.50),(.124,.184),(.124,.164)]
        for radius,z in section:
            vertices.append((radius*sin(a),-radius*cos(a),z))
        n = len(section)
        if i:
            for q in range(n):
                lo,hi = i*n+q,i*n+(q+1)%n
                faces.append((lo-n,lo,hi,hi-n))
    faces += [tuple(range(n-1,-1,-1)),tuple(range(len(vertices)-n,len(vertices)))]
    b.mesh(vertices,faces,"visor_trim",True)
    for a in np.linspace(-1.62,1.62,9):
        b.box((.117*sin(a),-.117*cos(a),.194),(.048,.024,.047),None,rot=a)
    ring(b,(0,.012,.177),.094,.090,.031,"plastic",segments=80)
    b.cyl((0,.112,.178),.017,.014,"charcoal",.0016,FRONT)
    b.box((0,.086,.177),(.112,.038,.03),None)
    for s in (-1,1):
        b.cyl((s*.116,.013,.184),.011,.048,"black",.001,rot=(0,pi/2,0))
        flutes(b,(s*.137,.013,.184),.013,.006,"black",(0,pi/2,0),teeth=20)
    verts = []
    for a in np.linspace(-.30,.30,44):
        for z in (.168,.184):
            verts.append((.1311*sin(a),-.1311*cos(a),z+.0016*a))
    b.mesh(verts,[(i,i+2,i+3,i+1) for i in range(0,86,2)],"wall_label",True)
    handwrite(b,label,.0075,"sample_ink",
              lambda u,v:(.13117*sin(u/.131),-.13117*cos(u/.131),.176+v),tilt=.04)


def inspection_tag(b,x,y,z):
    """Laminated equipment record with hand-entered checks."""
    sticker(b,(x,y,z),.129,.153,"wall_label",FRONT)
    b.box((x,y-.00017,z+.060),(.118,.00019,.017),"ink_blue",collide=False)
    b.text("EXHAUST INSPECTION",(x,y-.00032,z+.060),.0067,"white",FRONT,font="bold")
    b.text("Date        Gauge, Pa       By",(x,y-.00022,z+.040),.0058,"black",FRONT)
    for dz in np.arange(-.054,.05,.0124):
        b.box((x,y-.00012,z+dz),(.114,.00009,.0004),"ink_blue",collide=False)
    for dx in (-.057,-.022,.03,.057):
        b.box((x+dx,y-.00012,z-.004),(.0004,.00009,.10),"ink_blue",collide=False)
    for row,items in enumerate((("01/04","125","JN"),("03/07","130","M"),
                                 ("07/18","128","M"),("10/14","130","JB"))):
        for dx,s in zip((-.039,.003,.044),items):
            handwrite(b,s,.0047,"fb_ink",lambda u,v:(x+dx+u,y-.00025,z+.026-.0124*row+v),
                      tilt=(row-1.4)*.072)
    b.text("KEEP THIS RECORD AT THE BENCH",(x,y-.00019,z-.065),.0041,"ink_blue",FRONT)


def cowl(r):
    """Compact extraction hood based on the white-PP sink photographs."""
    b = r.body("extraction_hood")
    b.box((0,.442,.411),(1.011,.18,.82),"laminated_pp",.003)
    b.box((0,.330,.735),(1.00,.041,.197),"cowl_pp",.0025)
    for s in (-1,1):
        x = s*.503
        b.box((x,.154,.652),(.018,.426,.344),"laminated_pp",.0022)
        b.box((x,-.105,.652),(.010,.091,.340),"clear_pc",.0015)
        b.box((x,-.151,.657),(.012,.006,.341),"silver",.001,collide=False)
    b.box((0,.192,.946),(1.019,.722,.25),"laminated_pp",.0039)
    for s in (-1,1):
        x = s*.251
        b.box((x,-.169,.947),(.50,.004,.204),"steel",.0012,collide=False)
        b.box((x,-.172,.947),(.497,.005,.201),"cowl_pp",.002,collide=False)
        for dx in (-.226,.226):
            for z in (.863,1.031):
                screw(b,(x+dx,-.1747,z),.0048,-1)
        b.box((s*.228,.063,.815),(.432,.080,.012),"white",.003)
        b.box((s*.228,.063,.808),(.405,.060,.009),"panel_glow",.0016,collide=False)
        r.lights.append(((s*.226,.063,.798),(.400,.06),(1.,.90,.76),1.48))
    # Fan and timer controls arranged around the differential pressure gauge.
    inspection_tag(b,-.397,-.17485,.942)
    for i,(label,col) in enumerate((("FAN","ledgreen"),("RESET","red"),
                                    ("EXHAUST","ledgreen"),("STOP","yellow"))):
        x = -.291 + (i%2)*.051
        z = .987-(i//2)*.081
        b.cyl((x,-.18,z),.015,.011,"steel",.0011,FRONT)
        b.cyl((x,-.187,z),.0113,.009,col,.0021,FRONT,False)
        b.text(label,(x,-.17465,z+.023),.0055,"black",FRONT,font="bold")
    b.box((-.125,-.178,.948),(.123,.008,.068),"anodized",.0023)
    b.box((-.134,-.1821,.949),(.082,.002,.045),"black",.00062,collide=False)
    led_digits(b,"00.0",(-.134,-.1832,.95),.023,FRONT)
    for z in (.927,.949,.971):
        b.box((-.077,-.184,z),(.012,.004,.012),"navy_pp",.0018,collide=False)
    b.text("TIMER    /    MIN",(-.125,-.1747,.995),.0084,"black",FRONT,font="bold")
    b.box((.119,-.178,.943),(.093,.008,.171),"steel",.0014)
    b.cyl((.119,-.185,.985),.036,.007,"yellow",.0012,FRONT)
    b.cyl((.119,-.198,.985),.017,.023,"black",.0012,FRONT)
    b.cyl((.119,-.217,.985),.024,.018,"stop_red",.0033,FRONT)
    for i,(txt,mat) in enumerate((("ON","ledgreen"),("OFF","black"),("FAULT","black"))):
        z = .933-.026*i
        b.box((.104,-.183,z),(.040,.003,.017),"charcoal",.0011,collide=False)
        b.text(txt,(.104,-.1847,z),.0053,"label",FRONT)
        b.cyl((.143,-.184,z),.005,.004,mat,.0011,FRONT,False)
    sticker(b,(.329,-.1749,.942),.245,.13,"wall_label",FRONT)
    b.cyl((.265,-.1751,.944),.049,.00024,"stop_red",rot=FRONT,n=8,collide=False)
    b.text("STOP",(.265,-.17535,.944),.0175,"white",FRONT,font="bold")
    b.text("Face shield",(.379,-.17508,.964),.013,"black",FRONT,font="bold")
    b.text("and apron",(.379,-.17508,.94),.0125,"black",FRONT)
    b.text("required",(.379,-.17508,.918),.0125,"black",FRONT)
    # Transparent hinged splash shield with a through-bolted handle.
    sash = r.body("splash_shield",(0,-.131,.809),mass=.786,
                  joint=dict(type="hinge",axis=(-1,0,0),range=(0,1.55),
                             damping=.12,frictionloss=.79))
    sash.box((0,0,-.076),(.925,.005,.145),"clear_pc",.0012)
    for x in (-.364,.364):
        b.box((x,-.131,.818),(.045,.026,.007),"anodized",.001)
        sash.cyl((x,0,0),.005,.042,"steel",.00073,(0,pi/2,0))
        sash.box((x,-.003,-.012),(.041,.007,.026),"plastic",.0012)
        screw(sash,(x-.012,-.0068,-.013),.0025,-1)
        screw(sash,(x+.012,-.0068,-.013),.0025,-1)
    for x in (-.053,.053):
        sash.rod((x,0,-.121),(x,-.020,-.121),.0045,"steel")
    sash.rod((-.056,-.021,-.121),(.056,-.021,-.121),.0061,"plastic")
    # Two short exhaust collars pass through the top panel to the FFU chase.
    for x in (-.283,.301):
        ring(b,(x,.409,1.084),.104,.079,.025,"inox")
        b.cyl((x,.409,1.45),.075,.769,"cream")
        for z in np.arange(1.108,1.83,.0185):
            ring(b,(x,.409,z),.0782,.074,.0071,"ivory",segments=36)
        for z in (1.105,1.778):
            ring(b,(x,.409,z),.079,.073,.010,"chrome")
    for j,(x,y,a) in enumerate(((-.335,-.017,-.16),(.011,.013,.112),(.305,-.026,-.044))):
        face_shield(r,"face_shield_"+str(j+1),(x,y,1.0711),a)


def wet_materials(r):
    r.material("digit","fc2a1c",rough=.26,style="flat",emission=2.8)
    r.material("digit_off","370e0a",rough=.38,style="flat")
    r.assign.update(glass="glass",brushed="inox",steel="chrome")


def brushes(r):
    """Glass stir rod and a nylon brush beside the sink cutout."""
    rod = r.body("glass_rod",(.010,-.019,.1831),1.45,mass=.0128)
    rod.cyl((0,0,0),.003,.206,"glass",.0029,(0,pi/2,0),n=48)
    for x in (-.101,-.098):
        ring(rod,(x,0,0),.00306,.0029,.00046,"blue",(0,pi/2,0))
    # A flat handle and resilient bristles support the tilted wire core.
    brush = r.body("bottle_brush",(.100,-.047,.18946),(0,-.050,1.67),mass=.019)
    brush.box((-.067,0,0),(.083,.015,.008),"mould_blue",.00386)
    brush.rod((-.027,0,0),(.107,0,0),.0015,"steel")
    brush.sphere((.107,0,0),.0021,"white",collide=False)
    brush.text("PP",(-.041,0,.00406),.004,"white",font="bold")
    for i in range(9):
        brush.box((-.087+i*.0039,0,.004),(.0011,.011,.001),"blue",.00032,collide=False)
    brush.cyl((.074,0,0),.0116,.058,None,rot=(0,pi/2,0))
    for k in range(33):
        x = .044+k*.00187
        for j in range(8):
            a = j*pi/8 + .121*k
            y,z = .01162*cos(a),.01162*sin(a)
            brush.rod((x-.0011,-y,-z),(x+.0011,y,z),.00043,"polymer",False,n=8)


def beaker(r):
    r.robot_station = (-.183,-.354,.18)
    wet_materials(r)
    r.assign.update(polypropylene="cowl_pp")
    cabinet(r,"sink_cabinet",0,1.012,-.345,.534,"laminated_pp")
    # Replace the fused static gun and faucet. The real sink cutout, bench
    # contact surfaces, placement ring and vessel mouths are preserved.
    r.hide += ["DI water gooseneck","Faucet","Valve","Index cap","Lever escutcheon",
               "PVDF fitting","Ferrule","Threaded aerator","N2 gun","Retractable N2",
               "Quick release","Inlet boss"]
    r.hide_geoms.update(("visual_base__alloy","visual_base__black","visual_base__cyan",
                         "base__Faucet_riser","base__Faucet_arm"))
    tap = ((.27,.135,.179),(.375,.326,.49))
    gun = ((-.444,.24,.222),(-.31,.335,.548))
    for name in ("polypropylene","blue","white","steel","brushed","graphite"):
        r.trim_mesh["base__"+name+".obj"] = [tap,gun]
    di_tap(r)
    nitrogen(r)
    cowl(r)
    b = r.body("sink_trim")
    # Recessed rear exhaust slots, fasteners and a clear gauge lens.
    for z in (.261,.293,.325,.357):
        for x in (-.151,.080):
            b.box((x,.32956,z),(.208,.001,.0049),"plastic",.00047,collide=False)
    for x in (-.469,-.194,.029,.234,.469):
        bolt(b,(x,.329,.612),.0038,True)
    b.cyl((.132,.3138,.524),.04395,.0016,"clear_pc",.00049,FRONT,False)
    ring(b,(.132,.3143,.524),.047,.0438,.003,"silver",FRONT)
    for x in (-.461,.461):
        sticker(b,(x,-.3513,.133),.066,.0193,"wall_label",FRONT)
        b.text("WB  /  01",(x,-.3514,.133),.0062,"ink_blue",FRONT,font="mono")
    sample_dish(r,"rinse_dish",(.057,.230,.18),radius=.066)
    jar(r,"collection_jar",(-.174,.265,.18),.21,"H2O")
    jar(r,"storage_jar",(-.082,.240,.18),-.067,"RINSE")
    brushes(r)
    r.camera("overview",(-.163,-1.918,.665),(.020,-.001,.592),27.5,fstop=9.)
    r.camera("detail",(-.369,-.507,.391),(-.237,-.063,.244),44.,fstop=12.)
    r.camera("deck",(-.071,-.818,.535),(-.042,.113,.295),32.,fstop=10.)
    r.camera("tap",(.018,-.276,.474),(.276,.182,.360),40.7,fstop=7.2)
    r.camera("room",(.868,-2.797,.661),(.041,.093,.190),25.7,fstop=8.1)
    if r.profile:
        r.camera("robot",(.765,-1.151,1.182),(-.116,-.265,.391),32.2,fstop=10.)


def closures(r):
    """Hollow loose caps; each can settle over the neck of any 15 mL bottle."""
    r.hide += ["PP closure","Closure index","Grip flutes"]
    for mat in ("red","green","yellow","white"):
        r.hide_geoms.add("visual_base__"+mat)
    for x,col,tag in ((.06,"green","soft"),(.11,"yellow","medium"),(.16,"red","stiff")):
        b = r.body(tag+"_closure",(x,.128,.0301),mass=.00207,friction=.49)
        hollow_wall(b,.009,.001,0,.018,12)
        b.cyl((0,0,.0174),.0093,.0012,None)
        b.lathe((0,0,0),[(.0086,0),(.0094,0),(.00985,.0008),(.00985,.00133),
                (.0095,.002),(.00935,.0163),(.00909,.0174),(.00836,.018),
                (0,.018),(0,.0168),(.00855,.0168)],"white",n=72)
        b.cyl((0,0,.018),.0049,.00019,col,.00009,collide=False)
        for a in np.arange(44)*tau/44:
            b.cyl((.00938*cos(a),.00938*sin(a),.0094),.00021,.0128,
                  "white",.00013,collide=False,n=8)


def hotplate(r,name,pos,yaw,foil,rack):
    """Portable coater hotplate with detachable AC lead and rotary setpoint."""
    b = r.body(name,pos,yaw,mass=2.63)
    b.box((0,0,.006),(.178,.203,.012),None)
    for x in (-.079,.079):
        for y in (-.089,.089):
            b.cyl((x,y,.006),.0103,.012,"rubber",.0017,collide=False)
    b.box((0,0,.017),(.193,.243,.016),"charcoal",.0044)
    b.box((0,.026,.038),(.212,.204,.037),"case_enamel_white",.0068)
    b.box((0,-.097,.030),(.208,.056,.019),"case_enamel_white",.004)
    b.box((0,.027,.058),(.190,.179,.009),"black",.0027)
    b.box((0,.027,.068),(.183,.176,.018),"foil" if foil else "glazed",.004)
    if foil:
        for side in (-1,1):
            b.box((side*.089,.027,.061),(.011,.164,.016),"foil",.0033,collide=False)
    else:
        decal(r,b,"plate_ring",lambda u,v:(.174*u,.027+.166*v,.077025),rough=.44)
    # Sloping instrument panel with a rotary control.
    angle = .51
    rot = (angle,0,0)
    def at(x,y,h):
        return (x,-.096+y*cos(angle)-h*sin(angle),.052+y*sin(angle)+h*cos(angle))
    b.box(at(0,0,-.006),(.209,.066,.012),"case_enamel_white",.0037,rot)
    rounded(b,at(0,0,.00011),(.197,.057,.00041),.003,
            "navy_pp" if foil else "ink_blue",rot,.00014)
    b.box(at(.051,.003,.00065),(.071,.024,.001),"black",.00041,rot,collide=False)
    b.text("Heat "+name,at(.051,.002,.00128),.010,"event_log",rot,font="mono",live=True)
    b.text("HOT PLATE",at(.069,-.019,.00044),.0046,"paper",rot,font="bold")
    b.text("SET  •  °C",at(.047,.021,.00045),.0043,"paper",rot)
    b.text("HP-2" if foil else "HP-1",at(-.086,.019,.00045),.0039,"label",rot,font="mono")
    sticker(b,(0,-.12511,.030),.072,.011,"yellow",FRONT)
    b.text("HOT SURFACE",(0,-.12530,.030),.0043,"black",FRONT,font="bold")
    b.text("MIN      MAX",at(-.049,-.021,.00045),.0037,"paper",rot)
    scale(b,at(-.049,.001,.00049),.0224,pi*1.27,-.27*pi,30,"paper",rot)
    dial = r.body(name+"_dial",at(-.049,.001,.0006),rot=rot,parent=b.name,mass=.028,
                  joint=dict(type="hinge",axis=(0,0,-1),range=(0,1.54*pi),
                             frictionloss=.008,damping=.001))
    dial.cyl((0,0,.008),.015,.015,"plastic",.0018)
    flutes(dial,(0,0,.008),.0158,.014,"black",teeth=36)
    a = pi*1.27
    dial.box((.009*cos(a),.009*sin(a),.01565),(.009,.0025,.00037),
             "label",.00014,rot=a,collide=False)
    for s in (-1,1):
        for j in range(15):
            b.box((.106*s,-.031+j*.009,.037),(.00044,.0043,.017),
                  "charcoal",.0002,collide=False)
    lead = name+"_lead"
    b.box((.046,.1279,.035),(.03,.002,.024),"plastic",.00081,collide=False)
    start = plug(r,lead,"start",b,(.046,.1291,.035),ac=True,rear=True)
    x,z = pos[0]-.073,pos[2]
    rack.box((x,.654,z+.094),(.064,.010,.066),"ivory",.0021,collide=False)
    end = plug(r,lead,"end",rack,(x,.6487,z+.094),ac=True)
    plugged_lead(r,lead,[start,(x+.091,.606,z+.018),(x+.032,.594,z+.008),
                 (x-.005,.555,z+.034),end],.0032,b.name,rack.name,step=.032)


def squeeze(r):
    r.robot_station = (-.01,-.227,.030)
    wet_materials(r)
    r.assign.update(benchtop="epoxy",ceramic="glazed",ldpe="polymer",capyellow="wash_cap")
    cabinet(r,"clean_table",0.,.987,-.221,.693,"inox")
    closures(r)
    rack = r.body("heater_rack")
    rack.box((0,.680,.245),(.947,.041,.490),"inox",.0021)
    rack.box((0,.45,.024),(.944,.428,.047),"inox",.0043)
    rack.box((0,.458,.467),(.948,.431,.028),"inox",.0022)
    for s in (-1,1):
        rack.box((s*.472,.446,.237),(.021,.440,.468),"inox",.0021)
        for z in (.080,.424):
            bolt(rack,(s*.472,.224,z),.0038,True)
    for i in range(8):
        for x in (-.278,.278):
            rack.box((x,.659,.214+i*.022),(.296,.002,.007),"black",.0008,collide=False)
    inspection_tag(rack,0.,.65918,.288)
    r.material("amber_lamp","ffdf94",style="flat",emission=3.4)
    rack.box((0,.349,.441),(.808,.035,.024),"amber_lamp",.0047,collide=False)
    r.lights.append(((0,.343,.424),(.795,.033),(1.,.81,.49),.93))
    for name,x,a,foil in (("plate_one",-.29,.028,False),("plate_two",-.020,-.039,True)):
        hotplate(r,name,(x,.386,.0476),a,foil,rack)
    # Supplies are kept behind the droplet and wash trajectories.
    jar(r,"ethanol",(.187,.479,.0476),-.304,"ETOH",True)
    jar(r,"media_jar",(.332,.494,.0476),.298,"DI")
    sample_dish(r,"steel_pan",(.319,.355,.04755),.080)
    jar(r,"diluent",(.37,.390,.4811),-.438,"H2O")
    jar(r,"waste_jar",(.255,.463,.4811),-.006,"WASTE",True)
    for i,(x,y) in enumerate(((-.295,.436),(-.082,.466),(.074,.346))):
        sample_dish(r,"crystallizing_dish_"+str(i+1),(x,y,.4811),.078 if i!=2 else .066)
    # Portable narrow spatula and sealed swab packet on the dry rim.
    from .handling_lab import spatula
    from .microscopy_props import zip_packet
    spatula(r,"micro_spoon",(.399,-.034,.00007),1.27)
    zip_packet(r,"slides",(-.414,-.062,.00011),1.74,"SLIPS")
    r.camera("overview",(.317,-1.163,.515),(.068,.072,.216),33.9,fstop=9.)
    r.camera("detail",(.358,-.358,.298),(.161,.020,.063),46.5,fstop=15.)
    r.camera("dropper",(.299,-.287,.18),(.248,.030,.096),47.7,fstop=11.)
    r.camera("wash",(.167,-.408,.315),(-.169,-.057,.133),34.6,fstop=11.5)
    r.camera("heaters",(-.417,-.302,.341),(-.099,.357,.096),46.,fstop=8.2)
    r.camera("room",(.984,-2.661,.649),(-.117,.188,-.010),27.4,fstop=8.3)
    if r.profile:
        r.camera("robot",(-1.049,-1.267,1.341),(-.138,-.104,.285),34.,fstop=10.)
