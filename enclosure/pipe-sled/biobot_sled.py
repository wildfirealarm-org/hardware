# biobot_sled.py  -  Autodesk Fusion script, v10
#
# Builds the printed sled that carries a Wildfire Alarm node inside a PVC
# pipe, the printed bottom cage the pipe stands in, and a reference model of
# the pipe so the fit can be checked on screen. Two variants, chosen with
# VARIANT below:
#
#   'micro3'  3-inch pipe, battery only: PCB and battery in a line.
#   'solar6'  6-inch pipe with the Victron solar charge controller.
#
# How to run:
#   Utilities tab -> Add-Ins -> Scripts and Add-Ins -> "+" next to My Scripts
#   -> "Script or add-in from device" -> pick this folder (the .py must keep
#   the folder's name). Select biobot_sled and press Run, in a NEW design.
#   It writes four STL files next to itself when it finishes.
#
# Coordinates: Z runs up the tube. Z = 0 is the bottom end of the pipe, where
# the nose disc's outer face rests on the cage's ledge. The tube centreline is
# X = 0, Y = 0. The plate is a slab PLATE_DROP below the centreline, at
# negative X, and every component stands on its +X face.
#
# Assembly is bolts and captive nuts only: every nut drops into a hex pocket
# printed in the part and is held there while the bolt is turned. Nothing is
# self-tapped or drilled. Fastener list and steps: README.md.
#
# Printing, all four without supports:
#   plate      flat underside on the bed, standoffs pointing up
#   nose disc  outer (sensor) face on the bed, joint blocks and antenna fin up
#   top disc   outer face on the bed, joint blocks pointing up
#   cage       floor on the bed, socket pointing up

import math
import os
import traceback

import adsk.core
import adsk.fusion

# ---------------------------------------------------------------------------
# Choose the variant
# ---------------------------------------------------------------------------
VARIANT = 'micro3'       # 'micro3' or 'solar6'

# ---------------------------------------------------------------------------
# Parameters common to both variants (mm)
# ---------------------------------------------------------------------------
SENSOR_ZONE = 60.0       # height of the open sensor zone inside the cage
TUBE_EXTRA = 30.0        # pipe above the top disc, inside the cleanout adapter
TUBE_SHOW = True         # draw the reference pipe as an extra component
PLATE_T = 5.0            # plate thickness (no rails: the plate prints flat)
BULK_T = 5.0             # disc thickness, deep enough for a nut pocket
RIM_RELIEF = 0.8         # step cut on each disc's bed-side rim: removes elephant's foot
FIT = 0.2                # gap between the plate's end and a disc face
BLOCK_D = 12.0           # how far each joint block reaches along the tube
PRINT_BED = 250.0        # longest side of your printer's bed
BRIM = 10.0              # room a brim needs, for the bed-size warning

# Printed holes come out smaller than drawn. HOLE_COMP is added to every bolt
# hole, and twice to every nut pocket, so parts go together straight off the
# printer. If a nut still will not drop in, raise it to 0.4 and reprint.
HOLE_COMP = 0.3
M3_HOLE = 3.2 + HOLE_COMP
M3_NUT_AF = 5.5 + 2 * HOLE_COMP          # across flats; a standard M3 hex nut is 5.5
M3_NUT_DEPTH = 2.4 + HOLE_COMP           # a standard M3 hex nut is 2.4 thick
M25_HOLE = 2.7 + HOLE_COMP
M25_NUT_AF = 5.0 + 2 * HOLE_COMP
M25_NUT_DEPTH = 2.0 + HOLE_COMP
POCKET_MOUTH = 0.4       # extra width and depth at the mouth of pockets that print on the bed

