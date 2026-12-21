"""Photolithography motors, passive counterbalances and safety interlocks."""
import math
import xml.etree.ElementTree as ET

import numpy as np

from .litho_writer import PLATEN_TOP, TRAVEL
from .litho_microscope import FOCUS_PITCH, STAGE_PITCH
from .litho_objectives import INDEX_TOLERANCE, LENSES, PIVOT, TILT
from .litho_cleaners import KEYS, numeral_font


def complete_model(r, root, visual):
    from ..dynamics import numbers, section
    from ..scene import rotation
    from .assembly import index_spring
    from .litho_coater import CHUCK_Z, WAFER_THICKNESS
    from .litho_wash import apply_inertia

    bodies={b.get("name").removeprefix("room/"): b for b in root.iter("body")}
    apply_inertia(r, bodies)
    index_spring(root, bodies["optiphot"], bodies["optiphot_nosepiece"],
                 PIVOT, rotation((-TILT, 0, 0)), len(LENSES), ".070")
    # Resolve landing within a small fraction of the wafer's thickness.
    # The PTFE land yields more at first contact than the metal XY platen.
    for name, stiffness in (("spin_chuck/6", ".90"), ("writer_x/1", ".995")):
        face = root.find(f".//geom[@name='room/{name}']")
        face.attrib.update(priority="1", solref=".002 1", solimp=f"{stiffness} .999 .000035")
    # Counterbalances hold doors, scope adjustments and the shower valve at rest.
    for name in ("shower_lever","writer_hatch","ember_head","coater_lid","optiphot_nosepiece",
                 "optiphot_lift","optiphot_y","optiphot_x","slide_clip",
                 "optiphot_x_dial","optiphot_y_dial",
                 *(f"hood_{i}_sash" for i in range(1,6))):
        bodies[name].set("gravcomp","1")
    if "reagent_cart" in bodies:
        for geom in bodies["reagent_cart"].iter("geom"):
            geom.set("priority","1")
    # A static housing is welded to world. MuJoCo ordinarily filters a
    # moving joint from its parent, but deliberately exempts world joints.
    # Suppress only mating parts (hinge barrels, panel cutouts, guide rails).
    for name in ("writer_hatch","writer_y","optiphot_nosepiece","optiphot_lift",
                 "coater_lid","spin_chuck","spin_start","spin_stop","ohaus_temp",
                 "ohaus_speed","ember_head","ember_cover","branson_switch",
                 *(name+"_"+key for name in ("bath","creworks") for key in KEYS)):
        ET.SubElement(section(root,"contact"),"exclude",body1="room/"+name,
                      body2="room/"+r.bodies[name].parent)

    def drive(kind, name, **parameters):
        ET.SubElement(section(root,"actuator"),kind,name=name,joint="room/"+name,**parameters)

    for name,travel in TRAVEL.items():
        drive("position",name,kp="17500",kv="580",ctrlrange=numbers(travel),forcerange="-24 24")
    stroke=numbers(r.bodies["ember_head"].joint["range"])
    drive("position","ember_head",kp="4200",kv="110",ctrlrange=stroke,forcerange="-22 22")
    drive("position","pump_switch",kp=".049",kv=".00014",ctrlrange="0 .39")
    drive("velocity","spin_chuck",kv=".007",ctrlrange="0 629",forcerange="-.065 .065")
    for name in ("spin_chuck", *(f"cart_{axis}_{i}" for axis in ("swivel","wheel") for i in range(4))):
        spindle=bodies[name].find("joint")
        spindle.set("limited","false")
        del spindle.attrib["range"]
    for name in ("spin_start","spin_stop"):
        bodies[name].set("gravcomp","1")
    eq=section(root,"equality")
    # Express gear errors in radians. With millimetre-pitch drives and
    # light dials this avoids excessive compliance under finger torque.
    ET.SubElement(eq,"joint",name="rack_focus",joint1="room/optiphot_focus",
                  joint2="room/optiphot_lift",polycoef=f"0 {1/FOCUS_PITCH} 0 0 0",
                  solref=".004 1",solimp=".995 .999 .0001")
    for axis in ("x","y"):
        stage="room/optiphot_"+axis
        ET.SubElement(eq,"joint",name="rack_"+axis,joint1=stage+"_dial",
                      joint2=stage,polycoef=f"0 {1/STAGE_PITCH} 0 0 0",
                      solref=".003 1",solimp=".999 .999 .00001")
    height=CHUCK_Z+WAFER_THICKNESS/2
    ET.SubElement(eq,"weld",name="chuck_vacuum",active="false",body1="room/spin_chuck",
                  body2="room/litho_wafer",relpose=f"0 0 {height} 1 0 0 0",
                  torquescale=".03",solref=".002 .73",solimp=".998 .999 .0001")


