"""Finite-force tracking for the explicitly enabled bench fixtures.

The rigid screw transmissions reflect knob drag into the fixture's driven slide.
Project the existing model's loads through those transmissions so a position
fixture can overcome stiction without relying on numerical gear slip. Commands
still go through the original position actuator and its original force limit.
This module applies no generalized wrench and never writes a body/joint pose.
"""
import math

import mujoco as mj
import numpy as np


def build_fixture_tracking(sim):
    if not sim.meta.get("contact_mechanics"):
        return {}
    graph = {}
    for coupling in sim.meta.get("couplings", []):
        input_name, output_name, ratio = coupling["input"], coupling["output"], coupling["ratio"]
        if not ratio:
            continue
        graph.setdefault(input_name, []).append((output_name, ratio))
        graph.setdefault(output_name, []).append((input_name, 1 / ratio))
    result = {}
    for name, actuator in sim.drives.items():
        joint = sim.m.joint(name)
        coarse_ring = sim.asset == "transfer" and name == "sample_theta_angle"
        if not coarse_ring and (name not in graph or sim.m.jnt_type[joint.id] != mj.mjtJoint.mjJNT_SLIDE):
            continue
        weights = {name: 1.}
        queue = [name]
        while queue:
            node = queue.pop()
            for neighbor, scale in graph.get(node, []):
                if neighbor not in weights:
                    weights[neighbor] = weights[node] * scale
                    queue.append(neighbor)
        indices = np.array([sim.m.joint(node).dofadr[0] for node in weights], dtype=int)
        coefficients = np.array(list(weights.values()))
        result[name] = dict(
            actuator=actuator, dofs=indices, weights=coefficients,
            friction=float(np.sum(sim.m.dof_frictionloss[indices] * np.abs(coefficients))),
            # Angular deadband is in radians; slider deadband is in metres.
            smoothing_width=1e-4 if coarse_ring else 2e-7,
            # The focus wheel contributes ~37,000 N s/m reflected damping.
            # Stronger position feedback reaches optical settle tolerances;
            # the original 45 N actuator limit remains authoritative.
            gain=15. if sim.asset == "zeiss" and name == "focus_travel" else 1.,
        )
    return result


def apply_fixture_tracking(sim, specs):
    if not sim.fixtures:
        return
    for name, spec in specs.items():
        position = sim.q(name)
        error = sim.targets[name] - position
        actuator = spec["actuator"]
        dofs, weights = spec["dofs"], spec["weights"]
        load = float(np.dot(weights, sim.d.qfrc_bias[dofs] - sim.d.qfrc_gravcomp[dofs]))
        friction = spec["friction"] * math.tanh(error / spec["smoothing_width"])
        stiffness = sim.m.actuator_gainprm[actuator, 0]
        control = position + spec["gain"] * error + (load + friction) / stiffness
        if sim.m.actuator_ctrllimited[actuator]:
            control = float(np.clip(control, *sim.m.actuator_ctrlrange[actuator]))
        sim.d.ctrl[actuator] = control
