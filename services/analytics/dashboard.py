
import streamlit as st
import pandas as pd
import numpy as np
from datetime import date, timedelta

from services.persistence.exercise_repository import (
    get_users_exercises,
    save_weekly_prediction,
    get_user_predictions,
    evaluate_weekly_prediction,
)


def render_analytics_dashboard(user_id):

    st.title("📊 Workout Analytics Dashboard")
    st.markdown(
        "Analyze your workout performance and track your progress."
    )

    # Validate user
    if not isinstance(user_id, int) or user_id <= 0:
        st.warning("Please login to view workout analytics.")
        return

    try:
        history_rows = get_users_exercises(user_id)

        if not history_rows:
            st.info("No workout data available. Complete a workout first!")
            return

        # Convert database records into DataFrame
        df = pd.DataFrame([
            {
                "Exercise": row["exercise_name"],
                "Reps": row["reps"],
                "Sets": row["sets"],
                "Duration": row["time"],
                "Date": row["created_at"],
            }
            for row in history_rows
        ])

        # Data cleaning
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        df = df.dropna(subset=["Date"])

        for column in ["Reps", "Sets", "Duration"]:
            df[column] = pd.to_numeric(
                df[column], errors="coerce"
            ).fillna(0)

        if df.empty:
            st.info("No valid workout records available.")
            return

        df["Workout Date"] = df["Date"].dt.date

        # Date Range Filter
        st.divider()
        st.subheader("📅 Filter Workout Data")

        filter_option = st.selectbox(
            "Select Date Range",
            [
                "All Time",
                "Last 7 Days",
                "Last 30 Days",
                "Custom Date Range",
            ],
            key="analytics_date_filter",
        )

        min_date = df["Workout Date"].min()
        max_date = df["Workout Date"].max()

        if filter_option == "Last 7 Days":
            start_date = date.today() - timedelta(days=6)
            end_date = date.today()

        elif filter_option == "Last 30 Days":
            start_date = date.today() - timedelta(days=29)
            end_date = date.today()

        elif filter_option == "Custom Date Range":

            col1, col2 = st.columns(2)

            with col1:
                start_date = st.date_input(
                    "Start Date",
                    value=min_date,
                    key="analytics_start_date_v3",
                )

            with col2:
                end_date = st.date_input(
                    "End Date",
                    value=max_date,
                    key="analytics_end_date_v3",
                )

            if start_date > end_date:
                st.error("Start Date cannot be after End Date.")
                return

        else:
            start_date = min_date
            end_date = max_date

        # Apply date filter
        filtered_df = df[
            (df["Workout Date"] >= start_date)
            & (df["Workout Date"] <= end_date)
        ].copy()

        if filtered_df.empty:
            st.info("No workouts found in the selected date range.")
            return

        st.caption(
            f"Showing workout data from {start_date} to {end_date}"
        )

        # Overall KPIs
        total_workouts = len(filtered_df)
        total_reps = int(filtered_df["Reps"].sum())
        total_sets = int(filtered_df["Sets"].sum())
        total_duration = int(filtered_df["Duration"].sum())
        active_days = filtered_df["Workout Date"].nunique()
        average_reps = round(total_reps / total_workouts, 2)

        st.divider()
        st.subheader("📌 Overall Performance")

       
        col1, col2, col3 = st.columns(3)

        col1.metric("Workout Records", total_workouts)
        col2.metric("Total Reps", total_reps)
        col3.metric("Total Sets", total_sets)

        col4, col5, col6 = st.columns(3)

        col4.metric("Workout Time", f"{total_duration // 60} min")
        col5.metric("Active Days", active_days)
        col6.metric("Avg Reps / Record", average_reps)


        # Workout Consistency
        st.divider()
        st.subheader("🎯 Workout Consistency")

        date_range_days = (end_date - start_date).days + 1

        consistency = round(
            (active_days / date_range_days) * 100, 1
        )

        col1, col2 = st.columns(2)

        col1.metric("Active-Day Rate", f"{consistency}%")

        col2.metric(
            "Active Workout Days",
            f"{active_days} / {date_range_days}",
        )

        st.progress(min(consistency / 100, 1.0))

        st.caption(
            "Active-day rate = days with at least one workout "
            "divided by all calendar days in the selected date range. "
            "This is not a measure of fitness level."
        )

        # Weekly Performance Comparison
        st.divider()
        st.subheader("📊 Weekly Performance Comparison")

        latest_date = filtered_df["Workout Date"].max()

        current_week_start = (
            latest_date - timedelta(days=latest_date.weekday())
        )

        current_week_end = current_week_start + timedelta(days=6)
        previous_week_start = current_week_start - timedelta(days=7)
        previous_week_end = current_week_start - timedelta(days=1)

        # Compare complete calendar weeks using all available history
        current_week = df[
            (df["Workout Date"] >= current_week_start)
            & (df["Workout Date"] <= current_week_end)
        ]

        previous_week = df[
            (df["Workout Date"] >= previous_week_start)
            & (df["Workout Date"] <= previous_week_end)
        ]

        current_week_reps = int(current_week["Reps"].sum())
        previous_week_reps = int(previous_week["Reps"].sum())

        current_week_sets = int(current_week["Sets"].sum())
        previous_week_sets = int(previous_week["Sets"].sum())

        def calculate_change(current, previous):

            if previous == 0:
                if current == 0:
                    return "No change"
                return None

            percentage = (
                (current - previous) / previous
            ) * 100

            return f"{percentage:+.1f}% vs previous week"

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Current Week Reps",
                current_week_reps,
                delta=calculate_change(
                    current_week_reps,
                    previous_week_reps,
                ),
            )

        with col2:
            st.metric(
                "Current Week Sets",
                current_week_sets,
                delta=calculate_change(
                    current_week_sets,
                    previous_week_sets,
                ),
            )

        st.caption(
            f"Current week: {current_week_start} to {current_week_end} | "
            f"Previous week: {previous_week_start} to {previous_week_end}"
        )

        # Weekly Trends
        st.divider()
        st.subheader("📈 Weekly Workout Trends")

        weekly_df = filtered_df.copy()

        weekly_df["Week Start"] = weekly_df["Workout Date"].apply(
            lambda d: d - timedelta(days=d.weekday())
        )

        weekly_data = (
            weekly_df.groupby("Week Start")
            .agg({
                "Reps": "sum",
                "Sets": "sum",
                "Duration": "sum",
            })
            .reset_index()
            .sort_values("Week Start")
        )

        
        st.caption("Weekly Reps")

        st.bar_chart(
            weekly_data.set_index("Week Start")[["Reps"]],
            use_container_width=True
        )

        st.caption("Weekly Sets")

        st.bar_chart(
            weekly_data.set_index("Week Start")[["Sets"]],
            use_container_width=True
        )

        
        # Weekly Growth Analysis
        st.divider()
        st.subheader("📈 Weekly Growth Analysis")

        current_reps_growth = current_week_reps - previous_week_reps
        current_sets_growth = current_week_sets - previous_week_sets

        def growth_percentage(current, previous):

            if previous == 0:
                if current == 0:
                    return 0.0
                return None

            return round(
                ((current - previous) / previous) * 100, 1
            )

        reps_growth_percent = growth_percentage(
            current_week_reps,
            previous_week_reps
        )

        sets_growth_percent = growth_percentage(
            current_week_sets,
            previous_week_sets
        )

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Weekly Reps Growth",
                f"{current_reps_growth:+d} reps",
                delta=(
                    f"{reps_growth_percent:+.1f}%"
                    if reps_growth_percent is not None
                    else "No previous week data"
                ),
                delta_color="off"
            )

        with col2:
            st.metric(
                "Weekly Sets Growth",
                f"{current_sets_growth:+d} sets",
                delta=(
                    f"{sets_growth_percent:+.1f}%"
                    if sets_growth_percent is not None
                    else "No previous week data"
                ),
                delta_color="off"
            )

        weekly_growth_chart = pd.DataFrame({
            "Period": ["Previous Week", "Current Week"],
            "Reps": [previous_week_reps, current_week_reps],
            "Sets": [previous_week_sets, current_week_sets]
        })

        st.caption("Weekly Reps and Sets Comparison")

        st.bar_chart(
            weekly_growth_chart.set_index("Period")
        )

        if previous_week_reps == 0 and previous_week_sets == 0:

            st.info(
                "Previous week workout data is unavailable. "
                "Growth percentage will appear after recording "
                "workouts in both weeks."
            )

        elif current_week_reps > previous_week_reps:

            st.success("Your weekly reps have improved! Keep it up.")

        elif current_week_reps < previous_week_reps:

            st.warning(
                "Your weekly reps are lower than the previous week."
            )

        else:

            st.info(
                "Your weekly reps are unchanged compared to the previous week."
            )

        # Monthly Trends
        st.divider()
        st.subheader("📅 Monthly Workout Trends")

        monthly_df = filtered_df.copy()

        monthly_df["Month"] = (
            pd.to_datetime(monthly_df["Workout Date"])
            .dt.to_period("M")
            .astype(str)
        )

        monthly_data = (
            monthly_df.groupby("Month")
            .agg({
                "Reps": "sum",
                "Sets": "sum",
                "Duration": "sum",
            })
            .reset_index()
            .sort_values("Month")
        )

        
        st.caption("Monthly Reps")

        st.bar_chart(
            monthly_data.set_index("Month")[["Reps"]],
            use_container_width=True
        )

        st.caption("Monthly Sets")

        st.bar_chart(
            monthly_data.set_index("Month")[["Sets"]],
            use_container_width=True
        )


        # Daily Progress
        st.divider()
        st.subheader("📈 Daily Workout Progress")

        daily_data = (
            filtered_df.groupby("Workout Date")
            .agg({
                "Reps": "sum",
                "Sets": "sum",
                "Duration": "sum",
            })
            .reset_index()
            .sort_values("Workout Date")
        )

        st.line_chart(
            daily_data.set_index("Workout Date")[["Reps"]]
        )
        
        # Workout Streak Tracker
        st.divider()
        st.subheader("🔥 Workout Streak Tracker")

        streak_df = df.copy()

        streak_df["Workout Date"] = pd.to_datetime(
            streak_df["Workout Date"]
        ).dt.date

        # Use unique workout dates from complete user history
        workout_dates = sorted(
            set(streak_df["Workout Date"].tolist())
        )

        if workout_dates:

            today = date.today()
            last_workout_date = workout_dates[-1]

            # Calculate current streak
            current_streak = 0
            check_date = min(today, last_workout_date)

            workout_date_set = set(workout_dates)

            while check_date in workout_date_set:
                current_streak += 1
                check_date -= timedelta(days=1)

            # Calculate longest consecutive-day streak
            longest_streak = 0
            running_streak = 0
            previous_date = None

            for workout_date in workout_dates:

                if (
                    previous_date is not None
                    and (workout_date - previous_date).days == 1
                ):
                    running_streak += 1
                else:
                    running_streak = 1

                longest_streak = max(
                    longest_streak,
                    running_streak
                )

                previous_date = workout_date

            total_active_days = len(workout_dates)

            col1, col2 = st.columns(2)

            col1.metric(
                "Current Workout Streak",
                f"{current_streak} days"
            )

            col2.metric(
                "Longest Workout Streak",
                f"{longest_streak} days"
            )

            col3, col4 = st.columns(2)

            col3.metric(
                "Total Active Days",
                total_active_days
            )

            col4.metric(
                "Last Workout Date",
                last_workout_date.strftime("%d %b %Y")
            )

            # Workout Calendar Heatmap
            st.subheader("📅 Workout Activity Calendar")

            calendar_start = date(
                today.year, 1, 1
            )

            calendar_dates = pd.date_range(
                start=calendar_start,
                end=today,
                freq="D"
            )

            activity_data = pd.DataFrame({
                "Date": calendar_dates.date
            })

            activity_data["Workout"] = (
                activity_data["Date"]
                .isin(workout_date_set)
                .astype(int)
            )

            activity_data["Weekday"] = pd.to_datetime(
                activity_data["Date"]
            ).dt.day_name()

            activity_data["Week"] = (
                pd.to_datetime(activity_data["Date"])
                .dt.isocalendar()
                .week.astype(int)
            )

            heatmap_data = activity_data.pivot_table(
                index="Weekday",
                columns="Week",
                values="Workout",
                aggfunc="max",
                fill_value=0
            )

            weekday_order = [
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Sunday"
            ]

            heatmap_data = heatmap_data.reindex(
                weekday_order
            )

            st.caption(
                "1 = Workout recorded | 0 = No workout recorded"
            )

            st.dataframe(
                heatmap_data,
                use_container_width=True
            )

            st.caption(
                "Streaks count consecutive calendar days with at least "
                "one recorded workout. Rest days break a daily streak."
            )

        else:
            st.info("Complete a workout to start your streak!")
        
        # Monthly Goal Tracking
        st.divider()
        st.subheader("🎯 Monthly Goal Tracking")

        today = date.today()

        current_month_start = today.replace(day=1)

        next_month_start = (
            (current_month_start.replace(day=28) + timedelta(days=4))
            .replace(day=1)
        )

        current_month_end = next_month_start - timedelta(days=1)

        monthly_df = df[
            (df["Workout Date"] >= current_month_start)
            & (df["Workout Date"] <= current_month_end)
        ].copy()

        st.caption(
            f"Monthly goals for {today.strftime('%B %Y')}"
        )

        monthly_workout_target = st.number_input(
            "Monthly Workout Records Target",
            min_value=1,
            max_value=100,
            value=12,
            step=1,
            key="monthly_workout_target"
        )

        monthly_reps_target = st.number_input(
            "Monthly Reps Target",
            min_value=1,
            max_value=10000,
            value=500,
            step=50,
            key="monthly_reps_target"
        )

        completed_workouts = len(monthly_df)

        completed_reps = int(
            monthly_df["Reps"].sum()
        )

        workout_progress = min(
            completed_workouts / monthly_workout_target,
            1.0
        )

        reps_progress = min(
            completed_reps / monthly_reps_target,
            1.0
        )

        col1, col2 = st.columns(2)

        with col1:

            st.metric(
                "Completed Workout Records",
                f"{completed_workouts}/{monthly_workout_target}"
            )

            st.progress(workout_progress)

            st.caption(
                f"{workout_progress * 100:.1f}% workout target completed"
            )

        with col2:

            st.metric(
                "Completed Reps",
                f"{completed_reps}/{monthly_reps_target}"
            )

            st.progress(reps_progress)

            st.caption(
                f"{reps_progress * 100:.1f}% reps target completed"
            )

        if workout_progress >= 1 and reps_progress >= 1:

            st.success(
                "Congratulations! You achieved both monthly goals! 🎉"
            )

        elif workout_progress >= 1 or reps_progress >= 1:

            st.success(
                "Great work! You achieved one monthly goal. Keep going!"
            )

        else:

            st.info(
                "Keep recording workouts to achieve your monthly goals!"
            )

        # Personal Best Tracker
        st.divider()
        st.subheader("🏆 Personal Best Tracker")

        personal_best_df = filtered_df.copy()

        personal_best_df["Date"] = pd.to_datetime(
            personal_best_df["Date"]
        )

        personal_best = (
            personal_best_df.sort_values("Date")
            .groupby("Exercise")
            .agg(
                Best_Reps=("Reps", "max"),
                Best_Sets=("Sets", "max"),
                Best_Workout_Date=("Date", "max"),
            )
            .reset_index()
        )

        if not personal_best.empty:

            personal_best["Best Workout Date"] = (
                personal_best["Best_Workout_Date"].dt.strftime(
                    "%d %b %Y"
                )
            )

            display_best = personal_best[
                [
                    "Exercise",
                    "Best_Reps",
                    "Best_Sets",
                    "Best Workout Date",
                ]
            ].rename(
                columns={
                    "Best_Reps": "Highest Reps",
                    "Best_Sets": "Highest Sets",
                }
            )

            st.dataframe(
                display_best,
                use_container_width=True,
                hide_index=True,
            )

            best_exercise = personal_best.loc[
                personal_best["Best_Reps"].idxmax()
            ]

            col1, col2 = st.columns(2)

            col1.metric(
                "Highest Reps in One Record",
                int(best_exercise["Best_Reps"]),
            )

            col2.metric(
                "Exercise",
                best_exercise["Exercise"],
            )

            st.bar_chart(
                personal_best.set_index("Exercise")[
                    ["Best_Reps"]
                ]
            )

            st.caption(
                "Personal best is calculated from the highest reps "
                "recorded in a single workout record for each exercise."
            )

        else:
            st.info("No personal best records available.")

        # Exercise Analysis
        st.divider()
        st.subheader("💪 Exercise-wise Performance Comparison")

        exercise_data = (
            filtered_df.groupby("Exercise")
            .agg({
                "Reps": "sum",
                "Sets": "sum",
                "Duration": "sum",
            })
            .reset_index()
        )

        col1, col2 = st.columns(2)

        with col1:
            st.caption("Total Reps by Exercise")
            st.bar_chart(
                exercise_data.set_index("Exercise")[["Reps"]]
            )

        with col2:
            st.caption("Total Sets by Exercise")
            st.bar_chart(
                exercise_data.set_index("Exercise")[["Sets"]]
            )
        
        # Exercise Performance Growth Analysis
        st.divider()
        st.subheader("🚀 Exercise Performance Growth Analysis")

        growth_df = filtered_df.copy()
        growth_df["Date"] = pd.to_datetime(growth_df["Date"])

        growth_df = growth_df.sort_values("Date")

        growth_records = []

        for exercise, group in growth_df.groupby("Exercise"):

            group = group.sort_values("Date")

            first_reps = int(group.iloc[0]["Reps"])
            latest_reps = int(group.iloc[-1]["Reps"])

            if first_reps > 0:
                growth_percentage = round(
                    ((latest_reps - first_reps) / first_reps) * 100,
                    1
                )
            else:
                growth_percentage = None

            if latest_reps > first_reps:
                status = "Improved"
            elif latest_reps < first_reps:
                status = "Declined"
            else:
                status = "No Change"

            growth_records.append({
                "Exercise": exercise,
                "First Workout Reps": first_reps,
                "Latest Workout Reps": latest_reps,
                "Growth (%)": growth_percentage,
                "Status": status
            })

        growth_data = pd.DataFrame(growth_records)

        if not growth_data.empty:

            st.caption(
                "Comparison between the first and latest recorded "
                "workout for each exercise in the selected date range."
            )

            st.dataframe(
                growth_data,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("📊 First vs Latest Workout")

            comparison_chart = growth_data.set_index("Exercise")[
                ["First Workout Reps", "Latest Workout Reps"]
            ]

            st.bar_chart(comparison_chart)

            improved_count = int(
                (growth_data["Status"] == "Improved").sum()
            )

            declined_count = int(
                (growth_data["Status"] == "Declined").sum()
            )

            unchanged_count = int(
                (growth_data["Status"] == "No Change").sum()
            )

            col1, col2, col3 = st.columns(3)

            col1.metric("Improved Exercises", improved_count)
            col2.metric("Declined Exercises", declined_count)
            col3.metric("No Change", unchanged_count)

        else:
            st.info("Not enough exercise data for comparison.")

        # Workout Duration Analysis
        st.divider()
        st.subheader("⏱️ Workout Duration Analysis")

        st.bar_chart(
            daily_data.set_index("Workout Date")[["Duration"]]
        )

        # Progress Prediction
        st.divider()
        st.subheader("🔮 Workout Progress Prediction")

        if not weekly_data.empty:

            first_week = pd.Timestamp(
                weekly_data["Week Start"].min()
            )

            last_week = pd.Timestamp(
                weekly_data["Week Start"].max()
            )

            # Create continuous calendar-week timeline
            all_weeks = pd.date_range(
                start=first_week,
                end=last_week,
                freq="7D",
            )

            prediction_data = pd.DataFrame({
                "Week Start": all_weeks.date
            })

            prediction_data = prediction_data.merge(
                weekly_data[["Week Start", "Reps"]],
                on="Week Start",
                how="left",
            )

            # Missing weeks count as zero recorded reps
            prediction_data["Reps"] = (
                prediction_data["Reps"].fillna(0)
            )

            if len(prediction_data) >= 3:

                x_values = np.arange(len(prediction_data))
                y_values = prediction_data["Reps"].to_numpy()

                slope, intercept = np.polyfit(
                    x_values,
                    y_values,
                    1,
                )

                predicted_reps = (
                    slope * len(prediction_data) + intercept
                )

                predicted_reps = max(0, round(predicted_reps))

                # Save prediction for the next calendar week
                next_week_start = (
                    prediction_data["Week Start"].iloc[-1]
                    + timedelta(days=7)
                )

                if filter_option == "All Time":
                    save_weekly_prediction(
                        user_id,
                        next_week_start,
                        predicted_reps
                    )

                # Evaluate predictions for completed weeks
                if filter_option == "All Time":

                    saved_predictions = get_user_predictions(user_id)

                    for prediction in saved_predictions:

                        target_start = date.fromisoformat(
                            prediction["target_week_start"]
                        )

                        target_end = target_start + timedelta(days=6)

                        if (
                            prediction["actual_reps"] is None
                            and target_end < date.today()
                        ):

                            actual_reps = int(
                                df[
                                    (df["Workout Date"] >= target_start)
                                    & (df["Workout Date"] <= target_end)
                                ]["Reps"].sum()
                            )

                            evaluate_weekly_prediction(
                                user_id,
                                target_start,
                                actual_reps
                            )


                average_weekly_reps = round(
                    prediction_data["Reps"].mean(), 1
                )

                last_week_reps = int(
                    prediction_data["Reps"].iloc[-1]
                )

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Next Week Estimated Reps",
                    predicted_reps,
                )

                col2.metric(
                    "Historical Weekly Average",
                    average_weekly_reps,
                )

                col3.metric(
                    "Last Recorded Week Reps",
                    last_week_reps,
                )

                st.info(
                    "This is an approximate linear-trend estimate. "
                    "Weeks without recorded workouts are counted as zero. "
                    "It is not a guaranteed future result or a measure "
                    "of physical strength."
                )

                prediction_chart = prediction_data[
                    ["Week Start", "Reps"]
                ].copy()

                next_week_start = (
                    prediction_data["Week Start"].iloc[-1]
                    + timedelta(days=7)
                )

                prediction_chart = pd.concat(
                    [
                        prediction_chart,
                        pd.DataFrame([{
                            "Week Start": next_week_start,
                            "Reps": predicted_reps,
                        }]),
                    ],
                    ignore_index=True,
                )

                st.caption(
                    "Historical weekly reps and estimated next-week reps"
                )

                st.line_chart(
                    prediction_chart.set_index("Week Start")
                )

            else:

                st.warning(
                    "At least 3 calendar weeks of workout history "
                    "are required for a trend estimate."
                )

                st.caption(
                    "Missing weeks are included as zero-workout weeks. "
                    "Keep recording workouts to build a longer history."
                )

        else:
            st.info("No weekly workout data available for prediction.")
        
        # Prediction History and Evaluation
        st.divider()
        st.subheader("📊 Prediction History & Evaluation")

        prediction_history = get_user_predictions(user_id)

        if prediction_history:

            prediction_df = pd.DataFrame([
                dict(row) for row in prediction_history
            ])

            prediction_df["Target Week"] = prediction_df[
                "target_week_start"
            ]

            prediction_df["Evaluation Status"] = (
                prediction_df["actual_reps"].apply(
                    lambda value: (
                        "Evaluated" if pd.notna(value)
                        else "Pending"
                    )
                )
            )

            prediction_df["Prediction Error"] = (
                prediction_df["prediction_error"].apply(
                    lambda value: (
                        value if pd.notna(value) else "Pending"
                    )
                )
            )

            prediction_df["Error Percentage"] = (
                prediction_df["error_percentage"].apply(
                    lambda value: (
                        f"{value:.2f}%"
                        if pd.notna(value) else "Pending"
                    )
                )
            )

            display_predictions = prediction_df[
                [
                    "Target Week",
                    "predicted_reps",
                    "actual_reps",
                    "Prediction Error",
                    "Error Percentage",
                    "Evaluation Status",
                ]
            ].rename(
                columns={
                    "predicted_reps": "Predicted Reps",
                    "actual_reps": "Actual Reps",
                }
            )

            st.dataframe(
                display_predictions,
                use_container_width=True,
                hide_index=True,
            )

            evaluated_df = prediction_df[
                prediction_df["actual_reps"].notna()
            ].copy()

            if not evaluated_df.empty:

                st.subheader("📈 Predicted vs Actual Reps")

                comparison_df = evaluated_df[
                    [
                        "target_week_start",
                        "predicted_reps",
                        "actual_reps",
                    ]
                ].copy()

                comparison_df = comparison_df.rename(
                    columns={
                        "target_week_start": "Target Week",
                        "predicted_reps": "Predicted Reps",
                        "actual_reps": "Actual Reps",
                    }
                )

                st.line_chart(
                    comparison_df.set_index("Target Week")
                )

                mae = round(
                    evaluated_df["prediction_error"].mean(), 2
                )

                col1, col2 = st.columns(2)

                col1.metric(
                    "Mean Absolute Error (MAE)",
                    mae
                )

                valid_errors = evaluated_df[
                    evaluated_df["error_percentage"].notna()
                ]

                if not valid_errors.empty:

                    mean_error = round(
                        valid_errors["error_percentage"].mean(), 2
                    )

                    col2.metric(
                        "Average Prediction Error",
                        f"{mean_error}%"
                    )

                st.caption(
                    "Lower error indicates predictions closer to "
                    "actual recorded reps. These metrics are based "
                    "only on evaluated predictions."
                )

            else:

                st.info(
                    "Predictions are saved, but no completed target "
                    "weeks have been evaluated yet."
                )

        else:

            st.info(
                "No prediction history available yet. "
                "A prediction will be saved when sufficient weekly "
                "workout history is available."
            )

        # AI Workout Performance Insights
        st.divider()
        st.subheader("🤖 AI Workout Performance Insights")

        if st.button(
            "✨ Generate AI Workout Insights",
            use_container_width=True,
            key="generate_ai_workout_insights",
        ):

            voice_pipeline = st.session_state.get("voice_pipeline")

            if (
                not voice_pipeline
                or not hasattr(voice_pipeline, "llm")
                or not hasattr(
                    voice_pipeline.llm,
                    "generate_workout_insights",
                )
            ):

                st.warning(
                    "AI Coach is not initialized. Please restart your session."
                )

            else:

                workout_summary = {
                    "total_workout_records": int(len(filtered_df)),
                    "total_reps": total_reps,
                    "total_sets": total_sets,
                    "total_duration_seconds": total_duration,
                    "active_days": int(active_days),
                    "active_day_rate_percent": consistency,
                    "average_reps_per_workout": average_reps,

                    "exercise_breakdown": (
                        filtered_df.groupby("Exercise")
                        .agg({
                            "Reps": "sum",
                            "Sets": "sum",
                            "Duration": "sum",
                        })
                        .to_dict(orient="index")
                    ),

                    "weekly_reps_history": (
                        weekly_data[
                            ["Week Start", "Reps"]
                        ].to_dict(orient="records")
                    ),

                    "date_range": f"{start_date} to {end_date}",
                }

                try:
                    with st.spinner(
                        "AI is analyzing your workout performance..."
                    ):

                        insights = (
                            voice_pipeline.llm.generate_workout_insights(
                                workout_summary
                            )
                        )

                    st.session_state["ai_workout_insights"] = {
                        "date_range": (start_date, end_date),
                        "result": insights,
                    }

                except Exception as e:
                    st.error(
                        f"Unable to generate AI insights: {e}"
                    )

        # Display saved AI insights
        saved_insights = st.session_state.get(
            "ai_workout_insights"
        )

        if saved_insights:

            if saved_insights["date_range"] == (
                start_date,
                end_date,
            ):

                st.markdown("### 🏆 Your Workout Analysis")
                st.markdown(saved_insights["result"])

            else:

                st.info(
                    "Generate new insights for the selected date range."
                )

        # Detailed Records
        st.divider()
        st.subheader("📋 Detailed Workout Records")

        display_df = filtered_df[
            ["Exercise", "Reps", "Sets", "Duration", "Workout Date"]
        ].sort_values("Workout Date", ascending=False)

        display_df = display_df.rename(
            columns={
                "Duration": "Time (sec)",
                "Workout Date": "Date",
            }
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
        )

        # CSV Export
        st.divider()
        st.subheader("📥 Export Workout Data")

        csv_data = display_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download Workout History (CSV)",
            data=csv_data,
            file_name="gym_workout_history.csv",
            mime="text/csv",
            use_container_width=True,
        )

    except Exception as e:
        st.error(f"Unable to generate analytics: {e}")


if __name__ == "__main__":
    pass
