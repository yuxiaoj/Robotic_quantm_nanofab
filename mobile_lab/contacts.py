"""Run the implicitfast integrator after checking narrow-phase contact depths."""
import mujoco as mj


def checked_step(model, data, guard, failure, before_solve=None):
    mj.mj_step1(model, data)
    if guard.impossible_contact(model, data):
        tolerance = model.opt.ccd_tolerance
        try:
            for limit in (1e-8, 1e-10, 1e-12):
                guard.retries += 1
                model.opt.ccd_tolerance = min(model.opt.ccd_tolerance * .01, limit)
                mj.mj_step1(model, data)
                if not guard.impossible_contact(model, data):
                    break
            else:
                return failure
        finally:
            model.opt.ccd_tolerance = tolerance
    if before_solve is not None:
        before_solve(model, data)
    mj.mj_step2(model, data)