# PCB (fire-detection-device rev A, from the gerbers): 70.0 x 52.0 mm once the
# panel rails are snapped off. Three plated 3.0 mm mounting holes, 2.8 mm in
# from the edges, at every corner except the Nano's. It lies with its 52 mm
# side across the sled and the JST sensor connectors (the gerber x = 70 edge)
# toward the nose. PCB_H is the space reserved above the plate, standoffs
# included.
PCB_W, PCB_L, PCB_H = 52.0, 70.0, 40.0
PCB_HOLES = [(2.8, 49.2), (67.2, 2.8), (67.2, 49.2)]   # gerber (x, y), origin bottom-left
PCB_BOSS_OD, PCB_BOSS_H = 7.0, 6.0
# Battery, 10 800 mAh pack, lying flat.
BAT_W, BAT_L, BAT_H = 60.0, 107.0, 32.0
# Victron SmartSolar 75/15, measured: 100 x 113 x 31 mm, mounting holes 105 mm
# apart along its length and 85 mm across. Mounted sideways (solar6 only).
VIC_W, VIC_L, VIC_H = 113.0, 100.0, 31.0
VIC_HOLE_DY, VIC_HOLE_DZ = 105.0, 85.0
VIC_BOSS_OD, VIC_BOSS_H = 9.0, 4.0
# Sensors, bolted to the outer face of the nose disc.
BME_SIZE, BME_PITCH = 25.4, 20.32        # SparkFun 1 x 1 in Qwiic board, 4 holes
BMV_SIZE, BMV_PITCH = 30.0, 26.0         # SparkFun BMV080 housing, 2 holes
BMV_DEPTH = 15.0                         # how far the BMV080 housing hangs below the disc
BMV_HOLES_ALONG = 'y'                    # 'y' across the disc, 'x' toward its centre
# Battery strap slots: 27 mm for a 25 mm (1 in) strap.
SLOT_L, SLOT_W = 27.0, 4.0
FINGER_D = 26.0          # pull hole in the top disc
CABLE_D = 10.0           # solar lead pass-through in the top disc (solar6)
# Antennas, both kept inside the pipe: PVC and PETG barely affect radio.
# The flexible LTE antenna sticks to a fin that stands off the nose disc,
# away from the battery; a GPS patch sits on the top disc's outer face.
ANT_L, ANT_W, ANT_T = 100.0, 20.0, 1.0   # flexible LTE antenna
FIN_T = 3.0
FIN_W = ANT_W + 4.0
FIN_L = ANT_L + 10.0
GPS_SIZE, GPS_HOLE_D = 25.0, 6.0         # ceramic patch, and the hole its cable goes through
# GPS_PATCH (per variant) is where the patch's centre goes on the top disc's
# outer face; nothing is printed there, it is placement for the README.

# Bottom cage: slips over the pipe's bottom end and is held by a hose clamp.
# A ledge inside carries the sled at the right height; large windows let air
# through the sensor zone so sun-warmed air cannot pool around the sensors.
SOCK_H = 20.0            # how far the socket goes up the outside of the pipe
SOCK_CLEAR = 0.4         # radial clearance, socket to pipe
SOCK_WALL = 3.0
CAGE_WALL = 4.0
LIP_T = 3.0              # ledge the pipe end and the nose disc rest on
FLOOR_T = 3.0
FLOOR_LIP = 6.0          # floor ring width; the mesh disc lies on it
SLIT_N, SLIT_W, SLIT_D = 4, 2.0, 15.0    # slits so the clamp can grip the pipe
WIN_FRACTION = 0.5       # share of the cage wall that is window

VARIANTS = {
    'micro3': dict(
        title='3-inch micro, battery only',
        PIPE_ID=77.9, PIPE_OD=88.9,          # 3 in Sch 40 / DWV, largest bore
        PIPE_ID_MIN=76.4,                    # thickest wall the standard allows
        CLEAR=1.2,                           # radial clearance, disc edge to pipe wall
        PLATE_W=64.0, PLATE_DROP=16.0,
        BLOCK_H=8.0, BLOCKS=[(-25.0, -14.5), (14.5, 25.0)], JOINT_Y=[-19.75, 19.75],
        SOLAR=False, NOSE_GAP=15.0, BAT_PLUG_GAP=35.0,
        SENSOR_X=1.0, BMV_Y=-15.5, BME_Y=15.5,
        CABLE_SLOT=(20.0, -8.0, 27.0, 8.0),  # x0, y0, x1, y1 through the nose disc
        FINGER=(12.0, 0.0), GPS_HOLE=(-6.0, 20.0), GPS_PATCH=(-17.0, 0.0),
        FIN_X_OUT=34.0,                      # outer face of the antenna fin
        WINDOWS=8,
    ),
    'solar6': dict(
        title='6-inch with solar charge controller',
        PIPE_ID=154.1, PIPE_OD=168.3,        # 6 in Sch 40 / DWV, largest bore
        PIPE_ID_MIN=152.0,
        CLEAR=1.5,
        PLATE_W=136.0, PLATE_DROP=30.0,
        BLOCK_H=10.0, BLOCKS=[(-47.0, -4.0)], JOINT_Y=[-40.0, -11.0],
        SOLAR=True, NOSE_GAP=16.0, BAT_PLUG_GAP=None,
        SENSOR_X=2.5, BMV_Y=-14.0, BME_Y=-48.0,
        CABLE_SLOT=(-23.5, -48.5, -16.5, -32.5),
        FINGER=(40.0, 0.0), GPS_HOLE=(8.0, -18.0), GPS_PATCH=(-9.5, -18.0),
        FIN_X_OUT=55.0,
        WINDOWS=12,
    ),
}


# ---------------------------------------------------------------------------
# Layout: plain numbers, no Fusion calls, so it can be checked on its own
# ---------------------------------------------------------------------------
class Layout:
    pass


