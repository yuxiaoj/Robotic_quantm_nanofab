"""Bench-top Nikon Optiphot-POL with the added rear lamp and Sony camera."""
from math import cos, pi, sin, tau

import numpy as np

from ..decals import decal
from ..microscopy_details import edge_wear
from ..scene import rotation
from .litho_art import age, design, surface, text
from .litho_objectives import LENSES, loft, saddle, turret
from .litho_props import FRONT, SIDE, WEST, bolt, hinge, print_label, ribbed, ring, slide, wrap_label

STAGE_HEIGHT = .204
FOCUS_PITCH = .003
STAGE_PITCH = .002


@design
def nikon_logo():
    plate, d = surface(276,111,"#efedde")
    text(d,138,38,"Nikon",70,"#151520","italic",width=207)
    text(d,138,86,"JAPAN",17,"#635e59","bold")
    return age(plate,431,.031)


def build(r, pos):
    b = r.body("optiphot",pos,WEST)
    r.material("nikon_bone","e1ddc9",.09,.38,"powder")
    r.material("optiphot_black","24272c",.68,.34,"brushed")
    r.material("coated_lens","344154",.39,.135,"glass",transmission=.43)
    frame(b,r)
    mechanical_stage(b,r)
    turret(b,r)
    head(b,r)
    sony(b,r)
    saddle(b)
    return b


def frame(b,r):
    # Cast base. The black inserts widen as they approach the rear pillar.
    for x in (-.085,.085):
        for y in (-.095,.113):
            b.cyl((x,y,.0055),.016,.011,"rubber",.001)
    b.box((0,.006,.022),(.224,.324,.028),"charcoal",.006)
    b.box((0,.007,.049),(.226,.328,.036),"nikon_bone",.0068)
    for s in (-1,1):
        b.mesh([(s*x,y,.06716) for x,y in ((.109,-.100),(.067,.069),(.069,.102),
                                           (.091,.102),(.109,.079))],
               [(0,1,2,3,4)], "charcoal")
        b.box((s*.109,.001,.065),(.005,.185,.005),"plastic",.0016,collide=False)
    b.box((0,-.155,.051),(.068,.015,.036),"nikon_bone",.006)
    b.box((0,-.1628,.051),(.041,.00081,.016),"black",.001,collide=False)
    b.text("Nikon",(0,-.16335,.052),.0109,"white",FRONT,font="hand")
    print_label(r,b,"barcode",(.071,-.1573,.044),.037,.013)
    print_label(r,b,"meter",(0,-.107,.0671),.049,.031,0)
    b.box((0,-.005,.067),(.061,.133,.004),"black",.005,collide=False)
    b.lathe((0,-.022,.068),[(0,0),(.024,0),(.025,.009),(.024,.016),(.015,.016),
                            (.013,.007),(0,.007)],"anodized")
    b.sphere((0,-.022,.076),(.015,.015,.0043),"coated_lens",collide=False)
    b.box((0,.119,.185),(.069,.085,.252),"nikon_bone",.0092)
    b.box((0,.057,.304),(.076,.193,.041),"nikon_bone",.0061)
    b.box((0,.074,.181),(.063,.011,.104),"charcoal",.0011)
    for s in (-1,1):
        b.box((s*.0351,.12,.275),(.0018,.047,.023),"plastic",.00057,collide=False)
        b.text("Nikon",(s*.03614,.12,.279),.0088,"ivory",(pi/2,0,s*pi/2),font="hand")
        b.text("OPTIPHOT-POL",(s*.03614,.12,.271),.0039,"ivory",(pi/2,0,s*pi/2),font="bold")
    wheel=r.body("optiphot_focus",(0,.127,.115),mass=.284,parent=b.name,
                 joint={**hinge((1,0,0),(-4.,2.),.008,.027),
                        "solreffriction":(.004,1),"solimpfriction":(.998,.998,.00001)})
    r.material("focus_grip", "161617", .17, .30, "paint")
    for s in (-1,1):
        rot=(0,s*pi/2,0)
        wheel.cyl((s*.038,0,0),.021,.019,"anodized",.0016,rot,False)
        focus_grip(wheel, (s*.055,0,0), rot, .02855, .021, 14, .00135)
        wheel.cyl((s*.068,0,0),.023,.007,"plastic",.0011,rot)
        focus_grip(wheel, (s*.078,0,0), rot, .01355, .018, 58, .00032)
        wheel.cyl((s*.087,0,0), .0106, .00048, "anodized", .00014, rot, False)
        for offset in (-.0062, .0062):
            wheel.cyl((s*.08726,offset,0), .00095, .00012, "black", .00004, rot, False)
        for i in range(60):
            a=i*tau/60
            wheel.box((s*.068,.02304*cos(a),.02304*sin(a)),(.0034 if i%5==0 else .0019,
                        .00012,.00023),"ivory",rot=(a,0,0),collide=False)


