
import React, {
    useState,
    useEffect,
    useRef
} from "react";

import Avatar from "./components/Avatar";


// ==========================================
// 1. CONFIGURATION
// ==========================================

const WS_URL = "ws://127.0.0.1:8001/ws/avatar";

const STATUS_INFO = {

    idle: {
        label: "Ready",
        color: "#94a3b8",
        description: "Ready to assist you."
    },

    listening: {
        label: "Listening",
        color: "#22c55e",
        description: "Speak naturally."
    },

    thinking: {
        label: "Thinking",
        color: "#f59e0b",
        description: "Understanding your request."
    },

    speaking: {
        label: "Speaking",
        color: "#38bdf8",
        description: "ShopMate is responding."
    }
};


// ==========================================
// 2. VALIDATION FUNCTIONS
// ==========================================

function validateName(name) {

    const value = name.trim();

    return (
        value.length >= 2 &&
        value.length <= 80 &&
        (value.match(/\p{L}/gu) || []).length >= 2 &&
        /^[\p{L} .'-]+$/u.test(value)
    );
}


function validatePhone(phone) {

    return /^[6-9][0-9]{9}$/.test(phone);
}


function maskPhoneNumbers(text) {

    return String(text).replace(
        /(?<![0-9])[6-9](?:[ ,.-]*[0-9]){9}(?![0-9])/g,
        (number) => {

            const digits = number.replace(/\D/g, "");

            return "********" + digits.slice(-2);
        }
    );
}


// ==========================================
// 3. MAIN APPLICATION
// ==========================================

export default function App() {

    // Connection states

    const [connected, setConnected] = useState(false);

    const [active, setActive] = useState(false);

    const [starting, setStarting] = useState(false);

    const [stopping, setStopping] = useState(false);


    // Avatar states

    const [status, setStatus] = useState("idle");

    const [audioLevel, setAudioLevel] = useState(0);


    // Conversation states

    const [messages, setMessages] = useState([]);

    const [error, setError] = useState("");


    // Keyboard input states

    const [requiredField, setRequiredField] =
        useState(null);

    const [customerName, setCustomerName] =
        useState("");

    const [mobileNumber, setMobileNumber] =
        useState("");

    const [inputError, setInputError] =
        useState("");

    const [submitting, setSubmitting] =
        useState(false);


    // References

    const socketRef = useRef(null);

    const transcriptRef = useRef(null);

    const nameInputRef = useRef(null);

    const phoneInputRef = useRef(null);


    // ======================================
    // 4. RESET KEYBOARD INPUT
    // ======================================

    function resetKeyboardInput() {

        setRequiredField(null);

        setCustomerName("");

        setMobileNumber("");

        setInputError("");

        setSubmitting(false);
    }


    // ======================================
    // 5. WEBSOCKET CONNECTION
    // ======================================

    useEffect(() => {

        let disposed = false;

        let reconnectTimer = null;

        function connectWebSocket() {

            if (disposed) return;

            const socket = new WebSocket(WS_URL);

            socketRef.current = socket;


            // Connection established

            socket.onopen = () => {

                if (
                    disposed ||
                    socketRef.current !== socket
                ) return;

                console.log(
                    "[WEBSOCKET] Connected."
                );

                setConnected(true);

                setError("");
            };


            // Receive backend events

            socket.onmessage = (event) => {

                if (
                    disposed ||
                    socketRef.current !== socket
                ) return;

                try {

                    const data = JSON.parse(
                        event.data
                    );

                    switch (data.type) {

                        // ======================
                        // AVATAR STATUS
                        // ======================

                        case "status":

                            setStatus(
                                data.status || "idle"
                            );

                            if (
                                data.status !== "speaking"
                            ) {

                                setAudioLevel(0);
                            }

                            break;


                        // ======================
                        // AUDIO AMPLITUDE
                        // ======================

                        case "audio_level": {

                            const level =
                                Number(data.level) || 0;

                            setAudioLevel(
                                Math.max(
                                    0,
                                    Math.min(1, level)
                                )
                            );

                            break;
                        }


                        // ======================
                        // LIVE TRANSCRIPT
                        // ======================

                        case "transcript":

                            setMessages(previous => [

                                ...previous,

                                {
                                    role: data.role,

                                    text: maskPhoneNumbers(
                                        data.text || ""
                                    ),

                                    time: new Date()
                                        .toLocaleTimeString()
                                }

                            ]);

                            break;


                        // ======================
                        // SESSION STATUS
                        // ======================

                        case "session":

                            setActive(
                                Boolean(data.active)
                            );

                            setStarting(false);

                            if (!data.active) {

                                setStopping(false);

                                setStatus("idle");

                                setAudioLevel(0);

                                resetKeyboardInput();
                            }

                            break;


                        // ======================
                        // KEYBOARD INPUT REQUIRED
                        // ======================

                        case "input_required":

                            if (
                                data.field === "name" ||
                                data.field === "phone"
                            ) {

                                setRequiredField(
                                    data.field
                                );

                                setInputError("");

                                setSubmitting(false);

                                if (
                                    data.field === "name"
                                ) {

                                    setCustomerName("");

                                } else {

                                    setMobileNumber("");
                                }
                            }

                            break;


                        // ======================
                        // KEYBOARD INPUT ACCEPTED
                        // ======================

                        case "input_accepted":

                            setRequiredField(current =>

                                current === data.field
                                    ? null
                                    : current
                            );

                            setInputError("");

                            setSubmitting(false);

                            if (
                                data.field === "name"
                            ) {

                                setCustomerName("");

                            } else if (
                                data.field === "phone"
                            ) {

                                setMobileNumber("");
                            }

                            break;


                        // ======================
                        // INPUT VALIDATION ERROR
                        // ======================

                        case "input_error":

                            setInputError(
                                data.message ||
                                "Please check your input."
                            );

                            setSubmitting(false);

                            break;


                        // ======================
                        // INPUT CANCELLED
                        // ======================

                        case "input_cancelled":

                            setRequiredField(current => {

                                if (
                                    !data.field ||
                                    current === data.field
                                ) {

                                    return null;
                                }

                                return current;
                            });

                            if (
                                !data.field ||
                                data.field === "name"
                            ) {

                                setCustomerName("");
                            }

                            if (
                                !data.field ||
                                data.field === "phone"
                            ) {

                                setMobileNumber("");
                            }

                            setSubmitting(false);

                            setInputError("");

                            break;


                        // ======================
                        // BACKEND ERROR
                        // ======================

                        case "error":

                            setError(
                                data.message ||
                                "Backend error."
                            );

                            setStarting(false);

                            setSubmitting(false);

                            break;


                        case "pong":

                            break;


                        default:

                            console.log(
                                "Unknown event:",
                                data.type
                            );
                    }

                } catch (err) {

                    console.error(
                        "WebSocket message error:",
                        err
                    );
                }
            };


            // Connection error

            socket.onerror = () => {

                if (
                    disposed ||
                    socketRef.current !== socket
                ) return;

                setError(
                    "Unable to connect to the backend."
                );
            };


            // Connection closed

            socket.onclose = () => {

                if (
                    disposed ||
                    socketRef.current !== socket
                ) return;

                console.log(
                    "[WEBSOCKET] Disconnected."
                );

                setConnected(false);

                setActive(false);

                setStarting(false);

                setStopping(false);

                setStatus("idle");

                setAudioLevel(0);

                resetKeyboardInput();

                if (!disposed) {

                    reconnectTimer = setTimeout(
                        connectWebSocket,
                        3000
                    );
                }
            };
        }


        connectWebSocket();


        // Cleanup prevents duplicate sockets
        // during React development reloads.

        return () => {

            disposed = true;

            clearTimeout(reconnectTimer);

            const socket = socketRef.current;

            if (socket) {

                socket.onopen = null;

                socket.onmessage = null;

                socket.onerror = null;

                socket.onclose = null;

                socket.close();
            }

            socketRef.current = null;
        };

    }, []);


    // ======================================
    // 6. AUTOMATIC TRANSCRIPT SCROLLING
    // ======================================

    useEffect(() => {

        if (transcriptRef.current) {

            transcriptRef.current.scrollTop =
                transcriptRef.current.scrollHeight;
        }

    }, [messages]);


    // ======================================
    // 7. AUTOMATIC INPUT FOCUS
    // ======================================

    useEffect(() => {

        if (requiredField === "name") {

            nameInputRef.current?.focus();

        } else if (requiredField === "phone") {

            phoneInputRef.current?.focus();
        }

    }, [requiredField]);


    // ======================================
    // 8. SEND WEBSOCKET MESSAGE
    // ======================================

    function sendMessage(payload) {

        const socket = socketRef.current;

        if (
            !socket ||
            socket.readyState !== WebSocket.OPEN
        ) {

            setError(
                "Backend is not connected."
            );

            return false;
        }

        try {

            socket.send(
                JSON.stringify(payload)
            );

            return true;

        } catch (err) {

            setError(
                "Unable to send request."
            );

            return false;
        }
    }


    // ======================================
    // 9. START CONVERSATION
    // ======================================

    function startConversation() {

        if (
            !connected ||
            active ||
            starting ||
            stopping
        ) return;

        setMessages([]);

        setError("");

        resetKeyboardInput();

        setStarting(true);

        if (
            !sendMessage({
                action: "start"
            })
        ) {

            setStarting(false);
        }
    }


    // ======================================
    // 10. STOP CONVERSATION
    // ======================================

    function stopConversation() {

        if (!active || stopping) return;

        setStopping(true);

        if (
            !sendMessage({
                action: "stop"
            })
        ) {

            setStopping(false);
        }
    }


    // ======================================
    // 11. SUBMIT CUSTOMER NAME
    // ======================================

    function submitCustomerName(event) {

        event.preventDefault();

        if (
            !connected ||
            !active ||
            submitting ||
            stopping ||
            requiredField !== "name"
        ) return;

        const name = customerName
            .trim()
            .replace(/\s+/g, " ");

        if (!validateName(name)) {

            setInputError(
                "Please enter a valid customer name."
            );

            return;
        }

        setInputError("");

        setSubmitting(true);

        const sent = sendMessage({

            action: "submit_name",

            name: name

        });

        if (!sent) {

            setSubmitting(false);
        }
    }


    // ======================================
    // 12. SUBMIT MOBILE NUMBER
    // ======================================

    function submitMobileNumber(event) {

        event.preventDefault();

        if (
            !connected ||
            !active ||
            submitting ||
            stopping ||
            requiredField !== "phone"
        ) return;

        if (!validatePhone(mobileNumber)) {

            setInputError(
                "Enter a valid 10-digit mobile number."
            );

            return;
        }

        setInputError("");

        setSubmitting(true);

        const sent = sendMessage({

            action: "submit_phone",

            phone: mobileNumber

        });

        if (!sent) {

            setSubmitting(false);
        }
    }


    // ======================================
    // 13. DERIVED UI STATES
    // ======================================

    const waitingForKeyboard =
        requiredField !== null;

    const currentStatus = waitingForKeyboard

        ? {

            label: "Waiting for keyboard input",

            color: "#a78bfa",

            description:
                requiredField === "name"

                    ? "Please enter your name."

                    : "Please enter your mobile number."

        }

        : STATUS_INFO[status] ||
          STATUS_INFO.idle;


    const nameValid = validateName(customerName);

    const phoneValid = validatePhone(mobileNumber);

    const inputDisabled =
        submitting ||
        stopping ||
        !connected ||
        !active;


    // ======================================
    // 14. USER INTERFACE
    // ======================================

    return (

        <div style={styles.page}>

            {/* HEADER */}

            <header style={styles.header}>

                <div>

                    <h1 style={styles.logo}>
                        SHOPMATE AI
                    </h1>

                    <p style={styles.subtitle}>
                        Your virtual shopping assistant
                    </p>

                    <p style={styles.shopName}>
                        Sri Lakshmi Agencies · Krishnagiri
                    </p>

                </div>

                <div style={styles.connectionBadge}>

                    <span style={{

                        ...styles.statusDot,

                        background: connected
                            ? "#22c55e"
                            : "#ef4444"

                    }} />

                    {connected
                        ? "Backend connected"
                        : "Backend disconnected"}

                </div>

            </header>


            {/* ERROR MESSAGE */}

            {error && (

                <div style={styles.errorBox}>

                    <span>{error}</span>

                    <button
                        style={styles.smallButton}
                        onClick={() => setError("")}
                    >
                        Dismiss
                    </button>

                </div>
            )}


            {/* MAIN DASHBOARD */}

            <main style={styles.dashboard}>


                {/* ==========================
                    LEFT PANEL: 3D AVATAR
                    ========================== */}

                <section style={styles.panel}>

                    <div style={styles.panelHeading}>

                        <h2 style={styles.heading}>
                            Virtual Assistant
                        </h2>

                        <span style={styles.tag}>
                            LIVE AI
                        </span>

                    </div>


                    {/* 3D AVATAR */}

                    <div style={styles.avatarContainer}>

                        <Avatar

                            status={
                                waitingForKeyboard
                                    ? "idle"
                                    : status
                            }

                            audioLevel={
                                waitingForKeyboard
                                    ? 0
                                    : audioLevel
                            }

                        />

                    </div>


                    {/* AVATAR STATUS */}

                    <div style={styles.statusContainer}>

                        <div style={{

                            ...styles.statusLabel,

                            color: currentStatus.color

                        }}>

                            <span style={{

                                ...styles.statusDot,

                                background:
                                    currentStatus.color

                            }} />

                            {currentStatus.label}

                        </div>

                        <p style={styles.description}>

                            {currentStatus.description}

                        </p>

                    </div>


                    {/* AUDIO VISUALIZER */}

                    <div style={styles.visualizer}>

                        {Array.from(
                            { length: 25 },
                            (_, index) => {

                                const height =

                                    status === "speaking"
                                    && !waitingForKeyboard

                                        ? 5 +
                                          audioLevel *
                                          (
                                              20 +
                                              15 *
                                              Math.sin(
                                                  index * 1.5
                                              ) ** 2
                                          )

                                        : 5;

                                return (

                                    <div

                                        key={index}

                                        style={{

                                            width: "5px",

                                            height:
                                                `${height}px`,

                                            borderRadius:
                                                "5px",

                                            background:
                                                status ===
                                                "speaking"

                                                    ? "#38bdf8"

                                                    : "#475569",

                                            transition:
                                                "height 0.06s"

                                        }}

                                    />

                                );
                            }
                        )}

                    </div>


                    {/* SESSION CONTROLS */}

                    <div style={styles.controls}>

                        <button

                            style={{

                                ...styles.primaryButton,

                                opacity:
                                    !connected ||
                                    active ||
                                    starting ||
                                    stopping

                                        ? 0.45
                                        : 1

                            }}

                            disabled={
                                !connected ||
                                active ||
                                starting ||
                                stopping
                            }

                            onClick={startConversation}

                        >

                            {starting

                                ? "Starting..."

                                : "Start Conversation"}

                        </button>


                        <button

                            style={{

                                ...styles.stopButton,

                                opacity:
                                    !active || stopping

                                        ? 0.45
                                        : 1

                            }}

                            disabled={
                                !active || stopping
                            }

                            onClick={stopConversation}

                        >

                            {stopping

                                ? "Stopping..."

                                : "Stop Conversation"}

                        </button>

                    </div>

                </section>


                {/* ==========================
                    RIGHT PANEL: CONVERSATION
                    ========================== */}

                <section style={styles.panel}>

                    <div style={styles.panelHeading}>

                        <h2 style={styles.heading}>

                            Live Conversation

                        </h2>

                        <button

                            style={styles.smallButton}

                            onClick={() => setMessages([])}

                        >

                            Clear

                        </button>

                    </div>


                    {/* TRANSCRIPT */}

                    <div

                        ref={transcriptRef}

                        style={styles.transcript}

                    >

                        {messages.length === 0 && (

                            <div style={styles.emptyState}>

                                <h3>

                                    Welcome to ShopMate AI

                                </h3>

                                <p>

                                    Start a conversation
                                    to explore products
                                    and place orders.

                                </p>

                            </div>
                        )}


                        {messages.map((message, index) => {

                            const isCustomer =
                                message.role === "customer";

                            return (

                                <div

                                    key={index}

                                    style={{

                                        ...styles.messageRow,

                                        justifyContent:
                                            isCustomer

                                                ? "flex-end"

                                                : "flex-start"

                                    }}

                                >

                                    <div style={{

                                        ...styles.message,

                                        background:
                                            isCustomer

                                                ? "#1e40af"

                                                : "#1e293b"

                                    }}>

                                        <div
                                            style={
                                                styles.messageRole
                                            }
                                        >

                                            {isCustomer

                                                ? "You"

                                                : "ShopMate AI"}

                                        </div>

                                        <div>

                                            {message.text}

                                        </div>

                                        <div
                                            style={
                                                styles.messageTime
                                            }
                                        >

                                            {message.time}

                                        </div>

                                    </div>

                                </div>
                            );
                        })}

                    </div>


                    {/* ==========================
                        CUSTOMER NAME INPUT
                        ========================== */}

                    {requiredField === "name" && (

                        <form

                            style={styles.inputCard}

                            onSubmit={submitCustomerName}

                        >

                            <div style={styles.inputTitle}>

                                Enter Customer Name

                            </div>

                            <p style={styles.inputDescription}>

                                Please enter your name
                                using your keyboard.

                            </p>

                            <div style={styles.pausedBadge}>

                                Microphone paused

                            </div>

                            <label

                                htmlFor="customer-name"

                                style={styles.inputLabel}

                            >

                                Full name

                            </label>

                            <input

                                id="customer-name"

                                ref={nameInputRef}

                                type="text"

                                autoComplete="name"

                                placeholder="Enter your full name"

                                value={customerName}

                                maxLength={80}

                                disabled={inputDisabled}

                                style={styles.input}

                                onChange={event => {

                                    setCustomerName(
                                        event.target.value
                                    );

                                    setInputError("");
                                }}

                            />

                            <div style={styles.inputMeta}>

                                <span>

                                    {customerName.length}/80

                                </span>

                                {nameValid && (

                                    <span
                                        style={styles.validText}
                                    >

                                        Valid name

                                    </span>
                                )}

                            </div>

                            {inputError && (

                                <p style={styles.inputError}>

                                    {inputError}

                                </p>
                            )}

                            <button

                                type="submit"

                                disabled={
                                    !nameValid ||
                                    inputDisabled
                                }

                                style={{

                                    ...styles.submitButton,

                                    opacity:
                                        !nameValid ||
                                        inputDisabled

                                            ? 0.45
                                            : 1

                                }}

                            >

                                {submitting

                                    ? "Submitting..."

                                    : "Submit Name"}

                            </button>

                        </form>
                    )}


                    {/* ==========================
                        MOBILE NUMBER INPUT
                        ========================== */}

                    {requiredField === "phone" && (

                        <form

                            style={styles.inputCard}

                            onSubmit={submitMobileNumber}

                        >

                            <div style={styles.inputTitle}>

                                Enter Mobile Number

                            </div>

                            <p style={styles.inputDescription}>

                                Please enter your 10-digit
                                mobile number using your
                                keyboard.

                            </p>

                            <div style={styles.pausedBadge}>

                                Microphone paused

                            </div>

                            <label

                                htmlFor="mobile-number"

                                style={styles.inputLabel}

                            >

                                Mobile number

                            </label>

                            <div style={styles.phoneRow}>

                                <span style={styles.countryCode}>

                                    +91

                                </span>

                                <input

                                    id="mobile-number"

                                    ref={phoneInputRef}

                                    type="tel"

                                    inputMode="numeric"

                                    autoComplete="tel-national"

                                    placeholder="Enter 10 digits"

                                    value={mobileNumber}

                                    maxLength={10}

                                    disabled={inputDisabled}

                                    style={{

                                        ...styles.input,

                                        flex: 1,

                                        minWidth: 0

                                    }}

                                    onChange={event => {

                                        setMobileNumber(

                                            event.target.value

                                                .replace(
                                                    /\D/g,
                                                    ""
                                                )

                                                .slice(0, 10)
                                        );

                                        setInputError("");
                                    }}

                                />

                            </div>

                            <div style={styles.inputMeta}>

                                <span>

                                    {mobileNumber.length}/10 digits

                                </span>

                                {phoneValid && (

                                    <span
                                        style={styles.validText}
                                    >

                                        Valid number

                                    </span>
                                )}

                            </div>

                            {inputError && (

                                <p style={styles.inputError}>

                                    {inputError}

                                </p>
                            )}

                            <button

                                type="submit"

                                disabled={
                                    !phoneValid ||
                                    inputDisabled
                                }

                                style={{

                                    ...styles.submitButton,

                                    opacity:
                                        !phoneValid ||
                                        inputDisabled

                                            ? 0.45
                                            : 1

                                }}

                            >

                                {submitting

                                    ? "Submitting..."

                                    : "Submit Mobile Number"}

                            </button>

                            <p style={styles.privacyText}>

                                Your mobile number is masked
                                in the conversation transcript.

                            </p>

                        </form>
                    )}


                    {/* ==========================
                        EXAMPLE QUESTIONS
                        ========================== */}

                    {!waitingForKeyboard && (

                        <div style={styles.examples}>

                            <h3 style={styles.exampleHeading}>

                                Try asking ShopMate

                            </h3>

                            {[

                                "What products do you have?",

                                "What is the price of LED bulbs?",

                                "Do you have 2.5 mm copper wire?",

                                "I want to order four LED bulbs."

                            ].map((question, index) => (

                                <div

                                    key={index}

                                    style={styles.exampleItem}

                                >

                                    {question}

                                </div>
                            ))}

                        </div>
                    )}

                </section>

            </main>


            {/* FOOTER */}

            <footer style={styles.footer}>

                <p>

                    ShopMate AI · Local Multimodal
                    Shopping Assistant

                </p>

                <p>

                    Ollama · Qwen2.5 · Whisper ·
                    Silero VAD · Piper · FastAPI ·
                    React Three Fiber · SQLite

                </p>

            </footer>

        </div>
    );
}


// ==========================================
// 15. USER INTERFACE STYLES
// ==========================================

const styles = {

    page: {

        minHeight: "100vh",
        background: "#0f172a",
        color: "#f1f5f9",
        padding: "24px",
        boxSizing: "border-box",
        fontFamily: "Arial, sans-serif"
    },

    header: {

        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        flexWrap: "wrap",
        gap: "20px",
        maxWidth: "1500px",
        margin: "0 auto 24px"
    },

    logo: {

        color: "#38bdf8",
        fontSize: "32px",
        fontWeight: 800,
        letterSpacing: "2px",
        margin: 0
    },

    subtitle: {

        fontSize: "16px",
        color: "#e2e8f0",
        margin: "8px 0"
    },

    shopName: {

        color: "#94a3b8",
        fontSize: "13px",
        margin: 0
    },

    connectionBadge: {

        display: "flex",
        alignItems: "center",
        gap: "9px",
        background: "#1e293b",
        border: "1px solid #334155",
        borderRadius: "30px",
        padding: "10px 16px",
        fontSize: "13px"
    },

    statusDot: {

        width: "10px",
        height: "10px",
        borderRadius: "50%",
        display: "inline-block",
        flexShrink: 0
    },

    dashboard: {

        display: "grid",

        gridTemplateColumns:
            "repeat(auto-fit, minmax(min(100%, 430px), 1fr))",

        gap: "24px",
        maxWidth: "1500px",
        margin: "0 auto",
        alignItems: "start"
    },

    panel: {

        background: "#111827",
        border: "1px solid #334155",
        borderRadius: "18px",
        padding: "20px",
        minWidth: 0,
        boxShadow: "0 10px 30px rgba(0,0,0,0.2)"
    },

    panelHeading: {

        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        marginBottom: "16px",
        gap: "10px"
    },

    heading: {

        fontSize: "20px",
        margin: 0
    },

    tag: {

        color: "#38bdf8",
        background: "#082f49",
        padding: "6px 10px",
        borderRadius: "6px",
        fontSize: "11px",
        fontWeight: "bold"
    },

    avatarContainer: {

        background: "#0b1220",
        borderRadius: "14px",
        overflow: "hidden",
        minHeight: "500px"
    },

    statusContainer: {

        textAlign: "center",
        padding: "20px 0 8px"
    },

    statusLabel: {

        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        gap: "9px",
        fontSize: "18px",
        fontWeight: "bold"
    },

    description: {

        fontSize: "13px",
        color: "#94a3b8",
        margin: "10px 0"
    },

    visualizer: {

        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        gap: "4px",
        height: "48px",
        marginBottom: "12px"
    },

    controls: {

        display: "flex",
        flexWrap: "wrap",
        gap: "12px"
    },

    primaryButton: {

        flex: 1,
        padding: "14px",
        background: "#0284c7",
        color: "white",
        border: "none",
        borderRadius: "9px",
        fontWeight: "bold",
        fontSize: "14px",
        cursor: "pointer"
    },

    stopButton: {

        flex: 1,
        padding: "14px",
        background: "#b91c1c",
        color: "white",
        border: "none",
        borderRadius: "9px",
        fontWeight: "bold",
        fontSize: "14px",
        cursor: "pointer"
    },

    smallButton: {

        background: "#334155",
        color: "#e2e8f0",
        border: "none",
        padding: "8px 12px",
        borderRadius: "6px",
        cursor: "pointer"
    },

    transcript: {

        height: "340px",
        overflowY: "auto",
        background: "#0b1220",
        borderRadius: "12px",
        padding: "15px",
        boxSizing: "border-box"
    },

    emptyState: {

        textAlign: "center",
        color: "#94a3b8",
        padding: "70px 15px",
        lineHeight: 1.6
    },

    messageRow: {

        display: "flex",
        marginBottom: "12px"
    },

    message: {

        maxWidth: "85%",
        padding: "12px 14px",
        borderRadius: "12px",
        fontSize: "14px",
        lineHeight: 1.6,
        overflowWrap: "anywhere"
    },

    messageRole: {

        fontSize: "11px",
        color: "#cbd5e1",
        fontWeight: "bold",
        marginBottom: "5px"
    },

    messageTime: {

        fontSize: "10px",
        color: "#94a3b8",
        marginTop: "7px",
        textAlign: "right"
    },

    inputCard: {

        background: "#172554",
        border: "1px solid #60a5fa",
        borderRadius: "14px",
        padding: "20px",
        marginTop: "18px"
    },

    inputTitle: {

        color: "#93c5fd",
        fontSize: "20px",
        fontWeight: "bold",
        marginBottom: "8px"
    },

    inputDescription: {

        fontSize: "13px",
        lineHeight: 1.5,
        color: "#cbd5e1"
    },

    pausedBadge: {

        display: "inline-block",
        background: "#312e81",
        color: "#c4b5fd",
        fontSize: "12px",
        borderRadius: "6px",
        padding: "6px 10px",
        marginBottom: "16px"
    },

    inputLabel: {

        display: "block",
        fontSize: "13px",
        fontWeight: "bold",
        marginBottom: "8px"
    },

    input: {

        display: "block",
        width: "100%",
        padding: "14px",
        border: "1px solid #64748b",
        borderRadius: "8px",
        background: "#0f172a",
        color: "#ffffff",
        fontSize: "16px",
        outlineColor: "#38bdf8",
        boxSizing: "border-box"
    },

    phoneRow: {

        display: "flex",
        alignItems: "center",
        gap: "10px"
    },

    countryCode: {

        padding: "14px",
        background: "#334155",
        borderRadius: "8px",
        fontWeight: "bold"
    },

    inputMeta: {

        display: "flex",
        justifyContent: "space-between",
        color: "#94a3b8",
        fontSize: "12px",
        margin: "10px 0"
    },

    validText: {

        color: "#4ade80",
        fontWeight: "bold"
    },

    inputError: {

        color: "#fca5a5",
        fontSize: "13px"
    },

    submitButton: {

        width: "100%",
        background: "#2563eb",
        color: "white",
        padding: "14px",
        border: "none",
        borderRadius: "8px",
        fontSize: "14px",
        fontWeight: "bold",
        cursor: "pointer",
        marginTop: "8px"
    },

    privacyText: {

        color: "#94a3b8",
        fontSize: "11px",
        marginBottom: 0,
        lineHeight: 1.5
    },

    examples: {

        marginTop: "18px"
    },

    exampleHeading: {

        color: "#cbd5e1",
        fontSize: "14px",
        marginBottom: "10px"
    },

    exampleItem: {

        background: "#1e293b",
        borderRadius: "7px",
        padding: "10px",
        marginBottom: "8px",
        fontSize: "12px",
        color: "#cbd5e1"
    },

    errorBox: {

        maxWidth: "1450px",
        margin: "0 auto 18px",
        padding: "14px",
        background: "#450a0a",
        color: "#fecaca",
        border: "1px solid #991b1b",
        borderRadius: "9px",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "12px"
    },

    footer: {

        textAlign: "center",
        color: "#64748b",
        fontSize: "12px",
        lineHeight: 1.6,
        marginTop: "28px"
    }
};
