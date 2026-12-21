"""Contents of the four glazed bays, south to north (94–156 s)."""
from math import cos, pi, sin, tau

from ..cartons import shipping_box
from ..fabrication_props import hardware_box, tape_roll
from .litho_props import (FRONT, SIDE, basin, beaker, bend, bottle, drawn_shell,
                          foil_scrap, foil_wad, print_label, ribbed, ring)
from .litho_storage import handled_jug, open_box, shelf_heights
from .litho_wet import box


def stock(r, cabinet, bay):
    heights = shelf_heights(bay+1)
    def at(level, x, y, dz=0.):
        return cabinet.point((x, y, heights[level-1]+dz+.00015))
    (masks, optics, glassware, chemistry)[bay](r, at, cabinet.rot[2])


def masks(r, at, yaw):
    """The first bay is nearly empty above the divider."""
    kettle(r, "black_kettle", at(6,-.185,.217), yaw+.15)
    rack = r.body("mask_rack", at(5,-.214,.197), yaw-.034, mass=.735)
    basin(rack, (0,0,0), (.366,.218,.059), "white", .004, 0)
    for i in range(9):
        x = -.144+i*.036
        rack.box((x,0,.034), (.002,.209,.06), "white", .00055)
        rack.text(str(i+1), (x,-.1091,.039), .008, "black", FRONT, font="bold")
    for i,mat in ((0,"pink_note"),(2,"paper"),(3,"shell"),(6,"lime_note")):
        b = r.body(f"mask_packet_{i}", rack.point((-.126+i*.036,0,.00414)),
                   yaw-.034, mass=.078)
        b.box((0,0,.054), (.021,.141,.108), "ivory", .0029)
        b.box((0,0,.097), (.023,.143,.024), mat, .0013, collide=False)
        print_label(r,b,"barcode",(.01059,0,.054),.071,.033,(pi/2,0,pi/2))
    kit(r,"mask_cassette",at(5,.207,.201),yaw-.17)
    bottle(r,"mask_jar",at(5,.02,.33),.106,.024,"amber","black","",yaw)
    foil_wad(r,"mask_foil",at(4,-.206,.277),(.224,.166,.089),yaw+.41)
    foil_scrap(r,"mask_offcut",at(4,-.335,.135),(.127,.095,.023),yaw-.23)
    hardware_box(r,"mask_bolts",at(4,-.11,.118),yaw+.13)
    tray = r.body("reticle_case",at(4,.104,.263),yaw-.17,mass=.173)
    tray.box((0,0,.026),(.208,.208,.052),"pp",.009)
    tray.box((.003,.002,.024),(.151,.151,.013),"charcoal",.001,collide=False)
    tray.box((0,-.102,.026),(.097,.014,.042),"plastic",.004)
    box(r,"slide_stock",at(4,.338,.151),(.142,.101,.048),"coatstock",yaw-.16)
    kit(r,"filter_case",at(3,-.237,.199),yaw+.17)
    box(r,"slide_refill",at(3,.14,.266),(.177,.109,.081),"coatstock",yaw-.12)
    hardware_box(r,"cabinet_keys",at(3,.16,.115),yaw-.07)
    tape_roll(r,"cabinet_tape",at(3,.355,.164),amber=True)
    kit(r,"travel_case",at(2,-.223,.226),yaw-.086)
    beaker(r,"wafer_tin",at(2,.164,.232),.106,.121,yaw,mat="stainless",marked=False)
    shipping_box(r,"mask_fittings",at(2,.353,.165),(.111,.176,.12),"",yaw)
    foil_scrap(r,"spare_wrap",at(1,-.183,.178),(.248,.142,.052),yaw,"pe_bag")
    for i in range(3):
        hardware_box(r,"holder_kit_"+str(i),at(1,.195,.134,i*.0231),
                     yaw-.061+.047*i)


