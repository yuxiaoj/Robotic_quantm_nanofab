"""Agent-side helpers. Prepend to the plan script inside the isolated process.

Inputs: fk(), obs, depth_mm, rgb, np and scipy. All constants describe the
robot or generic planning choices. No tasks, environment files or grading.
"""
def xyz(uv, view="overhead"):
    """Pixel(s) -> world mm. [0,0,0] means missing depth."""
    c = obs["cameras"][view]
    u,v = np.moveaxis(np.rint(uv).astype(int),-1,0)
    z = depth_mm[view][v,u]
    h,w = depth_mm[view].shape
    rays = np.stack(((u-(w-1)*.5)/c["f"],(v-(h-1)*.5)/c["f"],np.ones_like(z)),axis=-1)
    return np.where(z[...,None]>0,(z[...,None]*rays)@np.array(c["R"]).T + c["p_mm"],0.)


def cloud(rect=(0,0,960,540),view="overhead",step=1):
    """Return world XYZ (N,3) and aligned colors (N,3), valid pixels only."""
    l,t,r,b = map(int,rect)
    v,u = np.mgrid[max(0,t):min(b,540):step,max(0,l):min(r,960):step]
    ok = depth_mm[view][v,u]>0
    v,u = v[ok],u[ok]
    return xyz(np.stack((u,v),axis=-1),view),rgb[view][v,u]


def orient(x,z):
    """Frame with +Z exactly along z and +X as close as possible to x."""
    z=np.asarray(z,dtype=float)/np.linalg.norm(z)
    y=np.cross(z,x)
    if np.linalg.norm(y)<1e-7:raise ValueError("Parallel axes")
    y=y/np.linalg.norm(y)
    return np.column_stack((np.cross(y,z),y,z))


# Opposing pad calibration: robot neutral geometry only (harness_pinch.py).
def gripR(approach,axis):
    return orient(approach,axis) @ orient([1,0,0],[-.48,0,np.sqrt(1-.48**2)]).T


def _fingers(hand):
    folded=[.8,0,1.6,1.2]*2 + [0,.8,0,1.6,1.2]
    if hand=="point":
        return np.array([.2,0,.1,0,.4,0,0,0,0]+folded)
    if hand=="flat":
        return np.zeros(22)
    # Uniform samples of contact gap in mm from -4 to 24, left/right mirrored.
    angles=np.array([
        [1.47572,-.14381,.52579,.3491,.18472,.74311,-.03654,.62628,.95618],
        [1.46231,-.17748,.57380,.3491,.17436,.72271,-.03660,.61047,.99235],
        [1.45099,-.20950,.61567,.3491,.16837,.70450,-.03661,.58947,1.03152],
        [1.44137,-.24019,.65239,.3491,.16617,.68874,-.03654,.56274,1.07397],
        [1.43316,-.26978,.68473,.3491,.16713,.67579,-.03640,.52950,1.12014],
        [1.42617,-.29843,.71320,.3491,.17091,.66618,-.03619,.48851,1.17072],
        [1.42022,-.32625,.73820,.3491,.17718,.66077,-.03590,.43775,1.22688],
        [1.41730,-.34910,.78057,.3491,.10978,.66113,-.03552,.37341,1.29086]])
    if not -2<=hand<=24:raise ValueError("Expected -2 to 24 mm gap")
    j=min(6,int(hand/4+1))
    return np.r_[angles[j]+(hand/4+1-j)*(angles[j+1]-angles[j]),folded]


_lo=np.array([-2.79253,-.436332,-1.832596,-2.0944,-1.8326,-.959931,-1.5708])
_hi=np.array([2.79253,3.57792,1.832596,2.0944,1.8326,.785398,1.5708])
_digits=("thumb","index","middle","ring","pinky")


