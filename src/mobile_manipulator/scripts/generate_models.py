#!/usr/bin/env python3
"""Generate matching Gazebo SDF and ROS URDF from the course models.

Requires xacro only when regenerating. The checked-in models are used at runtime.
"""
import copy
import math
from pathlib import Path
import shutil
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
BASIC = PACKAGE.parent / "basic_robot"
SCALE = 0.22
MASS_SCALE = 0.025
ARM_JOINTS = [f"j{i}" for i in range(1, 7)]


def sub(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, tag, attrs)
    if text is not None:
        el.text = str(text)
    return el


def numbers(s):
    return [float(v) for v in s.split()]


def fmt(values):
    return " ".join(f"{v:.10g}" for v in values)


def pose(el):
    """SDF pose as URDF xyz and rpy."""
    p = el.find("pose")
    vals = numbers(p.text) if p is not None and p.text else [0.] * 6
    if p is not None and p.get("degrees") == "true":
        vals[3:] = [math.radians(v) for v in vals[3:]]
    return fmt(vals[:3]), fmt(vals[3:])


def origin(parent, xyz="0 0 0", rpy="0 0 0"):
    return sub(parent, "origin", xyz=xyz, rpy=rpy)


def sdf_geometry_to_urdf(src, dst):
    shape = list(src)[0]
    out = sub(dst, shape.tag)
    if shape.tag == "mesh":
        uri = shape.findtext("uri").replace(
            "model://wildthumper/", "package://basic_robot/models/wildthumper/")
        out.set("filename", uri)
        out.set("scale", shape.findtext("scale", "1 1 1"))
    elif shape.tag == "box":
        out.set("size", shape.findtext("size"))
    elif shape.tag == "cylinder":
        for key in ("radius", "length"):
            out.set(key, shape.findtext(key))
    elif shape.tag == "sphere":
        out.set("radius", shape.findtext("radius"))
    else:
        raise ValueError(f"Unsupported SDF shape {shape.tag}")


def base_urdf_link(src, robot):
    link = sub(robot, "link", name=src.get("name"))
    old = src.find("inertial")
    if old is not None:
        inert = sub(link, "inertial")
        origin(inert, *pose(old))
        sub(inert, "mass", value=old.findtext("mass"))
        sub(inert, "inertia", **{k: old.findtext("inertia/" + k)
                                 for k in ("ixx", "ixy", "ixz", "iyy", "iyz", "izz")})
    for tag in ("visual", "collision"):
        for index, item in enumerate(src.findall(tag)):
            part = sub(link, tag, name=f"{src.get('name')}_{tag}_{index}")
            origin(part, *pose(item))
            sdf_geometry_to_urdf(item.find("geometry"), sub(part, "geometry"))
            if tag == "visual":
                color = item.findtext("material/diffuse", "0.7 0.7 0.7 1")
                mat = sub(part, "material", name=f"{src.get('name')}_color_{index}")
                sub(mat, "color", rgba=color if len(color.split()) == 4 else color + " 1")
    return link


def base_urdf_joint(src, robot):
    name = src.get("name")
    typ = src.get("type")
    if name.endswith("/imu_joint"):
        name, typ = "imu_joint", "fixed"
    if name.endswith("_wheel_joint"):
        typ = "continuous"
    joint = sub(robot, "joint", name=name, type=typ)
    sub(joint, "parent", link=src.findtext("parent"))
    sub(joint, "child", link=src.findtext("child"))
    origin(joint, *pose(src))
    if typ != "fixed":
        sub(joint, "axis", xyz=src.findtext("axis/xyz", "0 0 1"))
        lim = src.find("axis/limit")
        attrs = {"effort": lim.findtext("effort", "50"),
                 "velocity": lim.findtext("velocity", "10")}
        if typ != "continuous":
            attrs.update(lower=lim.findtext("lower", "-0.5"),
                         upper=lim.findtext("upper", "0.5"))
        sub(joint, "limit", **attrs)
        dyn = src.find("axis/dynamics")
        if dyn is not None:
            sub(joint, "dynamics", damping=dyn.findtext("damping", "0"),
                friction=dyn.findtext("friction", "0"))


def load_arm():
    import xacro
    # The course xacro contains a ROS package substitution in an unused plugin.
    # Expand in a temporary directory so generation also works outside ROS.
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copy(BASIC / "models/colors.xacro", tmp / "colors.xacro")
        source = (BASIC / "models/puma_560.urdf.xacro").read_text()
        (tmp / "puma.urdf.xacro").write_text(source.replace("$(find basic_robot)", str(BASIC)))
        return ET.fromstring(xacro.process_file(str(tmp / "puma.urdf.xacro")).toxml())


