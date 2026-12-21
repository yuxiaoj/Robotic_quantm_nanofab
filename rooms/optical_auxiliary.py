"""Auxiliary apparatus and mechanical parts stored around the optical trains."""
from math import cos, exp, pi, sin

import numpy as np

from .fabrication_props import marker, ring, shipping_box
from .optical_equipment import _fan, _knob, _lcd, head, inventory
from .optical_trim import flutes, rounded, scale, sticker, write
from .props import BACK, FRONT


def _retroreflector(r, pos, yaw):
    """Parked optical delay stage with a protected pair of 45° folding mirrors."""
    b = r.body("retro_stage",pos,yaw,mass=2.64)
    b.box((0,0,.005),(.272,.138,.01),"silver",.004)
    b.box((0,0,.021),(.247,.101,.024),"anodized",.003)
    for side in (-1,1):
        for x in (-.101,-.076,-.051,.068,.093):
            b.cyl((x,side*.058,.01025),.0038,.0005,"black",collide=False,n=16)
        b.rod((-.107,side*.039,.036),(.109,side*.039,.036),.0065,"chrome",False)
        b.box((side*.116,0,.033),(.013,.098,.032),"steel",.0015,collide=False)
    b.rod((-.101,0,.036),(.102,0,.036),.004,"brass",False)
    b.box((.024,0,.048),(.083,.107,.027),"anodized",.003)
    for side in (-1,1):
        for x in (.003,.045):
            head(b,(x,side*.043,.0615),.003)
    b.cyl((.024,0,.073),.019,.024,"silver",.001)
    b.box((.024,0,.127),(.054,.091,.089),"black",.002)
    # Lens tubes and the protective cover rotate with the whole unit.
    rot=(0,pi/2,0)
    for side in (-1,1):
        ring(b,(.054,.020*side,.131),.016,.0127,.011,"anodized",rot,segments=32)
        b.cyl((.052,.020*side,.131),.0126,.001,"optic",rot=rot,collide=False)
    b.box((-.137,0,.031),(.043,.043,.037),"charcoal",.002)
    b.cyl((-.151,-.031,.031),.007,.019,"silver",.0004,FRONT,False)
    b.cyl((-.151,-.047,.031),.005,.016,"black",.0004,FRONT,False)
    b.box((-.075,-.05,.041),(.072,.005,.002),"white",collide=False)
    for i in range(64):
        length=.0048 if i%5==0 else .0025
        b.box((-.106+i*.001,-.0475-length*.5,.0421),(.00016,length,.0001),"charcoal",collide=False)
    b.box((0,-.0506,.020),(.089,.00026,.014),"laser_red",collide=False)
    b.text("MTS     150     /   METRIC",(0,-.0508,.020),.0039,"label",FRONT,font="bold")
    inventory(b,(.024,0,.1717),"01-185",.044)


def _supplies(r, pos):
    """Movable water circulator beneath the table, feeding the laser above."""
    b = r.body("table_chiller",pos,mass=29.)
    r.material("cooling_alarm", "#501819", rough=.24, style="flat")
    b.box((0,0,.247),(.403,.611,.494),None)
    for x in (-.156,.156):
        for y in (-.24,.24):
            b.cyl((x,y,.013),.025,.026,"rubber",.004,collide=False)
    b.box((0,0,.26),(.392,.606,.467),"oxide",.007,collide=False)
    b.box((0,-.300,.254),(.398,.012,.459),"panel",.005,collide=False)
    b.box((.021,-.306,.437),(.342,.004,.082),"navy",.002,collide=False)
    _lcd(b, (.001,-.309,.434),.069,.034,"lcdbg",("19.4", "SET    19.5"))
    b.text("COOLANT",(-.089,-.3083,.456),.009,"label",FRONT,font="bold")
    b.text("CIRCULATOR",(-.086,-.3083,.440),.0066,"label",FRONT)
    for x in (.076,.095):
        for z in (.420,.437,.454):
            b.cyl((x,-.309,z),.0054,.005,"cream",.001,FRONT,False)
    _knob(b,.15,-.306,.432,.021)
    for side in (-1,1):
        _fan(b,side*.098,.304,.213,.079)
        for z in (.047,.377,.469):
            head(b,(side*.188,-.306,z),.0037,FRONT)
        for i in range(23):
            b.box((side*.075,-.30594,.075+i*.012),(.134,.002,.004),
                  "charcoal",.00074,collide=False)
    if r.name=="montana":
        for z in (.268,.338):
            b.cyl((-.174,-.317,z),.017,.026,"brass",.0008,FRONT,False,n=6)
            b.cyl((-.174,-.335,z),.009,.024,"rubber",.001,FRONT,False)
    mark = .388 if r.name=="montana" else .383
    b.box((-.173,-.307,mark),(.038,.00053,.013),"paper",collide=False)
    b.text("RETURN",(-.173,-.30736,mark),.0041,"black",FRONT,font="bold")
    _circulator_details(b)