def optics(r, at, yaw):
    """Packing, glassware, and spare regulators between the two kettles."""
    for i,x in enumerate((-.212,.204)):
        b = r.body("tray_insert_"+str(i),at(6,x,.216),yaw+.115-.201*i,mass=.314)
        stamped_tray(b,.342,.207,.026,.0022)
        c = r.body("tied_wire_"+str(i),b.point((-.031+.083*i,0,.00232)),
                   yaw-.317,mass=.158)
        tied_wire(c)
    open_box(r,"upright_carton",at(5,-.292,.212),yaw+.093,.146,.236,.229,.083)
    box(r,"blank_sleeves",at(5,-.026,.235),(.233,.13,.066),"razors",yaw-.228)
    foil_scrap(r,"sleeve_wrap",at(5,.173,.226),(.124,.241,.067),yaw-.225,"pe_bag")
    bottle(r,"parts_jar",at(5,.332,.141),.115,.061,"acrylic","white","",yaw,neck=.941)
    open_box(r,"spare_lamps",at(4,-.26,.206),yaw-.031,.22,.249,.2,.06)
    box(r,"mask_gloves",at(4,.047,.134),(.236,.13,.073),"medpride",yaw+.082)
    foil_wad(r,"optic_foil",at(4,.223,.292),(.208,.212,.148),yaw)
    kit(r,"lens_carry_box",at(3,-.24,.196),yaw+.15)
    bottle(r,"mounts",at(3,.009,.3),.109,.07,"pp","red","",yaw,neck=.94)
    shipping_box(r,"couplings",at(3,.294,.285),(.196,.218,.179),"PARTS",yaw+.095)
    for i,x in enumerate((.012,.256)):
        beaker(r,"petri_"+str(i),at(3,x,.107),.054,.02,yaw,marked=False)
    box(r,"loose_gloves",at(2,-.344,.203),(.224,.12,.062),"nitrile",yaw+pi/2)
    for i,(x,h) in enumerate(((-.218,.127),(-.102,.084))):
        beaker(r,f"small_beaker_{i}",at(2,x,.126),.046,h,yaw+.535*i,lip=pi/2)
    bottle(r,"rinse_bottle",at(2,.002,.242),.178,.043,"ldpe","red","rinse",yaw-.17)
    beaker(r,"drying_jar",at(2,.189,.293),.077,.121,yaw,marked=False)
    glass_lid(r,"drying_jar_lid",at(2,.189,.293,.1211),.085)
    shipping_box(r,"valve_box",at(2,.358,.302),(.122,.198,.093),"VALVES",yaw-.019)
    valve(r,"needle_valve",at(2,.22,.134),yaw+.46)
    valve(r,"pressure_valve",at(2,.357,.11),yaw-1.045)
    b = r.body("jar_tray",at(1,-.213,.225),yaw+.026,mass=.137)
    basin(b,(0,0,0),(.303,.311,.039),"charcoal",.0026,.002)
    bottle(r,"jar_stock",b.point((.003,-.023,.00279)),.262,.091,
           "dark_glass","black","rinse",yaw-.48,neck=.537)
    handled_jug(r,"south_jug",at(1,.238,.184),yaw-.956)