def layout(variant=None):
    v = VARIANTS[variant or VARIANT]
    L = Layout()
    L.name = variant or VARIANT
    L.__dict__.update(v)
    L.BULK_R = L.PIPE_ID / 2.0 - L.CLEAR
    L.X_LO = -(L.PLATE_DROP + PLATE_T / 2.0)          # plate underside
    L.X_HI = -(L.PLATE_DROP - PLATE_T / 2.0)          # plate top face
    L.X_BLOCK_TOP = L.X_LO - FIT
    L.X_BLOCK_BOT = L.X_BLOCK_TOP - L.BLOCK_H

    if L.SOLAR:
        # PCB and battery side by side, the Victron above them. The top joint
        # block sits under the Victron's end, clear of its bolts, so the room
        # it used to take goes to the battery's plug at the nose end.
        L.Y_PCB = -(L.PLATE_W / 2.0 - PCB_W / 2.0 - 2.5)
        L.Y_BAT = L.Y_PCB + PCB_W / 2.0 + 4.0 + SLOT_W + 2.0 + BAT_W / 2.0
        L.Z_PCB = BULK_T + L.NOSE_GAP + SLOT_W + 2.0
        L.Z_BAT = L.Z_PCB
        L.Z_BAT_END = L.Z_BAT + BAT_L
        L.Z_SLOT_LO = L.Z_BAT - 2.0 - SLOT_W / 2.0
        L.Z_SLOT_HI = L.Z_BAT_END + 2.0 + SLOT_W / 2.0
        L.Z_VIC = L.Z_SLOT_HI + SLOT_W / 2.0 + 4.0
        L.Z_VIC_END = L.Z_VIC + VIC_L
        L.PLATE_L = L.Z_VIC_END + 4.0 + BULK_T
        # Two straps at right angles: one across the battery, one along it.
        L.Y_SLOT_A = L.Y_BAT - BAT_W / 2.0 - 2.0 - SLOT_W / 2.0
        L.Y_SLOT_B = L.Y_BAT + BAT_W / 2.0 + 2.0 + SLOT_W / 2.0
        L.Z_ACROSS = L.Z_BAT + BAT_L / 2.0
    else:
        # PCB at the nose, battery behind it, both on the centreline.
        L.Y_PCB = 0.0
        L.Y_BAT = 0.0
        L.Z_PCB = BULK_T + L.NOSE_GAP                 # room for the JST plugs to bend
        L.Z_BAT = L.Z_PCB + PCB_L + L.BAT_PLUG_GAP    # room for the DC plug and USB-C
        L.Z_BAT_END = L.Z_BAT + BAT_L
        L.Z_SLOT_LO = L.Z_BAT - 2.0 - SLOT_W / 2.0
        L.Z_SLOT_HI = L.Z_BAT_END + 2.0 + SLOT_W / 2.0
        L.PLATE_L = L.Z_SLOT_HI + SLOT_W / 2.0 + 6.0 + BULK_T
        # One strap along the battery holds it to the plate.

    L.Z_PLATE0 = BULK_T + FIT
    L.Z_PLATE1 = L.PLATE_L - BULK_T - FIT
    L.PRINT_LEN = L.Z_PLATE1 - L.Z_PLATE0
    L.TUBE_LEN = L.PLATE_L + TUBE_EXTRA               # the pipe starts at the cage ledge

    y0 = L.Y_PCB - PCB_W / 2.0
    L.PCB_AT = [(y0 + gy, L.Z_PCB + (PCB_L - gx)) for gx, gy in PCB_HOLES]
    if L.SOLAR:
        zc = L.Z_VIC + VIC_L / 2.0
        L.VIC_AT = [(dy, zc + dz) for dy in (-VIC_HOLE_DY / 2.0, VIC_HOLE_DY / 2.0)
                    for dz in (-VIC_HOLE_DZ / 2.0, VIC_HOLE_DZ / 2.0)]
    else:
        L.VIC_AT = []

    # Joint bolts: two per end, through the plate and down into a block.
    L.JOINT_Z = [BULK_T + BLOCK_D / 2.0, L.PLATE_L - BULK_T - BLOCK_D / 2.0]
    L.JOINT_AT = [(y, z) for z in L.JOINT_Z for y in L.JOINT_Y]

    # Strap slots as (y0, z0, y1, z1) rectangles in the plate.
    L.SLOTS = []
    for z in (L.Z_SLOT_LO, L.Z_SLOT_HI):
        L.SLOTS.append((L.Y_BAT - SLOT_L / 2.0, z - SLOT_W / 2.0, L.Y_BAT + SLOT_L / 2.0, z + SLOT_W / 2.0))
    if L.SOLAR:
        for y in (L.Y_SLOT_A, L.Y_SLOT_B):
            L.SLOTS.append((y - SLOT_W / 2.0, L.Z_ACROSS - SLOT_L / 2.0, y + SLOT_W / 2.0, L.Z_ACROSS + SLOT_L / 2.0))

    # Sensor holes on the nose disc, as (x, y).
    bx, by = L.SENSOR_X, L.BME_Y
    L.BME_HOLES = [(bx + dx, by + dy) for dx in (-BME_PITCH / 2.0, BME_PITCH / 2.0)
                   for dy in (-BME_PITCH / 2.0, BME_PITCH / 2.0)]
    if BMV_HOLES_ALONG == 'y':
        L.BMV_HOLES = [(L.SENSOR_X, L.BMV_Y + d) for d in (-BMV_PITCH / 2.0, BMV_PITCH / 2.0)]
    else:
        L.BMV_HOLES = [(L.SENSOR_X + d, L.BMV_Y) for d in (-BMV_PITCH / 2.0, BMV_PITCH / 2.0)]
    # The furthest any sensor reaches from the centreline: the sled can turn
    # in the pipe, so the cage ledge must clear this whole circle.
    L.SENSOR_SWEEP = max(math.hypot(cx + dx, cy + dy)
                         for cx, cy, s in ((L.SENSOR_X, L.BME_Y, BME_SIZE), (L.SENSOR_X, L.BMV_Y, BMV_SIZE))
                         for dx in (-s / 2.0, s / 2.0) for dy in (-s / 2.0, s / 2.0))

    # Antenna fin on the nose disc.
    L.FIN = (L.FIN_X_OUT - FIN_T, -FIN_W / 2.0, L.FIN_X_OUT, FIN_W / 2.0)    # x0, y0, x1, y1
    L.FIN_Z = (BULK_T, BULK_T + FIN_L)

    # Cage radii.
    L.R_PIPE_IN, L.R_PIPE_OUT = L.PIPE_ID / 2.0, L.PIPE_OD / 2.0
    L.SOCK_IN = L.R_PIPE_OUT + SOCK_CLEAR
    L.SOCK_OUT = L.SOCK_IN + SOCK_WALL
    L.CAGE_IN = L.R_PIPE_IN
    L.CAGE_OUT = L.CAGE_IN + CAGE_WALL
    L.LIP_IN = L.SENSOR_SWEEP + 1.0
    L.FLOOR_IN = L.CAGE_IN - FLOOR_LIP
    L.WIN_Z = (-SENSOR_ZONE + 6.0, -LIP_T - (L.CAGE_IN - L.LIP_IN) - 2.0)
    L.WIN_W = 2.0 * math.pi * L.CAGE_IN * WIN_FRACTION / L.WINDOWS
    return L


