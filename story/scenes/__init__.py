from story.scenes.awakening    import awakening_scene
from story.scenes.corridor     import corridor_scene
from story.scenes.lab_wing     import lab_wing_scene
from story.scenes.greenhouse   import greenhouse_scene
from story.scenes.control_room import control_room_scene
from story.scenes.medical_bay  import medical_bay_scene
from story.scenes.archive      import archive_scene
from story.scenes.voss_lab     import voss_lab_scene
from story.scenes.basement     import basement_scene
from story.endings import (
    ending_truth, ending_escape, ending_sacrifice, ending_become, ending_survive,
    ending_first_word,
)

SCENES = {
    "awakening":        awakening_scene,
    "corridor":         corridor_scene,
    "lab_wing":         lab_wing_scene,
    "greenhouse":       greenhouse_scene,
    "control_room":     control_room_scene,
    "medical_bay":      medical_bay_scene,
    "archive":          archive_scene,
    "voss_lab":         voss_lab_scene,
    "basement":         basement_scene,
    "ending_truth":       ending_truth,
    "ending_escape":      ending_escape,
    "ending_sacrifice":   ending_sacrifice,
    "ending_become":      ending_become,
    "ending_survive":     ending_survive,
    "ending_first_word":  ending_first_word,
}
