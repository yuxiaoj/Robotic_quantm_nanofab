"""Place printed stock labels and dial faces on rigid surfaces."""
import math


def decal(room, body, name, project, *, cols=1, rows=1, rough=.56, metal=0., emission=0.):
    """Map a design in artwork.py to project(u,v). Both coordinates span
    [-.5,.5] with positive v pointing up the image. Tessellate curved surfaces.
    """
    mat = 'decal_'+name
    room.material(mat, '#ffffff', metal=metal, rough=rough, style=mat, emission=emission)
    vertices, faces, uv = [], [], []
    for j in range(rows+1):
        for i in range(cols+1):
            u, v = i/cols, j/rows
            vertices.append(project(u-.5, v-.5))
            uv.append((u, v))
            if i and j:
                k = len(vertices)-1
                faces.append((k-cols-2, k-cols-1, k, k-1))
    body.mesh(vertices, faces, mat, smooth=True, uv=uv)


def disc(room, body, name, project, *, rough=.48):
    """Circular gauge face. The image bounds circumscribe the disc."""
    mat = 'decal_'+name
    room.material(mat, '#ffffff', rough=rough, style=mat)
    n = 72
    uv = [(.5,.5)]
    for i in range(n):
        angle = i*math.tau/n
        uv.append((.5+.5*math.cos(angle), .5+.5*math.sin(angle)))
    vertices = [project(x-.5,y-.5) for x,y in uv]
    faces = [(0,1+i,1+(i+1)%n) for i in range(n)]
    body.mesh(vertices, faces, mat, uv=uv)
