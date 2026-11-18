
# FoamCut Workbench

![Interface example](Examples/Example.png)

A FreeCAD External Workbench for creating G-code for 4 and 5 axis CNC foam cutting machines.

Originally it was based on a set of macros written by Andrei Bezborodov (HardRock) - member of the FreeCAD community. His idea was to build a 5 axis foam cutter and use FreeCAD as a platform to produce output for this machine. Since he had no time to continue development, I decided to step in. Hopefully our effort will be appreciated.

So far there are many limitations, but I'm working on fixes.
If you want to contribute to this project - you are highly welcome!
Enjoy!

## Installation

### Automatic Installation via Addon Manager (Recommended)

- Open Tools > Addon Manager

- Search for FoamCut and click install.

<details><summary>Expand for details regarding Manual installation</summary>

### Manual Installation via Git

Linux:

```bash
cd ~/FreeCAD/Mod/ 
git clone https://github.com/Shkolik/Foamcut.git
```

Windows:

```cmd
cd %APPDATA%\FreeCAD\Mod 
git clone https://github.com/Shkolik/Foamcut.git
```

### Manual Installation via Zip

- Go to https://github.com/Shkolik/Foamcut
- Click on Code > Download ZIP
- Extract content of ZIP archive to your Mod directory

Linux:

```bash
~/FreeCAD/Mod/
```

Windows:

```cmd
%APPDATA%\FreeCAD\Mod 
```

</details>

