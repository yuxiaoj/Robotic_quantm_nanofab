"""Heated baths, Branson cleaner, analogue hotplate and rinse supplies."""
from math import cos, pi, sin

import numpy as np

from ..decals import decal
from ..fabrication_pen import handwrite
from ..scene import rotation
from .litho import WORK
from .litho_cleaners import bath
from .litho_props import (SIDE, basin, beaker, bend, bottle, foil_wad, hinge,
                          lead, open_cylinder, plug, print_label, ribbed, ring, specks,
                          swatch, wrap_label)


def build(r,b,i):
    print_label(r,b,"worktop_"+str(i),(0,.47,WORK+.000046),.963,.634,0,rough=.48)
    if i==1:
        # The small ultrasonic cleaner is turned sideways on its paper liner.
        tank=bath(r,"bath",b.point((-.238,.362,WORK)),(.337,.283,.253),yaw=1.491)
        lead(r,"bath_mains",plug(tank,(.128,.142,.054),(0,1,0),(-1,.198,-.49)),
             [b.point(q) for q in ((-.433,.376,.914),(-.451,.229,.914),(-.458,.055,.918),
                                   (-.466,-.019,.917),(-.476,-.046,.873),(-.432,-.053,.236),
                                   (-.504,-.054,.146),(-.588,-.051,.221),(-.587,-.048,.857))],
             plug(b,(-.553,.030,1.035),(0,-1,0),(-.28,-.59,-1)),step=.0506,stiffness=2.9)
        bath_supplies(r,b)
        return
    if i==2:
        # Expanded polypropylene riser visible through the lowered sash.
        pos=(-.061,.429,WORK)
        riser=r.body("riser",b.point(pos))
        riser.box((0,0,.0555),(.567,.365,.111),"warm_grey",.0054)
        for x in (-.28,-.248,-.104,.104,.248,.28):
            riser.box((x,-.192,.05),(.0034,.024,.079),"warm_grey",.0011,collide=False)
        for x in np.linspace(-.257,.257,15):
            riser.box((x,-.189,.090),(.0021,.024,.013),"warm_grey",.00066,collide=False)
        for z in (.015,.085):
            riser.box((0,-.194,z),(.564,.025,.006),"warm_grey",.0013)
        for x in (-.17,.17):
            riser.box((x,-.19,.031),(.139,.021,.003),"warm_grey",.00085,collide=False)
        riser.box((0,-.193,.049),(.212,.027,.075),"warm_grey",.0015)
        tank=bath(r,"creworks",riser.point((0,0,.111)),(.549,.359,.341))
        sonicator_services(r,b,tank)
        cleaner_supplies(r,b)
        return
    if i==3:
        tank=bath(r,"branson",b.point((.188,.663,WORK)),(.291,.178,.211),lid=True)
        corning(r,b)
        lead(r,"branson_mains",plug(tank,(.146,.063,.068),(1,0,0),(1,-.18,-.66)),
             [b.point(q) for q in ((.449,.692,.925),(.455,.611,.915),(.431,.557,.929))],
             plug(b,(.472,.491,1.002),(-1,0,0),(-.32,.42,-1)))
        develop(r,b)
    if i==5:
        rinsing(r,b)


