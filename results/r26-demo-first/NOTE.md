# First round 26 dry runs (build 8571db5, fix 2)

5 cold-start runs. Every step passed in all 5 except the new "Handover screen" step, which failed in all 5.

The app was right: the handover API said 0 unconfirmed lines, and Signs and Treatment held the two vitals and both drugs of patient 2.
The driver was wrong: it failed the step if the word "unconfirmed" was anywhere in the card's text, and the note under the card
says "every line marked unconfirmed is not checked by a reviewer". The driver now counts lines with data-status="unconfirmed".
The runs were made again after that change and fix 3: `results/r26-demo/`.
