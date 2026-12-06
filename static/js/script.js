
const input = document.getElementById("userInput");
const messages = document.getElementById("chatMessages");
const typing = document.getElementById("typing");
const sendButton = document.getElementById("sendButton");

// Format AI responses safely
function formatMessage(text) {
    const escaped = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");

    return escaped
        .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
        .replace(/^### (.*)$/gm, "<strong>$1</strong>")
        .replace(/^## (.*)$/gm, "<strong>$1</strong>")
        .replace(/^# (.*)$/gm, "<strong>$1</strong>")
        .replace(/^\s*[-*] (.*)$/gm, "• $1")
        .replace(/\n/g, "<br>");
}

// Display messages
function addMessage(text, sender) {
    const message = document.createElement("div");

    message.classList.add("message");
    message.classList.add(
        sender === "user" ? "user-message" : "bot-message"
    );

    message.innerHTML = formatMessage(text);

    messages.appendChild(message);

    message.scrollIntoView({
        behavior: "smooth",
        block: "nearest"
    });
}

// Send message to Flask and Ollama
async function sendMessage() {
    const message = input.value.trim();

    if (!message || sendButton.disabled) {
        return;
    }

    addMessage(message, "user");

    input.value = "";
    typing.classList.remove("hidden");
    sendButton.disabled = true;

    const startTime = performance.now();

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to get response");
        }

        const elapsed = ((performance.now() - startTime) / 1000).toFixed(1);

        addMessage(data.reply, "bot");
        addMessage("Response time: " + elapsed + " seconds", "bot");

    } catch (error) {
        console.error(error);

        addMessage(
            "Sorry! Unable to get a response. " + error.message,
            "bot"
        );

    } finally {
        typing.classList.add("hidden");
        sendButton.disabled = false;
        input.focus();
    }
}

// Suggested questions
function askQuestion(question) {
    input.value = question;
    sendMessage();
}

// Clear conversation
async function clearChat() {
    try {
        const response = await fetch("/api/clear", {
            method: "POST"
        });

        if (!response.ok) {
            throw new Error("Unable to clear conversation");
        }

        messages.innerHTML = "";
        input.value = "";
        input.focus();

    } catch (error) {
        console.error(error);
        addMessage("Unable to clear conversation. Please try again.", "bot");
    }
}

// Send message using Enter key
input.addEventListener("keydown", function(event) {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
});