def bath_supplies(r,b):
    """Cups and a coiled loose red line on overlapping, folded paper liners."""
    beaker(r,"bath_jar",b.point((.118,.388,WORK)),.051,.059,marked=False)
    beaker(r,"bath_cup",b.point((.164,.447,WORK)),.018,.057,marked=False)
    beaker(r,"bath_beaker",b.point((.241,.586,WORK)),.04,.109,rot=.531)
    beaker(r,"rinse_cap",b.point((.315,.425,WORK+.091)),.034,.091,rot=(pi,0,0),
           mat="pp",marked=False)
    cup=beaker(r,"rinse_cap_side",b.point((.297,.284,WORK+.0332)),.033,.084,
               rot=(0,1.551,.702),mat="pp",marked=False)
    open_cylinder(cup,(0,0,.082),.03465,.00125,.003,segments=12)
    bottle(r,"bath_stock",b.point((.428,.393,WORK)),.154,.043,"amber","red","alcohol",-.72)
    bottle(r,"bath_vial",b.point((.241,.468,WORK)),.109,.029,"dark_glass","black","alcohol",.648)
    box(r,"filter_stock",b.point((.354,.542,WORK)),(.099,.089,.204),"filter_stock",.188)
    box(r,"bath_gloves",b.point((.353,.206,WORK)),(.216,.091,.08),"medpride",.12)
    b.box((.138,.428,WORK+.00011),(.302,.213,.000108),"paper",rot=-.081,collide=False)
    b.box((.319,.343,WORK+.00021),(.238,.273,.000095),"paper",rot=.236,collide=False)
    def liner(u,v):
        edge=abs(2*v)**12
        x=-.197+.46*u-.003*v
        y=.389+.444*v+.033*u
        # The red hose presses the right half flat. Keep the free folds
        # beyond the cleaner's feet and to the left of the loose end.
        free=min(1., max(0., (-.198-x)/.072))
        fold=np.exp(-((u+.172)/.145)**2)+.75*np.exp(-((u+.39)/.12)**2)
        z=WORK+.00008+edge*free*(.0024+.0082*fold*(1+cos(27*u+v))**2)
        return x,y,z
    decal(r,b,"litho_bath_liner",liner,rows=26,cols=48,rough=.641)
    points=[(-.198,.632),(-.017,.616),(.098,.573),(.179,.486),(.222,.372),
            (.227,.256),(.185,.192),(.083,.167),(.012,.178),(-.031,.213),
            (-.037,.25),(-.024,.284),(-.004,.318),(.018,.354)]
    path=[b.point((x,y,WORK+.00389)) for x,y in points]
    path[-1][2]=WORK+.0071
    r.cable("rinse_tube",path,.00365,"fb_cable_red",start=None,end=None,step=.035,stiffness=.189)
    cap=r.body("rinse_tube_end_plug",path[-1],(0,1.515,1.031),mass=.011,
               terminal=("rinse_tube","end"))
    cap.cyl((0,0,.003),.005,.013,"brass",.00059)
    cap.cyl((0,0,.010),.0072,.011,"steel",.00061,n=6)
    cap.cyl((0,0,.0154),.0047,.00056,"charcoal",.00016,collide=False)


def cleaner_supplies(r,b):
    for i,(x,y,cap) in enumerate(((.428,.217,"green"),(.416,.315,"red"),
                                   (.418,.405,"ultramarine"))):
        yaw=pi-.337*i
        wash=bottle(r,"sonicator_rinse_"+str(i),b.point((x,y,WORK)),.169+.007*i,.039,
                    "ldpe",cap,yaw=yaw,neck=.70,nozzle="curved",
                    fill=((.261,.424,792),(.378,.526,791),(.302,.312,998))[i])
        name=("METHANOL","ACETONE","DI WATER")[i]
        if not i:
            wrap_label(r,wash,"methanol",(0,0,.071),.03919,.010,1.19,-yaw-.063)
        else:
            def surface(u,v):
                angle=u/.039-yaw-.46
                return .03921*sin(angle),-.03921*cos(angle),.113+v
            handwrite(wash,name,.0079,"black",surface,tilt=.122)
            specks(wash,(-.007,-.025),(.024,.015),surface,71,i+342,
                   ("black","warm_grey"),.00038)
    foil_wad(r,"cleaner_foil",b.point((.322,.586,WORK)),(.183,.218,.218),-.067)
    foil_wad(r,"rinse_foil",b.point((.332,.408,WORK)),(.062,.141,.111),.123)
    bottle(r,"spare_solvent",b.point((-.412,.631,WORK)),.182,.043,"amber","black","alcohol",.351)
    beaker(r,"cleaner_cup",b.point((-.417,.409,WORK)),.06,.103,mat="anodized",marked=False)
    foil_wad(r,"cleaner_scrap",b.point((-.408,.545,WORK)),(.097,.063,.066),.234)


