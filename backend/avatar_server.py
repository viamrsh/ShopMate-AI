
# ============================================================
# SHOPMATE AI - AVATAR SERVER V5
# Voice + Keyboard + Visual Order Confirmation
# ============================================================

import asyncio
import threading
import time
import wave
import winsound
import queue
import re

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


# ============================================================
# 1. CONFIGURATION
# ============================================================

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

    for host in sorted(ALLOWED_HOSTS)

    for port in sorted(ALLOWED_PORTS)
]

PHONE_PATTERN = re.compile(
    r"[6-9][0-9]{9}"
)


# ============================================================
# 2. FASTAPI APPLICATION
# ============================================================

app = FastAPI(

    title="ShopMate AI Avatar Server",

    description=(
        "Local multimodal shopping assistant "
        "with voice and keyboard input."
    ),

    version="5.0.0"
)

app.add_middleware(

    CORSMiddleware,

    allow_origins=ALLOWED_ORIGINS,

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"]
)


# ============================================================
# 3. GLOBAL SESSION VARIABLES
# ============================================================

clients = set()

client_send_locks = {}

event_loop = None

worker_thread = None

worker_lock = threading.Lock()

stop_event = threading.Event()

current_status = "idle"


# Keyboard input management

keyboard_queue = queue.Queue(maxsize=1)

keyboard_lock = threading.Lock()

keyboard_field = None

keyboard_submitted = False
pending_summary = None


# ============================================================
# 4. SERVER STARTUP
# ============================================================

@app.on_event("startup")
async def startup_event():

    global event_loop

    event_loop = asyncio.get_running_loop()

    print("=" * 60)

    print("SHOPMATE AI AVATAR SERVER V5")

    print("=" * 60)

    print("[SERVER] Avatar server ready.")

    print(f"[SERVER] HTTP: http://{HOST}:{PORT}")

    print(
        f"[SERVER] WebSocket: "
        f"ws://{HOST}:{PORT}/ws/avatar"
    )

    print("[SERVER] Customer name keyboard input enabled.")

    print("[SERVER] Mobile number keyboard input enabled.")

    print("[SERVER] Automatic microphone pause enabled.")
    print("[SERVER] Visual order confirmation enabled.")

    print("[SERVER] Allowed frontend origins:")

    for origin in ALLOWED_ORIGINS:

        print(f"  - {origin}")

    print("=" * 60)


# ============================================================
# 5. SERVER SHUTDOWN
# ============================================================

@app.on_event("shutdown")
async def shutdown_event():

    stop_conversation()

    print("[SERVER] Server shutting down.")


# ============================================================
# 6. WEBSOCKET ORIGIN VALIDATION
# ============================================================

def validate_origin(origin):

    if not origin:

        return False

    try:

        parsed = urlparse(origin)

        return (

            parsed.scheme == "http"

            and parsed.hostname in ALLOWED_HOSTS

            and parsed.port in ALLOWED_PORTS

            and origin in ALLOWED_ORIGINS
        )

    except (ValueError, TypeError):

        return False


# ============================================================
# 7. WEBSOCKET COMMUNICATION
# ============================================================

async def send_to_client(client, message):

    lock = client_send_locks.get(client)

    if lock is None:

        return

    async with lock:

        await client.send_json(message)


async def broadcast(message):

    disconnected_clients = []

    for client in list(clients):

        try:

            await send_to_client(
                client,
                message
            )

        except Exception:

            disconnected_clients.append(
                client
            )

    for client in disconnected_clients:

        clients.discard(client)

        client_send_locks.pop(
            client,
            None
        )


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


# ============================================================
# 8. PRIVACY PROTECTION
# ============================================================

def mask_phone_numbers(text):

    text = str(text)

    pattern = (

        r"(?<![0-9])"

        r"([6-9](?:[ \t,.-]*[0-9]){9})"

        r"(?![0-9])"
    )

    def replace_number(match):

        digits = re.sub(

            r"\D",

            "",

            match.group(0)
        )

        return "********" + digits[-2:]

    return re.sub(

        pattern,

        replace_number,

        text
    )


