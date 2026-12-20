import time
import streamlit as st


class VoicePipeline:
    def __init__(self, llm, tts):
        self.llm = llm
        self.tts = tts
        self.last_spoken_at = 0  # used to create gap between issues

    def _find_form_issue(self, exercise, metrics):
        if "issue" in metrics:
            return metrics["issue"]

        if exercise == "Squats":  # take these 2 neg metrics
            depth = metrics.get("depth_status", "")
            back_angle = metrics.get("back_angle", 180)

            if depth == "TOO HIGH":
                return "The user's squat is not deep enough - knees are not bending sufficiently"

            # Check torso forward lean during Squats
            if isinstance(back_angle, (int, float)) and back_angle < 130:
                return "The user is leaning too far forward during the squat."

        elif exercise == "Push-ups":
            alignment = metrics.get("body_alignment", "")
            hip_status = metrics.get("hip_status", "")

            # Flag overall plank misalignment
            if alignment == "Poor Form":
                return "The user's body is not straight during the push-up."

            # Flag hips dropping below plank line
            if hip_status == "SAGGING":
                return "The user's hips are sagging down during the push-up."

            # Flag hips raised too high
            if hip_status == "PIKED UP":
                return "The user's hips are too high - lower them to form a straight line."

        elif exercise == "Bicep Curls (Dumbbell)":
            swing = metrics.get("swing_status", "")
            shoulder = metrics.get("shoulder_status", "")

            # Flag torso momentum during dumbbell curls
            if swing == "SWINGING":
                return "The user is swinging their torso during the curl - keep the body steady."

            # Flag upper arm moving away from the torso
            if shoulder == "ELBOW DRIFTING":
                return "The user's elbow is drifting away from their side during the curl."

        elif exercise == "Shoulder Press":
            back_arch = metrics.get("back_arch_status", "")
            extension = metrics.get("extension_status", "")

            # Flag severe lower-back hyperextension
            if back_arch == "Excessive Arch":
                return "The user is arching their lower back excessively during the press."

            # Flag mild lower-back arch
            if back_arch == "Slight Arch":
                return "Slight back arch detected - encourage the user to brace their core."

        elif exercise == "Lunges":
            balance = metrics.get("balance_status", "")

            # Flag lateral instability during lunges
            if balance == "OFF BALANCE":
                return "The user is losing balance during the lunge - feet should be hip-width apart."

        return None
          

    
    def process_event(self, event, exercise, metrics):

        issue = self._find_form_issue(exercise, metrics)

        now = time.time()

        is_major_issue = event in {
            "workout_started",
            "set_completed",
            "workout_completed"
        }

        if not is_major_issue:
            if not issue:
                return None

            if now - self.last_spoken_at < 5:
                return None

        # Generate text using Groq
        text = self.llm.give_feedback(event, issue)

        # Generate audio using gTTS
        voice = self.tts.speak(text)

        self.last_spoken_at = now

        return voice, text


def autoplay_audio(audio_bytes):
    if not audio_bytes:
        return

    st.markdown(
        "<style>[data-testid='stAudio'] {display: none;}</style>",
        unsafe_allow_html=True
    )

    st.audio(
        audio_bytes,
        format="audio/mp3",
        autoplay=True
    )