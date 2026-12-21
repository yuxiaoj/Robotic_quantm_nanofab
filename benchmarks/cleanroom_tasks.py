"""Measured goals and fixture demonstrations for the Berkeley fabrication stations."""
import math
import mujoco as mj
import numpy as np
import mla_workflows

TASKS = {}


INSTRUMENTS = {
    'mla': 'Heidelberg MLA150',
    'etcher_2': 'XETCH X3 etcher',
    'sink_1': 'WAFAB MSINK1 wet bench',
    'sink_2': 'WAFAB MSINK18 wet bench',
    'multi_hotplate': 'four-plate hotplate station',
}


def task(name, title, goal, goals=None, initial=None):
    asset = name.split('.')[0]
    TASKS[name] = dict(asset=asset, title=title, seconds=15, goals=goals or {},
                       initial=initial or {}, description=f"You're at the {INSTRUMENTS[asset]}. {goal}")


task('mla.load', 'Load the chip', 'Load the chip for writing.', initial=mla_workflows.CLOSED)
task('mla.unload', 'Unload the chip', 'Unload the chip into its tray and leave the machine idle.', initial=mla_workflows.CLOSED)
task('mla.recover', 'Reseat the chip', 'Reseat the loose chip so it is secure and ready for writing.')
task('mla.position', 'Position the chuck', 'Bring the chuck into writing position.', mla_workflows.CLOSED)
task('mla.access', 'Prepare the loading bay', 'Make the chuck accessible for loading.',
     dict(sash=0, stage_x=0, stage_y=0), initial=mla_workflows.CLOSED)
task('mla.vacuum', 'Secure the chip', 'Secure the chip on the chuck.')
task('mla.stop', 'Test the emergency stop', 'Test the emergency stop during window travel and leave the instrument reset.')
task('etcher_2.open', 'Open the chamber', 'Leave the chamber fully open.', dict(hood=.39, viewport=1.66))
task('etcher_2.close', 'Close the chamber', 'Leave the chamber fully closed.',
     dict(hood=0, viewport=0), dict(hood=.39, viewport=1.66))
task('etcher_2.inspect', 'Inspect the sample', 'Bring the sample pattern into focus at the center of the microscope view.')
task('etcher_2.pump', 'Cycle the vacuum', 'Complete a vacuum cycle and leave the chamber at room pressure.')
task('sink_1.uncover', 'Uncover the short-soak bath', 'Leave the short-soak bath uncovered with its lid on the marked rest.')
task('sink_2.open', 'Open the left funnel', 'Leave only the left waste funnel open.', dict(cap_left=1.79, cap_right=0))
for key in ('sink_1','sink_2'):
    task(key+'.fill', 'Fill the beaker', 'Fill the beaker on the worktop to the blue line with DI water without spilling.')
    task(key+'.swivel', 'Position the rinse spout', 'Align the rinse spout with the blue mark on the right.',
         dict(spout=math.radians(35)))
    task(key+'.water', 'Rinse the basin', 'Rinse the basin with DI water.')
    task(key+'.gas', 'Blow nitrogen into the basin', 'Blow nitrogen into the basin.')
task('multi_hotplate.adjust', 'Set plate 4 to 120 °C',
     'Set plate 4 to 120 °C and leave the other plates off.', dict(dial4=1.2))
task('multi_hotplate.pair', 'Set plates 3 and 4',
     'Set plates 3 and 4 to 96 °C and 100 °C respectively. Leave the other plates off.', dict(dial3=.9,dial4=.95))
task('multi_hotplate.pickup', 'Lift and replace the chip',
     'Hold the chip a hand’s width above its tray and return it to the tray.')

HANDLING = (*mla_workflows.MILESTONES, 'mla.vacuum', 'multi_hotplate.pickup')
for name in HANDLING:
    TASKS[name]['seconds'] = 32


def reset(task, rng):
    s = task.sim
    task.start_time = task.finish_spray = None
    task.transfer_started = False
    task.active_since = None
    for name, value in task.spec['initial'].items():
        s.d.joint(name).qpos[0] = value
        if name in s.drives:
            s.targets[name] = s.d.ctrl[s.drives[name]] = value
    mj.mj_forward(s.m, s.d)
    if task.name in mla_workflows.MILESTONES:
        mla_workflows.reset(task, rng)
    if s.grip_fixture:
        site = {'uncover':'short_soak_pull','fill':'water_grip','water':'water_grip','gas':'gas_grip'}.get(task.name.split('.')[1])
        s.home_fixture(site)