def glassware(r, at, yaw):
    rolls = r.body("liner_cradle",at(6,-.1905,.233),yaw,mass=.445)
    rolls.box((0,0,.0015),(.4652,.362,.003),"pp",.0012)
    for side in (-1,1):
        rolls.box((side*.2311,0,.047),(.003,.362,.088),"pp",.0013)
    # Centers of the upper two tubes are tangent to the unequal rolls below.
    # The sides of the tray balance the outward component of their weight.
    for i,(x,y,z,a) in enumerate((
        (-.359,.252,.061,.061),(-.189,.233,.076,.076),(-.018,.245,.057,.057),
        (-.29676,.21,.18253,.0755),(-.07614,.217,.17332,.073),
    )):
        liner(r,f"liner_{i}",at(6,x,y,z+.00312),yaw,a)
    dish = r.body("parts_tray",at(6,.233,.183),yaw+.043,mass=.381)
    stamped_tray(dish,.276,.219,.058,.0022)
    foil_scrap(r,"dish_wrap",dish.point((.019,0,.00238)),
               (.194,.182,.248),yaw+.07,"pe_bag")
    detergent(r,"glass_detergent",at(5,-.289,.117),yaw-.12)
    bottle(r,"glass_cleaner",at(5,-.182,.139),.239,.054,"dark_glass","red","solvent_stock",yaw-.336)
    bottle(r,"used_glass",at(5,-.026,.267),.271,.082,"glass","lid","",yaw,neck=.97)
    box(r,"slides_pack",at(5,-.391,.174),(.076,.139,.093),"coatstock",yaw-.029)
    # A pan stored on its long side, open face towards the aisle.
    tray = r.body("standing_tray",at(5,.214,.182,.09),(pi/2,0,yaw-.051),mass=.548)
    stamped_tray(tray,.322,.18,.067,.003)
    box(r,"glass_bench_pad",at(5,.241,.311),(.293,.14,.19),"wipes",yaw+.047)
    bin_ = r.body("secondary_pan",at(4,-.228,.22),yaw-.022,mass=.322)
    stamped_tray(bin_,.363,.305,.091,.002)
    handled_jug(r,"wash_jug",bin_.point((-.071,.044,.00213)),yaw-.473,.946)
    bottle(r,"blue_cap_jar",bin_.point((.083,-.037,.00213)),.183,.051,"glass",
           "ultramarine","",yaw,neck=.835)
    for i in range(2):
        tray = r.body("side_tray_"+str(i),at(4,.201,.334,.1262*i),yaw+.035,mass=.477)
        stamped_tray(tray,.368,.145,.126,.0036)
    kettle(r,"steel_kettle",at(4,.284,.142),yaw+.143,steel=True)
    box(r,"lamp_spares",at(4,.059,.113),(.087,.097,.079),"razors",yaw-.229)
    beaker(r,"stored_jar",at(3,-.212,.18),.108,.21,yaw,marked=False)
    shipping_box(r,"tip_stock",at(3,.169,.194),(.297,.195,.129),"",yaw+.265)
    bottle(r,"large_acetone",at(2,-.132,.164),.286,.086,"dark_glass","red","acetone",yaw)
    beaker(r,"tall_beaker",at(2,-.317,.141),.057,.18,yaw+.621)
    sample_tray(r,at(2,.208,.199),yaw-.053)
    for i in range(2):
        bottle(r,f"clear_jar_{i}",at(1,-.284+.158*i,.24+.082*i),
               .223-.046*i,.067,"glass","white","rinse",yaw+.364*i,neck=.965)


