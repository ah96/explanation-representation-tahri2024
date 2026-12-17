"""The explanations, for a robot that already navigates with Nav2.

    ros2 launch explanation_representation explanations.launch.py representation:=textual \\
        ontology:=/path/to/ontology.csv map_info:=/path/to/map_info.csv

Starts the explanation node and RViz. Without the two files the node uses those of the office.
"""

import os

from ament_index_python.packages import get_package_share_directory
from explanation_representation.schemes import BEST_SCHEME, COLOURS, PATHS, PILOT_SCHEMES, REPRESENTATIONS
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def start(context) -> list:
    def value(name: str, kind: type) -> ParameterValue:
        return ParameterValue(LaunchConfiguration(name), value_type=kind)

    sim_time = {"use_sim_time": value("use_sim_time", bool)}
    origin = [float(LaunchConfiguration(f"world_origin_{axis}").perform(context)) for axis in "xy"]
    names = ("representation", "colours", "path", "task", "ontology", "map_info", "robot_frame")
    rviz = os.path.join(get_package_share_directory("explanation_representation"), "rviz", "explanations.rviz")
    return [
        Node(package="explanation_representation", executable="explanation_node", output="screen",
             parameters=[sim_time, {"world_origin": origin}, {name: value(name, str) for name in names}]),
        Node(package="rviz2", executable="rviz2", arguments=["-d", rviz], parameters=[sim_time],
             condition=IfCondition(LaunchConfiguration("rviz"))),
    ]


def generate_launch_description() -> LaunchDescription:
    office = os.path.join(get_package_share_directory("explanation_representation"), "data", "office")
    best = PILOT_SCHEMES[BEST_SCHEME]
    return LaunchDescription([
        DeclareLaunchArgument("representation", default_value="visual_textual", choices=REPRESENTATIONS),
        DeclareLaunchArgument("colours", default_value=best.colours, choices=COLOURS),
        DeclareLaunchArgument("path", default_value=best.path, choices=PATHS),
        DeclareLaunchArgument("task", default_value="driving to the goal", description="named in the first statement"),
        DeclareLaunchArgument("ontology", default_value=os.path.join(office, "ontology.csv")),
        DeclareLaunchArgument("map_info", default_value=os.path.join(office, "map_info.csv")),
        DeclareLaunchArgument("world_origin_x", default_value="9.0",
                              description="origin of the coordinates of the ontology, in the map"),
        DeclareLaunchArgument("world_origin_y", default_value="-9.0"),
        DeclareLaunchArgument("robot_frame", default_value="base_footprint"),
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        DeclareLaunchArgument("rviz", default_value="true", description="show the explanations in RViz"),
        OpaqueFunction(function=start),
    ])
