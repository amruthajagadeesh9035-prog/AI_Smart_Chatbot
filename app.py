
from flask import Flask, render_template, request, jsonify, session
import requests
import os
import secrets

app = Flask(__name__)

# Flask session security
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    secrets.token_hex(32)
)

# Groq cloud AI configuration
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = os.environ.get(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)


@app.route("/")
def home():
    session.setdefault("history", [])
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():

    api_key = os.environ.get("GROQ_API_KEY")

    if not api_key:
        return jsonify({
            "error": "AI service is not configured yet."
        }), 503

    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()

    if not message:
        return jsonify({
            "error": "Please enter a question."
        }), 400

    if len(message) > 2000:
        return jsonify({
            "error": "Question is too long."
        }), 400

    history = session.get("history", [])

    messages = [
        {
            "role": "system",
            "content": (
                "You are AI Smart Assistant, a helpful educational "
                "chatbot. Answer clearly using simple language. "
                "Use headings, lists and examples when useful. "
                "For programming questions, explain concepts "
                "and provide understandable code examples. "
                "If uncertain, say so."
            )
        }
    ]

    for item in history[-6:]:
        messages.append({
            "role": "user",
            "content": item["message"]
        })

        messages.append({
            "role": "assistant",
            "content": item["reply"]
        })

    messages.append({
        "role": "user",
        "content": message
    })

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "max_completion_tokens": 500
    }

    try:
        response = requests.post(
            GROQ_URL,
            headers=headers,
            json=payload,
            timeout=90
        )

        response.raise_for_status()

        result = response.json()
        reply = result["choices"][0]["message"]["content"]

        if not reply:
            raise ValueError("Empty AI response")

        history.append({
            "message": message,
            "reply": reply
        })

        session["history"] = history[-6:]

        return jsonify({
            "reply": reply
        })

    except requests.exceptions.Timeout:
        return jsonify({
            "error": "The AI service took too long. Please try again."
        }), 504

    except requests.exceptions.HTTPError as error:
        status = error.response.status_code

        print("Groq API error:", status)

        if status == 401:
            return jsonify({
                "error": "AI service authentication failed."
            }), 502

        if status == 429:
            return jsonify({
                "error": "AI service limit reached. Please try later."
            }), 429

        return jsonify({
            "error": "The AI service could not process your request."
        }), 502

    except requests.exceptions.RequestException as error:
        print("Groq connection error:", error)

        return jsonify({
            "error": "Unable to contact the AI service."
        }), 502

    except (KeyError, ValueError, IndexError):
        return jsonify({
            "error": "Unexpected response from the AI service."
        }), 502


@app.route("/api/clear", methods=["POST"])
def clear_chat():

    session["history"] = []

    return jsonify({
        "message": "Conversation cleared successfully."
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