def power_strip(b,side,places,height):
    """Grounded receptacles mounted flush on the inner cheek of the hood."""
    y=(places[0]+places[-1])/2
    b.box((side*.486,y,height),(.028,places[-1]-places[0]+.046,.054),"cream",.004)
    for center in places:
        b.cyl((side*.472,center,height),.017,.00042,"shell",.00017,SIDE,False)
        for dy in (-.00635,.00635):
            b.box((side*.47181,center+dy,height+.004),
                  (.00035,.00188,.0085),"black",collide=False)
        b.cyl((side*.47181,center,height-.007),.00255,.00034,
              "black",rot=SIDE,collide=False,n=16)


def sonicator_services(r,b,tank):
    """Inboard power on the left cheek and a slack drain under the right tap."""
    power_strip(b,-1,(.236,.298),1.004)
    # From the rear IEC inlet, return under the tank in the space between
    # its rubber feet. The cable then hangs in front of the riser.
    lead(r,"creworks_mains",plug(tank,(.089,.180,.085),(0,1,0),(-.38,.51,-.91)),
         [b.point(q) for q in ((-.009,.655,1.041),(-.027,.643,1.028),(-.041,.607,1.027),
                               (-.078,.421,1.025),(-.106,.294,1.026),(-.116,.25,1.026),
                               (-.136,.218,1.011),(-.204,.195,.962),(-.277,.181,.941),
                               (-.352,.185,.939),(-.413,.216,.94))],
         plug(b,(-.472,.298,1.004),(1,0,0),(.146,-.45,-1)),step=.032,stiffness=.923)
    tank.cyl((.288,.02,.07),.013,.044,"brass",.0011,SIDE)
    tank.box((.299,.02,.081),(.024,.022,.025),"steel",.003)
    tap=r.body("creworks_drain",(.301,.020,.0936),mass=.026,parent=tank.name,
               joint=hinge((0,0,1),(0.,pi/2),.003,.021))
    tap.cyl((0,0,.0065),.008,.013,"chrome",.001)
    tap.box((0,-.017,.016),(.018,.052,.009),"ultramarine",.0021)
    bend(tank,[(.301,.02,.07),(.319,.02,.07),(.325,.02,.062),(.325,.02,.033)],
         .008,"brass")
    tank.cyl((.325,.02,.039),.009,.009,"stainless",.001)
    # The free drain ends on the rolled lip, under the closed sash at 221 s.
    points=[tank.point((.325,.02,z)) for z in (.033,.006)]
    points.extend(b.point(q) for q in ((.267,.431,.961),(.286,.388,.925),(.348,.288,.917),
                                       (.366,.202,.917),(.346,.104,.917),(.29,.028,.917)))
    r.cable("bath_drain",points,.0067,"ldpe",start=tank.name,end=None,step=.039,
            stiffness=.207,lock_start=True,boot_step=.019,bend_loss_s=.032)