def scaled_arm():
    src = load_arm()
    links = []
    joints = []
    for i in range(1, 8):
        link = copy.deepcopy(src.find(f"./link[@name='link{i}']"))
        link.set("name", f"arm_link{i}")
        for o in link.findall(".//origin"):
            if "xyz" in o.attrib:
                o.set("xyz", fmt(v * SCALE for v in numbers(o.get("xyz"))))
        for mesh in link.findall(".//mesh"):
            mesh.set("scale", fmt(v * SCALE for v in numbers(mesh.get("scale", "1 1 1"))))
        for shape in link.findall(".//geometry/*"):
            for key in ("size", "radius", "length"):
                if key in shape.attrib:
                    shape.set(key, fmt(v * SCALE for v in numbers(shape.get(key))))
        mass = link.find("inertial/mass")
        mass.set("value", f"{float(mass.get('value')) * MASS_SCALE:.10g}")
        inertia = link.find("inertial/inertia")
        for key, val in inertia.attrib.items():
            inertia.set(key, f"{float(val) * MASS_SCALE * SCALE**2:.10g}")
        if i == 6 and link.find("collision") is None:
            collision = sub(link, "collision")
            origin(collision)
            sub(sub(collision, "geometry"), "sphere", radius=f"{0.035*SCALE:.10g}")
        links.append(link)
    for i in range(1, 7):
        joint = copy.deepcopy(src.find(f"./joint[@name='j{i}']"))
        joint.find("parent").set("link", f"arm_link{i}")
        joint.find("child").set("link", f"arm_link{i+1}")
        o = joint.find("origin")
        o.set("xyz", fmt(v * SCALE for v in numbers(o.get("xyz"))))
        joint.find("limit").set("effort", "5")
        joint.find("limit").set("velocity", "1")
        joints.append(joint)
    mount = ET.Element("joint", name="arm_mount", type="fixed")
    sub(mount, "parent", link="top_chassis_link")
    sub(mount, "child", link="arm_link1")
    origin(mount, "0 0 0.0125")
    return links, [mount] + joints, src


def urdf_arm_geometry_to_sdf(geometry):
    shape = list(geometry)[0]
    out = ET.Element("geometry")
    dest = sub(out, shape.tag)
    if shape.tag == "mesh":
        sub(dest, "uri", shape.get("filename").replace("package://", "model://"))
        sub(dest, "scale", shape.get("scale", "1 1 1"))
    else:
        for key in ("size", "radius", "length"):
            if key in shape.attrib:
                sub(dest, key, shape.get(key))
    return out


def urdf_origin_to_sdf(o):
    if o is None:
        return "0 0 0 0 0 0"
    return o.get("xyz", "0 0 0") + " " + o.get("rpy", "0 0 0")


def add_arm_sdf(model, links, joints, source):
    colors = {m.get("name"): m.find("color").get("rgba")
              for m in source.findall("material") if m.find("color") is not None}
    for link in links:
        name = link.get("name")
        joint = next(j for j in joints if j.find("child").get("link") == name)
        out = sub(model, "link", name=name)
        p = sub(out, "pose", urdf_origin_to_sdf(joint.find("origin")),
                relative_to=joint.find("parent").get("link"))
        sub(out, "self_collide", "true")
        old = link.find("inertial")
        inert = sub(out, "inertial")
        sub(inert, "pose", urdf_origin_to_sdf(old.find("origin")))
        sub(inert, "mass", old.find("mass").get("value"))
        tensor = sub(inert, "inertia")
        for key, val in old.find("inertia").attrib.items():
            sub(tensor, key, val)
        for tag in ("visual", "collision"):
            for index, part in enumerate(link.findall(tag)):
                item = sub(out, tag, name=f"{name}_{tag}_{index}")
                sub(item, "pose", urdf_origin_to_sdf(part.find("origin")))
                item.append(urdf_arm_geometry_to_sdf(part.find("geometry")))
                if tag == "visual":
                    mat = part.find("material")
                    rgba = colors.get(mat.get("name"), "0.7 0.7 0.7 1") if mat is not None else "0.7 0.7 0.7 1"
                    sub(sub(item, "material"), "diffuse", rgba)
    for joint in joints:
        out = sub(model, "joint", name=joint.get("name"), type=joint.get("type"))
        sub(out, "pose", "0 0 0 0 0 0", relative_to=joint.find("child").get("link"))
        sub(out, "parent", joint.find("parent").get("link"))
        sub(out, "child", joint.find("child").get("link"))
        if joint.get("type") != "fixed":
            axis = sub(out, "axis")
            sub(axis, "xyz", joint.find("axis").get("xyz"))
            lim = sub(axis, "limit")
            for key, val in joint.find("limit").attrib.items():
                sub(lim, key, val)
            dyn = sub(axis, "dynamics")
            sub(dyn, "damping", "0.04")
            sub(dyn, "friction", "0.01")


