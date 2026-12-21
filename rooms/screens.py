"""Reconstruct display states and prepare the room's packed image textures."""
from base64 import b64encode
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .recording import output_file
from .scene import ROOT

RESOLUTION = (1920, 1080)
SCREEN_DIR = ROOT/"rooms/output/textures"


@lru_cache(maxsize=12)
def font(size):
    return ImageFont.truetype(str(ROOT/"assets/fonts/DejaVuSans.ttf"),size)


def camera_preview(sim, *, connected=True):
    """Pack a 16:9 desktop with the native camera port's unaltered square image."""
    return _encoded_png(camera_window(sim, connected=connected))


def camera_window(sim, *, connected=True):
    """Draw one measured exposure for both the room renderer and live sensors."""
    from tasks import sample_view

    image = Image.new("RGB", (704, 396), "#232a33")
    draw = ImageDraw.Draw(image)
    ink, muted = "#d9e4ee", "#abbcca"

    def text(x, y, value, size=11, color=ink):
        draw.text((x, y), value, font=font(size), fill=color)

    draw.rectangle((0, 0, 703, 20), fill="#c5d1de")
    text(9, 3, "Microscope camera", 11, "#273644")
    text(643, 3, "−     □     ×", 11, "#273644")
    text(9, 25, "File      View      Capture      Measure      Window      Help")
    draw.rectangle((4, 45, 482, 372), fill="#11171c")
    if not connected:
        draw.text((243,208), "No signal", fill=ink, font=font(19), anchor="mm")
        draw.ellipse((499,57,506,64), fill="#efaa70")
        text(517,52,"Camera disconnected",13)
        return image
    shot = sample_view(sim, channel="camera", size=320)
    pixels = shot["rgb"]
    image.paste(Image.fromarray(pixels), (84, 49))
    draw.ellipse((499, 57, 506, 64), fill="#6ee1bb")
    text(517, 52, "Live view", 13)
    mag = shot["magnification"]
    values = (
        ("Magnification", f"{mag:g}×" if mag else "—"),
        ("Field width", f"{shot['field_width_m']*1e6:.0f} µm" if mag else "—"),
        ("Camera port", f"{shot['camera_fraction']:.0%}"),
    )
    for line, (label, value) in enumerate(values):
        y = 84 + 28*line
        text(499, y, label, color=muted)
        text(609, y, value)
    text(499, 193, "RGB histogram", 12)
    draw.rectangle((499, 218, 683, 320), fill="#172029")
    for i in range(1, 4):
        draw.line((499, 320-25*i, 683, 320-25*i), fill="#2b3945")
    counts = np.array([np.bincount(channel.ravel(), minlength=256)
                       for channel in pixels.transpose(2, 0, 1)])
    x = np.linspace(500, 682, 256)
    for bins, color in zip(counts, ("#f37d7e", "#81dc9f", "#7aa7f7")):
        draw.line(list(zip(x, 318-95*bins/counts.max())), fill=color, width=1)
    for x, label in ((498, "0"), (582, "128"), (666, "255")):
        text(x, 325, label, 10, muted)
    draw.rectangle((0, 378, 703, 395), fill="#354250")
    text(9, 380, "320 × 320       RGB       24 bit", 10)
    text(621, 380, f"{shot['time_s']:.3f} s", 10)
    return image


def _encoded_png(image):
    data = BytesIO()
    image.save(data, format="PNG", compress_level=3)
    return b64encode(data.getvalue()).decode("ascii")