def opened_gloves(r, b, w, d, h):
    """Hood 1 at 230 s. Open die cut, bent end flap and bunched glove inside."""
    stock = .00065
    b.box((0,0,h/2), (w,d,h), None)
    b.box((0,0,stock/2), (w,d,stock), "paper", collide=False)
    for side in (-1, 1):
        b.box((0,side*(d-stock)/2,h/2), (w,stock,h), "paper", collide=False)
        b.box((side*(w-stock)/2,0,h/2), (stock,d-2*stock,h), "aged_label", collide=False)

    def front(u, v):
        dent = np.exp(-((u+.387+.112*v)/.027)**2)
        bulge = (.25-v*v)*(.0027+.00063*cos(13*u)-.00151*dent)
        return w*u, -d/2-.00011-bulge, h*(v+.5)

    decal(r, b, "litho_medpride", front, cols=60, rows=12)
    print_label(r,b,"barcode",(w/2+.00016,0,.5*h),d*.47,h*.19,(pi/2,0,pi/2))
    # One corner of the glued end has sprung out from the front seam.
    def end(u, v):
        curl = (.5+u)**3*(.5+v)**1.35
        return -w/2-.00019-.011*curl, -.991*d*u+.0017*curl, h*(.487+.963*v)

    swatch(b, "paper", end, 14, 12)
    # Bridge the rectangular lid to a rounded perforation. Repeated pulling
    # has bowed the long edge down and exposed fibres along the torn rim.
    n = 144
    t = np.arange(n)*2*pi/n
    unit = np.column_stack((np.cos(t), np.sin(t)))
    rect = unit/np.max(abs(unit), axis=1, keepdims=True)
    lid = rect * [w/2, d/2]
    oval = unit/(np.sum(abs(unit)**3.3, axis=1, keepdims=True)**(1/3.3))
    rng = np.random.default_rng(2305)
    mouth = oval * [.368*w, .204*d] + unit*rng.uniform(-.00071, .00052, (n,1))
    bow = -.0034*np.sin(t)**6 + .00083*np.sin(3*t+.47) + .00039*np.cos(13*t)
    rings, faces = [], []
    for j,p in enumerate(np.linspace(0., 1., 7)):
        xy = (1.-p)*lid+p*mouth
        rings.append(np.column_stack((xy, h+p*p*bow)))
        if j:
            for i in range(n):
                a, c = j*n+i, j*n+(i+1)%n
                faces.append((a-n,c-n,c,a))
    vertices = np.vstack(rings)
    print_mat = "decal_litho_medpride_top"
    r.material(print_mat, "ffffff", rough=.56, style=print_mat)
    b.mesh(vertices, faces, print_mat, True, uv=.5+vertices[:,:2]/[w,d])
    inner = mouth-unit*rng.uniform(.00017,.00118,(n,1))
    lip = np.column_stack((inner, h+bow-stock))
    b.mesh(np.vstack((rings[-1],lip)), faces[:n], "aged_label")

    def inside(u, v):
        ridge = abs(sin(17*u + 7*v + .89*sin(6*v-8*u)))
        wrinkle = .0051*ridge + .0027*sin(28*v-11*u)
        pull = u-.168-.24*v
        pinch = np.exp(-((pull+.012+.011*sin(26*v))/.018)**2)
        tuft = (.049-.013*pinch)*np.exp(-(pull/.108)**2-((v-.081)/.092)**2)
        tuft += .019*np.exp(-((u+.187)/.084)**2-((v+.056)/.065)**2)
        return .964*w*u, .958*d*v, h-.028+tuft+wrinkle

    swatch(b, "folding_vinyl", inside, 104, 43)


