# biobot_sled.py  -  Autodesk Fusion script, v9
#
# Builds the printed sled that carries a Wildfire Alarm node inside a PVC
# pipe, plus a reference model of the pipe so the fit can be checked on
# screen. Two variants, chosen with VARIANT below:
#
#   'micro3'  3-inch pipe, battery only: PCB and battery in a line.
#   'solar6'  6-inch pipe with the Victron solar charge controller.
#
# How to run:
#   Utilities tab -> Add-Ins -> Scripts and Add-Ins -> "+" next to My Scripts
#   -> "Script or add-in from device" -> pick this folder (the .py must keep
#   the folder's name). Select biobot_sled and press Run, in a NEW design.
#   It writes three STL files next to itself when it finishes.
#
# Coordinates: Z runs up the tube (0 = outer face of the sensor disc at the
# nose). The tube centreline is X = 0, Y = 0. The plate is a slab PLATE_DROP
# below the centreline, at negative X, and every component stands on its +X
# face.
#
# Assembly is bolts and captive nuts only: every nut drops into a hex pocket
# printed in the part and is held there while the bolt is turned. Nothing is
# self-tapped or drilled. Fastener list: README.md.
#
# Printing, all three without supports:
#   plate      flat underside on the bed, standoffs pointing up
#   nose disc  outer (sensor) face on the bed, joint blocks pointing up
#   top disc   outer face on the bed, joint blocks pointing up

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
SENSOR_ZONE = 60.0       # tube length below the nose disc, open to air through mesh
TUBE_EXTRA = 30.0        # tube above the top disc, inside the cleanout adapter
TUBE_SHOW = True         # draw the reference pipe as a second component
CLEAR = 0.8              # radial clearance, disc edge to pipe wall
PLATE_T = 5.0            # plate thickness (no rails: the plate prints flat)
BULK_T = 5.0             # disc thickness, deep enough for a nut pocket
FIT = 0.2                # gap between the plate's end and a disc face
GAP = 8.0                # spacing between parts along the tube
BLOCK_D = 12.0           # how far each joint block reaches along the tube
PRINT_BED = 250.0        # longest side of your printer's bed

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
BAT_PLUG_GAP = 25.0      # micro3: room for the DC plug at the battery's end
# Victron SmartSolar 75/15, measured: 100 x 113 x 31 mm, mounting holes 105 mm
# apart along its length and 85 mm across. Mounted sideways (solar6 only).
VIC_W, VIC_L, VIC_H = 113.0, 100.0, 31.0
VIC_HOLE_DY, VIC_HOLE_DZ = 105.0, 85.0
VIC_BOSS_OD, VIC_BOSS_H = 9.0, 4.0
# Sensors, bolted to the outer face of the nose disc.
BME_SIZE, BME_PITCH = 25.4, 20.32        # SparkFun 1 x 1 in Qwiic board, 4 holes
BMV_SIZE, BMV_PITCH = 30.0, 26.0         # SparkFun BMV080 housing, 2 holes
BMV_HOLES_ALONG = 'y'                    # 'y' across the disc, 'x' toward its centre
# Battery strap slots.
SLOT_L, SLOT_W = 25.0, 4.0
FINGER_D = 26.0          # pull hole in the top disc
CABLE_D = 10.0           # solar lead pass-through in the top disc (solar6)

