"""Generates iPod_30pin_Dock_Receptacle_SMD.step (simplified model, real outer dimensions).

Dimensions from the 4UCON 17560 drawing (SparkFun DEV-08035 datasheet):
https://web.archive.org/web/20130131020646/http://www.sparkfun.com/datasheets/DevTools/iPod/iPod-SMD.pdf

Run (needs FreeCAD, no GUI):
    freecadcmd iPod_30pin_Dock_Receptacle_SMD.py

Model frame = KiCad footprint frame: X right, Y up (footprint -Y), Z up from the PCB surface,
origin in the middle of the signal pad row. Mating face is at Y = FRONT.
"""
import os
import re
import sys

import FreeCAD as App
import Part
from FreeCAD import Vector as V

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "iPod_30pin_Dock_Receptacle_SMD.step")

# --- drawing dimensions (mm) ---
W = 21.40            # shell width
DEPTH = 6.05         # shell depth
H = 2.90             # total height above PCB
STANDOFF = 0.10
T = 0.20             # shell sheet thickness
REAR = 0.575         # shell rear face, measured from the pad row centre
FRONT = REAR + DEPTH  # 6.625, mating face
PITCH, NPINS, PIN_W = 0.50, 30, 0.20
TAIL_END = REAR - 0.95          # contact tails stick out 0.95 behind the shell
PEG_X, PEG_Y, PEG_D, PEG_L = 6.25, 2.125, 1.00, 1.00
TAB_Y, TAB_W, TAB_SPAN = 2.475, 0.95, 24.10   # SMD solder tabs (pads MP)
LEG_X, LEG_Y, LEG_W, LEG_L = 10.825, 5.025, 0.80, 0.90  # shell legs in the board holes
WIN_FROM_FRONT, WIN_LEN, WIN_H = 1.20, 1.80, 1.05       # side windows (plug latches)
KEY_SPAN, KEY_H = 19.30, 2.40 - 1.85                    # lower corner keys of the cavity
# --- estimated from the drawing views (not dimensioned) ---
BACK_WALL = 1.20
TONGUE_W, TONGUE_Z0, TONGUE_Z1, TONGUE_RECESS = 15.8, 1.55, 2.20, 0.50
WIN_Z0 = 0.89


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def rounded_bar(x0, x1, y0, y1, z0, z1, r):
    """Box with the four edges running along Y filleted."""
    b = box(x0, x1, y0, y1, z0, z1)
    edges = [e for e in b.Edges if abs(e.tangentAt(e.FirstParameter).y) > 0.99]
    return b.makeFillet(r, edges)


def mirror_x(shape):
    return shape.mirror(V(0, 0, 0), V(1, 0, 0))


def both(shape):
    return shape.fuse(mirror_x(shape))


hw = W / 2
z0, z1 = STANDOFF, H

# shell: tube open at front and rear
outer = rounded_bar(-hw, hw, REAR, FRONT, z0, z1, 0.40)
inner = rounded_bar(-hw + T, hw - T, REAR - 1, FRONT + 1, z0 + T, z1 - T, 0.20)
shell = outer.cut(inner)
win_y1 = FRONT - WIN_FROM_FRONT
shell = shell.cut(both(box(hw - T - 0.1, hw + 0.1, win_y1 - WIN_LEN, win_y1, WIN_Z0, WIN_Z0 + WIN_H)))
pegs = both(Part.makeCylinder(PEG_D / 2, PEG_L + z0 + T, V(PEG_X, PEG_Y, -PEG_L), V(0, 0, 1)))
shell = shell.cut(pegs)
tab = box(hw - T, TAB_SPAN / 2, TAB_Y - TAB_W / 2, TAB_Y + TAB_W / 2, 0, T)
tab = tab.fuse(box(hw - T, hw, TAB_Y - TAB_W / 2, TAB_Y + TAB_W / 2, 0, 0.7))
leg = box(LEG_X - T / 2, LEG_X + T / 2, LEG_Y - LEG_W / 2, LEG_Y + LEG_W / 2, -LEG_L, 0.9)
leg = leg.fuse(box(hw - T / 2, LEG_X + T / 2, LEG_Y - LEG_W / 2, LEG_Y + LEG_W / 2, 0.3, 0.9))
shell = shell.fuse(both(tab)).fuse(both(leg)).removeSplitter()

