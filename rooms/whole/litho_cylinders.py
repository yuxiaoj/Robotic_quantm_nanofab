"""The four restrained gas bottles with perforated valve guards at 159 s."""
from math import cos, pi, sin, tau

import numpy as np

from ..decals import decal
from .litho_art import INK, PAPER, age, design, surface, text
from .litho_props import bend, bolt, ring, specks

# Offset along the wall after the last cabinet, height at crown,
# guard radius and guard height. Guard and body have different wear.
BOTTLES = (
    (.167, 1.462, .0501, .158, "922823", "522c20"),
    (.469, 1.474, .0478, .168, "287a70", "357b72"),
    (.791, 1.460, .0486, .161, "812927", "8e2d29"),
    (1.07, 1.498, .0501, .166, "72261e", "802823"),
)


@design
def cylinder_wrap():
    """Anonymized supplier stock, with the compressed gas diamond."""
    page, d = surface(567, 226)
    text(d, 182, 44, "COMPRESSED GAS", 38, INK, "bold", width=318)
    for i, row in enumerate(("HANDLE CYLINDER WITH CARE", "Contents under pressure",
                              "Secure the valve cap during storage.")):
        text(d, 19, 87+23*i, row, 17, INK, "sans", "lm")
    d.rectangle((26,170,342,182),fill="#3279aa")
    text(d,184,194,"HIGH PRESSURE    •    RETURN TO SUPPLIER",12)
    d.line((385,99,457,25,529,99,457,176,385,99),fill="#9d2021",width=7)
    d.line((417,113,489,86),fill=INK,width=18)
    d.line((469,92,500,83),fill=INK,width=7)
    return age(page,159,.151)


@design
def cylinder_tag():
    from ..artwork import code39
    page, d = surface(192,403)
    d.ellipse((84,10,108,32),fill="#3c3325")
    text(d,96,72,"SERVICE",28,INK,"bold")
    text(d,96,127,"CYLINDER",21)
    text(d,96,152,"INSPECTION",18)
    for i in range(5):
        d.line((21,201+i*17,169,201+i*17),fill="#947c60",width=2)
    code39(d,"2451",(13,325,177,376))
    return age(page,159,.101)


@design
def green_tag():
    page, d = surface(226,306)
    d.ellipse((99,8,125,32),fill=INK)
    d.polygon([(18,192),(113,89),(207,192),(113,294)],fill="#006864")
    d.line((70,199,146,181),fill=PAPER,width=15)
    text(d,113,249,"2",24,PAPER,"bold")
    text(d,113,59,"COMPRESSED GAS",18,INK,"bold",width=206)
    return age(page,160,.086)


def install(r, wall_end):
    r.material("cylinder_rust","553328", .327, .561, "steel")
    r.material("old_primer","a09073", .179, .368, "paint")
    for j,(pos,h,rad,depth,paint,cap) in enumerate(BOTTLES):
        # A pair of chained, wall-mounted brackets fixes the cylinder.
        b = r.body("gas_"+str(j+1),(.148,wall_end+pos,0.),pi/2)
        base = h-depth
        enamel = r.material(b.name+"_lacquer",paint,.219,.257,"paint")
        shell = r.material(b.name+"_guard",cap,.265,.196,"paint")
        b.cyl((0,0,(base-.067)/2),.115,base-.067,None)
        b.cyl((0,0,base-.05),.087,.046,None)
        b.cyl((0,0,(base+h-.034)/2),rad,depth+.034,None)
        profile = [(.104,0.),(.113,.006),(.115,.026),(.115,base-.151),
                   (.115,base-.128),(.1145,base-.117),(.111,base-.094),
                   (.102,base-.077),(.0875,base-.058),(.067,base-.041),
                   (.049,base-.031),(.041,base-.025),(.039,base+.016)]
        b.lathe((0.,0.,0.),[(0,.004),(.077,.01),*profile,(0.,base+.016)],enamel,n=76)
        ring(b,(0,0,base-.032),.0594,.045,.008,"cylinder_rust")
        ring(b,(0,0,base-.0196),.052,.039,.019,"brass")
        for z in (-.026,-.022,-.014,-.01):
            ring(b,(0,0,base+z),.0523,.049,.0015,"cylinder_rust")
        b.cyl((0,0,base+.039),.018,.089,"brass",.002,collide=False,n=6)
        b.cyl((0,0,base+.092),.028,.011,"charcoal",.002,collide=False,n=12)
        guard(b,shell,rad,base,depth,(.212,-1.484,-.096,.593)[j])
        upper = (.912,.891,.89,.886)[j]
        for z in (.238,upper):
            b.box((0,.1317,z),(.267,.033,.071),"steel",.0019)
            chain(b,z,(.039,.154,.054,.055)[j] if z==upper else .048)
        markings(r,b,j,base,upper,profile)
    mop(r)


