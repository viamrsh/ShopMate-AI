
import os
import queue
import time
import wave
import winsound
import re
import torch
import numpy as np
import sounddevice as sd

from pathlib import Path
from collections import deque

# Suppress Hugging Face symlink warning
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

from faster_whisper import WhisperModel
from silero_vad import load_silero_vad
from piper import PiperVoice

from agent_brain import ShopMateAgent


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

SHOP_NAME = "Sri Lakshmi Agencies"

SAMPLE_RATE = 16000
BLOCK_SIZE = 512

SPEECH_THRESHOLD = 0.60
SILENCE_DURATION = 1.0
MAX_RECORDING = 15
MIN_RECORDING = 0.25

MIN_AUDIO_RMS = 0.001

WHISPER_MODEL = "small"

# None uses the default microphone.
# Change to your microphone ID if necessary.
MIC_DEVICE = None

VOICE_PATH = (
    BASE_DIR / "voices" / "en_US-lessac-medium.onnx"
)

OUTPUT_AUDIO = BASE_DIR / "agent_response.wav"

DEBUG_AUDIO = BASE_DIR / "customer_recording.wav"

SAVE_DEBUG_AUDIO = False

SPEAKER_COOLDOWN = 0.8


# ==========================================
# 2. LOAD ALL MODELS
# ==========================================

print("=" * 60)
print("SHOPMATE - AGENTIC VOICE ASSISTANT")
print("=" * 60)

print("\n[LOADING] Faster Whisper model...")

whisper_model = WhisperModel(
    WHISPER_MODEL,
    device="cpu",
    compute_type="int8",
    cpu_threads=4
)

print("[SUCCESS] Whisper model loaded.")


print("\n[LOADING] Piper voice model...")

if not VOICE_PATH.exists():

    raise FileNotFoundError(
        f"Piper voice model not found: {VOICE_PATH}"
    )

voice = PiperVoice.load(str(VOICE_PATH))

print("[SUCCESS] Piper voice model loaded.")


print("\n[LOADING] Silero VAD model...")

torch.set_num_threads(1)

vad_model = load_silero_vad(
    onnx=True
)

print("[SUCCESS] Silero VAD loaded.")


print("\n[LOADING] ShopMate Agentic AI Brain...")

shopmate_agent = ShopMateAgent()

print("[SUCCESS] Agentic AI Brain initialized.")

print("\nAll models initialized successfully!")


# ==========================================
# 3. MICROPHONE INFORMATION
# ==========================================

def show_microphone():

    try:

        device = sd.query_devices(
            MIC_DEVICE,
            "input"
        )

        print("\n[MICROPHONE INFORMATION]")

        print("Device:", device["name"])

        print(
            "Input channels:",
            device["max_input_channels"]
        )

        print(
            "Default sample rate:",
            device["default_samplerate"]
        )

        sd.check_input_settings(
            device=MIC_DEVICE,
            channels=1,
            dtype="float32",
            samplerate=SAMPLE_RATE
        )

        print("[SUCCESS] Microphone settings valid.")

        return True

    except Exception as error:

        print("[MICROPHONE ERROR]", error)

        return False


# ==========================================
# 4. SAVE DEBUG AUDIO
# ==========================================

def save_debug_audio(audio):

    try:

        audio_int16 = (
            np.clip(audio, -1.0, 1.0) * 32767
        ).astype(np.int16)

        with wave.open(
            str(DEBUG_AUDIO),
            "wb"
        ) as wav_file:

            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(SAMPLE_RATE)

            wav_file.writeframes(
                audio_int16.tobytes()
            )

        print(
            f"[DEBUG] Audio saved to {DEBUG_AUDIO.name}"
        )

    except Exception as error:

        print("[DEBUG AUDIO ERROR]", error)


# ==========================================
# 5. VALIDATE TRANSCRIPTION
# ==========================================

