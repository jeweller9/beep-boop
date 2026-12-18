"""Check zero-position frame agreement and conservative collision bounds."""
import itertools
import math
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

MODELS = Path(__file__).resolve().parents[1] / "models"
IDENTITY = [[float(i == j) for j in range(4)] for i in range(4)]


def multiply(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4))
             for j in range(4)] for i in range(4)]


def transform(xyz, rpy):
    x, y, z = map(float, xyz.split())
    r, p, w = map(float, rpy.split())
    cr, sr = math.cos(r), math.sin(r)
    cp, sp = math.cos(p), math.sin(p)
    cw, sw = math.cos(w), math.sin(w)
    return [
        [cw*cp, cw*sp*sr-sw*cr, cw*sp*cr+sw*sr, x],
        [sw*cp, sw*sp*sr+cw*cr, sw*sp*cr-cw*sr, y],
        [-sp, cp*sr, cp*cr, z],
        [0, 0, 0, 1],
    ]


def urdf_origin(element):
    if element is None:
        return IDENTITY
    return transform(element.get("xyz", "0 0 0"), element.get("rpy", "0 0 0"))


def sdf_pose(element):
    if element is None:
        return IDENTITY
    values = list(map(float, element.text.split()))
    if element.get("degrees") == "true":
        values[3:] = [math.radians(x) for x in values[3:]]
    return transform(" ".join(map(str, values[:3])), " ".join(map(str, values[3:])))


def urdf_frames(robot):
    frames = {"base_root": IDENTITY}
    joints = robot.findall("joint")
    while len(frames) < len(robot.findall("link")):
        before = len(frames)
        for joint in joints:
            parent = joint.find("parent").get("link")
            child = joint.find("child").get("link")
            if parent in frames and child not in frames:
                frames[child] = multiply(frames[parent], urdf_origin(joint.find("origin")))
        if len(frames) == before:
            raise ValueError("Disconnected URDF")
    return frames


def sdf_frames(model):
    elements = {e.get("name"): e for e in list(model)
                if e.tag in ("link", "joint")}
    frames = {"__model__": IDENTITY}

    def resolve(name, visiting):
        if name in frames:
            return frames[name]
        if name in visiting:
            raise ValueError(f"Pose cycle at {name}")
        element = elements[name]
        pose = element.find("pose")
        default = element.findtext("child") if element.tag == "joint" else "__model__"
        parent = pose.get("relative_to", default) if pose is not None else default
        frames[name] = multiply(resolve(parent, visiting | {name}), sdf_pose(pose))
        return frames[name]

    for name in elements:
        resolve(name, set())
    return frames


def collision_bounds(link, frames):
    result = []
    for collision in link.findall("collision"):
        t = multiply(frames[link.get("name")], urdf_origin(collision.find("origin")))
        shape = list(collision.find("geometry"))[0]
        if shape.tag == "box":
            size = list(map(float, shape.get("size").split()))
            extent = [sum(abs(t[i][j])*size[j]/2 for j in range(3)) for i in range(3)]
        elif shape.tag == "cylinder":
            radius = float(shape.get("radius"))
            half = float(shape.get("length"))/2
            extent = [abs(t[i][2])*half + radius*math.sqrt(max(0, 1-t[i][2]**2))
                      for i in range(3)]
        elif shape.tag == "sphere":
            extent = [float(shape.get("radius"))] * 3
        else:
            raise ValueError(shape.tag)
        result.append([(t[i][3]-extent[i], t[i][3]+extent[i]) for i in range(3)])
    return result


class KinematicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.robot = ET.parse(MODELS / "mobile_manipulator.urdf").getroot()
        cls.model = ET.parse(MODELS / "mobile_manipulator.sdf").getroot().find("model")
        cls.uf = urdf_frames(cls.robot)

    def test_zero_frames_match(self):
        sf = sdf_frames(self.model)
        for link in self.model.findall("link"):
            name = link.get("name")
            for row in range(4):
                for col in range(4):
                    self.assertAlmostEqual(self.uf[name][row][col], sf[name][row][col],
                                           places=7, msg=name)

    def test_initial_arm_clearance(self):
        links = self.robot.findall("link")
        arm = [x for x in links if x.get("name").startswith("arm_link")]
        base = [x for x in links if not x.get("name").startswith("arm_link")]
        pairs = list(itertools.product(arm, base))
        pairs += [(a, b) for a, b in itertools.combinations(arm, 2)
                  if abs(int(a.get("name")[-1])-int(b.get("name")[-1])) > 1]
        for a, b in pairs:
            for aa, bb in itertools.product(collision_bounds(a, self.uf),
                                             collision_bounds(b, self.uf)):
                overlap = min(min(x[1], y[1])-max(x[0], y[0]) for x, y in zip(aa, bb))
                self.assertLessEqual(overlap, 1e-6, f"{a.get('name')} / {b.get('name')}")


if __name__ == "__main__":
    unittest.main()