def box(r,name,pos,size,kind,yaw=0):
    x,y,h=size
    b=r.body(name,pos,yaw,mass=.03+139*x*y*h)
    if name == "bath_gloves":
        opened_gloves(r,b,x,y,h)
        return b
    b.box((0,0,h/2),size,"paper",.0015)
    print_label(r,b,kind,(0,-y/2-.00013,h/2),x*.986,h*.94)
    if name in ("cart_kimtech", "cart_kimwipe"):
        # The upper tuck flap stands proud of the crease on these cartons.
        def end(u, v):
            corner = np.exp(-((u+.399+v*.108)/.041)**2)
            lip = .0036*(v+.5)**5*(.65-.62*u)
            depth = .00012+lip*(1.-.69*corner)+.00083*corner
            return (x/2+depth, (y-.0019)*u, h*.5+(h-.0016)*v)
        face = "kimtech_end" if name == "cart_kimtech" else "blue_end"
        decal(r,b,"litho_"+face,end,cols=33,rows=18,rough=.403)
    else:
        print_label(r,b,"barcode",(x/2+.00016,0,.5*h),y*.474,h*.194,(pi/2,0,pi/2))
    if kind in ("nitrile","kimwipe","cart_stock","medpride"):
        top=kind+"_top" if kind in ("medpride","cart_stock") else kind
        print_label(r,b,top,(0,0,h+.000055),x*.972,y*.966,0)
        b.sphere((0,0,h+.00012),(.363*x,.197*y,.00041),"black",collide=False)
        # Creased edge emerging through the perforated slot.
        vertices,faces=[],[]
        for i,u in enumerate(np.linspace(-1,1,35)):
            ridge=.011*(1+cos(u*3))+.0038*sin(u*19+.71)
            if kind=="medpride":
                ridge=ridge*.38+.015*np.exp(-((u-.71)/.176)**2)
            for v in (-1,0.,1):
                dy=y*.076*sin(u*8)+.0031*sin(31*u+v)+v*.005
                vertices.append((.321*x*u,dy,h+.00034+(1-abs(v))*max(.0,ridge)))
            if i:
                for k in (3*i,3*i+1):
                    faces.append((k-3,k,k+1,k-2))
        b.mesh(vertices,faces,"folding_vinyl" if kind in ("nitrile","medpride") else "paper",True)
    return b


def corning(r,h):
    b=r.body("corning",h.point((.29,.331,WORK)),.023)
    for x in (-.084,.084):
        for y in (-.121,.121):
            b.cyl((x,y,.006),.012,.012,"rubber",.0026)
    b.box((0,0,.021),(.21,.284,.026),"charcoal",.012)
    cast_case(b)
    b.box((0,.048,.056),(.218,.192,.043),None)
    b.box((0,-.097,.052),(.207,.081,.018),None,rot=(.43,0,0))
    b.box((0,.017,.086),(.15,.116,.023),"anodized",.0081)
    b.box((0,.016,.107),(.182,.141,.023),"cabinet",.0091)
    print_label(r,b,"corning_stains",(0,.016,.11859),.161,.119,0,rough=.368)
    slope=(.437,0,0)
    face=np.array((0,-.101,.06526))
    axes=rotation(slope)
    def panel(x,y,z):
        return face+axes@(x,y,z)
    print_label(r,b,"corning",face,.197,.072,slope,rough=.354)
    b.text("corning_display",panel(.027,0,.00021),.0117,"monitor_led",slope,font="mono",live=True)
    # Chips in the painted rim below the ceramic and around the dial.
    specks(b,(.062,.001),(.043,.02),lambda u,v:panel(u,v,.000063),
           214,263,("aged_label","oil","warm_grey"),.00041,
           keep=lambda x,y,d:abs(x)<.096 and -.034<y<.015 and (x>.053 or y<-.016))
    light=r.material("diode_corning","59c043",rough=.255,style="flat",emission=0.)
    b.cyl(panel(-.069,.0195,.00032),.0054,.00059,"teal",.00016,slope,False)
    bend(b,[panel(-.069+.0037*sin(a),.0195+.0037*cos(a),.00066)
            for a in np.linspace(.59,5.68,13)],.00047,light,8,2)
    b.rod(panel(-.069,.02,.00073),panel(-.069,.024,.00073),.00041,light,False)
    k=r.body("corning_temp",panel(.073,-.006,.00024),slope,parent=b.name,mass=.024,
             joint=hinge((0,0,-1),(0.,4.712),.0012,.011))
    ribbed(k,(0,0,.012),.017,.024,"plastic")
    k.box((-.006,-.006,.02405),(.0014,.009,.00021),"white",rot=-.786,collide=False)
    # The power strip on the inner right cheek is above counter level.
    power_strip(h,1,(.404,.448,.491),1.002)
    lead(r,"corning_ac",plug(b,(.064,.145,.041),(0,1,0),(.3,.76,-.34),.003),
         [h.point(q) for q in ((.414,.555,.925),(.462,.505,.915))],
         plug(h,(.472,.404,1.002),(-1,0,0),(0,.45,-1),.003),.003,step=.027)