def _circulator_details(b):
    """Pressed intake louvers, reservoir gauge and the thermostat controls."""
    b.text("RECIRCULATING CHILLER",(.001,-.3082,.467),.0042,"label",FRONT,font="bold")
    b.text("TEMPERATURE     °C",(.001,-.3082,.403),.0037,"label",FRONT)
    scale(b,(.15,-.3082,.432),.024,-.76*pi,.76*pi,31,"label",FRONT)
    b.text("ADJUST",(.15,-.3082,.408),.0034,"label",FRONT)
    for j,keys in enumerate((("−","SET","+"),("↓","OK","↑"))):
        for i,value in enumerate(keys):
            b.text(value,(.076+j*.019,-.31156,.420+i*.017),.0031,"charcoal",FRONT,font="bold")
    for i,label in enumerate(("RUN","PUMP","ALARM")):
        x = -.117+.028*i
        b.cyl((x,-.3084,.418),.0029,.0017,"black",.00044,FRONT,False)
        b.sphere((x,-.309,.418),.00175,"ledgreen" if i<2 else "cooling_alarm",collide=False)
        b.text(label,(x,-.3082,.407),.0032,"label",FRONT)
    b.box((-.174,-.307,.432),(.031,.005,.042),"black",.002,collide=False)
    b.box((-.174,-.311,.432),(.024,.007,.033),"laser_red",.0013,rot=(-.16,0,0),collide=False)
    b.text("I\nO",(-.174,-.31459,.432),.006,"label",(pi/2-.16,0,0))
    b.text("POWER",(-.174,-.3062,.403),.0037,"black",FRONT,font="bold")

    for side in (-1,1):
        for i in range(23):
            b.box((side*.075,-.3076,.079+i*.012),(.138,.0026,.0074),
                  "panel",.0012,rot=(-.49,0,0),collide=False)
        # Removable casing, captive screws and a recessed carrying handle.
        outer = (pi/2,0,side*pi/2)
        for z in (.048,.462):
            for y in (-.272,.104,.266):
                head(b,(side*.196,y,z),.0033,outer)
        rounded(b,(side*.1963,-.033,.395),(.117,.049,.0011),.007,"charcoal",outer)
        rounded(b,(side*.19695,-.033,.395),(.104,.035,.0006),.006,"rubber",outer)
        b.box((side*.198,-.033,.407),(.006,.104,.011),"black",.0024,collide=False)
    inventory(b,(.039,-.3062,.372),"22-649",.075,rot=FRONT)
    b.box((-.173,-.307,.306),(.037,.0005,.012),"paper",rot=(0,-.037,0),collide=False)
    b.text("SUPPLY",(-.173,-.30732,.306),.004,"black",(pi/2,-.037,0),font="bold")
    rounded(b,(-.174,-.3067,.146),(.026,.126,.002),.005,"anodized",FRONT)
    rounded(b,(-.17,-.308,.146),(.010,.106,.001),.004,"ivory",FRONT)
    b.box((-.17,-.3086,.131),(.009,.0017,.073),"coolant",.00075,collide=False)
    rounded(b,(-.17,-.310,.146),(.012,.109,.001),.004,"bezel_lens",FRONT)
    for i,z in enumerate(np.linspace(.098,.195,11)):
        b.box((-.180,-.30778,z),(.007 if i%5==0 else .004,.0001,.00084),"paper",collide=False)
    b.text("LEVEL",(-.174,-.30615,.216),.0039,"black",FRONT,font="bold")


def _parts(r, name, pos, angle):
    """Lidded six-bin SM1 thread adapter organizer."""
    b = r.body(name, pos, angle, mass=.273)
    b.box((0,0,.027),(.201,.124,.054),None)
    for z in (.0015,.052):
        b.box((0,0,z),(.2,.123,.003),"acrylic",.001,collide=False)
    for x in (-.098,-.032,.032,.098):
        b.box((x,0,.027),(.002,.122,.046),"acrylic",.0009,collide=False)
    for y in (-.061,0,.061):
        b.box((0,y,.026),(.20,.002,.047),"acrylic",.0009,collide=False)
    for i in range(3):
        for j in range(2):
            x=.066*(i-1)+(.007 if j else -.003)
            y=.059*(j-.5)-.002*i
            h=.013+.0067*i+.0059*j
            ring(b,(x,y,h/2+.0033), .022,.013,h, "silver" if i==0 else "black")
            for k in range(4):
                ring(b,(x,y,h+.0056+.00075*k),.0145,.013,.00073,"anodized" if k%2 else "black")
    for x in (-.068,.068):
        b.box((x,-.062,.038),(.029,.004,.022),"navy",.0012,collide=False)
    b.box((.030,-.023,.0537),(.11,.023,.0003),"tape",rot=-.124,collide=False)
    b.text("SM1   ext  / int",(.03,-.023,.054),.0068,"black",rot=-.124,font="hand")


