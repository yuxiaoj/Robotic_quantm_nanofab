"""Laurell spinner with loaded foil, controller, pump and OHAUS hotplate."""
from math import cos, pi, sin, tau

import numpy as np

from .. import fabrication_props
from ..decals import disc
from ..scene import rotation
from .litho import WORK
from .litho_props import (FRONT, SIDE, beaker, bend, bolt, bottle, hinge, lead, open_cylinder,
                          plug, print_label, prism, ribbed, ring, sectors, slide, specks, wrap_label)

# Circle fits to the bowl and chuck at 312.50 s and 313.25 s give
# 40–45 mm of rise above the rim. The lid is deeply recessed inside.
LID_ANGLE = .627
LID_PIVOT = .146
CHUCK_Z = .243
WAFER_THICKNESS = .00074


def build(r,h):
    b=r.body("coater",h.point((-.245,.438,WORK)))
    r.material("spinner_shell","edeade",rough=.347)
    r.material("foil_resist","c53021",.89,.136,"foil")
    r.material("foil_gold","efc295",.91,.128,"foil")
    r.material("foil_lacquer","e7632c",.90,.135,"foil")
    r.material("stained_ptfe","ff9b4b",.027,.281,style="plastic",transmission=.167)
    r.material("spilled_resist","bf3515",.108,.274,style="plastic",transmission=.09)
    print_label(r,h,"worktop_4",(0,.47,WORK+.000046),.963,.634,0,rough=.49)
    housing(r,b)
    chuck(r,b)
    lid(r,b)
    ctl=controller(r,h)
    plate=hotplate(r,"ohaus",h.point((.338,.328,WORK)),yaw=-.034)
    consumables(r,h)
    vacuum(r,h,b,ctl,plate)
    stains(h)


def housing(r,b):
    b.cyl((0,0,.068),.143,.136,None)
    open_cylinder(b,(0,0,.157),.145,.022,.086,20)
    b.lathe((0,0,0),[(0,0),(.132,0),(.137,.003),(.142,.012),(.145,.034),
                       (.145,.186),(.144,.198),(.139,.201),(.122,.201),(.121,.2),
                       (.116,.145),(.108,.135),(0,.135)],"spinner_shell",n=96)
    worn_rim(r,b)
    b.box((0,-.148,.146),(.048,.024,.104),"spinner_shell",.007)
    b.box((0,-.161,.133),(.029,.004,.041),"pink_note",.0018,collide=False)
    for x,kind in ((-.076,"pinch"),(.072,"etch")):
        wrap_label(r,b,kind,(0,0,.164),.14526,.03,.229,x/.144)
    wrap_label(r,b,"laurell",(0,0,.084),.14531,.025,.52,.557)
    for i in range(6):
        a=i*tau/6
        bolt(b,(.129*sin(a),-.129*cos(a),.201),.0026)
    ring(b,(0,0,.20),.123,.118,.003,"char")
    b.cyl((0,0,.145),.04,.022,"black",.0014)
    crinkle(b,0,.043,.117,.181,.0124,90)
    specks(b,(0,.099),(.053,.031),lambda x,y:(x,y,.20116),179,82,
           materials=("resist","oil"),size=.00032,keep=lambda x,y,d:.126<np.hypot(x,y)<.14)
    # The two most conspicuous drips run over the latch face.
    for x,dz,mat in ((.014,.007,"resist"),(-.008,-.011,"oil")):
        bend(b,[(x,-.1631,.158+dz),(x+.001,-.1631,.143+dz),
                (x-.0005,-.1632,.124+dz),(x,-.1608,.101)],.00059,mat,sides=8)
    for s in (-1,1):
        b.box((s*.067,.137,.178),(.03,.047,.044),"spinner_shell",.004)
        b.cyl((s*.067,LID_PIVOT,.204),.009,.038,"steel",.001,SIDE)


def worn_rim(r,b):
    """Continuous texture from the bottom of the barrel over the shoulder and lip."""
    profile=np.array([(.14509,.035),(.14509,.184),(.14509,.18602),
                      (.14409,.19806),(.13903,.20109),(.1365,.20109),(.1226,.20109)])
    length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(profile,axis=0),axis=1))]
    vertices,uv,faces=[],[],[]
    columns=144
    for j,(rad,z) in enumerate(profile):
        for i in range(columns+1):
            a=(i/columns-.5)*3.8
            vertices.append((rad*sin(a),-rad*cos(a),z))
            uv.append((i/columns,length[j]/length[-1]))
            if i and j:
                k=len(vertices)-1
                faces.append((k-columns-2,k-columns-1,k,k-1))
    mat="decal_litho_coater_wear"
    r.material(mat,"ffffff",rough=.347,style=mat)
    b.mesh(vertices,faces,mat,smooth=True,uv=uv)


