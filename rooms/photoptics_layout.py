"""Equipment around the two working ray paths in the Newport photos.

The laser-side bases were located from the apparent pitch of the tapped
rows in IMG_2165. The reverse view of the cryostat end in IMG_2173 helps
resolve the tall posts hidden behind the optics in IMG_2167.
"""
from math import cos,pi,radians,sin

from .fabrication_props import ring
from .optical_equipment import head
from .optical_trim import flutes, inventory, scale
from .photoptics_mounts import holder
from .photoptics_sources import fixed_optic
from .props import BACK,FRONT


def _optic(r,n,kind,x,y,yaw,foot,name=None):
    # Unbolted tools and stands have independent free joints.
    loose = foot is None
    z = .0254 if .423<x<.724 else 0.
    b = r.body(name or kind+"_"+str(n),(x,y,z),radians(yaw),mass=.191 if loose else 0)
    height = .14-z
    offset = {"empty":.044,"mirror":.021,"plate":.031,"tip":.016,
              "LED":.027,"tube":.021,"iris":.018,"splitter":.025,"lens":.016}[kind]
    holder(b,height-offset,locked=not loose,foot=None if loose else radians(foot-yaw))
    at = (0,0,height)
    if kind=="empty":
        ring(b,(0,0,height-.044),.0073,.005,.00044,"oxide")
        b.cyl((0,0,height-.04393),.005,.00008,"black",collide=False)
    elif kind=="mirror":
        fixed_optic(b,(0,-.010,height),FRONT)
    elif kind=="splitter":
        b.box((0,0,height-.018),(.041,.041,.015),"black_al",.0013)
        b.box(at,(.020,.020,.020),"waveplate_glass",.00041)
        b.box(at,(.027,.00017,.0185),"pbs_coating",rot=.785,collide=False)
        for x in (-.016,.016):
            head(b,(x,-.016,height-.01),.0024)
    elif kind=="plate":
        b.cyl(at,.031,.012,None,rot=FRONT)
        ring(b,at,.031,.0126,.012,"black_al",FRONT,88)
        scale(b,(0,-.00606,height),.0298,0,2*pi,144,"brightprint",FRONT,every=6)
        b.cyl(at,.0126,.006,"waveplate_glass",rot=FRONT,collide=False,n=64)
        ring(b,(0,-.0084,height),.019,.0125,.0076,"anodized",FRONT)
        for j in range(12):
            a = j*pi/6
            b.text(str(30*j),(.0228*cos(a),-.00609,height+.0228*sin(a)),
                   .00197,"brightprint",(pi/2,pi/2-a,0))
    elif kind=="LED":
        b.cyl(at,.026,.058,None,rot=FRONT)
        b.cyl((0,-.036,height),.0147,.052,None,rot=FRONT)
        b.cyl((0,.006,height),.020,.04,"cryo_red",.0009,BACK,False,n=64)
        for j in range(18):
            a = pi*j/9
            b.box((.021*sin(a),.013,height+.021*cos(a)),(.003,.043,.009),
                  "cryo_red",.00058,rot=(0,a,0),collide=False)
        b.cyl((0,-.017,height),.0264,.018,"black_al",.001,FRONT,False)
        b.lathe((0,-.024,height),[(.009,0),(.016,0),(.016,.013),(.0145,.014),
                (.0145,.044),(.0135,.045),(.010,.045),(.009,.041)],"black_al",FRONT,n=64)
        b.cyl((0,-.06,height),.010,.001,"optic",.00024,FRONT,False)
        for j,char in enumerate("THORLABS"):
            a = (j-3.5)*.17
            b.text(char,(.02648*sin(a),-.015,height+.02648*cos(a)),.0051,
                   "brightprint",(0,a,0),font="bold")
        b.text("LED",(0,-.020,height+.0265),.00298,"label")
    elif kind=="tip":
        b.cyl((0,0,height-.012),.0046,.008,"black_al",.00036)
        b.cyl(at,.009,.008,"anodized",.00049,FRONT)
        b.cyl((0,-.004,height),.0076,.0009,"copper",.00025,FRONT,False)
        b.cyl((0,-.00447,height),.0012,.000055,"black",rot=FRONT,collide=False)
    else:
        radius = offset
        length = {"iris":.008,"lens":.0095,"tube":.043}[kind]
        b.cyl(at,radius,length,None,rot=FRONT)
        inner = .003 if kind=="iris" else .0115
        ring(b,at,radius,inner,length,"black_al",FRONT,56)
        ring(b,(0,-length*.48,height),.0141,inner,.0014,"oxide",FRONT,48)
        if kind=="iris":
            b.rod((.012,0,height+.01),(.021,0,height+.019),.001,"silver",False)
            b.sphere((.021,0,height+.019),.0028,"chrome",collide=False)
        else:
            finish = "optic" if n%3==2 else "waveplate_glass"
            b.cyl(at,.01155,.0034,finish,.00043,FRONT,False,n=48)
            if kind=="tube":
                b.text("THORLABS",(0,0,height+radius+.00004),.00354,"brightprint",
                       rot=pi/2,font="bold")
    return b