# housing: back wall, lower corner keys, contact tongue, locating pegs
cavity = rounded_bar(-hw + T, hw - T, REAR, FRONT - 0.1, z0 + T, z1 - T, 0.20)
housing = cavity.common(box(-hw, hw, REAR, REAR + BACK_WALL, 0, H))
key = box(KEY_SPAN / 2, hw, REAR + BACK_WALL, FRONT - 0.1, 0, z0 + T + KEY_H)
housing = housing.fuse(cavity.common(both(key)))
housing = housing.fuse(box(-TONGUE_W / 2, TONGUE_W / 2, REAR + BACK_WALL, FRONT - TONGUE_RECESS, TONGUE_Z0, TONGUE_Z1))
housing = housing.fuse(pegs).removeSplitter()

# contacts: tail on the pad, riser behind the housing, blade under the tongue
parts = []
for i in range(NPINS):
    x = -PITCH * (NPINS - 1) / 2 + PITCH * i
    xa, xb = x - PIN_W / 2, x + PIN_W / 2
    parts.append(box(xa, xb, TAIL_END, REAR, 0, 0.15))
    parts.append(box(xa, xb, REAR - 0.15, REAR, 0, 1.65))
    parts.append(box(xa, xb, REAR + BACK_WALL, FRONT - TONGUE_RECESS - 0.3, TONGUE_Z0 - 0.08, TONGUE_Z0))
contacts = Part.makeCompound(parts)

COLOURS = {"Shell": (0.80, 0.80, 0.78), "Housing": (0.08, 0.08, 0.08), "Contacts": (0.85, 0.70, 0.25)}


def add_colours(path, colours):
    """Headless FreeCAD writes no colours, so append AP214 styled items per solid."""
    text = open(path).read()
    products = sorted((int(i), n) for i, n in re.findall(r"#(\d+)\s*=\s*PRODUCT\('([^']*)'", text))
    solids = [int(i) for i in re.findall(r"#(\d+)\s*=\s*MANIFOLD_SOLID_BREP\(", text)]
    reps = [
        (set(re.findall(r"#\d+", items)), ctx)
        for items, ctx in re.findall(r"SHAPE_REPRESENTATION\('[^']*',\(([^;]*?)\),\s*(#\d+)\s*\);", text)
    ]
    nxt = max(int(i) for i in re.findall(r"^#(\d+)\s*=", text, re.M)) + 1
    out, styled = [], {}
    for sid in solids:
        name = [n for i, n in products if i < sid][-1]
        ctx = next(c for items, c in reps if "#%d" % sid in items)
        r, g, b = colours[name]
        out += [
            "#%d = COLOUR_RGB('',%g,%g,%g);" % (nxt, r, g, b),
            "#%d = FILL_AREA_STYLE_COLOUR('',#%d);" % (nxt + 1, nxt),
            "#%d = FILL_AREA_STYLE('',(#%d));" % (nxt + 2, nxt + 1),
            "#%d = SURFACE_STYLE_FILL_AREA(#%d);" % (nxt + 3, nxt + 2),
            "#%d = SURFACE_SIDE_STYLE('',(#%d));" % (nxt + 4, nxt + 3),
            "#%d = SURFACE_STYLE_USAGE(.BOTH.,#%d);" % (nxt + 5, nxt + 4),
            "#%d = PRESENTATION_STYLE_ASSIGNMENT((#%d));" % (nxt + 6, nxt + 5),
            "#%d = STYLED_ITEM('color',(#%d),#%d);" % (nxt + 7, nxt + 6, sid),
        ]
        styled.setdefault(ctx, []).append("#%d" % (nxt + 7))
        nxt += 8
    for ctx, items in styled.items():
        out.append("#%d = MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),%s);" % (nxt, ",".join(items), ctx))
        nxt += 1
    head, sep, rest = text.rpartition("ENDSEC;")
    open(path, "w").write(head + "\n".join(out) + "\n" + sep + rest)
    return len(solids)


doc = App.newDocument("iPod30")
objs = []
for name, shape in (("Shell", shell), ("Housing", housing), ("Contacts", contacts)):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    objs.append(o)
doc.recompute()

bb = Part.makeCompound([o.Shape for o in objs]).BoundBox
print("bbox X %.3f..%.3f  Y %.3f..%.3f  Z %.3f..%.3f" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
print("valid:", all(o.Shape.isValid() for o in objs))

import Import  # noqa: E402

Import.export(objs, OUT)
print("coloured solids:", add_colours(OUT, COLOURS))
print("written", OUT, os.path.getsize(OUT), "bytes")
sys.stdout.flush()
os._exit(0)
