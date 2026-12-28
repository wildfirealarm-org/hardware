# Pipe enclosure: PVC tube with a slide-in sled

The node lives in a length of PVC pipe hung vertically on a post. A printed
sled carries every part and slides in from the top, which is sealed with a
PVC cleanout adapter and threaded plug. The pipe's bottom end stands in a
printed cage. A ledge inside the cage carries the sled at the right height,
and its windows let outside air through the sensor zone, where the sensors
hang from the sled's nose disc. A stainless mesh disc on the cage floor
keeps insects out.

`biobot_sled.py` is an Autodesk Fusion script that builds the sled and the
cage from the measured parts. Every dimension is a named constant at the top
of the file, in millimetres.

## Two sizes

Set `VARIANT` at the top of the script.

| | `micro3` | `solar6` |
| --- | --- | --- |
| Use | Battery only, no solar | With the Victron solar charge controller |
| Pipe | 3-inch Sch 40 or DWV | 6-inch Sch 40 or DWV |
| Cut the pipe to | 279 mm (11 in) | 283 mm (11 1/8 in) |
| Layout | PCB at the nose, battery behind it, in a line | PCB and battery side by side, Victron above |
| Battery hold | One strap along the battery | Two straps at right angles |
| Plate, printed | 64 x 239 x 5 mm | 136 x 243 x 5 mm, no room for a brim on a 250 mm bed |
| Discs | 75.5 mm across | 151.1 mm across |
| Cage | 96 mm across, 83 mm tall | 175 mm across, 83 mm tall |

The disc sizes leave clearance for pipe made to the thickest wall the standard
allows, which is narrower inside than nominal.

## Running the script

1. In Fusion, open a new design.
2. Utilities tab, Add-Ins, Scripts and Add-Ins. Click the "+" beside My
   Scripts, choose "Script or add-in from device", and select this folder.
   Fusion wants a folder whose `.py` has the same name.
3. Select `biobot_sled` and click Run. The sled, the cage and a translucent
   reference pipe appear, and four STL files are written next to the script:
   `<variant>_plate.stl`, `_nose_disc.stl`, `_top_disc.stl` and `_cage.stl`.

Run it in a fresh design each time; running twice in one design adds a
second set.

## Printing

All four parts print without supports. The STLs come out in their installed
position, so lay each one flat in the slicer:

| Part | Face on the bed |
| --- | --- |
| Plate | The flat underside, with the standoffs pointing up |
| Nose disc | The outer (sensor) face, with the joint blocks and antenna fin pointing up |
| Top disc | The outer face, with the joint blocks pointing up |
| Cage | The floor, with the socket pointing up |

Use PETG or ASA, not PLA, which softens in a sun-baked pipe. Use four walls,
and 25 to 30 percent infill for the plate and cage, 20 percent for the discs.
Print the nose disc's antenna fin at a moderate speed: it is a thin wall
about 110 mm tall.

**Test-fit before printing the rest.**

1. Print one disc first.
2. Push it through the whole length of your pipe and through the cleanout
   adapter, before you glue the adapter on. It should move with light hand
   pressure.
3. Check that an M3 nut drops into its pockets without force.
4. If the disc binds, raise `CLEAR` for your variant. If a nut won't drop
   in, raise `HOLE_COMP` from 0.3 to 0.4. Rerun the script and print the rest.

## Fasteners and parts

Every joint is a bolt into a hex nut that sits captive in a pocket printed
into the part. Drop the nut in, then turn the bolt; no wrench is needed on
the nut. Nothing is self-tapped, drilled or heat-set.

| Item | Where | `micro3` | `solar6` |
| --- | --- | --- | --- |
| M3 x 16 mm pan head | Plate to discs, 2 per end | 4 | 4 |
| M3 x 12 mm pan head | BME688 (4) and BMV080 (2) on the nose disc | 6 | 6 |
| M3 x 20 mm pan head | Victron through its lugs | — | 4 |
| M3 hex nut, standard | One per M3 bolt | 10 | 14 |
| M3 flat washer | Under the joint and Victron bolt heads | 4 | 8 |
| M2.5 x 16 mm pan head | PCB through its standoffs | 3 | 3 |
| M2.5 hex nut, standard | One per M2.5 bolt | 3 | 3 |
| M3 nylon spacer, 3.2 x 7 x 5 mm | Under the BME688 board | 4 | 4 |
| Hook-and-loop strap, 25 mm wide | Battery | 1 | 2 |
| Stainless hose clamp | Cage socket onto the pipe | for about 96 mm (3.8 in) | for about 175 mm (6.9 in) |
| Fine stainless mesh | Disc on the cage floor | 78 mm across | 154 mm across |
| PH1 screwdriver, shaft 100 mm or longer | Reaches the joint bolts past the discs | 1 | 1 |

Use plain metric hex nuts: M3-0.5 nuts are 5.5 mm across the flats and 2.4 mm
thick, and M2.5-0.45 nuts are 5.0 mm and 2.0 mm. Don't use imperial nuts,
which are too wide, or nylon-insert lock nuts, which are too thick for the
pockets.

