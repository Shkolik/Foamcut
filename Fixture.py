# -*- coding: utf-8 -*-

__title__ = "Create Fixture"
__author__ = "Andrew Shkolik & Andrei Bezborodov"
__license__ = "LGPL 2.1"
__doc__ = "Use a body as a fixture inside a Job."
__usage__ = """Select a placed body and activate the Add as fixture tool."""

import FreeCAD
App=FreeCAD
import FoamCutBase
from utilities import getJob, bindJob

# - Objects created by this workbench cannot be used as a fixture source.
FOAMCUT_TYPES = (
    "Path", "Projection", "Rotation", "Enter", "Exit", "Move", "Join",
    "Route", "RouteClone", "Job", "Helper", "Config", "Fixture",
)


class Fixture(FoamCutBase.FoamCutBaseObject):
    def __init__(self, obj, source, jobName):
        super().__init__(obj, jobName)
        obj.Type = "Fixture"

        obj.addProperty("App::PropertyLink", "Source", "Task", "Source object").Source = source
        obj.addProperty("App::PropertyBool", "IsRotary", "Task",
                        "Fixture is mounted on the rotary table").IsRotary = False

        job = getJob(obj)
        bindJob(obj, job)

        obj.Proxy = self
        self.execute(obj)

    def execute(self, obj):
        source = obj.Source
        if source is None:
            raise Exception(
                "Fixture [{}] source is missing. Restore the source or delete the fixture.".format(obj.Label))

        shape = getattr(source, "Shape", None)
        if shape is None or shape.isNull():
            raise Exception(
                "Fixture [{}] source [{}] has no shape.".format(obj.Label, source.Label))

        shape = shape.copy()
        obj.Shape = shape
        obj.Placement = shape.Placement


def canBeFixture(source):
    '''
    Check whether an object can become a fixture.
    @param source - candidate object
    @returns True when it has a non-empty shape and is not a Foamcut object
    '''
    if source is None:
        return False
    if getattr(source, "Type", None) in FOAMCUT_TYPES:
        return False

    shape = getattr(source, "Shape", None)
    return shape is not None and not shape.isNull()


def getJobFixture(job):
    '''
    Return the single Fixture of a job.
    A second fixture is normally refused by createFixture; if one was created by
    a script, the first fixture is used and the rest are ignored.
    @param job - Job group
    @returns Fixture object or None
    '''
    if job is None:
        return None
    for obj in getattr(job, "Group", []):
        if getattr(obj, "Type", None) == "Fixture":
            return obj
    return None


def getCollisionShape(fixture, angle = 0.0, originY = None):
    '''
    Return the fixture shape for collision checking.
    A rotary fixture is rotated around the machine rotation axis by angle.
    @param fixture - Fixture object
    @param angle - rotation angle in degrees
    @param originY (optional) - rotation axis position along machine Y;
                               the Job OriginRotationX by default
    @returns Part shape in machine coordinates
    '''
    if fixture is None:
        raise Exception("ERROR: Fixture is not defined.")
    if getattr(fixture, "Source", None) is None:
        raise Exception("Fixture [{}] source is missing.".format(fixture.Label))

    shape = fixture.Shape
    if shape is None or shape.isNull():
        raise Exception("Fixture [{}] has no shape.".format(fixture.Label))

    shape = shape.copy()
    if getattr(fixture, "IsRotary", False) and abs(float(angle)) > 1e-9:
        if originY is None:
            job = getJob(fixture)
            originY = float(job.OriginRotationX)
        shape.rotate(App.Vector(0.0, float(originY), 0.0), App.Vector(0.0, 0.0, 1.0), float(angle))
    return shape


def createFixture(job, source, label = None, recompute = True):
    '''
    Create the single Fixture of a job.
    Script-friendly entry point: no GUI is required.
    @param job - Job group
    @param source - object to use as a fixture
    @param label (optional) - object label
    @param recompute (optional) - recompute the document after creation. True by default
    @returns Fixture object
    '''
    if job is None or getattr(job, "Type", None) != "Job":
        raise Exception("ERROR: Job is not defined.")

    existing = getJobFixture(job)
    if existing is not None:
        raise Exception(
            "Job [{}] already has fixture [{}]. Delete it before adding another.".format(
                job.Label, existing.Label))

    if not canBeFixture(source):
        if source is None:
            raise Exception("ERROR: No fixture source selected.")
        raise Exception(
            "[{}] cannot be used as a fixture: it must have a shape and must not be a Foamcut object.".format(
                getattr(source, "Label", source)))

    doc = job.Document
    fixture = job.newObject("Part::FeaturePython", "Fixture")
    try:
        Fixture(fixture, source, job.Name)
        if label:
            fixture.Label = label
    except Exception:
        doc.removeObject(fixture.Name)
        raise

    if recompute:
        doc.recompute()
    return fixture
