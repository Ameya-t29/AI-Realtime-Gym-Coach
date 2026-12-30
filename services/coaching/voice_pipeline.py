import time
import base64
import streamlit as st
import random
import hashlib

COACH_LINES = {
    "workout_started": [
        "Let's get to work! Brace your core and make the first rep count.",
        "Time to move! Start steady and own every rep.",
        "You showed up, now let's make it count. Begin when ready!",
        "Focus up! Smooth, controlled reps from the very start.",
        "Game on! Breathe deep and give it your best.",
        "Today's effort builds tomorrow's strength. Let's go!",
        "Lock in! Good form first, speed comes later.",
        "No shortcuts today. Every clean rep matters.",
        "You've got this! Set your stance and begin.",
        "Stronger than yesterday starts right now. Let's move!",
    ],
    "set_completed": [
        "Strong set! Shake it out and breathe.",
        "That's how it's done! Reset and get ready for more.",
        "Nice work! Take a breather and keep that form sharp.",
        "Set in the bag! You're building momentum.",
        "Brilliant effort! Keep that same energy going.",
        "One more set down. You're on a roll!",
        "Great job! Slow your breathing and refocus.",
        "Look at you go! Stay strong and stay tight.",
        "That was solid. Recover, then attack the next one.",
        "Progress made! Don't let up now.",
    ],
    "workout_completed": [
        "Workout over! Great effort today, be proud of it.",
        "That's a wrap! Cool down and drink some water.",
        "Session done! You put in the work, champion.",
        "Nicely done! Stretch it out and recover well.",
        "You finished what you started. That's real discipline!",
        "Amazing work! Rest up, you've earned it.",
        "Another session in the books. Keep showing up!",
        "Fantastic effort! Your future self will thank you.",
        "Done and dusted! Consistency is your superpower.",
        "Well fought! Refuel, rest, and come back stronger.",
    ],
}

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
        if event in COACH_LINES:
            last = st.session_state.get(f"last_line_{event}")
            text = random.choice([line for line in COACH_LINES[event] if line != last])
            st.session_state[f"last_line_{event}"] = text
        else:
            # Form corrections still come from Groq
            text = self.llm.give_feedback(event, issue)

        # Generate audio using gTTS
        voice = self.tts.speak(text)

        self.last_spoken_at = now

        return voice, text


def autoplay_audio(audio_bytes):
    if not audio_bytes:
        return

    # Support both bytes and BytesIO
    if hasattr(audio_bytes, "getvalue"):
        audio_data = audio_bytes.getvalue()
    else:
        audio_data = bytes(audio_bytes)

    # st.audio loads each new clip, and won't restart the same one on refresh
    st.audio(audio_data, format="audio/mp3", autoplay=True)