def chemistry(r, at, yaw):
    for i,(x,y) in enumerate(((-.217,.236),(.196,.185))):
        for j in range(1+i):
            b = r.body(f"dish_tray_{i}_{j}",at(6,x,y,j*.0592),yaw-.095+.117*i,mass=.217)
            stamped_tray(b,.354,.232,.059,.004,"white")
        if not i:
            foil_scrap(r,"dish_liner",b.point((0,0,.0041)),
                       (.288,.193,.091),yaw+.017,"pe_bag")
    open_box(r,"reagent_carton",at(5,-.269,.206),yaw+.018,.229,.243,.172,.071)
    bottle(r,"graphite",at(5,-.03,.17),.107,.058,"cap_white","white",
           "graphite_jar",yaw,neck=.962)
    foil_wad(r,"graphite_wrap",at(5,-.074,.088),(.078,.055,.063),yaw-.239)
    detergent(r,"parts_detergent",at(5,.13,.1),yaw+.42)
    dish = r.body("pail_of_tips",at(5,.227,.28),yaw-.094,mass=.185)
    basin(dish,(0,0,0),(.333,.192,.101),"pp",.0026,.002)
    foil_scrap(r,"tips_wrap",dish.point((.004,0,.00273)),
               (.292,.143,.165),yaw-.114,"pe_bag")
    pan = r.body("reagent_pan",at(4,-.199,.215),yaw+.041,mass=.294)
    basin(pan,(0,0,0),(.417,.306,.067),"white",.0032,.004)
    for i,(x,y,h) in enumerate(((-.085,.053,.228),(.012,-.056,.219),(.117,.051,.261))):
        bottle(r,f"reagent_{i}",pan.point((x,y,.00334)),h,.056,
               "dark_glass","black","rinse" if not i else "",yaw+.741)
    foil_scrap(r,"hood_sleeve",pan.point((-.134,-.067,.00334)),
               (.098,.126,.239),yaw-.394,"pe_bag")
    box(r,"parts_slides",at(4,.127,.102),(.169,.095,.054),"coatstock",yaw-.147)
    kit(r,"reagent_fittings",at(4,.219,.29),yaw+.054)
    kit(r,"wet_lab_spares",at(3,-.194,.197),yaw-.274)
    beaker(r,"mixing_glass",at(3,.237,.195),.113,.198,yaw-.37,marked=False)
    for i in range(3):
        bottle(r,f"solvent_jug_{i}",at(2,-.344+.137*i,.331),.271,.064,"ldpe",
               "black","rinse",yaw+.761*i,neck=.276)
    t = r.body("drain_pan",at(2,-.162,.15),yaw+.025,mass=.246)
    basin(t,(0,0,0),(.29,.176,.054),"acrylic",.003,.003)
    for i,(x,z) in enumerate(((-.055,.163),(.075,.1))):
        beaker(r,"draining_glass_"+str(i),t.point((x,0,.00314)),.053,z,yaw+.6*i,lip=1.331)
    bottle(r,"reagent_refill",at(2,.122,.151),.303,.08,"dark_glass","red","acetone",yaw)
    box(r,"kimtech_refill",at(2,.32,.176),(.162,.118,.084),"kimwipe",yaw-.149)
    handled_jug(r,"detergent_refill",at(1,-.254,.316),yaw+.719,1.09)
    bottle(r,"desiccant",at(1,-.324,.137),.141,.061,"white","white","drierite",yaw,neck=.94)
    beaker(r,"glass_bowl",at(1,-.12,.151),.092,.109,yaw,marked=False)
    bottle(r,"refill_bottle",at(1,.04,.188),.158,.042,"amber","red","",yaw)
    bottle(r,"ink_bottle",at(1,.172,.159),.206,.058,"amber","black","graphite_jar",yaw-.273)
    beaker(r,"empty_jar",at(1,.318,.169),.071,.192,yaw,marked=False)


def kit(r,name,pos,yaw):
    b=r.body(name,pos,yaw,mass=.486)
    basin(b,(0,0,0),(.312,.212,.113),"pp",.003,.005)
    b.box((0,0,.119),(.322,.226,.011),"ldpe",.004)
    for s in (-1,1):
        b.box((0,s*.107,.099),(.076,.012,.041),"plastic",.0031)
        for x in (-.135,.135):
            b.box((x,s*.106,.066),(.002,.004,.088),"pp",.00077,collide=False)
    for i in range(5):
        b.box((.041,0,.009+.012*i),(.138,.128,.012),"white" if i%2 else "ivory",
              .0014,rot=-.063+.018*i,collide=False)
    b.box((-.087,.013,.047),(.086,.143,.086),"charcoal",.0013,collide=False)
    print_label(r,b,"barcode",(0,-.10625,.043),.089,.034)


def stamped_tray(b,w,d,h,t,mat="polished_pan"):
    """Deep-drawn stock with a rolled edge and a radiused floor and corners."""
    basin(b,(0,0,0),(w,d,h),None,t,0)
    rows = ((.014,0),(.005,0),(.002,.001),(0,.004),(0,.011),
            (0,h-.007),(.0006,h-.0068),(.0002,h-.005),
            (0,h-.0022),(.0006,h-.001),(.002,h),(.004,h),
            (.006,h-.0016),(.006,h-.0046),(t,h-.007),
            (t,t+.01),(t+.0004,t+.006),(t+.002,t+.002),
            (t+.006,t+.0004),(t+.009,t),(t+.013,t))
    drawn_shell(b,w,d,[(inset,z,.028-inset) for inset,z in rows],mat)