class Controls:
    """Commands use metres for stages, RPM for the spinner and 0/1 for switches."""

    def __init__(self, env):
        from .litho_coater import CHUCK_Z, LID_ANGLE, WAFER_THICKNESS
        self.lid_angle=LID_ANGLE
        self.half_thickness=WAFER_THICKNESS*.5
        self.seat=CHUCK_Z+self.half_thickness
        self.env=env
        self.data=env.data
        self.vacuum=env.model.equality("chuck_vacuum").id
        self.disk=self.data.body("room/litho_wafer")
        self.rotor=self.data.body("room/spin_chuck")
        self.platen=self.data.body("room/writer_x")
        self.cables={name: tuple(env.model.equality(f"cable/{name}/{end}").id
                                 for end in ("start","end"))
                     for name,cable in env.room.cables.items() if cable.start and cable.end}

    def reset(self):
        self.env.model.eq_data[self.vacuum,3:10]=(0.,0.,self.seat,1.,0.,0.,0.)
        self.target_rpm=0.
        self.requested_spin=False
        self.last_start=False
        self.pump_command_until=0.
        self.writer_armed=False
        self.wafer_offset=None
        self.exposure_s=0.
        self.uv_on=False
        self.last_uv=False
        self.ohaus_c=21.
        self.corning_c=21.
        self.baths={name:{"temperature_c":21.,"target_c":35.,"heating":False,
                          "remaining_s":50.,"cycle_s":50.,"running":False,"awake":name=="bath"}
                    for name in ("bath","creworks")}
        self.pressed=set()

    def joint(self, name):
        return self.data.joint("room/"+name).qpos[0]

    def power(self, name):
        if name not in self.cables:
            return False
        a,b=self.cables[name]
        return bool(self.data.eq_active[a] and self.data.eq_active[b])

    def set(self, name, value):
        value=float(value)
        if not math.isfinite(value):
            raise ValueError("Instrument commands require finite numbers")
        if name in ("pump", "exposure"):
            if value not in (0.,1.):
                raise ValueError(f"{name} accepts 0 or 1")
            if name=="pump":
                self.data.actuator("pump_switch").ctrl[0]=.39*value
                self.pump_command_until=self.data.time+.08
            else:
                if value and not self.writer_armed:
                    self.wafer_offset=self.disk.xpos-self.platen.xpos
                self.writer_armed=bool(value)
            return
        if name=="spin_rpm":
            if not 0.<=value<=6000.:
                raise ValueError("Spin range is 0 to 6000 RPM")
            self.target_rpm=value
            self.requested_spin=value>0
            return
        if name in ("bath_c","creworks_c"):
            if not 21.<=value<=80.:
                raise ValueError("Water bath targets range from 21 to 80 °C")
            self.baths[name[:-2]].update(target_c=value, heating=value>21., awake=True)
            return
        if name in ("bath_s","creworks_s"):
            if not 0<=value<=5999 or not value.is_integer():
                raise ValueError("Set the cleaner timer in whole seconds from 0 to 5999")
            self.baths[name[:-2]].update(remaining_s=value,cycle_s=value,running=value>0,awake=True)
            return
        if name in (*TRAVEL,"ember_head"):
            actuator=self.env.model.actuator(name)
            lo,hi=actuator.ctrlrange
            if not lo<=value<=hi:
                raise ValueError(f"{name} range is {lo} to {hi} m")
            self.data.actuator(name).ctrl[0]=value
            return
        raise ValueError(f"Unknown instrument command {name}")

    def pumping(self):
        return self.power("pump_ac") and self.power("coater_vacuum") and self.joint("pump_switch")>.195

    def writer_online(self):
        return self.power("writer_mains") and self.power("desktop_mains") and self.power("writer_link")

    def printer_ready(self):
        return bool(self.power("ember_mains") and self.joint("ember_cover")<=.046)

    def seated(self):
        """Check the wafer's lower plane over the chuck's outer sealing ring."""
        dx,dy,dz=self.disk.xpos-self.rotor.xpos
        nx,ny,nz=self.disk.xmat[2::3]
        if math.hypot(dx,dy)>=.0018 or abs(nz)<.99:
            return False
        # The chuck rotates around vertical. Resolve the lower wafer plane
        # at its axis, accounting for eccentricity, tilt and either face up.
        gap=dz-self.seat+self.half_thickness*(1.-1./abs(nz))+(nx*dx+ny*dy)/nz
        rise=.018*math.hypot(nx,ny)/abs(nz)
        return abs(gap)+rise<=.000030 and gap-rise<=.000001

    def spinner(self):
        import mujoco as mj
        d=self.data
        if d.time>=self.pump_command_until:
            # The rocker is bistable. A robot can move it through the center.
            d.actuator("pump_switch").ctrl[0]=.39 if self.joint("pump_switch")>.195 else 0.
        if not self.pumping():
            d.eq_active[self.vacuum]=False
        elif (not d.eq_active[self.vacuum] and abs(d.joint("room/spin_chuck").qvel[0])<.25
              and self.seated()):
            # Vacuum holds the actual lateral offset and orientation. A
            # slightly eccentric load travels in a circle as the chuck turns.
            local=self.rotor.xmat.reshape(3,3).T @ (self.disk.xpos-self.rotor.xpos)
            pose=self.env.model.eq_data[self.vacuum]
            pose[3:5]=local[:2]
            offset=np.empty(4)
            mj.mju_negQuat(offset,self.rotor.xquat)
            mj.mju_mulQuat(pose[6:10],offset,self.disk.xquat)
            d.eq_active[self.vacuum]=True
        pressed=self.joint("spin_start")>.00088
        if pressed and not self.last_start:
            self.target_rpm=self.target_rpm or 1200.
            self.requested_spin=True
        self.last_start=pressed
        if (not self.power("spinner_ac") or self.joint("coater_lid")+self.lid_angle>.033
                or not d.eq_active[self.vacuum] or self.joint("spin_stop")>.00083):
            self.requested_spin=False
        d.actuator("spin_chuck").ctrl[0]=self.target_rpm*math.pi/30 if self.requested_spin else 0.

    def wafer_in_writer(self):
        """Check both rim heights of the lower face against the flat platen."""
        dx, dy, dz = self.disk.xpos - self.platen.xpos
        if math.hypot(dx, dy) >= .06:
            return False
        nx, ny, nz = self.disk.xmat[2::3]
        gap = dz - PLATEN_TOP - self.half_thickness*abs(nz)
        rise = .0254*math.hypot(nx, ny)
        return abs(gap)+rise <= .000030 and gap-rise <= .000001

    def heat_baths(self,dt):
        edges=set()
        for name,bath in self.baths.items():
            powered=self.power(name+"_mains")
            if not powered:
                bath.update(heating=False,running=False,awake=name=="bath")
            for key in KEYS:
                joint=name+"_"+key
                if self.joint(joint)<.00074:
                    continue
                edges.add(joint)
                if joint in self.pressed or not powered:
                    continue
                bath["awake"]=True
                if key=="heat":
                    bath["heating"]=not bath["heating"]
                elif key=="up":
                    bath["target_c"]=min(80.,bath["target_c"]+1.)
                elif key=="down":
                    bath["target_c"]=max(21.,bath["target_c"]-1.)
                elif key=="run":
                    if bath["remaining_s"]<=0:
                        bath["remaining_s"]=bath["cycle_s"]
                    bath["running"]=bath["remaining_s"]>0 and not bath["running"]
                else:
                    change=60. if key=="add_time" else -60.
                    duration=min(5999.,max(0.,bath["remaining_s"]+change))
                    bath.update(remaining_s=duration,cycle_s=duration)
            if bath["running"]:
                bath["remaining_s"]-=dt
                if bath["remaining_s"]<.5*dt:
                    bath.update(remaining_s=0.,running=False)
            target=bath["target_c"] if bath["heating"] else 21.
            delta=target-bath["temperature_c"]
            rate=min(.042 if name=="bath" else .018,delta/24.) if delta>0 else delta/1300.
            bath["temperature_c"]+=dt*rate
        self.pressed=edges

    def before_step(self):
        dt=self.env.model.opt.timestep
        self.spinner()
        pressed=self.joint("uv_switch")>.00142
        if pressed and not self.last_uv:
            self.uv_on=not self.uv_on
        self.last_uv=pressed
        if not self.power("uv_mains") or not self.power("uv_dc"):
            self.uv_on=False
        online=self.writer_online()
        if not online:
            for name in TRAVEL:
                self.data.actuator(name).ctrl[0]=self.joint(name)
        if not self.printer_ready():
            self.data.actuator("ember_head").ctrl[0]=self.joint("ember_head")
        if self.writer_armed:
            shifted=np.linalg.norm(self.disk.xpos-self.platen.xpos-self.wafer_offset)>.00036
            if not online or self.joint("writer_hatch")>.018 or shifted or not self.wafer_in_writer():
                self.writer_armed=False
            else:
                # Integrate open-shutter time only while the coupon passes below the lens.
                column=self.data.body("room/writer")
                tip=column.xpos+column.xmat.reshape(3,3)[:,1]*.294
                if np.linalg.norm(self.disk.xpos[:2]-tip[:2])<.0254:
                    self.exposure_s+=dt
        dial=max(0.,self.joint("ohaus_temp")-.09)/4.64
        target=21.+479.*dial if self.power("hotplate_ac") else 21.
        self.ohaus_c+=dt*(target-self.ohaus_c)/(58. if target>self.ohaus_c else 190.)
        dial=max(0.,self.joint("corning_temp")-.09)/4.626
        target=21.+459.*dial if self.power("corning_ac") else 21.
        self.corning_c+=dt*(target-self.corning_c)/(63. if target>self.corning_c else 180.)
        self.heat_baths(dt)

    def observe(self):
        from .litho_hoods import GAPS
        turn = -self.joint("optiphot_nosepiece")*len(LENSES)/math.tau
        slot = round(turn)
        mag = LENSES[slot % len(LENSES)][0] if abs(turn-slot)<INDEX_TOLERANCE else None
        air=self.joint("hood_4_valve_red")>.026
        values={
            "pump_on":bool(self.pumping()),
            "chuck_vacuum":bool(self.data.eq_active[self.vacuum]),
            "lid_angle_rad":float(self.joint("coater_lid")+self.lid_angle),
            "spinning":bool(self.requested_spin),
            "spinner_on":self.power("spinner_ac"),
            "blower_on":bool(air and self.power("blower_air") and self.joint("air_trigger")>.049),
            "coater_purge":bool(air and self.power("coater_purge")),
            "spin_rpm":float(self.data.joint("room/spin_chuck").qvel[0]*30/math.pi),
            "wafer_in_writer":bool(self.wafer_in_writer()),
            "writer_online":self.writer_online(),
            "display_on":all(self.power(k) for k in self.env.room.powered["decal_litho_screen"]),
            "fridge_on":self.power("fridge_mains"),
            "ember_ready":self.printer_ready(),
            "ember_head_m":float(self.joint("ember_head")),
            "writer_x_m":float(self.joint("writer_x")),
            "writer_y_m":float(self.joint("writer_y")),
            "writer_closed":bool(self.joint("writer_hatch")<=.018),
            "uv_on":self.uv_on and self.power("uv_mains") and self.power("uv_dc"),
            "writer_armed":bool(self.writer_armed),
            "exposure_s":float(self.exposure_s),
            "objective_mag":mag,
            "focus_mm":float(self.joint("optiphot_lift")*1000),
            "optiphot_x_mm":float(self.joint("optiphot_x")*1000),
            "optiphot_y_mm":float(self.joint("optiphot_y")*1000),
            "lamp":float(max(0.,self.joint("lamp_knob"))/4.81 if self.power("lamp_mains")
                         and self.power("reflected_lamp") else 0.),
            "ohaus_c":float(self.ohaus_c),
            "ohaus_on":self.power("hotplate_ac"),
            "ohaus_stir_rpm":float(max(0.,self.joint("ohaus_speed"))*317 if self.power("hotplate_ac") else 0.),
            "corning_c":float(self.corning_c),
            "corning_on":self.power("corning_ac"),
            "branson_on":bool(self.power("branson_mains") and self.joint("branson_switch")>.21),
            "drain_rad":float(self.joint("creworks_drain")),
        }
        for name,bath in self.baths.items():
            power=self.power(name+"_mains")
            values[name]=dict(bath,powered=power,running=power and bath["running"],
                              heating=power and bath["heating"],awake=power and bath["awake"])
        for i,gap in enumerate(GAPS,1):
            values[f"hood_{i}_gap_m"]=float(gap+self.joint(f"hood_{i}_sash"))
        return values


