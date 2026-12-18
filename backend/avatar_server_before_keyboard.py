
import asyncio
import threading
import time
import wave
import winsound
import numpy as np

from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

import uvicorn

from agentic_voice_agent import (
    listen,
    generate_response,
    clean_text,
    voice,
    shopmate_agent,
    is_exit_command,
    is_reset_command
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_AUDIO = BASE_DIR / "avatar_response.wav"

HOST = "127.0.0.1"
PORT = 8001

SHOP_NAME = "Sri Lakshmi Agencies"

AUDIO_INTERVAL = 0.04
SPEAKER_COOLDOWN = 0.8

ALLOWED_PORTS = {
    5173,
    5174,
    5175,
    5176
}

ALLOWED_HOSTS = {
    "localhost",
    "127.0.0.1"
}

ALLOWED_ORIGINS = [
    f"http://{host}:{port}"
    for host in ALLOWED_HOSTS
    for port in ALLOWED_PORTS
]


# ==========================================
# 2. FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="ShopMate AI Avatar Server",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==========================================
# 3. GLOBAL SESSION VARIABLES
# ==========================================

clients = set()

event_loop = None

worker_thread = None

worker_lock = threading.Lock()

stop_event = threading.Event()

current_status = "idle"


# ==========================================
# 4. SERVER STARTUP
# ==========================================

@app.on_event("startup")
async def startup_event():

    global event_loop

    event_loop = asyncio.get_running_loop()

    print("=" * 60)
    print("SHOPMATE AI AVATAR SERVER")
    print("=" * 60)

    print("[SERVER] Avatar server ready.")

    print(f"[SERVER] HTTP: http://{HOST}:{PORT}")

    print(
        f"[SERVER] WebSocket: "
        f"ws://{HOST}:{PORT}/ws/avatar"
    )

    print("[SERVER] Allowed frontend origins:")

    for origin in sorted(ALLOWED_ORIGINS):
        print(f"  - {origin}")

    print("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():

    stop_conversation()

    print("[SERVER] Avatar server shutting down.")


# ==========================================
# 5. ORIGIN VALIDATION
# ==========================================

def validate_origin(origin):

    try:

        parsed_origin = urlparse(origin)

        return (
            parsed_origin.scheme == "http"
            and parsed_origin.hostname in ALLOWED_HOSTS
            and parsed_origin.port in ALLOWED_PORTS
            and origin in ALLOWED_ORIGINS
        )

    except (ValueError, TypeError):

        return False


# ==========================================
# 6. WEBSOCKET BROADCAST
# ==========================================

async def broadcast(message):

    disconnected_clients = []

    for client in list(clients):

        try:

            await client.send_json(message)

        except Exception:

            disconnected_clients.append(client)

    for client in disconnected_clients:

        clients.discard(client)


def emit(message):

    if event_loop is None:
        return

    if event_loop.is_closed():
        return

    coroutine = broadcast(message)

    try:

        asyncio.run_coroutine_threadsafe(
            coroutine,
            event_loop
        )

    except RuntimeError:

        coroutine.close()


# ==========================================
# 7. AVATAR STATUS
# ==========================================

def set_status(status):

    global current_status

    current_status = status

    print(f"[AVATAR] {status.upper()}")

    emit({
        "type": "status",
        "status": status
    })


def send_transcript(role, text):

    emit({
        "type": "transcript",
        "role": role,
        "text": text
    })


def send_audio_level(level):

    level = float(
        np.clip(level, 0.0, 1.0)
    )

    emit({
        "type": "audio_level",
        "level": level
    })


def send_error(message):

    print(f"[ERROR] {message}")

    emit({
        "type": "error",
        "message": message
    })


def session_active():

    return (
        worker_thread is not None
        and worker_thread.is_alive()
    )


# ==========================================
# 8. GENERATE PIPER AUDIO
# ==========================================

def generate_audio(text):

    spoken_text = clean_text(text)

    if not spoken_text.strip():

        spoken_text = "How can I help you?"

    with wave.open(
        str(OUTPUT_AUDIO),
        "wb"
    ) as wav_file:

        voice.synthesize_wav(
            spoken_text,
            wav_file
        )

    return OUTPUT_AUDIO


# ==========================================
# 9. EXTRACT AUDIO AMPLITUDE
# ==========================================

def extract_audio_levels(audio_path):

    with wave.open(
        str(audio_path),
        "rb"
    ) as wav_file:

        sample_rate = wav_file.getframerate()

        channels = wav_file.getnchannels()

        sample_width = wav_file.getsampwidth()

        frame_count = wav_file.getnframes()

        raw_audio = wav_file.readframes(
            frame_count
        )

    duration = frame_count / sample_rate

    if sample_width != 2:

        raise ValueError(
            "Expected 16-bit PCM audio."
        )

    samples = np.frombuffer(
        raw_audio,
        dtype=np.int16
    ).astype(np.float32)

    samples /= 32768.0

    if channels > 1:

        samples = samples.reshape(
            -1,
            channels
        ).mean(axis=1)

    samples_per_chunk = max(
        1,
        int(sample_rate * AUDIO_INTERVAL)
    )

    levels = []

    for start in range(
        0,
        len(samples),
        samples_per_chunk
    ):

        chunk = samples[
            start:start + samples_per_chunk
        ]

        if len(chunk) == 0:
            continue

        rms = np.sqrt(
            np.mean(chunk ** 2)
        )

        levels.append(float(rms))

    if not levels:

        return [0.0], duration

    reference = np.percentile(
        levels,
        95
    )

    reference = max(
        float(reference),
        0.000001
    )

    normalized_levels = [
        float(np.clip(
            level / reference,
            0.0,
            1.0
        ))
        for level in levels
    ]

    return normalized_levels, duration


# ==========================================
# 10. SPEECH AND AVATAR SYNCHRONIZATION
# ==========================================

def speak_with_avatar(text):

    if stop_event.is_set():
        return

    send_transcript(
        "assistant",
        text
    )

    set_status("thinking")

    try:

        audio_path = generate_audio(text)

        levels, duration = extract_audio_levels(
            audio_path
        )

        if stop_event.is_set():
            return

        set_status("speaking")

        print("[AUDIO] Playback started.")

        winsound.PlaySound(
            str(audio_path),
            winsound.SND_FILENAME
            | winsound.SND_ASYNC
        )

        start_time = time.perf_counter()

        while not stop_event.is_set():

            elapsed = (
                time.perf_counter()
                - start_time
            )

            if elapsed >= duration:
                break

            index = int(
                elapsed / AUDIO_INTERVAL
            )

            index = min(
                index,
                len(levels) - 1
            )

            send_audio_level(
                levels[index]
            )

            next_update = (
                start_time
                + (index + 1) * AUDIO_INTERVAL
            )

            delay = max(
                0.001,
                next_update - time.perf_counter()
            )

            stop_event.wait(delay)

        print("[AUDIO] Playback completed.")

    except Exception as error:

        send_error(
            f"Audio playback failed: {error}"
        )

    finally:

        winsound.PlaySound(None, 0)

        send_audio_level(0.0)

    stop_event.wait(SPEAKER_COOLDOWN)


# ==========================================
# 11. CONVERSATION WORKER
# ==========================================

def conversation_worker():

    try:

        print("[SESSION] Conversation started.")

        shopmate_agent.reset()

        greeting = (
            f"Hello! Welcome to {SHOP_NAME}. "
            "I am ShopMate, your virtual shopping "
            "assistant. How can I help you today?"
        )

        speak_with_avatar(greeting)

        while not stop_event.is_set():

            set_status("listening")

            # Existing microphone and Whisper pipeline
            customer_text = listen()

            if stop_event.is_set():
                break

            if not customer_text:
                continue

            customer_text = customer_text.strip()

            if not customer_text:
                continue

            print(
                f"[CUSTOMER] {customer_text}"
            )

            send_transcript(
                "customer",
                customer_text
            )

            # ----------------------------------
            # Exit conversation
            # ----------------------------------

            if is_exit_command(customer_text):

                speak_with_avatar(
                    "Thank you for visiting "
                    f"{SHOP_NAME}. "
                    "Have a wonderful day!"
                )

                break

            # ----------------------------------
            # Reset conversation
            # ----------------------------------

            if is_reset_command(customer_text):

                shopmate_agent.reset()

                speak_with_avatar(
                    "Your conversation has been reset. "
                    "How can I help you?"
                )

                continue

            # ----------------------------------
            # Generate AI response
            # ----------------------------------

            set_status("thinking")

            response = generate_response(
                customer_text
            )

            if stop_event.is_set():
                break

            if not response:

                response = (
                    "Sorry, I could not understand "
                    "your request. Please try again."
                )

            print(f"[SHOPMATE] {response}")

            # ----------------------------------
            # Speak response
            # ----------------------------------

            speak_with_avatar(response)

    except Exception as error:

        send_error(
            f"Conversation failed: {error}"
        )

    finally:

        try:

            winsound.PlaySound(None, 0)

        except Exception:

            pass

        shopmate_agent.reset()

        send_audio_level(0.0)

        set_status("idle")

        emit({
            "type": "session",
            "active": False
        })

        print("[SESSION] Conversation ended.")


# ==========================================
# 12. START CONVERSATION
# ==========================================

def start_conversation():

    global worker_thread

    with worker_lock:

        if session_active():

            return {
                "success": False,
                "message": "Conversation already running."
            }

        stop_event.clear()

        worker_thread = threading.Thread(
            target=conversation_worker,
            daemon=True,
            name="ShopMateConversation"
        )

        worker_thread.start()

        return {
            "success": True,
            "message": "Conversation started."
        }


# ==========================================
# 13. STOP CONVERSATION
# ==========================================

def stop_conversation():

    stop_event.set()

    try:

        winsound.PlaySound(None, 0)

    except Exception:

        pass

    send_audio_level(0.0)

    print("[SESSION] Stop requested.")

    return {
        "success": True,
        "message": "Stop requested."
    }


# ==========================================
# 14. HTTP ENDPOINTS
# ==========================================

@app.get("/")
async def home():

    return {
        "success": True,
        "service": "ShopMate AI Avatar Server",
        "version": "2.0.0",
        "status": "running",
        "websocket": "/ws/avatar"
    }


@app.get("/api/health")
async def health():

    return {
        "success": True,
        "avatar_status": current_status,
        "conversation_active": session_active(),
        "connected_clients": len(clients)
    }


@app.post("/api/start")
async def api_start():

    result = start_conversation()

    if result["success"]:

        await broadcast({
            "type": "session",
            "active": True
        })

    return result


@app.post("/api/stop")
async def api_stop():

    return stop_conversation()


# ==========================================
# 15. WEBSOCKET ENDPOINT
# ==========================================

@app.websocket("/ws/avatar")
async def avatar_websocket(
    websocket: WebSocket
):

    # --------------------------------------
    # Validate frontend origin
    # --------------------------------------

    origin = websocket.headers.get(
        "origin",
        ""
    )

    print(
        f"[WEBSOCKET] Request origin: {origin}"
    )

    if not validate_origin(origin):

        print(
            f"[WEBSOCKET] Rejected origin: {origin}"
        )

        await websocket.close(code=1008)

        return

    # --------------------------------------
    # Accept valid connection
    # --------------------------------------

    await websocket.accept()

    clients.add(websocket)

    print("[WEBSOCKET] Avatar connected.")

    print(
        f"[WEBSOCKET] Active clients: {len(clients)}"
    )

    try:

        # Send current avatar status

        await websocket.send_json({
            "type": "status",
            "status": current_status
        })

        # Send current session status

        await websocket.send_json({
            "type": "session",
            "active": session_active()
        })

        # ----------------------------------
        # Receive frontend commands
        # ----------------------------------

        while True:

            data = await websocket.receive_json()

            action = data.get("action", "")

            print(
                f"[WEBSOCKET] Action: {action}"
            )

            # Start conversation

            if action == "start":

                result = start_conversation()

                if result["success"]:

                    await broadcast({
                        "type": "session",
                        "active": True
                    })

                else:

                    await websocket.send_json({
                        "type": "error",
                        "message": result["message"]
                    })

                    await websocket.send_json({
                        "type": "session",
                        "active": session_active()
                    })

            # Stop conversation

            elif action == "stop":

                stop_conversation()

                if not session_active():

                    await broadcast({
                        "type": "session",
                        "active": False
                    })

            # Connection health check

            elif action == "ping":

                await websocket.send_json({
                    "type": "pong"
                })

            # Unknown command

            else:

                await websocket.send_json({
                    "type": "error",
                    "message": (
                        f"Unknown action: {action}"
                    )
                })

    except WebSocketDisconnect:

        print("[WEBSOCKET] Avatar disconnected.")

    except Exception as error:

        print(
            f"[WEBSOCKET ERROR] {error}"
        )

    finally:

        clients.discard(websocket)

        print(
            f"[WEBSOCKET] Remaining clients: "
            f"{len(clients)}"
        )

        if not clients and session_active():

            stop_conversation()


# ==========================================
# 16. RUN SERVER
# ==========================================

if __name__ == "__main__":

    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
        log_level="info"
    )
