# explanation-representation-tahri2024: tutorial

For a reader who is new to the topic. Each section on code names its file. Files without a folder are in `explanation_representation/explanation_representation/`.

## Contents

1. The two scenarios
2. The visual explanation
3. The six visualization schemes
4. The textual explanation
5. Deviations and failures
6. The explanation node
7. The simulation
8. From ROS 1 to ROS 2
9. The user studies and the reported numbers
10. Another room or another robot
11. A tour of the code
12. Open work

## 1. The two scenarios

**The library, pilot study.** A robot fetches a book from a bookshelf. Two chairs are moved into its way, one after the other, and each time it takes another route. Four people stand in the room and one walks.

**The office, main study.** A robot fetches coffee. A chair is moved into its way, and it takes another route: a deviation. Then a person steps into its way, and it stops and asks them to move: a failure. The person leaves and the robot drives on.

## 2. The visual explanation

The visual explanation is a layer on the map, 2.4 m around the robot. This is the middle of the social zone in Hall's theory of social space, which reaches from 1.2 m to 3.6 m. `layer.py` draws it, `messages.py` turns it into messages for RViz. It has these parts:

- **Objects** are coloured by their distance to the robot, since near objects are likely to become obstacles. The object that caused a deviation or a failure is red.
- **Names** of the objects in the layer.
- **The path** in turquoise. After a deviation, the path the robot left is grey.
- **The goal** as a red arrow.
- **People** as blinking exclamation marks, red if they are nearer than 2 m, otherwise yellow.
- **Small arrows** at chairs and bins, to the sides to which they can be moved.

## 3. The six visualization schemes

A scheme combines a colouring of the objects with a drawing of the path. `schemes.py` lists them:

| Colours | Meaning |
|---|---|
| `red` | only the object that caused a deviation or a failure is coloured |
| `red_heat_map` | from a strong red near the robot to a light red at the edge of the layer |
| `red_yellow_green` | from yellow near the robot to green at the edge |

The path is a `line` or a row of `arrows`. Three colourings and two drawings give the scenarios 1 to 6 of the pilot study. Most participants preferred scenario 6, the heat map from yellow to green with a line, so the main study used it.

## 4. The textual explanation

Short statements say what the robot does, which objects are near its route, and why it behaves in a way that was not expected. `text.py` holds the sentences. In a run through the office they are, for example:

> Target: fetching coffee from the coffee machine. Route found. Through desk_2, bookshelf_1, desk_1. Heading straight. Obstruction: chair_2. Rerouting. New route found. Through bookshelf_1, plant_2, table_3. Right turn. Navigating around the bookshelf_1. Moving obstruction: human_4. Human_4, please move! Obstruction cleared. Destination reached.

Three questions have to be answered for this:

- **What does the robot do next?** `motion.py` compares the heading of the robot with the direction of its route a short way ahead. From 40 degrees on it is a turn, from 135 degrees on the robot turns around. The object on the inside of a turn is the one it drives around.
- **Which objects are named with a route?** The furniture that the route passes within 0.8 m for at least 1 m, and of these the three it passes longest, in the order in which the robot meets them (`world.py`).
- **Which statement is shown when?** `narrator.py` keeps each statement for at least 2.5 s, so that it can be read. An event is shown at once and replaces statements that are still waiting, since they are out of date. The motion of the robot is named when there is nothing else to say.

## 5. Deviations and failures

`world.py` holds what the robot knows about the room and finds the cause of an event.

- **A deviation** happens when the middle points of two global plans in a row are more than 1 m apart. The cause is the object that was moved and now lies within 0.6 m of the route the robot left. Without such an object there is nothing to explain, since the planner may also change its mind on its own.
- **A failure** happens when the navigation goal is aborted or cancelled. The cause is found in the same way, half a second later, since whatever stopped the robot may have moved only just now. Without a moved object it is the nearest one.

## 6. The explanation node

`node.py` connects the method to the robot.

| Topic | Type | What it is |
|---|---|---|
| in: `/plan` | `nav_msgs/Path` | the global plan of Nav2 |
| in: `/navigate_to_pose/_action/status` | `action_msgs/GoalStatusArray` | whether a goal is accepted, reached, aborted or cancelled |
| in: `/model_poses` | `tf2_msgs/TFMessage` | the poses of the movable objects and of the people, with their names |
| in: TF | | the pose of the robot in the map |
| out: `/explanation_layer` | `sensor_msgs/PointCloud2` | the coloured objects |
| out: `/path_markers`, `/old_path_markers`, `/goal_marker` | `visualization_msgs/MarkerArray` | the path, the one the robot left, and the goal |
| out: `/human_markers`, `/movement_arrows` | `visualization_msgs/MarkerArray` | the exclamation marks, and the sides to which objects can be moved |
| out: `/textual_explanation` | `std_msgs/String` | the textual explanation |
| out: `/textual_explanation_marker` | `visualization_msgs/MarkerArray` | the same next to the robot, for RViz |
| out: `/semantic_map`, `/semantic_labels` | `PointCloud2`, `MarkerArray` | the ontology |

| Parameter | Default | What it sets |
|---|---|---|
| `representation` | `visual_textual` | `visual`, `textual` or `visual_textual` |
| `colours`, `path` | scenario 6 | the visualization scheme |
| `task` | driving to the goal | what the first statement names as the target |
| `window` | 2.4 | half the side of the layer, in metres |
| `highlight_duration` | 14.0 | how long the cause of a deviation stays red, in seconds |
| `ontology`, `map_info` | the office | the objects of the room, and the size of the semantic map |
| `world_origin` | 9.0, -9.0 | where the origin of the ontology lies in the map |
| `robot_frame` | `base_footprint` | the frame of the robot |
| `tick_period` | 0.35 | seconds between two visual explanations |