def _sensor_hood(r, b):
    """DE-9 panel receptacle and removable sensor plug with captive screws."""
    rounded(b,(0,.070,.021),(.033,.013,.003),.002,"steel",BACK,.00053)
    rounded(b,(0,.0715,.021),(.016,.0082,.0006),.002,"gasket",BACK)
    p = r.body("sensor_plug",(0,.113,.021),parent=b.name,mass=.022,
               terminal=("meter_link","start"))
    p.box((0,-.0295,0),(.033,.024,.018),None)
    for z in (-.0047,.0047):
        rounded(p,(0,-.0295,z),(.034,.025,.0092),.0041,"plastic",bevel=.001)
    rounded(p,(0,-.0419,0),(.0178,.0093,.00072),.0023,"steel",FRONT)
    rounded(p,(0,-.04228,0),(.0168,.0084,.00044),.0019,"gasket",FRONT)
    for row, count in enumerate((5,4)):
        z = (.5-row)*.00284
        for i in range(count):
            x = (i-(count-1)/2)*.00274
            p.cyl((x,-.0435,z),.00048,.0024,"brass",.00019,FRONT,False,n=16)
            ring(b,(x,.0718,.021+z),.00076,.00053,.00024,"brass",BACK,segments=16)
    for s in (-1,1):
        x = s*.0125
        b.cyl((x,.071,.021),.0027,.002,"silver",rot=BACK,collide=False,n=6)
        p.cyl((x,-.028,0),.0019,.030,"silver",rot=BACK,collide=False)
        flutes(p,(x,-.014,0),.0031,.010,"oxide",BACK,teeth=14)
        head(p,(x,-.0089,0),.00134,BACK)
    p.cyl((0,-.009,0),.0046,.018,"black",rot=BACK)
    for j in range(5):
        p.cyl((0,-.015+j*.003,0),.006-.00027*j,.0019,"rubber",.00034,BACK,False)
    for x in (-.009,.009):
        head(p,(x,-.038,.0093),.00165)
    sticker(p,(-.0009,-.0272,.00948),.025,.010,"thermal",rot=-.071)
    port = "PD" if r.name == "montana" else "MS-FC"
    write(p,port,(-.0013,-.0269,.00956),.0038,-.044,mat="navy")


def _coupler(r, pos, yaw):
    """Portable power meter with a DE-9 sensor hood and captive jackscrews."""
    b = r.body("diode_meter",pos,yaw,mass=.323)
    b.box((0,0,.019),(.121,.139,.038),None)
    for z,w,d,h,corner,finish in ((.0071,.120,.138,.0142,.013,"maroon"),
                                  (.0146,.119,.137,.003,.012,"rubber"),
                                  (.0260,.121,.139,.022,.013,"maroon"),
                                  (.0372,.115,.133,.0017,.011,"bezel_silver"),
                                  (.0381,.102,.119,.0007,.006,"meter_face")):
        rounded(b,(0,0,z),(w,d,h),corner,finish,bevel=min(.003,h*.22))
    b.text("THORLABS",(-.027,.053,.03854),.0043,"label",font="bold")
    b.text("PM100D",(.035,.053,.03854),.0035,"label",font="bold")
    rounded(b,(0,.021,.03852),(.086,.051,.00017),.0026,"meter_lcd")
    rounded(b,(0,.021,.03892),(.090,.055,.0004),.0032,"bezel_lens",bevel=.00014)
    # LCD ink and quiet annunciators behind the protective lens.
    z = .03867
    b.text("METER λ",(-.038,.040,z),.00335,"carbon",align="LEFT",font="mono",live=True)
    b.text("METER POWER",(0,.024,z),.0064,"carbon",font="mono",live=True)
    b.text("METER MODE",(-.038,.001,z),.0034,"carbon",align="LEFT",font="mono",live=True)
    b.text("AUTO",(.038,.001,z),.0031,"carbon",align="RIGHT",font="bold")
    for y in (.0355,.0055):
        b.box((0,y,z),(.079,.00036,.000024),"carbon",collide=False)
    for j in range(21):
        x = .00368*(j-10)
        size = .00185 if j%5==0 else .00094
        b.box((x,.009+size/2,z),(.00034,size,.000022),"carbon",collide=False)
    b.text("Meter bar",(-.037,.0136,z),.0038,"carbon",align="LEFT",font="mono",live=True)
    b.box((.032,.040,z-.000023),(.009,.004,.000024),"carbon",collide=False)
    b.box((.037,.040,z-.000023),(.001,.002,.000024),"carbon",collide=False)
    for i in range(3):
        b.box((.0293+i*.0026,.040,z),(.00043,.003,.000025),"meter_lcd",collide=False)
    b.text("λ   •   AVG",(.004,.040,z),.0029,"carbon")
    for row,legends in enumerate((("MENU","RANGE","λ"),("HOLD","MAX","REF"),("ZERO","ESC","✓"))):
        for i,key in enumerate(legends):
            x,y = -.036+i*.018,-.018-row*.0148
            rounded(b,(x,y,.03854),(.0161,.0104,.00062),.0043,"rubber",bevel=.00022)
            rounded(b,(x,y,.0395),(.0148,.0091,.0034),.0037,"meter_key",bevel=.00085)
            b.text(key,(x,y,.04127),.0022 if len(key)>1 else .0041,"carbon",font="bold")
    flutes(b,(.029,-.032,.0419),.0139,.0089,"gasket",teeth=46)
    ring(b,(.029,-.032,.0458),.0127,.0114,.0014,"bezel_silver")
    b.cyl((.029,-.032,.046),.0113,.0024,"meter_face",.0011,collide=False)
    b.text("ENTER",(.029,-.032,.04729),.0026,"label")
    b.text("PUSH    /    TURN",(.029,-.0523,.03857),.0024)
    for x,symbol in ((.019,"–"),(.039,"+")):
        b.text(symbol,(x,-.012,.03859),.0036)
    scale(b,(.029,-.032,.03853),.0175,.25,pi-.25,16,"label",every=4)
    _sensor_hood(r,b)
    for s in (-1,1):
        head(b,(s*.047,-.0691,.023),.00172,FRONT)
    for x,label in ((-.029,"USB"),(.006,"OUT"),(.030,"DC IN")):
        b.text(label,(x,-.06962,.0318),.0026,"label",FRONT)
        if label=="USB":
            rounded(b,(x,-.0698,.023),(.008,.0045,.0014),.00091,"steel",FRONT)
            rounded(b,(x,-.07054,.023),(.0065,.0032,.00031),.00073,"gasket",FRONT)
        else:
            ring(b,(x,-.070,.023),.0046,.0035,.0016,"steel",FRONT)
            b.cyl((x,-.06965,.023),.0038,.00042,"gasket",rot=FRONT,collide=False)
            if label=="DC IN":
                b.cyl((x,-.0701,.023),.00095,.00055,"brass",.00022,FRONT,False)


