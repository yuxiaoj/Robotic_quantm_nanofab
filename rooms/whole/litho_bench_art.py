"""Printed packaging, flow warnings and the worn stainless HEPA surface."""
from math import pi

import numpy as np

from .litho_art import BLUE, INK, PAPER, RED, age, design, surface, text


@design
def horizontal():
    page, d = surface(544, 172, "#efc665")
    for i, row in enumerate(("THIS HORIZONTAL FLOW HOOD", "PROVIDES A CLEAN (PARTICLE-FREE)",
                              "WORK AREA. IT IS NOT INTENDED TO", "PROTECT PERSONNEL FROM",
                              "POTENTIALLY HARMFUL AGENTS.")):
        text(d, 274, 33+24*i, row, 19, INK, "bold", width=301)
    return age(page)


@design
def clean():
    page, d = surface(321, 271)
    d.rectangle((8,8,311,87), fill="#188db1")
    text(d, 163, 48, "NOTICE", 79, PAPER, "italic", width=289)
    text(d, 162, 124, "CLEAN AREA", 41, INK, "bold")
    text(d, 160, 169, "CLEAR THE SURFACE", 21)
    text(d, 160, 201, "AND REMOVE SUPPLIES", 21)
    text(d, 160, 230, "AFTER USE", 21)
    return age(page)


@design
def hepa_brand():
    page, d = surface(417, 231, "#a8aba3")
    text(d, 208, 54, "EdgeGARD", 64, BLUE, "italic")
    text(d, 204, 105, "HORIZONTAL CLEAN BENCH", 17, BLUE, "bold")
    d.rectangle((16,131,254,206), fill=BLUE)
    text(d, 136, 167, "The Baker Company", 22, PAPER, "bold", width=199)
    text(d, 327, 151, "MODEL", 12)
    text(d, 323, 187, "  8   FT", 21)
    return age(page)


@design
def igloo():
    """Reproduce the italic red plate and the faint, abraded lower line."""
    page, d = surface(716,419, "#e4e0db")
    for i, ch in enumerate("igloo"):
        center = (73, 194, 320, 447, 600)[i]
        text(d, center, 128, ch, 251, "#9e0015", "bold", width=(76,141,98,152,146)[i])
    d.rectangle((39,261,206,291), fill="#9e0015")
    text(d, 473, 269, "INDUSTRIAL", 58, "#a2121b", "italic", width=369)
    text(d, 384, 359, "DRINKING WATER", 41, "#cbbbb0", "bold")
    rng = np.random.default_rng(396)
    for _ in range(611):
        x, y = rng.normal([480,380], [220,31])
        d.line((x,y,x+rng.uniform(-7,12),y+1.), fill=rng.choice(["#c2b69f","#eeebe4"]))
    return age(page,391,.174)


@design
def cassette():
    from ..artwork import code39
    page, d = surface(399, 341)
    d.rectangle((10,281,388,324), fill="#8f281b")
    text(d, 202, 302, "LABORATORY USE", 17, PAPER, "bold")
    text(d, 16, 38, "Sample carrier", 26, "#99231e", "bold", "lm")
    text(d, 21, 70, "KEEP CLOSED AFTER USE", 12, INK, "sans", "lm")
    d.line((27,94,377,94), fill=RED, width=3)
    text(d, 21, 127, "Si   76 mm    #8", 26, INK, "italic", "lm")
    text(d, 32, 177, "Clean   3  /  14", 31, INK, "italic", "lm")
    code39(d, "502196", (162,225,347,272))
    return age(page)


@design
def wash_stock():
    page, d = surface(326,137, "#dfdfd9")
    text(d, 166, 55, "VWR", 107, INK, "italic", width=263)
    text(d, 161, 111, "LABORATORY", 18, "#555044", "bold")
    return age(page, 384, .043)


