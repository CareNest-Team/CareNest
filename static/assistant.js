
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const chatMessages = document.getElementById("chatMessages");
const chatStatus = document.getElementById("chatStatus");
const voiceButton = document.getElementById("voiceInput");
const speakReplies = document.getElementById("speakReplies");

function addMessage(text, sender) {
    const bubble = document.createElement("div");
    bubble.className = `chat-bubble ${sender}`;
    bubble.textContent = text;
    chatMessages.appendChild(bubble);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function speak(text) {
    if (!speakReplies.checked || !("speechSynthesis" in window)) {
        return;
    }

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-IN";
    utterance.rate = 0.95;

    window.speechSynthesis.speak(utterance);
}

chatForm.addEventListener("submit", async event => {
    event.preventDefault();

    const message = chatInput.value.trim();
    if (!message) return;

    addMessage(message, "user");
    chatInput.value = "";

    chatStatus.textContent = "Aira is thinking...";

    try {
        const response = await fetch("/api/assistant", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.reply || "Request failed.");
        }

        addMessage(data.reply, "bot");
        speak(data.reply);

        chatStatus.textContent = "";

    } catch (error) {
        addMessage(error.message, "bot");
        chatStatus.textContent = "Please try again.";
    }
});

voiceButton.addEventListener("click", () => {

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        chatStatus.textContent =
            "Voice input is not supported in this browser. Please type instead.";
        return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
        chatStatus.textContent = "Aira is listening...";
    };

    recognition.onresult = event => {
        chatInput.value = event.results[0][0].transcript;
        chatStatus.textContent =
            "Aira heard you! Press Send to continue.";
    };

    recognition.onerror = () => {
        chatStatus.textContent =
            "Could not recognise your voice. Please try again.";
    };

    recognition.onend = () => {
        if (chatStatus.textContent === "Aira is listening...") {
            chatStatus.textContent = "";
        }
    };

    recognition.start();
});