def _cage_store(r, pos, yaw):
    """Spare 30 mm four-rod cage lying on its square plates."""
    b = r.body("spare_cage",pos,yaw,mass=.268)
    for y in (-.015,.015):
        for z in (.006,.036):
            b.rod((-.109,y,z),(.109,y,z),.003,"silver",False)
    for i,x in enumerate((-.101,-.005,.098)):
        b.box((x,0,.021),(.011,.042,.042),None)
        for z in (.0042,.0378):
            b.box((x,0,z),(.011,.042,.0084),"anodized",.0015,collide=False)
        for y in (-.0168,.0168):
            b.box((x,y,.021),(.011,.0084,.026),"anodized",.001,collide=False)
            head(b,(x,y,.0424),.0025)
        ring(b,(x,0,.021),.018,.0127,.014,"black",(0,pi/2,0))
        if i==1:
            b.cyl((x,0,.021),.01268,.0046,"glass",.00052,(0,pi/2,0),False)
    b.box((0,0,.021),(.214,.036,.034),None)


def _capped_lens(r,name,pos,angle,size):
    b = r.body(name,pos,angle,mass=.244)
    b.box((0,0,.010),(.041,.041,.020),None)
    b.cyl((0,0,size/2+.008),.030,size-.015,None)
    b.cyl((0,0,.012),.030,.024,"black",.0027,collide=False)
    ring(b,(0,0,size/2+.01),.032,.030,size-.023,"acrylic")
    b.cyl((0,0,size-.001),.031,.002,"acrylic",.00095,collide=False)
    for z,h,radius,colour in ((.032,.015,.018,"steel"),(.053,.034,.022,"silver"),
                              (.073,.010,.014,"black"),(.064,.003,.023,"laser_red")):
        b.cyl((0,0,z),radius,h,colour,.0009,collide=False,n=44)
    b.cyl((0,0,.078),.009,.001,"optic",collide=False)
    b.text("20x", (0,-.02215,.056),.0044,"black",FRONT,font="bold")


def _cold_rack(r):
    """Red service head on a two-tier utility trolley beside the cryostat."""
    from .optical_vacuum import pump_leads, turbopump

    b = r.body("accessory_cart",(5.289,.488,r.floor),-pi/2,mass=8.2,friction=.32)
    for x in (-.326,.326):
        for y in (-.191,.191):
            b.sphere((x,y,.042),.042,None)
            b.cyl((x,y,.054),.021,.042,"steel",collide=False)
            b.cyl((x,y,.041),.041,.027,"rubber",.003,(0,pi/2,0),False)
            b.cyl((x,y,.474),.013,.798,"silver",.001)
    for z in (.153,.535,.856):
        b.box((0,0,z),(.693,.423,.035),"anodized",.003)
        b.box((0,0,z+.0173),(.68,.413,.001),"rubber",.0004,collide=False)
        for x in (-.326,.326):
            for y in (-.191,.191):
                b.cyl((x,y,z-.029),.0168,.036,"oxide",.0024,collide=False)
                head(b,(x,1.111*y,z),.0049,FRONT)
    for x in (-.326,.326):
        for y in (-.191,.191):
            b.cyl((x,y,.875),.0138,.0038,"black",.00095,collide=False)
            for s in (-1,1):
                b.box((x+s*.0155,y,.059),(.003,.031,.044),"steel",.0012,collide=False)
                head(b,(x+s*.017,y,.042),.0047,(0,pi/2,0))
    shipping_box(r,"service_set",b.point((.02,.012,.1705)),(.465,.27,.213),"SERVICE",-1.655)
    shipping_box(r,"spare_valves",b.point((-.134,-.006,.5525)),(.242,.219,.142),"SPARES",-1.66)
    a = r.body("vacuum_gauge",b.point((-.108,.012,.8735)),-1.426,mass=6.4)
    turbopump(a)
    pump_leads(r,a)


