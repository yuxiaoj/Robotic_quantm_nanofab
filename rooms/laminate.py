"""Non-repeating marks in bench and room coordinates.

Red measures exposed undercoat, green marks adhesive, and blue stores
shallow grooves. Foreground wear clusters follow the Nikon and Zeiss photos.
"""
from math import cos, pi, sin

import numpy as np

# Linear RGB for the three consecutive layers of wear.
PALETTE = {
    "nikon": ((.050, .032, .018), (.255, .172, .090), (.170, .120, .065)),
    "zeiss": ((.121, .104, .086), (.038, .035, .031), (.067, .064, .062)),
}


def foot_traffic(room):
    """Shoe rubber and arcs swept out by rolling stools on a waxed floor."""
    from PIL import Image, ImageDraw, ImageFilter

    left, right, front, back = room.bounds
    scale = 920
    marks = Image.new("L", (round((right-left)*scale), round((back-front)*scale)))
    pen = ImageDraw.Draw(marks)
    rng = np.random.default_rng(sum(room.name.encode()))
    stool = room.bodies["lab_stool"].pos[:2]
    seat = (0., room.desk[2]-.29)
    entrance = ((left+right)/2, front+.62)

    def drag(pos, direction, length, width, bend, density):
        c,s = cos(direction),sin(direction)
        for i in range(round(width*scale)):
            # Uneven parallel striations which fade at the ends of a scrape.
            cut = min(.40, abs(rng.normal(0,.12)))
            along = np.linspace(cut-.5, .5-rng.uniform(0,.25), 23)
            cross = i/scale + (2*along)**2*bend
            x = pos[0] + length*along*c - cross*s
            y = pos[1] + length*along*s + cross*c
            points = list(zip((x-left)*scale, (back-y)*scale))
            strength = density*rng.uniform(.22,1.)
            for start,end,t in zip(points,points[1:],along):
                pen.line((start,end), round(strength*(1-3.6*t*t)))

    for i in range(174):
        u = rng.uniform(0,1)
        end = stool if i%3 else entrance
        pos = np.asarray(seat) + u*np.subtract(end,seat) + rng.normal(0,.43,2)
        angle = rng.uniform(-pi,pi)
        if i%6:
            drag(pos, angle, rng.uniform(.018,.14), rng.uniform(.002,.020),
                 rng.uniform(-.01,.01), rng.uniform(34,173))
        else:
            # Castor pairs roll side-by-side. The rubber mostly dulls the wax.
            length, sag = rng.uniform(.16,.47), rng.uniform(-.064,.064)
            shift = .023*np.array([-sin(angle),cos(angle)])
            for at in (pos,pos+shift):
                drag(at,angle,length,.009,sag,rng.uniform(19,74))
    return marks.filter(ImageFilter.GaussianBlur(.48))


def wear_map(room):
    from PIL import Image, ImageDraw, ImageFilter

    pale = room.name == "nikon"
    x0, x1, y0, y1 = room.desk
    scale = 4000
    w = round((x1 - x0) * scale)
    h = round((y1 - y0) * scale)
    rng = np.random.default_rng(218 if pale else 250)

    def point(x, y):
        return ((x - x0) * scale, (y1 - y) * scale)

    def spots(pencil, x, y, r, n, ink, angle):
        # Accumulating uneven polygons yields islands of chipped enamel.
        directions = np.arange(11) * (2 * pi / 11)
        u, v = np.cos(directions), np.sin(directions)
        for i in range(n):
            dx, dy = rng.normal(size=2) * r
            px, py = point(x + dx * cos(angle) - .47 * dy * sin(angle),
                           y + .47 * dy * cos(angle) + dx * sin(angle))
            size = r * min(.57, .045 + rng.exponential(.13)) * scale
            radius = size * rng.uniform(.43, 1.12, len(directions))
            region = list(zip(px + u * radius, py + v * radius))
            pencil.polygon(region, fill=int(ink * rng.uniform(.49, 1.)))

    chips = Image.new("L", (w, h))
    brush = ImageDraw.Draw(chips)
    if pale:
        for x, y, radius in ((.13,-.33,.015), (.242,-.338,.012), (.253,-.351,.006),
                             (.283,-.35,.004), (.037,-.275,.008), (.409,-.342,.005),
                             (.51,-.311,.010), (.676,-.225,.006), (-.19,-.338,.005)):
            spots(brush, x, y, radius, 75, 235, rng.uniform(-.5, .5))
    for i in range(104 if pale else 22):
        y = y0 + rng.exponential(.011 if i % 5 else .16)
        spots(brush, rng.uniform(x0, x1), y, rng.uniform(.001, .008),
              rng.integers(4,40), 185, rng.uniform(-.32,.32))

    adhesive = Image.new("L", (w,h))
    brush = ImageDraw.Draw(adhesive)
    for i in range(64 if pale else 34):
        x, y = rng.uniform(x0, x1), rng.normal(-.185, .15)
        spots(brush, x, y, rng.uniform(.004,.038), 65, 108, rng.uniform(-pi,pi))
    # Faint boundaries where sample tapes and a bottle stood.
    for x,y in ((.17,-.211),(-.154,-.31),(.318,.084)):
        a = np.array(point(x,y))
        edges = np.array([[0,0],[.055,.006],[.052,.029],[-.003,.023],[0,0]])
        brush.line([tuple(a+v*scale) for v in edges], fill=112, width=8)
    for x,y in ((.173,-.135),(-.13,-.26),(.715,-.178)):
        cx, cy = point(x,y)
        radius = rng.uniform(.024,.039) * scale
        for dx,opacity in ((0,220),(6,134)):
            a = ((cx-radius+dx,cy-radius),(cx+radius+dx, cy+radius))
            brush.arc(a, rng.uniform(-61,13), 215, opacity, width=5)
    adhesive = adhesive.filter(ImageFilter.GaussianBlur(3.6))
    grooves = Image.new("L", (w,h))
    brush = ImageDraw.Draw(grooves)
    for i in range(370):
        x, y = rng.uniform(x0, x1), rng.normal(-.218, .162)
        angle = rng.uniform(-pi, pi)
        # Objects leave families of parallel cuts, many shorter than a mm.
        for j in range(rng.integers(3, 19)):
            u, v = (x,y) + rng.normal(size=2)*.009
            length = rng.exponential(.01)
            a = angle + rng.normal(0,.031)
            brush.line([point(u,v), point(u+length*cos(a),v+length*sin(a))],
                       fill=int(rng.uniform(26,170)), width=1 if j else 2)
    return Image.merge("RGB", (chips,adhesive,grooves))