def focus_grip(wheel, center, axes, radius, width, grooves, depth):
    """Broad scallops on the coarse barrel, fine fluting on the outer grip."""
    wheel.cyl(center, radius, width, None, .00075, axes, n=48)
    # Fade the grooves into the uncut rim. The pad collider follows the crests.
    n = grooves*10
    angle = np.arange(n)*tau/n
    flute = (.5-.5*np.cos(grooves*angle))**2
    sections = ((-.50,.00055,0.), (-.488,.00012,0.), (-.46,0.,0.), (-.41,0.,1.),
                (.39,0.,1.), (.45,0.,0.), (.488,.00012,0.), (.50,.00055,0.))
    rings, faces = [], []
    for i, (z, chamfer, weight) in enumerate(sections):
        r = radius - chamfer - depth*weight*flute
        rings.append(np.column_stack((r*np.cos(angle), r*np.sin(angle), np.full(n, z*width))))
        if i:
            a = (i-1)*n + np.arange(n)
            b = np.roll(a, -1)
            faces.extend(np.column_stack((a,b,b+n,a+n)).tolist())
    faces.append(list(reversed(range(n))))
    faces.append(list(range((len(rings)-1)*n, len(rings)*n)))
    wheel.mesh(np.vstack(rings) @ rotation(axes).T + center, faces, "focus_grip", smooth=True)


def mechanical_stage(b,r):
    lift=r.body("optiphot_lift",(0,-.022,STAGE_HEIGHT),parent=b.name,mass=.811,
                joint={**slide((0,0,1),(-.012,.006),3.,.48),
                       "solreffriction":(.004,1),"solimpfriction":(.998,.998,.00001)})
    lift.box((0,.07,-.049),(.057,.043,.076),"charcoal",.002)
    # A real aperture in the stage below the slide.
    for s in (-1,1):
        lift.box((s*.050,-.005,-.008),(.065,.148,.016),None)
        lift.box((0,s*.043-.005,-.008),(.035,.062,.016),None)
    stage_edge(r,lift)
    for i in range(61):
        y=-.063+i*.002
        lift.box((.079,y,.00008),(.0021 if i%5 else .0041,.00018,.000013),"label",collide=False)
        if i%10==0:
            lift.text(str(120-i*2),(.072,y,.00013),.0034,"label",pi/2)
    lift.cyl((.086,.028,-.029),.006,.044,"chrome",.00081)
    rail=r.body("optiphot_y",(0,0,.002),parent=lift.name,mass=.121,
                joint=slide((0,1,0),(-.025,.018),6.,1.34))
    rail.box((0,.041,.002),(.193,.009,.006),"charcoal",.00084)
    for x in (-.057, .057):
        rail.box((x,.041,-.00148),(.019,.007,.00094),"optiphot_gunmetal",.00022,collide=False)
    for i in range(45):
        x=-.087+i*.004
        rail.box((x,.041,.00501),(.00025,.004 if i%5 else .006,.000014),"paper",collide=False)
    clip=r.body("optiphot_x",(0,0,0),parent=rail.name,mass=.056,
                joint=slide((1,0,0),(-.032,.032),4.,.78))
    # The nested drive shafts descend from the stationary side of the
    # stage. Each knob is geared to its own slide in complete_model.
    lift.cyl((.086,.028,-.064),.003,.033,"steel",.00032,collide=False)
    for stage,z,rad in ((rail,-.059,.011),(clip,-.0815,.009)):
        limits=tuple(x/STAGE_PITCH for x in stage.joint["range"])
        dial=r.body(stage.name+"_dial",(.086,.028,z),mass=.019,parent=lift.name,
                    joint=hinge((0,0,1),limits,.00017,.00021))
        ribbed(dial,(0,0,0),rad,.022,"anodized",teeth=38)
        ring(dial,(0,0,.0092),rad*.988,rad*.91,.00043,"steel")
        dial.box((rad-.00009,0,.005),(.00023,.00061,.0033),"ivory",collide=False)
    clip.box((.00125,.022,0),(.0905,.018,.0028),"optiphot_nickel",.0004)
    clip.box((.042,-.00275,0),(.008,.0315,.0028),"optiphot_nickel",.0003)
    # The carriage straddles the graduated rail on two legs.
    clip.box((-.035,.0318,.00325),(.016,.009,.0037),"optiphot_gunmetal",.00031)
    clip.box((-.035,.0468,.00205),(.016,.0022,.0061),"optiphot_gunmetal",.00028)
    clip.box((-.035,.0376,.0058),(.016,.0206,.0014),"optiphot_enamel",.00026)
    clip.box((-.049,.023,-.00141),(.010,.009,.00102),"optiphot_nickel",.00022,collide=False)
    arm=r.body("slide_clip",(-.052,.023,0),parent=clip.name,mass=.0072,
               joint={**hinge((0,0,-1),(0.,.86),.0014,.00073),"stiffness":.052})
    spring_clip(arm)
    bolt(clip,(-.052,.023,.00412),.00325)
    bolt(clip,(.021,.024,.00258),.00315)
    # In the clip the slide is a placed object; in the reference it rests in front.
    sample=r.body("optiphot_slide",b.point((-.002,-.074,STAGE_HEIGHT)),WEST+.06,
                  mass=.0048,friction=.48)
    r.material("optiphot_slide_glass","f5fbfc",rough=.023,style="glass",transmission=1.)
    # Keep the mark and upper face at their measured heights. A 12 µm
    # rendering offset under the glass avoids coincident faces at contact.
    sample.box((0,0,.00052),(.076,.026,.00104),None)
    sample.box((0,0,.000526),(.076,.026,.001028),"optiphot_slide_glass",.00012,collide=False)
    from .inspection import decorate
    decorate(sample)


