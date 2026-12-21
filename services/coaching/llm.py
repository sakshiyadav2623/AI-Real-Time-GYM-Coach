
from services.config.workout_config import PROMPT


class LLMCoach:

    def __init__(self, groq_client):
        self.client = groq_client
        self.history = []
        self.system_prompt = PROMPT

    # -----------------------------------------
    # REAL-TIME VOICE COACHING
    # -----------------------------------------
    def give_feedback(self, event, issue):

        prompt = f"Event: {event}"

        if issue:
            prompt += f" Form Issue: {issue}"

        messages = [
            {
                "role": "system",
                "content": self.system_prompt
            },
            *self.history[-10:],
            {
                "role": "user",
                "content": prompt
            }
        ]

        response = self.client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=messages,
            temperature=0.4,
        )

        text = response.choices[0].message.content.strip()

        self.history.append(
            {
                "role": "assistant",
                "content": text
            }
        )

        return text

    # -----------------------------------------
    # AI WORKOUT PERFORMANCE INSIGHTS
    # -----------------------------------------
    def generate_workout_insights(self, workout_summary):

        prompt = f"""
You are an expert AI Fitness Data Analyst.

Your job is to analyze workout history and generate
a detailed, personalized workout performance report.

You are NOT a real-time voice coach.
Do NOT give short coaching cues.
Analyze the actual workout statistics provided below.

WORKOUT DATA:
{workout_summary}

Generate the report using these sections:

### 1. Overall Performance Summary
Explain the user's overall workout performance
using the available statistics.

### 2. Most Practiced Exercise
Identify the most frequently practiced exercise
based only on the provided data.

### 3. Workout Consistency Analysis
Analyze workout frequency, active days,
and consistency wherever data is available.

### 4. Strengths and Achievements
Highlight positive performance trends,
completed workouts, reps, and sets.

### 5. Areas That Need Improvement
Identify areas where the user can improve
based on the actual workout records.

### 6. Three Personalized Workout Recommendations
Give three practical and beginner-friendly
recommendations based on the user's history.

### 7. Motivational Message
End with a short, positive motivational message.

IMPORTANT RULES:
- Use only the workout data provided.
- Never invent statistics or workout records.
- If information is unavailable, clearly mention it.
- Keep the analysis easy to understand.
- Use headings and bullet points.
- Make recommendations practical and realistic.
- Do not provide medical diagnoses.
- Do not behave like a voice assistant.
- Generate a complete performance analysis.
"""

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a professional fitness data analyst. "
                    "You analyze workout records and generate "
                    "structured performance reports. "
                    "Always follow the requested report format. "
                    "Never replace a detailed report with a short "
                    "real-time coaching cue."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ]

        response = self.client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=messages,
            temperature=0.4,
        )

        return response.choices[0].message.content.strip()
