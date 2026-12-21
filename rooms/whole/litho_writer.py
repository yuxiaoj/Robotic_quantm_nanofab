"""MicroWriter ML3 cabinet, inclined access hatch and motorized XY platen."""
from math import atan2, hypot, pi

import numpy as np

from ..scene import rotation
from ..decals import decal
from .litho_props import FRONT, SIDE, WEST, bolt, hinge, print_label, prism, ring, slide

SLOPE = atan2(.409,.248)
FACE = (SLOPE,0,0)
FACE_LENGTH = hypot(.409,.248)
TRAVEL = {"writer_y": (-.007,.129), "writer_x": (-.089,.089)}
HATCH_GRIP = (0.,-.294,.014)
PLATEN_TOP = .031


def build(r, pos):
    b = r.body("writer",pos,WEST)
    for x in (-.261,.261):
        for y in (.163,.542):
            b.cyl((x,y,.021),.043,.042,"rubber",.006)
            b.cyl((x,y,.046),.025,.032,"stainless",.0019)
    b.box((0,.365,.09),(.704,.557,.076),"charcoal",.005)
    r.material("writer_apron","5e1522",.27,.296,"paint")
    prism(b,0,.683,[(.073,.053),(.145,.053),(.145,.152),(0,.152)],"writer_apron")
    b.box((0,.058,.141),(.686,.074,.031),None)
    b.box((0,.01,.183),(.689,.022,.065),"crimson",.0018)
    b.box((0,.009,.225),(.705,.027,.018),"charcoal",.0012)
    print_label(r,b,"writer_brand",(0,-.00112,.174),.684,.046,metal=.23,rough=.28)
    print_label(r,b,"barcode",(.108,-.0012,.171),.037,.013)
    b.box((.151,-.00127,.17),(.037,.00032,.013),"aged_label",.00013,collide=False)
    print_label(r,b,"barcode",(.207,-.0012,.173),.052,.019,(pi/2,.056,0))
    b.box((0,.644,.37),(.688,.016,.57),"crimson",.0019)
    b.box((0,.451,.655),(.727,.416,.018),"charcoal",.0023)
    b.box((0,.46,.664),(.688,.359,.003),"crimson",.0014,collide=False)
    profile = [(.075,.054),(0,.151),(0,.245),(.248,.654),(.65,.654),(.65,.054)]
    r.material("writer_side","681021",.017,.485,"powder")
    for s in (-1,1):
        x=s*.353
        prism(b,x,.014,profile,"writer_side")
        b.box((x,.449,.353),(.014,.403,.598),None)
        b.box((x,.151,.212),(.014,.211,.201),None)
        for start,end in zip(profile,profile[1:]+profile[:1]):
            dy,dz=np.subtract(end,start)
            y,z=.5*np.add(start,end)
            b.box((x,y,z),(.022,hypot(dy,dz)+.011,.019),"charcoal",.0014,
                  rot=(atan2(dz,dy),0,0))
        for y in (.34,.574):
            b.box((s*.363,y,.603),(.006,.018,.042),"anodized",.00089,collide=False)
            b.cyl((s*.367,y,.608),.006,.007,"silver",.0007,SIDE,False)
            b.box((s*.371,y-.003,.596),(.004,.007,.023),"steel",.0011,rot=(.18,0,0),
                  collide=False)
        for y in (.238,.317):
            print_label(r,b,"caution",(s*.3602,y,.339),.066,.055,(pi/2,0,s*pi/2))
    upper(b,r)
    aperture(b,r)
    stage(b,r)
    filter_roll(r,b)
    return b


def upper(b,r):
    for x in (-.284,.284):
        b.box((x,.379,.265),(.065,.082,.283),"steel",.0027)
        b.box((x,.393,.41),(.093,.13,.014),"anodized",.0014)
        for dx in (-.034,.033):
            bolt(b,(x+dx,.343,.417),.004)
        b.cyl((x,.381,.426),.015,.072,"anodized",.003)
    b.box((-.01,.421,.466),(.517,.302,.176),"crimson",.0053)
    b.box((-.108,.377,.363),(.301,.212,.028),"charcoal",.0015)
    r.material("writer_barrel","23252a",.74,.306,"brushed")
    b.box((-.117,.34,.339),(.267,.113,.044),"writer_barrel",.0024)
    print_label(r,b,"dmo",(.175,.2697,.411),.064,.019)
    objective(b,r)
    # Interior work light remains inside the enclosed housing.
    b.box((0,.246,.517),(.305,.023,.004),"hood_enamel",.0014,collide=False)
    b.box((0,.251,.524),(.317,.041,.01),"anodized",.001,collide=False)
    r.lights.append((tuple(b.point((0,.245,.513))),(.014,.287),(1.,.83,.62),.42))


