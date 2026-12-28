"""Motion marks for the slot-2 Andes scenes written before galib (aconcagua, cotopaxi): `mo(s, name)` opens a
galib.mark (unique name per scene, group from the name) and `mc(s)` closes it, so the c1 open/close group code
keeps its shape while every moving element lands in galib's mark format (split_layers / layers export)."""
import galib as g

GROUP = {"mules": "animals", "glints": "glints", "flag": "flags", "condor": "birds", "stars": "stars",
         "windows": "lights", "cars": "trains", "tail": "animals", "clouds": "clouds", "headlamps": "lights"}


def mo(s, name):
    if not hasattr(s, "_mcount"):
        s._mcount, s._mstack = {}, []
    k = s._mcount.get(name, 0) + 1
    s._mcount[name] = k
    cm = g.mark(s, name if k == 1 else f"{name}-{k}", GROUP[name])
    cm.__enter__()
    s._mstack.append(cm)


def mc(s):
    s._mstack.pop().__exit__(None, None, None)