def cast_case(b):
    """Rounded shoulders and sloping fascia on the moulded PC-400D shell."""
    rows=[(-.144,.094,.037),(-.143,.099,.042),(-.142,.102,.0443),
          (-.139,.105,.0474),(-.134,.108,.04973),(-.129,.109,.05207),
          (-.068,.109,.08053),(-.062,.109,.0818),(-.056,.109,.0821),
          (.131,.109,.0821),(.137,.108,.0816),(.142,.105,.079),(.144,.102,.076)]
    vertices,faces=[],[]
    for i,(y,w,h) in enumerate(rows):
        shoulder=[(w-.005,.026),(w-.001,.028),(w,.030),
                  (w,h-.004),(w-.001,h-.002),(w-.004,h-.00047),
                  (w-.007,h),(w-.009,h)]
        profile=shoulder+[(-x,z) for x,z in shoulder[::-1]]
        n=len(profile)
        vertices.extend((x,y,z) for x,z in profile)
        if i:
            for j in range(n):
                p=n*i+j
                q=n*i+(j+1)%n
                faces.append((p-n,p,q,q-n))
    faces.append(tuple(range(n)))
    faces.append(tuple(reversed(range(len(vertices)-n,len(vertices)))))
    b.mesh(vertices,faces,"warm_grey",True)


def develop(r,b):
    box(r,"hood_wipes",b.point((-.313,.627,WORK)),(.151,.09,.095),"kimwipe",.06)
    develop_washes(r,b)
    for i,(x,y,w,h) in enumerate(((-.416,.211,.047,.095),(-.413,.324,.046,.081),
                                  (-.068,.535,.093,.096))):
        beaker(r,f"develop_{i}",b.point((x,y,WORK+.0003)),w,h,rot=(.04,.66,-.57)[i])
    develop_dishes(r,b)
    for j,(x,y) in enumerate(((-.216,.346),(-.168,.217),(-.089,.209),
                              (-.417,.431),(-.342,.433),(-.274,.422),(-.346,.371))):
        a=.029 if j<3 else .027
        h=(.065,.055,.045,.069,.074,.077,.059)[j]
        c=bottle(r,f"solvent_jar_{j}",b.point((x,y,WORK+.0003)),h,a,
                 "amber" if j==0 else "glass","white",yaw=(.12,-1.419,-.234)[j%3],neck=.951,mass=.068)
        mark=("RESIST","AFTER","MF319","IPA","RINSE","AZ","DI")[j]
        detail=("USED","ETCH","ONLY","RINSE","5 MIN","","RINSE")[j]
        for i,line in enumerate((mark,detail)):
            if line:
                handwrite(c,line,.0075,"red" if j in (0,2) else "black",
                          lambda u,v:(u,v+.007-i*.012,h+.00011),tilt=.115*i-.039*j)
    for i,(x,y) in enumerate(((-.168,.383),(-.136,.397),(-.176,.528),
                              (-.213,.542),(-.273,.51))):
        bottle(r,"small_amber_"+str(i),b.point((x,y,WORK+.00021)),.077,.0138,
               "dark_glass","fb_esd" if i<2 else "white",neck=.81)
    box(r,"sample_well",b.point((-.199,.446,WORK)),(.071,.077,.025),"coatstock",.121)
    beaker(r,"sample_well_dish",b.point((-.204,.448,WORK+.0251)),.031,.026,
           mass=.025,marked=False)
    dip_cup(r,b)
    develop_liner(r,b)
    clock=r.body("timer",b.point((-.069,.063,WORK+.00024)),.329,mass=.069)
    clock.box((0,0,.008),(.074,.068,.016),"hatch",.0069)
    print_label(r,clock,"timer",(0,0,.01615),.069,.062,0)
    for x in (-.018,0,.018):
        clock.box((x,.025,.0166),(.012,.0045,.0031),"charcoal",.0014,collide=False)