def ribbons(arcs):
    supersample=3
    im=Image.new("RGB",tuple(x*supersample for x in RESOLUTION),(4,6,13))
    draw=ImageDraw.Draw(im)
    paths=[
        ((.22,1.15),(.28,.77),(.319,.23),(.33,-.10), 37, (131,150,255)),
        ((-.06,.92),(.305,.61),(.57,.45),(.61,-.02), 21, (72,71,138)),
        ((.52,1.21),(.68,.9),(.99,.21),(1.04,-.05),47,(42,109,220)),
        ((.82,1.15),(.576,.62),(.70,.20),(.735,-.16),23,(122,160,255)),
        ((.35,1.25),(.45,.70),(.56,.86),(.52,1.15),18,(76,106,28)),
        ((-.12,.71),(.024,.86),(.08,.97),(.096,1.15),15,(117,75,119)),
    ]
    if arcs:
        paths=[
            ((.14,1.13),(.30,.41),(.61,.07),(.34,-.18),16,(42,98,118)),
            ((.31,1.08),(.62,.22),(.95,.55),(.48,-.15),18,(35,63,107)),
            ((.35,-.08),(.97,.16),(.36,.71),(1.05,.90),24,(201,146,131)),
            ((.9,1.07),(.53,.42),(.29,.69),(.39,-.16),22,(100,235,214)),
            ((.69,-.08),(.68,.08),(.61,.17),(.62,.365),22,(187,75,249)),
            ((-.1,.38),(.37,.53),(.25,-.12),(1.11,.79),27,(137,169,255)),
            ((.22,1.13),(.16,.25),(.53,.77),(.9,-.09),24,(77,206,251)),
            ((-.07,.46),(.11,.75),(.17,.87),(.3,1.26),21,(92,123,181)),
        ]
    t=np.linspace(0,1,900).reshape(-1,1)
    for i, (a,b,c,d,width,color) in enumerate(paths):
        xy = ((1-t)**3*a + 3*t*(1-t)**2*b + 3*t*t*(1-t)*c + t**3*d)*RESOLUTION
        dx,dy = np.gradient(xy,axis=0).T
        normal = np.column_stack((-dy,dx))/np.hypot(dx,dy)[:,None]
        edge = np.array(color) * (.32,.44,.67)
        if not arcs and i in (0,3):
            # The blue trails on the lab television have narrow violet fringes.
            edge = (194,46,176) if i == 0 else (99,52,224)
        stops = [-.56,-.48,-.36,-.21,.36,.48,.56]
        palette = np.array([(4,6,13), edge, edge, color, np.array(color)*.86,
                            np.array(color)*.68, (4,6,13)])
        samples = np.linspace(stops[0], stops[-1], 22)
        colors = np.column_stack([np.interp(samples, stops, channel) for channel in palette.T])
        half = xy + width*samples[0]*normal
        for location, rgb in zip(samples[1:], colors[1:]):
            other = xy + width*location*normal
            outline = np.vstack((half, other[::-1])) * supersample
            draw.polygon([tuple(x) for x in outline], tuple(rgb.astype(int)))
            half = other
    return im.resize(RESOLUTION,Image.Resampling.LANCZOS)


def taskbar(draw, title):
    """Draw the pinned tools and open windows along the edge of the monitor."""
    ink = "#dce1ec"
    draw.rectangle((0,1026,1919,1079), fill="#18191f")
    for x in (22,34):
        for y in (1041,1053):
            draw.rectangle((x,y,x+9,y+9), fill="#8acdf5")
    draw.ellipse((74,1041,89,1056), outline=ink, width=2)
    draw.line((88,1054,95,1062), ink, width=2)
    draw.rectangle((124,1042,151,1062), fill="#202024", outline=ink)
    draw.line([(129,1049),(133,1052),(129,1055)], ink, width=2)
    draw.line((138,1056,144,1056), ink, width=2)
    draw.rectangle((165,1028,338,1079), fill="#30343d")
    draw.rounded_rectangle((177,1043,189,1053), 2, fill="#ffc149")
    draw.rounded_rectangle((176,1046,202,1061), 3, fill="#e89623")
    draw.polygon([(179,1050),(204,1050),(201,1061),(176,1061)], fill="#ffd466")
    draw.text((214,1043), "Lab data", fill=ink, font=font(15))
    draw.rectangle((343,1028,600,1079), fill="#464e59")
    draw.line((343,1077,600,1077), fill="#68b4ed", width=3)
    draw.rounded_rectangle((353,1041,377,1064), 4, fill="#266fb0")
    draw.line([(355,1057),(361,1057),(364,1045),(367,1056),(375,1053)], ink, width=2)
    draw.text((386,1043), title+"  –  Acquisition", fill=ink, font=font(14))
    draw.line([(1650,1055),(1657,1049),(1664,1055)], ink, width=2)
    draw.rectangle((1690,1045,1707,1056), outline=ink)
    draw.line((1698,1056,1698,1060), ink, width=2)
    draw.line((1694,1060,1702,1060), ink)
    draw.polygon([(1722,1050),(1726,1050),(1732,1045),
                  (1732,1060),(1726,1055),(1722,1055)], ink)
    for radius in (6,10):
        draw.arc((1731-radius,1052-radius,1731+radius,1052+radius),-42,42,ink,width=2)
    draw.text((1763,1043), "ENG      14:36", fill=ink, font=font(15))
    draw.line((1905,1027,1905,1079), "#525762")