def crinkle(b,cy,inner,outer,z,thickness,seed):
    """Triangulated annulus of used foil with mixed bare and resist-stained facets."""
    rng=np.random.default_rng(seed)
    n=178
    vertices=[]
    layers={mat:[] for mat in ("foil","foil_gold","foil_lacquer","foil_resist")}
    for i,u in enumerate(np.linspace(0,1,25)):
        for j in range(n):
            a=tau*(j+rng.uniform(-.325,.325))/n
            rad=inner+(outer-inner)*u+.0012*sin(a*14)+rng.uniform(-.0011,.0011)
            wave=.408*sin(12*a+u*6)*sin(12*u-2*a)+.306*cos(18*u+7*a)
            ridge=.177*sin(38*a+16*u+.96*sin(24*u-11*a))
            dz=wave+ridge+rng.normal(0,.106)
            # The top sheet follows the inside of the hollow lid. It
            # thins into a compressed seam where it wraps over the rim.
            fold=max(-1.18,min(1.09,dz))
            if cy:
                drop=min(1.,max(0.,(rad-.059)/.057))
                height=z-.06239*drop+thickness*(1.-.812*drop**5)*fold
            else:
                height=z+.0077*(1.-u)**2+.0028*u+thickness*fold
            vertices.append((rad*cos(a),cy+rad*sin(a),height))
            if i:
                p=i*n+j
                q=i*n+(j+1)%n
                # Keep large continuous silver highlights between radial sprays.
                spray=np.sin(14*a+13*u+.693*sin(12*u))+.63*cos(22*u-7*a)
                tone=(.259+.41*abs(cos(a*3.5+.51))-.242*u+.157*spray
                      +rng.normal(0,.042)+(.213 if cy else 0))
                mat=list(layers)[np.searchsorted([.416,.569,.674],tone)]
                layers[mat].extend(((p-n,p,q-n),(p,q,q-n)))
    for mat,faces in layers.items():
        idx, tri=np.unique(faces,return_inverse=True)
        b.mesh(np.asarray(vertices)[idx], tri.reshape(-1,3).tolist(),mat,True)


def chuck(r,b):
    s=r.body("spin_chuck",parent=b.name,mass=.209,
             joint=hinge((0,0,1),(-tau,tau),.000037,.001))
    s.cyl((0,0,.174),.021,.048,"steel",.001)
    s.cyl((0,0,.191),.030,.012,"resist",.0019)
    s.cyl((0,0,.198),.034,.008,"shell",.0015)
    s.cyl((0,0,CHUCK_Z-.037),.039,.011,"spilled_resist",.0021)
    s.cyl((0,0,CHUCK_Z-.028),.037,.013,"stained_ptfe",.0027)
    s.cyl((0,0,CHUCK_Z-.013),.032,.021,"stained_ptfe",.0012)
    # The upper lands carry the wafer at CHUCK_Z. Both turned grooves and
    # the central vacuum port are recessed below that contact plane.
    s.cyl((0,0,CHUCK_Z-.0015),.032,.003,None)
    profile=[(.00255,-.003),(.0315,-.003),(.032,-.0026),(.032,-.0004),(.0316,0)]
    for a in (.018,.0108):
        profile.extend(((a,0),(a-.00008,-.00023),(a-.00028,-.00023),(a-.00037,0)))
    profile.extend(((.00286,0),(.00255,-.00039)))
    s.lathe((0,0,CHUCK_Z),profile,"spilled_resist",n=96)
    s.cyl((0,0,CHUCK_Z-.0024),.0026,.00012,"black",collide=False)
    for i,x in enumerate((-.06,.023)):
        k=r.body(f"chuck_adapter_{i}",b.point((x,-.208,0)),mass=.032)
        k.cyl((0,0,.0041),.03,.0082,"resist",.0013)
        k.cyl((0,0,.009),.028,.002,"oil" if i else "pink_note",.0007)
        ring(k,(0,0,.0104),.008,.0021,.0013,"brass")
        k.cyl((0,0,.0103),.00185,.0007,"char",collide=False)


