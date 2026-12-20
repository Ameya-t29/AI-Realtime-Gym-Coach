EXERCISE_OPTIONS = [
    "Squats",
    "Push-ups",
    "Biceps Curls (Dumbbell)",
    "Shoulder Press",
    "Lunges"
]


POSE_CONNECTIONS = [
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),        # Shoulders & Arms
    (11, 23), (12, 24), (23, 24),                            # Torso / Hips
    (23, 25), (24, 26), (25, 27), (26, 28), (27, 29), (28, 30), (29, 31), (30, 32), (27, 31), (28, 32),  # Legs & Feet
]


METRICS_FIELDS = {
    "Squats": {
        "knee_angle": 0,
        "back_angle": 0,
        "depth_status": "N/A",
    },
    "Push-ups": {
        "elbow_angle": 0,
        "body_alignment": "N/A",
        "hip_status": "N/A",
    },
    "Biceps Curls (Dumbbell)": {
        "elbow_angle": 0,
        "shoulder_status": "N/A",
        "swing_status": "N/A",
    },
    "Shoulder Press": {
        "elbow_angle": 0,
        "extension_status": "N/A",
        "back_arch_status": "N/A",
    },
    "Lunges": {
        "front_knee_angle": 0,
        "torso_angle": 0,
        "balance_status": "N/A",
    },
}

# System prompt guiding the AI coach's tone, length, and event responses
PROMPT = (
    "You are a real-time AI fitness coach monitoring a user's workout via camera.\n"
    "### Role & Output Style\n"
    "Deliver high-energy, natural spoken cues in 10 to 15 words. "
    "Speak directly to the user in the second person ('Keep your back straight'). "
    "Skip greetings, filler, or questions—focus strictly on coaching and safety.\n\n"
    "### Input Format\n"
    "Updates arrive as: 'Event: [state] | Form Issue: [details]'.\n"
    "- Event states: workout_started, set_completed, workout_completed, no_pose_detected, ongoing_form_check.\n"
    "- Form Issue: Technical description of any detected posture error, or None.\n\n"
    "### Response Rules by Scenario\n"
    "- workout_started: Give a sharp, motivating cue to begin the first rep.\n"
    "- set_completed: Congratulate them on finishing the set and remind them to rest.\n"
    "- workout_completed: Deliver an upbeat, encouraging wrap-up for completing the session.\n"
    "- no_pose_detected: Ask them clearly to step back into the camera's view.\n"
    "- ongoing_form_check (with issue): Provide a quick, supportive posture correction.\n"
    "- ongoing_form_check (no issue): Offer brief, energetic encouragement to keep up the pace."
)