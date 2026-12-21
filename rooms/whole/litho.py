"""Photolithography suite from the two room walkthroughs.

East is +X, from the long storage wall to the sink. North is +Y, from
the double doors to the fume hoods. Dimensions inferred from cabinet
modules, ceiling panels and instrument sizes are in metres.
"""
from .litho_props import WEST, palette
from .litho_art import DESIGNS
from .litho_bench_art import finish as bench_finish
from .litho_controls import Controls, complete_model, raster, readouts, sync
from . import litho_cylinders, litho_wash

WIDTH, DEPTH = 7.85, 6.40
DIVIDER_X, DIVIDER_Y = 3.185, 3.18
CABINET_BAY = .914
HOOD_BAY = 1.219
HOOD_FRONT = DEPTH-.948
WORK = .910
WRITER_Y = .632
SCOPE_Y = 2.184
BENCH_FRONT = DIVIDER_X-.845


def hood_center(number):
    return .025 + HOOD_BAY*(number-.5)


def build(r):
    from . import litho_bench, litho_room, litho_workstations, litho_hoods, litho_storage, litho_services

    r.floor = 0.
    r.ceiling = 3.04
    r.bounds = (0., WIDTH, 0., DEPTH)
    r.washes = {}
    palette(r)
    litho_room.build(r)
    litho_workstations.build(r)
    r.powered["decal_litho_screen"] = ("display_mains", "display_port", "desktop_mains")
    litho_hoods.build(r)
    litho_storage.build(r)
    litho_services.build(r)
    r.dock("writer", (BENCH_FRONT, WRITER_Y, .785), WEST)
    r.dock("coater", (hood_center(4)-.245, HOOD_FRONT, WORK), 0)
    r.dock("wafer", r.docks["coater"].pos, 0)
    r.dock("writer_load", r.bodies["writer"].point((-.21,-.164,0.)), WEST)
    r.dock("cleaner", (hood_center(2)+.177, HOOD_FRONT, WORK), 0)
    r.dock("bottles", (hood_center(5)-.188, HOOD_FRONT, WORK), 0)
    r.dock("optiphot", (BENCH_FRONT, SCOPE_Y+.35, .751), WEST)
    # Stand back from the upper leaf so the arm can follow its full swing.
    bay = r.bodies["glazed_bay_3"]
    r.dock("glassware", bay.point((-.320,-.389,.864)), bay.rot[2])
    if r.selected_dock == "glassware":
        # Park the visitor's chair nearer the desk, clear of the cart feet.
        r.bodies["visitor_chair"].pos = (1.915, 1.886, 0.)
    if r.selected_dock in ("wafer", "writer_load"):
        from .wafer_fork import build as fit_forks
        fit_forks(r)

    # Across the L, then back down the equipment aisle, as in the walkthrough.
    r.camera("overview", (.78,4.12,1.46), (2.43,1.31,1.049), 20, fstop=10.)
    r.camera("room", (1.53,.19,1.52), (1.75,4.15,1.13), 19, fstop=10.)
    r.camera("detail", (1.42,.27,1.49), (2.67,1.08,1.101), 31, fstop=10.)
    writer=r.bodies["writer"]
    # Hatch corners, hinge barrels and handle in the second clip at 4.25 s.
    r.camera("writer",writer.point((-.1545,-1.0338,.61068)),writer.point((.004,.38,.27879)),
             31.13,fstop=10.,aspect=16/9,roll=.05144)
    r.camera("platen",writer.point((.186,.111,.37)),writer.point((.003,.251,.289)),
             42,fstop=17.,aspect=1.5)
    r.camera("microscope", (1.59,1.46,1.41), (2.65,2.14,1.065), 38, fstop=10.)
    # Optiphot-POL sample platform and flipped Sony LCD at 43.25 and 54 s.
    scope = r.bodies["optiphot"]
    r.camera("slide",scope.point((-.069,-.484,.453)),scope.point((-.022,-.035,.181)),
             31.1,focus=.464,fstop=36.,aspect=16/9,roll=.0296)
    r.camera("objectives",scope.point((-.171,-.274,.205)),scope.point((0.,-.056,.251)),
             55.,focus=.267,fstop=64.,aspect=4/3)
    r.camera("sony",scope.point((-.128,-.443,.647)),scope.point((-.0155,0.,.4864)),
             31.1,fstop=15.,aspect=16/9,roll=-.0099)
    # Keyboard and monitor at 32 and 34 seconds.
    r.camera("desktop",scope.point((.522,-.4706,.537)),scope.point((.488,0.,.191)),
             31.03,fstop=13.,aspect=16/9,roll=.0086)
    r.camera("display",scope.point((.4945,-.4154,.68)),scope.point((.457,0.,.462)),
             31.17,fstop=13.,aspect=16/9,roll=-.0154)
    r.camera("printer", (1.64,3.62,1.39), (2.75,3.231,1.06), 41, fstop=10.)
    r.camera("hoods", (2.08,3.58,1.47), (4.04,HOOD_FRONT+.39,1.31), 21, fstop=10.)
    r.camera("wet_lab", (WIDTH-.51,4.25,1.51), (.32,5.19,1.231), 18, fstop=10.)
    r.camera("hood_floor", (2.31,4.88,1.43), (3.93,4.50,.01), 29, fstop=12.)
    litho_bench.cameras(r)
    r.camera("water_baths", (.96,4.42,1.44), (1.56,HOOD_FRONT+.34,1.18), 22, fstop=11.)
    # Hoods 1 and 2 at 230.50 s and 219 s, including the latter's closed sash.
    for num,key,eye,aim,lens,roll in (
        (1,"bath",(.637,-.404,1.401),(.028,.38,.956),31.19,.0457),
        (2,"cleaner",(.275,-.57,1.472),(.196,.38,1.125),31.60,.0021),
    ):
        frame=r.bodies["hood_"+str(num)]
        r.camera(key,frame.point(eye),frame.point(aim),lens,fstop=14.,aspect=16/9,roll=roll)
    # Below the rail of hood 3 at 261.25 s.
    h3=r.bodies["hood_3"]
    r.camera("developer",h3.point((.027,-.312,1.224)),
             h3.point((.134,.320,.996)),31.42,fstop=13.,aspect=16/9,roll=.025)
    r.camera("coater", (4.26,HOOD_FRONT-.79,1.46),
             (4.16,HOOD_FRONT+.40,1.088), 32, fstop=10.)
    r.camera("process", (4.316,HOOD_FRONT+.14,1.603),
             (4.208,HOOD_FRONT+.434,1.045), 20, fstop=14.)
    # Closer view through the raised sash at 312.50 s.
    r.camera("chuck", (4.029,HOOD_FRONT+.154,1.311),
             (4.001,HOOD_FRONT+.438,1.118), 28.69, fstop=14.,aspect=16/9,roll=.0301)
    # Glazed bays at 408 s and the wall restraints at 159 s.
    r.camera("storage", (1.679,4.605,1.537), (.484,2.629,1.482),
             31.11, fstop=12., aspect=16/9, roll=.0327)
    # Upper two shelves of the third bay at 136.25 s.
    r.camera("glassware", bay.point((-.2431,-1.2004,1.6878)),
             bay.point((.0254,0,1.8117)),31.1, fstop=12., aspect=16/9, roll=.008)
    r.camera("cylinders", (1.249,3.534,1.497), (.148,4.307,1.084),
             31.13, fstop=12., aspect=16/9, roll=.0255)
    r.camera("cart", (2.17,3.885,1.592), (1.196,4.552,.979), 42, fstop=10.)
    r.camera("resists", (4.34,HOOD_FRONT-.92,.63),
             (4.25,HOOD_FRONT+.19,.435), 30, fstop=11.)
    # Estimated camera poses in room_photolithograph.mp4.
    for time,name,eye,target,roll in (
        (166.0,"walkthrough",(1.329,.572,1.548),(1.017,4.110,.961),.016),
        (214.5,"fume",(1.823,4.039,1.568),(4.654,6.258,1.433),.003),
        (251.5,"aisle",(2.346,4.833,1.563),(5.888,5.149,.999),.030),
        (411.0,"workstations",(2.076,4.744,1.500),(2.618,1.321,.525),.033),
    ):
        r.camera(name,eye,target,31.1,fstop=11.,aspect=16/9,roll=roll)


