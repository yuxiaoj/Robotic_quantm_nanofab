"""Opt-in step guard for the local dual-arm Cypher evaluator.

MuJoCo 3.3.7 native MULTICCD can produce contact points far outside
both rigid shapes. Sparse Newton may then fail; dense Newton may silently
use the same invalid points. Regenerate that substep's contacts with libccd.
No change to solver, actuator settings, command targets or grading.
"""
import mujoco as mj
import numpy as np

_STATE = mj.mjtState.mjSTATE_INTEGRATION
_RANK_ERROR = "FactorizeHessian: rank-deficient sparse Hessian"
_LEGACY = int(mj.mjtDisableBit.mjDSBL_NATIVECCD)
_MULTI = int(mj.mjtEnableBit.mjENBL_MULTICCD)


class CypherStep:
    """Single-step callable, tied to one simulation. Events are researcher-only."""
    def __init__(self, model, data, log=None):
        for name in ('scanner_latch_angle','drawer_travel','door_latch_angle','approach_z'):
            model.joint(name)
        for side in ('left','right'):
            model.body(side+'_link0')
        self.model, self.data, self.log = model, data, log
        self.events = []
        self._step = mj.mj_step
        self._before = np.empty(mj.mj_stateSize(model,_STATE))
        # Both shapes must be finite and the contact midpoint >10 cm
        # OUTSIDE both bounding spheres, even after allowing for overlap.
        # This detects gross solver artifacts, not slight mesh/hull mismatch.
        self._bounds = model.geom_rbound + .10
        self._bounds[model.geom_type==mj.mjtGeom.mjGEOM_PLANE] = np.inf

    def _outliers(self):
        d = self.data
        if not d.ncon:return 0
        c = d.contact
        ids = c.geom
        if (ids<0).any():raise RuntimeError("Expected rigid AFM contacts")
        delta = c.pos[:,None,:] - d.geom_xpos[ids]
        distance2 = np.einsum('ijk,ijk->ij',delta,delta)
        if not np.isfinite(distance2).all() or not np.isfinite(c.dist).all():
            raise RuntimeError("Nonfinite AFM contact data")
        radius = self._bounds[ids] + .5*np.abs(c.dist[:,None])
        return int(((distance2 > radius*radius).all(axis=1)).sum())

    def __call__(self, model, data):
        if model is not self.model or data is not self.data:
            raise ValueError("CypherStep belongs to a different simulation")
        t = data.time
        mj.mj_getState(model,data,self._before,_STATE)
        try:
            self._step(model,data)
        except mj.FatalError as exc:
            if str(exc)!=_RANK_ERROR:raise
            count = self._outliers()
            if not count:raise
            reason = "sparse_rank_error_with_nonlocal_contact"
        else:
            count = self._outliers()
            if not count:return
            reason = "nonlocal_contact"
        # Never erase warnings with mj_resetData or silently change an
        # already alternative detector. Retry exactly once with the same
        # pre-solve controls, velocity, applied forces and warm-start data.
        flags = model.opt.disableflags
        if data.warning.number.any() or flags & _LEGACY or not model.opt.enableflags & _MULTI:
            raise RuntimeError("Cannot retry nonlocal contact with warnings or without native MULTICCD")
        mj.mj_resetData(model,data)
        mj.mj_setState(model,data,self._before,_STATE)
        try:
            model.opt.disableflags = flags | _LEGACY
            self._step(model,data)
        finally:
            model.opt.disableflags = flags
        if (data.warning.number.any() or self._outliers() or data.time!=t+model.opt.timestep or
                not all(np.isfinite(x).all() for x in (data.qpos,data.qvel,data.qacc,data.qfrc_constraint))):
            raise RuntimeError("Invalid AFM physics after legacy MULTICCD retry")
        event = dict(time_s=round(t,6),reason=reason,nonlocal_points=count,detector="libccd_multicontact")
        self.events.append(event)
        if self.log is not None:self.log(event)