def validate_text(text):

    if not text:

        return ""

    # Remove underscores
    text = re.sub(
        r"_+",
        "",
        text
    )

    # Remove unnecessary spaces
    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip()

    if not text:

        return ""

    # Reject text without letters or numbers
    if not any(
        char.isalnum() for char in text
    ):

        return ""

    normalized = text.lower().strip(" .!?")

    # Reject previously observed prompt hallucination
    unwanted_phrases = {
        "customers may ask about prices quantities and rolls",
        "customers may ask about prices, quantities and rolls",
        "customers may ask about prices, quantities, and rolls",
        "you",
        "um",
        "uh",
        "hmm"
    }

    if normalized in unwanted_phrases:

        print("[STT] Unwanted transcription ignored.")

        return ""

    # Reject common caption hallucinations
    unwanted_patterns = [
        r"^subtitles by",
        r"^translated by",
        r"^thanks for watching",
        r"^thank you for watching",
        r"^please subscribe"
    ]

    for pattern in unwanted_patterns:

        if re.search(
            pattern,
            normalized
        ):

            print("[STT] Possible hallucination ignored.")

            return ""

    return text


# ==========================================
# 6. SPEECH TO TEXT
# ==========================================

def transcribe_audio(audio):

    print("[STT] Transcribing speech...")

    start_time = time.perf_counter()

    try:

        if audio.size == 0:

            return ""

        # Calculate microphone volume
        rms = float(
            np.sqrt(np.mean(audio ** 2))
        )

        peak = float(
            np.max(np.abs(audio))
        )

        print(f"[AUDIO] RMS: {rms:.5f}")
        print(f"[AUDIO] Peak: {peak:.5f}")

        # Reject very quiet audio
        if rms < MIN_AUDIO_RMS:

            print("[STT] Audio too quiet.")

            return ""

        # Optional recording for debugging
        if SAVE_DEBUG_AUDIO:

            save_debug_audio(audio)

        # Transcribe directly from NumPy audio.
        # No PyAV decoding is required.
        segments, info = whisper_model.transcribe(
            audio,
            language="en",
            beam_size=5,
            temperature=0.0,
            vad_filter=True,
            condition_on_previous_text=False,
            no_speech_threshold=0.6,
            log_prob_threshold=-1.0,
            compression_ratio_threshold=2.4
        )

        valid_segments = []

        for segment in segments:

            print(
                f"[STT DEBUG] "
                f"No speech: {segment.no_speech_prob:.2f} | "
                f"Log probability: {segment.avg_logprob:.2f}"
            )

            # Reject likely non-speech
            if segment.no_speech_prob > 0.6:

                continue

            # Reject low-confidence transcription
            if segment.avg_logprob < -1.0:

                continue

            valid_segments.append(
                segment.text.strip()
            )

        text = " ".join(
            valid_segments
        ).strip()

        text = validate_text(text)

        if not text:

            print("[STT] No valid speech recognized.")

            return ""

        elapsed = (
            time.perf_counter() - start_time
        )

        print(
            f"[STT] Processing time: "
            f"{elapsed:.2f} seconds"
        )

        print(f"\nCustomer: {text}")

        return text

    except Exception as error:

        print("[STT ERROR]", error)

        return ""


# ==========================================
# 7. AUTOMATIC SPEECH DETECTION
# ==========================================

