EVENT_TYPES = {
    "EPISODE_START", "STEP_START", "STEP_SUCCESS", "STEP_FAILURE",
    "CONTACT_START", "CONTACT_END", "GRASP_CONFIRMED", "SLIP_DETECTED",
    "BUTTON_TRIGGERED", "KNOB_TARGET_REACHED", "DOOR_OPENED", "DOOR_CLOSED",
    "PEN_CONTACT", "HUMAN_INTERVENTION", "EPISODE_END",
}
MANIFEST_FIELDS = {
    "robot_model", "software_version", "collector_git_head", "start_time", "end_time",
    "task", "operator", "topic_types", "resolved_topics", "video_encoders",
    "data_rates", "dropped_frames", "missing_streams", "clock_source",
    "validation_status",
}
VIDEO_STREAMS = ("head_front", "hand_left", "hand_right")
