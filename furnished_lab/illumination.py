"""Screen-space contact shadows for live RGB. Depth and camera poses are unmodified."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def slope(before,center,after):
    # At an occlusion boundary, estimate the local plane from the nearer slope.
    lo,hi=center-before,after-center
    return np.where(abs(lo)<abs(hi),lo,hi)


def shade(rgb,depth,intrinsics):
    """Estimate the occluded part of a diffuse environment in eight directions.

    Inverse depth is affine on a plane in pinhole projection. The excess
    over its tangent plane estimates the height of a neighbouring surface.
    Short-range falloff keeps the occlusion local to the physical contact.
    """
    z=depth[::2,::2].astype(np.float32)
    inverse=1/np.maximum(z,.001)
    h,w=z.shape
    margin=24
    field=np.pad(inverse,margin,mode="edge")

    def offset(x,y):
        u,v=margin+x,margin+y
        return field[v:v+h,u:u+w]

    fx,fy=float(intrinsics[0,0])/2,float(intrinsics[1,1])/2
    gx=slope(offset(-1,0),inverse,offset(1,0))
    gy=slope(offset(0,-1),inverse,offset(0,1))
    unit=1/np.sqrt(1+(gx*fx*z)**2+(gy*fy*z)**2)
    total=np.zeros_like(z)
    for dx,dy in ((1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)):
        disk=(dx/fx)**2+(dy/fy)**2
        gradient=dx*gx+dy*gy
        horizon=np.zeros_like(z)
        for i in (1,2,4,7,13,23):
            near=offset(i*dx,i*dy)
            change=near-inverse
            rise=np.maximum(0.,change-i*gradient)
            dist2=change**2+inverse**2*(disk*i*i)
            # Distances in metres are scaled by the two inverse depths.
            fading=np.maximum(0.,1-dist2/(.12*inverse*near)**2)
            np.maximum(horizon,fading*rise**2/dist2,out=horizon)
        total+=np.minimum(1.,horizon*unit**2)
    occlusion=gaussian_filter(total,.7)*(.55/8)
    shadow=Image.fromarray(occlusion).resize(rgb.shape[1::-1],Image.Resampling.BILINEAR)
    return np.rint(rgb*(1-np.asarray(shadow))[:,:,None]).astype(np.uint8)