def guard(b,mat,radius,z0,h,turn):
    """Hollow steel guard with two real slots. The valve is inside the openings."""
    hole = [(z,0.) for z in (0.,.008,.018,.032)]
    for z,half in ((.049,.0048),(.081,.0071)):
        gap = .0112 if z>.06 else 0.
        for sign in (-1,1):
            for phi in np.linspace(0.,pi/2,6):
                t = phi if sign==-1 else pi/2-phi
                station = (z+sign*(gap+half*cos(t)),half*sin(t)/radius)
                if not hole or abs(hole[-1][0]-station[0])>1e-9:
                    hole.append(station)
    hole.extend(((.109,0.),(.115,0.)))
    for start in (turn,turn+pi):
        vertices, faces = [], []
        n = 36
        # Staggered rings leave an obround window. Bridge the walls on
        # its inner lip so the opening has the thickness of the casting.
        for z,a in hole:
            rad = radius*np.interp(z,[0.,.008,.018,.032,.109,.115],[.826,.856,.887,1.,1.,.996])
            for t in np.linspace(start+a,start+pi-a,n):
                for thickness in (0.,.0036):
                    vertices.append(((rad-thickness)*sin(t),-(rad-thickness)*cos(t),z0+z))
        for i in range(len(hole)-1):
            for j in range(n-1):
                k=2*(i*n+j)
                for side in (0,1):
                    a = k+side
                    face = (a,a+2,a+2*n+2,a+2*n)
                    faces.append(face if side==0 else face[::-1])
            if max(hole[i][1],hole[i+1][1])>0.:
                for j in (0,n-1):
                    k = 2*(i*n+j)
                    face = (k,k+2*n,k+2*n+1,k+1)
                    faces.append(face if j==0 else face[::-1])
        b.mesh(vertices,faces,mat,True)
    # Half-dome closing the crown above the slots.
    circle = np.linspace(0.,pi/2,16)
    outer = [(.996*radius*cos(t),.115+(h-.115)*sin(t)) for t in circle]
    inner = [((.996*radius-.0036)*cos(t),.115+(h-.119)*sin(t)) for t in circle[::-1]]
    b.lathe((0,0,z0),outer+inner,mat,n=70)
    ring(b,(0,0,z0+.002),.837*radius,.745*radius,.0054,mat)


def markings(r,b,j,base,upper,profile):
    radius,height = np.array(profile).T
    def point(theta,z,extra=.00019):
        a = np.interp(z,height,radius)+extra
        return (a*sin(theta),-a*cos(theta),z)
    # Shoulder tags hang on a loop below the removable valve cap. The curved
    # stock sticker beneath them follows the changing radius of the shoulder.
    angle = (-.841,-1.201,-.188,.627)[j]
    def sticker(u,v):
        return point(angle+u*1.184,base-.087+.036*v+.012*sin(j)*u)
    decal(r,b,"litho_cylinder_wrap",sticker,cols=34,rows=11)
    for k, theta in enumerate(((-.727,-.012),(-1.43,),(-1.715,-.059),(-.307,))[j]):
        tall = (.088,.071,.064,.047)[j] if not k else .061
        wide = (.055,.038,.043,.057)[j]
        c = .018+.015*j+.064*k
        def card(u,v):
            t = .5-v
            lean = theta+(1.-t)*c*2.*(-1 if j==2 else 1)
            z = base-.039-tall*t*.718+u*.021*cos(theta-.853)
            extra = .0036+.013*(t-.63)**2+.0063*u*u
            return point(lean+u*wide/.102,z,extra)
        material = "green_tag" if j==2 and k else "cylinder_tag"
        decal(r,b,"litho_"+material,card,cols=15,rows=19)
        tag_hole = np.asarray(card(0.,.435))
        neck = base-.006-.0025*k
        # The two halves of taut string meet at the card's punched hole.
        rope = [(.048*sin(q),-.048*cos(q),neck+.0021*sin(q+theta))
                for q in np.linspace(theta+1.28,theta+tau-1.27,19)]
        bend(b,[tag_hole,*rope,tag_hole],.00108,"ivory",sides=8,steps=3)
    # Missing lacquer clustered on the shoulders and rubbed chain contact.
    for z,dz,count in ((base-.127,.032,78-22*(j==0)), (upper-.061,.047,43),(.15,.095,66)):
        specks(b,(-.068,z),(.091,dz),lambda u,v:point(u/.115,v),
               count,31+int(z*331)+j,("cylinder_rust","cylinder_rust","old_primer"),
               .00183,keep=lambda u,v,d:.018<v<base-.083)


