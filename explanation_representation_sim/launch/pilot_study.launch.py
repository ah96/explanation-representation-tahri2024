"""The library scenario of the pilot study, with one of the six visualization schemes.

    ros2 launch explanation_representation_sim pilot_study.launch.py scenario:=6

The robot fetches a book, and two chairs are moved into its way. The explanations are visual.
The launch ends when the robot has reached its goal.
"""

from explanation_representation.schemes import BEST_SCHEME, PILOT_SCHEMES, VISUAL
from explanation_representation_sim.launch_parts import room, window_arguments
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration


def start(context) -> list:
    scheme = PILOT_SCHEMES[int(LaunchConfiguration("scenario").perform(context))]
    return room("library", {"representation": VISUAL, "colours": scheme.colours, "path": scheme.path})


def generate_launch_description() -> LaunchDescription:
    described = ", ".join(f"{n}: {s.colours} and {s.path}" for n, s in PILOT_SCHEMES.items())
    return LaunchDescription([
        DeclareLaunchArgument("scenario", default_value=str(BEST_SCHEME), choices=[str(n) for n in PILOT_SCHEMES],
                              description=described),
        *window_arguments(),
        OpaqueFunction(function=start),
    ])