def lid(r,b):
    # The hinge is aft of the rim so the rear of the lid cannot swing down
    # through the housing. Lugs bridge the pivot and the round cover.
    v=r.body("coater_lid",(0,LID_PIVOT,.204),(-LID_ANGLE,0,0),
             parent=b.name,mass=.827,
             joint=hinge((-1,0,0),(-LID_ANGLE,1.255-LID_ANGLE),.19,.264))
    cy=-LID_PIVOT
    v.lathe((0,cy,0),[(.123,.0),(.141,.0),(.143,.003),(.143,.076),
                      (.138,.082),(.121,.084),(.119,.081),(.118,.003)],
            "spinner_shell",n=80)
    open_cylinder(v,(0,cy,.04),.143,.024,.08,20)
    v.cyl((0,cy,.077),.125,.006,"acrylic",.001)
    v.cyl((0,cy,.064),.12,.007,None)
    for a in np.linspace(0,tau,18,endpoint=False):
        v.box((.089*cos(a),cy+.089*sin(a),.032),(.083,.041,.004),
              None,rot=(0,.807,a))
    crinkle(v,cy,.007,.141,.062,.0061,52)
    ring(v,(0,cy,.061),.009,.0057,.003,"resist")
    for s in (-1,1):
        v.box((s*.067,-.015,.013),(.021,.036,.02),"spinner_shell",.0027)
    v.box((0,cy-.147,.032),(.055,.019,.052),"spinner_shell",.0053)
    v.box((0,cy-.162,.049),(.053,.033,.016),"spinner_shell",.003)
    for x,kind in ((-.061,"warning"),(.064,"pinch")):
        wrap_label(r,v,kind,(0,cy,.031),.1433,.029,.213,x/.143)
    wrap_label(r,v,"spin_model",(0,cy,.068),.1433,.012,1.218)
    wrap_label(r,v,"lid_wear",(0,cy,.0395),.14311,.0728,3.46)


def controller(r,h):
    b=r.body("spin_controller",h.point((-.003,.427,WORK)),rot=-.16)
    prism(b,0,.129,[(-.09,.002),(-.088,.028),(.086,.109),(.09,.005)],"shell")
    # The upper face sets the physical end of membrane-key travel.
    b.parts[-1].collide=True
    for x in (-.052,.052):
        for y in (-.071,.071):
            b.cyl((x,y,.0025),.0065,.005,"rubber",.00063,collide=False)
    slope=(.436,0,0)
    normal=rotation(slope)[:,2]
    pos=np.array((0,-.001,.06856))
    print_label(r,b,"spin_control",pos+.00027*normal,.122,.184,slope,rough=.35)
    b.text("spin_display",pos+rotation(slope)@(0,.049,.00053),
           .009,"monitor_led",slope,font="mono",live=True)
    # Raised Start and Stop membranes over the printed key matrix.
    for x,name,mark in ((-.043,"spin_start","▷"),(-.021,"spin_stop","■")):
        v=r.body(name,pos+rotation(slope)@(x,-.073,.00179),slope,parent=b.name,mass=.004,
                 joint={**slide((0,0,-1),(0.,.00165),.29,0.), "stiffness":312.})
        v.box((0,0,0),(.015,.012,.0018),"aged_label",.0008)
        v.text(mark,(0,0,.00098),.0068,"black",font="bold")
    # Fine overspray extends beyond the printed membrane onto the housing.
    specks(b,(.06,-.035),(.005,.051),lambda x,y:pos+rotation(slope)@(x,y,.00016),
           168,216,materials=("oil","resist"),size=.00031,
           keep=lambda x,y,d:.061<abs(x)<.064-d and abs(y)<.087)
    return b


def hotplate(r,name,pos,yaw=0):
    b=r.body(name,pos,yaw)
    for s in (-1,1):
        for y in (-.126,.120):
            b.cyl((s*.087,y,.009),.017,.018,"red",.004)
    b.box((0,0,.032),(.213,.292,.032),"shell",.0089)
    b.box((0,.046,.064),(.206,.197,.059),"hatch",.007)
    b.box((0,.044,.092),(.16,.16,.011),"charcoal",.003)
    b.box((0,.044,.105),(.202,.192,.019),"cabinet",.0088)
    print_label(r,b,"ohaus_stains",(0,.05,.11456),.182,.177,0,rough=.33)
    for x in (-.095,.095):
        prism(b,x,.022,[(-.145,.027),(-.145,.055),(-.062,.091),(-.034,.062),
                       (-.057,.028)],"hatch")
    prism(b,0,.169,[(-.15,.032),(-.15,.047),(-.065,.086),(-.052,.086),
                     (-.052,.032)],"cabinet")
    b.box((0,-.109,.061),(.159,.094,.013),None,rot=(.43,0,0))
    slope=(.43,0,0)
    print_label(r,b,"ohaus",(0,-.106,.06755),.152,.093,slope)
    b.text("ohaus_display",(0,-.095,.073),.011,"monitor_led",slope,font="mono",live=True)
    for x,kind in ((-.039,"temp"),(.034,"speed")):
        knob=r.body(f"{name}_{kind}",(x,-.126,.059),slope,parent=name,mass=.018,
                    joint=hinge((0,0,-1),(0.,4.73),.001,.007))
        ribbed(knob,(0,0,.008),.014,.016,"shell",teeth=52)
        knob.box((-.006,-.006,.01603),(.00076,.007,.00031),"warm_grey",
                 rot=-.785,collide=False)
    return b


