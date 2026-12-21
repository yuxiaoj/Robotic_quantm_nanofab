"""A drilled top skin shared by the optical table's camera and contact models."""
from math import pi

import numpy as np


PITCH = .0254


def slab(r,name,center,columns,rows,depth):
    """Flat support at z=0 in the local frame, first tap one inch from the edge."""
    b = r.body(name,center)
    w,d = (columns+1)*PITCH,(rows+1)*PITCH
    skin = .0064
    b.box((0,0,-depth/2),(w,d,depth),None)
    b.box((0,0,-(depth+skin)/2),(w-.0003,d-.0003,depth-skin),"charcoal",.0021,collide=False)
    border = .5*PITCH
    for sign in (-1,1):
        b.box((sign*(w-border)/2,0,-skin/2),(border,d,skin),
              "tapped_surface",.00012,collide=False)
        b.box((0,sign*(d-border)/2,-skin/2),(w-2*border,border,skin),
              "tapped_surface",.00012,collide=False)
    # In the fixed-function renderer a 16 by 16 atlas gives dark bores
    # and bevel highlights on exactly the same lattice as the solid taps.
    from .scene import Material
    r.materials["tap_grid"] = Material("aaaaa7",.96,.31,"flat")
    gx = np.linspace(0,columns,1+int(np.ceil(columns/3)))
    gy = np.linspace(0,rows,1+int(np.ceil(rows/3)))
    x,y = np.meshgrid(gx,gy)
    grid = np.column_stack((x.ravel(),y.ravel()))
    verts = np.column_stack(((grid-(columns/2,rows/2))*PITCH,np.zeros(x.size)))
    ids = np.arange(x.size).reshape(x.shape)
    faces = np.stack((ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]),axis=-1)
    b.mesh(verts,faces.reshape(-1,4),"tap_grid",uv=grid/16.)
    if name=="laser_table":
        registration_marks(r,b)
    return b


def registration_marks(r,board):
    """Ink silhouettes around old clamp locations east of the transfer plate."""
    ink = r.material("marker_ink","443d3d",.44,.318,"flat")
    outlines = ((.886,.132,.65),(.939,.154,2.36),(.818,.234,-.41),
                (.923,.265,1.26),(.984,.329,.394),(.934,.390,-.86),
                (.853,.365,-.17),(.979,.441,.284),(1.088,.458,.169),
                (1.212,.365,1.074),(1.212,.51,-.353),(1.388,.541,.12),
                (1.246,.177,.437),(1.391,.282,.075),(1.552,.628,2.35),
                (1.539,.488,.71),(1.632,.444,.311),(1.819,.091,1.37))
    rng = np.random.default_rng(202)
    t = np.linspace(0,2*pi,144)
    for x,y,yaw in outlines:
        along = np.array([np.cos(yaw),np.sin(yaw)])
        across = np.array([-along[1],along[0]])
        local = np.column_stack((np.cos(t),np.sin(t)))
        local = np.sign(local)*abs(local)**rng.uniform(.29,.73)
        radii = rng.uniform((.027,.014),(.058,.024))
        wobble = .00092*np.sin(4*t+yaw)+.00042*np.sin(13*t)
        edge = (local*(radii+wobble[:,None]))@np.stack((along,across))+(x,y)
        tangent = np.gradient(edge,axis=0)
        normal = tangent[:,::-1]*[-1,1]/np.linalg.norm(tangent,axis=1)[:,None]
        width = rng.uniform(.00019,.00039)*(1+.2*np.cos(6*t))
        offset = normal*width[:,None]
        points = np.vstack((edge+offset,edge-offset))
        points = np.column_stack((points,np.full(len(points),.000018)))-board.pos
        # Break the traces at tap mouths and occasionally where the ink rubbed off.
        clearance = np.linalg.norm(edge-PITCH*np.rint(edge/PITCH),axis=1)
        n = len(edge)
        faces = [(i,i+n,i+n+1,i+1) for i in range(n-1)
                 if min(clearance[i:i+2])>.0038 and rng.random()>.013]
        board.mesh(points,faces,ink)


