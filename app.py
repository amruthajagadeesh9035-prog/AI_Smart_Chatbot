
from flask import Flask, render_template, request, jsonify, session
import requests
import os
import secrets

app = Flask(__name__)

# Session security
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    secrets.token_hex(32)
)

# Ollama configuration
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "llama3.2:3b"


@app.route("/")
def home():
    session.setdefault("history", [])
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():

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

    # Add recent conversation history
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

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "num_predict": 150,
                    "num_ctx": 1024,
                    "temperature": 0.5,
                    "num_thread": 4
                },
                "keep_alive": "10m"
            },
            timeout=180
        )

        response.raise_for_status()

        result = response.json()
        reply = result["message"]["content"]

        history.append({
            "message": message,
            "reply": reply
        })

        session["history"] = history[-6:]

        return jsonify({
            "reply": reply
        })

    except requests.exceptions.ConnectionError:
        return jsonify({
            "error": "Ollama is not running. Please start Ollama."
        }), 503

    except requests.exceptions.Timeout:
        return jsonify({
            "error": "The AI model is taking too long. Please try again."
        }), 504

    except requests.exceptions.RequestException as error:
        print("Ollama error:", error)

        return jsonify({
            "error": "Unable to contact the AI model."
        }), 500

    except (KeyError, ValueError):
        return jsonify({
            "error": "Unexpected response from the AI model."
        }), 500


@app.route("/api/clear", methods=["POST"])
def clear_chat():

    session["history"] = []

    return jsonify({
        "message": "Conversation cleared successfully."
    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