def wash_bottles(r,h):
    # The two oblique chuck views show the smaller bottles between the
    # vacuum and power leads, with long curved, tapering wash tips.
    r.material("wash_ivory","fff0ad",rough=.249,style="plastic",transmission=.063)
    for i,(x,y,hb,rad,yaw,cap,rise) in enumerate((
        (-.442,.277,.141,.038,2.25,"red",.072),
        (-.4385,.388,.134,.0363,.842,"wash_ivory",.094))):
        b=bottle(r,f"wash_{i}",h.point((x,y,WORK)),hb,rad,"ldpe",cap,yaw=yaw,neck=.824,
                 fill=((.38,.77,791),(.225,.427,785))[i])
        if i==0:
            wrap_label(r,b,"acetone_wash",(0,0,.061),.03822,.077,2.71,yaw=-1.91)
        tube=[(dx,0,hb+u*rise) for dx,u in (
            (0,-.01),(0,.518),(.0011,.682),(.0072,.826),(.022,.929),(.034,.97),(.045,.98))]
        bend(b,tube,.00374,cap,20,collide=True)
        color="yellow" if i==1 else cap
        angle=(0,pi/2-.088,0)
        b.lathe(tube[-1],[(.00375,-.00023),(.00374,.007),(.0023,.02),
                          (.00134,.024),(.00074,.024),(.00078,.022)],color,angle,n=32)
        axis=rotation(angle)[:,2]
        b.rod(tube[-1],tube[-1]+.023*axis,.0025,None)
        b.cyl(tube[-1]+.022*axis,.00079,.00021,"black",rot=angle,collide=False)
    b=bottle(r,"wash_2",h.point((-.108,.259,WORK)),.18928,.04888,
             "ldpe","ultramarine","water",yaw=-.154,neck=.667,nozzle="curved",
             fill=(.374,.251,998))
    # An obsolete pen marking has been scratched out beneath DI WATER.
    for turn in (0.,.44,.78):
        path=[]
        for t in np.linspace(0.,tau,25):
            a=.27*cos(t)+.19*turn*sin(t)
            path.append((.049*sin(a),-.049*cos(a),.074+.003*sin(t)-.007*turn*a))
        bend(b,path,.00051,"charcoal",6,2)
    stock=bottle(r,"spare_cleaner",h.point((-.404,.685,WORK+.00018)),.294,.086,
                 "ldpe","white",yaw=.288,neck=.301,mass=2.61)
    stock.cyl((0,0,.067),.083,.123,"warm_grey",.004,collide=False)
    wrap_label(r,stock,"un2810",(0,0,.124),.08625,.127,1.178,yaw=-.852)


def consumables(r,h):
    from ..microscopy_props import tweezers

    wash_bottles(r,h)
    r.material("nickel","d7d9db",.95,.198,"brushed")
    r.material("gum","928977",rough=.62,style="rubber")
    tweezers(r,h.point((-.18,.198,WORK+.00014)),1.24)
    fabrication_props.marker(r,"coater_marker",h.point((-.292,.178,WORK)),(-.012,0,pi+.045))
    paper=r.body("coater_wipes",h.point((.072,.242,WORK)),rot=.011,mass=.021)
    paper.box((0,0,.00081),(.248,.168,.00162),"paper",.00036)
    fabrication_props.petri(r,"wafer_dish",h.point((.143,.247,WORK+.0018)),radius=.054)
    r.material("wafer_si","594f5c",.67,.087,"steel")
    disk=r.body("litho_wafer",h.point((.143,.247,WORK+.0033+WAFER_THICKNESS/2)),mass=.00356)
    disk.cyl((0,0,0),.0254,WAFER_THICKNESS,"wafer_si",.00012,n=80)
    sharps(r,h.point((.145,.659,WORK)))
    spent_dish(r,h.point((.144,.423,WORK)))
    rear_supplies(r,h)