def native_skin(asset):
    import xml.etree.ElementTree as ET
    from .native_worktop import tap_map
    from .screens import SCREEN_DIR, save_texture

    path = SCREEN_DIR/"table_taps.png"
    if not path.exists():
        save_texture(tap_map(False),path)
    ET.SubElement(asset,"texture",name="table_taps",type="2d",file=str(path),vflip="true")
    asset.find("material[@name='room/tap_grid']").attrib.update(
        texture="table_taps",rgba=".64 .64 .635 1",shininess=".32",specular=".91")


def drilled_tile(nx,ny):
    """One reusable block of counterbores. Analytical split normals keep the top flat."""
    import bpy

    seg = 32
    a = np.arange(seg)*2*pi/seg
    direction = np.column_stack((np.cos(a),np.sin(a)))
    outer = .5*PITCH/abs(direction).max(axis=1)
    levels = [(outer,0.,0.),(.00337,0.,0.),(.00331,-.00002,.48),
              (.00268,-.00059,.78),(.00263,-.00067,1.43),(.00262,-.00079,pi/2)]
    # A truncated V thread inside the mouth. The dark core below the
    # upper skin closes off the deeper portion of the drilled hole.
    for i in range(3):
        depth = -.00105-i*.00127
        levels.extend(((.00262,depth,pi/2),(.00307,depth-.00036,2.22),
                       (.00308,depth-.00058,.87),(.00262,depth-.0010,pi/2)))
    levels.append((.00262,-.0064,pi/2))
    vertices,normals = [],[]
    for radius,z,tilt in levels:
        xy = np.asarray(radius).reshape(-1,1)*direction
        vertices.append(np.column_stack((xy,np.full(seg,z))))
        normals.append(np.column_stack((-np.sin(tilt)*direction,np.full(seg,np.cos(tilt)))))
    # Outer to inner loops, going counterclockwise about the aperture.
    ids = np.arange((len(levels)-1)*seg).reshape(-1,seg)
    ahead = np.roll(ids,-1,axis=1)
    quads = np.stack((ids,ahead,ahead+seg,ids+seg),axis=-1).reshape(-1,4)
    x,y = np.meshgrid(np.arange(nx),np.arange(ny))
    offsets = PITCH*np.column_stack((x.ravel(),y.ravel(),np.zeros(nx*ny)))
    points = np.vstack(vertices)
    grid = (points[None,:,:] + offsets[:,None,:]).reshape(-1,3)
    faces = (quads[None,:,:] + len(points)*np.arange(nx*ny)[:,None,None]).reshape(-1,4)
    mesh = bpy.data.meshes.new(f"Threaded taps {nx} × {ny}")
    mesh.from_pydata(grid.tolist(),[],faces.tolist())
    mesh.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
    mesh.normals_split_custom_set_from_vertices(np.tile(np.vstack(normals),(nx*ny,1)).tolist())
    mesh.materials.append(bpy.data.materials["Room · tapped_surface"])
    return mesh


def drilled_skin():
    """Exchange the native atlas for instanced, physically recessed steel in Cycles."""
    import bpy

    cache = {}
    for name in ("isolation_table","laser_table"):
        flat = bpy.data.objects.get(name+" · tap_grid")
        if flat is None:
            continue
        vertices = np.array([v.co[:] for v in flat.data.vertices])
        nx,ny = np.rint(np.ptp(vertices[:,:2],axis=0)/PITCH).astype(int)
        for x in range(0,nx,8):
            for y in range(0,ny,8):
                shape = (min(8,nx-x),min(8,ny-y))
                if shape not in cache:
                    cache[shape] = drilled_tile(*shape)
                patch = bpy.data.objects.new("Stainless top skin",cache[shape])
                flat.users_collection[0].objects.link(patch)
                patch.parent = flat.parent
                patch.location = ((x+.5-nx/2)*PITCH,(y+.5-ny/2)*PITCH,0.)
        bpy.data.objects.remove(flat,do_unlink=True)