def spring_clip(arm):
    """Pivot, continuous spring blade, soft slide stop and upturned finger tab."""
    arm.cyl((0,0,.001),.0073,.0038,"optiphot_nickel",.00042,n=72)
    arm.box((0,-.0135,.00075),(.006,.015,.0012),None)
    arm.box((.006,-.027,.00075),(.006,.017,.0012),None,rot=.81)
    arm.box((.0135,-.030,-.000675),(.006,.006,.00165),"optiphot_enamel",.00036)
    arm.box((.0255,-.039,.00075),(.031,.0054,.0012),None,rot=-.62)
    arm.box((.041,-.049,.00186),(.008,.0067,.00342),None,rot=-.39)
    # Sections in mm. Widen over the contact pad and curl up at the tip.
    path = np.array(((0,-6,.75,3.1), (0,-7,.75,3), (0,-15,.75,3),
                     (.3,-19,.75,3), (1.4,-22,.75,3), (3.8,-25,.75,3),
                     (7,-27.7,.75,3.25), (12,-30.7,.75,4), (17,-33.7,.75,3.2),
                     (25,-39,.75,2.7), (34,-45,.75,2.7), (38,-47.5,.78,2.8),
                     (40,-48.5,1.14,3.15), (42,-49.5,1.97,3.35),
                     (43.8,-50.25,2.9,3.35), (44.2,-50.42,3,2.95)))
    rings = []
    for (x,y,z,w), (dx,dy) in zip(path,np.gradient(path[:,:2],axis=0)):
        normal = np.array((-dy,dx)) / np.hypot(dx,dy)
        profile = ((-w+.16,-.6),(w-.16,-.6),(w,-.44),(w,.44),
                   (w-.16,.6),(w-.31,.6),(-w+.31,.6),(-w+.16,.6),(-w,.44),(-w,-.44))
        rings.append(np.array([(x+a*normal[0],y+a*normal[1],z+b) for a,b in profile])*.001)
    loft(arm, rings, "optiphot_nickel", closed=False)
    arm.cyl((.0126,-.0307,.00146),.0015,.00022,"optiphot_gunmetal",.00007,collide=False)