# ---------------------------------------------------------------------------
# Fusion helpers
# ---------------------------------------------------------------------------
def mm(v):
    """Fusion's API works in centimetres."""
    return v / 10.0


def p3(x, y, z):
    return adsk.core.Point3D.create(mm(x), mm(y), mm(z))


def all_profiles(sketch):
    col = adsk.core.ObjectCollection.create()
    for i in range(sketch.profiles.count):
        col.add(sketch.profiles.item(i))
    return col


def extrude(comp, profiles, dist, operation, participants=None, symmetric=False):
    feats = comp.features.extrudeFeatures
    inp = feats.createInput(profiles, operation)
    d = adsk.core.ValueInput.createByReal(mm(dist))
    if symmetric:
        inp.setSymmetricExtent(d, True)          # dist is the full length
    else:
        inp.setDistanceExtent(False, d)
    if participants:
        inp.participantBodies = participants
    return feats.add(inp)


def extrude_outward_x(comp, profiles, dist, x_face):
    """New bodies extruded `dist` from a sketch on the plane x = x_face,
    guaranteed to grow toward +X. Fusion's sign for a sketch normal is not
    reliable, so this tries one way, checks where the body landed, and redoes
    it the other way if it went into the plate."""
    feats = comp.features.extrudeFeatures
    for sign in (1.0, -1.0):
        inp = feats.createInput(profiles, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(sign * mm(dist)))
        feat = feats.add(inp)
        if feat.bodies.count and feat.bodies.item(0).boundingBox.maxPoint.x > mm(x_face) + mm(dist) * 0.5:
            return feat
        feat.deleteMe()
    raise RuntimeError('boss extrude went the wrong way both times')


def join_into(comp, target, feature):
    tools = adsk.core.ObjectCollection.create()
    for i in range(feature.bodies.count):
        tools.add(feature.bodies.item(i))
    cinp = comp.features.combineFeatures.createInput(target, tools)
    cinp.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
    comp.features.combineFeatures.add(cinp)