@design
def salt():
    """Wraparound paper shell with the ingredient panel and folded seam."""
    from ..artwork import code39
    page, d = surface(1154,601, "#19213c")
    gold = "#e8ba46"
    for x in range(462,750,19):
        d.line((x,27,x-73,228),fill="#727886")
    d.pieslice((500,86,655,219),180,356,fill=PAPER)
    d.line((578,98,582,236), fill=gold, width=5)
    d.arc((555,217,584,251),0,167,fill=gold,width=5)
    text(d,573,316,"MORTON",87,PAPER,"bold",width=407)
    text(d,573,386,"IODIZED SALT",53,gold,"bold",width=404)
    text(d,573,427,"This salt supplies iodide, a necessary nutrient.",14,PAPER)
    d.line((372,481,772,481),fill=PAPER,width=2)
    d.ellipse((530,451,605,521),fill=PAPER)
    text(d,568,482,"1848",16,BLUE,"bold")
    text(d,574,570,"NET WT 26 OZ  (1 LB 10 OZ)  737 g",16,PAPER)
    # Place the nutrition panel on the side visible on the rear can.
    d.rectangle((845,18,1057,399),fill=PAPER)
    text(d,952,43,"Nutrition Facts",27,INK,"bold",width=194)
    for i, row in enumerate(("Serving size     1/4 tsp", "Amount per serving", "Calories                0",
                              "Total Fat     0 g            0%", "Sodium    590 mg        26%",
                              "Total Carbohydrate    0 g", "Protein     0 g", "Iodine                      45%")):
        y = 75+i*32
        d.line((852,y,1049,y), fill=INK, width=7 if i in (1,3) else 2)
        text(d,859,y+18,row,15,INK,"bold","lm",183)
    text(d,859,367,"INGREDIENTS",15,INK,"bold","lm")
    for i, row in enumerate(("Salt, calcium silicate,", "dextrose, potassium iodide.")):
        text(d,843,424+20*i,row,15,PAPER,"sans","lm")
    code39(d,"503712",(836,494,1067,566))
    for i in range(4):
        text(d,152,123+30*i,("WHEN IT","RAINS","IT","POURS")[i],29,gold,"bold")
    for i in range(15):
        d.line((68,296+11*i,229-9*(i%4),296+11*i),fill="#969991",width=2)
    return age(page,375,.171)


@design
def pipettes():
    page, d = surface(465, 537)
    d.polygon([(261,533),(428,108),(464,83),(464,536)], fill="#377485")
    rng=np.random.default_rng(373)
    for i in range(39):
        y=rng.uniform(181,507)
        x=rng.uniform(478-.29*y,479)
        r=rng.uniform(2.7,17.)
        d.ellipse((x-r,y-r,x+r,y+r), fill=BLUE)
        d.arc((x-r,y-r,x+r,y+r),254,65,fill="#dcc260",width=3)
    text(d, 211, 59, "Macro", 83, RED, "bold")
    d.rectangle((61,112,346,134), outline=RED, width=2)
    text(d, 210, 123, "LABORATORY PIPETTE TIPS", 15, RED, "bold")
    for i in range(4):
        x=91+i*62
        d.polygon([(x-21,160),(x+21,160),(x+15,362),(x+1,480),(x-15,362)], fill="#bcad90")
        d.polygon([(x-12,163),(x+11,164),(x+1,471)], fill="#f2f1e9")
        d.line((x-6,165,x-2,435), fill="#dad3bb", width=5)
        for y in (163,168,220,233):
            d.line((x-19,y,x+17,y), fill="#887d67", width=2)
    return age(page, 373, .172)


@design
def pipettes_top():
    page, d = surface(465, 680)
    text(d, 234, 68, "Macro", 96, RED, "bold")
    d.rectangle((51,110,382,142), outline=RED, width=2)
    text(d, 214, 124, "LABORATORY PIPETTE TIPS", 18, RED, "bold")
    for i in range(4):
        y=219+i*96
        d.polygon([(38,y-22),(41,y+24),(435,y+102)], fill="#beac90")
        d.line((40,y-12,399,y+93), fill=PAPER, width=6)
    text(d, 58, 637, "50 pcs.", 21, INK)
    return age(page)


