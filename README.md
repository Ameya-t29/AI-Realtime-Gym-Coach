# 🏋️ AI Real-Time Gym Coach

An AI-powered gym trainer that uses real-time pose detection to track exercises, count repetitions, analyze workout form, and provide personalized voice-based coaching.

## 🌟 Overview

AI Real-Time Gym Coach brings intelligent workout assistance to your screen. Using computer vision and AI, it monitors your movements through your webcam and provides feedback to help you perform exercises correctly.

## ✨ Features

- **Real-Time Pose Detection:** Tracks body movements using MediaPipe.
- **Exercise Tracking:** Automatically counts repetitions.
- **Form Correction:** Identifies incorrect exercise movements and provides feedback.
- **AI-Powered Coaching:** Generates intelligent workout suggestions and feedback.
- **Voice Feedback:** Provides spoken coaching messages.
- **Workout Management:** Set exercise targets, reps, and sets.
- **Workout History:** Stores and tracks previous workout sessions.
- **Interactive Dashboard:** Simple and user-friendly Streamlit interface.

## 💪 Supported Exercises

- Squats
- Push-ups
- Bicep Curls
- Shoulder Press
- Lunges

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Language | Python |
| Frontend | Streamlit |
| Computer Vision | OpenCV, MediaPipe |
| AI Integration | Groq LLM |
| Voice Feedback | gTTS |
| Database | SQLite |
| Video Streaming | Streamlit-WebRTC |

## 📂 Project Structure

```text
AI-Realtime-Gym-Coach/
│
├── AI_Realtime_Gym_Coach/
│   ├── app.py
│   ├── services/
│   ├── components/
│   ├── requirements.txt
│   └── ...
│
├── Landing-Page/
│   ├── index.html
│   ├── style.css
│   ├── IMGs/
│   ├── videos/
│   └── fonts/
│
├── .gitignore
└── README.md
```

## 🚀 Live Demo

- **Landing Page:** [View Website](YOUR_NETLIFY_URL)
- **Live Application:** [Try AI Gym Coach](YOUR_STREAMLIT_URL)

## ⚙️ Installation & Setup

1. Clone the repository:

```bash
git clone https://github.com/Ameya-t29/AI-Realtime-Gym-Coach.git
cd AI-Realtime-Gym-Coach
```

2. Navigate to the main application:

```bash
cd AI_Realtime_Gym_Coach
```

3. Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Configure the required API key in Streamlit secrets.

6. Run the application:

```bash
streamlit run app.py
```

## 🔮 Future Improvements

- Support for additional exercises.
- More detailed posture and movement analysis.
- Personalized workout recommendations.
- Advanced workout analytics and progress visualization.

## 👨‍💻 Author

**Ameya Tamanekar**

- [GitHub](https://github.com/Ameya-t29)
- [LinkedIn](https://www.linkedin.com/in/ameya-tamanekar-75b815365/)

---

⭐ If you find this project interesting, consider giving it a star!
