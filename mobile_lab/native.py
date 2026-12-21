"""Install the original instrument meshes and physical controls in room coordinates."""
from pathlib import Path
import math
import xml.etree.ElementTree as ET

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "wafer": "009_wafer_transfer/wafer_transfer.xml",
    "spin": "012_spin_coater/spin_coater.xml",
    "mla": "016_mla/mla.xml",
    "xetch": "017_etcher_2/etcher_2.xml",
    "sink_1": "018_sink_1/sink_1.xml",
    "sink_2": "019_sink_2/sink_2.xml",
    "plates": "020_multi_hotplate/multi_hotplate.xml",
}
SECTIONS = ("default", "asset", "worldbody", "contact", "tendon", "actuator", "equality", "sensor")
REFS = ("name", "joint", "joint1", "joint2", "body1", "body2", "site", "geom1", "geom2",
        "mesh", "material", "texture", "tendon", "site1", "site2")


def numbers(v):
    return " ".join(f"{float(x):.10g}" for x in v)


def install(root, name, pos=(0,0,0), *, prefix="", omit=(), yaw=0., drives=()):
    source = ROOT / SOURCES[name]
    doc = ET.parse(source)
    meshdir = source.parent / doc.find("compiler").get("meshdir", "")
    for mesh in doc.findall("asset/mesh[@file]"):
        mesh.set("file", str(meshdir / mesh.get("file")))
    world = doc.find("worldbody")
    for parent in world.iter():
        for item in list(parent):
            if item.get("name") in (*omit, "base__Floor") or item.tag in ("camera", "light"):
                parent.remove(item)
    turn = Rotation.from_euler("z", yaw)
    for obj in world:
        offset = np.fromstring(obj.get("pos", "0 0 0"), sep=" ")
        obj.set("pos", numbers(turn.apply(offset) + pos))
        if yaw:
            if "quat" in obj.attrib:
                q = np.fromstring(obj.get("quat"), sep=" ")
                local = Rotation.from_quat(np.roll(q, -1))
            else:
                local = Rotation.from_euler("XYZ", np.fromstring(obj.attrib.pop("euler","0 0 0"), sep=" "))
            obj.set("quat", numbers(np.roll((turn * local).as_quat(), 1)))
    used = {g.get("mesh") for g in world.iter("geom")}
    for tag in SECTIONS:
        section = doc.find(tag)
        if section is None or tag == "sensor":
            continue
        for obj in section:
            if obj.tag == "mesh" and obj.get("name") not in used:
                continue
            if tag == "actuator" and obj.get("name") not in drives:
                continue
            for element in obj.iter():
                for attr in REFS:
                    key = element.get(attr)
                    if key:
                        element.set(attr, prefix + key)
                for attr in ("class", "childclass"):
                    key = element.get(attr)
                    if key:
                        element.set(attr, name + "/" + key)
            root.find(tag).append(obj)


def document():
    root = ET.Element("mujoco", model="Mobile laboratory")
    ET.SubElement(root, "compiler", angle="radian", autolimits="true", fusestatic="false")
    option = ET.SubElement(root, "option", timestep=".001", integrator="implicitfast",
                           iterations="60", cone="elliptic", impratio="20", tolerance="1e-9")
    ET.SubElement(option, "flag", multiccd="enable")
    ET.SubElement(root, "size", memory="96M")
    ET.SubElement(root, "statistic", extent="5", center="0 -1.5 1")
    visual = ET.SubElement(root, "visual")
    ET.SubElement(visual, "map", znear=".0015", zfar="4")
    ET.SubElement(visual, "quality", offsamples="2", shadowsize="2048")
    ET.SubElement(visual, "global", offwidth="1280", offheight="960", elevation="-24")
    ET.SubElement(visual, "headlight", ambient=".29 .29 .29", diffuse=".37 .37 .37")
    for tag in SECTIONS:
        ET.SubElement(root, tag)
    return root