def _blackout_cloth(r, pos, angle):
    """A folded optical blackout sheet, carried as one soft-edged rigid prop."""
    b = r.body("blackout_cloth",pos,angle,mass=.284,friction=.85)
    b.box((0,0,.005),(.451,.273,.010),None)
    b.box((-.013,.003,.020),(.393,.214,.025),None,rot=.081)
    b.box((.012,.029,.044),(.254,.038,.029),None,rot=-.311)
    r.material("blackout", "#201f21", rough=.553, style="cloth")
    # Several local ridges run out into the folds instead of repeating
    # across the whole sheet. Keep the rolled hem wider than the top layer.
    size = 57
    grid = np.linspace(-1.,1.,size)
    layers = []
    for lap in range(2):
        verts = []
        for v in grid:
            for u in grid:
                x = .219*u + .009*sin(4*v+u) + .006*sin(9*v-3*u)
                y = .129*v + .013*sin(5*u-v) + .004*sin(11*u)
                z = .013 - .007*max(abs(u),abs(v)) + .003*cos(5*v+u)
                if lap:
                    x += .011*v - .014*u
                    y -= .016*u + .009*v
                    edge = (1-abs(u)**5)*(1-abs(v)**4)
                    # Creases converging toward a compressed corner.
                    z += .007 + .013*edge
                    z += .052*exp(-8*abs(v-.23+.42*u+.15*u*u)-1.36*u*u)
                    z += .030*exp(-13*abs(u+.46-.37*v)-2.21*(v-.64)**2)
                    z += .013*exp(-17*abs(u+.12+.63*v))
                    z += .011*exp(-12*abs(u-.328-1.26*v))
                    z += .004*abs(cos(6*v+3*u)*sin(7*u+11*v))
                verts.append((x,y,z))
        layers.append(np.asarray(verts))
    faces = [(i-size-1,i-size,i,i-1) for i in range(size,len(verts)) if i%size]
    boundary = np.arange(size**2).reshape(size,size)
    edge = np.r_[boundary[0,:-1],boundary[:-1,-1],boundary[-1,:0:-1],boundary[:0:-1,0]]
    for i, layer in enumerate(layers):
        b.mesh(layer, faces, "blackout", True)
        # The hem turns under. Close it with a flared strip at each edge.
        rim = layer[edge].copy()
        lower = layers[0][edge].copy()
        if i==0:
            lower[:,2] = .0001
        else:
            lower[:,:2] = rim[:,:2]*.962
        middle = (lower+rim)/2
        middle[:,:2] *= 1.011
        n = len(edge)
        strip = [(k+j,k+(j+1)%n,k+n+(j+1)%n,k+n+j)
                 for k in (0,n) for j in range(n)]
        b.mesh(np.vstack((lower,middle,rim)),strip,"flock" if not i else "blackout",True)
    # The lower layer's flat backing rests directly on the panel.
    bottom = layers[0][edge].copy()
    bottom[:,2] = .0001
    b.mesh(np.vstack((bottom, [0,0,0])),
           [(i,len(edge),(i+1)%len(edge)) for i in range(len(edge))],"flock")
    b.box((-.063,-.144,.0024),(.042,.018,.00061),"paper",rot=.24,collide=False)
    b.text("BK5  /  1 m",(-.063,-.149,.00274),.0026,"oxide",rot=.24,font="mono")


def _dust_cap(r, i, pos, angle):
    """Knurled protective plug for a 1-inch lens tube."""
    b = r.body("dust_cap_"+str(i),pos,angle,mass=.014)
    b.box((0,0,.003),(.023,.023,.006),None)
    b.cyl((0,0,.007),.017,.012,"anodized",.0006)
    b.cyl((0,0,.005),.0134,.010,"black",.00048,collide=False,n=44)
    for j in range(24):
        a = j*pi/12
        b.cyl((.017*cos(a),.017*sin(a),.008),.00062,.007,
              "oxide",collide=False,n=6)
    ring(b,(0,0,.0128),.0161,.0156,.001,"oxide")
    b.text("THORLABS",(0,.002,.01312),.0023,"label",font="bold")
    b.text("SM1 CP",(0,-.002,.01313),.002,"panel")