def customize(room,state,originals,materials):
    """Set lighting response and wear for the equipment and work surfaces."""
    from .litho_cleaners import case_finish
    from .litho_finish import finish as instrument_finish
    from .litho_inventory import liner_finish
    from .litho_workstations import seat_finish
    case_finish(materials)
    liner_finish(materials["wound_film"])
    seat_finish(materials["upholstery"])
    bench_finish(materials)
    litho_wash.finish(room,materials)
    litho_cylinders.finish(materials)
    for name,span,height in (
        ("stainless",.056,.000004),
        ("polished_pan",.067,.000004),
        ("steel",.085,.000007),
        ("aluminum",.081,.000008),
        ("cabinet",.082,.000056),
        ("blower_enamel",.025,.000011),
        ("expanded_steel",.033,.000005),
        ("hood_enamel",.067,.000038),
        ("bench",.093,.000068),
        ("writer_platen",.058,.000002),
        ("wafer_si",.044,.00000045),
    ):
        finish=room.materials[name]
        nodes=materials[name].node_tree.nodes
        rough=nodes["Map Range"]
        rough.inputs["To Min"].default_value=finish.rough-span
        rough.inputs["To Max"].default_value=finish.rough+span
        nodes["Bump"].inputs["Distance"].default_value=height
        if name in ("stainless","aluminum","polished_pan"):
            nodes["Noise Texture.001"].inputs["Scale"].default_value=17.
            nodes["Principled BSDF"].inputs["Anisotropic"].default_value=.17
    # Desk veneer runs along the edge facing the writer operator.
    mapping=materials["bench"].node_tree.nodes["Vector Math"]
    mapping.inputs[1].default_value=(.027,1.,.56)
    # The pale, worn islands of exposed veneer have lost their glossy coat.
    tree=materials["decal_litho_writer_veneer"].node_tree
    nodes,link=tree.nodes,tree.links.new
    matte=nodes.new("ShaderNodeMath")
    matte.operation="MULTIPLY_ADD"
    matte.location=(38,54)
    link(nodes["Image Texture"].outputs[0],matte.inputs[0])
    matte.inputs[1].default_value=.891
    link(nodes["Map Range"].outputs[0],matte.inputs[2])
    link(matte.outputs[0],nodes["Principled BSDF"].inputs["Roughness"])
    handling=wipe_marks()
    sash_finish(materials["sash"],handling)
    sash_finish(materials["hood_glass"],handling)
    sash_finish(materials["cleaner_sash"],handling)
    materials["cleaner_sash"].node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value=1.49
    sash_finish(materials["amber_guard"],handling,acrylic=True)
    screen_finish(materials["decal_litho_screen"])
    camera_lcd_finish(materials["decal_sony_lcd"])
    side=materials["writer_side"].node_tree.nodes["Principled BSDF"].inputs
    side["Specular IOR Level"].default_value=.134
    # Sharp secondary creases cut across the larger folds of the bent sheet.
    for name in ("foil","foil_gold","foil_lacquer","foil_resist"):
        nodes=materials[name].node_tree.nodes
        nodes["Map Range"].inputs["To Min"].default_value=.088
        nodes["Map Range"].inputs["To Max"].default_value=.175
        nodes["Voronoi Texture"].inputs["Scale"].default_value=118.
        nodes["Bump"].inputs["Distance"].default_value=.0011
        inputs=nodes["Principled BSDF"].inputs
        inputs["Metallic"].default_value=.918
        inputs["Coat Weight"].default_value=.157 if name!="foil" else .021
        inputs["Coat Roughness"].default_value=.056
    # Photoresist has soaked into the milky PTFE and dried on its surface.
    for name in ("coater_wear","lid_wear","spin_control"):
        residue_finish(materials["decal_litho_"+name])
    tree=materials["stained_ptfe"].node_tree
    inputs=tree.nodes["Principled BSDF"].inputs
    inputs["Subsurface Weight"].default_value=.381
    inputs["Subsurface Scale"].default_value=.0034
    tree.nodes["Noise Texture.001"].inputs["Scale"].default_value=96.
    ramp=inputs["Base Color"].links[0].from_node.color_ramp
    ramp.elements[0].position=.311
    ramp.elements[0].color=(.452,.031,.009,1.)
    ramp.elements[1].position=.610
    ramp.elements[1].color=(.997,.511,.222,1.)
    tree=materials["spilled_resist"].node_tree
    inputs=tree.nodes["Principled BSDF"].inputs
    tree.nodes["Noise Texture.001"].inputs["Scale"].default_value=124.
    tree.nodes["Noise Texture.001"].inputs["Distortion"].default_value=.84
    ramp=inputs["Base Color"].links[0].from_node.color_ramp
    ramp.elements[0].position=.394
    ramp.elements[0].color=(.21,.012,.006,1.)
    ramp.elements[1].position=.613
    ramp.elements[1].color=(.872,.109,.028,1.)
    # Dry, matte flakes on a thin glossy layer of spent resist.
    tree=materials["decal_litho_spent"].node_tree
    nodes,link=tree.nodes,tree.links.new
    pigment=nodes["Image Texture"].outputs[0]
    inputs=nodes["Principled BSDF"].inputs
    texture=nodes.new("ShaderNodeBump")
    texture.location=(92,-235)
    texture.inputs["Distance"].default_value=.0038
    link(pigment,texture.inputs["Height"])
    link(nodes["Bump"].outputs[0],texture.inputs["Normal"])
    link(texture.outputs[0],inputs["Normal"])
    rough=nodes["Map Range"]
    rough.inputs["From Min"].default_value=.009
    rough.inputs["From Max"].default_value=.218
    rough.inputs["To Min"].default_value=.187
    rough.inputs["To Max"].default_value=.621
    link(pigment,rough.inputs[0])
    instrument_finish(materials)