def writer_status(values):
    if not values.get("writer_online",True):
        return "Offline"
    if not values.get("writer_closed",True):
        return "Door open"
    if values["writer_armed"]:
        return "Exposing"
    return "Ready" if values["wafer_in_writer"] else "Idle"


def fields(values):
    rpm=values["spin_rpm"]
    ohaus=values["ohaus_c"]
    corning=values["corning_c"]
    active_spinner=values["pump_on"] and values.get("spinner_on",True)
    result={"spin_display":f"{round(rpm)} RPM" if active_spinner else "",
            "corning_display":f"{corning:3.0f}" if values.get("corning_on",True) and corning>21.04 else "",
            "ohaus_display":f"{ohaus:.0f} °C" if values.get("ohaus_on",True) and ohaus>21.04 else ""}
    screen=values.get("display_on",True)
    active=screen and values.get("writer_online",True)
    result["writer_status"]=writer_status(values) if screen else ""
    result["writer_dose"]=f"{values['exposure_s']:.3f}" if active else ""
    for axis in ("x","y"):
        pos=1000*values.get(f"writer_{axis}_m",0.)
        result["writer_stage_"+axis]=f"{pos:.3f}" if active else ""
    for name in ("bath","creworks"):
        bath=values[name]
        show=bath.get("powered",True) and bath.get("awake",name=="bath" or bath["heating"])
        minutes,seconds=divmod(math.ceil(bath.get("remaining_s",50.)-1e-7),60)
        result[name+"_sensor"]=f"{bath['temperature_c']:.0f}" if show else ""
        result[name+"_target"]=f"{bath['target_c']:.0f}" if show else ""
        result[name+"_remaining"]=f"{minutes:02}{seconds:02}" if show else ""
    return result


def readouts(env):
    return fields(env.readings())


def sync(room,state):
    import bpy
    numeral_font()
    for key,value in fields(state["readings"]).items():
        bpy.data.objects["Inscription · "+key].data.body=value
    for name,brightness in diodes(state["readings"]).items():
        inputs=bpy.data.materials["Room · "+name].node_tree.nodes["Principled BSDF"].inputs
        inputs["Emission Strength"].default_value=brightness


def diodes(values):
    active={"diode_uv":14.*values.get("uv_on",False),
            "diode_corning":3.7*values.get("corning_on",True),
            "diode_writer":17.*values["writer_armed"]}
    for mag,_ in LENSES:
        active[f"objective_{mag}"]=144.*values["lamp"] if mag==values["objective_mag"] else 0.
    for name in ("bath","creworks"):
        bath=values[name]
        power=bath.get("powered",True)
        active[name+"_heat_led"]=16.*(power and bath["heating"])
        active[name+"_run_led"]=16.*(power and bath.get("running",False))
    return active


def raster(env):
    from . import inspection
    inspection.raster(env)
    for name,brightness in diodes(env.readings()).items():
        material=env.model.mat("room/"+name)
        env.model.mat_emission[material.id]=min(1.,brightness)