def develop_washes(r,b):
    """Wash bottles with overlabelled fronts and a small blue reel of PTFE tape."""
    water=bottle(r,"develop_wash_1",b.point((.087,.328,WORK)),.169,.039,
                 "ldpe","ultramarine",yaw=1.472,nozzle="curved",neck=.71,fill=(.39,.19,998))
    wrap_label(r,water,"di_wash",(0,0,.069),.03918,.082,2.791,-.764)
    acetone=bottle(r,"develop_wash_0",b.point((.068,.231,WORK)),.161,.039,
                   "ldpe","red",yaw=1.823,nozzle="curved",neck=.72,fill=(.345,.88,791))
    def surface(u,v):
        a=u/.039-1.48
        return (.03919*sin(a),-.03919*cos(a),v)
    for i,line in enumerate(("ACETONE","FLAMMABLE")):
        handwrite(acetone,line,.0068,"fb_ink",lambda u,v:surface(u+.011,v+.07-.014*i),tilt=.094)
    wrap_label(r,acetone,"acetone_wash",(0,0,.094),.03906,.026,1.53,-1.746)
    specks(acetone,(-.008,.091),(.021,.011),surface,227,263,("warm_grey","shell"),.000624,
           keep=lambda u,v,d:.075<v<.106)
    specks(acetone,(-.011,.037),(.03,.022),surface,39,127,size=.00046,
           keep=lambda u,v,d:.012<v<.069)
    tape=r.body("developer_tape",b.point((.153,.352,WORK)),mass=.018)
    tape.cyl((0,0,.009),.022,.018,None)
    ring(tape,(0,0,.009),.0211,.011,.015,"paper")
    for z in (.0009,.0171):
        ring(tape,(0,0,z),.022,.009,.0018,"ultramarine")
    ring(tape,(0,0,.009),.011,.009,.016,"ultramarine")


def develop_liner(r,b):
    """Keep free-edge folds where the dishes leave the paper unweighted."""
    footprints = []
    for key in ("develop_0","develop_1","develop_2","develop_3","shallow_dish","sample_well"):
        vessel = r.bodies[key]
        part = vessel.parts[0]
        radius = part.size[0] if part.kind == "cylinder" else np.hypot(*part.size[:2])/2
        footprints.append((*np.subtract(vessel.pos[:2], b.pos[:2]), radius))
    cx, cy, radius = np.asarray(footprints).T

    def page(u,v):
        edge=abs(2*u)**22+abs(2*v)**20
        x=-.247+.46*u+.014*v+edge*.00146*sin(38*v)
        y=.331+.329*v-.005*u+edge*.00113*cos(34*u)
        clearance = (np.hypot(cx-x,cy-y) - radius).min()
        free = min(1., max(0., (clearance-.016)/.024))
        z=WORK+.00016+free*edge*(.00113+.00091*sin(25*u-.49*v))
        return x,y,z
    decal(r,b,"litho_develop_liner",page,rows=36,cols=38,rough=.71)
    for x,y,w,d,angle,dz in ((-.062,.35,.145,.168,-.139,.00011),
                             (-.045,.437,.139,.149,-.083,.000061),
                             (.152,.408,.013,.055,.011,.00009)):
        b.box((x,y,WORK+dz),(w,d,.000048),"paper",rot=angle,collide=False)
    scrap=[(-.009,.215,0),(-.01,.223,.0002),(.008,.230,0),(.012,.235,.0025),
           (.017,.231,.0022),(.022,.232,.0001),(.024,.224,.0008)]
    b.mesh([(x,y,WORK+.00013+dz) for x,y,dz in scrap],[(0,1,2,6),(2,3,4),(2,4,5,6)],"paper")
    for j in range(2):
        b.box((.12+j*.059,.074-.008*j,WORK+.000107+.000096*j),(.105,.023,.00009),
              "aged_label",.000031,rot=-.427+j*.616,collide=False)
    specks(b,(.176,.05),(.055,.018),lambda x,y:(x,y,WORK+.00028),
           137,261,("shell","aged_label","oil"),.00069,
           keep=lambda x,y,d:.084<x<.314 and .019<y<.118)
    b.box((-.223,.045,WORK+.00021),(.052,.031,.00027),"fb_esd",rot=-.14,collide=False)


