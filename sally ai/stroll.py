"""Quiet desktop walks, in pixels. No screenshots or application tracking."""
import math
import random


class Stroll:
    def __init__(self, now):
        self.rest(now, 2.5)

    def rest(self, now, pause):
        self.until = now + pause
        self.path = None

    def plan(self, now, x, y, bounds):
        left, top, right, bottom = bounds
        width = right-left
        if width < 12:
            self.rest(now, 10)
            return
        if x-left < width*.22:
            direction = 1
        elif right-x < width*.22:
            direction = -1
        else:
            direction = random.choice([-1,1])
        space = right-x if direction>0 else x-left
        length = min(space, random.uniform(190, 525))
        end_x = x + length*direction
        # Favour the bottom of the desktop without jumping after a drag.
        goal = bottom-random.choice([0, 0, 12, 35, 90, 160])
        end_y = min(bottom, max(top, y+max(-length*.27,min(length*.27,goal-y))))
        duration = length / random.uniform(62,86)
        self.path = (now, x, y, end_x, end_y, duration)

    def step(self, now, x, y, bounds):
        if now < self.until:
            return None
        if self.path is None:
            self.plan(now, x, y, bounds)
            if not self.path:
                return None
        start, x0, y0, x1, y1, duration = self.path
        t = min(1, max(0,(now-start)/duration))
        # Ease just the first and last steps. Match foot timing to distance.
        v = (t-.08*math.sin(2*math.pi*t))
        px=x0+(x1-x0)*v
        py=y0+(y1-y0)*v
        phase=int(abs(px-x0)/5)%12
        if t>=1:
            self.rest(now,random.uniform(6,19))
        return round(px),round(py),'right' if x1>x0 else 'left',phase