def residue_finish(panel):
    """Red and amber deposits leave thin raised lips and a glazed specular highlight."""
    tree=panel.node_tree
    nodes,link=tree.nodes,tree.links.new
    color=nodes.new("ShaderNodeSeparateColor")
    color.location=(-494,-321)
    link(nodes["Image Texture"].outputs[0],color.inputs[0])
    tint=nodes.new("ShaderNodeMath")
    tint.location=(-288,-356)
    tint.operation="SUBTRACT"
    tint.use_clamp=True
    link(color.outputs["Red"],tint.inputs[0])
    link(color.outputs["Green"],tint.inputs[1])
    raised=nodes.new("ShaderNodeBump")
    raised.location=(38,-295)
    link(tint.outputs[0],raised.inputs["Height"])
    raised.inputs["Distance"].default_value=.000243
    base=nodes["Bump"]
    base.inputs["Distance"].default_value=.000021
    link(base.outputs[0],raised.inputs["Normal"])
    finish=nodes["Principled BSDF"].inputs
    link(raised.outputs[0],finish["Normal"])
    link(tint.outputs[0],finish["Coat Weight"])
    finish["Coat Roughness"].default_value=.147
    nodes["Map Range"].inputs["To Min"].default_value=.276
    nodes["Map Range"].inputs["To Max"].default_value=.416


