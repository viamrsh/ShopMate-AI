
import numpy as np
import sounddevice as sd
import requests
import wave
import winsound
import time
import queue

from collections import deque
from faster_whisper import WhisperModel
from piper import PiperVoice

# =====================================
# CONFIGURATION
# =====================================

SAMPLE_RATE = 16000
BLOCK_SIZE = 1600

SILENCE_THRESHOLD = 0.008
SILENCE_DURATION = 1.5
MAX_RECORDING = 15
MIN_RECORDING = 0.2

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

# =====================================
# LOAD AI MODELS
# =====================================

print("Starting ShopMate AI...")

print("Loading Whisper...")

whisper = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

print("Loading Piper...")

voice = PiperVoice.load(
    "voices/en_US-lessac-medium.onnx"
)

print("All models loaded successfully!")

# =====================================
# PERSONALITY AND MEMORY
# =====================================

SYSTEM_PROMPT = """
You are ShopMate AI, a friendly shopping assistant
for Sri Lakshmi Agencies, Krishnagiri.

Your purpose is to understand customer requirements
and help customers prepare product requests.

Rules:
- Speak naturally and politely.
- Keep responses within 1 to 3 sentences.
- Ask only one question at a time.
- Remember previous conversation details.
- Do not invent product prices or stock availability.
- Do not claim that an order has been placed.
- Do not provide unverified electrical safety advice.
- Politely redirect unrelated questions.
- Do not use markdown or bullet points.
- Respond in simple conversational English.
"""

messages = [
    {
        "role": "system",
        "content": SYSTEM_PROMPT
    }
]

# =====================================
# AUTOMATIC SPEECH DETECTION
# =====================================

def listen():

    audio_queue = queue.Queue()

    def callback(indata, frames, time_info, status):

        audio_queue.put(indata.copy())

    recording = []
    pre_roll = deque(maxlen=5)

    speech_started = False
    speech_start = 0
    last_speech = 0

    print("\n[LISTENING] You can speak now...")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        blocksize=BLOCK_SIZE,
        callback=callback
    ):

        while True:

            block = audio_queue.get()
            now = time.monotonic()

            volume = float(
                np.sqrt(np.mean(block ** 2))
            )

            if not speech_started:

                pre_roll.append(block)

                if volume > SILENCE_THRESHOLD:

                    speech_started = True
                    speech_start = now
                    last_speech = now

                    recording.extend(pre_roll)

                    print("[RECORDING] Speech detected...")

            else:

                recording.append(block)

                if volume > SILENCE_THRESHOLD:

                    last_speech = now

                if now - last_speech >= SILENCE_DURATION:

                    if last_speech - speech_start < MIN_RECORDING:
                        return ""

                    print("[PROCESSING] Speech completed.")
                    break

                if now - speech_start >= MAX_RECORDING:

                    print("[PROCESSING] Recording limit reached.")
                    break

    if not recording:
        return ""

    audio = np.concatenate(
        recording,
        axis=0
    ).flatten().astype(np.float32)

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

# =====================================
# OLLAMA AI RESPONSE
# =====================================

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
            "num_predict": 120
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

        print("AI connection error:", error)

        return "Sorry, I am having trouble connecting."

# =====================================
# TEXT TO SPEECH
# =====================================

def speak(text):

    print("\n[SPEAKING] ShopMate:", text)

    with wave.open("agent_response.wav", "wb") as file:

        voice.synthesize_wav(text, file)

    winsound.PlaySound(
        "agent_response.wav",
        winsound.SND_FILENAME
    )

    time.sleep(0.3)

# =====================================
# MAIN CONVERSATION
# =====================================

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

        user_text = listen()

        if not user_text.strip():
            continue

        print("\nCustomer:", user_text)

        if user_text.lower().strip(" .!?") in [
            "bye",
            "goodbye",
            "exit",
            "stop",
            "thank you goodbye",
            "thank you, goodbye"
        ]:

            speak(
                "Thank you for visiting "
                "Sri Lakshmi Agencies. Have a great day!"
            )

            break

        print("[THINKING] Generating response...")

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
