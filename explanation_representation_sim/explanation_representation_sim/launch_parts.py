"""What the two launch files share: Gazebo, the TIAGo, Nav2, the explanations, and the scenario of one room."""

from __future__ import annotations

import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch.actions import (
    AppendEnvironmentVariable, DeclareLaunchArgument, EmitEvent, ExecuteProcess, IncludeLaunchDescription,
    RegisterEventHandler, SetLaunchConfiguration,
)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

SIM_TIME = {"use_sim_time": True}


def window_arguments() -> list:
    return [DeclareLaunchArgument("gui", default_value="true", description="show the window of Gazebo"),
            DeclareLaunchArgument("rviz", default_value="true", description="show the explanations in RViz")]


def room(name: str, explanations: dict[str, str]) -> list:
    """All nodes for one room. ``explanations`` are arguments of ``explanations.launch.py``."""
    share = get_package_share_directory("explanation_representation_sim")
    method = get_package_share_directory("explanation_representation")
    config = os.path.join(share, "config")
    scenario_file = os.path.join(config, name, "scenario.yaml")
    with open(scenario_file) as fh:
        spec = yaml.safe_load(fh)
    start = spec["start"]
    urdf = os.path.join(share, "models", "tiago_gz.urdf")
    with open(urdf) as fh:  # Gazebo finds the meshes by the name of their model, RViz by their path
        robot_description = fh.read().replace("model://", f"file://{share}/models/tiago/")
    scenario = Node(package="explanation_representation_sim", executable="scenario", output="screen",
                    parameters=[SIM_TIME, {"scenario_file": scenario_file}])
    return [
        # Nav2 does not always end on its own when the launch stops, so it is not waited for long
        SetLaunchConfiguration("sigterm_timeout", "3"),
        SetLaunchConfiguration("sigkill_timeout", "2"),
        AppendEnvironmentVariable("GZ_SIM_RESOURCE_PATH", os.path.join(share, "models", "tiago")),

        # the world and the robot
        ExecuteProcess(cmd=["gz", "sim", "-r", "-s", "--headless-rendering",
                            os.path.join(share, "worlds", f"{name}.sdf")], output="screen"),
        ExecuteProcess(cmd=["gz", "sim", "-g"], condition=IfCondition(LaunchConfiguration("gui"))),
        Node(package="ros_gz_sim", executable="create", output="screen",
             arguments=["-world", name, "-name", "tiago", "-file", urdf, "-x", str(start["x"]),
                        "-y", str(start["y"]), "-z", "0.0", "-Y", str(start["yaw"])]),
        Node(package="ros_gz_bridge", executable="parameter_bridge", output="screen",
             parameters=[SIM_TIME, {"config_file": os.path.join(config, name, "bridge.yaml")}]),
        Node(package="explanation_representation_sim", executable="model_poses", output="screen",
             parameters=[SIM_TIME, {"world": name}]),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[SIM_TIME, {"robot_description": robot_description}]),

        # the navigation
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(get_package_share_directory("nav2_bringup"), "launch", "bringup_launch.py")),
            launch_arguments={"use_sim_time": "true", "map": os.path.join(share, "map", name, "map.yaml"),
                              "params_file": os.path.join(config, "nav2.yaml"),
                              "use_keepout_zones": "False", "use_speed_zones": "False"}.items()),

        # the explanations and RViz
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(method, "launch", "explanations.launch.py")),
            launch_arguments={"use_sim_time": "true", "world_origin_x": str(-start["x"]),
                              "world_origin_y": str(-start["y"]), "task": spec["task"],
                              "ontology": os.path.join(method, "data", name, "ontology.csv"),
                              "map_info": os.path.join(method, "data", name, "map_info.csv"),
                              "rviz": LaunchConfiguration("rviz"), **explanations}.items()),

        scenario,
        RegisterEventHandler(OnProcessExit(target_action=scenario, on_exit=[EmitEvent(event=Shutdown())])),
    ]