def yz_offset_plane(comp, x):
    """Construction plane parallel to YZ at x. Fusion's offset sign for the
    YZ plane is not reliable, so the plane is checked and remade if needed."""
    planes = comp.constructionPlanes
    for sign in (1.0, -1.0):
        inp = planes.createInput()
        inp.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(sign * mm(x)))
        plane = planes.add(inp)
        if abs(plane.geometry.origin.x - mm(x)) < 1e-4:
            return plane
        plane.deleteMe()
    raise RuntimeError('could not place a YZ offset plane at x = %.1f mm' % x)


def xy_offset_plane(comp, z):
    """Construction plane parallel to XY at height z (offset is along +Z)."""
    planes = comp.constructionPlanes
    inp = planes.createInput()
    inp.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z)))
    return planes.add(inp)


def body(comp, name):
    """A body looked up fresh by name: combines can invalidate old references."""
    b = comp.bRepBodies.itemByName(name)
    if b is None:
        raise RuntimeError('%s body not found' % name)
    return b


def rect_xy(sketch, x1, y1, x2, y2):
    sketch.sketchCurves.sketchLines.addTwoPointRectangle(p3(x1, y1, 0), p3(x2, y2, 0))


def circle_xy(sketch, x, y, d):
    sketch.sketchCurves.sketchCircles.addByCenterRadius(p3(x, y, 0), mm(d / 2.0))


def circle_model(sketch, x, y, z, d):
    """Circle on any sketch, given its centre in model coordinates."""
    c = sketch.modelToSketchSpace(p3(x, y, z))
    sketch.sketchCurves.sketchCircles.addByCenterRadius(c, mm(d / 2.0))


def rect_model(sketch, a, b):
    """Rectangle on any sketch from two model-space corner points (x, y, z)."""
    pa = sketch.modelToSketchSpace(p3(*a))
    pb = sketch.modelToSketchSpace(p3(*b))
    sketch.sketchCurves.sketchLines.addTwoPointRectangle(pa, pb)


def poly_model(sketch, pts):
    """Closed polygon from model-space points (x, y, z), drawn as a chain of
    connected lines so Fusion sees one closed profile."""
    sp = [sketch.modelToSketchSpace(p3(*p)) for p in pts]
    lines = sketch.sketchCurves.sketchLines
    first = lines.addByTwoPoints(sp[0], sp[1])
    prev = first
    for i in range(2, len(sp)):
        prev = lines.addByTwoPoints(prev.endSketchPoint, sp[i])
    lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)


def hex_model(sketch, centre, axis, af):
    """Regular hexagon, across-flats `af`, around a bolt axis of 'x' or 'z'.
    On an 'x' axis one corner points along +Z, so a pocket in a joint block
    prints with a pointed roof and needs no support."""
    cx, cy, cz = centre
    r = af / math.sqrt(3.0)
    pts = []
    for k in range(6):
        a = math.radians(90.0 + 60.0 * k)
        u, w = r * math.cos(a), r * math.sin(a)
        pts.append((cx, cy + u, cz + w) if axis == 'x' else (cx + u, cy + w, cz))
    poly_model(sketch, pts)


def ring_profile(sketch, r_in, r_out):
    """The ring between two concentric circles on an XY-type sketch."""
    circle_xy(sketch, 0, 0, 2 * r_out)
    circle_xy(sketch, 0, 0, 2 * r_in)
    want = math.pi * (mm(r_out) ** 2 - mm(r_in) ** 2)
    return min((sketch.profiles.item(i) for i in range(sketch.profiles.count)),
               key=lambda pr: abs(pr.areaProperties().area - want))


def pocket_x(comp, L, face_x, at, af, depth, who, name):
    """Hex nut pockets cut upward (+X) from a downward-facing face at face_x."""
    centre = face_x + (depth - 1.0) / 2.0        # from 1 mm outside the face to `depth` in
    sk = comp.sketches.add(yz_offset_plane(comp, centre))
    sk.name = name
    for y, z in at:
        hex_model(sk, (centre, y, z), 'x', af)
    extrude(comp, all_profiles(sk), depth + 1.0, adsk.fusion.FeatureOperations.CutFeatureOperation,
            participants=who, symmetric=True)


def holes_x(comp, L, at, d, who, name):
    """Bolt holes along X, straight through everything listed in `who`."""
    sk = comp.sketches.add(comp.yZConstructionPlane)
    sk.name = name
    for y, z in at:
        circle_model(sk, 0, y, z, d)
    extrude(comp, all_profiles(sk), 2.0 * (L.PLATE_DROP + PLATE_T + L.BLOCK_H + 20.0),
            adsk.fusion.FeatureOperations.CutFeatureOperation, participants=who, symmetric=True)