def _delay_line(r):
    """Long split carriage, end motor and travelling retroreflector."""
    rail = r.body("delay_line",(2.081,.166,0),pi)
    rail.box((0,0,.017),(.353,.089,.034),"silver",.0022)
    rail.box((0,0,.034),(.306,.068,.002),"black_al",.0009,collide=False)
    for y in (-.033,.033):
        rail.rod((-.158,y,.036),(.158,y,.036),.0034,"post_chrome",False)
    for x in (-.17,.17):
        for y in (-.029,.029):
            head(rail,(x,y,.0344),.0047)
    rail.cyl((-.201,0,.022),.021,.058,"black_al",.0015,(0,pi/2,0))
    rail.cyl((-.232,0,.022),.018,.009,"post_chrome",.00041,(0,pi/2,0))
    cart = r.body("delay_cart",(.048,0,.036),parent=rail.name,mass=.529,
                  joint=dict(type="slide",axis=(1,0,0),range=(-.136,.05),
                             damping=12.,frictionloss=2.37))
    cart.box((0,0,.008),(.084,.084,.016),"silver",.002)
    cart.cyl((0,0,.053),.011,.074,"black_al",.00091)
    cart.cyl((0,0,.101),.021,.046,"anodized",.00091,(0,pi/2,0))
    cart.cyl((-.0231,0,.101),.013,.00028,"optic",rot=(0,pi/2,0),collide=False)
    for y in (-.026,.026):
        for x in (-.026,.026):
            head(cart,(x,y,.0164),.00371)
    inventory(rail,(-.073,-.04452,.017),"LS  150",.044,rot=FRONT)


def _lamp(r):
    b = r.body("fiber_lamp",(.561,.661,.0254),pi/2,mass=2.64)
    b.box((0,0,.078),(.174,.241,.156),"ivory",.0052)
    b.box((0,-.121,.078),(.172,.005,.15),"anodized",.003,collide=False)
    b.box((0,0,.181),(.022,.134,.012),"black",.0053)
    for y in (-.062,.062):
        b.box((0,y,.167),(.022,.011,.022),"plastic",.003)
    for s in (-1,1):
        for j in range(3):
            x = s*(.038+.012*j)
            b.box((x,.012,.156),(.005,.118,.0021),"ivory",.001,collide=False)
            b.box((x+.001,.012,.157),(.0017,.101,.00025),"black",collide=False)
    b.box((-.048,-.087,.156),(.059,.043,.00047),"paper",collide=False)
    b.text("DOLAN-JENNER",(-.048,-.080,.15627),.00486,"carbon",font="bold")
    b.text("MODEL  150",(-.048,-.089,.15627),.00443,"carbon")
    flutes(b,(.033,-.135,.094),.017,.019,"plastic",FRONT,teeth=40)
    ring(b,(-.035,-.131,.063),.018,.008,.017,"post_chrome",FRONT)
    b.text("FIBER-LITE",(-.026,-.1236,.118),.00781,"brightprint",FRONT,font="bold")
    b.box((.036,.12,.041),(.033,.003,.021),"black",.001,collide=False)
    # The gooseneck terminates in a post-mounted illumination lens.
    r.material("lamp_glass","ffeeb4",.31,.085,"flat",emission=2.2)
    r.powered["lamp_glass"] = ("lamp_input","lamp_guide")
    lens = r.bodies["inspection_lens"]
    lens.cyl((0,.0208,.14),.0125,.006,"anodized",.0009,BACK,False)
    lens.cyl((0,.025,.14),.0054,.003,"silver",.00017,BACK,False,n=12)
    lens.cyl((0,.003,.14),.006,.002,"lamp_glass",rot=FRONT,collide=False)