def spent_dish(r,pos):
    """Recessed, encrusted dish in front of the sharps bin at 307.5 s."""
    d=r.body("spill_dish",pos,mass=.195)
    d.cyl((0,0,.0096),.057,.0192,None)
    open_cylinder(d,(0,0,.0255),.057,.0028,.013)
    d.lathe((0,0,0),[(0,0),(.053,0),(.056,.001),(.057,.0036),(.057,.0318),
                     (.0544,.0318),(.0544,.0192),(0,.0192)],"hatch",n=64)
    ring(d,(0,0,.0256),.0546,.0541,.0126,"spilled_resist")
    ring(d,(0,0,.0319),.057,.0541,.00036,"spilled_resist")
    disc(r,d,"litho_spent",lambda u,v:(.10844*u,.10844*v,.01925),rough=.321)
    specks(d,(.019,.031),(.167,.0052),lambda u,z:(.05705*sin(u/.057),-.05705*cos(u/.057),z),
           348,174,("resist","spilled_resist","oil"),.00075,
           keep=lambda u,z,d:.012<z<.032-d)


def rear_supplies(r,h):
    """Jar, disposable pipette and taped slide box visible behind the OHAUS."""
    r.material("smoke_glass","877767",rough=.17,style="glass",transmission=.78)
    jar=beaker(r,"coater_glass",h.point((.341,.681,WORK)),.046,.068,mat="smoke_glass",mass=.103,marked=False)
    # Bear on the inside of the jar and on the opposite rolled lip.
    p=r.body("coater_pipette",jar.point((-.02743,-.03019,.003997)),
             (0,.91435,.80829),mass=.0047)
    p.rod((0,0,0),(0,0,.112),.0022,None)
    p.cyl((0,0,.127),.0064,.036,None)
    p.lathe((0,0,0),[(0,0),(.0013,0),(.0015,.004),(.002,.037),(.0028,.047),
                     (.003,.111),(.0054,.115),(.0064,.119),(.0064,.14),(.0057,.143),
                     (.003,.145),(0,.145)],"pp",n=36)
    for i in range(7):
        ring(p,(0,0,.051+.008*i),.00319,.0028,.00056,"pp")
    kit=r.body("wrapped_slides",h.point((.437,.705,WORK)),.116,mass=.084)
    kit.box((0,0,.022),(.051,.104,.044),"aged_label",.0026)
    print_label(r,kit,"coatstock",(0,0,.04409),.09,.046,pi/2)
    for y in (-.027,.015):
        kit.box((0,y,.022),(.052,.021,.04441),"pe_bag",.0026,collide=False)
    for x,y,a in ((.316,.555,.384),(.371,.578,.068),(.388,.564,-.353)):
        h.box((x,y,WORK+.00028),(.0116,.0121,.00053),"silicon",.0001,rot=a,collide=False)


