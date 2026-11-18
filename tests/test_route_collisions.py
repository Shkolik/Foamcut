# -*- coding: utf-8 -*-
"""Route collision and surface-part tests.

Run via FreeCADCmd.exe tests/test_route_collisions.py
"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import FreeCAD
App = FreeCAD
import FreeCADGui
FreeCADGui.addCommand = lambda *a, **k: None

import Part
import Fixture
import WireRoute
from test_route_postprocess import add_movement, build_route, ensure, new_document
from test_route_breaks import make_sub_route, make_two_sub_routes


class DummyObject:
    def __init__(self, object_type = "Path", label = "Profile"):
        self.Type = object_type
        self.Label = label


def make_fixture(doc, job, label = "Clamp", height = 40.0, z = 30.0):
    source = doc.addObject("Part::Box", "FixtureSource")
    source.Length = 80.0
    source.Width = 40.0
    source.Height = height
    source.Placement.Base = App.Vector(-40.0, 80.0, z)
    doc.recompute()
    fixture = Fixture.createFixture(job, source, label = label, recompute = False)
    doc.recompute()
    return fixture


def add_rotation(doc, label, angle):
    rotation = add_movement(doc, "Rotation", label, [])
    ensure(rotation, "App::PropertyAngle", "Angle", angle)
    rotation.Angle = angle
    return rotation


def horizontal_edge(obj, x):
    for index, edge in enumerate(obj.Shape.Edges):
        points = [vertex.Point for vertex in edge.Vertexes]
        if not all(abs(point.x - x) < 1e-6 for point in points):
            continue
        if any(abs(point.y - points[0].y) > 1e-6 for point in points):
            return index + 1
    raise AssertionError("horizontal edge not found on x={}".format(x))


class TestRouteSurfaceAngles(unittest.TestCase):
    def setUp(self):
        self.doc, self.job = new_document()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_parts_carry_the_object_angle(self):
        objects = make_sub_route(self.doc, 315.0)
        objects.append(add_rotation(self.doc, "Turn 90", 90.0))
        objects += make_sub_route(self.doc, 445.0)
        route = build_route(self.doc, self.job, objects)

        parts = WireRoute.getRouteSurfaceParts(route)
        self.assertTrue(parts)
        self.assertEqual(list(route.RouteBreaks), [4])
        for part in parts:
            expected = 0.0 if part[1] <= 4 else 90.0
            self.assertAlmostEqual(part[4], expected)


class TestRouteSurfaceParts(unittest.TestCase):
    def setUp(self):
        self.doc, self.job = new_document()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_enter_move_exit_split(self):
        route = build_route(self.doc, self.job, make_sub_route(self.doc, 315.0))
        parts = WireRoute.getRouteSurfaceParts(route)

        self.assertEqual([part[0].Type for part in parts],
                         ["Enter", "Move", "Exit", "Exit"])
        self.assertEqual([part[3] for part in parts],
                         ["line", "line", "line", "line"])

    def test_enter_with_lead_splits_into_two_lines(self):
        objects = [
            add_movement(self.doc, "Enter", "Enter", [(315.0, 117.0), (315.0, 122.0)], lead = True),
            add_movement(self.doc, "Move", "Move", [(315.0, 72.0), (315.0, 117.0)]),
            add_movement(self.doc, "Exit", "Exit", [(315.0, 72.0), (315.0, 67.0)], lead = True),
        ]
        route = build_route(self.doc, self.job, objects)
        parts = WireRoute.getRouteSurfaceParts(route)

        enter_parts = [part for part in parts if part[0].Type == "Enter"]
        self.assertEqual(len(enter_parts), 2)
        self.assertEqual([part[3] for part in enter_parts], ["line", "line"])

    def test_smooth_path_is_one_spline(self):
        box = self.doc.addObject("Part::Box", "Box")
        box.Length = 740.0
        box.Width = 200.0
        box.Height = 100.0
        box.Placement.Base = App.Vector(-370.0, 0.0, 50.0)
        self.doc.recompute()

        left = (box, "Edge{}".format(horizontal_edge(box, -370.0)))
        right = (box, "Edge{}".format(horizontal_edge(box, 370.0)))
        import WirePath
        path = WirePath.createPath(self.job, left, right, recompute = False)
        self.doc.recompute()
        route = WireRoute.createRoute(self.job, [path], recompute = True)

        parts = WireRoute.getRouteSurfaceParts(route)
        self.assertEqual(len(parts), 1)
        self.assertEqual(parts[0][3], "spline")
        self.assertIsNotNone(WireRoute.buildRouteSurface(route.Offset_L, route.Offset_R, parts[0]))

    def test_duplicate_points_do_not_break_the_surface(self):
        points_L = [
            App.Vector(-370.0, 100.0, 50.0),
            App.Vector(-370.0, 100.0, 50.0),
            App.Vector(-370.0, 120.0, 50.0),
        ]
        points_R = [
            App.Vector(370.0, 100.0, 50.0),
            App.Vector(370.0, 110.0, 50.0),
            App.Vector(370.0, 120.0, 50.0),
        ]

        surface = WireRoute.buildRouteSurface(points_L, points_R, (DummyObject(), 0, 2, "spline"))
        self.assertIsNotNone(surface)


class TestRouteCollisions(unittest.TestCase):
    def setUp(self):
        self.doc, self.job = new_document()
        self.job.FieldWidth = 740.0
        self.job.HorizontalTravel = 870.0
        self.job.VerticalTravel = 330.0
        self.job.OriginX = 0.0
        self.job.OriginRotationX = 370.0
        self.doc.recompute()
        self.fixture = make_fixture(self.doc, self.job)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_cut_collision_is_reported_and_indexed(self):
        points_L = [App.Vector(-370.0, 100.0, 50.0), App.Vector(-370.0, 120.0, 50.0)]
        points_R = [App.Vector(370.0, 100.0, 50.0), App.Vector(370.0, 120.0, 50.0)]
        parts = [(DummyObject(), 0, 1, "spline", 0.0)]

        messages, problem_parts, problem_rapids = WireRoute.getRouteCollisions(
            self.job, points_L, points_R, [], parts)

        self.assertTrue(any("intersects fixture" in message for message in messages))
        self.assertEqual(problem_parts, [0])
        self.assertEqual(problem_rapids, [])

    def test_clean_route_has_no_collisions(self):
        points_L = [App.Vector(-370.0, 300.0, 50.0), App.Vector(-370.0, 320.0, 50.0)]
        points_R = [App.Vector(370.0, 300.0, 50.0), App.Vector(370.0, 320.0, 50.0)]
        parts = [(DummyObject(), 0, 1, "spline", 0.0)]

        (messages, problem_parts, problem_rapids) = WireRoute.getRouteCollisions(
            self.job, points_L, points_R, [], parts)

        self.assertEqual(messages, [])
        self.assertEqual(problem_parts, [])
        self.assertEqual(problem_rapids, [])

    def test_out_of_bounds_route_is_marked(self):
        points_L = [App.Vector(-370.0, -20.0, 50.0), App.Vector(-370.0, -10.0, 50.0)]
        points_R = [App.Vector(370.0, -20.0, 50.0), App.Vector(370.0, -10.0, 50.0)]
        parts = [(DummyObject(), 0, 1, "line", 0.0)]

        (messages, problem_parts, problem_rapids) = WireRoute.getRouteCollisions(
            self.job, points_L, points_R, [], parts)

        self.assertTrue(any("horizontal travel" in message for message in messages))
        self.assertEqual(problem_parts, [0])
        self.assertEqual(problem_rapids, [])

    def test_out_of_bounds_route_skips_fixture_check(self):
        source = self.doc.getObject("FixtureSource")
        source.Placement.Base = App.Vector(-40.0, -20.0, 30.0)
        self.doc.recompute()

        points_L = [App.Vector(-370.0, -20.0, 50.0), App.Vector(-370.0, -10.0, 50.0)]
        points_R = [App.Vector(370.0, -20.0, 50.0), App.Vector(370.0, -10.0, 50.0)]
        parts = [(DummyObject(), 0, 1, "spline", 0.0)]

        (messages, problem_parts, _) = WireRoute.getRouteCollisions(
            self.job, points_L, points_R, [], parts)

        self.assertTrue(any("horizontal travel" in message for message in messages))
        self.assertFalse(any("intersects fixture" in message for message in messages))
        self.assertEqual(problem_parts, [0])

    def test_rapid_collision_is_reported(self):
        App.closeDocument(self.doc.Name)
        self.doc, self.job = new_document()
        self.job.FieldWidth = 740.0
        self.job.HorizontalTravel = 870.0
        self.job.VerticalTravel = 330.0
        self.job.OriginX = 0.0
        self.job.OriginRotationX = 370.0
        self.doc.recompute()
        make_fixture(self.doc, self.job, height = 200.0, z = 0.0)

        points_L = [
            App.Vector(-370.0, 300.0, 120.0),
            App.Vector(-370.0, 300.0, 120.0),
            App.Vector(-370.0, 100.0, 120.0),
        ]
        points_R = [
            App.Vector(370.0, 300.0, 120.0),
            App.Vector(370.0, 300.0, 120.0),
            App.Vector(370.0, 100.0, 120.0),
        ]

        (messages, problem_parts, problem_rapids) = WireRoute.getRouteCollisions(
            self.job, points_L, points_R, [1], [])

        self.assertTrue(any("during rapid move" in message for message in messages))
        self.assertEqual(problem_parts, [])
        self.assertEqual(problem_rapids, [1])

    def test_wire_stretch_is_reported(self):
        self.job.WireStretchVerification = True
        self.job.WireStretchLength = 5.0
        self.job.FieldWidth = 740.0
        self.doc.recompute()

        points_L = [App.Vector(-370.0, 300.0, 50.0)]
        points_R = [App.Vector(380.0, 300.0, 50.0)]

        (messages, _, _) = WireRoute.getRouteCollisions(
            self.job, points_L, points_R, [], [])

        self.assertTrue(any("wire stretch" in message for message in messages))

    def test_rotary_fixture_uses_route_angle(self):
        source = self.doc.getObject("FixtureSource")
        source.Length = 20.0
        source.Width = 40.0
        source.Height = 40.0
        source.Placement.Base = App.Vector(-270.0, 300.0, 30.0)
        self.fixture.IsRotary = True
        self.doc.recompute()

        points_L = [App.Vector(-370.0, 100.0, 50.0), App.Vector(-370.0, 120.0, 50.0)]
        points_R = [App.Vector(370.0, 100.0, 50.0), App.Vector(370.0, 120.0, 50.0)]
        parts0 = [(DummyObject(), 0, 1, "spline", 0.0)]
        parts90 = [(DummyObject(), 0, 1, "spline", 90.0)]

        (messages, problem_parts, _) = WireRoute.getRouteCollisions(
            self.job, points_L, points_R, [], parts0)
        self.assertFalse(any("intersects fixture" in message for message in messages))

        (messages, problem_parts, _) = WireRoute.getRouteCollisions(
            self.job, points_L, points_R, [], parts90)
        self.assertTrue(any("intersects fixture" in message for message in messages))
        self.assertEqual(problem_parts, [0])


class TestRouteExecuteIntegration(unittest.TestCase):
    def setUp(self):
        self.doc, self.job = new_document()
        self.job.FieldWidth = 740.0
        self.job.HorizontalTravel = 870.0
        self.job.VerticalTravel = 330.0
        self.job.OriginX = 0.0
        self.doc.recompute()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def make_path_route(self, y, z):
        path = add_movement(self.doc, "Path", "Profile",
                            [(y, z), (y + 20.0, z)])
        path.Path_L = [App.Vector(-370.0, y, z), App.Vector(-370.0, y + 20.0, z)]
        path.Path_R = [App.Vector(370.0, y, z), App.Vector(370.0, y + 20.0, z)]
        self.doc.recompute()
        route = WireRoute.createRoute(self.job, [path], recompute = True)
        return route

    def test_route_builds_with_fixture_collision(self):
        make_fixture(self.doc, self.job)
        route = self.make_path_route(100.0, 50.0)

        self.assertGreater(len(route.Offset_L), 0)
        self.assertTrue(any("intersects fixture" in message for message in route.Collisions))
        self.assertTrue(list(route.ProblemParts))

    def test_route_builds_with_out_of_bounds_collision(self):
        route = self.make_path_route(-100.0, 50.0)

        self.assertGreater(len(route.Offset_L), 0)
        self.assertTrue(any("horizontal travel" in message for message in route.Collisions))
        self.assertTrue(list(route.ProblemParts))

    def test_clone_uses_the_same_fixture_collision_rules(self):
        import WireRouteClone

        make_fixture(self.doc, self.job)
        route = self.make_path_route(100.0, 50.0)
        clone = WireRouteClone.createRouteClone(self.job, route, recompute = True)

        self.assertTrue(any("intersects fixture" in message for message in clone.Collisions))
        self.assertTrue(list(clone.ProblemParts))

    def test_problem_properties_are_read_only(self):
        import WireRouteClone

        route = self.make_path_route(300.0, 50.0)
        clone = WireRouteClone.createRouteClone(self.job, route, recompute = True)

        for obj in (route, clone):
            for name in ("Collisions", "ProblemParts", "ProblemRapids"):
                mode = obj.getEditorMode(name)
                self.assertIn("ReadOnly", mode)
                self.assertNotIn("Hidden", mode)


if __name__ == "__main__" or (len(sys.argv) > 1 and os.path.abspath(sys.argv[1]) == os.path.abspath(__file__)):
    result = unittest.TextTestRunner(verbosity = 2).run(
        unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    if not result.wasSuccessful():
        sys.exit(1)
