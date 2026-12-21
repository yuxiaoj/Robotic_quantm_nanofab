"""Bake the Cycles worktop's colour layers for the MuJoCo camera renderer."""
from hashlib import sha256
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

from . import fabrication_wear, laminate
from .screens import SCREEN_DIR, save_texture


def albedo(room):
    """Mix linear colours in desk coordinates and encode the result as sRGB."""
    left, right, front, back = room.desk
    size = (2048, round(2048 * (back - front) / (right - left)))
    if room.name in laminate.PALETTE:
        image = laminate.wear_map(room).resize(size, Image.Resampling.LANCZOS)
        layers = np.asarray(image, dtype=np.float32) / 255
        colors = laminate.PALETTE[room.name]
    else:
        # Blender's image buffer starts at the front of the bench. In the
        # PNG, row zero is the back edge, just as in laminate.wear_map.
        marks = fabrication_wear.handling_pixels(room)[::-1, :, :3]
        weights = np.float32(fabrication_wear.STAIN_WEIGHTS) * fabrication_wear.DESK_STRENGTH
        stain = np.einsum("ijk,k->ij", marks, weights)
        image = Image.fromarray(stain).resize(size, Image.Resampling.LANCZOS)
        layers = np.clip(np.asarray(image), 0, 1)[:, :, None]
        colors = (fabrication_wear.STAIN,)

    base = np.asarray(room.materials[room.desk_mat].rgb, dtype=np.float32)
    rgb = np.where(base <= .04045, base / 12.92, ((base + .055) / 1.055)**2.4)
    for i, color in enumerate(colors):
        rgb = rgb + layers[:, :, i:i+1] * (np.float32(color) - rgb)
    encoded = np.where(rgb <= .0031308, 12.92 * rgb, 1.055 * rgb**(1 / 2.4) - .055)
    # MuJoCo lights the encoded texture directly. Match the desk tones
    # across the benchtop gallery cameras under the native lighting.
    bias = {"nikon": (3, 11, 30), "zeiss": (11, 12, 11),
            "bonder": (54, 44, 31), "transfer": (-21, -20, -22)}
    pixels = np.round(255 * encoded) + np.float32(bias[room.name])
    return Image.fromarray(pixels.clip(0, 255).astype(np.uint8))


def add(room, asset, nodes):
    """Only the visual slab uses this material. The bench collider is separate."""
    from .dynamics import PREFIX

    if not room.desk:
        return
    name = PREFIX + "desk"
    slab = nodes[name].find(f"geom[@name='{name}/0']")
    # Keep a previous export's albedo usable if bounds or generators change.
    variant = repr((room.name, room.desk, room.materials[room.desk_mat])).encode()
    mask = laminate if room.name in laminate.PALETTE else fabrication_wear
    key = sha256(variant + Path(__file__).read_bytes() + Path(mask.__file__).read_bytes())
    path = SCREEN_DIR / ("worktop_" + key.hexdigest()[:16] + ".png")
    if not path.exists():
        save_texture(albedo(room), path)

    # A box with texuniform=false projects its full XY extents onto the
    # texture, with image row zero at +Y. Mesh UVs require the opposite flip.
    tag = PREFIX + "worktop"
    ET.SubElement(asset, "texture", name=tag, type="2d", file=str(path))
    base = asset.find(f"material[@name='{slab.get('material')}']")
    finish = dict(base.attrib, name=tag, texture=tag, rgba="1 1 1 1", texuniform="false")
    ET.SubElement(asset, "material", finish)
    slab.set("material", tag)


# One 40 cm square, with a 25 mm lattice. The tap centres are in world XY
# even where the upper attoDRY board is split into four separate plates.
PITCH = .025
CELLS = 16


def periodic_grain(rng, size, layers, contrast=1.):
    """Grain at several scales with a two-pixel halo for periodic interpolation."""
    for width, height, strength in layers:
        noise = rng.normal(0, strength * contrast, (height, width))
        grid = Image.fromarray(np.pad(noise.astype(np.float32), 2, mode="wrap"))
        yield np.asarray(grid.resize((size, size), Image.Resampling.BICUBIC,
                                     box=(2, 2, 2+width, 2+height)))