def write_xml(root, path):
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def main():
    sdf = ET.parse(BASIC / "models/wildthumper/model.sdf").getroot()
    model = sdf.find("model")
    model.set("name", "mobile_manipulator")
    # Give the root chassis a realistic mass and box inertia.
    inert = model.find("./link[@name='base_link']/inertial")
    inert.find("mass").text = "1.6"
    for key, val in {"ixx": 0.0024, "iyy": 0.0197, "izz": 0.0212,
                     "ixy": 0, "ixz": 0, "iyz": 0}.items():
        inert.find("inertia/" + key).text = str(val)
    imu = model.find("./joint[@name='wildthumper/imu_joint']")
    imu.set("name", "imu_joint")
    imu.set("type", "fixed")
    imu.remove(imu.find("axis"))
    # Limit tire friction to a finite, moderate value for skid steering.
    for wheel in model.findall("./link"):
        if wheel.get("name").endswith("_wheel_link"):
            for ode in wheel.findall("./collision/surface/friction/ode"):
                for key, value in (("mu", "0.9"), ("mu2", "0.65")):
                    item = ode.find(key)
                    if item is not None:
                        item.text = value
    # Keep the upstream plugin wiring, with symmetric torque limits.
    for plugin in model.findall("plugin"):
        name = plugin.get("name")
        if name == "gz::sim::systems::JointStatePublisher":
            plugin.find("topic").text = "/base/joint_states"
            sub(plugin, "update_rate", "50")
            for joint in model.findall("joint"):
                if joint.get("type") in ("revolute", "continuous"):
                    sub(plugin, "joint_name", joint.get("name"))
            for name in ARM_JOINTS:
                sub(plugin, "joint_name", name)
        if name == "gz::sim::systems::OdometryPublisher":
            plugin.find("odom_frame").text = "odom"
            plugin.find("robot_base_frame").text = "base_root"
            sub(plugin, "dimensions", "3") if plugin.find("dimensions") is None else None
            sub(plugin, "odom_topic", "/base/odometry")
            sub(plugin, "tf_topic", "/base/gz_pose_unused")
        if name == "ArduPilotPlugin":
            # Plugin pose values are parsed as radians.
            for tag, value in (
                ("modelXYZToAirplaneXForwardZDown", "0 0 0 3.141592653589793 0 0"),
                ("gazeboXYZToNED", "0 0 0 3.141592653589793 0 1.570796326794897"),
            ):
                item = plugin.find(tag)
                item.attrib.clear()
                item.text = value
            for control in plugin.findall("control"):
                control.find("cmd_max").text = "1.0"
                control.find("cmd_min").text = "-1.0"
    # Build the ROS description before inserting the arm into the SDF.
    robot = ET.Element("robot", name="mobile_manipulator")
    sub(robot, "link", name="base_root")
    root_joint = sub(robot, "joint", name="base_root_joint", type="fixed")
    sub(root_joint, "parent", link="base_root")
    sub(root_joint, "child", link="base_link")
    origin(root_joint)
    for link in model.findall("link"):
        base_urdf_link(link, robot)
    for joint in model.findall("joint"):
        base_urdf_joint(joint, robot)
    links, joints, source = scaled_arm()
    declared_colors = set()
    for link in links:
        # Use shared top-level URDF materials for the arm.
        ros_link = copy.deepcopy(link)
        for mat in ros_link.findall("./visual/material"):
            name = mat.get("name")
            color = source.find(f"./material[@name='{name}']/color")
            if color is not None:
                shared_name = "puma_" + name
                mat.set("name", shared_name)
                if shared_name not in declared_colors:
                    shared = sub(robot, "material", name=shared_name)
                    shared.append(copy.deepcopy(color))
                    declared_colors.add(shared_name)
        robot.append(ros_link)
    for joint in joints:
        robot.append(copy.deepcopy(joint))
    control = sub(robot, "ros2_control", name="ArmSimSystem", type="system")
    sub(sub(control, "hardware"), "plugin", "gz_ros2_control/GazeboSimSystem")
    for name in ARM_JOINTS:
        joint = sub(control, "joint", name=name)
        sub(joint, "command_interface", name="position")
        sub(joint, "state_interface", name="position")
        sub(joint, "state_interface", name="velocity")
    add_arm_sdf(model, links, joints, source)
    plugin = sub(model, "plugin", filename="gz_ros2_control-system",
                 name="gz_ros2_control::GazeboSimROS2ControlPlugin")
    sub(plugin, "robot_param", "robot_description")
    sub(plugin, "robot_param_node", "robot_state_publisher")
    sub(plugin, "parameters", "__CONTROLLER_CONFIG__")
    write_xml(sdf, PACKAGE / "models/mobile_manipulator.sdf")
    write_xml(robot, PACKAGE / "models/mobile_manipulator.urdf")


if __name__ == "__main__":
    main()
