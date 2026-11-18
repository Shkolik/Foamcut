import FreeCAD
from utilities import isNewStateHandling, getBoxCorners, BOX_FACES, BOX_EDGES
import pivy.coin as coin


def drawLine(points, color, width = 1, transparency = 0.0):
    '''Draw an open polyline.'''
    separator = coin.SoSeparator()
    draw_style = coin.SoDrawStyle()
    draw_style.style = coin.SoDrawStyle.LINES
    draw_style.lineWidth = width
    coords = coin.SoCoordinate3()
    coords.point.setValues(0, len(points), points)
    line = coin.SoLineSet()
    line.numVertices.setValue(len(points))
    separator.addChild(draw_style)
    if transparency > 0.0:
        material = coin.SoMaterial()
        material.diffuseColor.setValue(*color)
        material.transparency.setValue(transparency)
        separator.addChild(material)
    else:
        base_color = coin.SoBaseColor()
        base_color.rgb.setValue(*color)
        separator.addChild(base_color)
    separator.addChild(coords)
    separator.addChild(line)
    return separator


def drawFace(points, color, transparency = 0.0):
    '''Draw a filled polygon.'''
    separator = coin.SoSeparator()
    draw_style = coin.SoDrawStyle()
    draw_style.style = coin.SoDrawStyle.FILLED
    material = coin.SoMaterial()
    material.diffuseColor.setValue(*color)
    material.transparency.setValue(transparency)
    coords = coin.SoCoordinate3()
    coords.point.setValues(0, len(points), points)
    face = coin.SoFaceSet()
    face.numVertices.setValue(len(points))
    separator.addChild(draw_style)
    separator.addChild(material)
    separator.addChild(coords)
    separator.addChild(face)
    return separator


def drawBoxCorners(corners, face_color, transparency, edge_color):
    '''
    Draw a box from its corners.
    Corners may be rotated, so this draws a box in any orientation.
    @param corners - eight corners, see utilities.BOX_FACES for the order
    '''
    group = coin.SoSeparator()
    for face in BOX_FACES:
        group.addChild(drawFace([corners[index] for index in face], face_color, transparency))
    for first, second in BOX_EDGES:
        group.addChild(drawLine([corners[first], corners[second]], edge_color, 1))
    return group


def drawBox(x, y, z, sizeX, sizeY, sizeZ, face_color, transparency, edge_color):
    '''Draw an axis aligned box.'''
    corners = getBoxCorners(x, y, z, sizeX, sizeY, sizeZ)
    return drawBoxCorners(corners, face_color, transparency, edge_color)


def _rgbColor(color, fallback):
    '''Accept RGB or RGBA tuples and return exactly three components.'''
    try:
        values = tuple(color)
    except Exception:
        return fallback
    if len(values) < 3:
        return fallback
    return values[:3]


def drawShape(shape, face_color, transparency, edge_color, inverse_placement = None):
    '''
    Draw a Part shape as a transparent, unpickable overlay.
    Used for the rotated fixture ghost and for route problem surfaces.
    @param shape - Part shape to draw
    @param face_color - RGB tuple
    @param transparency - 0.0 opaque, 1.0 invisible
    @param edge_color - RGB tuple
    @param inverse_placement (optional) - placement applied inversely to every
                                          point, for drawing machine coordinates
                                          under a transformed object node
    @returns coin group
    '''
    group = coin.SoSeparator()

    if shape is None:
        return group

    # - FreeCAD view colors can be RGBA (ShapeColor is often a 4-tuple), while
    #   Coin's diffuseColor/rgb setters take exactly three components.
    face_color = _rgbColor(face_color, (0.5, 0.5, 0.5))
    edge_color = _rgbColor(edge_color, (0.3, 0.3, 0.3))

    pick_style = coin.SoPickStyle()
    pick_style.style.setValue(coin.SoPickStyle.UNPICKABLE)
    group.addChild(pick_style)

    vertices = []
    facets = []
    try:
        vertices, facets = shape.tessellate(0.5)
    except Exception:
        vertices, facets = [], []

    if vertices and facets:
        points = vertices
        if inverse_placement is not None:
            points = [inverse_placement.multVec(point) for point in vertices]

        material = coin.SoMaterial()
        material.diffuseColor.setValue(*face_color)
        material.transparency.setValue(transparency)

        draw_style = coin.SoDrawStyle()
        draw_style.style = coin.SoDrawStyle.FILLED

        coords = coin.SoCoordinate3()
        coords.point.setValues(0, len(points), points)

        coord_index = []
        for facet in facets:
            coord_index.extend(facet)
            coord_index.append(-1)

        faces = coin.SoIndexedFaceSet()
        faces.coordIndex.setValues(0, len(coord_index), coord_index)

        group.addChild(draw_style)
        group.addChild(material)
        group.addChild(coords)
        group.addChild(faces)

    # - Edges make arbitrary shapes readable and also show surface boundaries.
    line_style = coin.SoDrawStyle()
    line_style.style = coin.SoDrawStyle.LINES
    line_style.lineWidth = 1
    line_color = coin.SoBaseColor()
    line_color.rgb.setValue(*edge_color)
    group.addChild(line_style)
    group.addChild(line_color)

    for edge in getattr(shape, "Edges", []):
        try:
            points = edge.discretize(Deflection = 0.5)
        except Exception:
            continue
        if points is None or len(points) < 2:
            continue
        if inverse_placement is not None:
            points = [inverse_placement.multVec(point) for point in points]

        edge_sep = coin.SoSeparator()
        coords = coin.SoCoordinate3()
        coords.point.setValues(0, len(points), points)
        line = coin.SoLineSet()
        line.numVertices.setValue(len(points))
        edge_sep.addChild(coords)
        edge_sep.addChild(line)
        group.addChild(edge_sep)

    return group