def tap_map(dark):
    """Steel grain, marks left by post mounts and the lip of each drilled tap."""
    pixels = 96
    size = CELLS*pixels
    rng = np.random.default_rng(491)
    metal = np.full((size,size), 49. if dark else 174., dtype=np.float32)
    layers = ((23,19,6), (98,129,4), (67,size,2.2), (size,size,1.6))
    for grain in periodic_grain(rng, size, layers, .65 if dark else 1.):
        metal += grain
    scrapes = Image.new("L",(size,size),128)
    draw = ImageDraw.Draw(scrapes)
    for _ in range(80):
        x,y = (rng.integers(1,CELLS-1,2)+.5)*pixels
        start = rng.uniform(0,360)
        r = rng.choice([.25,.51,.81])*pixels + rng.uniform(-1,1)
        draw.arc((x-r,y-r,x+r,y+r),start,start+rng.uniform(40,240),int(rng.integers(139,154)))
    for _ in range(1600):
        at = rng.uniform(0,size,2)
        end = at + rng.normal(0,34,2)
        draw.line([tuple(at),tuple(end)],int(rng.integers(103,158)))
    metal += np.asarray(scrapes,dtype=np.float32) - 128

    # Cycles uses a 2.64–3.02 mm dark aperture and a bevel out to 3.74 mm.
    # Bake the directional rim into the colour pass of the fixed-function viewer.
    offset = (np.arange(pixels)+.5-pixels/2)*(1000*PITCH/pixels)
    x,y = np.meshgrid(offset,offset)
    r = np.hypot(x,y)
    fade = np.clip((r-2.64)/.38,0.,1.)
    fade = np.tile(fade*fade*(3-2*fade),(CELLS,CELLS))
    profile = np.exp(-((r-3.14)/.29)**2)
    rim = profile*((.63*x-.78*y)*17. + (19. if dark else -8.))
    tone = (11*(1-fade) + fade*metal + np.tile(rim,(CELLS,CELLS)))
    return Image.fromarray(tone.clip(0,255).astype(np.uint8))


def board_surface(size, radius, origin, dark):
    """Tessellate the top for per-vertex illumination under the rack strips."""
    from .geometry import box

    vertices, quads, normal = box(tuple(size),radius)
    faces = [f for f in quads if not np.all(normal[list(f),2]==1.)]
    uv = np.zeros((len(vertices),2))
    top = size[:2]/2-radius

    def spans(half):
        a = half-PITCH*.5
        return np.r_[-half,np.linspace(-a,a,1+int(np.ceil(2*a/.0625))),half]

    x,y = np.meshgrid(*map(spans,top))
    v = np.column_stack((x.ravel(),y.ravel(),np.full(x.size,size[2]/2)))
    n = np.tile([0.,0.,1.],(x.size,1))
    ids = len(vertices)+np.arange(x.size).reshape(x.shape)
    faces.extend(zip(ids[:-1,:-1].ravel(),ids[:-1,1:].ravel(),
                     ids[1:,1:].ravel(),ids[1:,:-1].ravel()))
    xy = v[:,:2]
    if not dark:
        # Main table edges fall exactly on the lattice. Leave a clean
        # perimeter without clipping a row of taps in half.
        xy = np.clip(xy, .005-top, top-.005)
    coord = ((xy+origin[:2])/PITCH+.5)/CELLS
    return np.vstack((vertices,v)),faces,np.vstack((normal,n)),np.vstack((uv,coord))


def tapped_boards(xml, spec):
    """Replace flat hole decals in the native renderer. Contact slabs stay intact."""
    from .dynamics import PREFIX, mesh_asset, numbers

    root = ET.fromstring(xml)
    asset = root.find("asset")
    materials = set()
    for body in spec["bodies"]:
        plates = [part for part in body["draw"] if part[3] in ("holes","blackholes")]
        if not plates:
            continue
        frame = root.find(f".//body[@name='{body['id']}']")
        for i,plate in enumerate(plates):
            shape, pos, q, kind = plate
            tag = PREFIX+"taps_"+kind
            dark = kind=="blackholes"
            if tag not in materials:
                stamp = sha256(Path(__file__).read_bytes()).hexdigest()[:16]
                path = SCREEN_DIR / f"{kind}_{stamp}.png"
                if not path.exists():
                    save_texture(tap_map(dark), path)
                ET.SubElement(asset,"texture",name=tag,type="2d",file=str(path),vflip="true")
                color = ".93 .96 1 1" if dark else ".62 .61 .59 1"
                ET.SubElement(asset,"material",name=tag,texture=tag,rgba=color,
                              specular=".95",shininess=".08" if dark else ".22",metallic=".8")
                materials.add(tag)
            body["draw"].remove(plate)
            _,w,d,h,r = spec["shapes"][shape]
            size = .001*np.array([w,d,h])
            origin = .001*(np.array(pos) + body["pos"])
            name = PREFIX+body["id"]+"/plate_"+str(i)
            mesh_asset(asset,name,*board_surface(size,.001*max(.17,r),origin,dark))
            ET.SubElement(frame,"geom",name=name,type="mesh",mesh=name,material=tag,
                          pos=numbers(.001*np.array(pos)),quat=numbers(q),
                          contype="0",conaffinity="0",mass="0",group="2")
    return ET.tostring(root,encoding="unicode")