def pulse(s, t, name, start=0):
    return s.meta['switches'][name]['stroke'] if start <= t < start+.20 else 0.


def carry(s, t, destination, lift, cross, lower, release):
    if t < .1:
        return dict(grip=True)
    if t < cross:
        return dict(tool_position=[*s.mocap_target[:2],lift])
    if t < lower:
        return dict(tool_position=[*destination[:2],lift])
    return dict(tool_position=destination.tolist(),grip=t<release)


def baseline(task):
    s = task.sim
    action = task.name.split('.')[1]
    if task.start_time is None:task.start_time=s.d.time
    t = s.d.time-task.start_time
    if task.name in mla_workflows.MILESTONES:
        return mla_workflows.baseline(task, t)
    if s.asset == 'mla':
        if action == 'vacuum':
            return dict(**mla_workflows.transfer(task,t),
                        vacuum_btn=pulse(s,t,'vacuum_btn',12.1))
        if action == 'stop':
            return dict(light_btn=pulse(s,t,'light_btn'),window_btn=pulse(s,t,'window_btn',.4),
                        stop_btn=pulse(s,t,'stop_btn',1.5),release_stop=.8 if 2.1<t<2.55 else 0)
        return dict(window_btn=pulse(s,t,'window_btn'))
    if action == 'pump':
        return dict(pump_btn=pulse(s,t,'pump_btn',0 if t<2 else 2.8))
    if s.asset=='etcher_2' and action in ('open','inspect'):
        if s.q('hood') < .389:
            return dict(hood=.39)
        if action=='inspect' and s.q('viewport')>=1.65:
            return dict(boom=s.meta['microscope']['angle'],focus=.0015 if s.q('boom')>1.26 else 0.)
        return dict(viewport=1.66)
    if task.name == 'etcher_2.close' and s.q('viewport') > .01:
        return dict(viewport=0)
    if action == 'uncover':
        park = s.site('lid_park')
        return carry(s,t,park,park[2]+.09,.6,2.4,3.)
    if action in ('water','gas','fill'):
        line='water' if action=='fill' else action
        dock=s.site(line+'_dock')
        aim=s.site('rinse_center')+[-.137 if line=='water' else .07,-.155,.20]
        if action=='fill':
            aim=s.site('receiver_mouth')+[0,-.103,.105]
        if task.finish_spray is None and (s.station.total_ml >= 59 if action=='fill' else t>4.0):
            task.finish_spray=t
        if t<.1:
            return dict(grip=True)
        raised = dock+[0,0,.138]
        if task.finish_spray is not None:
            elapsed = t-task.finish_spray
            target = aim if elapsed<.42 else raised if elapsed<2.4 else dock
            return {'tool_position':target.tolist(),line+'_valve':0.,'grip':elapsed<3.2}
        return {'tool_position':(raised if t<.82 else aim).tolist(),
                line+'_valve':.006 if t>3.0 else 0.}
    if action=='pickup':
        return mla_workflows.transfer(task,t)
    return task.spec['goals'].copy()


def nozzle_contacts(s, line):
    """Return the bodies touching the push face and grip of a spray handle."""
    face = s.m.geom(line + '_valve__Push_face').id
    stem = s.m.geom(line + '__Grip').id
    touching = {face: set(), stem: set()}
    for contact in s.d.contact:
        if contact.dist >= 0:
            continue
        a, b = contact.geom
        if a in touching:
            touching[a].add(s.m.geom(b).name)
        if b in touching:
            touching[b].add(s.m.geom(a).name)
    return touching[face], touching[stem]


def spraying(s, line):
    jet = s.station.jets.get(line, {})
    if jet.get('thrust', 0) <= .02 or s.grip_target != line:
        return False
    center = s.site('rinse_center')
    if line=='water':
        return s.d.time-s.station.basin_hit_s < .025 and nozzle_held(s,line)
    delta = np.array(jet['points'][-1]) - center
    if abs(delta[0]) >= .165 or abs(delta[1]) >= .195 or delta[2] >= -.015:
        return False
    return nozzle_held(s, line)


def nozzle_held(s, line):
    if s.grip_target != line:
        return False
    center = s.site('rinse_center')
    # The lower fitting must be above the deck or outside the dock slot.
    fitting = s.site(line + '_hose')
    offset = fitting - s.site(line + '_dock')
    if fitting[2] < center[2] and abs(offset[0]) < .034 and abs(offset[1]) < .0575:
        return False
    if getattr(s, 'cell', None) is None:
        return True  # The bench fixture has a grip and a valve actuator.
    face, stem = nozzle_contacts(s, line)
    fingers = ('thumb','index','middle','ring','pinky','pad')
    pressing = any(g.startswith(('left_', 'right_')) and any(f in g for f in fingers) for g in face)
    holding = any(g.startswith(('left_', 'right_')) for g in stem)
    return pressing and holding


