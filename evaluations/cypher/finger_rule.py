"""Opt-in Cypher scoring rule; no changes to MuJoCo or the policy sensors."""

# The five Sharpa kinematic branches attached to the palm. All geometries
# below a root (including a pad or tip casing) belong to that one finger.
_ROOTS = ("thumb_CMC_VL", "index_MCP_VL", "middle_MCP_VL", "ring_MCP_VL", "pinky_MC")


def _monitor(arm):
    if arm.meta["hand"] != "sharpa" or arm.score:
        raise ValueError("Requires Sharpa hands with instrument workflow scoring")
    m, prefix = arm.m, arm.side + "_"
    palm = m.body(prefix + "hand").id
    roots = {m.body(prefix + name).id for name in _ROOTS}
    if any(m.body_parentid[i] != palm for i in roots):
        raise ValueError("Unexpected Sharpa digit hierarchy")
    digit = {}
    for g in arm.robot_ids:
        body = m.geom_bodyid[g]
        while body and body not in roots:
            body = m.body_parentid[body]
        if body in roots:
            digit[arm.sim.geom_names[g]] = body
    if arm.robot_ids & arm.target_geoms:
        raise ValueError("Self contacts must not count as task engagement")

    native = arm.measure

    def measure():
        # Native scoring logs pair forces, peak force and penetration first.
        # Only reclassify unexpected contacts, before DualCell checks them.
        native()
        unexpected = arm.audit["unexpected"]
        for pair in tuple(unexpected):
            a, _, b = pair.partition(" / ")
            if a in digit and b in digit and digit[a] != digit[b]:
                arm.audit.setdefault("finger_contacts", {}).setdefault(pair, unexpected.pop(pair))

    return measure


def allow_finger_contacts(cell):
    """Exempt distinct fingers on one hand from unexpected_contact only."""
    if cell.asset != "afm" or cell.workflow is None or cell.spec.get("profile") != "yam7-sharpa":
        raise ValueError("Requires a Cypher YAM-7 Duo + Sharpa workflow")
    monitors = {side: _monitor(arm) for side, arm in cell.arms.items()}
    for side, monitor in monitors.items():
        cell.arms[side].measure = monitor
    return cell
