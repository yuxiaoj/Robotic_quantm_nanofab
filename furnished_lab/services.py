"""Wall-mounted pressure instrumentation, access fittings and cable raceways."""
from math import cos,sin

from rooms import artwork,nanolab_art
from rooms.decals import decal
from rooms.props import FRONT


def magnehelic(b,x,z):
    """Flush-mounted differential-pressure gauge in the environmental panel."""
    for y,r,h,mat in ((-.030,.070,.052,"silver"),(-.057,.063,.004,"rubber"),
                       (-.0594,.058,.002,"paper")):
        b.cyl((x,y,z),r,h,mat,.0004,FRONT,False,n=48)
    for i in range(41):
        angle = (i-20)*.048
        r = .051
        h = .007 if i%5==0 else .0034
        b.box((x+r*sin(angle),-.0606,z-.014+r*cos(angle)),(.00056,.0002,h),
              "black",rot=(0,angle,0),collide=False)
        if i%10==0:
            b.text(str(i*2),(x+.042*sin(angle),-.0605,z-.014+.042*cos(angle)),
                   .006,"black",FRONT)
    b.text("PASCALS",(x,-.06057,z+.004),.0049,"black",FRONT,font="bold")
    b.text("DIFFERENTIAL PRESSURE",(x,-.06058,z-.027),.004,"black",FRONT)
    a=-.647
    b.box((x+.026*sin(a),-.0609,z-.014+.026*cos(a)),(.00096,.00048,.052),
          "red",rot=(0,a,0),collide=False)
    b.cyl((x,-.061,z-.014),.004,.001,"steel",.0003,FRONT,False)
    b.cyl((x,-.061,z-.044),.008,.004,"silver",.001,FRONT,False)
    b.cyl((x,-.064,z),.057,.0018,"acrylic",.0005,FRONT,False,n=48)


def access(r,b,clean,laser):
    x,z=-1.31,1.53
    if clean:
        b.box((x,-.013,z),(.446,.035,.263),"aluminum",.003)
        for dx in (-.207,.207):
            for dz in (-.116,.116):
                b.cyl((x+dx,-.031,z+dz),.004,.001,"steel",rot=FRONT,collide=False)
        for dx,tag in ((-.100,"ROOM"),(.100,"CHASE")):
            magnehelic(b,x+dx,z+.026)
            b.box((x+dx,-.0315,z-.084),(.111,.001,.024),"charcoal",.0003,collide=False)
            b.text(tag,(x+dx,-.0323,z-.084),.013,"white",FRONT,font="bold")
    if laser:
        artwork.DESIGNS["decal_mla_laser"]=nanolab_art.laser
        b.box((x,-.014,z),(.438,.025,.173),"charcoal",.002,collide=False)
        decal(r,b,"mla_laser",lambda u,v:(x+u*.426,-.0268,z+v*.160))
    # Two-gang lighting control with toggle levers and flush screws.
    b.box((x,-.015,1.091),(.119,.026,.115),"ivory",.003)
    for dx in (-.024,.024):
        b.box((x+dx,-.029,1.091),(.012,.002,.027),"charcoal",.001,collide=False)
        b.box((x+dx,-.0345,1.094),(.010,.013,.015),"ivory",.001,
              rot=(.28,0,0),collide=False)
        for z in (1.062,1.12):
            b.cyl((x+dx,-.0284,z),.0028,.0014,"steel",rot=FRONT,collide=False)
    # Strobe lens and the slots in a conventional wall-mounted sounder.
    b.box((x,-.037,2.23),(.137,.073,.176),"red",.014)
    b.box((x,-.085,2.191),(.085,.033,.044),"edge",.006,collide=False)
    b.box((x,-.089,2.19),(.092,.042,.062),"acrylic",.012,collide=False)
    for j in range(6):
        b.box((x,-.0739,2.296-j*.0084),(.077,.002,.003),"black",.001,collide=False)
    b.text("F I R E",(x,-.074,2.234),.012,"white",FRONT,font="bold")


def outlets(b,x0,x1,z):
    """Surface raceway with grounded duplex receptacles."""
    b.box(((x0+x1)/2,-.020,z),(x1-x0,.046,.078),"ivory",.002)
    for edge in (-.025,.025):
        b.box(((x0+x1)/2,-.0432,z+edge),(x1-x0,.001,.0014),"edge",collide=False)
    x=x0+.152
    while x+.06 < x1:
        b.box((x,-.044,z),(.105,.004,.058),"white",.002,collide=False)
        for dx in (-.022,.022):
            b.box((x+dx,-.048,z),(.031,.006,.035),"ivory",.004,collide=False)
            for d in (-.00635,.00635):
                b.box((x+dx+d,-.0511,z+.006),(.0018,.0006,.0083),"black",collide=False)
            b.cyl((x+dx,-.0512,z-.009),.0024,.0007,"black",rot=FRONT,collide=False,n=10)
        x+=.628
