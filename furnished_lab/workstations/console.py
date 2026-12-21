"""Install a computer on the processing bench or a rolling instrument cart."""
import math
import xml.etree.ElementTree as ET

import numpy as np

from mobile_lab.process import WAFER_TASKS
from mobile_lab.process_demo import shot
from rooms import props
from rooms.scene import Room, rotation
from . import equipment, stands
from .cables import cable
from .displays import desktop
from .surfaces import _visual, add_body, scene_name


FAB = ((1.20, -4.16, .900), math.pi)
LAB = ((-1.75, .46, .900), .16)


def _views(pos, yaw, cart):
    axes = rotation(yaw)

    def view(title, eye, at, lens):
        return dict(shot(title, axes @ eye + pos, axes @ at + pos, lens), hide_robot=True)

    views = {
        "computer": view("Operator workstation", (.28,-1.06,.49), (0,-.006,.185), 37),
        "keys": view("Keyboard, mouse and PC", (-.01,-.49,.47), (.007,-.086,.016), 31),
        "display": view("Operator display", (.086,-.72,.275), (-.008,.118,.299), 49),
        "leads": view("Display and power connectors", (.452,.463,.373), (.129,.138,.123), 31),
    }
    if cart:
        views["computer_cart"] = view("Acquisition cart", (.59,-1.89,.11), (0,.01,-.220), 28)
    return views


def shots(task, seed):
    cart = not task.startswith("fab.")
    pos,yaw = LAB if cart else FAB
    return _views(pos,yaw,cart)


def _wire(root, room, name, start, via, end, radius):
    def terminal(device, port, heading, kind):
        heading += device.rot[2]
        out = rotation(heading)[:,1]
        tail = device.point(port) + equipment.PLUGS[kind][2]*out
        return scene_name(device.name), tail, out, heading

    left,a,u,angle1 = terminal(*start)
    right,b,v,angle2 = terminal(*end)
    points = [a,a+.020*u,*via,b+.020*v,b]
    links = cable(root,name,points,start=left,end=right,radius=radius,
                  lock_start=True,lock_end=True)
    for side,index,origin,angle,kind,socket in (
            ("start",0,(0,0,0),angle1,start[-1],left),
            ("end",-1,-.020*v,angle2,end[-1],right)):
        boot = equipment.connector(room, name+"/"+side+"_plug", origin, angle, kind)
        housing = add_body(root,boot,room.materials,parent=links[index])
        ET.SubElement(root.find("contact"),"exclude",body1=socket,body2=housing.get("name"))


def console(root, name, pos, yaw=0., software="optics", cart=False):
    """The operator faces local +Y. pos is the centre at tabletop height."""
    r = Room("console")
    axes = rotation(yaw)

    def point(x,y,z):
        return axes @ (x,y,z) + pos

    def route(points):
        return np.asarray(points) @ axes.T + pos

    if cart:
        stands.mobile_cart(r, name+"/cart", pos, yaw)
        bottom = .228-pos[2]
        power = equipment.backup_power(r, name+"/ups", point(0,.050,bottom), yaw)
    else:
        power = equipment.ground_outlet(r, name+"/outlet", point(-.046,.61,.24), yaw)
    monitor = props.monitor(r, name+"/display", point(-.008,.120,0), width=.505, rot=yaw,
                            display=software, height=.299, ports=("AC","USB-C","DP","HDMI"))
    equipment.screen_label(monitor,software)
    panel = "display_"+software
    r.material(panel, "ffffff", rough=.152, style=panel, emission=.64)
    keys = props.keyboard(r,name+"/keyboard",point(-.087,-.166,0),yaw+.018,
                          compact=True,chiclet=software in ("probe","mla"))
    equipment.mouse_mat(r, name+"/pad", point(.193,-.152,0),yaw-.027)
    props.mouse(r,name+"/mouse",point(.181,-.141,.0028),yaw-.194)
    pc = equipment.mini_pc(r, name+"/pc", point(.204,.057,0), yaw)
    textures = {panel:desktop(software)} if _visual.get() else {}
    for part in r.bodies.values():
        add_body(root,part,r.materials,textures=textures)
    # Slack at the front of the desk lets the keyboard slide sideways.
    _wire(root,r,name+"/usb",
          (keys,(.107,.071,.011),0,"boot"),
          route([(-.020,-.047,.003),(-.092,-.066,.0024),(-.181,-.070,.0024),
                 (-.224,-.054,.0024),(-.235,-.014,.0024),(-.207,.008,.0024),
                 (-.138,.009,.0024),(-.049,.006,.0024),(.016,.009,.004)]),
          (pc,(-.0786,-.040,.022),math.pi/2,"USB"), .00205)
    # The display's docking port powers the compact computer.
    _wire(root,r,name+"/video",
          (monitor,(.093,.035,.254),0,"USB-C"),
          route([(.100,.244,.224),(.123,.261,.170),(.157,.267,.082),
                 (.177,.253,.018),(.226,.230,.006)]),
          (pc,(.042,.0886,.026),0,"USB-C"), .00275)
    if cart:
        rear = [(.056,.305,.226),(.046,.359,.139),(.021,.376,-.044),
                (.026,.380,bottom+.286),(.016,.369,bottom+.102),(.017,.345,bottom+.107)]
        outlet = (power,(.026,.181,.148),0,"AC")
    else:
        rear = [(.055,.304,.209),(.032,.337,.132),(.012,.362,-.068),
                (-.002,.382,-.191),(-.014,.419,-.221),(-.022,.451,-.182),
                (-.026,.462,-.078),(-.024,.476,.144)]
        outlet = (power,(.023,-.0345,-.020),math.pi,"AC")
    _wire(root,r,name+"/power",
          (monitor,(.070,.035,.254),0,"IEC"), route(rear), outlet, .0036)
    return _views(pos,yaw,cart)


def decorate(root, task, seed):
    """Replace only the legacy fabrication display, keyboard and USB lead."""
    if not task.startswith("fab."):
        # The bench author installs the equipment when placing the cart.
        return shots(task,seed)
    world = root.find("worldbody")
    for item in ("display", "keyboard", "usb0"):
        world.remove(world.find(f"body[@name='{item}']"))
    for section, selection in (("equality","connect[@name='usb_socket']"),
                               ("contact","exclude[@body1='usb0']"),
                               ("contact","exclude[@body1='usb5']"),
                               ("asset","material[@name='loaded_job']"),
                               ("asset","texture[@name='loaded_job']")):
        parent = root.find(section)
        parent.remove(parent.find(selection))
    r = Room("console")
    add_body(root, stands.leaf(r), r.materials)
    return console(root,"computer",*FAB,software="xetch" if task in WAFER_TASKS else "mla")
