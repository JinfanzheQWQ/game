"""Bounded expression sculpt, evaluated in the unchanged anatomical coordinates.

The r25 fitted surface and its pigment coordinates remain the baseline. Deltas
here are metres and do not alter the cranium, ears, shoulders or world scale.
"""
import math

def bell(value, center, width):
    return math.exp(-((value-center)/width)**2)

def refine(position, anatomy):
    x,y,z=anatomy
    px,py,pz=position
    front=max(0.,min(1.,(z-.50)/.45))
    side=1 if x>=0 else -1
    # A relaxed upper lid, with restrained lower-lid support from the smile.
    lid=bell(abs(x),.294,.20)*front
    pz-=.0012*bell(y,7.09,.075)*lid
    pz+=.0007*bell(y,6.95,.065)*lid
    pz+=.0008*bell(abs(x),.46,.10)*bell(y,7.02,.10)*front
    # Lift and widen only the corner, not the entire labial region.
    corner=bell(abs(x),.245,.105)*bell(y,6.315,.105)*front
    pz+=.0018*corner
    px+=side*.0010*corner
    # Soften the projected central upper lip and the deep corner dimple.
    py+=.0018*bell(x,0,.23)*bell(y,6.36,.075)*front
    py-=.0011*bell(abs(x),.36,.12)*bell(y,6.31,.16)*front
    # Restore a broader adult chin and quieter cheek-to-mouth transition.
    px+=px*.035*bell(y,6.01,.25)*front
    py+=.0010*bell(abs(x),.47,.18)*bell(y,6.54,.23)*front
    return px,py,pz