def acquisition(spectrum=False):
    """Illustrated application with sliver of desktop and a live-view frame."""
    im=Image.new("RGB",RESOLUTION,"#20252c")
    draw=ImageDraw.Draw(im)
    ink="#d8dbe2"

    def text(x,y,label,size=14,color=ink):
        draw.text((x,y),str(label),font=font(size),fill=color)

    draw.rectangle((0,0,1919,26),fill="#d9dbe7")
    title="Spectrometer" if spectrum else "Microscope camera"
    text(8,3,title+"   –   Acquisition",15,"#323746")
    for x,symbol in zip((1789,1839,1889),"−□×"):
        text(x,0,symbol,18,"#333a4b")
    text(11,32,"File      Edit      View      Capture      Process      Measure      Window      Help")
    draw.rectangle((1,54,1919,93),fill="#363e4b")
    for i,icon in enumerate("◩ ◰ ◫    + − ◎     ↔ ↕  △ ◌  □   ⇱ ⊕".split()):
        x=i*48
        draw.rounded_rectangle((9+x,61,43+x,87),radius=3,fill="#424c59")
        text(16+x,61,icon,18)
    draw.ellipse((746,68,757,79),fill="#df5c65")
    text(763,65,"Capture")
    text(861,65,"Fit to window    ▾")
    text(18,96,"Reference spectrum    ◦    CCD" if spectrum else "Live    ◦    USB Camera")
    draw.rectangle((31,126,1450,943),fill="#272d33")
    rng=np.random.default_rng(44)
    if spectrum:
        draw.rectangle((110,180,1405,860),fill="#182028")
        for x in range(110,1406,108):
            draw.line((x,180,x,860),fill="#354552")
            text(x-12,871,600+(x-110)//108*20)
        text(628,906,"Wavelength (nm)",18)
        for k in range(9):
            y=185+k*84
            draw.line((110,y,1405,y),fill="#354552")
            text(37,y-10,4000-500*k)
        x=np.arange(1280)
        y=834-rng.uniform(1,15,len(x))
        for pos,width,height in ((315,11,61),(389,6,514),(677,35,105),(796,15,439),(815,22,73)):
            y -= height*np.exp(-((x-pos)/width)**2)
        draw.line(list(zip(110+x,y)),fill="#8fe6ed",width=2)
    else:
        red="#e85463"
        draw.line((31,942,31,129,1450,129),fill=red,width=2)
        for i in range(102):
            x=34+14*i
            major=i%10==0
            draw.line((x,129,x,129+(22 if major else 8)),fill=red,width=2)
            if major:
                text(x-5,152,i*10,12,red)
            if i<57:
                y=148+14*i
                draw.line((31,y,31+(20 if major else 8),y),fill=red,width=2)
                if major:
                    text(54,y-6,i*10,12,red)
        for a,b in (((753,324),(762,497)),((395,461),(386,565))):
            draw.line((*a,*b),fill="#ea606e",width=3)
            for x,y in (a,b):
                draw.ellipse((x-3,y-3,x+3,y+3),outline=red)
        text(782,390,"L = 12.36 µm",14,"#f89fa9")
    draw.rectangle((1480,114,1908,987),fill="#303947")
    if spectrum:
        for row,(name,value) in enumerate((("Detector","CCD"),("Readout","Binned"),
                                           ("Columns","2048"),("Scale","Counts"),
                                           ("Horizontal","600–840 nm"))):
            y = 148+58*row
            text(1507,y,name,18)
            draw.rectangle((1694,y-7,1884,y+32),fill="#172637")
            text(1708,y,value,18)
        text(14,955,"Stored reference     •     Background subtracted")
    else:
        _camera_controls(draw,text,ink,rng)
    taskbar(draw, title)
    return im


def _camera_controls(draw,text,ink,rng):
    for y,s in ((132,"☑  Auto              Exposure               25 ms"),
                (187,"☐  Gain                                               1.00"),
                (242,"☑  White balance"),(305,"Levels    ·    RGB"),(547,"Image correction")):
        text(1508,y,s,16)
    draw.rectangle((1550,351,1884,512),fill="#17263d",outline="#63768e")
    for x in range(319):
        height=140*np.exp(-((x-47)/(8+.22*x))**2)*rng.uniform(.9,1.)
        draw.line((1560+x,501,1560+x,501-height),fill="#679cfa")
    for y in range(366,512,24):
        text(1509,y,510-y,12)
    for x in range(5):
        text(1550+x*80,517,x*64,13)
    for i,s in enumerate(("Red","Green","Blue","Hue","Gamma","Saturation","Contrast","Sharpness")):
        y=611+i*40
        color=("#e97878","#6cec9d","#a5bff7")[i] if i<3 else ink
        text(1506,y-8,s,15,color)
        x=1745+(i*i%6)*14
        draw.line((1632,y,1875,y),fill="#7e95af",width=4)
        draw.rectangle((x-4,y-10,x+4,y+10),fill="#becfda")
    text(14,955,"Ready      •      1920 × 1080     RGB     24 bit")
    text(1038,955,"Calibration    5×              100 %")


def create_displays(room,folder=SCREEN_DIR):
    """Generate portable PNGs once per display design, atomically across builds."""
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    for mat in room.materials.values():
        if not mat.style.startswith("display_"):
            continue
        path=folder/(mat.style+".png")
        kind=mat.style.removeprefix("display_")
        screen = None
        if kind in ("beaker", "wafer", "squeeze"):
            from .handling_screen import screen
        elif kind in ("mirror", "table"):
            from .photoptics_screen import screen
        elif kind in ("mla", "etcher_2", "multi_hotplate", "sink_1", "sink_2"):
            from .nanolab_art import screen
        source = Path(screen.__code__.co_filename if screen else __file__)
        if path.exists() and path.stat().st_mtime >= source.stat().st_mtime:
            continue
        if kind=="off":
            image=Image.new("RGB",(16,9),(0,0,0))
        elif kind in ("arcs","ribbons"):
            image=ribbons(kind=="arcs")
        elif kind in ("capture","spectrum"):
            image=acquisition(kind=="spectrum")
        elif screen:
            image = screen(kind)
        else:
            raise ValueError("Unknown display "+kind)
        save_texture(image,path)


def save_texture(image, path):
    with output_file(path) as target:
        image.save(target,format="PNG")


def create_decals(room, folder=SCREEN_DIR):
    """Prepare stock labels in the same cache as the bench displays."""
    from . import artwork
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    for mat in room.materials.values():
        if mat.style.startswith("decal_"):
            designs = getattr(room, "designs", None) or getattr(room.author, "DESIGNS", {})
            design = designs.get(mat.style) or artwork.DESIGNS[mat.style]
            source = getattr(getattr(design, "func", design), "__code__", None)
            stamp = Path(source.co_filename if source else artwork.__file__).stat().st_mtime
            path = folder / (mat.style+".png")
            if not path.exists() or path.stat().st_mtime < stamp:
                save_texture(design(), path)


def create_textures(room):
    from . import jacket_finish
    from .workstation_wear import ensure_maps
    create_displays(room)
    create_decals(room)
    if hasattr(room, "instruments"):
        from .whole.handling_map import prepare
        prepare()
    ensure_maps(room, SCREEN_DIR)
    if room.cables:
        jacket_finish.prepare(jacket_finish.missing_maps(room.cables.values()))
    if room.desk:
        from . import laminate
        masks = {"traffic": laminate.foot_traffic}
        if room.name in ("nikon","zeiss"):
            masks["wear"] = laminate.wear_map
        for name, design in masks.items():
            path = SCREEN_DIR / (name+"_"+room.name+".png")
            if not path.exists() or path.stat().st_mtime < Path(laminate.__file__).stat().st_mtime:
                save_texture(design(room),path)
