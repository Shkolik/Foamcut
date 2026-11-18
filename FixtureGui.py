# -*- coding: utf-8 -*-

__title__ = "Fixture GUI"
__author__ = "Andrew Shkolik"
__license__ = "LGPL 2.1"
__doc__ = "Fixture view provider, task panel and Add as fixture command."

import FreeCAD
App = FreeCAD
import FreeCADGui
Gui = FreeCADGui
from PySide import QtGui
import utilities
import FoamCutViewProviders
from TaskPanelBase import BaseTaskPanel
import Fixture

# - Same look as the foam block, with a neutral fixture tone.
FIXTURE_FACE_COLOR = (0.55, 0.55, 0.62)
FIXTURE_EDGE_COLOR = (0.28, 0.28, 0.34)
FIXTURE_TRANSPARENCY = 75


class FixtureVP(FoamCutViewProviders.FoamCutBaseViewProvider):
    def __init__(self, obj):
        super().__init__(obj)
        obj.ShapeColor = FIXTURE_FACE_COLOR
        obj.LineColor = FIXTURE_EDGE_COLOR
        obj.PointColor = FIXTURE_EDGE_COLOR
        obj.LineWidth = 1
        obj.PointSize = 1
        obj.Transparency = FIXTURE_TRANSPARENCY
        obj.Selectable = False

    def attach(self, obj):
        self.ViewObject = obj
        self.Object = obj.Object
        utilities.setPickStyle(obj, utilities.UNPICKABLE)
        self.hideSource()

    def hideSource(self):
        try:
            source = getattr(self.Object, "Source", None)
            if source is not None and source.ViewObject is not None:
                source.ViewObject.Visibility = False
        except Exception:
            pass

    def getIcon(self):
        return utilities.getIconPath("fixture.svg")

    def doubleClicked(self, _):
        return showFixturePanel(self.Object)

    def claimChildren(self):
        source = getattr(self.Object, "Source", None)
        return [source] if source is not None else []

    def updateData(self, obj, prop):
        if prop == "Source":
            self.hideSource()

    def onDelete(self, obj, subelements):
        try:
            source = getattr(self.Object, "Source", None)
            if source is not None and source.ViewObject is not None:
                source.ViewObject.Visibility = True
        except Exception as error:
            App.Console.PrintError("Error in Fixture onDelete: {}\n".format(error))
        return True


class FixtureTaskPanel(BaseTaskPanel):
    '''Task panel for the Fixture object.'''

    def properties(self):
        return ["IsRotary"]

    def addSections(self, layout):
        self._rotary = QtGui.QCheckBox("Rotary table fixture (follows rotation)", self.form)
        self._rotary.setChecked(bool(self.obj.IsRotary))
        self._rotary.toggled.connect(self.preview)
        layout.addRow("", self._rotary)

        source = self.obj.Source.Label if self.obj.Source is not None else "-"
        layout.addRow("Source:", QtGui.QLabel(source, self.form))

    def applyValues(self):
        self.obj.IsRotary = self._rotary.isChecked()

    def reject(self):
        source = self.obj.Source
        result = super().reject()
        if self.created and source is not None:
            try:
                source.ViewObject.Visibility = True
            except Exception:
                pass
        return result


def showFixturePanel(obj, created = False):
    if obj is None:
        return False
    Gui.Control.showDialog(FixtureTaskPanel(obj, created))
    return True


def openFixturePanel(obj):
    return showFixturePanel(obj, False)


class AddFixture():
    """Add as fixture"""

    def GetResources(self):
        return {"Pixmap"  : utilities.getIconPath("fixture.svg"),
                'Accel' : "",
                "MenuText": "Add as fixture",
                "ToolTip" : "Use the selected object as the Job fixture for route collision checking"}

    def Activated(self):
        doc = App.ActiveDocument

        group = utilities.requireActiveJob("Cannot add fixture", doc)
        if group is None:
            return
        if not hasattr(group, "FieldWidth"):
            return

        selection = Gui.Selection.getSelectionEx()
        if len(selection) != 1 or selection[0].Object is None:
            return

        existing = Fixture.getJobFixture(group)
        if existing is not None:
            message = "Job [{}] already has fixture [{}]. Delete it before adding another.".format(
                group.Label, existing.Label)
            App.Console.PrintWarning(message + "\n")
            if App.GuiUp:
                QtGui.QMessageBox.information(None, "FoamCut", message)
            return

        source = selection[0].Object
        fixture = None
        try:
            fixture = Fixture.createFixture(group, source, recompute = False)
            FixtureVP(fixture.ViewObject)
            try:
                if source.ViewObject is not None:
                    source.ViewObject.Visibility = False
            except Exception:
                pass

            Gui.Selection.clearSelection()
            doc.recompute()
            Gui.Selection.addSelection(doc.Name, fixture.Name)
            showFixturePanel(fixture, created = True)
        except Exception as error:
            App.Console.PrintError("Failed to add fixture.\n")
            if fixture is not None:
                doc.removeObject(fixture.Name)
            try:
                if source.ViewObject is not None:
                    source.ViewObject.Visibility = True
            except Exception:
                pass
            App.Console.PrintError("{}\n".format(error))

    def IsActive(self):
        if FreeCAD.ActiveDocument is None:
            return False

        group = utilities.getActiveJob()
        if group is None or not hasattr(group, "FieldWidth"):
            return False

        selection = Gui.Selection.getSelectionEx()
        if len(selection) != 1 or selection[0].Object is None:
            return False

        return Fixture.canBeFixture(selection[0].Object)


Gui.addCommand("Fixture", AddFixture())