def sample_tray(r,pos,yaw):
    b = r.body("sample_bin",pos,yaw,mass=.193)
    basin(b,(0,0,0),(.321,.251,.139),"pp",.0032,.008)
    for x in (-.149,.149):
        for s in (-1,1):
            b.box((x,.127*s,.089),(.0031,.007,.097),"pp",.0011,collide=False)
    for i,(x,y,h) in enumerate(((-.092,-.031,.166),(.021,.054,.201),(.092,-.047,.156))):
        bottle(r,f"sample_bin_{i}",b.point((x,y,.00335)),h,.039,
               "amber","black" if i else "red","photoresist",yaw-.365+i*.454)


def detergent(r,name,pos,yaw):
    b = bottle(r,name,pos,.222,.046,"cap_white","white","glass_agent",yaw,neck=.391)
    ribbed(b,(0,0,.233),.014,.034,"cap_white",teeth=32)
    b.cyl((0,0,.252),.008,.0073,"cap_white",.0014,collide=False)


def liner(r,name,pos,yaw,radius):
    """Roll resting on its compliant pack, with wound edges and an open core."""
    b = r.body(name,pos,yaw,mass=.43,friction=.72)
    b.cyl((0,0,0),radius,.288,None,rot=FRONT)
    b.box((0,0,.003-radius),(.019,.275,.006),None)
    profile = [(.023,-.146),(radius-.002,-.146),(radius,-.141),
               (radius,.141),(radius-.002,.146)]
    for j in range(76):
        profile.append((.023+(radius-.002-.023)*(75-j)/76,.146+.000181*sin(j*2.41)))
    b.lathe((0,0,0),profile,"wound_film",FRONT,n=56)
    ring(b,(0,0,0),.023,.0203,.296,"cardboard",FRONT)
    ring(b,(0,0,0),radius+.00022,radius,.042,"aged_label",FRONT)