def chain(b,z,drop):
    def point(s):
        a=max(-pi/2,min(s/.123,pi/2))
        return np.array([.123*sin(a),-.123*cos(a)+max(abs(s)-.123*pi/2,0.),
                         z-drop*(1-(s/.311)**2)])
    for side in (-1,1):
        bolt(b,(side*.115,.115,z),.0068,front=True)
    grid=np.linspace(-.301,.301,99)
    arc=np.r_[0.,np.linalg.norm(np.diff([point(s) for s in grid],axis=0),axis=1).cumsum()]
    stations=np.interp(np.linspace(0.,arc[-1],round(arc[-1]/.0236)+1),arc,grid)
    for i,s in enumerate(stations):
        center=point(s)
        axis=point(s+.002)-point(s-.002)
        axis/=np.linalg.norm(axis)
        vertical=np.array((0.,0.,1.))-axis*axis[2]
        vertical/=np.linalg.norm(vertical)
        phi=.3+pi/2*(i%2)+.14*cos(i*2.31)
        across=cos(phi)*vertical+sin(phi)*np.cross(axis,vertical)
        path=[center+.015*axis*cos(a)+.0063*across*sin(a) for a in np.linspace(0,tau,13)]
        bend(b,path,.00186,"stainless",8,steps=2)


def mop(r):
    b = r.body("spill_brush",(.068,5.086,.00015),mass=.697)
    b.box((0,0,.025),(.061,.228,.05),"warm_grey",.0062)
    b.box((0,0,.053),(.059,.223,.012),"cap_white",.0043)
    a,delta = np.array([0.,0.,.059]),np.array([-.052,.108,1.242])
    for t,u,rad,col in ((0.,.018,.018,"plastic"),(.013,.543,.011,"white"),
                        (.532,.974,.011,"ultramarine"),(.951,.981,.012,"white"),
                        (.98,1.,.012,"ultramarine")):
        b.rod(a+t*delta,a+u*delta,rad,col)
    b.sphere(a+delta,.012,"ultramarine",collide=False)


def finish(materials):
    """Paint laid down over old coats, with exposed primer and oxidized steel."""
    for j in range(4):
        for guard in (False, True):
            mat = materials[f"gas_{j+1}_" + ("guard" if guard else "lacquer")]
            nodes,link = mat.node_tree.nodes,mat.node_tree.links.new
            inputs = nodes["Principled BSDF"].inputs
            coords = nodes["Texture Coordinate"].outputs["Object"]
            # Long, irregular scrapes run parallel to the bottle axis.
            scaling = nodes.new("ShaderNodeVectorMath")
            scaling.operation = "MULTIPLY_ADD"
            scaling.location = (-964,-48)
            scaling.inputs[1].default_value = (1.,1.,.529 if guard else .329)
            scaling.inputs[2].default_value = (.518*j,.034,.183*j)
            link(coords,scaling.inputs[0])
            noise = nodes["Noise Texture.001"]
            noise.inputs["Scale"].default_value = 147. if guard else 103.
            noise.inputs["Roughness"].default_value = .632
            noise.inputs["Distortion"].default_value = .515
            link(scaling.outputs[0],noise.inputs["Vector"])
            grain = noise.outputs["Fac"]
            paint = inputs["Base Color"].links[0].from_node
            link(grain,paint.inputs[0])
            shape = paint.color_ramp.elements
            limit = (.617,.686,.629,.647)[j] if guard else (.712,.721,.684,.673)[j]
            shape[1].position = limit-.031
            shape.new(limit-.013).color = tuple(mat.diffuse_color)
            shape.new(limit).color = (.327,.197,.086,1.) if guard else (.092,.048,.021,1.)
            shape.new(limit+.017).color = (.058,.016,.004,1.)
            loss = nodes.new("ShaderNodeMapRange")
            loss.location = (-251,-439)
            loss.inputs["From Min"].default_value = limit-.018
            loss.inputs["From Max"].default_value = limit+.006
            link(grain,loss.inputs[0])
            # The boundaries of a chip stand proud of its oxidized floor.
            chip = nodes.new("ShaderNodeBump")
            chip.location = (25,-417)
            chip.invert = True
            chip.inputs["Distance"].default_value = .00062
            micro = nodes["Bump"]
            micro.inputs["Distance"].default_value = .000088
            link(micro.outputs[0],chip.inputs["Normal"])
            link(loss.outputs[0],chip.inputs["Height"])
            link(chip.outputs[0],inputs["Normal"])
            gloss = nodes["Map Range"]
            gloss.inputs["From Min"].default_value = 0.
            gloss.inputs["From Max"].default_value = 1.
            gloss.inputs["To Min"].default_value = (.163,.206,.146,.228)[j] if guard else (.231,.267,.205,.243)[j]
            gloss.inputs["To Max"].default_value = .528
            link(loss.outputs[0],gloss.inputs[0])
