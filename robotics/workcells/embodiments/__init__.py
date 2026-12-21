"""Portable, prefix-free MJCF for alternate lab manipulators.

The headless XML is self-contained. Local visual builds add original CAD
triangles to exactly the same collision model. See SOURCES.json for licenses.
"""
import json
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
PAIRS = (('ur5e','panda'), ('yam','yam'), ('panda','wuji'), ('panda','sharpa'),
         ('yam7','yam'), ('yam7','wuji'), ('yam7','sharpa'), ('rm75','sharpa'))


def compose(arm, hand, side, visual=False):
    if (arm,hand) not in PAIRS or side not in ('left','right'):
        raise ValueError(f'Unsupported lab robot: {arm}/{hand}/{side}')
    key = arm+'_'+hand + ('_'+side if arm=='yam7' or hand in ('wuji','sharpa') else '')
    meta = json.loads((HERE/'catalog.json').read_text())[key]
    path = HERE/('assets' if visual else 'models')/(key+'.xml')
    if not visual:
        return path.read_text(), meta
    if not path.exists():
        raise FileNotFoundError('Detailed CAD requires the local embodiments/assets library.')
    root = ET.parse(path).getroot()
    for mesh in root.findall('asset/mesh[@file]'):
        mesh.set('file',str((path.parent/mesh.get('file')).resolve()))
    return ET.tostring(root,encoding='unicode'), meta
