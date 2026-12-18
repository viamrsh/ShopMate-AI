
import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write
from faster_whisper import WhisperModel

SAMPLE_RATE = 16000
DURATION = 7

print("Loading Whisper model...")

model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

print("Model loaded successfully!")

input("Press Enter to start recording...")

print("Speak now...")

audio = sd.rec(
    int(DURATION * SAMPLE_RATE),
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="float32"
)

sd.wait()

print("Recording completed!")

# Convert audio to a one-dimensional array
audio = audio.flatten().astype(np.float32)

# Save audio for testing
write("test_audio.wav", SAMPLE_RATE, audio)

print("Converting speech to text...")

# Pass audio directly instead of a WAV file
segments, info = model.transcribe(
    audio,
    language="en",
    beam_size=3,
    vad_filter=True
)

text = " ".join(
    segment.text.strip() for segment in segments
)

print("\nRecognized text:", text)
print("Detected language:", info.language)
print("\nSpeech recognition test completed!")