VARIANTS = {
    'micro3': dict(
        title='3-inch micro, battery only',
        PIPE_ID=77.9, PIPE_OD=88.9,          # 3 in Sch 40 / DWV
        PLATE_W=64.0, PLATE_DROP=16.0,
        BLOCK_H=8.0, BLOCKS=[(-25.0, -14.0), (14.0, 25.0)], JOINT_Y=[-19.5, 19.5],
        SOLAR=False,
        SENSOR_X=3.0, BMV_Y=-16.0, BME_Y=15.5,
        CABLE_SLOT=(20.0, -8.0, 27.0, 8.0),  # x0, y0, x1, y1 through the nose disc
        FINGER=(12.0, 0.0),
    ),
    'solar6': dict(
        title='6-inch with solar charge controller',
        PIPE_ID=154.1, PIPE_OD=168.3,        # 6 in Sch 40 / DWV
        PLATE_W=136.0, PLATE_DROP=30.0,
        BLOCK_H=10.0, BLOCKS=[(-60.0, -4.0)], JOINT_Y=[-45.0, -19.0],
        SOLAR=True,
        SENSOR_X=2.5, BMV_Y=-14.0, BME_Y=-48.0,
        CABLE_SLOT=(-23.5, -48.5, -16.5, -32.5),
        FINGER=(40.0, 0.0),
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
    L.BULK_R = L.PIPE_ID / 2.0 - CLEAR
    L.X_LO = -(L.PLATE_DROP + PLATE_T / 2.0)          # plate underside
    L.X_HI = -(L.PLATE_DROP - PLATE_T / 2.0)          # plate top face
    L.X_BLOCK_TOP = L.X_LO - FIT
    L.X_BLOCK_BOT = L.X_BLOCK_TOP - L.BLOCK_H

    if L.SOLAR:
        # PCB and battery side by side, the Victron above them.
        L.Y_PCB = -(L.PLATE_W / 2.0 - PCB_W / 2.0 - 1.5)
        L.Y_BAT = L.Y_PCB + PCB_W / 2.0 + 4.0 + SLOT_W + 2.0 + BAT_W / 2.0
        L.Z_PCB = BULK_T + GAP + SLOT_W + 2.0
        L.Z_BAT = L.Z_PCB
        L.Z_BAT_END = L.Z_BAT + BAT_L
        L.Z_SLOT_LO = L.Z_BAT - 2.0 - SLOT_W / 2.0
        L.Z_SLOT_HI = L.Z_BAT_END + 2.0 + SLOT_W / 2.0
        L.Z_VIC = L.Z_SLOT_HI + SLOT_W / 2.0 + 4.0
        L.Z_VIC_END = L.Z_VIC + VIC_L
        L.PLATE_L = L.Z_VIC_END + BLOCK_D + BULK_T    # top block clear of the Victron bolts
        # Two straps at right angles: one across the battery, one along it.
        L.Y_SLOT_A = L.Y_BAT - BAT_W / 2.0 - 2.0 - SLOT_W / 2.0
        L.Y_SLOT_B = L.Y_BAT + BAT_W / 2.0 + 2.0 + SLOT_W / 2.0
        L.Z_ACROSS = L.Z_BAT + BAT_L / 2.0
    else:
        # PCB at the nose, battery behind it, both on the centreline.
        L.Y_PCB = 0.0
        L.Y_BAT = 0.0
        L.Z_PCB = BULK_T + 15.0                       # room for the JST plugs to bend
        L.Z_BAT = L.Z_PCB + PCB_L + BAT_PLUG_GAP
        L.Z_BAT_END = L.Z_BAT + BAT_L
        L.Z_SLOT_LO = L.Z_BAT - 2.0 - SLOT_W / 2.0
        L.Z_SLOT_HI = L.Z_BAT_END + 2.0 + SLOT_W / 2.0
        L.PLATE_L = L.Z_SLOT_HI + SLOT_W / 2.0 + 6.0 + BULK_T
        # One strap along the battery: the pipe wall stops it lifting or
        # sliding sideways, the strap stops it sliding along the tube.

    L.Z_PLATE0 = BULK_T + FIT
    L.Z_PLATE1 = L.PLATE_L - BULK_T - FIT
    L.PRINT_LEN = L.Z_PLATE1 - L.Z_PLATE0
    L.TUBE_LEN = SENSOR_ZONE + L.PLATE_L + TUBE_EXTRA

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


def hex_model(sketch, centre, axis, af):
    """Closed regular hexagon, across-flats `af`, around a bolt axis of 'x' or
    'z'. On an 'x' axis one corner points along +Z, so a pocket in a joint
    block prints with a pointed roof and needs no support."""
    cx, cy, cz = centre
    r = af / math.sqrt(3.0)
    pts = []
    for k in range(6):
        a = math.radians(90.0 + 60.0 * k)
        u, w = r * math.cos(a), r * math.sin(a)
        pts.append((cx, cy + u, cz + w) if axis == 'x' else (cx + u, cy + w, cz))
    sp = [sketch.modelToSketchSpace(p3(*p)) for p in pts]
    lines = sketch.sketchCurves.sketchLines
    first = lines.addByTwoPoints(sp[0], sp[1])
    prev = first
    for i in range(2, 6):
        prev = lines.addByTwoPoints(prev.endSketchPoint, sp[i])
    lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)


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
    holes_x(comp, L, L.PCB_AT, M25_HOLE, [body(comp, 'plate')], 'pcb bolt holes')
    pocket_x(comp, L, L.X_LO, L.PCB_AT, M25_NUT_AF, M25_NUT_DEPTH, [body(comp, 'plate')], 'pcb nut pockets')
    if L.SOLAR:
        holes_x(comp, L, L.VIC_AT, M3_HOLE, [body(comp, 'plate')], 'victron bolt holes')
        pocket_x(comp, L, L.X_LO, L.VIC_AT, M3_NUT_AF, M3_NUT_DEPTH, [body(comp, 'plate')], 'victron nut pockets')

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

    # ---- top disc: finger hole, and the solar lead pass-through ----
    sk = comp.sketches.add(xy_offset_plane(comp, L.PLATE_L - BULK_T))
    sk.name = 'top holes'
    fx, fy = L.FINGER
    circle_xy(sk, fx, fy, FINGER_D)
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
# Reference pipe (for fit checks only; not for printing)
# ---------------------------------------------------------------------------
def build_tube(root, L):
    comp = new_component(root, 'Pipe %s (reference)' % L.name)
    sk = comp.sketches.add(xy_offset_plane(comp, -SENSOR_ZONE))
    sk.name = 'pipe section'
    circle_xy(sk, 0, 0, L.PIPE_OD)
    circle_xy(sk, 0, 0, L.PIPE_ID)
    want = math.pi * (mm(L.PIPE_OD) ** 2 - mm(L.PIPE_ID) ** 2) / 4.0
    ring = min((sk.profiles.item(i) for i in range(sk.profiles.count)),
               key=lambda pr: abs(pr.areaProperties().area - want))
    b = extrude(comp, ring, L.TUBE_LEN, adsk.fusion.FeatureOperations.NewBodyFeatureOperation).bodies.item(0)
    b.name = 'pipe'
    b.opacity = 0.3
    return comp


# ---------------------------------------------------------------------------
# STL export: one binary STL per printable body, next to this script.
# ---------------------------------------------------------------------------
EXPORT_STL = True
EXPORT_DIR = ''          # '' = the folder this script lives in


def export_stls(design, sled_comp, L):
    out_dir = EXPORT_DIR or os.path.dirname(os.path.abspath(__file__))
    os.makedirs(out_dir, exist_ok=True)
    exporter = design.exportManager
    written = []
    for body_name, suffix in (('plate', 'plate'), ('nose disc', 'nose_disc'), ('top disc', 'top_disc')):
        b = sled_comp.bRepBodies.itemByName(body_name)
        if b is None:
            continue
        path = os.path.join(out_dir, '%s_%s.stl' % (L.name, suffix))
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
        if TUBE_SHOW:
            build_tube(root, L)
        exported = export_stls(design, sled, L) if EXPORT_STL else []
        app.activeViewport.fit()

        bed = '' if L.PRINT_LEN <= PRINT_BED else '  (LONGER THAN YOUR %.0f mm BED)' % PRINT_BED
        ui.messageBox(
            'Sled built: %s\n\n' % L.title
            + 'Plate %.0f x %.0f x %.0f mm%s\n' % (L.PLATE_W, L.PRINT_LEN, PLATE_T, bed)
            + 'Discs %.1f mm across, %.0f mm thick\n' % (2 * L.BULK_R, BULK_T)
            + 'Pipe: %.0f mm inside, cut it to %.0f mm\n\n' % (L.PIPE_ID, L.TUBE_LEN)
            + ('STL files written:\n  ' + '\n  '.join(exported) + '\n\n' if exported else '')
            + 'Every joint is a bolt into a captive nut. Fastener list: README.md.'
        )
    except Exception:
        if ui:
            ui.messageBox('Script failed:\n{}'.format(traceback.format_exc()))
