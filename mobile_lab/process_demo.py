"""Item-only checks. Transfers stage a tool and sample. Cycles run at the physics timestep."""
import math
import mujoco as mj
import numpy as np
from .process import Monitor, WAFER_TASKS, WET_TASKS, wet
from .stations import SPIN, point


def shot(title, eye, target, lens):
    return dict(title=title,eye=list(eye),target=list(target),lens=lens)


def shots(m,d,task,seed):
    wafer=task in WAFER_TASKS
    result = {
        "room":shot("Wafer processing" if wafer else "Photolithography",
                    (.29,-.49,1.45),(-.03,-3.92,1.14),19),
        "wet":shot("MSINK18" if wafer else "MSINK1",(-2.86,-2.93,1.63),(.15,.0,1.12),22),
        "bench":shot("Transfer station" if wafer else "Spin coater",
                    (1.08,-2.98,1.64),(1.93,-3.78,1.05),31),
        "instrument":shot("XETCH X3" if wafer else "MLA150",
                           (1.18,-1.87,1.67),(0,-3.93,1.00),30),
        "heat":shot("Four digital hotplates",(-2.69,-3.09,1.77),(-1.71,-3.94,1.07),32),
    }
    if hasattr(wet,"shots"):
        result.update(wet.shots(m,d,task,seed))
    return result


class Stages:
    def __init__(self,m,d,task,seed):
        self.m,self.d=m,d
        self.task,self.seed=task,seed
        self.monitor=Monitor(m,d,task,seed)
        self.memo={}

    def set(self,name,value):
        j=self.d.joint(name)
        if name not in self.memo:
            self.memo[name]=j.qpos.copy()
        j.qpos[:]=value
        j.qvel[:]=0.

    def put(self,joint,pos,q=(1,0,0,0)):
        self.set(joint,[*pos,*q])

    def advance(self,seconds):
        mj.mj_forward(self.m,self.d)
        for i in range(round(seconds/.01)):
            mj.mj_step(self.m,self.d,nstep=round(.01/self.m.opt.timestep))
            self.monitor.update(.01)
            if self.d.warning.number.any() or self.monitor.failure:
                raise ValueError((self.d.warning.number,self.monitor.score()))

    def snap(self):
        mj.mj_forward(self.m,self.d)
        self.monitor.update(.0)

    def press(self,key):
        self.set(key,.0034)
        self.snap()
        self.advance(.1)

    def require(self,state):
        if state not in self.monitor.events:
            raise ValueError((state,self.monitor.score(),self.monitor.display()))

    def stage_wafer_grip(self, center):
        self.put("pick/pose",center+[0,.0425,0],(.5,-.5,-.5,-.5))
        self.set("pick/bend_R",.0601)

    def pickup(self):
        wafer=self.monitor.wafer
        p=self.monitor.home
        if not wafer:
            self.set("box_cover",1.9)
        lifted=p+[0,0,.046]
        self.put("sample_pose",lifted)
        if wafer:
            self.stage_wafer_grip(lifted)
        else:
            self.put("pick/pose",lifted-[0,0,.00052])
            for side in "LR":
                self.set("pick/bend_"+side,.02865)
        self.snap()
        self.require("sample_picked_up")
        yield shot("100 mm wafer" if wafer else "10 mm chip",
                   lifted+[.18,.25,.21],lifted,53 if wafer else 96)
        self.set("pick/pose",self.memo["pick/pose"])
        for k in self.memo:
            if k.startswith("pick/bend"):
                self.set(k,0.)

    def bake(self):
        self.set("plate/dial4",.825)
        p=self.d.geom("bake3").xpos+[0,0,.00228]
        self.put("sample_pose",p)
        self.advance(138)
        self.require("baked")
        yield shot("60 s at 90 °C",p+[.32,.39,.34],p,44)

    def etch(self):
        p=self.d.geom("etch_seat").xpos+[0,0,.00177]
        self.set("x/hood",.39)
        self.set("x/viewport",1.66)
        self.put("sample_pose",p)
        self.snap()
        self.advance(.20)
        self.require("wafer_in_chamber")
        yield shot("Wafer seated",p+[.32,.53,.48],p,53)
        self.set("x/viewport",0.)
        self.set("x/hood",0.)
        self.press("x/pump_btn")
        self.advance(4.)
        self.press("etch_key")
        self.advance(30.2)
        self.require("etched")
        yield shot("Etch cycle complete",p+[-.55,.78,.66],p+[0,0,.09],39)
        self.press("x/pump_btn")
        self.advance(4.5)
        self.set("x/hood",.39)
        self.set("x/viewport",1.66)
        lifted = p+[0,0,.068]
        self.put("sample_pose",lifted)
        self.stage_wafer_grip(lifted)
        self.snap()
        self.require("unloaded")
        self.set("pick/pose",self.memo["pick/pose"])
        self.set("pick/bend_R",0.)

    def expose(self):
        p=self.d.site("mla/chuck_center").xpos+[0,0,.00027]
        self.put("sample_pose",p)
        self.press("mla/vacuum_btn")
        self.advance(.5)
        self.require("chip_on_MLA")
        yield shot("Vacuum hold",p+[-.032,.071,.063],p,91)
        self.press("mla/window_btn")
        self.advance(10.)
        self.press("write_key")
        self.advance(10.3)
        self.require("exposed")
        yield shot("Exposure complete",(.84,-2.14,1.39),(.03,-3.30,1.11),32)
        self.press("mla/window_btn")
        self.advance(10.)
        self.press("mla/vacuum_btn")
        self.advance(.6)

    def spin(self):
        p=self.d.body("spin/chuck").xpos+[0,0,.03027]
        self.put("spin/lid_free",point(SPIN,-.190,.105,.03802),(0,0,0,1))
        self.put("sample_pose",p)
        self.press("vac_key")
        self.advance(.9)
        self.require("vacuum_sealed")
        self.put("resist",p+[0,0,.018],(0,0,0,1))
        self.set("stroke",.0025)
        self.snap()
        yield shot("Resist dose",p+[.17,.23,.19],p+[0,0,.035],50)
        self.set("resist",self.memo["resist"])
        self.advance(.3)
        self.require("resist_dosed")
        self.set("spin/lid_free",self.memo["spin/lid_free"])
        self.advance(.30)
        self.press("run_key")
        self.advance(15.)
        yield shot("3,000 rpm",p+[.32,.40,.37],p-[0,0,.028],45)
        self.advance(21.)
        self.require("coated")
        self.put("spin/lid_free",point(SPIN,-.190,.105,.03802),(0,0,0,1))
        self.press("vac_key")
        self.advance(1.)

    def replay(self):
        yield from self.pickup()
        if self.task=="fab.write_develop":
            yield from self.expose()
        if self.task=="fab.coat_bake":
            yield from self.spin()
        if self.task in ("fab.bake_etch","fab.coat_bake"):
            yield from self.bake()
        if self.monitor.wafer:
            yield from self.etch()
        if self.task in WET_TASKS:
            yield from wet.replay(self.m,self.d,self.task,self.seed,advance=self.advance,monitor=self.monitor.wash)
        p=self.monitor.home
        self.put("sample_pose",p)
        if not self.monitor.wafer:
            self.set("box_cover",0)
        self.advance(.65)
        self.require("returned")
        yield shot("Returned to the carrier" if self.monitor.wafer else "Returned to the box",
                   p+[.19,.31,.25],p,45 if self.monitor.wafer else 78)