def protect_phone_in_response(
    response,
    mobile_number
):

    if not mobile_number:

        return response

    digits = re.sub(

        r"\D",

        "",

        mobile_number
    )

    if len(digits) != 10:

        return response

    pattern = (

        r"(?<![0-9])"

        + r"[\s,.-]*".join(

            re.escape(digit)

            for digit in digits
        )

        + r"(?![0-9])"
    )

    replacement = (

        "ending in "

        + " ".join(digits[-2:])
    )

    return re.sub(

        pattern,

        replacement,

        str(response)
    )


# ============================================================
# 9. AVATAR STATUS MANAGEMENT
# ============================================================

def set_status(status):

    global current_status

    allowed_statuses = {

        "idle",

        "listening",

        "thinking",

        "speaking"
    }

    if status not in allowed_statuses:

        status = "idle"

    current_status = status

    print(
        f"[AVATAR] {status.upper()}"
    )

    emit({

        "type": "status",

        "status": status
    })


def send_transcript(role, text):

    safe_text = mask_phone_numbers(text)

    emit({

        "type": "transcript",

        "role": role,

        "text": safe_text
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

    safe_message = mask_phone_numbers(
        message
    )

    print(
        f"[ERROR] {safe_message}"
    )

    emit({

        "type": "error",

        "message": safe_message
    })


def session_active():

    return (

        worker_thread is not None

        and worker_thread.is_alive()
    )


# ============================================================
# 10. GENERATE SPEECH USING PIPER
# ============================================================

def generate_audio(text):

    speech_text = clean_text(text)

    if not speech_text.strip():

        speech_text = (

            "Sorry, I could not understand. "

            "Please try again."
        )

    with wave.open(

        str(OUTPUT_AUDIO),

        "wb"

    ) as wav_file:

        voice.synthesize_wav(

            speech_text,

            wav_file
        )

    return OUTPUT_AUDIO


# ============================================================
# 11. EXTRACT AUDIO AMPLITUDE
# ============================================================

def extract_audio_levels(audio_path):

    with wave.open(

        str(audio_path),

        "rb"

    ) as wav_file:

        sample_rate = wav_file.getframerate()

        channels = wav_file.getnchannels()

        sample_width = wav_file.getsampwidth()

        frames = wav_file.readframes(

            wav_file.getnframes()
        )

    if sample_width != 2:

        raise ValueError(

            "Expected 16-bit PCM audio."
        )

    samples = np.frombuffer(

        frames,

        dtype=np.int16

    ).astype(np.float32)

    samples /= 32768.0

    if channels > 1:

        samples = samples.reshape(

            -1,

            channels

        ).mean(axis=1)

    chunk_size = max(

        1,

        int(sample_rate * AUDIO_INTERVAL)
    )

    levels = []

    for start in range(

        0,

        len(samples),

        chunk_size
    ):

        chunk = samples[

            start:start + chunk_size
        ]

        if len(chunk) == 0:

            continue

        rms = np.sqrt(

            np.mean(chunk ** 2)
        )

        levels.append(float(rms))

    if not levels:

        return [0.0]

    reference = np.percentile(

        levels,

        95
    )

    reference = max(

        float(reference),

        0.00001
    )

    levels = [

        float(

            np.clip(

                level / reference,

                0.0,

                1.0
            )
        )

        for level in levels
    ]

    return levels


# ============================================================
# 12. SPEECH AND AVATAR ANIMATION
# ============================================================

def speak_with_avatar(text):

    if stop_event.is_set():

        return

    text = str(text).strip()

    if not text:

        return

    send_transcript(

        "assistant",

        text
    )

    set_status("thinking")

    audio_path = generate_audio(text)

    if stop_event.is_set():

        return

    audio_levels = extract_audio_levels(

        audio_path
    )

    set_status("speaking")

    try:

        winsound.PlaySound(

            str(audio_path),

            winsound.SND_FILENAME

            | winsound.SND_ASYNC
        )

        print("[AUDIO] Playback started.")

        start_time = time.perf_counter()

        for index, level in enumerate(

            audio_levels
        ):

            if stop_event.is_set():

                break

            target_time = (

                start_time

                + index * AUDIO_INTERVAL
            )

            delay = (

                target_time

                - time.perf_counter()
            )

            if delay > 0:

                if stop_event.wait(delay):

                    break

            send_audio_level(level)

        remaining = (

            start_time

            + len(audio_levels) * AUDIO_INTERVAL

            - time.perf_counter()
        )

        if remaining > 0:

            stop_event.wait(remaining)

    finally:

        try:

            winsound.PlaySound(None, 0)

        except Exception:

            pass

        send_audio_level(0.0)

        print("[AUDIO] Playback ended.")

    if not stop_event.is_set():

        stop_event.wait(

            SPEAKER_COOLDOWN
        )


# ============================================================
# 13. KEYBOARD INPUT VALIDATION
# ============================================================

def validate_customer_name(name):

    if not isinstance(name, str):

        return False

    name = name.strip()

    if not 2 <= len(name) <= 80:

        return False

    letter_count = sum(

        character.isalpha()

        for character in name
    )

    if letter_count < 2:

        return False

    return all(

        character.isalpha()

        or character in " .'-"

        for character in name
    )


def validate_mobile_number(phone):

    if not isinstance(phone, str):

        return False

    return (

        PHONE_PATTERN.fullmatch(phone)

        is not None
    )


def validate_keyboard_value(field, value):

    if field == "name":

        return validate_customer_name(

            value
        )

    if field == "phone":

        return validate_mobile_number(

            value
        )

    return False


# ============================================================
# 14. KEYBOARD INPUT MANAGEMENT
# ============================================================

def clear_keyboard_queue():

    while True:

        try:

            keyboard_queue.get_nowait()

        except queue.Empty:

            break


def get_keyboard_field():

    with keyboard_lock:

        return keyboard_field


def cancel_keyboard_input():

    global pending_summary

    global keyboard_field

    global keyboard_submitted

    with keyboard_lock:

        pending_summary = None
        previous_field = keyboard_field

        keyboard_field = None

        keyboard_submitted = False

        clear_keyboard_queue()

    if previous_field is not None:

        emit({

            "type": "input_cancelled",

            "field": previous_field
        })


# ============================================================
# 15. WAIT FOR KEYBOARD INPUT
# ============================================================

def wait_for_keyboard_input(field):

    global keyboard_field

    global keyboard_submitted

    if field not in {"name", "phone"}:

        raise ValueError(

            "Unsupported keyboard input field."
        )

    with keyboard_lock:

        if stop_event.is_set():

            return None

        clear_keyboard_queue()

        keyboard_field = field

        keyboard_submitted = False

    label = (

        "customer name"

        if field == "name"

        else "mobile number"
    )

    print("=" * 50)

    print(

        f"[KEYBOARD] Waiting for {label}."
    )

    print("[MICROPHONE] Paused.")

    print("=" * 50)

    emit({

        "type": "input_required",

        "field": field
    })

    try:

        while not stop_event.is_set():

            try:

                value = keyboard_queue.get(

                    timeout=0.2
                )

            except queue.Empty:

                continue

            if stop_event.is_set():

                return None

            if validate_keyboard_value(

                field,

                value
            ):

                print(

                    f"[KEYBOARD] {label.capitalize()} "

                    "accepted."
                )

                emit({

                    "type": "input_accepted",

                    "field": field
                })

                return value

            with keyboard_lock:

                keyboard_submitted = False

            emit({

                "type": "input_error",

                "field": field,

                "message": (

                    f"Please enter a valid {label}."
                )
            })

        return None

    finally:

        with keyboard_lock:

            keyboard_field = None

            keyboard_submitted = False

            clear_keyboard_queue()

        print(

            "[KEYBOARD] Input collection ended."
        )


# ============================================================
# 16. SUBMIT KEYBOARD INPUT
# ============================================================

def submit_keyboard_input(field, value):

    global keyboard_submitted

    if not isinstance(value, str):

        return {

            "success": False,

            "message": "Invalid input."
        }

    if field == "name":

        value = " ".join(

            value.split()
        )

    else:

        value = value.strip()

    with keyboard_lock:

        if (

            not session_active()

            or stop_event.is_set()
        ):

            return {

                "success": False,

                "message": (

                    "No active conversation."
                )
            }

        if keyboard_field != field:

            return {

                "success": False,

                "message": (

                    "This input is not currently requested."
                )
            }

        if keyboard_submitted:

            return {

                "success": False,

                "message": (

                    "Input is already being processed."
                )
            }

        if not validate_keyboard_value(

            field,

            value
        ):

            message = (

                "Please enter a valid customer name."

                if field == "name"

                else (

                    "Please enter a valid "

                    "10-digit mobile number."
                )
            )

            return {

                "success": False,

                "message": message
            }

        try:

            keyboard_queue.put_nowait(

                value
            )

            keyboard_submitted = True

            label = (

                "Customer name"

                if field == "name"

                else "Mobile number"
            )

            print(

                f"[WEBSOCKET] {label} received."
            )

            return {

                "success": True
            }

        except queue.Full:

            return {

                "success": False,

                "message": (

                    "Input is already being processed."
                )
            }


# ============================================================
# 17. ORDER STATE MANAGEMENT
# ============================================================

def get_confirmation_summary():
    with keyboard_lock:
        return dict(pending_summary) if pending_summary else None


def submit_order_decision(action, confirmation_id):
    global keyboard_submitted
    with keyboard_lock:
        if stop_event.is_set() or not session_active() or keyboard_field != "confirmation":
            return "No order is currently awaiting confirmation."
        if not pending_summary or confirmation_id != pending_summary["confirmation_id"]:
            return "This order reference is no longer valid."
        if keyboard_submitted:
            return "Your decision is already being processed."
        try:
            keyboard_queue.put_nowait((confirmation_id, action))
        except queue.Full:
            return "Your decision is already being processed."
        keyboard_submitted = True
    return None


def resolve_visual_order():
    global keyboard_field, keyboard_submitted, pending_summary
    manager = shopmate_agent.order_manager
    summary = manager.get_pending_order_summary()
    if not summary:
        shopmate_agent.reset()
        emit({"type": "order_error", "status": "ERROR", "success": False,
              "message": "No prepared order."})
        return
    deadline = time.monotonic() + summary["expires_in_seconds"]
    with keyboard_lock:
        if stop_event.is_set():
            return
        clear_keyboard_queue()
        keyboard_field = "confirmation"
        keyboard_submitted = False
        pending_summary = summary
    print("[ORDER] Waiting for visual confirmation.")
    print("[MICROPHONE] Paused.")
    emit({"type": "order_summary", "order": summary})
    result = None
    try:
        while not stop_event.is_set():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                result = {"success": False, "status": "EXPIRED",
                          "message": "Your quotation has expired. Please start a new order."}
                break
            try:
                reference, decision = keyboard_queue.get(timeout=min(0.2, remaining))
            except queue.Empty:
                continue
            if stop_event.is_set():
                return
            result = manager.resolve_pending_order(reference, decision)
            break
    finally:
        with keyboard_lock:
            keyboard_field = None
            keyboard_submitted = False
            pending_summary = None
            clear_keyboard_queue()
    if result is None:
        return
    event = {"CONFIRMED": "order_confirmed", "CANCELLED": "order_cancelled"}.get(result.get("status"), "order_error")
    if not result.get("success"):
        event = "order_error"
    safe = {k: result[k] for k in ("success", "status", "order_id", "total_amount", "message") if k in result}
    safe["confirmation_id"] = summary["confirmation_id"]
    safe["message"] = mask_phone_numbers(safe.get("message", "Order processing failed."))
    emit({"type": event, **safe})
    shopmate_agent.reset()
    print("[ORDER]", safe["status"])
    speak_with_avatar(safe["message"])


def get_order_state():

    return shopmate_agent.order_manager.state


# ============================================================
# 18. BASIC ENGLISH RESPONSE PROTECTION
# ============================================================

def contains_unsupported_script(text):

    return bool(

        re.search(

            r"[\u3040-\u30ff"

            r"\u3400-\u9fff"

            r"\uac00-\ud7af"

            r"\u0400-\u04ff"

            r"\u0600-\u06ff"

            r"\u0900-\u0dff]",

            str(text)
        )
    )


def get_agent_response(customer_text):

    # Direct English responses for common greetings.
    # Only used when no order is being collected.

    if get_order_state() == "IDLE":

        normalized = re.sub(

            r"[^a-z0-9\s]",

            "",

            customer_text.lower()
        )

        normalized = " ".join(

            normalized.split()
        )

        greetings = {

            "hi",

            "hello",

            "hey",

            "good morning",

            "good afternoon",

            "good evening"
        }

        thanks = {

            "thanks",

            "thank you",

            "thank you very much",

            "thanks a lot",

            "thank you shopmate"
        }

        identity_questions = {

            "who are you",

            "what is your name",

            "tell me about yourself"
        }

        if normalized in greetings:

            return (

                f"Hello! Welcome to {SHOP_NAME}. "

                "How can I help you today?"
            )

        if normalized in thanks:

            return (

                "You are welcome! "

                "Is there anything else "

                "I can help you with?"
            )

        if normalized in identity_questions:

            return (

                "I am ShopMate AI, your virtual "

                "shopping assistant. I can help you "

                "find products, check prices and stock, "

                "and place orders."
            )

    response = generate_response(

        customer_text
    )

    if not response:

        return (

            "Sorry, I could not understand "

            "your request. Please try again."
        )

    response = str(response).strip()

    # Prevent Japanese and other unsupported
    # scripts from being spoken during normal chat.
    # Do not replace deterministic order responses.

    if (

        get_order_state() == "IDLE"

        and contains_unsupported_script(response)
    ):

        print(

            "[LANGUAGE] Unsupported response script detected."
        )

        return (

            "Sorry, I could not answer that clearly. "

            "Please ask me about our products, "

            "prices, stock, or orders."
        )

    return response


# ============================================================
# 19. MAIN CONVERSATION WORKER
# ============================================================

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

            order_state = get_order_state()

            print(

                f"[ORDER STATE] {order_state}"
            )

            input_source = "voice"


            # ================================================
            # CUSTOMER NAME - KEYBOARD
            # ================================================

            if order_state == "AWAIT_CONFIRMATION":
                set_status("idle")
                resolve_visual_order()
                continue

            elif order_state == "GET_NAME":

                set_status("idle")

                input_source = "keyboard_name"

                customer_text = (

                    wait_for_keyboard_input("name")
                )


            # ================================================
            # MOBILE NUMBER - KEYBOARD
            # ================================================

            elif order_state == "GET_PHONE":

                set_status("idle")

                input_source = "keyboard_phone"

                customer_text = (

                    wait_for_keyboard_input("phone")
                )


            # ================================================
            # ALL OTHER STATES - VOICE
            # ================================================

            else:

                set_status("listening")

                customer_text = listen()


            # ================================================
            # CHECK INPUT
            # ================================================

            if stop_event.is_set():

                break

            if not customer_text:

                continue

            customer_text = str(

                customer_text

            ).strip()

            if not customer_text:

                continue


            # ================================================
            # CUSTOMER TRANSCRIPT
            # ================================================

            if input_source == "keyboard_name":

                print(

                    "[CUSTOMER] Name submitted "

                    "using keyboard."
                )

                send_transcript(

                    "customer",

                    f"Customer name: {customer_text}"
                )

            elif input_source == "keyboard_phone":

                masked_number = (

                    "********"

                    + customer_text[-2:]
                )

                print(

                    "[CUSTOMER] Mobile number "

                    "submitted using keyboard."
                )

                send_transcript(

                    "customer",

                    f"Mobile number: {masked_number}"
                )

            else:

                print(

                    "[CUSTOMER] "

                    + mask_phone_numbers(

                        customer_text
                    )
                )

                send_transcript(

                    "customer",

                    customer_text
                )


            # ================================================
            # EXIT COMMAND
            # ================================================

            if (

                input_source == "voice"

                and is_exit_command(customer_text)
            ):

                speak_with_avatar(

                    f"Thank you for visiting {SHOP_NAME}. "

                    "Have a wonderful day!"
                )

                break


            # ================================================
            # RESET COMMAND
            # ================================================

            if (

                input_source == "voice"

                and is_reset_command(customer_text)
            ):

                cancel_keyboard_input()

                shopmate_agent.reset()

                speak_with_avatar(

                    "Your conversation has been reset. "

                    "How can I help you?"
                )

                continue


            # ================================================
            # PROCESS CUSTOMER INPUT
            # ================================================

            set_status("thinking")

            agent_input = customer_text

            if input_source == "keyboard_name":

                agent_input = (

                    f"My name is {customer_text}"
                )

            response = get_agent_response(

                agent_input
            )

            if stop_event.is_set():

                break

            updated_state = get_order_state()

            print(

                f"[UPDATED STATE] {updated_state}"
            )


            # ================================================
            # CUSTOMER NAME KEYBOARD INSTRUCTION
            # ================================================

            if updated_state == "GET_NAME":

                if input_source == "keyboard_name":

                    response = (

                        "Please enter a valid customer "

                        "name using your keyboard."
                    )

                elif "keyboard" not in response.lower():

                    response = (

                        response.rstrip()

                        + " Please enter your name "

                        "using your keyboard."
                    )


            # ================================================
            # MOBILE NUMBER KEYBOARD INSTRUCTION
            # ================================================

            elif updated_state == "GET_PHONE":

                if input_source == "keyboard_phone":

                    response = (

                        "Please enter a valid "

                        "10-digit mobile number "

                        "using your keyboard."
                    )

                else:

                    response = (

                        "Thank you. Please enter "

                        "your 10-digit mobile number "

                        "using your keyboard."
                    )


            # ================================================
            # MOBILE NUMBER PRIVACY
            # ================================================

            if input_source == "keyboard_phone":

                response = protect_phone_in_response(

                    response,

                    customer_text
                )

                if updated_state not in {

                    "GET_NAME",

                    "GET_PHONE",
                    "AWAIT_CONFIRMATION"
                }:

                    print(

                        "[MICROPHONE] Voice conversation "

                        "will resume after the response."
                    )


            # ================================================
            # SPEAK AND ANIMATE AVATAR
            # ================================================

            if updated_state == "AWAIT_CONFIRMATION":
                summary = shopmate_agent.order_manager.get_pending_order_summary()
                if summary:
                    response = (f"Your total is {summary['total_amount']:g} rupees. "
                                "Please review your order and click Confirm Order or Cancel Order.")

            print(

                "[SHOPMATE] "

                + mask_phone_numbers(response)
            )

            speak_with_avatar(response)

    except Exception as error:

        send_error(

            f"Conversation failed: {error}"
        )

    finally:

        cancel_keyboard_input()

        try:

            winsound.PlaySound(None, 0)

        except Exception:

            pass

        try:

            shopmate_agent.reset()

        except Exception as error:

            send_error(

                f"Agent reset failed: {error}"
            )

        send_audio_level(0.0)

        set_status("idle")

        emit({

            "type": "session",

            "active": False
        })

        print("[SESSION] Conversation ended.")


# ============================================================
# 20. START CONVERSATION
# ============================================================

def start_conversation():

    global worker_thread

    with worker_lock:

        if session_active():

            return {

                "success": False,

                "message": (

                    "Conversation already running."
                )
            }

        cancel_keyboard_input()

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


# ============================================================
# 21. STOP CONVERSATION
# ============================================================

def stop_conversation():

    stop_event.set()

    cancel_keyboard_input()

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


# ============================================================
# 22. HTTP ENDPOINTS
# ============================================================

@app.get("/")
async def root():

    return {

        "application": "ShopMate AI",

        "version": "5.0.0",

        "status": "running",

        "features": [

            "Voice conversation",

            "3D avatar animation",

            "Customer name keyboard input",

            "Mobile number keyboard input",

            "Automatic microphone pause",

            "Inventory tools",

            "Order confirmation",

            "SQLite order storage"
        ]
    }


@app.get("/api/health")
async def health():

    field = get_keyboard_field()

    return {

        "success": True,

        "version": "5.0.0",

        "avatar_status": current_status,

        "conversation_active": session_active(),

        "connected_clients": len(clients),

        "keyboard_input_enabled": True,

        "keyboard_field": field,
        "order_confirmation_required": field == "confirmation",

        "name_input_required": (

            field == "name"
        ),

        "phone_input_required": (

            field == "phone"
        )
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


# ============================================================
# 23. WEBSOCKET ENDPOINT
# ============================================================

@app.websocket("/ws/avatar")
async def avatar_websocket(

    websocket: WebSocket
):

    origin = websocket.headers.get(

        "origin"
    )

    print(

        f"[WEBSOCKET] Request origin: {origin}"
    )

    if not validate_origin(origin):

        print(

            f"[WEBSOCKET] Rejected origin: {origin}"
        )

        await websocket.close(

            code=1008
        )

        return

    await websocket.accept()

    clients.add(websocket)

    client_send_locks[websocket] = (

        asyncio.Lock()
    )

    print("[WEBSOCKET] Avatar connected.")

    print(

        f"[WEBSOCKET] Active clients: {len(clients)}"
    )

    try:

        # Send current avatar status.

        await send_to_client(

            websocket,

            {

                "type": "status",

                "status": current_status
            }
        )


        # Send current conversation status.

        await send_to_client(

            websocket,

            {

                "type": "session",

                "active": session_active()
            }
        )


        # Restore keyboard input on reconnection.

        field = get_keyboard_field()

        if field == "confirmation":
            summary = get_confirmation_summary()
            if summary:
                await send_to_client(websocket, {"type": "order_summary", "order": summary})
        elif field is not None:

            await send_to_client(

                websocket,

                {

                    "type": "input_required",

                    "field": field
                }
            )


        # ================================================
        # RECEIVE FRONTEND COMMANDS
        # ================================================

        while True:

            data = await websocket.receive_json()

            if not isinstance(data, dict):

                await send_to_client(

                    websocket,

                    {

                        "type": "error",

                        "message": "Invalid request."
                    }
                )

                continue

            action = data.get("action")

            print(

                f"[WEBSOCKET] Action: {action}"
            )


            # ============================================
            # START CONVERSATION
            # ============================================

            if action == "start":

                result = start_conversation()

                if result["success"]:

                    await broadcast({

                        "type": "session",

                        "active": True
                    })

                else:

                    await send_to_client(

                        websocket,

                        {

                            "type": "error",

                            "message": result["message"]
                        }
                    )

                    await send_to_client(

                        websocket,

                        {

                            "type": "session",

                            "active": session_active()
                        }
                    )


            # ============================================
            # STOP CONVERSATION
            # ============================================

            elif action == "stop":

                stop_conversation()

                if not session_active():

                    await broadcast({

                        "type": "session",

                        "active": False
                    })


            # ============================================
            # CUSTOMER NAME SUBMISSION
            # ============================================

            elif action == "submit_name":

                customer_name = data.get(

                    "name",

                    ""
                )

                result = submit_keyboard_input(

                    "name",

                    customer_name
                )

                if not result["success"]:

                    await send_to_client(

                        websocket,

                        {

                            "type": "input_error",

                            "field": "name",

                            "message": result["message"]
                        }
                    )


            # ============================================
            # MOBILE NUMBER SUBMISSION
            # ============================================

            elif action == "submit_phone":

                mobile_number = data.get(

                    "phone",

                    ""
                )

                result = submit_keyboard_input(

                    "phone",

                    mobile_number
                )

                if not result["success"]:

                    await send_to_client(

                        websocket,

                        {

                            "type": "input_error",

                            "field": "phone",

                            "message": result["message"]
                        }
                    )


            # ============================================
            # CONNECTION CHECK
            # ============================================

            elif action in {"confirm_order", "cancel_order"}:
                decision = "confirm" if action == "confirm_order" else "cancel"
                error = submit_order_decision(decision, data.get("confirmation_id"))
                if error:
                    await send_to_client(websocket, {"type": "order_error", "success": False,
                        "status": "REJECTED", "message": error})

            elif action == "ping":

                await send_to_client(

                    websocket,

                    {

                        "type": "pong"
                    }
                )


            # ============================================
            # UNKNOWN COMMAND
            # ============================================

            else:

                await send_to_client(

                    websocket,

                    {

                        "type": "error",

                        "message": "Unknown action."
                    }
                )

    except WebSocketDisconnect:

        print(

            "[WEBSOCKET] Avatar disconnected."
        )

    except Exception as error:

        print(

            "[WEBSOCKET ERROR] "

            + mask_phone_numbers(str(error))
        )

    finally:

        clients.discard(websocket)

        client_send_locks.pop(

            websocket,

            None
        )

        print(

            f"[WEBSOCKET] Active clients: {len(clients)}"
        )

        if not clients:

            stop_conversation()


# ============================================================
# 24. RUN SERVER
# ============================================================

if __name__ == "__main__":

    uvicorn.run(

        app,

        host=HOST,

        port=PORT,

        log_level="info"
    )