def objective(b,r):
    """Writing axis above the XY platen and two shielded alignment lamps."""
    b.cyl((0,.294,.312),.023,.024,"writer_barrel",.0016,n=64)
    for z in (.305,.3063,.317):
        ring(b,(0,.294,z),.0237,.0228,.0008,"steel",segments=64)
    for j in range(64):
        a=j*pi/32
        b.box((.0231*np.cos(a),.294+.0231*np.sin(a),.311),(.001,.00138,.007),
              "plastic",.0004,rot=a,collide=False)
    ring(b,(0,.294,.2996),.022,.014,.0038,"writer_barrel")
    ring(b,(0,.294,.2977),.0208,.015,.001,"stainless")
    ring(b,(0,.294,.2976),.015,.0088,.002,"black")
    r.material("diode_writer","693edf",.47,.16,style="flat")
    b.sphere((0,.294,.2988),(.0099,.0099,.0013),"diode_writer",collide=False)
    b.box((.071,.256,.369),(.058,.05,.022),"anodized",.0015,collide=False)
    for x,y,z,watts in ((-.136,.34,.315,.037),(.071,.238,.356,.185)):
        b.box((x,y,z),(.05,.009,.005),"plastic",.001,collide=False)
        b.box((x,y,z-.0026),(.046,.007,.0017),"cap_white",.00049,collide=False)
        r.lights.append((tuple(b.point((x,y,z-.0036))),(.006,.044),(1.,.69,.375),watts))


def aperture(b,r):
    basis=rotation(FACE)
    def front(x, distance, normal=0):
        return np.array((x,0.,.245)) + basis @ (0.,distance,normal)
    for side in (-1,1):
        b.box(front(side*.294,FACE_LENGTH/2),(.098,FACE_LENGTH,.018),
              "hatch",.0014,FACE)
    for center,height in ((.017,.034),((FACE_LENGTH+.423)/2,FACE_LENGTH-.423)):
        b.box(front(0,center),(.49,height,.018),"hatch",.0008,FACE)
    b.box((0,.007,.237),(.687,.019,.014),"hatch",.00059)
    bolt(b,(-.321,-.0027,.235),.0017,front=True)
    center=front(.295,.09,.012)
    b.cyl(center,.0108,.0078,"stainless",.0005,FACE)
    b.cyl(center+.004*basis[:,2],.0081,.002,"black",.0003,FACE,False)
    b.cyl(center+.005*basis[:,2],.0077,.0025,"steel",.00049,FACE)
    door=r.body("writer_hatch",front(0,.421,.013),FACE,mass=2.26,parent=b.name,
                joint=hinge((-1,0,0),(0.,2.03),.57,.46))
    # Leave an actual glove-sized pocket in the lower half of the leaf.
    for s in (-1,1):
        door.box((s*.167,-.193,-.012),(.15,.383,.016),"hatch",.0008)
        door.box((s*.094,-.327,-.015),(.007,.079,.047),"charcoal",.0029)
    door.box((0,-.145,-.012),(.185,.286,.016),"hatch",.0004)
    door.box((0,-.373,-.012),(.185,.024,.016),"hatch",.0004)
    door.box((0,-.324,-.039),(.188,.078,.006),"black",.0025)
    door.box((0,-.364,-.015),(.193,.008,.043),"charcoal",.0018)
    door.box((0,-.283,-.014),(.193,.009,.05),"charcoal",.002)
    door.box(HATCH_GRIP,(.19,.022,.015),"charcoal",.0035)
    # Studs of the two torque hinges straddle the top seam.
    for x in (-.173,.173):
        b.box(front(x,.432,.015),(.052,.024,.011),"plastic",.005,FACE)
        door.box((x,-.012,0),(.052,.031,.013),"plastic",.0048)
        door.cyl((x,0,0),.013,.051,"black",.001,SIDE,False)
        for dx in (-.016,.016):
            bolt(door,(x+dx,-.017,.005),.0026,dark=True)
    print_label(r,door,"dmo",(.183,-.342,-.00375),.066,.028,0)
    for s in (-1,1):
        door.mesh([(s*.116,-.193,-.00387),(s*.176,-.117,-.00387),
                   (s*.117,-.124,-.00387),(s*.082,-.13,-.00387)],
                  [(0,1,2),(0,2,3)],"crimson")
    notice(r,door)
    rim=r.body("writer_trim",parent=b.name)
    rim.box(front(0,FACE_LENGTH-.004,.010),(.727,.024,.012),"charcoal",.0028,FACE,False)
    rim.box((0,-.0053,.230),(.687,.006,.044),"hatch",.00094,collide=False)
    rim.box((0,-.0044,.201),(.687,.007,.016),"charcoal",.00094,collide=False)
    rim.box((0,.076,.039),(.726,.029,.035),"charcoal",.0024,collide=False)
    # Class plaque and recessed fixings on the fixed rim of the access panel.
    rim.box((-.286,-.00846,.227),(.052,.021,.00036),"plastic",.00015,FRONT,False)
    rim.box((-.286,-.00868,.227),(.045,.015,.00011),"aged_label",.00004,FRONT,False)
    for z,line in ((.2299,"CLASS 1"),(.2243,"LASER PRODUCT")):
        rim.text(line,(-.286,-.00876,z),.0031,"black",FRONT,font="bold")
    for x in (-.248,.248):
        for y in (.036,.420):
            rim.cyl(front(x,y,.00906),.0018,.00042,"steel",.00012,FACE,False)
            rim.cyl(front(x,y,.00929),.00084,.00005,"black",rot=FACE,collide=False,n=6)
    # Corners of the original setup sheets protrude under the right foot.
    for j in range(3):
        def sheet(u, v):
            curl = .006*max(0.,2.*u)**5*(v-.5)**2
            return (.338+.158*u+.007*v, .152+.226*v+.0031*j-.004*u,
                    .00014+.00014*j+curl)
        decal(r,rim,"litho_writer_notes",sheet,cols=8,rows=6)