def sharps(r,pos,name="sharps",yaw=.047):
    """Tapered open collector with a snap rim and rotary aperture shutter."""
    b=r.body(name,pos,yaw,mass=.396)
    # Contact panels leave a cavity behind the loading slot.
    b.box((0,0,.003),(.234,.144,.006),"red",.002)
    for side in (-1,1):
        b.box((.12*side,0,.086),(.006,.152,.164),None)
        b.box((0,.075*side,.086),(.238,.006,.164),None)

    def loop(z,extra):
        # The flush rear lip stays inside the contact rim next to the
        # purge line. The front projects past the wall for opening.
        corners=((.104,.054),(-.104,.054),(-.104,-.059),(.104,-.059))
        ring=[]
        for i,(x,y) in enumerate(corners):
            for a in np.linspace(pi/2*i,pi/2*(i+1),9):
                ring.append((x+(.019+extra)*cos(a),y+(.019+extra)*sin(a),z))
            ox,oy,_=ring[-1]
            nx,ny=corners[(i+1)%4]
            for u in np.arange(1.,17)/17:
                ring.append((ox+u*(nx-x),oy+u*(ny-y),z))
        return ring

    def shell(rows,mat):
        vertices=[point for row in rows for point in row]
        n=len(rows[0])
        faces=[]
        for i in range(0,len(vertices)-n,n):
            for j in range(n):
                p=i+j
                q=i+(j+1)%n
                faces.append((p,q,q+n,p+n))
        b.mesh(vertices,faces,mat,True)

    wall=((.001,-.007),(.006,-.001),(.012,0),(.164,.00228),(.168,.00231),
          (.168,0),(.011,-.0021),(.007,-.005),(.006,-.0082))
    shell([loop(z,dr) for z,dr in wall],"red")
    label_rot=(pi/2+.015,0,0)
    print_label(r,b,"sharps",(.026,-.07975,.12),.096,.071,label_rot)
    b.text("☣",(.043,-.07871,.049),.032,"black",label_rot)
    r.material("sharps_cap","eddaca",rough=.254,style="glass",transmission=.744)
    rim=[[.163,.003],[.163,.005],[.165,.006],[.177,.006],[.179,.004],[.179,.001]]
    rows=[loop(z,dr) for z,dr in rim]
    angles=[np.arctan2(y,x-.031) for x,y,_ in rows[-1]]
    for z,rad in ((.179,.061),(.182,.057),(.207,.055),(.208,.054),(.208,.05),
                  (.205,.049),(.178,.051),(.176,.053)):
        rows.append([(.031+rad*cos(a),rad*sin(a),z) for a in angles])
    rows.extend([loop(.176,.001),loop(.164,.003),loop(.163,.003)])
    shell(rows,"sharps_cap")
    for side in (-1,1):
        x=.127*side
        b.box((x,0,.175),(.003,.031,.018),"sharps_cap",.001)
        b.box((0,.064*side,.174),(.253,.031,.01),None)
        b.box((side*.087+.0155,0,.174),(.078-.031*side,.109,.01),None)
        for u in (-.051,.052):
            b.box((u, .077 if side > 0 else -.082, .17),(.013,.003,.003),"red",.00068,collide=False)
    print_label(r,b,"barcode",(-.071,-.051,.1792),.061,.018,0)
    open_cylinder(b,(.031,0,.193),.055,.005,.027,segments=16)
    lid=r.body(name+"_ring",(.031,0,.202),parent=b.name)
    sectors(lid,.002,.051,0,.00165,2.91,6.46,"white",contact=True)
    lid.cyl((0,0,.001),.006,.004,"white",.0012)
    gate=r.body(name+"_gate",(0,0,.002),.626,parent=lid.name,mass=.007,
                joint=hinge((0,0,1),(-.626,2.154),.00071,.0058))
    sectors(gate,.003,.0495,0,.00176,-2.65,.194,"cap_white",contact=True)
    gate.cyl((0,0,.001),.007,.003,"cap_white",.001)
    gate.box((-.024,-.006,.004),(.028,.003,.0057),"cap_white",.0007,rot=.265)


def stains(h):
    pos=(-.294,.335)
    specks(h,pos,(.113,.196),lambda x,y:(x,y,WORK+.00013),417,78,
           size=.00086,keep=lambda x,y,d:-.468<x<.45 and .012<y<.746)
    for x,z in ((-.397,1.21),(-.374,1.18),(-.396,1.222)):
        specks(h,(x,z),(.029,.041),lambda u,v:(u,.77868,v),
               127,round(z*1000),materials=("oil","stained_ptfe","spilled_resist"),
               size=.00076,keep=lambda u,v,d:u>-.475 and v<1.376)
    for x,dz in ((-.392,.07),(-.373,.092),(-.384,.146)):
        bend(h,[(x,.7787,1.191),(x+.0013,.77877,1.161),(x,.77842,1.191-dz)],
             .00047,"spilled_resist",8)


