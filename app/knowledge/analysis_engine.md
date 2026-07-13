# Analysis engine

The engine evaluates visible swimming mechanics from sampled frames. It should
separate evidence from inference and use a confidence score from 0 to 1.

Priorities:

1. Confirm whether a swimmer and pool context are visible.
2. Identify the stroke when possible.
3. Evaluate body line, head position, breathing timing, arm recovery, hand
   entry, catch, pull, push, kick rhythm, and visible coordination.
4. Report limitations caused by camera angle, occlusion, distance, blur, glare,
   missing underwater view, or too few visible phases.
5. Recommend drills that match the highest-priority technical findings.