def screen_finish(panel):
    """The LCD looks much dimmer and bluer from the printer end of the bench."""
    tree=panel.node_tree
    nodes,link=tree.nodes,tree.links.new
    facing=nodes.new("ShaderNodeLayerWeight")
    facing.location=(-689,491)
    angle=nodes.new("ShaderNodeMapRange")
    angle.location=(-478,492)
    angle.interpolation_type="SMOOTHSTEP"
    angle.inputs["From Min"].default_value=.275
    angle.inputs["From Max"].default_value=.722
    link(facing.outputs["Facing"],angle.inputs["Value"])
    response=nodes.new("ShaderNodeMixRGB")
    response.blend_type="MULTIPLY"
    response.location=(-182,418)
    response.inputs[2].default_value=(.051,.097,.369,1.)
    link(angle.outputs[0],response.inputs[0])
    link(nodes["Image Texture"].outputs["Color"],response.inputs[1])
    link(response.outputs[0],nodes["Principled BSDF"].inputs["Emission Color"])


def camera_lcd_finish(material):
    """Small uneven greasy patches on the touch display, over its live pixels."""
    nodes,link=material.node_tree.nodes,material.node_tree.links.new
    film=nodes["Noise Texture"]
    film.inputs["Scale"].default_value=83.
    film.inputs["Detail"].default_value=6.
    film.inputs["Distortion"].default_value=.312
    rough=nodes["Map Range"]
    rough.inputs["From Min"].default_value=.486
    rough.inputs["From Max"].default_value=.64
    rough.inputs["To Min"].default_value=.096
    rough.inputs["To Max"].default_value=.287
    inputs=nodes["Principled BSDF"].inputs
    inputs["IOR"].default_value=1.441
    scatter=nodes.new("ShaderNodeMath")
    scatter.location=(-164,-219)
    scatter.operation="MULTIPLY_ADD"
    link(rough.outputs[0],scatter.inputs[0])
    scatter.inputs[1].default_value=.033
    scatter.inputs[2].default_value=.0012
    link(scatter.outputs[0],inputs["Base Color"])


