import streamlit as st
import os
import time
import pandas as pd
from services.auth.login_wall import render_login_wall
from services.state.session_defaults import initialize_session_defaults
from services.config.workout_config import EXERCISE_OPTIONS
from services.ui.style_loader import load_css, inject_local_font, inject_webrtc_styles
from services.persistance.exercise_repository import init_db
from streamlit_webrtc import webrtc_streamer, WebRtcMode
from services.vision.exercise_video_processor import VideoProcessorClass
from services.tracking.metrics import sync_metrics_update
from services.persistance.exercise_repository import get_users_exercise
from groq import Groq
from services.coaching.llm import LLMCoach
from services.coaching.tts import TextToSpeech
from services.coaching.voice_pipeline import VoicePipeline, autoplay_audio


def main():
    st.set_page_config(
        page_icon="🏋️‍♂️",
        page_title="AI Real-time GYM Trainer",
        initial_sidebar_state="expanded",
        layout="centered"
    )

    load_css(os.path.join(os.getcwd(), "static", "style.css"))
    inject_local_font(os.path.join(os.getcwd(), "static", "AdobeClean.otf"), "AdobeClean")

    init_db()

    if not render_login_wall():
        return

    initialize_session_defaults()

    
    # Initialize voice coaching pipeline
    if st.session_state.get("voice_pipeline") is None:
        try:
            api_key = os.environ.get("GROQ_API_KEY", "")

            if not api_key:
                try:
                    api_key = st.secrets.get("GROQ_API_KEY", "")
                except Exception:
                    api_key = ""

            if not api_key:
                raise ValueError("GROQ_API_KEY is missing!")

            groq_client = Groq(api_key=api_key)
            llm_coach = LLMCoach(groq_client)
            tts = TextToSpeech()

            st.session_state.voice_pipeline = VoicePipeline(
                llm_coach, tts
            )


        except Exception as e:
            st.session_state.voice_pipeline = None
            st.error(f"Voice Pipeline initialization failed: {e}")


    workout_started = st.session_state.get("workout_started", False)

    with st.sidebar:
        st.title("🏋️ Your AI Coach")

        if st.session_state.username:
            st.caption(f"👤 Logged in as: {st.session_state.username}")

        st.divider()
            
        st.subheader("Workout Plan")

        if not workout_started:
            plan_exercise = st.selectbox("Exercise", options=EXERCISE_OPTIONS, key="plan_exercise")

            plan_sets = st.number_input("Sets", min_value=0, max_value=50, key="plan_sets")

            plan_reps = st.number_input("Reps per set", min_value=0, max_value=50, key="plan_reps")

            st.markdown("")

            start_session_button = st.button("Start Workout", width="stretch", key="start_session_button")
                
            if start_session_button:
                st.session_state.exercise_type = plan_exercise
                st.session_state.target_sets = int(plan_sets)
                st.session_state.reps_per_set = int(plan_reps)
                st.session_state.reps = 0
                st.session_state.workout_started = True
                st.session_state.set_cycle_started_at = time.time()
                st.session_state.last_saved_sets_completed = 0

                # Trigger the initial voice welcome prompt if the voice pipeline is active
                if st.session_state.voice_pipeline:
                    result = st.session_state.voice_pipeline.process_event(
                        event="workout_started",
                        exercise=plan_exercise,
                        metrics={}
                    )

                    # Store generated audio bytes and feedback text to play on the next rerun
                    if result:
                        st.session_state.audio_to_play, st.session_state.coach_feedback = result

                # Reset notification trackers and refresh the Streamlit UI to start the session
                st.session_state.last_notified_sets_completed = 0
                st.session_state.last_notified_workout_complete = False
                st.rerun()

        else:
            exercise = st.session_state.get("exercise_type")
            sets = st.session_state.get("target_sets")
            reps = st.session_state.get("reps_per_set")

            st.info(f"**{exercise}** -- {sets} Sets {reps} Reps")

            end_session_button = st.button("End Workout", key="end_session_button", width="stretch")

            if end_session_button:
                st.session_state.workout_started = False

                # Trigger the closing voice prompt when the workout session finishes
                if st.session_state.voice_pipeline:
                    result = st.session_state.voice_pipeline.process_event(
                        event="workout_completed",
                        exercise=exercise,
                        metrics={}
                    )

                    # Queue the generated celebration audio and text feedback for playback
                    if result:
                        st.session_state.audio_to_play, st.session_state.coach_feedback = result

                # Refresh the UI to display and play the completion feedback
                st.rerun()

        

    st.title("AI Real-time GYM Trainer")
    st.markdown("##### Real-time pose detection with proactive AI voice coaching")

    # Play each generated audio message only once
    audio = st.session_state.pop("audio_to_play", None)

    if audio:
        autoplay_audio(audio)

    # Render the latest text feedback banner from the AI coach
    if st.session_state.get("coach_feedback"):
        st.markdown("")
        st.success(f"🤖 **Coach:** {st.session_state.coach_feedback}")  # shows the subtitle of feedback

    if not workout_started:        
        st.markdown(
            """
            <div style="
                border: 10px dashed #444;
                border-radius: 0px;
                padding: 48px 32px;
                text-align: center;
                color: #888;
                margin-top: 32px;
            ">
                <h2 style="color:#ccc; margin-bottom:8px;">👈 Set your workout plan</h2>
                <p style="font-size:1.05rem;">
                    Choose your exercise, sets and reps in the sidebar,<br>
                    then click <strong>Start Workout</strong> to activate the camera
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    else:
        context = webrtc_streamer(
            key="exercise-analysis",
            mode=WebRtcMode.SENDRECV,
            video_processor_factory=VideoProcessorClass,

            rtc_configuration={
                "iceServers": [
                    {"urls": ["stun:stun.cloudflare.com:3478"]},
                    {"urls": ["stun:stun.l.google.com:19302"]}
                ]
            },

            media_stream_constraints={
                "video": True,
                "audio": False
            },

        async_processing=True
        )

        @st.fragment(run_every=1)
        def live_workout_updates():

            if not context.state.playing:
                return

            sync_metrics_update(context)

            # Live workout progress
            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    "Reps Completed",
                    st.session_state.get("reps", 0)
                )

            with col2:
                completed = st.session_state.get("sets_completed", 0)
                target = st.session_state.get("target_sets", 0)

                st.metric(
                    "Sets Completed",
                    f"{completed}/{target}"
                )


        
        @st.fragment(run_every=1)
        def live_workout_updates():

            # Synchronize the latest video processor metrics
            if context.state.playing:
                sync_metrics_update(context)

            exercise = st.session_state.get("exercise_type", "Squats")

            # Workout progress
            st.divider()
            st.subheader("Workout Progress")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "Total Reps",
                    st.session_state.get("reps", 0)
                )

            with col2:
                current = st.session_state.get("current_set_reps", 0)
                target = st.session_state.get("reps_per_set", 0)

                st.metric(
                    "Current Set",
                    f"{current} / {target}"
                )

            with col3:
                completed = st.session_state.get("sets_completed", 0)
                target_sets = st.session_state.get("target_sets", 0)

                st.metric(
                    "Sets Completed",
                    f"{completed} / {target_sets}"
                )

            # Exercise-specific metrics
            st.divider()

            if exercise == "Squats":
                st.subheader("Squat Metrics")

                c1, c2, c3 = st.columns(3)

                c1.metric("Knee Angle", f"{st.session_state.get('knee_angle', 0)}°")
                c2.metric("Back Angle", f"{st.session_state.get('back_angle', 0)}°")
                c3.metric("Depth", st.session_state.get("depth_status", "Waiting"))

            elif exercise == "Push-ups":
                st.subheader("Push-up Metrics")

                c1, c2, c3 = st.columns(3)

                c1.metric("Elbow Angle", f"{st.session_state.get('elbow_angle', 0)}°")
                c2.metric("Body Alignment", st.session_state.get("body_alignment", "Waiting"))
                c3.metric("Hip Position", st.session_state.get("hip_status", "Waiting"))

            elif exercise == "Biceps Curls (Dumbbell)":
                st.subheader("Biceps Curl Metrics")

                c1, c2, c3 = st.columns(3)

                c1.metric("Elbow Angle", f"{st.session_state.get('elbow_angle', 0)}°")
                c2.metric("Shoulder Stability", st.session_state.get("shoulder_status", "Waiting"))
                c3.metric("Swing Detection", st.session_state.get("swing_status", "Waiting"))

            elif exercise == "Shoulder Press":
                st.subheader("Shoulder Press Metrics")

                c1, c2, c3 = st.columns(3)

                c1.metric("Elbow Angle", f"{st.session_state.get('elbow_angle', 0)}°")
                c2.metric("Arm Extension", st.session_state.get("extension_status", "Waiting"))
                c3.metric("Back Arch", st.session_state.get("back_arch_status", "Waiting"))

            elif exercise == "Lunges":
                st.subheader("Lunge Metrics")

                c1, c2, c3 = st.columns(3)

                c1.metric("Front Knee Angle", f"{st.session_state.get('front_knee_angle', 0)}°")
                c2.metric("Torso Angle", f"{st.session_state.get('torso_angle', 0)}°")
                c3.metric("Balance", st.session_state.get("balance_status", "Waiting"))

            # Play generated voice feedback
            audio = st.session_state.pop("audio_to_play", None)

            if audio:
                autoplay_audio(audio)

            if st.session_state.get("coach_feedback"):
                st.success(
                    f"🤖 Coach: {st.session_state.coach_feedback}"
                )

        # Render the fragment inside the sidebar
        with st.sidebar:
            live_workout_updates()

        if audio:
            autoplay_audio(audio)

        inject_webrtc_styles()

    st.divider()

    st.markdown("### Workout History")

    user_id = st.session_state.get("user_id", 0)  #Retrieves the logged-in user's ID.

    if isinstance(user_id, int):  # - Fetches all exercise records associated with that user.
# - Checks whether the ID is an integer.
        history_rows = get_users_exercise(user_id)

        arr = [
            {
                "Exercise": row['exercise_name'],
                "Reps": row['reps'],
                "Sets": row['sets'],
                "Time (sec)": row['time'],
                "Date": row['created_at']
            }
            for row in history_rows
        ]

        df = pd.DataFrame(arr)  # convert above array to dataframe

        if not df.empty:
            df["Date"] = pd.to_datetime(df["Date"]).dt.date
            agg_df = df.groupby(["Exercise", "Date"]).agg({  # Group workout records
                "Reps": 'sum',
                "Sets": 'sum',
                "Time (sec)": 'sum'
            }).reset_index()
            agg_df.index += 1
            st.table(agg_df, border="horizontal")
        else:
            st.info("No workout history found.")


if __name__ == "__main__":
    main()