def stage_edge(r,b):
    """One continuous, rounded anodized plate around the clear aperture."""
    r.material("grinding", "6f6b66", .90, .31, "brushed")
    r.material("scuffed_lacquer", "494746", .26, .57, "steel")
    vertices, faces = [], []
    # Outline on the underside, rounded outer edge, flat top, and return
    # down the inside wall of the square viewing aperture.
    for x, y, radius, z in (
        (.0819,.0734,.0104,-.016), (.0825,.074,.011,-.0154),
        (.0825,.074,.011,-.001), (.08247,.07397,.01097,-.00054),
        (.08221,.07371,.01071,-.00021), (.08172,.07322,.01022,-.000019),
        (.08135,.07285,.00985,0.), (.0795,.071,.008,0.),
        (.019,.0135,.0031,0.), (.01781,.01231,.00191,0.),
        (.0175,.012,.0016,-.00031), (.0175,.012,.0016,-.016),
    ):
        for corner,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for a in np.linspace(corner*pi/2,(corner+1)*pi/2,8):
                vertices.append((sx*(x-radius)+radius*cos(a),
                                 sy*(y-radius)+radius*sin(a)-.005,z))
    for start in range(0,len(vertices),32):
        for j in range(32):
            p,q = start+j,start+(j+1)%32
            faces.append((p,q,(q+32)%len(vertices),(p+32)%len(vertices)))
    b.mesh(vertices,faces,"optiphot_black",True)
    edge_wear(b,-.005,.000012,.165,.148,431)


def head(b,r):
    b.cyl((0,-.022,.307),.041,.03,"nikon_bone",.004)
    b.cyl((0,-.022,.319),.04,.002,"black",.00059,collide=False)
    b.cyl((0,-.022,.346),.04,.048,"nikon_bone",.004)
    wrap_label(r,b,"nikon_logo",(0,-.022,.33),.04009,.0092,.571)
    b.box((0,-.027,.374),(.095,.078,.051),"nikon_bone",.0054,taper=.009)
    print_label(r,b,"barcode",(.0409,-.027,.388),.046,.012,(1.397,0,pi/2))
    for z in (.314,.332):
        b.cyl((.037,-.033,z),.0073,.008,"steel",.00094,SIDE,False)
        b.cyl((.045,-.033,z),.0023,.012,"brass",.00036,SIDE,False)
        b.cyl((.054,-.033,z),.0041,.008,"charcoal",.00071,SIDE,False)
    rot=(1.07,0,0)
    axis=rotation(rot)[:,2]
    base=np.array((0,-.051,.362))
    b.cyl(base+.014*axis,.026,.041,"anodized",.0016,rot)
    b.box(base+.046*axis,(.098,.052,.056),"plastic",.008,rot)
    for s in (-1,1):
        origin=base+(s*.032,0,0)
        b.cyl(origin+.081*axis,.019,.068,"charcoal",.0019,rot)
        ribbed(b,origin+.11*axis,.021,.014,"rubber",rot,55)
        b.lathe(origin,[(.016,.107),(.02,.116),(.021,.119),(.019,.121),
                        (.013,.12),(.01,.116),(.013,.116)],"rubber",rot)
        b.sphere(origin+.1151*axis,(.013,.013,.0022),"coated_lens",rot,collide=False)
        b.cyl((s*.059,-.023,.369),.0022,.043,"steel",rot=SIDE)
        b.cyl((s*.079,-.023,.369),.004,.009,"plastic",.00082,SIDE)
    b.cyl((0,.061,.346),.017,.153,"nikon_bone",.0017,FRONT)
    for y, color in ((.116,"charcoal"),(.139,"crimson"),(.151,"silver"),(.163,"oil")):
        b.cyl((0,y,.346),.018,.019,color,.0015,FRONT,False)
    b.box((0,.196,.346),(.052,.056,.051),"anodized",.0017)
    for x in np.linspace(-.024,.024,10):
        b.box((x,.196,.375),(.002,.055,.008),"anodized",.0005,collide=False)
    b.cyl((.034,.196,.345),.022,.023,"anodized",.002,SIDE)
    for i in range(8):
        b.cyl((.0458,.196+.014*sin(i*pi/4),.345+.014*cos(i*pi/4)),
              .002,.001,"black",rot=SIDE,collide=False,n=12)
    b.cyl((0,-.019,.405),.027,.024,"nikon_bone",.0019)
    b.cyl((0,-.019,.453),.023,.076,"nikon_bone",.0011)
    b.cyl((0,-.044,.472),.005,.012,"chrome",.00084,FRONT)
    for z,a,mat in ((.49,.023,"anodized"),(.495,.026,"steel"),(.50,.029,"black")):
        b.cyl((0,-.019,z),a,.006,mat,.00085,collide=False)


