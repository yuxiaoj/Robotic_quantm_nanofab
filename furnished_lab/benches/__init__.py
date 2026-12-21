"""Furnish a mobile tweezer bench or Newport table after mobile_lab.cell.build."""
from dataclasses import replace
from xml.etree.ElementTree import SubElement

from rooms.scene import Room

from .. import workstations
from . import optics, probe, storage
from .hardware import palette


def shots(task, seed):
    optical = task.startswith("screw.")
    if task == "probe.measure":
        views = {}
    else:
        views = optics.shots() if optical else probe.shots()
    views.update(storage.shots())
    views.update(workstations.shots(task, seed))
    for view in views.values():
        view["hide_robot"] = True
    return views


def install_lead(root, room, lead):
    """Unplugging a lead releases the moulded connector with its jacket."""
    links = workstations.cable(root, lead.name, lead.points, radius=lead.radius,
                              rgba=(*room.materials[lead.mat].rgb, 1.),
                              start="scene/"+lead.start, end="scene/"+lead.end,
                              lock_start=lead.lock_start, lock_end=lead.lock_end)
    for side, link, at in (("start",links[0],(0.,0.,0.)),
                           ("end",links[-1],lead.points[-1]-lead.points[-2])):
        plug = room.bodies.get(lead.name+"_"+side+"_plug")
        if plug is None:
            continue
        # Links start world-aligned. The host turns only about vertical.
        yaw = room.bodies[plug.parent].rot[2]
        angle = (*plug.rot[:2], plug.rot[2]+yaw)
        housing = workstations.add_body(root,replace(plug,pos=at,rot=angle),
                                        room.materials,parent=link)
        SubElement(root.find("contact"),"exclude",
                   body1="scene/"+plug.parent, body2=housing.get("name"))


def decorate(root, task, seed):
    optical = task.startswith("screw.")
    r = Room("table" if optical else "wafer")
    palette(r)
    storage.storage(r, optical)
    if optical:
        # Keep the original body indices. Only the solid block approximating
        # the back-row optics and its corresponding surfaces are replaced.
        train = root.find("worldbody/body[@name='beamline']")
        for piece in train.findall("geom"):
            train.remove(piece)
        assets = root.find("asset")
        for mesh in assets.findall("mesh"):
            if mesh.get("name", "").startswith("beamline/"):
                assets.remove(mesh)
        optics.build(r)
    elif task == "probe.measure":
        probe.stock(r,handling=False)
    else:
        probe.build(r, seed)
    for body in r.bodies.values():
        if not body.terminal:
            workstations.add_body(root, body, r.materials)
    for lead in r.cables.values():
        install_lead(root, r, lead)
    workstations.console(root, "computer", (-1.75,.46,.900), yaw=.16, cart=True,
                          software="optics" if optical else "probe")
    return shots(task, seed)