def vacuum(r,h,spinner,ctl,plate):
    """Small diaphragm vacuum pump standing below the left electrical post."""
    pump=r.body("vacuum_pump",h.point((-.688,-.353,0)),rot=-1.491,mass=7.15)
    r.material("pvc","f1e3be",rough=.18,style="glass",transmission=.819)
    for x in (-.062,.062):
        for y in (-.093,.093):
            pump.cyl((x,y,.016),.022,.032,"rubber",.006)
    pump.box((0,0,.036),(.15,.269,.018),"anodized",.006)
    pump.cyl((0,.019,.113),.076,.229,"aluminum",.0081,FRONT)
    for y in (-.056,-.051,.115,.12):
        ring(pump,(0,y,.113),.078,.073,.004,"steel",FRONT)
    print_label(r,pump,"caution",(.006,.032,.1889),.048,.031,0)
    print_label(r,pump,"barcode",(.0761,.016,.114),.081,.027,(pi/2,0,pi/2))
    pump.cyl((0,-.087,.113),.079,.034,"charcoal",.008,FRONT)
    pump.box((0,-.076,.181),(.094,.061,.043),"silver",.007)
    pump.box((0,.107,.168),(.072,.059,.047),"black",.005)
    pump.rod((0,-.059,.186),(0,.103,.186),.007,"charcoal")
    for x in (-.042,.042):
        for z in (.083,.14):
            bolt(pump,(x,-.105,z),.0041,front=True)
    for a in np.arange(0,tau,.47):
        pump.box((.046*sin(a),-.1041,.113+.046*cos(a)),(.0048,.0014,.024),
                 "black",.00068,(0,a,0),False)
    v=r.body("pump_switch",(0,.116,.197),(-.192,0,0),mass=.008,parent=pump.name,
             joint=hinge((1,0,0),(0.,.39),.00031,.002))
    v.box((0,0,0),(.014,.024,.007),"green",.0021)
    v.text("I   O",(0,0,.00363),.004,"white",pi/2)
    for s in (-1,1):
        pump.cyl((s*.031,-.08,.207),.009,.014,"brass",.0006,n=6)
        pump.cyl((s*.031,-.08,.218),.0068,.018,"steel",.00067)
    lead(r,"pump_ac",plug(pump,(-.024,.137,.166),(0,1,0),(-1,.28,-.47)),
         [h.point(q) for q in ((-.573,-.203,.076),(-.697,-.164,.004),(-.85,-.134,.005),
                                (-.834,-.056,.004),(-.674,-.063,.013),
                                (-.617,-.064,.189),(-.577,-.054,.768),(-.562,-.043,.89))],
         plug(h,(-.553,.030,.987),(0,-1,0),(0,-.68,-1)))
    lead(r,"coater_vacuum",plug(spinner,(-.126,.072,.049),(-.88,.49,0),(-.51,-1,-.5),.0039),
         [h.point(q) for q in ((-.399,.416,WORK+.006),(-.381,.352,WORK+.004),
                                (-.375,.201,WORK+.004),(-.433,.052,WORK+.012),
                                (-.452,-.014,WORK+.009),(-.468,-.043,WORK-.012),
                                (-.509,-.153,.766),(-.567,-.248,.413),
                                (-.621,-.337,.306),(-.673,-.367,.274))],
         plug(pump,(.031,-.08,.2271),(0,0,1),(0,.99,.24),.0039),.0039,"pvc",
         step=.0745,stiffness=.72)
    blower(r,h)
    purge(r,h,spinner)
    lead(r,"hotplate_ac",plug(plate,(.074,.147,.052),(0,1,0),(1,0,-.16),.0034,"cap_white"),
         [h.point(q) for q in ((.469,.46,WORK+.009),(.464,.302,WORK+.004),
                                (.461,.152,WORK+.005),(.470,.038,WORK+.011),
                                (.474,-.018,WORK+.008),(.477,-.056,WORK-.019),
                                (.461,-.076,.683),(.472,-.101,.629),(.517,-.109,.608),
                                (.56,-.103,.632),(.569,-.079,.701),
                                (.55,-.058,.894))],
         plug(h,(.553,.030,1.035),(0,-1,0),(0,-.59,-1),.0034,"cap_white"),
         .0034,"cap_white",stiffness=.823,step=.049)
    # Short molded feedthrough, normal to both the bowl and the keypad cheek.
    axis=rotation(ctl.rot)[:,0]
    gap_end=np.dot(np.subtract(ctl.pos,spinner.pos),axis)-.0645
    origin=np.array((0.,0.,.037))
    spinner.rod(origin+.144*axis,origin+(gap_end+.0005)*axis,.0043,"rubber")
    for start in (.143,gap_end-.005):
        spinner.rod(origin+start*axis,origin+(start+.006)*axis,.0073,"charcoal",False)
    # AC enters the spin unit at its service side, from the outlet above the pump.
    lead(r,"spinner_ac",plug(spinner,(-.1045,.101,.101),(-.719,.696,0),(-1,.15,-.33)),
         [h.point(q) for q in ((-.449,.53,.949),(-.481,.444,.917),(-.486,.264,.914),
                                (-.471,.141,WORK+.005),(-.473,.046,WORK+.012),
                                (-.476,-.019,WORK+.01),(-.486,-.066,.879),
                                (-.507,-.111,.699),(-.571,-.098,.673),(-.603,-.07,.801))],
         plug(h,(-.553,.030,1.035),(0,-1,0),(-.75,-.60,-1)),stiffness=1.05,step=.046)