def radial_slots(comp, z0, height, r0, r1, n, width, phase, who, name):
    """`n` straight cuts through a round wall between radii r0 and r1, each
    `width` wide, from z0 up `height`, evenly spaced starting at `phase`."""
    sk = comp.sketches.add(xy_offset_plane(comp, z0))
    sk.name = name
    for k in range(n):
        a = math.radians(phase + 360.0 * k / n)
        c, s = math.cos(a), math.sin(a)
        pts = []
        for r, t in ((r0, -width / 2.0), (r1, -width / 2.0), (r1, width / 2.0), (r0, width / 2.0)):
            pts.append((r * c - t * s, r * s + t * c, z0))
        poly_model(sk, pts)
    extrude(comp, all_profiles(sk), height, adsk.fusion.FeatureOperations.CutFeatureOperation,
            participants=who)


def new_component(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = name
    return occ.component


# ---------------------------------------------------------------------------
# Sled
# ---------------------------------------------------------------------------
def build_sled(root, L):
    comp = new_component(root, 'Sled %s' % L.name)
    new_body = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    cut = adsk.fusion.FeatureOperations.CutFeatureOperation

    # ---- plate: a flat slab between the two discs ----
    sk = comp.sketches.add(xy_offset_plane(comp, L.Z_PLATE0))
    sk.name = 'plate'
    rect_xy(sk, L.X_LO, -L.PLATE_W / 2.0, L.X_HI, L.PLATE_W / 2.0)
    plate = extrude(comp, sk.profiles.item(0), L.PRINT_LEN, new_body).bodies.item(0)
    plate.name = 'plate'

    # ---- standoffs on the top face: PCB (three), Victron (four) ----
    bosses = [('pcb', L.PCB_AT, PCB_BOSS_OD, PCB_BOSS_H)]
    if L.SOLAR:
        bosses.append(('victron', L.VIC_AT, VIC_BOSS_OD, VIC_BOSS_H))
    for name, at, od, h in bosses:
        sk = comp.sketches.add(yz_offset_plane(comp, L.X_HI))
        sk.name = name + ' standoffs'
        for y, z in at:
            circle_model(sk, L.X_HI, y, z, od)
        join_into(comp, body(comp, 'plate'), extrude_outward_x(comp, all_profiles(sk), h, L.X_HI))

    # ---- bolt holes through the standoffs, nut pockets in the underside ----
    # The underside prints on the bed, so each pocket also gets a slightly
    # wider mouth to absorb the squashed first layer.
    holes_x(comp, L, L.PCB_AT, M25_HOLE, [body(comp, 'plate')], 'pcb bolt holes')
    pocket_x(comp, L, L.X_LO, L.PCB_AT, M25_NUT_AF, M25_NUT_DEPTH, [body(comp, 'plate')], 'pcb nut pockets')
    pocket_x(comp, L, L.X_LO, L.PCB_AT, M25_NUT_AF + 2 * POCKET_MOUTH, POCKET_MOUTH,
             [body(comp, 'plate')], 'pcb pocket mouths')
    if L.SOLAR:
        holes_x(comp, L, L.VIC_AT, M3_HOLE, [body(comp, 'plate')], 'victron bolt holes')
        pocket_x(comp, L, L.X_LO, L.VIC_AT, M3_NUT_AF, M3_NUT_DEPTH, [body(comp, 'plate')], 'victron nut pockets')
        pocket_x(comp, L, L.X_LO, L.VIC_AT, M3_NUT_AF + 2 * POCKET_MOUTH, POCKET_MOUTH,
                 [body(comp, 'plate')], 'victron pocket mouths')

    # ---- strap slots ----
    sk = comp.sketches.add(comp.yZConstructionPlane)
    sk.name = 'strap slots'
    for y0, z0, y1, z1 in L.SLOTS:
        rect_model(sk, (0, y0, z0), (0, y1, z1))
    extrude(comp, all_profiles(sk), 2.0 * (L.PLATE_DROP + PLATE_T + 5.0), cut,
            participants=[body(comp, 'plate')], symmetric=True)

    # ---- discs, each with joint blocks under the plate ----
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = 'nose disc'
    circle_xy(sk, 0, 0, 2 * L.BULK_R)
    nose = extrude(comp, sk.profiles.item(0), BULK_T, new_body).bodies.item(0)
    nose.name = 'nose disc'
    add_blocks(comp, L, 'nose disc', BULK_T, +1)

    sk = comp.sketches.add(xy_offset_plane(comp, L.PLATE_L - BULK_T))
    sk.name = 'top disc'
    circle_xy(sk, 0, 0, 2 * L.BULK_R)
    top = extrude(comp, sk.profiles.item(0), BULK_T, new_body).bodies.item(0)
    top.name = 'top disc'
    add_blocks(comp, L, 'top disc', L.PLATE_L - BULK_T, -1)

    # Relief step on each disc's bed-side rim: no elephant's foot to bind in the pipe.
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = 'nose rim relief'
    extrude(comp, ring_profile(sk, L.BULK_R - RIM_RELIEF, L.BULK_R + 1.0), RIM_RELIEF, cut,
            participants=[body(comp, 'nose disc')])
    sk = comp.sketches.add(xy_offset_plane(comp, L.PLATE_L - RIM_RELIEF))
    sk.name = 'top rim relief'
    extrude(comp, ring_profile(sk, L.BULK_R - RIM_RELIEF, L.BULK_R + 1.0), RIM_RELIEF + 1.0, cut,
            participants=[body(comp, 'top disc')])

    # ---- antenna fin standing on the nose disc ----
    sk = comp.sketches.add(xy_offset_plane(comp, L.FIN_Z[0]))
    sk.name = 'antenna fin'
    fx0, fy0, fx1, fy1 = L.FIN
    rect_xy(sk, fx0, fy0, fx1, fy1)
    join_into(comp, body(comp, 'nose disc'),
              extrude(comp, sk.profiles.item(0), L.FIN_Z[1] - L.FIN_Z[0], new_body))

    # ---- joint bolts: through the plate and block, nut pocket in the block's underside ----
    discs = [body(comp, 'nose disc'), body(comp, 'top disc')]
    holes_x(comp, L, L.JOINT_AT, M3_HOLE, [body(comp, 'plate')] + discs, 'joint bolt holes')
    pocket_x(comp, L, L.X_BLOCK_BOT, L.JOINT_AT, M3_NUT_AF, M3_NUT_DEPTH,
             [body(comp, 'nose disc'), body(comp, 'top disc')], 'joint nut pockets')

    # ---- nose disc: sensor bolt holes and the Qwiic cable slot ----
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = 'sensor holes'
    for x, y in L.BME_HOLES + L.BMV_HOLES:
        circle_xy(sk, x, y, M3_HOLE)
    x0, y0, x1, y1 = L.CABLE_SLOT
    rect_xy(sk, x0, y0, x1, y1)
    extrude(comp, all_profiles(sk), BULK_T + 1.0, cut, participants=[body(comp, 'nose disc')])

    # Nut pockets on the inner face, so the sensor nuts sit captive.
    depth = M3_NUT_DEPTH
    centre = BULK_T + (1.0 - depth) / 2.0        # from `depth` in to 1 mm outside the face
    sk = comp.sketches.add(xy_offset_plane(comp, centre))
    sk.name = 'sensor nut pockets'
    for x, y in L.BME_HOLES + L.BMV_HOLES:
        hex_model(sk, (x, y, centre), 'z', M3_NUT_AF)
    extrude(comp, all_profiles(sk), depth + 1.0, cut, participants=[body(comp, 'nose disc')], symmetric=True)

    # ---- top disc: finger hole, GPS cable hole, and the solar lead pass-through ----
    sk = comp.sketches.add(xy_offset_plane(comp, L.PLATE_L - BULK_T))
    sk.name = 'top holes'
    fx, fy = L.FINGER
    circle_xy(sk, fx, fy, FINGER_D)
    gx, gy = L.GPS_HOLE
    circle_xy(sk, gx, gy, GPS_HOLE_D)
    if L.SOLAR:
        circle_xy(sk, 15.0, L.Y_BAT, CABLE_D)
    extrude(comp, all_profiles(sk), BULK_T + 1.0, cut, participants=[body(comp, 'top disc')])

    return comp


def add_blocks(comp, L, disc_name, z_face, direction):
    """Joint blocks standing on a disc's inner face, under the plate. Their top
    sits FIT below the plate's underside, so the plate rests on them. Joined
    to the disc, they print standing up from it with no overhang."""
    start = z_face if direction > 0 else z_face - BLOCK_D
    sk = comp.sketches.add(xy_offset_plane(comp, start))
    sk.name = 'joint blocks'
    for y0, y1 in L.BLOCKS:
        rect_xy(sk, L.X_BLOCK_BOT, y0, L.X_BLOCK_TOP, y1)
    feat = extrude(comp, all_profiles(sk), BLOCK_D, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    join_into(comp, body(comp, disc_name), feat)


# ---------------------------------------------------------------------------
# Bottom cage
# ---------------------------------------------------------------------------
def build_cage(root, L):
    """A revolved ring: socket over the pipe's bottom end, a ledge the pipe end
    and the nose disc rest on, a windowed wall around the sensor zone, and a
    floor ring the mesh disc lies on. Prints floor down; the overhangs under
    the ledge and outside the socket are 45-degree chamfers."""
    comp = new_component(root, 'Cage %s' % L.name)
    sz = SENSOR_ZONE
    flare = L.SOCK_OUT - L.CAGE_OUT
    under = L.CAGE_IN - L.LIP_IN
    section = [
        (L.FLOOR_IN, -sz - FLOOR_T), (L.CAGE_OUT, -sz - FLOOR_T),
        (L.CAGE_OUT, -LIP_T - flare), (L.SOCK_OUT, -LIP_T),
        (L.SOCK_OUT, SOCK_H), (L.SOCK_IN, SOCK_H), (L.SOCK_IN, 0.0),
        (L.LIP_IN, 0.0), (L.LIP_IN, -LIP_T), (L.CAGE_IN, -LIP_T - under),
        (L.CAGE_IN, -sz), (L.FLOOR_IN, -sz),
    ]
    sk = comp.sketches.add(comp.yZConstructionPlane)
    sk.name = 'cage section'
    poly_model(sk, [(0.0, r, z) for r, z in section])
    revs = comp.features.revolveFeatures
    rin = revs.createInput(sk.profiles.item(0), comp.zConstructionAxis,
                           adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    rin.setAngleExtent(False, adsk.core.ValueInput.createByString('360 deg'))
    cage = revs.add(rin).bodies.item(0)
    cage.name = 'cage'

    # Windows through the sensor-zone wall, and slits so the clamp can grip.
    radial_slots(comp, L.WIN_Z[0], L.WIN_Z[1] - L.WIN_Z[0], L.CAGE_IN - 1.0, L.CAGE_OUT + 1.0,
                 L.WINDOWS, L.WIN_W, 0.0, [body(comp, 'cage')], 'cage windows')
    radial_slots(comp, SOCK_H - SLIT_D, SLIT_D + 1.0, L.SOCK_IN - 1.0, L.SOCK_OUT + 1.0,
                 SLIT_N, SLIT_W, 45.0, [body(comp, 'cage')], 'clamp slits')
    return comp


# ---------------------------------------------------------------------------
# Reference pipe (for fit checks only; not for printing)
# ---------------------------------------------------------------------------
def build_tube(root, L):
    comp = new_component(root, 'Pipe %s (reference)' % L.name)
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = 'pipe section'
    b = extrude(comp, ring_profile(sk, L.R_PIPE_IN, L.R_PIPE_OUT), L.TUBE_LEN,
                adsk.fusion.FeatureOperations.NewBodyFeatureOperation).bodies.item(0)
    b.name = 'pipe'
    b.opacity = 0.3
    return comp


# ---------------------------------------------------------------------------
# STL export: one binary STL per printable body, next to this script.
# Lay each flat in the slicer as described at the top of this file.
# ---------------------------------------------------------------------------
EXPORT_STL = True
EXPORT_DIR = ''          # '' = the folder this script lives in


def export_stls(design, comps, L):
    out_dir = EXPORT_DIR or os.path.dirname(os.path.abspath(__file__))
    os.makedirs(out_dir, exist_ok=True)
    exporter = design.exportManager
    written = []
    for comp in comps:
        for body_name in ('plate', 'nose disc', 'top disc', 'cage'):
            b = comp.bRepBodies.itemByName(body_name)
            if b is None:
                continue
            path = os.path.join(out_dir, '%s_%s.stl' % (L.name, body_name.replace(' ', '_')))
            opts = exporter.createSTLExportOptions(b, path)
            opts.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            opts.isBinaryFormat = True
            exporter.execute(opts)
            written.append(path)
    return written


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox('Open a design first (File -> New Design), then run the script.')
            return
        L = layout()
        root = design.rootComponent
        sled = build_sled(root, L)
        cage = build_cage(root, L)
        if TUBE_SHOW:
            build_tube(root, L)
        exported = export_stls(design, [sled, cage], L) if EXPORT_STL else []
        app.activeViewport.fit()

        if L.PRINT_LEN > PRINT_BED:
            bed = '  (LONGER THAN YOUR %.0f mm BED)' % PRINT_BED
        elif L.PRINT_LEN + BRIM > PRINT_BED:
            bed = '  (fits, but leave off the brim)'
        else:
            bed = ''
        ui.messageBox(
            'Built: %s\n\n' % L.title
            + 'Plate %.0f x %.0f x %.0f mm%s\n' % (L.PLATE_W, L.PRINT_LEN, PLATE_T, bed)
            + 'Discs %.1f mm across, %.0f mm thick\n' % (2 * L.BULK_R, BULK_T)
            + 'Cage %.0f mm across, %.0f mm tall\n' % (2 * L.SOCK_OUT, SENSOR_ZONE + FLOOR_T + SOCK_H)
            + 'Pipe: %.0f mm inside, cut it to %.0f mm\n\n' % (L.PIPE_ID, L.TUBE_LEN)
            + ('STL files written:\n  ' + '\n  '.join(exported) + '\n\n' if exported else '')
            + 'Every joint is a bolt into a captive nut. Fastener list: README.md.'
        )
    except Exception:
        if ui:
            ui.messageBox('Script failed:\n{}'.format(traceback.format_exc()))
