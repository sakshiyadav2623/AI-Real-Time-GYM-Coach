# 🏋️ AI Real-Time Gym Coach

An AI-powered fitness application that provides real-time workout tracking, exercise analysis, and personalized coaching insights.

## 🚀 Features

- Real-time exercise tracking using computer vision.
- Pose detection and repetition counting.
- AI-powered workout coaching using Groq.
- Voice-based workout feedback.
- Workout history and progress tracking.
- Interactive Streamlit analytics dashboard.
- Weekly and monthly performance analysis.
- Personal best and workout streak tracking.
- Workout progress prediction.
- AI-generated workout performance insights.
- CSV workout history export.

## 🛠️ Tech Stack

- **Language:** Python
- **Frontend:** Streamlit
- **Computer Vision:** OpenCV, MediaPipe
- **AI Integration:** Groq API
- **Database:** SQLite
- **Data Analysis:** Pandas, NumPy
- **Real-time Communication:** Streamlit WebRTC

## 📂 Project Structure

```text
AI-REALTIME-GYMCOACH/
│
├── core/
├── detectors/
├── ml_models/
├── services/
├── static/
├── tutorial-info/
├── .streamlit/
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

## ⚙️ Installation & Setup

1. Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

2. Open the project folder:

```bash
cd AI-REALTIME-GYMCOACH
```

3. Create a virtual environment:

```bash
python -m venv .venv
```

4. Activate it:

```bash
.venv\Scripts\activate
```

5. Install dependencies:

```bash
pip install -r requirements.txt
```

6. Create a `.env` file in the project root and add your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key
```

7. Run the application:

```bash
streamlit run main.py
```

## 🔐 Security

- Keep API keys inside `.env`.
- Never upload `.env` or secret credentials to GitHub.
- Do not share private user workout data.

## 📊 Analytics

The application provides workout summaries, exercise-wise comparisons, consistency tracking, progress trends, prediction history, and AI-generated insights.

## 👩‍💻 Author

**Sakshi Yadav**

GitHub: [Your GitHub Profile](https://github.com/)

LinkedIn: [Your LinkedIn Profile](https://linkedin.com/)

## 📌 Note

This project is developed for fitness tracking and educational purposes. Workout predictions are estimates and are not guaranteed outcomes.