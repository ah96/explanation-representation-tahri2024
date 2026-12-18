# explanation-representation-tahri2024

A robot that explains its navigation can show a picture, use words, or do both. I compared the three in a user study, after a pilot study on how the picture should look. People were most satisfied with pictures and words together.

This is the code for

> Amar Halilovic, Vanchha Chandrayan and Senka Krivic (2024). Exploring the Impact of Explanation Representation on User Satisfaction in Robot Navigation. International Symposium on Technological Advances in Human-Robot Interaction (TAHRI 2024), pp. 1-9. [doi:10.1145/3648536.3648537](https://doi.org/10.1145/3648536.3648537)

The videos of the two studies were made with ROS 1, `move_base` and Gazebo Classic. This repository holds the implementation for ROS 2: the explanation node, and the library and the office of the studies as simulations with a TIAGo robot, Nav2 and the current Gazebo. I use it with ROS 2 Lyrical on Ubuntu 26.04.

## Installation

With ROS 2 Lyrical installed and `rosdep` set up (`sudo rosdep init && rosdep update`, once per computer):

```bash
source /opt/ros/lyrical/setup.bash
mkdir -p ~/explanations_ws/src && cd ~/explanations_ws/src
git clone https://github.com/ah96/explanation-representation-tahri2024.git
cd ..
rosdep install --from-paths src --ignore-src -y
colcon build
source install/setup.bash
```

`rosdep` installs Nav2 (`ros-lyrical-nav2-bringup`) and Gazebo (`ros-lyrical-ros-gz-sim`, `ros-lyrical-ros-gz-bridge`).

## Running

```bash
ros2 launch explanation_representation_sim main_study.launch.py
```

Gazebo and RViz open. The robot fetches coffee. A chair is moved into its way and it takes another route, then a person steps into its way, and it stops and asks them to move. It explains all of this while it happens. The launch ends when the robot has reached its goal, after about one minute.

| Command | What it does |
|---|---|
| `ros2 launch explanation_representation_sim main_study.launch.py representation:=textual` | the office scenario of the main study, with `visual`, `textual` or `visual_textual` explanations |
| `ros2 launch explanation_representation_sim pilot_study.launch.py scenario:=1` | the library scenario of the pilot study, with one of the six visualization schemes |
| either of them with `gui:=false rviz:=false` | a run without windows |
| `ros2 launch explanation_representation explanations.launch.py` | the explanation node alone, for a robot that already uses Nav2 |
| `ros2 run explanation_representation evaluate_studies` | the results of the two studies |
| `colcon test && colcon test-result --verbose` | the tests |

All commands run in the workspace folder.

## Results of the publication

**Pilot study**, 119 participants. Each watched the six schemes and ranked them.

| Scenario | Objects around the robot | Path | Ranked best |
|---|---|---|---|
| 1 | only the cause of a deviation, in red | arrows | 6 % |
| 2 | only the cause of a deviation, in red | line | 4 % |
| 3 | red heat map | arrows | 10 % |
| 4 | red heat map | line | 20 % |
| 5 | red-yellow-green heat map | arrows | 18 % |
| 6 | red-yellow-green heat map | line | 42 % |

**Main study**, 156 participants, 52 per representation, with scenario 6 as the visual explanation. Satisfaction is the mean of nine statements, from 1 to 5.

| Representation | M | SD |
|---|---|---|
| visual | 3.953 | 0.386 |
| textual | 3.737 | 0.573 |
| visual and textual | 4.190 | 0.486 |

The representations differ, F(2, 153) = 11.231, p < .001. Visual and textual explanations together satisfy more than textual ones (p < .001) and more than visual ones (p = .038). Visual and textual explanations alone do not differ significantly (p = .064).

## What is here

```
explanation_representation/       ROS 2 package of the method: the explanation node, the study results, tests
explanation_representation_sim/   ROS 2 package of the library and the office: worlds, TIAGo, maps, Nav2 parameters, moved chairs, people
TUTORIAL.md                       the method step by step, the node, the simulation, and what changed from ROS 1
```

The answers of the participants are not in this repository, since they are personal data. The published means and standard deviations are in `explanation_representation/data/studies/`.

## Related

[personality-explanations-icsr2023](https://github.com/ah96/personality-explanations-icsr2023) uses the same library and [explanation-planning-icra2024](https://github.com/ah96/explanation-planning-icra2024) the same office. [explainable-navigation](https://github.com/ah96/explainable-navigation) holds my explanation methods for ROS 2.

## License

MIT, see [LICENSE](LICENSE). Two parts come from others under the Apache License 2.0: the description of the TIAGo in `explanation_representation_sim/models/tiago/` by PAL Robotics, with its licences in the folder, and the default Nav2 parameters that `explanation_representation_sim/config/nav2.yaml` is based on.
