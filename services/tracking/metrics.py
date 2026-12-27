import time
import streamlit as st
from services.config.workout_config import METRICS_FIELDS
from services.persistance.exercise_repository import add_exercise


def sync_metrics_update(context):
    if not context or not hasattr(context, "state") or not context.state.playing:
        return  # return when there is no state or no video is playing

    processor = getattr(context, "video_processor", None)

    if not processor:
        return

    exercise = st.session_state.get("exercise_type")

    if not exercise:
        return

    processor.set_exercise(exercise)
    latest_metrics = processor.get_latest_metrics()

    if not latest_metrics:
        return

    reps = latest_metrics.get("reps")
    st.session_state.reps = reps

    fields = METRICS_FIELDS.get(exercise)

    if not fields:
        return

    for key, default in fields.items():
        st.session_state[key] = latest_metrics.get(key, default)

    reps_per_set = st.session_state.get("reps_per_set", 0)
    target_sets = st.session_state.get("target_sets", 0)

    if reps_per_set > 0 and target_sets > 0:
        sets_completed = reps // reps_per_set  # use double division to avoid decimal eg. sets_completed = 26 // 12
# Output: 2 => 2 sets completed
        current_set_reps = reps % reps_per_set
        workout_completed = sets_completed >= target_sets  # Check whether the workout is completed

    else:
        sets_completed = 0
        current_set_reps = 0
        workout_completed = False

    # Store workout progress in Streamlit session state
    st.session_state.sets_completed = sets_completed
    st.session_state.current_set_reps = current_set_reps
    st.session_state.workout_completed = workout_completed

    last_saved_sets = st.session_state.get("last_saved_sets_completed", 0)  # Retrieve the last saved sets

    
    if target_sets > 0 and reps_per_set > 0 and sets_completed > last_saved_sets:


        newly_completed = sets_completed - last_saved_sets

        now_ts = time.time()
        started_at = st.session_state.get("set_cycle_started_at", now_ts)
        time_taken = now_ts - started_at

        user_id = st.session_state.get("user_id")

        # 1. Save workout history
        try:
            add_exercise(
                user_id,
                exercise,
                newly_completed * reps_per_set,
                newly_completed,
                time_taken
            )
            # Mark as saved immediately, so it can't be saved twice
            st.session_state.set_cycle_started_at = now_ts
            st.session_state.last_saved_sets_completed = sets_completed
        except Exception as e:
            st.error(f"Database error: {e}")

        # 2. Generate voice feedback independently
        try:
            pipeline = st.session_state.get("voice_pipeline")

            if pipeline:

                result = pipeline.process_event(
                    event="set_completed",
                    exercise=exercise,
                    metrics=latest_metrics,
                )

                if result:
                    st.session_state.audio_to_play = result[0]
                    st.session_state.coach_feedback = result[1]

            else:
                st.error("DEBUG: VoicePipeline is None")

        except Exception as e:
            st.error(f"Voice pipeline error: {e}")

        st.session_state.set_cycle_started_at = now_ts
        st.session_state.last_saved_sets_completed = sets_completed

    # Notify the user once when the entire workout target is completed
    if workout_completed and not st.session_state.get("last_notified_workout_complete", False):
        st.session_state.last_notified_workout_complete = True

        if st.session_state.get("voice_pipeline"):
            result = st.session_state.voice_pipeline.process_event(
                event="workout_completed",
                exercise=exercise,
                metrics=latest_metrics,
            )

            # Queue the generated audio and feedback text for playback
            if result:
                st.session_state.audio_to_play, st.session_state.coach_feedback = result

    # Check if a person is visible in the current frame
    pose_detected = latest_metrics.get("pose_detected", True)

    # Prompt the user to step back into frame if pose tracking is lost: pose detected => false
    if not pose_detected and st.session_state.get("voice_pipeline"):
        result = st.session_state.voice_pipeline.process_event(
            event="no_pose_detected",
            exercise=exercise,
            metrics={"issue": "No pose detected! Please step into the camera frame."},
        )

        # Store the audio and text feedback from the preceding no-pose check
        if result:
            st.session_state.audio_to_play, st.session_state.coach_feedback = result

    # Periodically evaluate the user's live posture metrics during an active set
    if st.session_state.get("voice_pipeline"):
        result = st.session_state.voice_pipeline.process_event(
            event="ongoing_form_check",
            exercise=exercise,
            metrics=latest_metrics,
        )

        if result:
            st.session_state.audio_to_play, st.session_state.coach_feedback = result