Tighten the bolts until snug, not hard: PETG creeps under a heavily loaded
bolt head. Don't use threadlocker. Common threadlockers can crack PETG.

## Antennas

Both antennas stay inside the pipe. PVC and PETG barely affect radio
signals, and the weather never reaches the antennas.

- **LTE:** stick the flexible antenna, about 100 x 20 mm, to the outer face of the
  fin standing on the nose disc. The fin holds it away from the battery and
  near the pipe wall. Plug it into the Notecard's MAIN socket.
- **GPS (optional):** stick a 25 mm ceramic patch antenna to the top disc's
  outer face, beside the finger hole, and run its cable through the 6 mm hole
  next to it. Plug it into the Notecard's GPS socket. The cable has to reach
  from the top disc to the PCB, about 250 mm, so you will likely need a u.FL
  extension.

## Assembly

The nut pockets face down while you drive most of the bolts, so a loose nut
can drop out before the bolt reaches it. Hold it with a fingertip, or put a
strip of tape over the nuts once they're in. The bolt pushes through the
tape.

1. **Sensors on the nose disc.** Drop an M3 nut into each of the six pockets
   on the disc's inner face and tape over them. Then turn the disc over. From the
   outer face, bolt the BMV080 housing with two M3 x 12 bolts, window facing
   away from the disc. Bolt the BME688 with four M3 x 12 bolts, sensor facing
   away from the disc and a 5 mm spacer under each corner. Push the Qwiic
   end of each sensor cable through the slot from the outside.
2. **PCB.** Rest the plate's ends on two strips of wood at least 8 mm thick,
   so the bolt tips have room underneath. Drop an M2.5 nut into each of the
   three pockets on the plate's underside, under the standoffs. Set the board
   on the standoffs with its JST connectors toward the nose end, and fit
   three M2.5 x 16 bolts from above.
3. **Battery.** Thread the strap down through one slot, under the plate and up
   through the other slot, and wrap it over the battery. Put the battery's
   jack end toward the PCB, keep the strap off the jack, and use a
   right-angle DC plug. In `solar6`, fit the second strap the same way
   across the battery.
4. **Plate to discs.** Drop an M3 nut into the pocket under each joint block,
   two per disc, and tape over them. Rest each end of the plate on its
   disc's blocks, with the plate's end against the disc face. Drive two M3 x
   16 bolts with washers down through the plate into each disc's blocks.
   In `solar6`, do the top disc **before** fitting the Victron: its joint
   bolts sit under the Victron's end.
5. **Victron** (`solar6` only). Drop M3 nuts into the four underside pockets
   under its standoffs and bolt it down through its lugs with M3 x 20 bolts
   and washers.
6. **Antennas and wiring.** Stick the LTE antenna to the fin and plug in
   both antennas. Plug in the sensor cables and the battery lead. Leave a
   drip loop in the sensor cables below the slot.
7. **Cage.** Lay the mesh disc on the cage floor. Slide the cage's socket
   over the pipe's bottom end until the pipe sits on the ledge inside, and
   tighten the hose clamp around the socket.
8. **Into the pipe.** Glue the cleanout adapter to the pipe's top end. Tie a
   cord loop through the top disc's finger hole. Slide the sled in from the
   top, nose first, until the nose disc rests on the cage ledge. Screw in the
   plug. To service it, pull the sled out by the cord.

## Not yet designed

- Solar wiring in `solar6`: where the panel lead leaves the pipe, and a
  wiring step for panel to Victron to battery to PCB.
- Whether the BMV080 reads correctly looking down at the mesh 45 mm below
  it. Test this on the bench before relying on the cage floor mesh: run the
  firmware with the sensor above a piece of the mesh and watch the
  `obstructed` flag.

## Changes in v10

- **Bottom cage.** It holds the sled at its design height and ventilates the
  sensor zone, replacing the hose-clamped mesh. Because the sensor zone now
  sits inside the cage, the pipe is cut shorter: by 50 mm in `micro3` and
  60 mm in `solar6`.
- **More disc clearance:** 1.2 mm for `micro3` and 1.5 mm for `solar6`,
  sized for the narrowest pipe bore the standard allows. A 0.8 mm relief on
  each disc's bed-side rim takes out elephant's foot.
- **Strap slots widened** to 27 mm for a 25 mm (1 in) strap.
- **More room at the battery's ends:** 35 mm in `micro3` and 22 mm in
  `solar6`. In `solar6` the top joint block moved under the Victron's end
  to make room.
- **Antenna fin** on the nose disc, and a **GPS cable hole** in the top disc.
- **Wider pocket mouths** on the plate's underside, which prints on the bed.
- In `micro3` the sensors moved 2 mm toward the centre, so the cage ledge
  can clear them however the sled turns.
- In `solar6` the PCB moved 1 mm in from the plate edge, to thicken the
  thinnest wall.
