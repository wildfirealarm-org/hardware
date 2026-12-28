# Pipe enclosure: PVC tube with a slide-in sled

The node lives in a length of PVC pipe hung vertically on a post. A printed
sled carries every part and slides in from the top. The top is sealed with a
PVC cleanout adapter and threaded plug. The bottom is open to the air
through stainless mesh, and the sensors sit on the outer face of the sled's
nose disc, so they sample outside air rather than the warm air around the
electronics. A downward-facing opening cannot take rain.

`biobot_sled.py` is an Autodesk Fusion script that builds the sled from the
measured parts. Every dimension is a named constant at the top of the file,
in millimetres.

## Two sizes

Set `VARIANT` at the top of the script.

| | `micro3` | `solar6` |
| --- | --- | --- |
| Use | Battery only, no solar | With the Victron solar charge controller |
| Pipe | 3-inch Sch 40 or DWV, 77.9 mm inside | 6-inch Sch 40 or DWV, 154.1 mm inside |
| Cut the pipe to | 329 mm (13 in) | 343 mm (13.5 in) |
| Layout | PCB at the nose, battery behind it, in a line | PCB and battery side by side, Victron above |
| Battery hold | One strap along the battery; the pipe wall stops it lifting | Two straps at right angles |
| Plate, printed | 64 x 229 x 5 mm | 136 x 243 x 5 mm |
| Discs | 76.3 mm across | 152.5 mm across |
| Top disc | Finger hole | Finger hole and solar lead pass-through |

In the 3-inch pipe the PCB's tallest corner clears the pipe wall by about
1.8 mm, assuming 40 mm of height above the plate including standoffs. The
real board is lower than that at its corners.

## Running the script

1. In Fusion, open a new design.
2. Utilities tab, Add-Ins, Scripts and Add-Ins. Click the "+" beside My
   Scripts, choose "Script or add-in from device", and select this folder.
   Fusion wants a folder whose `.py` has the same name.
3. Select `biobot_sled` and click Run. Two components appear, the sled and a
   translucent reference pipe, and three STL files are written next to the
   script: `<variant>_plate.stl`, `<variant>_nose_disc.stl` and
   `<variant>_top_disc.stl`.

Run it in a fresh design each time; running twice in one design adds a
second set.

## Printing

All three parts print without supports:

| Part | Face on the bed |
| --- | --- |
| Plate | The flat underside, with the standoffs pointing up |
| Nose disc | The outer (sensor) face, with the joint blocks pointing up |
| Top disc | The outer face, with the joint blocks pointing up |

Use PETG or ASA, not PLA, which softens in a sun-baked pipe. Use four walls
and 25 to 30 percent infill for the plate, and 20 percent for the discs.

**Print one disc first and test it.** It should slide into the pipe with
light hand pressure, and an M3 nut should drop into its pockets without
force. If the disc binds, raise `CLEAR`. If a nut won't drop in, raise
`HOLE_COMP` from 0.3 to 0.4. Rerun the script, and print the rest.

## Fasteners

Every joint is a bolt into a hex nut that sits captive in a pocket printed
into the part. Drop the nut in, then turn the bolt; no wrench is needed on
the nut. Nothing is self-tapped, drilled or heat-set. Use standard hex
nuts, not nylon-insert lock nuts, which are too thick for the pockets.

| Fastener | Where | `micro3` | `solar6` |
| --- | --- | --- | --- |
| M3 x 16 mm pan head | Plate to discs, 2 per end | 4 | 4 |
| M3 x 12 mm pan head | BME688 (4) and BMV080 (2) on the nose disc | 6 | 6 |
| M3 x 20 mm pan head | Victron through its lugs | — | 4 |
| M3 hex nut, standard | One per M3 bolt | 10 | 14 |
| M2.5 x 16 mm pan head | PCB through its standoffs | 3 | 3 |
| M2.5 hex nut, standard | One per M2.5 bolt | 3 | 3 |
| M3 nylon spacer, 3.2 x 7 x 5 mm | Under the BME688 board | 4 | 4 |
| Hook-and-loop strap, 25 mm wide | Battery | 1 | 2 |

A drop of removable (blue) threadlocker on each bolt stops it loosening in
the wind. It's optional.

## Assembly

1. **Sensors on the nose disc.** Put an M3 nut in each of the six pockets on
   the disc's inner face; the pockets surround the sensor holes. From the
   outer face, bolt the BMV080 housing with two M3 x 12 bolts, and the
   BME688 with four M3 x 12 bolts with a 5 mm spacer under each corner.
   Feed both Qwiic cables through the rectangular slot.
2. **PCB.** Put an M2.5 nut in each of the three pockets on the plate's
   underside, under the standoffs. Set the board on the standoffs, JST
   connectors toward the nose end, and fit three M2.5 x 16 bolts from
   above.
3. **Victron** (`solar6` only). Put M3 nuts in the four underside pockets
   under its standoffs and bolt it down through its lugs with M3 x 20
   bolts.
4. **Battery.** Thread the strap down through one slot, under the plate and
   up through the other, and wrap it over the battery. In `solar6`, fit the
   second strap the same way across the battery.
5. **Plate to discs.** Put an M3 nut into the pocket on the underside of
   each joint block (two per disc). Rest each end of the plate on its
   disc's blocks, with the plate's end against the disc face, and drive two
   M3 x 16 bolts down through the plate into each block.
6. **Wiring.** Plug in the sensor cables and the battery lead.
7. **Into the pipe.** Slide the sled in, nose first. Pull it out again by
   the finger hole in the top disc.

## Changes in v9

- **Assembly fix.** In v8 the plate's stiffening rails ran over the joint
  blocks at both ends, at the same height, so the plate couldn't sit down
  on the blocks. The rails are gone. The plate is 5 mm thick and stiff
  enough without them.
- **Prints flat.** v8's plate had rails on one face and standoffs on the
  other, so no face could lie on the bed without supports. The underside is
  now flat.
- **Captive nuts everywhere.** v8 relied on self-tapping into plastic, and
  on drilling out the joint blocks. Every joint is now a bolt and a captive
  nut. The discs are 5 mm thick to hold the pockets.
- **Holes oversized for printing.** Bolt holes and nut pockets allow for
  printed holes shrinking (`HOLE_COMP`).
- **3-inch micro variant.**

## Not yet designed

- Mesh retainer for the bottom of the tube. For now, a stainless hose clamp
  holds the mesh over the pipe's bottom rim.
- Drip edge on the nose disc.