def _spanner(r, pos, angle):
    """A small open-ended adjustment spanner with real space between its jaws."""
    b = r.body("adjusting_spanner",pos,angle,mass=.066)
    b.box((0,0,.0028),(.111,.012,.0056),"steel",.0027)
    for side, gap in ((-1,.008),(1,.010)):
        x = .054*side
        b.box((x,0,.0029),(.013,.018,.0058),"steel",.0027)
        for sign in (-1,1):
            b.box((x+.009*side,sign*(gap+.005)/2,.0029),(.017,.005,.0058),
                  "steel",.0014)
        b.text(str(int(gap*1000)), (x-.015*side,0,.00567),.0032,"oxide",font="bold")
    b.box((0,0,.0056),(.055,.007,.00032),"silver",.00014,collide=False)
    b.text("CHROME  VANADIUM",(0,0,.00578),.002,"steel",font="bold")


def _bnc(r, name, position, yaw):
    """Free plug body. Its centre pin and bayonet shell point along local X."""
    b = r.body(name,position,yaw,mass=.0178)
    rotation = (0,pi/2,0)
    b.box((.023,0,.0074),(.042,.012,.0148),None)
    for x,rad,h,mat in ((.008,.0035,.016,"black"),(.014,.004,.004,"red"),
                        (.020,.005,.008,"silver"),(.025,.006,.006,"steel"),
                        (.031,.0072,.011,"silver"),(.035,.0061,.006,"steel")):
        b.cyl((x,0,.0074),rad,h,mat,.0004,rotation,False,n=28)
    for k in range(24):
        a = k*pi/12
        b.cyl((.030,.0071*sin(a),.0074+.0071*cos(a)),.0003,.0065,
              "steel",rot=rotation,collide=False,n=6)
    ring(b,(.040,0,.0074),.0071,.0054,.010,"silver",rotation,segments=28)
    b.cyl((.038,0,.0074),.0046,.002,"ivory",rot=rotation,collide=False)
    b.cyl((.040,0,.0074),.00083,.0067,"brass",.0002,rotation,False,n=14)
    for sign in (-1,1):
        b.box((.043,sign*.0071,.0074),(.004,.00037,.0013),"oxide",collide=False)
    return b


def _loose_coax(r, pos):
    """An untied coax, slightly uncoiled, with both connectors free to grasp."""
    t = np.linspace(0,1,42)
    angle = -pi/2 + t*(5*pi/2)
    radius = .061 + .069*t + .003*np.sin(14*t)
    x = radius*np.cos(angle)
    y = .796*radius*np.sin(angle)
    # Seat the wire jacket on the panel. A short, nearly level lead-in
    # joins each strain relief at connector height.
    z = .0024 + .005*np.maximum(0,1-155*np.minimum(t,1-t)**2)**2
    points = np.column_stack((x,y,z)) + pos
    a = _bnc(r,"bnc_a",points[0]-[0,0,.0074],pi-.121)
    b = _bnc(r,"bnc_b",points[-1]-[0,0,.0074],pi/2-.062)
    points[1] = a.point((-.012,0,.0074))
    points[-2] = b.point((-.019,0,.0074))
    r.cable("spare_coax",points,.00236,"rubber",a.name,b.name,
            step=.028,stiffness=.32,lock_start=True,lock_end=True,boot_step=.008)


def _extension(r, name, x, y, yaw, height):
    """Open, threaded lens tubes. Eight tangent contacts leave a real bore."""
    b = r.body(name,(x,y,0),yaw,mass=.67*height)
    for i in range(8):
        t = i*pi/4
        b.box((.0143*cos(t),.0143*sin(t),height/2),(.003,.0118,height),
              None,rot=t)
    b.lathe((0,0,0),[(.0127,0),(.0131,0),(.0131,.0037),
                     (.0153,.0037),(.0158,.0043),(.0158,height-.00046),
                     (.0154,height),(.0131,height),(.0127,height-.00042)],
            "anodized",n=64)
    for i in range(6):
        ring(b,(0,0,.00036+i*.00056),.0134,.0131,.00024,"oxide")
    for i in range(11):
        ring(b,(0,0,height-(i+1)*.00061),.0127,.01243,.00024,"rail")
    ring(b,(0,0,height-.00162),.01584,.01564,.00038,"aluminum")
    # Lettering curved around the tube, not a floating flat caption.
    value = "SM1L%02d" % round((height-.004)/.00254)
    for j,letter in enumerate(value):
        a = (j-2.5)*.177
        b.text(letter,(.015865*sin(a),-.015865*cos(a),height-.0062),
               .00295,"label",(pi/2,0,a))


