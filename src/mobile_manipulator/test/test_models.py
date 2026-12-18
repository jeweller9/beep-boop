"""Offline consistency checks for the generated ROS and Gazebo models."""
import math
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

PACKAGE = Path(__file__).resolve().parents[1]
BASIC = PACKAGE.parent / "basic_robot"
ARM = {f"j{i}" for i in range(1, 7)}


def vector(value):
    return [float(x) for x in value.split()]


def pose_values(element):
    pose = element.find("pose")
    if pose is None:
        return [0.0] * 6
    values = vector(pose.text)
    if pose.get("degrees") == "true":
        values[3:] = [math.radians(x) for x in values[3:]]
    return values


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.urdf = ET.parse(PACKAGE / "models/mobile_manipulator.urdf").getroot()
        cls.sdf = ET.parse(PACKAGE / "models/mobile_manipulator.sdf").getroot().find("model")

    def test_tree(self):
        links = [x.get("name") for x in self.urdf.findall("link")]
        self.assertEqual(len(links), len(set(links)))
        parents = {}
        for joint in self.urdf.findall("joint"):
            p = joint.find("parent").get("link")
            c = joint.find("child").get("link")
            self.assertIn(p, links)
            self.assertIn(c, links)
            self.assertNotIn(c, parents)
            parents[c] = p
        self.assertEqual(set(links) - set(parents), {"base_root"})
        for link in links:
            seen = set()
            while link in parents:
                self.assertNotIn(link, seen)
                seen.add(link)
                link = parents[link]
            self.assertEqual(link, "base_root")

    def test_sdf_and_urdf_joint_agreement(self):
        uj = {j.get("name"): j for j in self.urdf.findall("joint")}
        sj = {j.get("name"): j for j in self.sdf.findall("joint")}
        self.assertEqual(set(uj) - set(sj), {"base_root_joint"})
        self.assertEqual(set(sj) - set(uj), set())
        for name, joint in sj.items():
            self.assertEqual(joint.findtext("parent"), uj[name].find("parent").get("link"))
            self.assertEqual(joint.findtext("child"), uj[name].find("child").get("link"))
            if name in ARM:
                self.assertEqual(joint.findtext("axis/xyz"), uj[name].find("axis").get("xyz"))

    def test_mount_and_control_ownership(self):
        mount = self.sdf.find("./joint[@name='arm_mount']")
        self.assertEqual(mount.get("type"), "fixed")
        self.assertEqual(mount.findtext("parent"), "top_chassis_link")
        self.assertEqual(mount.findtext("child"), "arm_link1")
        control = self.urdf.find("ros2_control")
        self.assertEqual({j.get("name") for j in control.findall("joint")}, ARM)
        ap = self.sdf.find("./plugin[@name='ArduPilotPlugin']")
        wheels = {c.findtext("jointName") for c in ap.findall("control")}
        expected = {f"{p}_{s}_wheel_joint" for p in ("front", "mid", "rear")
                    for s in ("left", "right")}
        self.assertEqual(wheels, expected)
        self.assertTrue(wheels.isdisjoint(ARM))
        for c in ap.findall("control"):
            self.assertEqual(c.get("channel"), "0" if "_left_" in c.findtext("jointName") else "2")

    def test_inertias_are_positive_definite(self):
        for link in self.urdf.findall("link"):
            inert = link.find("inertial")
            if inert is None:
                continue
            self.assertGreater(float(inert.find("mass").get("value")), 0, link.get("name"))
            t = {k: float(v) for k, v in inert.find("inertia").attrib.items()}
            a, b, c = t["ixx"], t["iyy"], t["izz"]
            d, e, f = t["ixy"], t["ixz"], t["iyz"]
            self.assertGreater(a, 0, link.get("name"))
            self.assertGreater(a*b-d*d, 0, link.get("name"))
            self.assertGreater(a*b*c+2*d*e*f-a*f*f-b*e*e-c*d*d, 0, link.get("name"))

    def test_mesh_resources_exist(self):
        for mesh in self.urdf.findall(".//mesh"):
            uri = mesh.get("filename")
            self.assertTrue(uri.startswith("package://basic_robot/"), uri)
            self.assertTrue((BASIC / uri.removeprefix("package://basic_robot/")).is_file(), uri)
        for uri in self.sdf.findall(".//uri"):
            if uri.text.startswith("model://wildthumper/"):
                p = BASIC / "models/wildthumper" / uri.text.removeprefix("model://wildthumper/")
            elif uri.text.startswith("model://basic_robot/"):
                p = BASIC / uri.text.removeprefix("model://basic_robot/")
            else:
                self.fail(f"Unexpected URI: {uri.text}")
            self.assertTrue(p.is_file(), str(p))

    def test_arm_limits_match(self):
        for name in ARM:
            u = self.urdf.find(f"./joint[@name='{name}']/limit")
            s = self.sdf.find(f"./joint[@name='{name}']/axis/limit")
            for key in ("lower", "upper", "effort", "velocity"):
                self.assertAlmostEqual(float(u.get(key)), float(s.findtext(key)))
            self.assertLess(float(u.get("lower")), 0)
            self.assertGreater(float(u.get("upper")), 0)


if __name__ == "__main__":
    unittest.main()
