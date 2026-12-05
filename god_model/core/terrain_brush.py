"""A round terrain brush follows one straight stroke or a single right-angle turn."""
from functools import lru_cache
from math import hypot, sqrt


@lru_cache(maxsize=256)
def brush_geometry(region, path=None):
    x, y, w, h = region
    radius = max(.72, min(2., min(w,h)*.15))
    pad_x = min(int(radius+.5), (w-1)//2) if w>4 else 0
    pad_y = min(int(radius+.5), (h-1)//2) if h>4 else 0
    left, right = x+pad_x, x+w-1-pad_x
    top, bottom = y+pad_y, y+h-1-pad_y
    if path is not None:
        points = path
        if any(not (x<=cx<x+w and y<=cy<y+h) for cx,cy in points):
            raise ValueError("Brush path outside region")
        axes = []
        for (ax,ay),(bx,by) in zip(points,points[1:]):
            if (ax==bx)==(ay==by):
                raise ValueError("Brush segments must be horizontal or vertical")
            axes.append(ax==bx)
        if len(axes)==2 and axes[0]==axes[1]:
            raise ValueError("Use a single right-angle turn")
    elif min(w,h) < 4:
        if w>=h:
            points = [(x, y+(h-1)//2),(x+w-1,y+(h-1)//2)]
        else:
            points = [(x+(w-1)//2,y),(x+(w-1)//2,y+h-1)]
    elif (x//w+y//h)%3==0:
        points = [(left,(top+bottom)//2),(right,(top+bottom)//2)]
    else:
        points = [(left,top),(right,top),(right,bottom)]
    points = tuple((a+.5,b+.5) for a,b in points)
    length = sum(hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:]))
    # First contact of the moving disk with each cell centre.
    contacts = {}
    travelled = 0.
    for a,b in zip(points,points[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]
        span=hypot(dx,dy)
        for cy in range(y,y+h):
            for cx in range(x,x+w):
                u,v=cx+.5-a[0],cy+.5-a[1]
                along=(u*dx+v*dy)/span if span else 0.
                closest=max(0.,min(span,along))
                dist=hypot(u-dx*closest/max(span,1.),v-dy*closest/max(span,1.))
                if dist>radius:
                    continue
                perpendicular=abs(u*dy-v*dx)/span if span else 0.
                touch=max(0.,along-sqrt(max(0.,radius**2-perpendicular**2)))
                contacts.setdefault((cy,cx),(travelled+touch)/max(1.,length))
        travelled+=span
    return points, radius, tuple((r,c,t) for (r,c),t in contacts.items())
