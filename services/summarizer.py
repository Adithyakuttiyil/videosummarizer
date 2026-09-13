import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import json
import re

MODEL_NAME = "Qwen/Qwen2.5-3B-Instruct"

tokenizer = None
model = None


def load_model():
    global tokenizer, model

    if model is not None:
        return

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        torch_dtype=torch.float16,
        device_map="auto"
    )


def generate_text(prompt, max_tokens=300):
    load_model()

    messages = [
        {
            "role": "system",
            "content": "You are a helpful educational AI assistant."
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        max_length=2048
    ).to(model.device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            do_sample=False
        )

    # Only decode the newly generated part
    generated_tokens = outputs[0][inputs["input_ids"].shape[1]:]

    return tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True
    ).strip()


def summarize_text(text, length="medium"):

    if length == "short":
        max_tokens = 80
    elif length == "long":
        max_tokens = 200
    else:
        max_tokens = 120

    prompt = f"""
Summarize the following video transcript.

Give a clear summary containing only the important ideas.
Do not repeat the transcript.
Do not add information that is not present in the transcript.

Transcript:
{text}

Summary:
"""

    return generate_text(prompt, max_tokens)


def generate_quiz(text, number_of_questions=4):

    prompt = f"""
Create {number_of_questions} multiple-choice quiz questions
based ONLY on the transcript below.

Return ONLY valid JSON.
Do not include markdown.
Do not include explanations outside the JSON.

Use exactly this format:

[
  {{
    "question": "Question here",
    "options": [
      "Option A",
      "Option B",
      "Option C",
      "Option D"
    ],
    "answer": "The exact correct option"
  }}
]

Rules:
- Create exactly {number_of_questions} questions.
- Each question must have exactly 4 options.
- Only ONE option must be correct.
- The answer must exactly match one of the options.
- Questions must test important information from the transcript.
- Do not make questions about information that is not in the transcript.
- Make the questions different from each other.

Transcript:
{text}
"""

    result = generate_text(prompt, max_tokens=450)

    # Extract JSON if Qwen adds extra text
    match = re.search(r"\[[\s\S]*\]", result)

    if not match:
        return []

    try:
        quiz = json.loads(match.group(0))
        return quiz
    except json.JSONDecodeError:
        return []