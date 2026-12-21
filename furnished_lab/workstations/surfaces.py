"""Place rooms.scene equipment in an existing MJCF without altering its dynamics.

Each rigid part keeps its analytic collision shapes and compound inertia.
Only the rendered surfaces are batched by finish. The generated files have
content-addressed names, so concurrent model builds can share them.
"""
from collections import defaultdict
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

from rooms import legends
from rooms.dynamics import inertia, numbers, quaternion, shape_geom
from rooms.geometry import surface
from rooms.recording import output_file
from rooms.scene import rotation


_visual = ContextVar("prop_visuals", default=True)


@contextmanager
def visible(enabled):
    """Skip rendering assets during a physics-only build."""
    reset = _visual.set(enabled)
    try:
        yield
    finally:
        _visual.reset(reset)


def scene_name(name):
    return "scene/" + name.removeprefix("scene/")


def _cache(data, ext):
    key = sha256(data).hexdigest()[:24]
    path = Path(tempfile.gettempdir()) / ("lab-finish-" + key + ext)
    if not path.exists():
        with output_file(path) as out:
            out.write_bytes(data)
    return path


def _texture(source):
    if isinstance(source, Image.Image):
        buf = BytesIO()
        source.save(buf, "PNG")
        return _cache(buf.getvalue(), ".png")
    return Path(source)


@lru_cache(maxsize=128)
def _design(style):
    from rooms.artwork import DESIGNS
    image = DESIGNS[style]()
    # Sample paper grain at the scale visible on these small bench props.
    if style in ("decal_grid_paper", "decal_wax_label", "decal_lens_wipes",
                 "decal_marker", "decal_tip_stock"):
        image.thumbnail((512,512), Image.Resampling.LANCZOS)
    return _texture(image)


def _finish(asset, key, material, textures):
    source = textures.get(key)
    if source is not None:
        image = _texture(source)
    elif material.style.startswith("decal_"):
        image = _design(material.style)
    else:
        image = None
    digest = sha256(f"{material!r}{image.name if image else ''}".encode()).hexdigest()[:10]
    name = f"scene/{key}/{material.style}/{material.emission:.3g}/{digest}"
    if asset.find(f"material[@name='{name}']") is not None:
        return name
    rgba = (*material.rgb, 1 - .76*material.transmission)
    texture = {}
    if image is not None:
        with Image.open(image) as im:
            alpha = "A" in im.getbands()
        ET.SubElement(asset, "texture", name=name, type="2d", file=str(image),
                      nchannel="4" if alpha else "3", vflip="true")
        rgba = (1., 1., 1., .98 if alpha else 1.)
        texture["texture"] = name
    ET.SubElement(asset, "material", name=name, rgba=numbers(rgba),
                  metallic=numbers(material.metal), roughness=numbers(material.rough),
                  specular=numbers(.08 + .45*material.metal),
                  shininess=numbers((1.-material.rough)**2),
                  emission=numbers(min(.95, material.emission)), **texture)
    return name


def _batch(parts):
    """MuJoCo MSH stores vertices, optional normals and UVs, then triangles."""
    vertices, normals, uv, triangles = [], [], [], []
    offset = 0
    for part in parts:
        v, faces, n = surface(part)
        vertices.append(v)
        if n is not None:
            normals.append(n)
        if part.uv is not None:
            uv.append(part.uv)
        elif part.mat.startswith("display_"):
            # rooms.props.monitor models the LCD in the XZ plane.
            xz = v[:, [0, 2]]
            uv.append((xz-xz.min(axis=0))/np.ptp(xz, axis=0))
        indices = [(f[0], f[i], f[i+1]) for f in faces for i in range(1, len(f)-1)]
        triangles.append(np.asarray(indices, dtype=np.int32) + offset)
        offset += len(v)
    if len(normals) != len(parts):
        normals = []
    if uv and len(uv) != len(parts):
        raise ValueError(f"Incomplete texture coordinates for {parts[0].mat}")
    header = struct.pack("<4i", offset, offset if normals else 0,
                         offset if uv else 0, sum(map(len, triangles)))
    arrays = [np.vstack(batch).astype("<f4").tobytes()
              for batch in (vertices, normals, uv) if batch]
    return _cache(header + b"".join(arrays) + np.vstack(triangles).astype("<i4").tobytes(), ".msh")


def _print(node, asset, body, materials):
    # An equipment readout here shows its authored value. Live instrument
    # measurements belong to the independent task monitor.
    labels = [replace(p, kind="text") for p in body.parts if p.kind in ("text", "readout")]
    if not labels:
        return
    room = SimpleNamespace(materials=materials, bodies={body.name: replace(body, parts=labels)})
    pieces = legends.labels(room, "text")
    keys = sorted({key for key, _, _ in pieces[body.name]})
    if not keys:
        return
    path, cells, width, height = legends.atlas(keys)
    temporary = ET.Element("asset")
    legends.print_mesh(room, temporary, {"room/"+body.name: node},
                       path.stem, pieces, path, cells, width, height)
    for item in temporary:
        if asset.find(f"{item.tag}[@name='{item.get('name')}']") is None:
            asset.append(item)


def add_body(root, body, materials, *, parent=None, attach=False, textures=None):
    """Build a rooms.scene.Body in metres. Its pose is relative to parent.

    An unattached dynamic prop gets a free joint or its specified body.joint.
    attach=True adds shapes to the existing parent and preserves its inertia.
    Optional texture overrides map material keys to images or PNG paths.
    """
    asset, world = root.find("asset"), root.find("worldbody")
    name = scene_name(body.name)
    if parent is None:
        if body.parent:
            parent = world.find(f".//body[@name='{scene_name(body.parent)}']")
            if parent is None:
                raise ValueError(f"Unknown parent {body.parent} of {name}")
        else:
            parent = world
    pose = dict(pos=numbers(body.pos), quat=numbers(quaternion(rotation(body.rot))))
    if attach:
        node = ET.SubElement(parent, "frame", **pose) if any(body.pos) or any(body.rot) else parent
    else:
        node = ET.SubElement(parent, "body", name=name, **pose)
        if body.mass:
            if body.joint:
                spec = {k: v if isinstance(v, str) else numbers(v) for k,v in body.joint.items()}
                ET.SubElement(node, "joint", name=name, **spec)
            elif parent is world:
                ET.SubElement(node, "freejoint", name=name)
            inertia(node, body)

    groups = defaultdict(list)
    for i,part in enumerate(body.parts):
        if part.collide:
            shape_geom(asset, node, body, replace(part, mat=None), f"{name}/contact/{i}", False)
            node[-1].attrib.update(contype="1", conaffinity="1")
        if part.mat and part.kind not in ("text", "readout"):
            groups[part.mat].append(part)
    if _visual.get():
        for key, parts in groups.items():
            material = _finish(asset, key, materials[key], textures or {})
            path = _batch(parts)
            mesh = path.stem
            if asset.find(f"mesh[@name='{mesh}']") is None:
                ET.SubElement(asset, "mesh", name=mesh, file=str(path), inertia="shell")
            ET.SubElement(node, "geom", type="mesh", name=f"{name}/surface/{key}",
                          mesh=mesh, material=material, group="2", mass="0",
                          contype="0", conaffinity="0")
        _print(node, asset, body, materials)
    return node
