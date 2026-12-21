"""Export a measured MuJoCo room with relative asset paths."""
import os
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from .recording import output_file


def asset_files(root):
    """Resolve MJCF's compiler directories before moving the XML."""
    compiler = root.find("compiler")
    attrs = compiler.attrib if compiler is not None else {}
    shared = attrs.pop("assetdir", "")
    meshdir = Path(attrs.pop("meshdir", shared))
    texturedir = Path(attrs.pop("texturedir", shared))
    strip = attrs.pop("strippath", "false") == "true"
    for node in root.iter():
        if node.tag not in ("mesh", "texture", "hfield", "skin"):
            continue
        directory = texturedir if node.tag == "texture" else meshdir
        for key, value in node.items():
            # A cube texture may specify fileup, filedown, etc.
            if key.startswith("file") and value:
                file = directory / (Path(value).name if strip else value)
                # Preserve the basename, which can also be an implicit asset name.
                yield node, key, file.parent.resolve() / file.name


def bundle(root, destination):
    """Keep distinct meshes with the same basename in separate directories."""
    directories = {}
    members = {}
    with ZipFile(destination, "w", ZIP_DEFLATED, compresslevel=3, strict_timestamps=False) as archive:
        for node, key, source in asset_files(root):
            if source not in members:
                group = directories.setdefault(source.parent, len(directories))
                name = f"assets/{group}/{source.name}"
                archive.write(source, name)
                members[source] = name
            node.set(key, members[source])
        with archive.open("room.xml", "w") as stream:
            ET.ElementTree(root).write(stream, encoding="utf-8")


def coefficients(values):
    return " ".join(format(v, ".17g") for v in values.flat)


def physical_defaults(root, model, data):
    """MuJoCo stores socket, clamp and servo settings outside its keyframes."""
    import mujoco as mj
    from .dynamics import section

    for node in root.findall("equality/*[@name]"):
        i = model.equality(node.get("name")).id
        node.set("active", "true" if data.eq_active[i] else "false")
        if node.tag == "joint":
            node.set("polycoef", coefficients(model.eq_data[i, :5]))
        elif node.tag == "weld" and node.get("relpose"):
            node.set("relpose", coefficients(model.eq_data[i, 3:10]))

    # Bench fixtures can turn off position drives. Arms also add a load
    # compensation torque that only a general affine servo can express.
    for node in root.findall("actuator/*[@name]"):
        i = model.actuator(node.get("name")).id
        node.set("group", str(model.actuator_group[i]))
        gain, bias = model.actuator_gainprm[i], model.actuator_biasprm[i]
        if node.tag == "position" and (bias[0] or not gain[0]):
            node.tag = "general"
            for attr in ("kp", "kv", "dampratio"):
                node.attrib.pop(attr, None)
            node.set("biastype", "affine")
        if node.tag == "general":
            node.set("gainprm", coefficients(gain))
            node.set("biasprm", coefficients(bias))
    option = section(root, "option")
    if model.opt.enableflags & mj.mjtEnableBit.mjENBL_MULTICCD:
        section(option, "flag").set("multiccd", "enable")
    mask = model.opt.disableactuator
    if mask:
        disabled = [str(i) for i in range(mask.bit_length()) if mask & (1 << i)]
        option.set("actuatorgroupdisable", " ".join(disabled))

    # Released optical sleeves lose gravity compensation and gain viscous drag.
    for node in root.findall("worldbody//body[@gravcomp]"):
        i = model.body(node.get("name")).id
        node.set("gravcomp", str(model.body_gravcomp[i]))
    for node in root.findall("worldbody//joint[@name]"):
        i = model.joint(node.get("name")).dofadr[0]
        node.set("damping", str(model.dof_damping[i]))
        node.set("frictionloss", str(model.dof_frictionloss[i]))


def optical_details(root, lab):
    """Bake the current iris leaves and slit widths driven by VisualMotion."""
    import numpy as np
    from scipy.spatial.transform import Rotation

    model, motion = lab.model, lab.motion
    nodes = {b.get("name"): b for b in root.iter("body")}
    for i, geom in enumerate(motion.ids):
        body = model.geom_bodyid[geom]
        parts = nodes[model.body(body).name].findall("geom")
        node = parts[geom - model.body_geomadr[body]]
        # Apply only the change in pose. A compiled mesh's local frame
        # includes a centring transform absent from the source XML.
        r = Rotation.from_quat(model.geom_quat[geom], scalar_first=True) * motion.r[i].inv()
        p = np.fromstring(node.attrib["pos"], sep=" ")
        q = Rotation.from_quat(np.fromstring(node.attrib["quat"], sep=" "), scalar_first=True)
        node.set("pos", coefficients(r.apply(p - motion.p[i]) + model.geom_pos[geom]))
        node.set("quat", coefficients((r * q).as_quat(scalar_first=True)))


def write_xml(env, destination):
    """Append room/snapshot to the native keys and save XML or a portable ZIP."""
    from .dynamics import section

    root = ET.fromstring(env.xml)
    data = env.data
    physical_defaults(root, env.model, data)
    if getattr(env, "ceiling", None):
        env.ceiling.export(root)
    if env.lab and env.lab.motion:
        optical_details(root, env.lab)
    if env.displays:
        env.displays.export(root)
    snapshot = ET.SubElement(section(root, "keyframe"), "key", name="room/snapshot",
                             time=str(data.time))
    for attr, values in (("qpos", data.qpos), ("qvel", data.qvel), ("act", data.act),
                         ("ctrl", data.ctrl), ("mpos", data.mocap_pos), ("mquat", data.mocap_quat)):
        if values.size:
            snapshot.set(attr, coefficients(values))

    destination = Path(destination)
    directory = destination.parent.resolve()
    with output_file(destination) as target:
        if destination.suffix.lower() == ".zip":
            bundle(root, target)
        else:
            for node, key, source in asset_files(root):
                node.set(key, os.path.relpath(source, directory))
            ET.ElementTree(root).write(target, encoding="utf-8")
    print("Saved", destination)
