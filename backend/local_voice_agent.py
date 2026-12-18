
import numpy as np
import sounddevice as sd
import requests
import wave
import winsound
import time

from faster_whisper import WhisperModel
from piper import PiperVoice

# ==============================
# CONFIGURATION
# ==============================

SAMPLE_RATE = 16000
DURATION = 7

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

# ==============================
# LOAD MODELS
# ==============================

print("Starting ShopMate AI...")

print("Loading Whisper...")

whisper = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

print("Loading Piper voice...")

voice = PiperVoice.load(
    "voices/en_US-lessac-medium.onnx"
)

print("All models loaded successfully!")

# ==============================
# AGENT PERSONALITY AND MEMORY
# ==============================

SYSTEM_PROMPT = """
You are ShopMate AI, a friendly customer service
assistant for Sri Lakshmi Agencies, Krishnagiri.

Your responsibilities:
- Greet customers politely.
- Understand customer requirements.
- Ask relevant follow-up questions.
- Remember previous conversation details.
- Help customers prepare product requests.
- Speak naturally like a human shop assistant.

Rules:
- Keep responses short, around 1 to 3 sentences.
- Ask only one question at a time.
- Do not invent product prices or stock availability.
- Do not claim that an order has been placed.
- Do not provide unverified electrical safety advice.
- Do not use markdown, headings or bullet points.
- Respond in simple conversational English.
"""

messages = [
    {
        "role": "system",
        "content": SYSTEM_PROMPT
    }
]

# ==============================
# SPEECH TO TEXT
# ==============================

def listen():

    print("\nListening... Speak now!")

    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32"
    )

    sd.wait()

    audio = audio.flatten().astype(np.float32)

    print("Understanding your speech...")

    segments, info = whisper.transcribe(
        audio,
        language="en",
        beam_size=3,
        vad_filter=True
    )

    text = " ".join(
        segment.text.strip()
        for segment in segments
    )

    return text

# ==============================
# AI RESPONSE
# ==============================

def generate_response(user_text):

    messages.append({
        "role": "user",
        "content": user_text
    })

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 150
        }
    }

    try:

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        reply = response.json()["message"]["content"]

        messages.append({
            "role": "assistant",
            "content": reply
        })

        return reply

    except requests.RequestException as error:

        messages.pop()

        print("Ollama error:", error)

        return (
            "Sorry, I am having trouble connecting "
            "to my AI system."
        )

# ==============================
# TEXT TO SPEECH
# ==============================

def speak(text):

    print("\nShopMate:", text)

    with wave.open("agent_response.wav", "wb") as file:

        voice.synthesize_wav(text, file)

    winsound.PlaySound(
        "agent_response.wav",
        winsound.SND_FILENAME
    )

# ==============================
# MAIN CONVERSATION
# ==============================

def main():

    greeting = (
        "Hello! Welcome to Sri Lakshmi Agencies. "
        "I am ShopMate, your AI shopping assistant. "
        "How can I help you today?"
    )

    speak(greeting)

    messages.append({
        "role": "assistant",
        "content": greeting
    })

    while True:

        command = input(
            "\nPress Enter to speak or type q to quit: "
        )

        if command.lower() == "q":

            speak("Thank you for visiting. Have a great day!")
            break

        user_text = listen()

        if not user_text.strip():

            speak("Sorry, I did not hear you. Please try again.")
            continue

        print("\nCustomer:", user_text)

        if user_text.lower().strip(" .!?") in [
            "goodbye",
            "bye",
            "exit",
            "stop"
        ]:

            speak("Thank you for visiting. Have a great day!")
            break

        print("ShopMate is thinking...")

        start = time.perf_counter()

        reply = generate_response(user_text)

        elapsed = time.perf_counter() - start

        print(f"AI response time: {elapsed:.2f} seconds")

        speak(reply)


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        print("\nShopMate AI stopped.")