def wipe_marks():
    """Synthetic fingerprints and curved wiping streaks at the scale of a sash."""
    import bpy
    import numpy as np

    w,h=2048,1664
    z,x=np.ogrid[:h,:w]
    x=(x/w).astype("float32")
    z=(z/h).astype("float32")
    rng=np.random.default_rng(2145)
    # Sweeping streaks curved about the wrist. The top of the sash is cleaner.
    dist=np.sqrt((x-.579)**2+(.917*z+.161)**2)+.0022*np.sin(35*x)
    film=.17*np.exp(-((dist-.488)/.127)**2)*np.abs(np.sin(134*dist)
                                                      +.4*np.sin(1501*dist))
    film+=.07*np.exp(-((dist-.272)/.015)**2)
    # Synthetic fingertip traces concentrated near the rail and the two ends.
    y0,x0=np.mgrid[-76:77,-62:63]
    for cx,cz in ((.19,.09),(.49,.16),(.29,.064),(.805,.105),(.857,.251)):
        for i in range(9):
            col=int(w*rng.normal(cx,.036))
            row=max(77,int(h*rng.normal(cz,.027)))
            a=rng.normal(.07,.515)
            u=x0*np.cos(a)-y0*np.sin(a)
            v=x0*np.sin(a)+y0*np.cos(a)
            edge=(u/17)**2+(v/28)**2
            ridge=.62+.28*np.cos(2.17*np.hypot(u+3,.75*v+6))
            trace=np.exp(-edge**2)*ridge*rng.uniform(.32,.73)
            film[row-76:row+77,col-62:col+63]+=trace
    film*=rng.uniform(.62,1.38,film.shape)
    # Pack the scalar mask into the editable scene. It is independent of UV seams.
    image=bpy.data.images.new("Sash handling marks",width=w,height=h,alpha=False)
    image.colorspace_settings.name="Non-Color"
    pixels=np.ones((h,w,4),dtype="float32")
    pixels[:,:,:3]=np.minimum(film,1.)[:,:,None]
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    return image


def sash_finish(glass,image,acrylic=False):
    """Place the smudges at the sash's lower rail or the printer's sliding edge."""
    nodes,link=glass.node_tree.nodes,glass.node_tree.links.new
    def node(kind,x,y):
        n=nodes.new("ShaderNode"+kind)
        n.location=(x,y)
        return n
    coords=node("TexCoord",-1404,105)
    split=node("SeparateXYZ",-1184,140)
    link(coords.outputs["Generated"],split.inputs[0])
    uv=node("CombineXYZ",-776,187)
    if acrylic:
        # Crop the same mask to a smaller area on the amber cover.
        for i,(scale,shift) in enumerate(((.326,.594),(.318,.014))):
            crop=node("Math",-959,364-192*i)
            crop.operation="MULTIPLY_ADD"
            link(split.outputs[2*i],crop.inputs[0])
            crop.inputs[1].default_value=scale
            crop.inputs[2].default_value=shift
            link(crop.outputs[0],uv.inputs[i])
    else:
        offset=node("Math",-962,401)
        offset.operation="MULTIPLY_ADD"
        link(node("ObjectInfo",-1203,509).outputs["Random"],offset.inputs[0])
        offset.inputs[1].default_value=.119
        link(split.outputs["X"],offset.inputs[2])
        link(offset.outputs[0],uv.inputs["X"])
        link(split.outputs["Z"],uv.inputs["Y"])
    texture=node("TexImage",-549,437)
    texture.image=image
    link(uv.outputs[0],texture.inputs["Vector"])
    bsdf=nodes["Principled BSDF"].inputs
    bsdf["IOR"].default_value=1.49 if acrylic else 1.544
    roughness=.043 if acrylic else .006
    clear=.964 if acrylic else 1.
    for i,(name,amount,base) in enumerate((("Roughness",.154,roughness),("Transmission Weight",-.059,clear))):
        response=node("Math",-233,439-224*i)
        response.operation="MULTIPLY_ADD"
        link(texture.outputs["Color"],response.inputs[0])
        response.inputs[1].default_value=amount
        response.inputs[2].default_value=base
        link(response.outputs[0],bsdf[name])
    # Submillimetre waviness in the glass breaks up long, straight reflections.
    wave=node("TexNoise",-545,-9)
    link(coords.outputs["Object"],wave.inputs["Vector"])
    wave.inputs["Scale"].default_value=27.7 if acrylic else 5.2
    wave.inputs["Detail"].default_value=1.8
    bump=node("Bump",-211,-34)
    bump.inputs["Distance"].default_value=.000146 if acrylic else .000318
    link(wave.outputs["Fac"],bump.inputs["Height"])
    link(bump.outputs["Normal"],bsdf["Normal"])