def sony(b,r):
    """Down-facing α6500 on a bayonet relay with tilted rear LCD, as at 54 s."""
    black = r.material("camera_enamel", "201f1d", .28, .326, "paint")
    tilt = -.342
    backing = np.array((.004, -.017, .563))
    axes = rotation((tilt, 0, 0))
    def screen(x,y,z):
        return backing + axes @ (x,y,z)

    b.box((-.009,-.018,.521), (.122,.068,.038), black, .0062)
    b.box((-.053,-.018,.51), (.032,.067,.052), "rubber", .0094)
    b.box(backing, (.081,.007,.049), "plastic", .0023, rot=(tilt,0,0))
    b.box(screen(0,-.0035,0), (.076,.00042,.046), "black", .0002,
          rot=(tilt,0,0), collide=False)
    decal(r,b,"sony_lcd",lambda u,v: screen(.0034+.063*u,-.00378,.042*v-.0015),
          rough=.21, emission=1.38)
    r.powered["decal_sony_lcd"] = ("camera_dc", "camera_mains")
    b.text("SONY",screen(.0034,-.00376,.0216),.0034,"label",(-pi/2-tilt,0,pi),font="bold")
    b.box((.002,-.024,.541), (.061,.006,.0028), "anodized", .00082, collide=False)

    # Top plate (now facing the operator) and the protected multi-interface shoe.
    inverted = (-pi/2,0,pi)
    b.box((-.052,-.048,.505),(.033,.0081,.039),black,.0032,collide=False)
    b.box((.001,-.052,.522),(.021,.0013,.018),"black",.00056,collide=False)
    b.box((.001,-.05283,.521),(.0163,.0012,.015),"charcoal",.00043,collide=False)
    b.box((.001,-.0535,.528),(.016,.0014,.0029),"plastic",.00057,collide=False)
    for side in (-1,1):
        b.box((.001+side*.0096,-.0533,.523),(.0013,.0027,.016),"anodized",.00063,collide=False)
    b.box((-.023,-.052,.523),(.0248,.00058,.023),"black",.00029,collide=False)
    b.box((-.023,-.05226,.523),(.0239,.00069,.0223),black,.00031,collide=False)
    b.text("α6500",(.04,-.05212,.528),.0042,"silver",inverted,font="bold")
    b.text("4K",(.017,-.05221,.521),.0029,"ivory",inverted,font="bold")
    b.text("SteadyShot INSIDE",(.034,-.05214,.532),.00182,"warm_grey",inverted)
    for j, x in enumerate((-.06,-.04)):
        z = .529
        ribbed(b,(x,-.0534,z),.0091,.0053,black,FRONT,44)
        if j:
            for i,t in enumerate(("P","A","S","M","1","2","◼","SCN","AUTO")):
                a = 1.181-i*tau/9
                sz = .00157 if len(t)>1 else .00242
                b.text(t,(x+.0066*cos(a),-.05614,z+.0066*sin(a)),sz,"ivory",inverted,font="bold")
    for i,x in enumerate((-.057,-.045)):
        b.cyl((x,-.0526,.508), .00302, .0021, "plastic", .00046, FRONT, False)
        b.text("C"+str(i+1),(x,-.05373,.508),.00233,"ivory",inverted,font="bold")
    b.cyl((-.048,-.0525,.494),.006,.0034,"anodized",.00091,FRONT,False)
    b.cyl((-.048,-.054,.494),.0044,.0034,black,.00091,FRONT,False)
    b.box((-.047,-.054,.488),(.003,.0024,.0041),"plastic",.001,collide=False)
    for name,z in (("ON",.497),("OFF",.4928)):
        b.text(name,(-.056,-.05216,z),.00197,"ivory",inverted)
    # Viewfinder, knurled menu disc and the small rear controls.
    b.box((.0344,-.037,.543),(.0277,.0153,.0093),"rubber",.0033,collide=False)
    b.box((.0344,-.037,.5477),(.0195,.0092,.00083),"black",.00038,collide=False)
    b.box((.0344,-.037,.54813),(.011,.0059,.00023),"coated_lens",.0001,collide=False)
    ribbed(b,(-.054,-.011,.5408),.0087,.0022,black,teeth=38)
    b.cyl((-.054,-.011,.5421),.0044,.0011,"plastic",.00036,collide=False)
    for x,y,label in ((-.061,.004,"C3"),(-.047,.004,">"),(-.047,-.027,"Fn"),
                      (-.046,-.038,"AEL"),(-.026,-.042,"MENU"),(-.008,-.042,"+")):
        b.cyl((x,y,.5406),.0025,.00133,"plastic",.00037,collide=False)
        b.text(label,(x,y,.54131),.00148,"label",pi,font="bold")