def notice(r,door):
    """A curling paper notice and two strips of clear tape over its top edge."""
    def page(u,v):
        loose = .5-v
        curl = loose**4*(.0057+.0068*u)
        ripple = .0011*loose*(1.+np.sin(21*u+8*v))
        return np.array((.281*u+.0028*v,-.165+.215*v-.002*u,-.00372+curl+ripple))
    decal(r,door,"litho_rules",page,cols=51,rows=27)
    mat = r.material("notice_tape","fcf2ce",rough=.227,style="glass",transmission=.946)
    rng = np.random.default_rng(271)
    for x,length,tilt in ((-.405,.257,.041),(.429,.217,-.089)):
        vertices,faces = [],[]
        # Over the edge of the sheet the film bridges down to the enamel.
        # Shallow ridges and a serrated cut catch light independently of it.
        cols = 45
        for j,v in enumerate(np.linspace(-.049,.049,19)):
            for i,u in enumerate(np.linspace(-.5,.5,cols)):
                tip = rng.uniform(-.0021,.0021) if i in (0,cols-1) else 0.
                cu,cv = x+length*u+tip,.495+v+tilt*u
                center = page(cu,cv)
                blend = np.clip(125.*max(cv-.5,abs(cu)-.5),0.,1.)
                center[2] += .000106*(1.+.71*np.sin(27.*u+79.*v))**2
                center[2] -= blend*.00023
                vertices.append(center)
                if i and j:
                    k = j*cols+i
                    faces.extend(((k-cols-1,k-cols,k),(k-cols-1,k,k-1)))
        door.mesh(vertices,faces,mat,smooth=True)


