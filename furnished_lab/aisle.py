"""A sonicator cart in the process area, a glazed parts cabinet in the dry labs."""
from math import pi

from mobile_lab.process_demo import shot
from rooms import fabrication_props
from rooms.whole import litho_cleaners, litho_inventory, litho_props, litho_storage, sample_seats
from .cleanrooms.fittings import install, room


def cart(r):
    """Braked swivel casters carry the weight of two trays and loose stock."""
    angle = -pi/2-.046
    b=r.body("bath_cart",(2.922,-1.742,0),angle,mass=12.8)
    floor,deck=.268,.966
    for j,y in enumerate((-.204,.204)):
        for i,x in enumerate((-.381,.381)):
            litho_storage.caster(r,b,2*j+i,x,y)
            wheel=r.bodies["cart_wheel_"+str(2*j+i)]
            # Rotate continuously. Brakes resist rolling until pushed.
            del wheel.joint["range"]
            wheel.joint.update(limited="false",frictionloss=.48 if j==0 else .052)
            b.cyl((x,y,(deck+.224)/2),.019,deck-.224,"steel",.0025)
            for z in (deck,floor):
                b.cyl((x,y,z-.014),.024,.036,"chrome",.0014,collide=False)
    for z in (floor,deck):
        b.box((0,0,z-.018),(.833,.481,.036),"steel",.0036)
        for s in (-1,1):
            b.box((s*.411,0,z+.0065),(.011,.481,.022),"steel",.002)
            b.box((0,s*.235,z+.0065),(.813,.011,.022),"steel",.002)
    litho_props.bend(b,[(.394,-.183,deck),(.461,-.182,deck+.062),
                        (.488,-.140,deck+.071),(.488,.140,deck+.071),
                        (.461,.182,deck+.062),(.394,.183,deck)],
                        .014,"chrome",collide=True)
    # The portable cleaner is stored disconnected. Its cover is removable.
    unit=litho_cleaners.bath(r,"branson",b.point((-.193,.018,deck+.0001)),
                             (.315,.260,.298),lid=True,yaw=angle-.07)
    unit.mass=4.5
    r.bodies["branson_lid"].rot=unit.rot
    towel=r.body("wipes",b.point((.220,.104,deck+.0001)),angle+.094,mass=.067)
    litho_storage.folded_stack(towel)
    litho_props.scissors(r,"scissors",b.point((.147,-.107,deck+.0001)),
                          angle+.174,frame="black",lining="red")
    fabrication_props.tape_roll(r,"kapton",b.point((.034,.056,deck+.0001)),amber=True)
    for i,x in enumerate((-.222,.211)):
        tote = r.body("tray_"+str(i),b.point((x,.0,floor+.00012)),
                      angle+.084-.117*i,mass=.586)
        litho_props.basin(tote,(0,0,0),(.302,.365,.168),"nl_pp",.004,.003)
        for side in (-1,1):
            tote.box((.150*side,0,.157),(.012,.118,.021),"mould_blue",.003,collide=False)
    bag=r.body("liners",r.bodies["tray_1"].point((.002,0,.0041)),angle,mass=.158)
    bag.box((0,0,.035),(.215,.176,.070),None)
    bag.box((.008,.012,.086),(.204,.101,.035),None)
    litho_props.folded_bag(bag,(.232,.212,.139))


def storage(r):
    r.material("mint_tape","86bfaf",rough=.61,style="paper")
    r.material("cyan_tape","168597",rough=.63,style="paper")
    b=r.body("cabinet",(-1.699,-2.710,0.),pi)
    litho_storage.cabinet(r,b,2)
    litho_inventory.stock(r,b,1)
    # A gas-lift chair with free-swivelling twin-wheel casters.
    r.material("desk_frame","2b2b29",.45,.36,style="powder")
    r.material("dull_steel","86867c",.79,.42,style="steel")
    colors=sample_seats.CLOTH["indigo_cloth"]
    for key,color in zip(("indigo_cloth","indigo_cloth_binding","indigo_cloth_thread"),colors):
        r.material(key,color,rough=.70,style="cloth")
    sample_seats.chair(r,"chair",(1.969,-1.603,.0002),-2.31,
                       "indigo_cloth",high=True,arms=False)


def decorate(root,task):
    r=room("Supply aisle")
    fabrication_props.palette(r)
    if task.startswith("fab."):
        cart(r)
    else:
        storage(r)
    install(root,r,"aisle/")


def shots(task):
    if task.startswith("fab."):
        return {"supplies":shot("Ultrasonic cleaner and supply cart",
                                 (.98,-2.91,1.31),(2.9,-1.80,.699),34)}
    return {"supplies":shot("Glazed storage bay",(-.16,-.278,1.51),
                             (-1.25,-2.813,1.177),26)}
