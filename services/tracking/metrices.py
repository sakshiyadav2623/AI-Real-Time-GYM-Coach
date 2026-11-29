
import streamlit as st
import time

from services.config.workout_config import METRICS_FIELDS
from services.persistence.exercise_repository import add_exercise


def sync_metrics_update(context):

    # Check WebRTC connection
    if not context or not hasattr(context, "state") or not context.state.playing:
        return

    processor = getattr(context, "video_processor", None)

    if not processor:
        return

    exercise = st.session_state.get("exercise_type")

    if not exercise:
        return

    # Update exercise type
    processor.set_exercise(exercise)

    latest_metrics = processor.get_latest_metrics()

    if not latest_metrics:
        return

    # Get current repetitions
    reps = latest_metrics.get("reps", 0)

    if reps is None:
        reps = 0

    st.session_state.reps = reps

    # Update exercise metrics
    fields = METRICS_FIELDS.get(exercise)

    if not fields:
        return

    for key, default in fields.items():
        st.session_state[key] = latest_metrics.get(key, default)

    # Calculate completed sets
    reps_per_set = st.session_state.get("reps_per_set", 0)
    target_sets = st.session_state.get("target_sets", 0)

    if reps_per_set > 0 and target_sets > 0:
        sets_completed = reps // reps_per_set
        current_set_reps = reps % reps_per_set
        workout_completed = sets_completed >= target_sets
    else:
        sets_completed = 0
        current_set_reps = 0
        workout_completed = False

    st.session_state.sets_completed = sets_completed
    st.session_state.current_set_reps = current_set_reps
    st.session_state.workout_completed = workout_completed

    # Save completed sets only once
    last_saved_sets = st.session_state.get(
        "last_saved_sets_completed", 0
    )

    if (
        target_sets > 0
        and reps_per_set > 0
        and sets_completed > last_saved_sets
    ):

        newly_completed = sets_completed - last_saved_sets

        now_ts = time.time()

        started_at = st.session_state.get(
            "set_cycle_started_at", now_ts
        )

        time_taken = int(now_ts - started_at)

        user_id = st.session_state.get("user_id", 0)

        # Debug information
        st.write("DEBUG USER ID:", user_id)
        st.write("DEBUG USER ID TYPE:", type(user_id))
        st.write("DEBUG EXERCISE:", exercise)
        st.write("DEBUG REPS:", reps)
        st.write("DEBUG SETS COMPLETED:", sets_completed)
        st.write("DEBUG LAST SAVED:", last_saved_sets)

        # Save workout to SQLite database
        try:
            if not isinstance(user_id, int) or user_id <= 0:
                st.error("Invalid user ID. Please login again.")
                return

            add_exercise(
                user_id,
                exercise,
                newly_completed * reps_per_set,
                newly_completed,
                time_taken
            )

            st.success("Workout saved successfully!")

            # Update saved set count only after saving
            st.session_state.set_cycle_started_at = now_ts
            st.session_state.last_saved_sets_completed = sets_completed

        except Exception as e:
            st.error(f"Database save error: {e}")

        # AI voice coaching
        if st.session_state.get("voice_pipeline"):

            result = st.session_state.voice_pipeline.process_event(
                event="set_completed",
                exercise=exercise,
                metrics=latest_metrics,
            )

            if result:
                st.session_state.audio_to_play, st.session_state.coach_feedback = result

    # Workout completion notification
    if (
        workout_completed
        and not st.session_state.get(
            "last_notified_workout_complete", False
        )
    ):

        st.session_state.last_notified_workout_complete = True

        if st.session_state.get("voice_pipeline"):

            result = st.session_state.voice_pipeline.process_event(
                event="workout_completed",
                exercise=exercise,
                metrics=latest_metrics,
            )

            if result:
                st.session_state.audio_to_play, st.session_state.coach_feedback = result

    # Pose detection
    pose_detected = latest_metrics.get("pose_detected", True)

    if not pose_detected and st.session_state.get("voice_pipeline"):

        result = st.session_state.voice_pipeline.process_event(
            event="no_pose_detected",
            exercise=exercise,
            metrics={
                "issue": "No pose detected! Please step into the camera frame."
            },
        )

        if result:
            st.session_state.audio_to_play, st.session_state.coach_feedback = result

    # Ongoing form check
    if st.session_state.get("voice_pipeline"):

        result = st.session_state.voice_pipeline.process_event(
            event="ongoing_form_check",
            exercise=exercise,
            metrics=latest_metrics,
        )

        if result:
            st.session_state.audio_to_play, st.session_state.coach_feedback = result