class FoamCutBaseViewProvider:
    def __init__(self, obj):
        self.Object = obj.Object
        obj.Proxy = self

    def attach(self, obj):
        self.ViewObject = obj
        self.Object = obj.Object

    def doubleClicked(self, _):
        return True

    if isNewStateHandling(): # - currently supported only in main branch FreeCad v0.21.2 and up
        def dumps(self):
            return {"name": self.Object.Name}

        def loads(self, state):
            obj = getattr(self, "Object", None)
            doc = obj.Document if obj is not None else FreeCAD.ActiveDocument
            if doc is not None:
                self.Object = doc.getObject(state["name"])
            return None
    else:
        def __getstate__(self):
            return {"name": self.Object.Name}

        def __setstate__(self, state):
            obj = getattr(self, "Object", None)
            doc = obj.Document if obj is not None else FreeCAD.ActiveDocument
            if doc is not None:
                self.Object = doc.getObject(state["name"])
            return None
    
class FoamCutMovementViewProvider(FoamCutBaseViewProvider):
    def __init__(self, obj):
        super().__init__(obj)
        if not hasattr(obj, "ShowProjectionLines"):
            obj.addProperty("App::PropertyBool",        "ShowProjectionLines",  "Task", "Show projection lines between planes").ShowProjectionLines = False

    def doubleClicked(self, _):
        import MovementGui
        return MovementGui.openMovementPanel(self.Object)

    def attach(self, obj):
        super().attach(obj)
        self.projection = coin.SoGroup()
        obj.RootNode.addChild(self.projection)      

    def drawProjections(self):
        if not hasattr(self.ViewObject, "ShowProjectionLines") or not hasattr(self.Object, "Path_L") or not hasattr(self.Object, "Path_R"):            
            return

        while self.projection.getNumChildren() > 0:
            self.projection.removeChild(0)

        if self.ViewObject.ShowProjectionLines and self.ViewObject.Visibility:
            style=coin.SoDrawStyle()
            style.style = coin.SoDrawStyle.LINES

            color = coin.SoBaseColor()
            color.rgb.setValue(0, 0, 1)

            self.projection.addChild(style)
            self.projection.addChild(color)

            lines = [(self.Object.Path_L[0], self.Object.Path_R[0]), (self.Object.Path_L[-1], self.Object.Path_R[-1])]

            for i in range(len(lines)):
                sep = coin.SoSeparator()
                line = coin.SoLineSet()
                line.numVertices.setValue(len(lines[i]))
                points = []
                for p in lines[i]:
                    points.append((p.x, p.y, p.z))
                coords = coin.SoCoordinate3()
                coords.point.setValues(0, points)

                sep.addChild(coords)
                sep.addChild(line)
                self.projection.addChild(sep)

    def updateData(self, _, prop):   
        if prop == "Path_R" or prop == "Path_L":
            self.drawProjections()
        
    def onChanged(self, _, prop):
        if prop == "ShowProjectionLines" or prop == "Visibility":
            self.drawProjections()