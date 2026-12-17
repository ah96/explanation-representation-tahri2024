"""Visual and textual explanations of a robot's navigation, and how satisfied people are with them.

* ``schemes``      -- the six visualization schemes of the pilot study, the three representations of the main study
* ``layer``        -- the visual explanation: the objects around the robot, coloured by a scheme
* ``text``         -- the statements of the textual explanation
* ``narrator``     -- which statement is shown when
* ``motion``       -- whether the robot heads straight or turns, and around what
* ``world``        -- the objects, the people and the route of the robot
* ``ontology``, ``semantic_map``, ``geometry``, ``deviation`` -- what ``world`` is made of
* ``node``, ``messages`` -- the ROS 2 node, and what it publishes
* ``statistics``, ``evaluate_studies`` -- the reported numbers of the two user studies
"""