def docked(s, line):
    offset = s.site(line+'_grip')-s.site(line+'_dock')
    return (abs(offset[0]) < .018 and abs(offset[1]) < .028 and abs(offset[2]) < .004
            and s.d.body(line).xmat[8] > .995 and s.q(line+'_valve') < .0006
            and s.d.body(line).xmat[0] > .90
            and not s.station.jets.get(line,{}).get('flow',0))


def sustained(task, condition, event):
    if not condition:
        task.active_since = None
    elif task.active_since is None:
        task.active_since = task.sim.d.time
    elif task.sim.d.time-task.active_since >= .30-1e-9:
        task.event(event)
    return event in task.visited


def put_away(s):
    if s.gripped:
        return False
    if s.station.tweezer:
        return s.station.tweezer.parked(s)
    if s.station.sprays:
        return (docked(s,'water') and docked(s,'gas') and not s.station.flight)
    return True


def metrics(task, result, contacts):
    s = task.sim
    station = s.station
    goals = task.spec['goals']
    action = task.name.split('.')[1]
    if task.name in mla_workflows.MILESTONES:
        complete = mla_workflows.progress(task)
        result.update(success=complete and put_away(s), phase=task.spec['title'])
        return
    success = True
    for name, value in goals.items():
        slide = s.m.joint(name).type[0] == mj.mjtJoint.mjJNT_SLIDE
        success &= abs(s.q(name)-value) <= (.001 if slide else .017)
    if action=='vacuum':
        success = station.sealed>=0 and station.pressure < -55 and station.tweezer.placed()
    if action=='stop':
        if station.stop and .02<s.q('sash')<.62:
            task.visited.add('halted')
        success = 'halted' in task.visited and not station.stop and not station.lamp
    if action=='inspect':
        camera = station.state()['scope']
        success = camera['open'] and math.hypot(camera['x'],camera['y'])<.0001 and abs(camera['z'])<.00001
    if action=='pump':
        if station.pressure<5:
            task.visited.add('evacuated')
        success = 'evacuated' in task.visited and station.pressure>101 and not station.pump
    if action=='uncover':
        success = not s.gripped and np.linalg.norm(s.site('short_soak_pull')-s.site('lid_park'))<.012
    if action in ('water','gas'):
        success = sustained(task,spraying(s, action),'basin_sprayed')
    if action=='fill':
        ml = station.cup.volume*1e6
        losses = station.missed_ml + s.liquid.spilled*1e6
        if losses > 0.:
            result['failure'] = 'water_spill'
        base = s.d.xpos[station.cup.body]
        on_deck = (abs(base[2]-s.site('rinse_center')[2]) < .002
                   and s.d.xmat[station.cup.body,8] > .985
                   and any('receiver__Bottom' in (c['a'],c['b'])
                           and 'Deck_insert' in c['a']+c['b'] and c['normal_N']>0
                           for c in contacts))
        success = (55 <= ml <= 65 and station.qualified_ml >= ml-1e-7
                   and losses == 0. and on_deck and not station.flight)
        if success:
            task.event('beaker_filled')
        result.update(beaker_ml=ml,spilled_ml=losses,flight_ml=station.flight_ml)
    if action=='pickup':
        delta = s.site('sample_grip') - mla_workflows.pad_center(s)
        lifted = station.tweezer.held and station.tweezer.lifted and delta[2]>.07
        success = (sustained(task,lifted,'chip_lifted') and station.tweezer.placed()
                   and abs(delta[2])<.00015 and np.linalg.norm(delta[:2])<=.015
                   and s.d.body('chip').xmat[8] > .998)
    if s.asset=='multi_hotplate':
        for i,p in enumerate(s.meta['plates']):
            name = p['joint']
            success &= abs(s.q(name)-goals.get(name,0))*p['slope_C_rad'] < .5
            if name in goals and not s.fixtures:
                success &= not station.dials.contact[i] and station.dials.peak[i] >= .95*p['breakaway_Nm']
        result['surface_C'] = s.temperatures.tolist()
    if success:
        task.event('instrument_ready')
    result.update(success=bool(success and put_away(s)),
                  phase='Put tools away and return to rest' if success else task.spec['title'])
