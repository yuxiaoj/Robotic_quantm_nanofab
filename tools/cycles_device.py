"""Use only the devices exposed by a scheduler allocation; CPU is the default."""
import os
import bpy

def configure(scene):
    backend=os.environ.get('CYCLES_BACKEND','CPU').upper()
    if backend=='CPU':
        scene.cycles.device='CPU'
        return dict(backend=backend)
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type=backend
    prefs.refresh_devices()
    enabled=[]
    for device in prefs.devices:
        device.use=device.type==backend
        if device.use:enabled.append(device.name)
    if not enabled:raise RuntimeError('No allocated Cycles '+backend+' device available')
    scene.cycles.device='GPU'
    scene.cycles.denoising_use_gpu=os.environ.get('CYCLES_DENOISING_GPU','0')=='1'
    print('CYCLES_DEVICE',backend,enabled,flush=True)
    return dict(backend=backend,devices=enabled)