def purge(r,h,spinner):
    """Inferred rear purge inlet fed from the utility tee's upper fitting."""
    r.material("pu_line","f8f5ef",rough=.142,style="glass",transmission=.914)
    route=((.362,.652,1.284),(.294,.731,1.31),(.203,.748,1.281),
           (.177,.759,1.213),(.151,.760,1.128),(.128,.757,.998),
           (.072,.759,.931),(-.053,.736,.918),(-.109,.701,.978),
           (-.119,.708,1.131),(-.046,.719,1.262),(.062,.735,1.25),
           (.092,.749,1.138),(.089,.751,.989),(.027,.761,.936),
           (-.141,.759,.926),(-.223,.693,.967))
    lead(r,"coater_purge",plug(h,(.382,.602,1.1755),(0,0,1),(-.11,.276,1),.003,"cap_white"),
         [h.point(p) for p in route],
         plug(spinner,(.016,.144,.091),(.11,.99,0),(.071,1,-.081),.003,"cap_white"),
         .003,"pu_line",stiffness=15.171,step=.06)


def blower(r,h):
    """Trigger gun on a lift-off fork, fed by the regulated utility tap."""
    x,y,z=-.504,-.078,1.061
    h.box((x-.008,.036,z+.166),(.024,.017,.072),"steel",.002)
    for height in (.14,.193):
        bolt(h,(x-.008,.0273,z+height),.003,front=True)
    # Split landing under the collar leaves the grip free for lifting.
    h.box((x,-.013,z+.16),(.023,.083,.007),"steel",.002)
    h.box((x,-.059,z+.159),(.044,.011,.01),"steel",.002)
    for s in (-1,1):
        h.box((x+s*.0167,y,z+.159),(.0067,.04,.0097),"stainless",.0011)
        h.box((x+s*.0169,y-.022,z+.17),(.0067,.005,.022),"steel",.0016)
    b=r.body("blow_gun",h.point((x,y,z)),mass=.196)
    b.cyl((0,0,.12),.0121,.105,"white",.0016)
    b.cyl((0,0,.1736),.0209,.019,"white",.0035)
    b.cyl((0,0,.183),.0163,.048,"white",.0021,SIDE)
    bend(b,[(.009,0,.196),(.007,0,.212),(-.001,0,.217),(-.019,0,.217)],.0041,
         "white",collide=True)
    b.cyl((-.022,0,.217),.0024,.006,"cap_white",.00063,SIDE)
    b.cyl((-.0251,0,.217),.001,.00024,"charcoal",rot=SIDE,collide=False)
    b.cyl((0,0,.04),.0161,.064,"white",.0022)
    for height in (.013,.071):
        ribbed(b,(0,0,height),.0182,.011,"cap_white",teeth=38)
    for a in np.linspace(0,tau,6,endpoint=False):
        b.box((.0161*cos(a),.0161*sin(a),.04),(.0011,.0052,.042),"warm_grey",
              .0005,rot=a,collide=False)
    b.cyl((0,0,.0043),.0098,.0083,"brass",.00048,n=6)
    trigger=r.body("air_trigger",(0,-.017,.175),mass=.008,parent=b.name,
                   joint={**hinge((1,0,0),(0.,.328),.001,.0011),"stiffness":.471})
    trigger.cyl((0,0,0),.0044,.0154,"steel",.00061,SIDE)
    bend(trigger,[(0,0,0),(0,-.018,-.019),(0,-.035,-.065),(0,-.03,-.088)],
         .0051,"cap_white",collide=True)
    route=((.32,.548,.954),(.278,.536,.928),(.129,.544,.916),(-.012,.56,.914),
           (-.072,.628,.914),(-.207,.662,.914),(-.291,.616,.914),
           (-.385,.585,.914),(-.466,.543,.914),(-.49,.468,.914),
           (-.49,.365,.925),(-.489,.252,.924),(-.489,.141,.927),(-.485,.04,.929),
           (-.467,-.049,.925),(-.437,-.118,.817),(-.414,-.138,.666),
           (-.475,-.168,.584),(-.552,-.147,.638),(-.552,-.118,.841))
    lead(r,"blower_air",plug(h,(.382,.602,1.1295),(0,0,-1),(-.343,.1,-1),.003),
         [h.point(p) for p in route],plug(b,(0,0,0),(0,0,-1),(0,0,-1),.003),
         .003,stiffness=1.93,step=.042)