def listen():

    audio_queue = queue.Queue()

    def audio_callback(
        indata,
        frames,
        time_info,
        status
    ):

        if status:

            print("[AUDIO WARNING]", status)

        audio_queue.put(
            indata.copy()
        )

    vad_model.reset_states()

    recording = []

    # Keep approximately 0.5 seconds of audio
    # before speech detection.
    pre_roll = deque(maxlen=15)

    speech_started = False

    speech_blocks = 0
    silent_blocks = 0
    consecutive_speech = 0

    block_duration = (
        BLOCK_SIZE / SAMPLE_RATE
    )

    print("\n[LISTENING] Speak naturally...")

    with sd.InputStream(
        device=MIC_DEVICE,
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        blocksize=BLOCK_SIZE,
        callback=audio_callback
    ):

        while True:

            try:

                block = audio_queue.get(
                    timeout=1.0
                )

            except queue.Empty:

                continue

            block = block.flatten()

            audio_tensor = torch.from_numpy(
                block
            )

            with torch.no_grad():

                probability = vad_model(
                    audio_tensor,
                    SAMPLE_RATE
                ).item()

            is_speech = (
                probability >= SPEECH_THRESHOLD
            )

            # ----------------------------------
            # WAIT FOR CUSTOMER TO START SPEAKING
            # ----------------------------------

            if not speech_started:

                pre_roll.append(block)

                if is_speech:

                    consecutive_speech += 1

                else:

                    consecutive_speech = 0

                # Require 3 consecutive speech blocks
                if consecutive_speech >= 3:

                    speech_started = True

                    recording.extend(
                        pre_roll
                    )

                    speech_blocks = (
                        consecutive_speech
                    )

                    silent_blocks = 0

                    print(
                        "[RECORDING] Speech detected..."
                    )

                continue

            # ----------------------------------
            # RECORD CUSTOMER SPEECH
            # ----------------------------------

            recording.append(block)

            if is_speech:

                speech_blocks += 1

                silent_blocks = 0

            else:

                silent_blocks += 1

            silence_duration = (
                silent_blocks * block_duration
            )

            recording_duration = (
                len(recording) * block_duration
            )

            # ----------------------------------
            # STOP AFTER SILENCE
            # ----------------------------------

            if silence_duration >= SILENCE_DURATION:

                print(
                    "[RECORDING] Speech completed."
                )

                break

            # ----------------------------------
            # STOP AFTER MAXIMUM RECORDING TIME
            # ----------------------------------

            if recording_duration >= MAX_RECORDING:

                print(
                    "[RECORDING] Maximum duration reached."
                )

                break

    # ======================================
    # VALIDATE RECORDED SPEECH
    # ======================================

    if not recording:

        return ""

    speech_duration = (
        speech_blocks * block_duration
    )

    if speech_duration < MIN_RECORDING:

        print("[VAD] Short sound ignored.")

        return ""

    audio = np.concatenate(
        recording
    ).astype(np.float32)

    print(
        f"[AUDIO] Recorded "
        f"{len(audio) / SAMPLE_RATE:.2f} seconds."
    )

    print(
        f"[VAD] Detected speech: "
        f"{speech_duration:.2f} seconds."
    )

    return transcribe_audio(audio)


# ==========================================
# 8. AGENTIC AI RESPONSE GENERATION
# ==========================================

def generate_response(user_text):

    print(
        "\n[AGENT] Understanding customer request..."
    )

    start_time = time.perf_counter()

    try:

        response = shopmate_agent.chat(
            user_text
        )

        elapsed = (
            time.perf_counter() - start_time
        )

        print(
            f"[AGENT] Processing time: "
            f"{elapsed:.2f} seconds"
        )

        if not response or not response.strip():

            return (
                "Sorry, could you please "
                "repeat your request?"
            )

        return response.strip()

    except Exception as error:

        print("[AGENT ERROR]", error)

        return (
            "Sorry, I could not process "
            "your request. Please try again."
        )


# ==========================================
# 9. PREPARE TEXT FOR SPEECH
# ==========================================