def equipment(r):
    _delay_line(r)
    # Kind, x, y, optical-axis yaw, clamp direction. Null denotes a loose post.
    laser = [
        ("iris",2.108,-.060,158,180),("tube",1.908,-.071,196,140),
        ("mirror",1.789,-.087,211,-21),("lens",1.737,-.092,169,None),
        ("iris",1.676,-.034,149,165),("mirror",1.660,-.155,178,99),
        ("mirror",1.595,-.109,198,70),("mirror",1.519,-.144,225,179),
        ("plate",1.817,.274,156,14),("iris",1.794,.211,163,None),
        ("mirror",1.785,.152,28,16),("lens",1.772,.059,74,35),
        ("tube",1.719,.240,88,58),("mirror",1.707,.166,142,161),
        ("lens",1.705,.066,159,None),("mirror",1.642,.126,204,249),
        ("plate",1.581,.417,160,20),("iris",1.576,.271,191,212),
        ("mirror",1.553,.109,201,-86),("empty",1.511,.159,135,None),
        ("mirror",1.478,.048,51,174),("mirror",1.471,.254,47,122),
        ("splitter",1.509,.384,89,71),("tube",1.410,.388,-24,264),
        ("mirror",1.387,.258,192,62),("mirror",1.355,.188,66,148),
        ("lens",1.434,.187,82,None),("iris",1.38,.110,7,-23),
        ("mirror",1.314,.132,223,197),("plate",1.303,.024,182,263),
        ("empty",1.374,.024,16,None),("mirror",1.349,-.079,195,48),
        ("LED",1.389,-.173,89,181),("mirror",1.237,.010,211,71),
        ("tube",1.139,.015,137,98),("mirror",1.049,.018,201,58),
        ("mirror",1.183,.157,52,-39),("mirror",1.232,.205,215,153),
        ("lens",1.09,.186,192,1),("empty",.989,.186,17,None),
        ("tip",1.154,.426,-42,175),("mirror",.838,.031,220,61),
        ("iris",.833,.425,62,None),("mirror",.793,.157,48,88),
        ("mirror",2.418,-.034,231,42),("tube",2.607,.089,190,-34),
        ("lens",2.583,.244,180,96),("mirror",2.463,.263,229,143),
        ("lens",2.801,.315,0,None),("mirror",2.88,.228,142,165)]
    chamber = [
        ("mirror",-.534,-.064,67,230),("tip",-.481,-.118,17,None),
        ("lens",-.447,-.026,63,101),("mirror",-.459,.096,46,77),
        ("empty",-.443,.254,137,None),("mirror",-.46,.342,138,-81),
        ("tube",-.434,.421,43,130),("mirror",-.403,.538,213,225),
        ("lens",-.453,.592,54,86),("mirror",-.38,.696,73,187),
        ("tip",-.256,.038,135,None),("iris",-.229,.164,179,185),
        ("LED",-.221,.226,91,178),("mirror",-.126,.247,-31,97),
        ("lens",-.139,.11,72,178),("mirror",-.062,.152,35,70),
        ("splitter",-.26,.441,0,179),("lens",-.153,.44,89,None),
        ("mirror",-.045,.448,135,273),("tube",.061,.439,187,28),
        ("mirror",.138,.498,31,142),("mirror",.268,.419,136,47),
        ("lens",.234,.572,12,None),("tube",.349,.519,4,93,"inspection_lens"),
        ("lens",.254,.654,-6,164),("mirror",.081,.61,191,27),
        ("plate",-.063,.553,4,156),("mirror",-.181,.591,17,-31),
        ("empty",-.211,.663,-166,None),("mirror",-.306,.588,57,206),
        ("tube",-.248,.744,-24,173),("mirror",-.082,.698,111,99),
        ("lens",.032,.737,-37,85),("mirror",.138,.744,36,205),
        ("empty",.377,.097,63,None),("mirror",.356,.193,161,269),
        ("lens",.361,.282,45,None),("mirror",.518,.427,134,166)]
    for i,item in enumerate(laser+chamber):
        _optic(r,i,*item)
    _lamp(r)
