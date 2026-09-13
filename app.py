import json
import os
import re
from datetime import datetime

from flask import Flask, render_template, request, session
from services.audio_extractor import extract_audio
from services.transcriber import transcribe_audio
from services.summarizer import generate_quiz, summarize_text

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "video-summarizer-development-key")
HISTORY_FILE = os.path.join(app.root_path, "history.json")


@app.route("/")
def home():
    return render_template("home.html")


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            history = json.load(file)
            return history if isinstance(history, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_history(item):
    history = load_history()
    history.insert(0, item)
    write_history(history)


def write_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=2)


def extract_key_points(summary, max_points=5):
    cleaned_summary = re.sub(r"(?m)^\s*[-*]\s*", "", summary or "")
    points = re.split(r"(?<=[.!?])\s+|\n+", cleaned_summary)
    points = [point.strip() for point in points if len(point.strip()) > 15]
    return points[:max_points]


@app.route("/summarize", methods=["POST"])
def summarize():
    youtube_link = request.form.get("youtube_link")
    length = request.form.get("length", "medium")

    try:
        # 1. Download audio from YouTube
        audio_path = extract_audio(youtube_link)

        # 2. Convert audio to text using Whisper
        transcript = transcribe_audio(audio_path)

        # 3. Generate summary using Qwen
        summary = summarize_text(transcript, length)

        # Key points come from the generated video summary.
        key_points = extract_key_points(summary)

        # 5. Extract YouTube video ID
        match = re.search(
            r"(?:v=|youtu\.be/)([\w-]+)",
            youtube_link
        )

        video_id = match.group(1) if match else ""
        save_history({
            "video": youtube_link,
            "video_id": video_id,
            "transcript": transcript,
            "summary": summary,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")
        })

        return render_template(
            "summary.html",
            summary=summary,
            video_id=video_id,
            key_points=key_points
        )

    except Exception as e:
        return f"Error while generating summary: {str(e)}"

@app.route("/history")
def history():
    return render_template("history.html", history=load_history())


@app.route("/saved-notes")
def saved_notes():
    return render_template("result.html", notes=load_history())


@app.route("/settings")
def settings():
    return render_template("settings.html")

@app.route("/quiz")
def quiz():
    history = load_history()
    latest_video = history[0] if history else None
    questions = []

    if latest_video:
        questions = latest_video.get("quiz_questions", [])
        if not questions:
            questions = generate_quiz(
                latest_video.get("summary", ""),
                number_of_questions=4
            )
            latest_video["quiz_questions"] = questions
            history[0] = latest_video
            write_history(history)

    session["quiz_questions"] = questions
    indexed_quiz = list(enumerate(questions))
    return render_template("quiz.html", quiz=indexed_quiz)


@app.route("/submit_quiz", methods=["POST"])
def submit_quiz():
    user_answers = request.form
    questions = session.get("quiz_questions", [])
    score = 0
    results = []

    for i, q in enumerate(questions):
        user_ans = user_answers.get(f"q{i}")
        correct_ans = q["answer"]

        is_correct = user_ans == correct_ans

        if is_correct:
            score += 1

        results.append({
            "question": q["question"],
            "selected": user_ans,
            "correct": correct_ans,
            "is_correct": is_correct
        })

    total = len(questions)

    return render_template(
        "score.html",
        results=results,
        score=score,
        total=total
    )


if __name__ == "__main__":
    app.run(debug=True)