
import wave
import winsound
from piper import PiperVoice

print("Loading Piper voice model...")

voice = PiperVoice.load(
    "voices/en_US-lessac-medium.onnx"
)

print("Voice model loaded successfully!")

text = input("\nEnter text for ShopMate to speak: ")

if not text.strip():
    text = (
        "Hello! Welcome to Sri Lakshmi Agencies. "
        "I am ShopMate, your AI shopping assistant. "
        "How can I help you today?"
    )

print("Generating speech...")

with wave.open("response.wav", "wb") as wav_file:
    voice.synthesize_wav(text, wav_file)

print("Audio generated successfully!")

print("ShopMate is speaking...")

winsound.PlaySound(
    "response.wav",
    winsound.SND_FILENAME
)

print("\nText-to-speech test completed!")