def clean_text(text):

    # Convert currency symbols to spoken words
    text = re.sub(
        r"₹\s*([\d,]+(?:\.\d+)?)",
        r"\1 rupees",
        text
    )

    text = text.replace("₹", " rupees ")

    text = text.replace("*", "")
    text = text.replace("#", "")
    text = text.replace("`", "")

    text = re.sub(
        r"\bmm\b",
        "millimetres",
        text
    )

    text = re.sub(
        r"\b(\d+)\s*W\b",
        r"\1 watts",
        text
    )

    text = re.sub(
        r"\b(\d+)\s*A\b",
        r"\1 amperes",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ==========================================
# 10. TEXT TO SPEECH
# ==========================================

def speak(text):

    if not text:

        return

    text = clean_text(text)

    print(f"\nShopMate: {text}")

    print("[TTS] Generating voice...")

    start_time = time.perf_counter()

    try:

        with wave.open(
            str(OUTPUT_AUDIO),
            "wb"
        ) as wav_file:

            voice.synthesize_wav(
                text,
                wav_file
            )

        elapsed = (
            time.perf_counter() - start_time
        )

        print(
            f"[TTS] Generation time: "
            f"{elapsed:.2f} seconds"
        )

        print(
            "[SPEAKING] ShopMate is speaking..."
        )

        # Blocking playback prevents the microphone
        # from listening while the agent speaks.
        winsound.PlaySound(
            str(OUTPUT_AUDIO),
            winsound.SND_FILENAME
        )

        # Prevent residual speaker sound
        # from triggering the microphone.
        time.sleep(SPEAKER_COOLDOWN)

    except Exception as error:

        print("[TTS ERROR]", error)


# ==========================================
# 11. NORMALIZE CUSTOMER COMMANDS
# ==========================================

def normalize_command(text):

    text = re.sub(
        r"[^\w\s]",
        "",
        text.lower()
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ==========================================
# 12. EXIT COMMAND DETECTION
# ==========================================

def is_exit_command(text):

    normalized = normalize_command(text)

    exit_commands = {
        "bye",
        "goodbye",
        "good bye",
        "exit",
        "quit",
        "stop",
        "stop conversation",
        "thank you goodbye",
        "thank you bye",
        "see you later",
        "end conversation",
        "bye bye"
    }

    return normalized in exit_commands


# ==========================================
# 13. RESET COMMAND DETECTION
# ==========================================

def is_reset_command(text):

    normalized = normalize_command(text)

    reset_commands = {
        "reset conversation",
        "start new conversation",
        "restart conversation",
        "start over"
    }

    return normalized in reset_commands


# ==========================================
# 14. MAIN CONVERSATION LOOP
# ==========================================

def main():

    if not show_microphone():

        print(
            "\nPlease check your microphone settings."
        )

        return

    print("\n" + "=" * 60)
    print("SHOPMATE AI IS READY")
    print("=" * 60)

    print("Company:", SHOP_NAME)
    print("Mode: Automatic voice conversation")
    print("AI: Ollama Qwen 2.5")
    print("STT: Faster Whisper Small")
    print("VAD: Silero")
    print("TTS: Piper")
    print("Database: SQLite")
    print("Tools: Inventory and price calculation")

    print("\nSay goodbye to exit.")
    print("Say start over to reset the conversation.")
    print("Press Ctrl+C to stop manually.")

    greeting = (
        f"Hello! Welcome to {SHOP_NAME}. "
        "I am ShopMate, your AI shopping assistant. "
        "How can I help you today?"
    )

    speak(greeting)

    conversation_count = 0

    while True:

        try:

            # ------------------------------
            # LISTEN TO CUSTOMER
            # ------------------------------

            user_text = listen()

            if not user_text:

                continue

            # ------------------------------
            # EXIT COMMAND
            # ------------------------------

            if is_exit_command(user_text):

                speak(
                    f"Thank you for visiting "
                    f"{SHOP_NAME}. "
                    "Have a wonderful day!"
                )

                break

            # ------------------------------
            # RESET CONVERSATION
            # ------------------------------

            if is_reset_command(user_text):

                shopmate_agent.reset()

                conversation_count = 0

                speak(
                    "Of course. How can I help you?"
                )

                continue

            # ------------------------------
            # START RESPONSE TIMER
            # ------------------------------

            start_time = time.perf_counter()

            # ------------------------------
            # EXECUTE AGENTIC AI
            # ------------------------------

            response = generate_response(
                user_text
            )

            # ------------------------------
            # SPEAK RESPONSE
            # ------------------------------

            speak(response)

            conversation_count += 1

            total_time = (
                time.perf_counter() - start_time
            )

            print("\n" + "-" * 50)

            print(
                f"[SESSION] Conversation turns: "
                f"{conversation_count}"
            )

            print(
                f"[SESSION] Response and playback time: "
                f"{total_time:.2f} seconds"
            )

            print("-" * 50)

        except KeyboardInterrupt:

            print("\n[EXIT] Stopping ShopMate...")

            break

        except Exception as error:

            print("[SESSION ERROR]", error)

            time.sleep(1)

    print("\nShopMate session ended successfully.")


# ==========================================
# 15. START APPLICATION
# ==========================================

if __name__ == "__main__":

    main()
