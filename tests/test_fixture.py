# -*- coding: utf-8 -*-
"""Fixture object tests.

Run via FreeCADCmd.exe tests/test_fixture.py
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
import Rotate
import Fixture
import FoamCutViewProviders
from test_route_postprocess import new_document


class TestFixture(unittest.TestCase):
    def setUp(self):
        self.doc, self.job = new_document()
        self.job.FieldWidth = 740.0
        self.job.HorizontalTravel = 870.0
        self.job.VerticalTravel = 330.0
        self.job.OriginX = 0.0
        self.job.OriginRotationX = 370.0
        self.doc.recompute()

        self.source = self.doc.addObject("Part::Box", "Source")
        self.source.Length = 20.0
        self.source.Width = 30.0
        self.source.Height = 40.0
        self.source.Placement.Base = App.Vector(10.0, 20.0, 5.0)
        self.doc.recompute()

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def make_fixture(self, label = None):
        fixture = Fixture.createFixture(self.job, self.source, label = label, recompute = False)
        self.doc.recompute()
        return fixture

    def test_factory_copies_source(self):
        fixture = self.make_fixture("Clamp")

        self.assertEqual(fixture.Type, "Fixture")
        self.assertEqual(fixture.Label, "Clamp")
        self.assertIs(fixture.Source, self.source)
        self.assertIn(fixture, self.job.Group)
        self.assertFalse(bool(fixture.IsRotary))
        self.assertAlmostEqual(fixture.Shape.BoundBox.XMin, self.source.Shape.BoundBox.XMin)
        self.assertAlmostEqual(fixture.Shape.BoundBox.YMin, self.source.Shape.BoundBox.YMin)
        self.assertAlmostEqual(fixture.Shape.BoundBox.ZMin, self.source.Shape.BoundBox.ZMin)

    def test_fixture_follows_source(self):
        fixture = self.make_fixture()
        old_x = fixture.Shape.BoundBox.XMin

        self.source.Placement.Base = App.Vector(100.0, 20.0, 5.0)
        self.doc.recompute()

        self.assertAlmostEqual(fixture.Shape.BoundBox.XMin, old_x + 90.0, places = 6)

    def test_only_one_fixture_per_job(self):
        self.make_fixture()
        with self.assertRaises(Exception):
            Fixture.createFixture(self.job, self.source, recompute = False)

    def test_missing_source_is_invalid(self):
        fixture = self.make_fixture()
        self.doc.removeObject(self.source.Name)

        with self.assertRaises(Exception):
            fixture.Proxy.execute(fixture)

    def test_rotary_collision_shape_uses_machine_axis(self):
        fixture = self.make_fixture()
        fixture.IsRotary = True
        self.doc.recompute()

        shape = Fixture.getCollisionShape(fixture, 90.0)
        expected = fixture.Shape.copy()
        expected.rotate(App.Vector(0.0, 370.0, 0.0), App.Vector(0.0, 0.0, 1.0), 90.0)
        self.assertAlmostEqual(shape.BoundBox.XMin, expected.BoundBox.XMin, places = 6)
        self.assertAlmostEqual(shape.BoundBox.YMin, expected.BoundBox.YMin, places = 6)

    def test_fixture_cannot_be_rotation_source(self):
        fixture = self.make_fixture()
        with self.assertRaises(Exception):
            Rotate.createRotation(self.job, fixture, recompute = False)

    def test_draw_shape_accepts_rgba_colors(self):
        # - FreeCAD ShapeColor/LineColor can be 4-component RGBA.
        node = FoamCutViewProviders.drawShape(
            self.source.Shape, (0.2, 0.3, 0.4, 1.0), 0.5, (0.1, 0.1, 0.1, 1.0))
        self.assertGreater(node.getNumChildren(), 0)


if __name__ == "__main__" or (len(sys.argv) > 1 and os.path.abspath(sys.argv[1]) == os.path.abspath(__file__)):
    result = unittest.TextTestRunner(verbosity = 2).run(
        unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    if not result.wasSuccessful():
        sys.exit(1)