def filter_roll(r, writer):
    """Floor-standing ruby filter, braced against the end of the writing bench."""
    bottom = np.array((.567,.162,-.7807))
    top = np.array((.405,.162,.713))
    axis = top-bottom
    length = np.linalg.norm(axis)
    turn = (0., atan2(hypot(*axis[:2]),axis[2]), WEST+atan2(axis[1],axis[0]))
    roll = r.body("ruby_filter",writer.point(bottom),turn,mass=1.16,friction=.83)
    film = r.material("ruby_filter","d40d19",rough=.109,style="glass",transmission=.618)
    leaf = r.material("ruby_edge","ee3949",rough=.124,style="glass",transmission=.853)
    for lo,hi,radius in ((0.,.58,.039),(.58,.81,.036),(.81,1.,.031)):
        roll.cyl((0,0,.5*(lo+hi)*length),radius,(hi-lo)*length,None)

    # Visible layers at the open end. Release tension along the last turn
    # so the loose corner stands out from the tightly wound inner layers.
    roll.lathe((0,0,0),[(.025,0.),(.0389,0.),(.0389,.79),(.029,length),
                         (.025,length),(.025,0.)],film,n=64)
    vertices,faces = [],[]
    cols = 117
    for j,t in enumerate(np.linspace(0.,1.,24)):
        edge = np.exp(-((t-.947)/.069)**2)
        for i,u in enumerate(np.linspace(0.,1.,cols)):
            a = 1.99*pi*(u-.5)+.36
            radius = .0392-.0099*max(0.,t-.525)/.475
            radius += .00043*(1.+np.sin(a*19.+5.*t))*(.5+t)
            radius += u**8*(.005+.033*edge)
            z = length*t + .004*t*np.sin(a+.14)-.062*(t*u)**18
            vertices.append((radius*np.cos(a),radius*np.sin(a),z))
            if i and j:
                k = j*cols+i
                faces.extend(((k-cols-1,k-cols,k),(k-cols-1,k,k-1)))
    roll.mesh(vertices,faces,leaf,smooth=True)


def stage(b,r):
    b.box((0,.355,.142),(.491,.498,.039),"black",.0035)
    for side in (-1,1):
        x=.176*side
        b.box((x,.318,.176),(.016,.417,.033),"steel",.00069)
        for y in np.arange(.127,.511,.064):
            bolt(b,(x,y,.193),.002, dark=True)
    ystage = r.body("writer_y",(0,.214,.204),parent=b.name,mass=4.6,
                    joint=slide((0,1,0),TRAVEL["writer_y"],28.,1.))
    ystage.box((0,0,0),(.47,.256,.019),"steel",.0046)
    for x in (-.176,.176):
        for y in (-.064,.064):
            ystage.box((x,y,-.0105),(.026,.046,.003),"anodized",.0005,collide=False)
    for y in (-.089,.089):
        ystage.box((0,y,.023),(.443,.015,.026),"stainless",.0014)
        for x in (-.199,.199):
            bolt(ystage,(x,y,.036),.0031,dark=True)
    platen = r.body("writer_x",(0,0,.047),mass=1.69,parent=ystage.name,
                    joint=slide((1,0,0),TRAVEL["writer_x"],15.,.57))
    platen.box((0,0,.002),(.293,.242,.021),"anodized",.0016)
    r.material("writer_platen","1c1c21",.54,.21,"steel")
    platen.box((0,0,.022),(.216,.206,.018),"writer_platen",.0012)
    for y in (-.089,.089):
        for x in (-.079,.079):
            platen.box((x,y,-.0095),(.041,.025,.003),"steel",.00074,collide=False)
    for s in (-1,1):
        x=s*.118
        platen.box((x,0,.014),(.014,.222,.003),"anodized",.00052,collide=False)
        platen.box((x,0,.022),(.014,.222,.014),"steel",.0011)
        for y in (-.089,-.041,.056,.091):
            bolt(platen,(x,y,.0293),.0025)
        platen.rod((-.111,s*.108,.025),(.111,s*.108,.025),.003,"chrome",collide=False)
        platen.box((s*.135,.022,.019),(.014,.039,.012),"green",.0006,collide=False)
        for dy in range(4):
            platen.box((s*.134,.011+.0061*dy,.025),(.007,.004,.0017),"ivory",.00042,collide=False)
    reticle(platen)


def reticle(platen):
    """Concentric etched guides with wafer flats on the operator's side."""
    surface=PLATEN_TOP+.000012
    theta=np.linspace(0,2*pi,129)
    vertices,faces=[],[]
    for j in range(1,10):
        radius=.011*j
        for i,(u,v) in enumerate(zip(np.cos(theta),np.sin(theta))):
            for a in (radius-.00021,radius):
                vertices.append((u*a,max(-.933 if j>4 else -1.,v)*a,surface))
            if i:
                k=len(vertices)
                faces.append((k-4,k-3,k-1,k-2))
    platen.mesh(vertices,faces,"aluminum")
    platen.box((0,0,surface),(.00018,.201,.000016),"silver",collide=False)
    platen.box((0,0,surface),(.211,.00018,.000016),"silver",collide=False)