@design
def adhesive_pack():
    page, d = surface(317,301,"#e4bc55")
    for i, ink in enumerate(("#f7dc7f","#eb9973","#dd755a","#413631")):
        d.line((7,99+i*7,307,137+i*7), fill=ink, width=3)
    text(d,163,76,"Post-it",55,INK,"bold")
    text(d,154,193,"NOTES",27,INK,"bold")
    text(d,151,228,"3 × 3 in    •    76 × 76 mm",17,INK)
    text(d,283,276,"3M",27,RED,"bold")
    return age(page)


@design
def foil_end():
    page,d=surface(218,245, "#19376c")
    text(d,110,61,"Reynolds",40,PAPER,"italic",width=203)
    text(d,114,102,"Wrap",49,PAPER,"italic")
    d.polygon([(0,213),(217,121),(217,244),(0,244)],fill=RED)
    text(d,142,204,"75",36,PAPER,"bold")
    return age(page)


@design
def scale_ticks():
    page,d=surface(1764,163, "#a8acaa")
    for i in range(290):
        top=3+(29 if i%5 else 41 if i%10 else 56)
        x=6*(i+1)
        d.line((x,1,x,top), fill=INK, width=1)
        if not i%10:
            text(d,x,71,str(i//10),19,INK)
    text(d,1179,122,"STAINLESS  STEEL",26,INK,"bold")
    text(d,65,118,"mm",16,INK)
    return age(page,376,.082)


@design
def hepa_top():
    """Abrasion in the aisle-facing half and deposits around the beaker station."""
    from PIL import Image, ImageDraw
    w, h = 3192, 746
    x = np.linspace(-1.22,1.22,w)[None, :]
    y = np.linspace(.585,.017,h)[:, None]
    rng = np.random.default_rng(387)
    marks = 3.9*np.cos(44*y-71*x)*np.exp(-((x-.5)/.24)**2-((y-.34)/.152)**2)
    for scale, amount in ((54,2.07),(11,1.84),(4,1.37)):
        block = rng.normal(0.,amount,(h//scale,w//scale)).astype("float32")
        marks += np.asarray(Image.fromarray(block).resize((w,h),Image.Resampling.BICUBIC))
    for cx, cy, rad in ((.572,.179,.0498),(.492,.296,.0501),(.616,.306,.052),
                        (.713,.134,.034),(.823,.171,.034),(-.317,.302,.016)):
        d = np.hypot(x-cx,y-cy)
        trace = np.exp(-((d-rad+.000084*marks)/.0012)**2)
        marks += trace*np.clip(13.2+2.68*marks,0.,30.)
    value = np.clip(marks + rng.normal(192.,.67,marks.shape),114.,237.)
    page = Image.fromarray(value.astype("uint8")).convert("RGB")
    d = ImageDraw.Draw(page, "RGBA")
    for i in range(1467):
        u, v = rng.normal(1524,407), rng.normal(445,101)
        extent = min(197,rng.weibull(.825)*19.)
        t = rng.normal(0., .121) if i%3 else rng.uniform(0., pi)
        d.line((u,v,u+np.cos(t)*extent,v+np.sin(t)*extent),fill=(222,219,206,73+i%101))
    for i in range(321):
        u, v = rng.normal(1724,74),rng.normal(553,83)
        a = rng.exponential(.62)
        d.ellipse((u-a,v-a,u+a,v+a),fill=(119,93,36,int(rng.integers(81,207))))
    return page


def finish(materials):
    """Give rolled sheet its brushed reflections and zinc its coarse spangle."""
    beaker_salts(materials["clouded_boro"])
    tree = materials["decal_litho_hepa_top"].node_tree
    nodes, link = tree.nodes, tree.links.new
    inputs = nodes["Principled BSDF"].inputs
    inputs["Anisotropic"].default_value = .52
    steel = nodes["Image Texture"].outputs[0]
    rough = nodes["Map Range"]
    for name, value in (("From Min",.412),("From Max",.824),("To Min",.125),("To Max",.434)):
        rough.inputs[name].default_value = value
    link(steel, rough.inputs["Value"])
    grain = nodes.new("ShaderNodeVectorMath")
    grain.location = (-942,308)
    grain.operation = "MULTIPLY"
    grain.inputs[1].default_value = (.017, 1.74, 1.)
    link(nodes["Texture Coordinate"].outputs["Object"], grain.inputs[0])
    link(grain.outputs[0], nodes["Noise Texture"].inputs["Vector"])
    nodes["Bump"].inputs["Distance"].default_value = .000009

    tree = materials["decal_litho_vents"].node_tree
    bump = tree.nodes["Bump"]
    bump.inputs["Strength"].default_value = .94
    bump.inputs["Distance"].default_value = .025
    tree.links.new(tree.nodes["Image Texture"].outputs[0], bump.inputs["Height"])

    tree = materials["galvanized"].node_tree
    nodes, link = tree.nodes, tree.links.new
    inputs = nodes["Principled BSDF"].inputs
    # The crystals vary in orientation and have ragged, interlocking edges.
    warp = nodes.new("ShaderNodeVectorMath")
    warp.location = (-798,633)
    warp.operation = "SCALE"
    link(nodes["Noise Texture.001"].outputs["Color"], warp.inputs[0])
    warp.inputs["Scale"].default_value = .00571
    nodes["Noise Texture.001"].inputs["Scale"].default_value = 263.
    source = nodes.new("ShaderNodeVectorMath")
    source.location = (-611, 728)
    source.operation = "ADD"
    link(nodes["Texture Coordinate"].outputs["Object"],source.inputs[0])
    link(warp.outputs[0],source.inputs[1])
    crystal = nodes.new("ShaderNodeTexVoronoi")
    crystal.location = (-421,754)
    crystal.inputs["Scale"].default_value = 178.
    link(source.outputs[0],crystal.inputs["Vector"])
    link(crystal.outputs["Color"],inputs["Anisotropic Rotation"])
    inputs["Anisotropic"].default_value = .513
    inputs["Metallic"].default_value = .826
    nodes["Bump"].inputs["Distance"].default_value = .000014
    link(crystal.outputs["Color"],nodes["Map Range"].inputs[0])
    nodes["Map Range"].inputs["To Min"].default_value = .241
    nodes["Map Range"].inputs["To Max"].default_value = .414
    color = inputs["Base Color"].links[0].from_node
    link(crystal.outputs["Color"],color.inputs[0])
    color.color_ramp.elements[0].color = (.51,.51,.476,1.)
    color.color_ramp.elements[1].color = (.66,.663,.638,1.)


def beaker_salts(material):
    """A patchy deposit on the inside floor, thinning towards the clean rim."""
    nodes, link = material.node_tree.nodes, material.node_tree.links.new
    local = nodes.new("ShaderNodeTexCoord")
    local.location = (-1089, 122)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-853, 385)
    grain.inputs["Scale"].default_value = 105.
    grain.inputs["Detail"].default_value = 6.
    grain.inputs["Roughness"].default_value = .729
    grain.inputs["Distortion"].default_value = .43
    link(local.outputs["Object"], grain.inputs["Vector"])
    xyz = nodes.new("ShaderNodeSeparateXYZ")
    xyz.location = (-845, 54)
    link(local.outputs["Object"], xyz.inputs[0])
    density = nodes.new("ShaderNodeMath")
    density.location = (-566, 246)
    density.operation = "MULTIPLY_ADD"
    link(xyz.outputs["Z"], density.inputs[0])
    density.inputs[1].default_value = -12.8
    link(grain.outputs["Fac"], density.inputs[2])
    inputs = nodes["Principled BSDF"].inputs
    inputs["IOR"].default_value = 1.47
    for j, (name, low, high) in enumerate((("Transmission Weight", 1., .26), ("Roughness", .036, .318))):
        response = nodes.new("ShaderNodeMapRange")
        response.location = (-335, 394-j*280)
        response.interpolation_type = "SMOOTHSTEP"
        response.inputs["From Min"].default_value = .467
        response.inputs["From Max"].default_value = .561
        response.inputs["To Min"].default_value = low
        response.inputs["To Max"].default_value = high
        link(density.outputs[0], response.inputs["Value"])
        link(response.outputs[0], inputs[name])