def _fork(r,name,x,y,angle):
    """Lipped clamping fork with open jaws and a slot for a captive M6 bolt."""
    b = r.body(name,(x,y,0),angle,mass=.084)
    b.box((.006,0,.0035),(.009,.038,.007),"steel",.0017)
    b.box((-.037,0,.0035),(.007,.023,.007),"steel",.002)
    for s in (-1,1):
        b.box((-.016,s*.0075,.0035),(.037,.008,.007),"steel",.00085)
        b.box((.023,s*.016,.0035),(.029,.006,.007),"steel",.0015)
        b.box((.022,s*.013,.0053),(.027,.002,.003),"silver",.00073,collide=False)
    for x in (-.036,.006):
        b.box((x,0,.0069),(.0031,.014,.00054),"aluminum",.00024,collide=False)
    b.text("CF175  M",(-.016,.0076,.00709),.00262,"carbon")


def _pin(r,name,x,y,yaw):
    """Two-inch post parked horizontally with its hexagonal stud adapter."""
    b = r.body(name,(x,y,0),yaw,mass=.067)
    aside=(0,pi/2,0)
    b.box((0,0,.00635),(.047,.0072,.0127),None)
    b.cyl((0,0,.00635),.00635,.0508,"steel",.00055,aside,n=48)
    b.cyl((.0288,0,.00635),.00614,.0068,"silver",.00045,aside,False,n=6)
    b.cyl((.0361,0,.00635),.0025,.008,"black",.00036,aside,False)
    for i in range(8):
        ring(b,(.033+.00087*i,0,.00635),.00299,.0025,.00055,"steel",aside,segments=24)
    b.cyl((-.02545,0,.00635),.003,.00022,"black",rot=aside,collide=False)
    b.cyl((-.014,0,.01268),.0014,.00023,"gasket",collide=False)


def _bench_spares(r):
    """Loose parts parked in the gaps between working optical trains."""
    from .fabrication_stock import tissues
    from .microscopy_props import tweezers, zip_packet
    from .optical_bench import lens_case
    r.material("nickel","d7d9db",.95,.17,"brushed")
    r.material("petri_clear","f4fbff",rough=.036,style="glass",transmission=.995)
    r.material("zip_poly","fbfcff",rough=.12,style="glass",transmission=.957)
    r.material("sample_ink","181424",rough=.56,style="flat")
    if r.name=="montana":
        tissues(r,(1.853,1.540,0),-.214)
        zip_packet(r,"slit_shims",(1.266,.205,0),.218,"SLITS  /  50 µm")
        tweezers(r,(1.093,.261,0),.352)
        lens_case(r,"case_shortpass",(2.288,1.031,0),-1.151)
        tubes = ((1.134,.188,-.042),(1.335,.807,.721),(2.299,.593,-1.729),(2.328,.804,-.381))
        forks = ((1.285,.763,.315),(2.292,.671,1.110))
        pins = ((1.361,.212,.941),(2.275,.910,2.191))
    else:
        tissues(r,(1.301,.848,0),-.317)
        zip_packet(r,"slit_shims",(1.510,.366,0),.362,"SLITS  /  50 µm")
        tweezers(r,(1.637,.320,0),-.401)
        lens_case(r,"case_shortpass",(1.394,.334,0),-.514)
        tubes = ((1.721,.327,.172),(1.768,.308,.79),(2.281,.400,-.72),(2.416,.331,-.112))
        forks = ((2.120,.347,.849),(2.204,.343,2.099))
        pins = ((2.333,.306,.226),(1.806,.370,.924))
    for i,(x,y,a) in enumerate(tubes):
        _extension(r,"tube_sm1_"+str(i),x,y,a,(.0548,.0294,.0167,.0421)[i])
    for i,placement in enumerate(forks):
        _fork(r,"post_fork_"+str(i),*placement)
    for i,placement in enumerate(pins):
        _pin(r,"post_pin_"+str(i),*placement)


def add(r):
    if r.name=="montana":
        _retroreflector(r,(1.891,1.227,0),.016)
        _coupler(r,(1.974, .858,0),-.190)
        _parts(r,"thread_parts",(.627,1.401,0),.068)
        _cage_store(r,(2.906,.896,0),1.722)
        _capped_lens(r,"spare_objective",(.406,1.931,0),.327,.093)
        _capped_lens(r,"objective_20x",(.879,1.833,0),.219,.085)
        marker(r,"optic_pen",(2.198,.183,.238),.174)
        _supplies(r,(.820,.18,r.floor))
        _blackout_cloth(r,(2.415,1.993,.296),-.161)
        _loose_coax(r,(2.431,.225,.238))
        _spanner(r,(.876,.516,0),.411)
        caps = ((.841,.448,0),(.909,.452,0),(1.672,1.030,0),(2.911,1.046,0))
    else:
        _retroreflector(r,(2.066,.869,0),.081)
        _coupler(r,(1.903,1.11,0),-.161)
        _parts(r,"thread_parts", (1.870,1.777,0),-.065)
        _cage_store(r,(.348,1.182,0),-.362)
        _capped_lens(r,"spare_objective", (3.175,.316,0),-.473,.089)
        _capped_lens(r,"objective_20x", (.509,1.628,0),.719,.085)
        _supplies(r,(2.317,.21,r.floor))
        _cold_rack(r)
        _blackout_cloth(r,(.312,.289,.194),-.098)
        _loose_coax(r,(.731,.350,.194))
        _spanner(r,(3.425,.351,0),-.383)
        caps = ((3.266,.141,0),(3.157,.433,0),(2.284,.825,0),(2.375,.742,0))
    for i, point in enumerate(caps):
        _dust_cap(r,i,point,.207+i*1.758)
    _spare_leads(r)
    _bench_spares(r)


