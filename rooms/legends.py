"""Print the same key legends, panel markings and labels in the MuJoCo viewer.

Batch the decals on each rigid part into one textured mesh. The underlying
keys and switches still supply the contact geometry.
"""
from collections import defaultdict
from functools import lru_cache
import hashlib
import json
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .scene import ROOT, TYPEFACES, Shape, rotation
from .screens import SCREEN_DIR, save_texture

# Em heights of the four faces for a unit label in studio.py, measured in
# Blender 4.2. Their shared centred baseline is 0.346 em below the origin.
EM = dict(sans=.944, bold=1.006, mono=1.141, hand=1.063)
PIXELS = 44
GUTTER = 5


@lru_cache(maxsize=4)
def face(style):
    return ImageFont.truetype(str(ROOT/"assets/fonts"/TYPEFACES[style]), PIXELS)


def atlas(keys):
    """Pack each distinct string, in its face and ink, with bleed for mipmaps."""
    width = 4096
    cells = {}
    x = y = row = 0
    for key in keys:
        text, style, _ = key
        bounds = face(style).getbbox(text,anchor="ls")
        left, top, right, bottom = bounds
        w,h = right-left+2*GUTTER, bottom-top+2*GUTTER
        if w > width:
            raise ValueError(f"Label too wide for print atlas: {text}")
        if x + w > width:
            x, y, row = 0, y+row, 0
        cells[key] = (x+GUTTER, y+GUTTER, bounds)
        x += w
        row = max(row,h)
    height = y+row
    # Profiles may change the label set. Keep each referenced atlas immutable
    # so previously exported XML always uses its original UV coordinates.
    data = json.dumps([PIXELS, width, height, list(cells.items())]).encode()
    path = SCREEN_DIR/("legends_"+hashlib.sha256(data).hexdigest()[:16]+".png")
    if not path.exists():
        sheet = Image.new("RGBA",(width,height))
        draw = ImageDraw.Draw(sheet)
        for (text,style,color),(x,y,bounds) in cells.items():
            l,t,r,b = bounds
            draw.rectangle((x-GUTTER, y-GUTTER, x+r-l+GUTTER-1, y+b-t+GUTTER-1),
                           fill=(*color,0))
            draw.text((x-l,y-t),text,font=face(style),anchor="ls",fill=(*color,255))
        save_texture(sheet,path)
    return path, cells, width, height


def labels(room, kind):
    pieces = defaultdict(list)
    for name,body in room.bodies.items():
        for part in body.parts:
            if part.kind!=kind:
                continue
            text,_,style = part.data
            color = tuple(round(c*255) for c in room.materials[part.mat].rgb)
            lines = text.splitlines()
            for i,line in enumerate(lines):
                if not line.strip():
                    continue
                dy = ((len(lines)-1)*.5-i)*1.60
                pieces[name].append(((line,style,color),part,dy))
    return pieces


def readout_rows(pieces):
    """Reserve fixed-width fields so a changed measurement needs no new mesh."""
    cells = {}
    for batch in pieces.values():
        for key,part,_ in batch:
            text,style,_ = key
            digits = 29 if text=="Meter bar" else 13
            w = round(face(style).getlength("0"*digits))
            cells[key] = (GUTTER, 72*len(cells)+GUTTER, (0,-44,w,13))
    return cells


def print_mesh(room, asset, nodes, name, pieces, path, cells, width, height):
    from .dynamics import PREFIX, shape_geom
    tag = PREFIX+name
    ET.SubElement(asset,"texture",name=tag,type="2d",file=str(path),vflip="true",nchannel="4")
    # MuJoCo assigns materials below 0.995 opacity to the alpha-blended pass.
    ET.SubElement(asset,"material",name=tag,texture=tag,rgba="1 1 1 .98",specular="0")
    for body,batch in pieces.items():
        points,faces,uv = [],[],[]
        for key,part,dy in batch:
            text,style,_ = key
            x,y,(l,t,r,b) = cells[key]
            align = {"LEFT":0., "CENTER":.5, "RIGHT":1.}[part.data[1]]
            advance = r-l if part.kind=="readout" else face(style).getlength(text)
            shift = -align*advance
            corners = np.array([(l,-b),(r,-b),(r,-t),(l,-t)],dtype=float)
            uv.extend((corners+[x-l,height-y+t])/[width,height])
            corners += [shift,-.346*PIXELS]
            corners *= EM[style]/PIXELS
            corners[:,1] += dy
            frame = rotation(part.rot)
            faces.append(tuple(range(len(points),len(points)+4)))
            points.extend(part.size[0]*corners @ frame[:,:2].T + part.pos)
        p = Shape("mesh",(0,0,0),(0,0,0),(),name,data=(points,faces,False),uv=uv)
        shape_geom(asset,nodes[PREFIX+body],room.bodies[body],p,PREFIX+body+"/"+name,True)


def add(room, asset, nodes):
    """Attach lettering to its body without changing mass or contacts."""
    printed = labels(room,"text")
    if printed:
        keys = sorted({k for batch in printed.values() for k,_,_ in batch})
        print_mesh(room,asset,nodes,"legends",printed,*atlas(keys))
    readouts = labels(room,"readout")
    if readouts:
        rows = readout_rows(readouts)
        blank = SCREEN_DIR/f"readouts_{len(rows)}.png"
        size = (1024,72*len(rows))
        if not blank.exists():
            save_texture(Image.new("RGBA",size),blank)
        print_mesh(room,asset,nodes,"readouts",readouts,blank,rows,*size)
