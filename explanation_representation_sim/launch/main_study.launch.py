"""The office scenario of the main study, with one of the three representations.

    ros2 launch explanation_representation_sim main_study.launch.py representation:=visual_textual

The robot fetches coffee. A chair is moved into its way, then a person steps into its way and is
asked to move. The launch ends when the robot has reached its goal.
"""

from explanation_representation.schemes import REPRESENTATIONS, VISUAL_TEXTUAL
from explanation_representation_sim.launch_parts import room, window_arguments
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument("representation", default_value=VISUAL_TEXTUAL, choices=REPRESENTATIONS),
        *window_arguments(),
        *room("office", {"representation": LaunchConfiguration("representation")}),
    ])