def develop_dishes(r,b):
    """Matching glass staining dishes. The upper foot bears on the lower rim."""
    for j,(name,mark,angle) in enumerate((("develop_3","mf319",.912),
                                          ("develop_rinse","develop",2.715))):
        z=WORK+.0003+j*.04612
        d=r.body(name,b.point((-.064,.355,z)),-.28+.311*j,mass=.184)
        d.cyl((0,0,.0016),.063,.0032,None)
        open_cylinder(d,(0,0,.0246),.059,.0028,.0428)
        d.lathe((0,0,0),[(0,0),(.062,0),(.063,.0007),(.063,.0026),
                          (.0625,.0031),(.0594,.0037),(.059,.006),
                          (.059,.043),(.0592,.0453),(.0585,.046),
                          (.0568,.046),(.0562,.0454),(.0562,.007),
                          (.0547,.004),(.051,.0032),(0,.0032)],"glass",n=64)
        wrap_label(r,d,mark,(0,0,.025),.05918,.016,angle)


def dip_cup(r,b):
    """A stained dropper leaning across the inner rim of a sample cup."""
    dish=beaker(r,"shallow_dish",b.point((-.276,.242,WORK+.00013)),.071,.033,
                mat="white",mass=.112,marked=False)
    cup=beaker(r,"dip_cup",dish.point((-.017,-.009,.00327)),.024,.023,marked=False)
    stick=r.body("dip_dropper",cup.point((-.01314,-.00661,.00528)),
                 (0,1.03689,.62621),mass=.0068)
    stick.cyl((0,0,.027),.0041,.054,None)
    stick.sphere((0,0,0),.0041,None)
    stick.sphere((0,0,.055),.0061,None)
    stick.lathe((0,0,0),[(0,-.004),(.002,-.0031),(.0041,0),(.0041,.039),
                        (.0061,.054),(.0058,.057),(.003,.06),(0,.0611)],"amber",n=32)
    ring(stick,(0,0,.037),.00421,.004,.0007,"resist")


def rinsing(r,b):
    tub=r.body("steel_tank",b.point((-.017,.478,WORK)),.107,mass=.727)
    basin(tub,(0,0,0),(.276,.217,.153),"steel",.0036,.008)
    for y in (-.106,.106):
        bend(tub,[(-.068,y,.143),(-.068,y,.183),(-.061,y,.19),
                  (.06,y,.19),(.068,y,.184),(.068,y,.146)],.0041,"steel",collide=True)
    for i,(x,y) in enumerate(((-.072,-.014),(.059,-.028))):
        beaker(r,f"steel_rinse_glass_{i}",tub.point((x,y,.00371)),.049,.136,marked=False)
    poly=r.body("poly_tank",b.point((.308,.38,WORK)),-.026,mass=.326)
    basin(poly,(0,0,0),(.276,.353,.12),"ldpe",.0042,.0083)
    beaker(r,"poly_rinse_glass",poly.point((-.062,-.084,.0044)),.052,.138)
    beaker(r,"poly_jar",poly.point((.045,.075,.0044)),.066,.085,marked=False)
    beaker(r,"tumbler",b.point((.04,.247,WORK)),.056,.046,marked=False)
    from ..microscopy_props import zip_packet
    r.material("petri_clear","f2f8f4",rough=.116,style="glass",transmission=.923)
    r.material("zip_poly","eff7fe",rough=.202,style="glass",transmission=.926)
    r.material("sample_ink","453858",rough=.44)
    for i,y in enumerate((.329,.546)):
        zip_packet(r,f"rinse_pouch_{i}",b.point((-.347,y,WORK+.0001)),.57*i-.23,"DI")