When you restart FreeCAD, "FoamCut" workbench should now show up in the [workbench dropdown list](https://freecadweb.org/wiki/Std_Workbench).

## Video Tutorial

Quick workflow example:
[FoamCut workflow](https://youtu.be/15t2KHbIPVY)

Old tutorials (using macro), but workflow is the same (in Russian).
[ЧПУ пенорезка на 5 осей. Подготовка задания в FreeCAD.](https://youtu.be/TuBmqCTIS20?si=CNeAytixMs9086Nn)

## Example file

[Example file to play with workbench](Examples/Example.FCStd)

## Tools

### ![machineIcon](./Resources/icons/machine.svg) Init Machine

Creates the Job object and opens the Job settings task panel. The panel groups every machine and process setting into pages (machine geometry, foam block, travel, axis mapping, feed rates, wire, kerf compensation, homing/parking and G-code). Values use the preferred unit system; dependent settings appear when their option is enabled (for example the homing positions once "Enable homing" is checked). All objects in the Job are rebuilt when the panel is closed with OK, and Cancel restores the previous setup (or removes a freshly created Job). Double-click the Job to make it active and edit the settings again; the Job context menu has *Activate* and *Edit setup*. The Job itself cannot be picked in the 3D view: its machine graphics are drawn inline and are never painted in the selection color (selecting the Job shows only a bounding box, and opening the panel clears the selection). To turn off machine graphics, uncheck the corresponding checkbox in Properties -> View.

A document may contain several Jobs, for example one setup per foam block. New objects go into the **active** Job, shown in bold in the tree; the newly created Job is always activated. Activate another one by double-clicking it or with *Activate* in its context menu. When none is active, a document with a single Job uses it automatically, while with several setups the object commands stay disabled until one is activated.

![Config example](Examples/Config.png)

### ![pathIcon](./Resources/icons/path.svg) Create path

Creates a path from 2 given opposite edges. Opposite faces are also supported - the command will try to find opposite edges and create a path for each edge pair.

![Path example](Examples/Path.png)

### ![projectionIcon](./Resources/icons/projection.svg) Create projection

Creates a projection path from a selected single edge, multiple edges or a face. Projection is basically an emulation of a 2 axis machine with a 4 axis one. It can be used for preparing foam blocks, cutting "hershi-bar" wings or decorative signs.
Projection and Path objects cannot be mixed in the same route. The command will create a projection for each edge.

![Projection example](Examples/Projection.png)

### ![moveIcon](./Resources/icons/move.svg) Create move path

Creates a path from the selected vertex in the specified direction.

![Move example](Examples/Move.png)

### ![joinIcon](./Resources/icons/join.svg) Join

Creates a path between 2 selected vertices. Used to join 2 movements or to create a back path when cutting spars or inner pockets.

![Join example](Examples/Join.png)

### ![enterIcon](./Resources/icons/enter.svg) Enter

Creates an enter path from the safe height to the selected vertex. Supports lead-in that is proportional to the cut edges: the shorter edge gets the nominal lead-in length and the longer edge is scaled from it. Lead-in is helpful for entering the foam at the exact speed and temperature where it matters the most. When *Rapid move* is enabled the plunge from safe height down to the lead-in start (or directly to the entry point when lead-in is disabled) is emitted as G0; the lead-in itself always stays a cut (G1).

![Enter example](Examples/Enter.png)

### ![exitIcon](./Resources/icons/exit.svg) Exit

Creates an exit path to the safe height from the selected vertex. Supports lead-out. The idea is the same as lead-in for enter: the shorter edge gets the nominal lead-out length and the longer edge is scaled from it.

![Exit example](Examples/Exit.png)

### ![rotationIcon](./Resources/icons/rotation.svg) Rotation

Rotates the selected body around the 5th axis. It has its own shape that can be used in all operations. The shape is synchronized with its source.

The rotation can also show the foam block rotated with the part, the way the stock sits on the rotating table. It follows the block size and position of the Job and adds up through chained rotations. Turn it on with *Show foam block* in the rotation view properties; if a rotated block does not fit the machine travel, a warning is written to the report view.

![Rotation example](Examples/Rotation.png)

### ![fixtureIcon](./Resources/icons/fixture.svg) Add as fixture

Uses the selected placed body as the single fixture of the active Job. The source is hidden and a semi-transparent, unpickable copy is shown in machine coordinates. A Job can have only one fixture.

Enable *Rotary table fixture* to make it follow the rotary table: every Rotation shows the fixture as a rotated ghost next to the foam block. Turn the ghost on or off with the `ShowFixture` view option. A fixture is never used as a Rotation source.

Route creation checks the wire against the fixture, both on the cut surfaces and during rapid moves between segments. It also checks the working plane boundaries and wire stretch. If the route is already outside the working area, the fixture check is skipped because the route cannot run anyway. Problems do not block the route: they are listed in the route's `Collisions` property, written to the report view, shown with a warning icon, painted as semi-transparent red surfaces in the 3D view, and reported in a dialog when the route is created.

The fixture is not linked to routes or rotations, so after moving/deleting its source, touch and recompute the route to refresh the check.

### ![routeIcon](./Resources/icons/route.svg) Route

Creates a cutting route from selected paths and rotations. Objects should be selected in the right order before executing the command.
Kerf compensation supports 3 modes:

- None - the wire follows the exact path. Not very useful in real life, but fast to recompute. Default mode when a route is created.
- Uniform - both plane paths have the same offset (Kerf compensation) from the original path. The resulting part will never be exact since the wire speed is different on different parts of the route. The only exception is when the left and right paths are identical.
- Dynamic - the offset is scaled in relation to the wire speed over the given part of the route. That, in theory, lets the machine cut an exact part. Especially useful when cutting tapered parts. Compensation degree can be used to dial the proportion calculations - sometimes helpful on highly tapered and thin parts, since foam gets denser as it melts, which makes the proportion non-linear. In most cases 1.0 is what you want.

Kerf direction can be specified for each movement object (Path, Projection, Move, Join, Enter and Exit) independently or for the whole route.

![Route example](Examples/Route.png)

The route itself is drawn on the working planes as a red line. Enable *Show Wire Path* in the Route view properties to also draw the wire position next to the model as a blue line, so you can check whether the wire passes inside or outside the part before cutting a test piece. It is a display option only and does not change the G-code.

If the Job has a fixture, the route checks the wire against it on every cut surface and during rapid travel between segments. Problems with the fixture, working plane boundaries or wire stretch do not abort the route. They are listed in the route's `Collisions` property, written to the report view and drawn as semi-transparent red surfaces (`ShowProblems` view option). A dialog lists them when the route is created. Structural problems, such as a wrong object order or disconnected objects, still abort route creation.

`Collisions`, `ProblemParts` and `ProblemRapids` are read-only in the property editor; the recompute writes them.

![Route visual example](Examples/RouteVisual.png)

### ![routeCloneIcon](./Resources/icons/route-clone.svg) Duplicate route

Creates a parametric clone of the selected route and opens a task panel to place and/or mirror it. The clone follows all changes of the source route (paths, kerf compensation, pauses, feed overrides). The panel sets a Y (block length) and Z (block height) offset relative to the source, mirrors the cut horizontally (YZ) by swapping the wire planes like Mirror GCODE does, and can mirror it vertically (XY) about the middle of the foam block. In XY mode the plunge moves always stay at safe height and lead-in/lead-out are rebuilt from the mirrored entry/exit point, so their approach angle stays correct. Rotation angles are reversed for any mirror. Double-click a clone to edit it again. Only original routes can be duplicated - a clone cannot be cloned.

![Duplicate route example](Examples/RouteClone.png)

### ![gcodeIcon](./Resources/icons/gcode.svg) Generate Gcode

Generates G-code and saves it to the specified file.

### ![gcodeIcon](./Resources/icons/mirrorgcode.svg) Mirror Gcode

Mirror the selected G-code file around the YZ plane. Useful for cutting symmetrical pieces like wing consoles. At the moment there is no validation or changing of metadata in the resulting files - be careful using this command. De-facto obsolete command - if you have the source file with a route, just use "Duplicate route" instead, it has visual confirmation and follows all the settings of the machine profile. The only scenario to use the Mirror command is when the source file isn't available and you only have a G-code file in hand.

## Default parameters

A new Job starts with the values stored in the FreeCAD parameter group

`User parameter:BaseApp/Workbench/FoamcutWB/DefaultMachineConfig`

Parameter names match the Job property names shown in the settings panel (`BlockWidth`, `FeedRateCut`, `OriginRotationX`, ...).

Every machine and process setting is copied from this group when the Job is created with **Init machine**. If a parameter does not exist yet, the workbench writes the built-in default into the group first, so the group always holds the defaults actually used. Editing a value there changes what the next Job starts with; Jobs that already exist keep their own settings.

To change the defaults open **Tools → Edit parameters...**, expand `BaseApp → Workbench → FoamcutWB → DefaultMachineConfig`, edit the Value and press **Save**. Lengths are stored in millimeters, speeds in mm/s and times in seconds, regardless of the units shown in the Job panel.

"Origin rotation X" is part of this group as well. When the parameter is first created it is set to half of the Horizontal travel; set it explicitly if the rotation axis of the machine is not centered along the X travel.

![Default parameters](Examples/Parameters.png)

## Machine configuration

### Machine geometry

Physical layout of the machine.
"Origin X" is used to set the machine to operate in positive, negative or both spaces.
"Origin rotation X" - the rotation axis is always in the middle between the 2 planes; the only lever is how far from the origin it sits.

![Machine geometry](Examples/MachineGeometry.png)

### Foam block

Foam block is mostly visual (for now) and lets you position the workpiece correctly.
Its size and position are also used in the resulting G-code preamble and in a duplicate route.

![Foam block](Examples/FoamBlock.png)

### Travel

- Safe height - height from where enter will plunge down, exit will plunge up and travel between routes happens. Should be free of foam/obstacles - all travels at this height are rapids and the wire is turned off.
- Pause duration - default pause duration. Almost every object lets you put a pause at its end to let the wire catch up before a sharp turn or to melt a groove. Can be overridden per object.

![Travel](Examples/Travel.png)

### Axis mapping

Workbench to real machine axis mapping. The default layout is XYZAB, but any other mapping can be used. X1Y1 - left plane, X2Y2 - right plane.

![Axis mapping](Examples/AxisMapping.png)

### Feed rate

Default feed rates.

- Cut - usually translates to the G01 command
- Move - rapid travel, usually G00
- Rotate - rotation speed. Controllers usually use its value as degree/minute.

![Feed rate](Examples/FeedRate.png)

### Wire

Wire related settings. They make sense when your machine drives the wire from G-code.

- Min power - default wire power used in most cases.
- Max power - used for dynamic wire power. The controller will never output more than this value.
- Dynamic wire power - lets the program adjust wire power depending on wire length, but since the wire has thermal inertia it proved to be a gimmick and will be deprecated soon.
- Wire stretch verification - produces a warning if a particular move will need a wire length that is more than physically possible. Not blocking, at least for now.

![Wire](Examples/Wire.png)

### Kerf compensation

Every wire melts the foam in all directions, so the cut has its width. Sometimes it's critical to have the exact size of a part, so we need to compensate for the kerf.
Kerf compensation value is a 1/2 of the cut width. It's a base value that could be measured in practice using the following steps:

- take a piece of the same foam your part will be cut from and experimentally dial the feed rate so you are satisfied with the cut quality
- measure foam thickness as precisely as you can
- create a job with a single route that will cut this piece into top and bottom pieces
- run the job
- put top and bottom pieces together and measure thickness again
- subtract the resulting thickness from the initial one -> it's your measured kerf for specific foam at specific speed
- divide the result by 2 -> it's your base kerf compensation. It's a good idea to make it slightly larger so you'll have material to remove during sanding.

This base compensation value will be used in the Uniform kerf compensation mode and will be increased/decreased depending on the wire speed over a specific path segment in the Dynamic mode.
Compensation degree is used in Dynamic mode to dial-in the exact compensation proportion. It's a fine-tune setting, keep the default value if not sure.

Kerf direction is per object: *Normal* offsets the path to the usual cut side, *Reversed* flips the offset to the other side (needed when the wire approaches a shape from the opposite direction) and *None* disables compensation for that object. The route's own direction setting reverses all object directions. Path and Projection expose the setting in their task panels and in the property editor.

![Kerf compensation](Examples/KerfComp.png)

### Homing/Parking

When Homing is enabled, each G-code program starts with the homing command and after that the machine position is set to the provided values (G92).

When Parking is enabled, each program will start and end at the parking location. Useful when making multiple identical parts or to keep the wire out of the way when setting up or removing the workpiece.

![Homing and Parking](Examples/Homing.png)

### G-Code

This section lets you set postprocessor settings:

- Feed rate mode - 2 modes supported, G94 and G93. G93 mode is the inverse time mode that gives your controller the exact time a particular move should take. It's the default mode for new Jobs and lets your machine keep a consistent speed across the whole route. G94 is easier, but since a foam CNC is a 4 axis machine it makes the speed calculation wrong every time you change direction. So it's not recommended to use G94 mode unless you know what you are doing.
- Time units - used for the Pause command (G04 Pxx). Different controllers expect different units. GRBL uses seconds, Linux CNC - milliseconds.
- Comment style - inline ";", block "()" or ignore (do not output) comments.
- Discretisation step - the output G-code is a number of straight segments. This setting sets the length of the segments a curved path will be broken into. It's a base value and can be slightly smaller or larger depending on the situation.
- Cut command - cut command (G01) format used in postprocessing.
- Move command - rapid travel. Can be substituted with G01 if your machine doesn't support rapids or you want more control over the rapid feed rate (most controllers ignore the F-word on G00 command and use an internal setting for the rapid speed)
- Pause command - G04 for most controllers but can be replaced with Mxxx for Marlin based machines for example.
- Wire on/off commands - self explanatory. Can be ignored if you don't drive the wire from G-code.
- Homing command - $H in GRBL or any other controller specific homing command
- Init position command - when homing is used it's next after the homing command to store the position
- Start program code - optional preamble - run before any line of G-code produced by the postprocessor. Could be custom comments or a specific homing cycle (do not forget to turn off Homing!) or anything else.
- End program code - ending code that runs after the postprocessor completes its output. Can be a wire cleaning cycle or a custom parking cycle or a comment or whatever.

The generated file starts with a commented preamble describing the program, the machine and the foam block. The machine block includes the machine type, working area and - for a 5-axis machine - the rotation axis position (Origin rotation X). After a successful save a dialog confirms the export and shows the estimated run time.

![G-Code](Examples/Gcode.png)

## Scripting the workbench

Every tool is a thin wrapper around a Python object factory, so the whole workflow can be reproduced from the FreeCAD Python console, a macro or `FreeCADCmd` without opening a single task panel. Each domain module exposes a `create*` function:

| Object | Module | Factory |
| --- | --- | --- |
| Job | `InitMachine` | `createMachine(doc)` |
| Path | `WirePath` | `createPath(job, left_edge, right_edge)` |
| Projection | `WireProjection` | `createProjection(job, source)` |
| Move | `WireMove` | `createMove(job, start)` |
| Join | `WireJoin` | `createJoin(job, start, end)` |
| Enter | `WireEnter` | `createEnter(job, entry)` |
| Exit | `WireExit` | `createExit(job, exit)` |
| Rotation | `Rotate` | `createRotation(job, source)` |
| Fixture | `Fixture` | `createFixture(job, source)` |
| Route | `WireRoute` | `createRoute(job, objects)` |
| Duplicate route | `WireRouteClone` | `createRouteClone(job, source_route)` |

All factories follow the same convention:

- the first argument is the `Job` that will own the new object; `createMachine` is the exception and takes the document;
- optional `label` sets the object label, the internal name stays `Path`, `Route`, ...
- optional `recompute` (default `True`) recomputes the document, pass `False` while building a chain and recompute once at the end;
- the created object is returned, so it can be configured further.

Scripts are not limited by the active Job: every factory takes its target explicitly, so several setups can be built in one document by keeping the returned Job objects.

Geometry references are ordinary FreeCAD `LinkSub` values - a `(object, "Edge3")` pair. Subelement names are the usual FreeCAD ones: `Edge1`, `Vertex2`, `Face3`.

Two rules are easy to trip over:

- **Enter and Exit attach to movement objects, not to the model.** Their point link has to reference a vertex of a Path, Projection, Move or Join object, so the movement object must exist first.
- **A route consumes its objects.** `createRoute` removes the objects from the Job group; they stay in the document and are reachable through `route.Objects` (the route claims them in the tree view). Deleting the route puts them back into the Job.

All machine and process settings live on the Job. Children follow them through expressions where it matters (`obj.ExpressionEngine` shows entries like `('.SafeHeight', '._Job.SafeHeight')`), for example safe height, kerf compensation, the discretisation step and the feed rate/wire power of Move and Join; the remaining defaults (cut feed rate, wire power) are read by the postprocessor when the G-code is generated. Changing a Job value and recomputing therefore updates every object that has not been overridden. `utilities.overrideProperty(obj, "Prop", value)` detaches a single object from the Job value, `utilities.restorePropertyExpression(obj, "Prop", utilities.jobExpression(job, "Prop"))` binds it back, and `utilities.clearPropertyExpression(obj, "Prop")` drops the expression while keeping the current value.

### Build a complete job from a script

The example below creates a Job, a blank, a path across the middle of the block, the enter/exit moves and a route, then generates the G-code. It uses only the public factory functions, so steps 1-5 also run under `FreeCADCmd` (step 6 opens the G-code save dialog and therefore needs the GUI).

```python
import FreeCAD as App
import InitMachine
import WirePath, WireEnter, WireExit, WireRoute

doc = App.ActiveDocument or App.newDocument("Foamcut")

# - 1. Job: owns the machine geometry and every process setting
job = InitMachine.createMachine(doc)
if App.GuiUp:
    import MachineGui
    MachineGui.MachineVP(job.ViewObject)      # draws the machine in the 3D view

job.FieldWidth = 400       # distance between the wire planes
job.HorizontalTravel = 600
job.VerticalTravel = 300
job.BlockWidth = 400
job.BlockLength = 300
job.BlockHeight = 60
job.BlockPosition = App.Vector(-200, 150, 20)

# - 2. Profile body: its top edge is the line the wire follows
blank = doc.addObject("Part::Box", "Blank")
blank.Length = 400         # X - spans both wire planes
blank.Width = 300          # Y - along the block
blank.Height = 30          # Z - lower half of the block
blank.Placement.Base = App.Vector(-200, 150, 20)
doc.recompute()

def edge_link(obj, x, z):
    '''LinkSub of the horizontal edge that lies on plane X at height Z.'''
    for index, edge in enumerate(obj.Shape.Edges, start = 1):
        points = [vertex.Point for vertex in edge.Vertexes]
        if all(abs(p.x - x) < 1e-6 and abs(p.z - z) < 1e-6 for p in points):
            return (obj, "Edge{}".format(index))
    raise ValueError("no edge on X={} at Z={}".format(x, z))

def vertex_link(obj, point, tolerance = 1e-3):
    '''LinkSub of the obj vertex that coincides with point.'''
    for index in range(1, len(obj.Shape.Vertexes) + 1):
        name = "Vertex{}".format(index)
        vertex = obj.getSubObject(name)
        if vertex is not None and vertex.Point.distanceToPoint(point) < tolerance:
            return (obj, name)
    raise ValueError("{} has no vertex at {}".format(obj.Label, point))

# - 3. Path between 2 opposite edges, one edge on each wire plane
path = WirePath.createPath(job,
                           edge_link(blank, -200.0, 50.0),
                           edge_link(blank,  200.0, 50.0),
                           label = "Mid cut")

# - 4. Plunge down at the start and up at the end of the cut
enter = WireEnter.createEnter(job, vertex_link(path, path.Path_L[0]), label = "Enter")
exit_path = WireExit.createExit(job, vertex_link(path, path.Path_L[-1]), label = "Exit")

# - 5. Route in cut order: Enter -> Path -> Exit
route = WireRoute.createRoute(job, [enter, path, exit_path], label = "Mid cut route")

route.CompensationStrategy = "Dynamic"    # "None", "Uniform" or "Dynamic"
route.CompensationDirection = "Normal"
job.KerfCompensation = 0.4                # the route reads it from the Job
doc.recompute()

# - 6. G-code: writes the file you pick in the save dialog
import Postprocess
Postprocess.Postprocess().makeGCODE([route], job)
```

### Reuse the current selection

The helpers used by the GUI commands are public too, so a macro can act on whatever is selected in the 3D view:

```python
import FreeCAD as App
import WirePath
from utilities import getAllSelectedEdges

job = App.ActiveDocument.getObject("Job")
edges = getAllSelectedEdges()          # [(obj, ["Edge3"]), (obj, ["Edge5"])]
if len(edges) == 2:
    path = WirePath.createPath(job, edges[0], edges[1], label = "From selection")
```

`getAllSelectedObjects()` returns the selected sub-objects in the same `(object, [name])` form, which is what Enter, Exit, Move and Join expect, and `getEdgesLinks(obj, face)` turns a selected face into a list of edge links for the "path from 2 faces" workflow.

### Duplicate a route

`createRouteClone` follows the source route, and `setRoutePosition` applies a placement and recomputes the clone. The clone uses the same collision rules as an original route:

```python
import FreeCAD as App
import WireRouteClone

doc = App.ActiveDocument
job = doc.getObject("Job")
source = doc.getObjectsByLabel("Mid cut route")[0]

# - one mirrored copy: YZ swaps the wire profiles, XY flips it about block mid-height
mirror = WireRouteClone.createRouteClone(job, source, label = "Mirrored copy")
WireRouteClone.setRoutePosition(mirror, App.Vector(0, 0, 0), "YZ")

# - a row of copies placed along machine Y
for row in range(1, 3):
    clone = WireRouteClone.createRouteClone(job, source,
                                            label = "Part {}".format(row),
                                            recompute = False)
    WireRouteClone.setRoutePosition(clone, App.Vector(0, row * 100, 0))
```

The mirror modes are `"None"`, `"YZ"`, `"XY"` and `"YZ+XY"`. Only original routes can be cloned (a clone of a clone is rejected), and the source must belong to the same Job. `setRoutePosition` accepts out-of-area positions and reports problems through `clone.Collisions`/`ProblemParts`/`ProblemRapids`; nothing raises for a geometry problem.

### Change settings and inspect the result

```python
import FreeCAD as App
import utilities, WireRoute

doc = App.ActiveDocument
job = doc.getObject("Job")
route = doc.getObjectsByLabel("Mid cut route")[0]

# - Job values drive the objects: through expressions (safe height, kerf,
#   feed of Move/Join) or at export time (cut feed rate, wire power)
job.FeedRateCut = 2.0
job.KerfCompensation = 0.5

# - Detach one object from its Job default and give it a literal value
for obj in route.Objects:
    if obj.Type == "Enter":
        utilities.overrideProperty(obj, "SafeHeight", 150.0)

doc.recompute()

# - Map the flattened route points back to the objects that produced them
for obj, start, count in WireRoute.getRoutePointLayout(route):
    print("{:<11} {:>3} points starting at index {}".format(obj.Type, count, start))
```

`WireRoute.getRoutePointLayout` pairs each route element with its index range in `route.Offset_L` / `route.Offset_R`, which is the reliable way to find a specific point (for example the end of a cut) without hard-coding indices. It raises if the route layout no longer matches its points, which means the route needs a recompute.

### 5 axis routes

A rotation only happens between two cuts, so a 5 axis route is one route split by rotations: `Exit -> Rotation -> Enter`, repeated as many times as needed. A `Rotation` must be preceded by an `Exit` (or be the first object) and followed by an `Enter` (or be the last one); a route cannot start with an `Exit` and cannot end with an `Enter`. `enter_1`, `path_1`, ... below stand for objects built as in the complete example:

```python
import Rotate, WireRoute

rotation = Rotate.createRotation(job, blank, label = "Turn 90")
rotation.Angle = 90

route = WireRoute.createRoute(job, [enter_1, path_1, exit_1,
                                    rotation,
                                    enter_2, path_2, exit_2],
                              label = "5 axis cut")
```

### Errors and validation

Movement factories (`createPath`, `createEnter`, `createJoin`, ...) build their geometry immediately. When that fails the factory deletes the half-built object and re-raises, so a `try/except` in the calling script catches the error.

A route is built during the document recompute, so its own validation is reported by FreeCAD instead. Structural errors (wrong object order, disconnected objects, stale point layout) still abort the build and keep the previous route points. Geometry problems - a fixture collision, a point outside the working area ("horizontal/vertical travel exceed machine boundary ... Adjust model position") or excessive wire stretch - do **not** abort the route. They are collected in `route.Collisions`, written to the report view prefixed with the route label, and highlighted by semi-transparent red surfaces and a warning icon. A new route also shows a warning dialog. Check `route.Collisions` after the recompute, fix the cause, then `route.touch()` and recompute again. The same rule covers Enter/Exit objects whose parent movement object was deleted.

Only two things really need the GUI: the task panels (`MachineGui.showJobPanel(job)`, `MovementGui.showMovementPanel(obj)`, `RouteGui.showRoutePanel(route)`, `RotationGui.showRotationPanel(rotation)`) and the G-code save dialog used by `Postprocess.makeGCODE`. Everything else is plain document data.

## Limitations/TODO

 - ~~Machine setup is not parametric. Path and other objects will not be recalculated if you change working area in the middle of the process. But objects themselves are parametric and will be recalculated in case target body parameters got changed.~~ DONE
 - ~~There should be only one machine per file. So far objects strongly depend on that.~~ DONE
 - ~~Need to add foam block representation in setup.~~ DONE
 - ~~5th axis location not configurable for now~~ DONE
 - ~~Machine origin is hardcoded and locates in a working area center~~ DONE
 - ~~No kerf settings. User can overcome it by modifying model (create Draft offset and use it as reference for paths )~~ DONE
 - ~~It's highly recommended to export your model as a .STEP file, import it into a new document and start from there. Since all objects depend on the underlying geometry, in most cases you cannot transform your model or part of it to place it inside the working area. It's a higher priority TODO.~~ DONE with some limitation
 - ~~Cannot create path by selecting faces. In many cases it could be very useful to just select 2 faces and create path/route based on their edges (somewhat like loft) instead of selecting edges one by one.~~ DONE
 - ~~Configuration setup panel widget~~ DONE
 - ~~Make helper geometry unpickable~~ Done
 - ~~G93 mode~~ DONE: new `FeedRateMode` setting in the machine config (GCODE group). G94 = mm/min (default for existing documents); G93 = inverse time feed rate (default for new documents), where the physical cutting speed stays synchronized with the wire temperature-dependent kerf. In G93 the postprocessor converts every cut/rapid/rotation feed to inverse time and emits `G94`/`G93` mode switches automatically.
 - ~~mirroring gcode tool~~ DONE
 - ~~Create path by vertex and edge~~ Done
 - ~~Edge projection normal to the working plane~~ DONE
 - ~~Toggle projection lines~~ DONE
 - ~~Add package.xml~~ DONE
 - Automatically place model inside machine and create foam block around it. Right now it's recommended to create a parametric copy of your model (like Draft.Clone) after placing model where you want, to reset model placement.
 - Fixture template library (save/load reusable fixtures). The current model allows one fixture per Job and does not automatically revalidate routes when a fixture changes; touch/recompute the route after editing the fixture.
 - Add video tutorial
 - Add examples
 - and many more I forgot for sure ;) 
 
## Discussion
Please offer feedback or connect with the developer via the [dedicated FreeCAD forum thread](https://forum.freecad.org/viewtopic.php?style=10&t=91419).

## License
GNU Lesser General Public License v2.1