def _coil(b, radius, turns, color):
    """A wound lead strapped into a movable bundle by two hook-and-loop ties."""
    pitch = .0056
    # One continuous winding; each turn deviates slightly around the ties.
    theta = np.arange(48*turns+1)*(2*pi/48)+pi
    perturb = np.sin(theta)**2*(.004*np.sin(theta*.519)+.003*np.cos(.783*theta))
    center = np.array([(radius+perturb)*np.sin(theta),
                       (np.arange(len(theta))/48-turns/2)*pitch,
                       (radius+perturb)*np.cos(theta)]).T
    # Both ends peel away from the winding below the lower tie. Their
    # silver connectors hang free, clear of the steel storage hook.
    for side in (-1, 1):
        bend = .024 + (.012 if side < 0 else .004) + radius*.095
        arc = np.linspace(0, 1.23 + side*.082, 13)
        y = side * turns * pitch/2
        tail = np.column_stack((-side*bend*np.sin(arc), np.full(len(arc), y),
                                -radius + bend*(np.cos(arc)-1)))
        center = np.vstack((tail[:0:-1], center)) if side < 0 else np.vstack((center, tail[1:]))
        for i in (0, 4, 8):
            b.rod(tail[i], tail[i+4], .0026, None)
        axis = np.array([-side*cos(arc[-1]), 0., -sin(arc[-1])])
        rot = (0, -side*(pi/2+arc[-1]), 0)
        tip = tail[-1]
        b.cyl(tip+axis*.008, .0038,.017,"rubber",.0006,rot)
        b.cyl(tip+axis*.024, .0069,.016,"steel",.00055,rot)
        flutes(b, tip+axis*.021, .0071,.005,"silver",rot,teeth=20)
        b.cyl(tip+axis*.032, .005,.0007,"black",rot=rot,collide=False)
        b.cyl(tip+axis*.0324, .0033,.0006,"ivory",rot=rot,collide=False)
        b.cyl(tip+axis*.033, .00062,.0014,"brass",.00021,rot,False)
    vertices, faces = [], []
    normals = np.cross(np.gradient(center,axis=0), (0,1,0))
    normals /= np.linalg.norm(normals,axis=1,keepdims=True)
    for i,point in enumerate(center):
        for j in range(12):
            t = j*pi/6
            vertices.append(point + .0026*(cos(t)*normals[i] + (0,sin(t),0)))
            if i:
                a = i*12+j
                k = i*12+(j+1)%12
                faces.append((a,k,k-12,a-12))
    b.mesh(vertices,faces,color,True)
    depth = pitch*turns+.006
    for i in range(8):
        a = pi*i/4
        b.box((radius*sin(a),0,radius*cos(a)),(.82*radius,depth,.009),
              None,rot=(0,a,0))
    for a in (0.,pi-.112):
        b.box((radius*sin(a),0,radius*cos(a)),(.014,depth,.009),
              "flock",.003,rot=(0,a,0),collide=False)


def _spare_leads(r):
    """Spare coaxes hang on open hooks; each tied bundle lifts off as a unit."""
    if r.name=="montana":
        stock=((.422,.632,.884,.087,5),(.588,.700,.884,.112,3),
               (1.737,.636,.884,.056,3),(2.378,.735,.884,.107,5),
               (.671,1.872,.831,.107,4),(1.841,1.733,.831,.079,5),
               (2.269,1.813,.831,.104,3))
    else:
        stock=((.398,.436,.739,.086,5),(1.740,.453,.739,.084,5),
               (1.849,.410,.739,.058,3),(2.217,.425,.739,.069,3),
               (1.047,1.672,.801,.094,4),(2.082,1.738,.801,.088,3))
    hooks = r.body("cable_hooks")
    for i,(x,y,z,radius,turns) in enumerate(stock):
        hanger=z-.068
        hooks.box((x,y+.031,hanger+.034),(.022,.006,.068),"steel",.002)
        hooks.box((x,y,hanger),(.018,.066,.006),"steel",.0012)
        hooks.box((x,y-.031,hanger+.008),(.018,.005,.016),"steel",.0012)
        hooks.box((x,y+.023,z-.001),(.027,.025,.002),"steel",.00073,collide=False)
        b=r.body("coax_roll_"+str(i),(x,y,hanger+.0075-radius),mass=.115+.024*turns)
        _coil(b,radius,turns,"ivory" if i==2 else "rubber")