def liner_finish(material):
    """Near-concentric packing marks on the exposed edge of the film roll."""
    tree = material.node_tree
    nodes, link = tree.nodes, tree.links.new
    coords = nodes.new("ShaderNodeTexCoord")
    coords.location = (-880,0)
    wind = nodes.new("ShaderNodeTexWave")
    wind.location = (-638,85)
    wind.wave_type = "RINGS"
    wind.rings_direction = "Y"
    wind.inputs["Scale"].default_value = 57.
    wind.inputs["Distortion"].default_value = 4.1
    wind.inputs["Detail"].default_value = 3.
    wind.inputs["Detail Scale"].default_value = .263
    link(coords.outputs["Object"],wind.inputs["Vector"])
    bsdf = nodes["Principled BSDF"].inputs
    bsdf["Specular IOR Level"].default_value = .318
    rough = nodes.new("ShaderNodeMapRange")
    rough.location = (-332,154)
    rough.inputs["To Min"].default_value = .221
    rough.inputs["To Max"].default_value = .323
    link(wind.outputs["Fac"],rough.inputs[0])
    link(rough.outputs[0],bsdf["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.location = (-321,-137)
    bump.inputs["Distance"].default_value = .000063
    link(wind.outputs["Fac"],bump.inputs["Height"])
    link(bump.outputs[0],bsdf["Normal"])


def glass_lid(r,name,pos,radius):
    b = r.body(name,pos,mass=.231)
    b.cyl((0,0,.005),radius,.01,None)
    b.cyl((0,0,.029),.017,.047,None)
    b.lathe((0,0,0),[(0,.024),(.024,.024),(.061,.016),(.072,.005),(.072,0),
                      (radius-.001,0),(radius,.002),(radius,.009),(radius-.002,.011),
                      (.074,.011),(.064,.02),(.025,.029),(.013,.032),(.014,.039),
                      (.02,.044),(.017,.053),(0,.055)],"glass",n=64)


def tied_wire(b):
    """Four turns strapped for storage. The two nylon ties bear on the pan."""
    b.box((0,0,.0041),(.138,.088,.0082),None)
    points = []
    for j in range(89):
        a = tau*j/22-.613
        dr = .0068*j/22
        points.append(((.066+dr)*cos(a),(.032+dr)*sin(a),.0036-.0007*cos(a)**4))
    bend(b,points,.00275,"rubber",steps=2)
    for s in (-1,1):
        y = .0457*s-.00105
        for z in (.00042,.00677):
            b.box((0,y,z),(.0035,.0281,.00082),"black",.00035,collide=False)
        for dy in (-.01365,.01365):
            b.box((0,y+dy,.0036),(.0035,.00086,.0059),"black",.00024,collide=False)
        b.box((0,y+.0089*s,.0078),(.0054,.0059,.003),"black",.00061,collide=False)


def valve(r,name,pos,yaw):
    b = r.body(name,pos,yaw,mass=.361)
    b.box((0,0,.0175),(.046,.035,.035),"brass",.0038)
    b.cyl((0,0,.044),.009,.018,"brass",.0007,n=6)
    b.cyl((0,0,.061),.004,.028,"stainless",.0003)
    ribbed(b,(0,0,.072),.022,.022,"black",teeth=36,depth=.00104)
    b.cyl((0,0,.0832),.012,.0006,"anodized",.00024,collide=False)
    b.text("OPEN",(0,0,.08363),.0049,"label")
    for side in (-1,1):
        b.cyl((side*.036,0,.0175),.0097,.029,"brass",.001,SIDE)
        b.cyl((side*.042,0,.0175),.0161,.0162,"brass",.00062,SIDE,n=6)
        ring(b,(side*.052,0,.0175),.0127,.0073,.0051,"brass",SIDE)
        b.cyl((side*.0506,0,.0175),.0073,.00032,"char",.00013,SIDE,False)


def kettle(r,name,pos,yaw,steel=False):
    """Closed cordless kettle, with an open grip and folded pouring lip."""
    b = r.body(name,pos,yaw,mass=.904,friction=.67)
    metal = "polished_pan" if steel else "stainless"
    b.cyl((0,0,.0201),.088,.0402,metal if steel else "black",.006,n=68)
    b.cyl((0,0,.077),.083,.082,None)
    b.cyl((0,0,.148),.064,.061,None)
    b.cyl((0,0,.194),.05,.039,None)
    shape = [(0,.036),(.084,.036),(.087,.038),(.0876,.042),(.0879,.052),
             (.086,.072),(.082,.099),(.075,.125),(.06,.168),(.049,.194),
             (.047,.197),(0,.197)]
    b.lathe((0,0,0),shape,metal,n=80)
    ring(b,(0,0,.043),.089,.087,.0032,"plastic" if steel else "chrome")
    b.cyl((0,0,.198),.049,.0079,"plastic",.0027,collide=False)
    b.sphere((0,0,.201),(.046,.046,.013),metal if steel else "black",collide=False)
    b.cyl((0,0,.215),.015,.011,"black",.0032)
    handle = [(-.086,0,.041),(-.121,0,.085),(-.133,0,.126),(-.123,0,.171),
              (-.102,0,.192),(-.065,0,.2),(-.043,0,.188)]
    bend(b,handle,.0086 if steel else .0132,"chrome" if steel else "plastic",20,6,collide=True)
    b.box((-.061,0,.201),(.023,.029,.017),"black",.0042,rot=(0,.214,0),collide=False)
    b.box((-.06,0,.209),(.019,.014,.01),"charcoal",.004,rot=(0,.358,0),collide=False)
    for s in (-1,1):
        vertices = []
        for dx in (0,.0011):
            vertices.extend(((.056+dx,0,.175),(.081+dx,0,.205),(.042+dx,s*.023,.195)))
        b.mesh(vertices,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],metal)
        b.rod((.0815,0,.205),(.042,s*.023,.195),.0016,"silver")
    b.box((0,-.088,.017),(.032,.002,.0042),"amber",.00089,collide=False)