With textual explanations only, RViz shows the grey map with all names, since the statements refer to them.

## 7. The simulation

`pilot_study.launch.py` and `main_study.launch.py` in `explanation_representation_sim` start Gazebo with the world, the TIAGo, Nav2, the explanation node and RViz, and the node `scenario`. `scenario.py` sends the goal, and moves chairs and people when the robot comes near. The positions are in `config/library/scenario.yaml` and `config/office/scenario.yaml`.

When the person steps into the way in the office, the scenario cancels the goal, as in the ROS 1 experiments. Nav2 would find a way around a single person. The person leaves after 8 s, and the goal is sent again.

Three files are generated and must not be edited by hand. Run the scripts again after a change, in the folder `explanation_representation_sim`:

```bash
python3 -m explanation_representation_sim.make_world
python3 -m explanation_representation_sim.make_tiago
```

- **The worlds** are built from the worlds of the ROS 1 experiments and the ontologies. Walls and bookshelves are copied. Most of the other furniture and the people were meshes of other authors that are not part of this repository, so simple shapes of the same size stand in their place.
- **The robot** is PAL Robotics' TIAGo with its arm tucked. Gazebo drives its wheels directly, without PAL's control software.

The map has its origin where the robot starts. A point `(x, y)` of the ontology and of the world is `(x + 9, y - 9)` in the map.

## 8. From ROS 1 to ROS 2

| In the publication | Here |
|---|---|
| ROS 1, `move_base` | ROS 2, Nav2 |
| Gazebo Classic | the current Gazebo (`gz sim`) |
| `/gazebo/model_states`, `/gazebo/set_model_state` | `/model_poses`, and the service `/world/<name>/set_pose` |
| PAL's simulation of the TIAGo | `models/tiago_gz.urdf` |

These things differ, each for a reason:

- **Textual explanations**: in the videos of the main study they were written in advance and came at fixed times. Here they follow the navigation, so that they also fit another run, another room or another robot. The wording is close to that of the videos.
- **One node**: the ROS 1 code had one node per representation and one for the pilot study. Here the parameters select them, so that the conditions differ in nothing else.
- **The walking person**: they were an actor of Gazebo Classic. Now the scenario node moves them, at the same place and speed.
- **The first chair in the library** moves when the robot is 0.85 m from the trigger point, not 0.5 m, since Nav2 passes it at about 0.7 m.
- **Controller**: Regulated Pure Pursuit, since the default controller of Nav2 cuts the corners of narrow aisles.
- **Odometry**: it is exact, so the localisation expects little noise.

## 9. The user studies and the reported numbers

In both studies, participants answered nine statements on their satisfaction, from 1 to 5. Those of the main study are:

| | Statement |
|---|---|
| Q1 | I'm able to understand the actions/behavior of the robot with the given explanation. |
| Q2 | I'm satisfied with the explanation provided. |
| Q3 | The explanation provides sufficient details of the robot's actions and behaviors. |
| Q4 | The explanation accurately describes the movement and actions of the robot. |
| Q5 | The explanation provides reliable information about the robot's actions. |
| Q6 | I could see the reasons behind choosing this method (visual or textual or visual-textual) for the explanation. |
| Q7 | The explanation describes the robot's actions/behaviors efficiently. |
| Q8 | With the explanation provided, I'm able to predict the behavior of the robot. |
| Q9 | The explanation describes the robot's actions and situation completely. |

`data/studies/` holds the published tables: the ranking and the satisfaction of the pilot study, and the size, mean and standard deviation of each group of the main study. A one-way analysis of variance and Tukey's post hoc test need no more than that. `statistics.py` computes both:

| Quantity | Reported | Computed |
|---|---|---|
| sum of squares, condition and residuals | 5.342 and 36.390 | 5.339 and 36.390 |
| F | 11.231 | 11.224 |
| visual-textual and textual | 0.453, t = 4.738, p < .001 | 0.453, t = 4.736, p < .001 |
| visual-textual and visual | 0.237, t = 2.476, p = .038 | 0.237, t = 2.478, p = .038 |
| textual and visual | -0.216, t = -2.261, p = .064 | -0.216, t = -2.258, p = .065 |

The small differences come from the means, which are published with three decimals.

The answers of the single participants are not in this repository, since they are personal data.

## 10. Another room or another robot

For a room of your own:

1. Write an ontology with the columns of `data/office/ontology.csv`, and a map geometry like `data/office/map_info.csv`.
2. Set `world_origin_x` and `world_origin_y` to the place of its origin in your map.
3. Publish the poses of the movable objects and of the people on `/model_poses`, for example from a motion capture system or a detector. The names have to be those of the ontology, and the labels of people start with `human`.
4. Start Nav2 as usual, then `explanations.launch.py` with your files.

I have run this only with the simulated TIAGo.

## 11. A tour of the code

In reading order: `schemes.py`, then the room: `ontology.py`, `semantic_map.py`, `deviation.py`, `world.py`. Then the two representations: `layer.py` for the visual one, and `motion.py`, `text.py`, `narrator.py` for the textual one. Then the robot: `messages.py`, `node.py`. `statistics.py` and `evaluate_studies.py` are for the user studies. In `explanation_representation_sim`: `scenario.py`, `launch_parts.py`, `model_poses.py`, `make_world.py`, `make_tiago.py`.

## 12. Open work

- Participants asked for all possible routes at the beginning, and for a smoother change of the colours.
- Red, yellow and green are hard to tell apart for people with a colour vision deficiency. The schemes have no alternative for them.
- The textual explanation is shown, not spoken.
