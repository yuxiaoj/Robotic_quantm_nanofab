"""Reuse room fittings in the unchanged instrument coordinate systems."""
from dataclasses import replace
from math import pi

from furnished_lab.workstations import add_body, cable
from mobile_lab.stations import point
from rooms import artwork, cleanroom, nanolab, nanolab_art
from rooms.scene import Room
from rooms.whole import litho_art, litho_props

artwork.DESIGNS.update(nanolab_art.DESIGNS)
artwork.DESIGNS.update(litho_art.DESIGNS)


def room(name):
    r = Room(name)
    cleanroom.palette(r)
    litho_props.palette(r)
    nanolab.palette(r)
    return r


def install(root, r, prefix, origin=None):
    """Turn freestanding props toward the aisle. @ parents are native bodies.

    Native moving parts get cosmetic trim in their own frame. A free prop
    needs a world-space pose, while its dials, hinges and plugs stay local.
    """
    world = root.find("worldbody")
    nodes = {}
    for key, part in r.bodies.items():
        body = replace(part, name=prefix + key, parent=None)
        attach = bool(part.parent and part.parent.startswith("@"))
        if attach:
            native = prefix + part.parent[1:]
            parent = world.find(f".//body[@name='{native}']")
            if parent is None:
                raise ValueError(f"Missing native body {native}")
            if part.mass or part.joint or any(p.collide for p in part.parts):
                raise ValueError(f"Instrument trim must be massless and visual: {key}")
        elif part.parent:
            parent = nodes[part.parent]
        else:
            parent = world
            if origin is not None:
                body.pos = point(origin, *part.pos)
                roll, pitch, yaw = part.rot
                body.rot = (roll, pitch, yaw + pi)
        nodes[key] = add_body(root, body, r.materials, parent=parent, attach=attach)
    for cord in r.cables.values():
        path = cord.points if origin is None else [point(origin, *p) for p in cord.points]
        cable(root, prefix + cord.name, path, start=nodes[cord.start].get("name"),
              end=nodes[cord.end].get("name"), radius=cord.radius,
              rgba=(*r.materials[cord.mat].rgb, 1), stiffness=cord.stiffness,
              lock_start=cord.lock_start, lock_end=cord.lock_end)


def cord(r, name, source, inlet, outlet, socket, via, radius=.0034, mat="rubber"):
    """An appliance cable with an overmoulded boot at each end.

    The appliance inlet faces back and the receptacle faces forward. Use a
    short ribbed tail on each plug so the first bend clears the case.
    """
    def plug(body, pos, sign):
        x, y, z = pos
        body.box((x, y + sign*.009, z), (.023, .023, .018), "plastic", .003, collide=False)
        for i in range(4):
            h = y + sign*(.022 + .003*i)
            body.cyl((x, h, z), radius + .0022 - .00036*i, .0034, mat,
                     .0006, (pi/2, 0, 0), False, n=16)
        return body.point((x, y + sign*.032, z))

    start = plug(source, inlet, 1)
    end = plug(outlet, socket, -1)
    r.cable(name, [start, *via, end], radius, mat, start=source.name, end=outlet.name)