class _Limb:
    def __init__(self,side):
        self.side = side
        d = obs[side]
        self.q = np.array(d["q_rad"])
        self.target = np.array(d["target_rad"])
        self.R = np.array(d["hand_R"])
        self.grip = [82,33 if side=="right" else -33,120]
        cam=obs["cameras"][side+"_wrist"]
        self._lens=self.R.T@(np.array(cam["p_mm"])-d["points_mm"]["wrist"])
        self._lensR=self.R.T@cam["R"]
        self._tree=None

    def _state(self,q,axes=False):
        # Lists accelerate the allowlisted Python forward-kinematics routine.
        info=fk(self.side,np.asarray(q).tolist(),axes=axes)
        R=np.asarray(info["hand_R"])
        pt={k:np.asarray(v) for k,v in info["points_mm"].items()}
        pt["grip"]=pt["wrist"]+R@self.grip
        pt["camera"]=pt["wrist"]+R@self._lens
        return pt,R,info

    def info(self,q=None):
        pt,R,_=self._state(self.q if q is None else q)
        return dict(pt, R=R, camera_R=R@self._lensR)

    def shape(self,hand,q=None):
        v=np.array(self.target if q is None else q,dtype=float,copy=True)
        if isinstance(hand,dict):
            for k,x in hand.items():v[int(k)]=x
        elif hand is not None:
            v[7:]=_fingers(hand)
        return v

    def ik(self,p,R=None,part="index",hand=None,q=None,tries=4):
        """Bounded IK with analytic Jacobian, mild posture regularization.

        Returns best effort even when unreachable. Use info() to inspect it.
        Set R=False for free orientation; None preserves the seed orientation.
        """
        q=self.shape(hand,q)
        q[:7]=np.clip(q[:7],_lo,_hi)
        p=np.asarray(p)
        Rgoal=np.asarray(self.info(q)["R"] if R is None else R)
        free=R is False
        target=q[:7].copy()
        last,cache=None,None

        def terms(angles):
            nonlocal last,cache
            if last is not None and np.array_equal(last,angles):return cache
            last=angles.copy()
            q[:7]=angles
            pt,A,details=self._state(q,True)
            origins=np.asarray(details["joint_origins_mm"][:7])
            axes=np.asarray(details["joint_axes"][:7])
            x=pt[part]
            residual=[x-p]
            jac=[np.cross(axes,x-origins).T]
            if not free:
                residual.append((70*(A-Rgoal).T).ravel())
                jac.append(70*np.cross(axes[:,None,:],A.T).reshape(7,9).T)
            reg=.6
            residual.append(reg*(angles-target))
            jac.append(reg*np.eye(7))
            cache=np.concatenate(residual),np.vstack(jac)
            return cache

        rng=np.random.default_rng(13)
        best=None
        for k in range(max(1,tries)):
            start=target.copy()
            if k==1:start[[2,4,6]] *= -1
            if k>=2:start=np.clip(start+rng.normal(size=7)*1.6,_lo,_hi)
            fit=scipy.optimize.least_squares(lambda a:terms(a)[0],start,
                        jac=lambda a:terms(a)[1],bounds=(_lo,_hi),max_nfev=55,
                        ftol=3e-6,xtol=2e-6)
            if best is None or fit.cost<best.cost:best=fit
            if np.linalg.norm(best.fun[:-7])<.2:break
        q[:7]=best.x
        return q

    def path(self,points,R=None,part="index",hand=None,q=None):
        """First vertex is a joint-space approach; later legs track tool paths."""
        points=np.atleast_2d(points)
        q=self.ik(points[0],R,part,hand,q)
        Q=[q]
        for a,b in zip(points,points[1:]):
            for p in np.linspace(a,b,max(2,int(np.ceil(np.linalg.norm(b-a)/15))+1))[1:]:
                q=self.ik(p,R,part,q=q,tries=1)
                Q.append(q)
        return np.array(Q)

    def send(self,Q,v=100,w=.7):
        """Sample joint path, assigning time by fingertip/case travel and joint slew."""
        Q=np.atleast_2d(Q)
        rows=[]
        now=0
        start=self.target
        for end in Q:
            # Include curvature of longer joint-space segments.
            delta=float(np.max(abs(end-start)))
            n=max(1,int(np.ceil(delta/.25)))
            pts=np.array([list(self._state(x)[0].values()) for x in np.linspace(start,end,n+1)])
            length=n*float(np.linalg.norm(np.diff(pts,axis=0),axis=2).max())
            ticks=max(1,int(np.ceil(max(delta/w,length/v)/.02)))
            if now+ticks>15000:raise ValueError("Trajectory exceeds 300 s")
            # Hold target until next 20–80 ms reference change.
            times=np.rint(np.linspace(0,ticks,1+(ticks+3)//4)).astype(int)
            changed=np.flatnonzero(abs(end-start)>1e-8)
            for k in times:
                if k==0 and rows:continue
                f=k/ticks
                at=round((now+int(k))*.02,2)
                pair=[[int(i),round(float(start[i]+f*(end[i]-start[i])),6)]
                      for i in (range(len(start)) if not rows else changed)]
                rows.append({"at":at,self.side:{"joints":pair}})
            now+=ticks
            start=end
        rows[0]["speed"]=1.
        return {"trajectory":rows,"seconds":min(5.,round(now*.02+1.4,2))}

    def _balls(self,q):
        pt,R,data=self._state(q,True)
        origins=np.array(data["joint_origins_mm"])
        axes=np.array(data["joint_axes"])
        s=(1 if self.side=="right" else -1)
        def segment(start,end,n):
            return start+np.linspace(0,1,n)[:,None]*(end-start)
        shoulder=origins[1]+s*50.1*axes[1]
        elbow=origins[3]+s*35.45*axes[3]
        wrist=origins[5]+s*38.1*axes[5]
        yield "arm",np.vstack((segment(shoulder,elbow,13),
                               segment(elbow,wrist,12),segment(wrist,pt["wrist"],5))),40.
        palm=[[0,y,z] for y in (-21,0,21) for z in (16,36,56,76)]
        yield "palm",pt["wrist"]+palm@R.T,26.
        # D415 in optical coordinates: +X image right, +Z into scene.
        # A line of approximate bounding spheres over the rounded housing.
        centers=np.c_[np.linspace(-3.,73.,11),np.zeros(11),
                      [-10.125]*10+[-6.4]]
        yield "camera",pt["camera"]+centers@(R@self._lensR).T,14.
        for name,base in zip(_digits,(7,12,16,20,25)):
            path=[origins[base],origins[base+2],
                  origins[base+(4 if name=="thumb" else 3)],pt[name]]
            balls=np.vstack([segment(x,y,5) for x,y in zip(path,path[1:])])
            yield name,balls,10.5

    def _mask(self):
        # The mounting bracket and corners of robot casings appear in depth.
        # Remove them as well as the smaller coarse sweep shapes.
        pose=self.info()
        rear=pose["camera"]+pose["camera_R"]@[35,0,-23]
        yield np.linspace(pose["wrist"],rear,6),24.
        for key,balls,r in self._balls(self.q):
            yield balls,r+{"arm":19,"palm":15,"camera":8}.get(key,5)
            if key=="thumb":
                yield balls[:6],25.

    def check(self,Q,start=True):
        """Min estimated gap by body region vs the visible depth cloud.

        Includes straight joint interpolation. Does not certify clearance
        from unobserved, thin, moving or self-occluded geometry.
        """
        if self._tree is None:
            tree=scipy.spatial.cKDTree
            points=np.concatenate([cloud(view=key,step=4)[0] for key in depth_mm])
            # Remove points likely to be this robot. This also removes close
            # obstacles near current contacts. Leave the other arm in view.
            for balls,r in self._mask():
                keep=tree(balls).query(points,distance_upper_bound=r)[0]
                points=points[~np.isfinite(keep)]
            self._tree=tree(points)
        Q=np.atleast_2d(Q)
        if start:Q=np.vstack([self.q,Q])
        path=[Q[0]]
        for x,y in zip(Q,Q[1:]):
            n=max(1,int(np.ceil(np.max(abs(x-y))/.035)))
            path.extend(np.linspace(x,y,n+1)[1:])
        proxies={}
        for q in path:
            for name,balls,r in self._balls(q):
                proxies.setdefault((name,r),[]).append(balls)
        gap={}
        for (name,r),rows in proxies.items():
            d,i=self._tree.query(np.vstack(rows),distance_upper_bound=r+100)
            j=int(d.argmin())
            if np.isfinite(d[j]):
                gap[name]=[round(float(d[j]-r),1),self._tree.data[i[j]].round(1)]
        return {"end":{k:p.round(3) for k,p in self.info(Q[-1]).items()},
                "sweep_mm":gap}


lh,rh=_Limb("left"),_Limb("right")
