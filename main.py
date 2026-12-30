import streamlit as st
import html
import os
import time
import pandas as pd
import requests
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
from streamlit_webrtc.credentials import get_hf_ice_servers


def get_secret(name):
    value = os.environ.get(name, "")
    if not value:
        try:
            value = st.secrets.get(name, "")
        except Exception:
            value = ""
    return value


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_turn_servers(key_id, api_token):
    response = requests.post(
        f"https://rtc.live.cloudflare.com/v1/turn/keys/{key_id}/credentials/generate-ice-servers",
        headers={"Authorization": f"Bearer {api_token}"},
        json={"ttl": 86400},
        timeout=10,
    )
    response.raise_for_status()
    servers = response.json()["iceServers"]

    # Browsers block port 53, so drop those URLs
    for server in servers:
        server["urls"] = [u for u in server["urls"] if ":53?" not in u and not u.endswith(":53")]
    return servers


def get_ice_servers():
    stun_only = [{"urls": ["stun:stun.l.google.com:19302"]}]
    token = get_secret("HF_TOKEN")

    if not token:
        st.warning("TURN is not configured. The camera may not connect on some networks.")
        return stun_only

    try:
        server = dict(get_hf_ice_servers(token)[0])
    except Exception as e:
        st.warning(f"Could not get TURN credentials ({e}). Using STUN only.")
        return stun_only

    # Also try TCP, for Wi-Fi networks that block UDP
    server["urls"] = [
        "turn:gradio-turn.com:80",
        "turn:gradio-turn.com:80?transport=tcp",
    ]
    return [server] + stun_only


def stat_row(label, value):
    st.markdown(
        f"""
        <div style="display:flex; justify-content:space-between; align-items:center;
                    padding:6px 10px; margin-bottom:8px;
                    border:1px solid rgba(128,128,128,0.25);">
            <span style="opacity:0.7;">{html.escape(str(label))}</span>
            <span style="font-size:1.4rem;">{html.escape(str(value))}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def form_metric_rows(metrics):
    # Rep and set counters are already listed under Progress
    for key, value in metrics.items():
        words = key.lower().split("_")
        if key == "pose_detected" or any(w in ("rep", "reps", "set", "sets") for w in words):
            continue
        if isinstance(value, float):
            value = round(value)
        if "angle" in words and isinstance(value, (int, float)):
            value = f"{value}°"
        stat_row(key.replace("_", " ").title(), "N/A" if value is None else value)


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
        ice_servers = get_ice_servers()
        has_turn = any(u.startswith(("turn:", "turns:")) for s in ice_servers for u in s["urls"])
        st.caption(f"TURN active: {has_turn}")
        context = webrtc_streamer(
            key="exercise-analysis",
            mode=WebRtcMode.SENDRECV,
            video_processor_factory=VideoProcessorClass,

            rtc_configuration={"iceServers": ice_servers},
            
            media_stream_constraints={
                "video": {
                    "width": {"ideal": 480},
                    "height": {"ideal": 360},
                    "frameRate": {"ideal": 12, "max": 15},
                },
                "audio": False
            },

        async_processing=True
        )

        @st.fragment(run_every=1)
        def live_workout_updates():
            metrics = {}

            if context.state.playing:
                sync_metrics_update(context)
                processor = context.video_processor
                if processor:
                    metrics = processor.get_latest_metrics() or {}

            st.divider()
            st.subheader("Progress")
            stat_row("Total Reps", st.session_state.get("reps", 0))
            stat_row(
                "Current Set Reps",
                f"{st.session_state.get('current_set_reps', 0)} / {st.session_state.get('reps_per_set', 0)}"
            )
            stat_row(
                "Sets Completed",
                f"{st.session_state.get('sets_completed', 0)} / {st.session_state.get('target_sets', 0)}"
            )

            st.divider()
            st.subheader(f"{st.session_state.get('exercise_type', 'Exercise')} Metrics")
            if metrics:
                form_metric_rows(metrics)
            else:
                st.caption("Press START on the camera to see live metrics.")

        with st.sidebar:
            live_workout_updates()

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