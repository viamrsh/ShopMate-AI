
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
    color: "#94A3B8",
    description: "Start a conversation with ShopMate."
  },

  listening: {
    label: "Listening",
    color: "#22C55E",
    description: "Speak naturally. I am listening."
  },

  thinking: {
    label: "Thinking",
    color: "#F59E0B",
    description: "Understanding your request..."
  },

  speaking: {
    label: "Speaking",
    color: "#38BDF8",
    description: "ShopMate is responding."
  }
};


// ==========================================
// 2. MAIN APPLICATION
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

  // Mobile number states

  const [phoneRequired, setPhoneRequired] = useState(false);
  const [mobileNumber, setMobileNumber] = useState("");
  const [phoneError, setPhoneError] = useState("");
  const [phoneSubmitting, setPhoneSubmitting] = useState(false);

  // References

  const socketRef = useRef(null);
  const transcriptRef = useRef(null);
  const phoneInputRef = useRef(null);


  // ========================================
  // 3. WEBSOCKET CONNECTION
  // ========================================

  useEffect(() => {

    let disposed = false;
    let reconnectTimer = null;

    function connectWebSocket() {

      if (disposed) return;

      const ws = new WebSocket(WS_URL);

      socketRef.current = ws;

      function isCurrentSocket() {
        return !disposed && socketRef.current === ws;
      }

      ws.onopen = () => {

        if (!isCurrentSocket()) return;

        console.log("[WEBSOCKET] Connected");

        setConnected(true);
        setError("");
      };


      ws.onmessage = (event) => {

        if (!isCurrentSocket()) return;

        try {

          const data = JSON.parse(event.data);

          // Avatar status

          if (data.type === "status") {

            setStatus(data.status);

            if (data.status !== "speaking") {
              setAudioLevel(0);
            }
          }


          // Audio amplitude

          else if (data.type === "audio_level") {

            const level = Number(data.level);

            setAudioLevel(
              Number.isFinite(level)
                ? Math.max(0, Math.min(1, level))
                : 0
            );
          }


          // Conversation transcript

          else if (data.type === "transcript") {

            let messageText = String(data.text || "");

            // Mask contiguous Indian mobile numbers
            // in the visible transcript.

            messageText = messageText.replace(
              /\b[6-9]\d{9}\b/g,
              (number) => "********" + number.slice(-2)
            );

            setMessages(previous => [
              ...previous,
              {
                role: data.role,
                text: messageText,
                time: new Date().toLocaleTimeString()
              }
            ]);
          }


          // Conversation session

          else if (data.type === "session") {

            setActive(Boolean(data.active));
            setStarting(false);

            if (!data.active) {

              setStopping(false);
              setStatus("idle");
              setAudioLevel(0);

              setPhoneRequired(false);
              setMobileNumber("");
              setPhoneError("");
              setPhoneSubmitting(false);
            }
          }


          // Backend requests keyboard input

          else if (data.type === "input_required") {

            if (data.field === "phone") {

              setPhoneRequired(true);
              setPhoneSubmitting(false);
              setPhoneError("");
              setMobileNumber("");
            }
          }


          // Backend accepts mobile number

          else if (data.type === "input_accepted") {

            if (data.field === "phone") {

              setPhoneRequired(false);
              setPhoneSubmitting(false);
              setPhoneError("");
              setMobileNumber("");
            }
          }


          // Backend rejects mobile number

          else if (data.type === "input_error") {

            if (data.field === "phone") {

              setPhoneRequired(true);
              setPhoneSubmitting(false);

              setPhoneError(
                data.message ||
                "Please enter a valid mobile number."
              );
            }
          }


          // Backend cancels keyboard input

          else if (data.type === "input_cancelled") {

            setPhoneRequired(false);
            setPhoneSubmitting(false);
            setPhoneError("");
            setMobileNumber("");
          }


          // General backend error

          else if (data.type === "error") {

            setError(
              data.message || "An error occurred."
            );

            setStarting(false);
            setStopping(false);
            setPhoneSubmitting(false);
          }

        } catch (err) {

          console.error(
            "[WEBSOCKET] Invalid message:",
            err
          );
        }
      };


      ws.onerror = () => {

        if (!isCurrentSocket()) return;

        setError(
          "Cannot connect to the avatar server."
        );

        setConnected(false);
        setStarting(false);
        setPhoneSubmitting(false);
      };


      ws.onclose = () => {

        if (!isCurrentSocket()) return;

        console.log("[WEBSOCKET] Disconnected");

        setConnected(false);
        setActive(false);
        setStarting(false);
        setStopping(false);
        setStatus("idle");
        setAudioLevel(0);

        setPhoneRequired(false);
        setPhoneSubmitting(false);
        setMobileNumber("");
        setPhoneError("");

        if (!disposed) {

          reconnectTimer = setTimeout(
            connectWebSocket,
            3000
          );
        }
      };
    }


    connectWebSocket();


    // Cleanup prevents duplicate WebSocket connections

    return () => {

      disposed = true;

      clearTimeout(reconnectTimer);

      const ws = socketRef.current;

      if (ws) {

        ws.onopen = null;
        ws.onmessage = null;
        ws.onerror = null;
        ws.onclose = null;

        ws.close();
      }

      socketRef.current = null;
    };

  }, []);


  // ========================================
  // 4. AUTOMATIC TRANSCRIPT SCROLL
  // ========================================

  useEffect(() => {

    if (transcriptRef.current) {

      transcriptRef.current.scrollTop =
        transcriptRef.current.scrollHeight;
    }

  }, [messages, phoneRequired]);


  // ========================================
  // 5. AUTOMATIC KEYBOARD FOCUS
  // ========================================

  useEffect(() => {

    if (phoneRequired && phoneInputRef.current) {

      phoneInputRef.current.focus();
    }

  }, [phoneRequired]);


  // ========================================
  // 6. SEND WEBSOCKET MESSAGE
  // ========================================

  function sendMessage(payload) {

    const ws = socketRef.current;

    if (!ws || ws.readyState !== WebSocket.OPEN) {

      setError("Avatar server is not connected.");

      return false;
    }

    try {

      ws.send(JSON.stringify(payload));

      return true;

    } catch (err) {

      setError("Unable to send message.");

      return false;
    }
  }


  // ========================================
  // 7. START CONVERSATION
  // ========================================

  function startConversation() {

    if (!connected || active || starting) {
      return;
    }

    setError("");
    setMessages([]);

    setPhoneRequired(false);
    setMobileNumber("");
    setPhoneError("");
    setPhoneSubmitting(false);

    setStarting(true);

    const sent = sendMessage({
      action: "start"
    });

    if (!sent) {
      setStarting(false);
    }
  }


  // ========================================
  // 8. STOP CONVERSATION
  // ========================================

  function stopConversation() {

    if (!connected || !active || stopping) {
      return;
    }

    setStopping(true);

    const sent = sendMessage({
      action: "stop"
    });

    if (!sent) {

      setStopping(false);
    }
  }


  // ========================================
  // 9. MOBILE NUMBER VALIDATION
  // ========================================

  const isValidMobileNumber =
    /^[6-9]\d{9}$/.test(mobileNumber);


  function handleMobileChange(event) {

    const value = event.target.value
      .replace(/\D/g, "")
      .slice(0, 10);

    setMobileNumber(value);
    setPhoneError("");
  }


  // ========================================
  // 10. SUBMIT MOBILE NUMBER
  // ========================================

  function submitMobileNumber(event) {

    event.preventDefault();

    if (!connected || !active || !phoneRequired) {

      setPhoneError(
        "The mobile number is not currently requested."
      );

      return;
    }

    if (phoneSubmitting || stopping) {
      return;
    }

    if (!isValidMobileNumber) {

      setPhoneError(
        "Enter a valid 10-digit Indian mobile number."
      );

      return;
    }

    setPhoneError("");
    setPhoneSubmitting(true);

    const sent = sendMessage({
      action: "submit_phone",
      phone: mobileNumber
    });

    if (!sent) {

      setPhoneSubmitting(false);

      setPhoneError(
        "Submission failed. Please try again."
      );
    }
  }


  // ========================================
  // 11. DISPLAY STATUS
  // ========================================

  const currentStatus =
    STATUS_INFO[status] || STATUS_INFO.idle;

  const waitingForPhone =
    phoneRequired && status !== "speaking";

  const displayStatus = waitingForPhone
    ? {
        label: "Waiting for keyboard input",
        color: "#A78BFA",
        description:
          "Please enter your mobile number."
      }
    : currentStatus;


  // ========================================
  // 12. USER INTERFACE
  // ========================================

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

          <p style={styles.company}>
            Sri Lakshmi Agencies · Krishnagiri
          </p>

        </div>

        <div style={styles.connectionBadge}>

          <span
            style={{
              ...styles.connectionDot,
              background: connected
                ? "#22C55E"
                : "#EF4444"
            }}
          />

          <span
            style={{
              color: connected
                ? "#22C55E"
                : "#EF4444"
            }}
          >
            {connected
              ? "Backend connected"
              : "Backend disconnected"}
          </span>

        </div>

      </header>


      {/* ERROR MESSAGE */}

      {error && (

        <div style={styles.errorBanner}>

          {error}

          <button
            style={styles.dismissButton}
            onClick={() => setError("")}
          >
            ×
          </button>

        </div>
      )}


      {/* MAIN DASHBOARD */}

      <main style={styles.dashboard}>


        {/* LEFT PANEL: AVATAR */}

        <section style={styles.panel}>

          <div style={styles.panelHeader}>

            <h2 style={styles.panelTitle}>
              Virtual Shopping Assistant
            </h2>

            <span style={styles.liveLabel}>
              LOCAL AI
            </span>

          </div>


          {/* 3D AVATAR */}

          <div style={styles.avatarContainer}>

            <Avatar
              status={waitingForPhone ? "idle" : status}
              audioLevel={audioLevel}
            />

          </div>


          {/* AVATAR STATUS */}

          <div style={styles.statusContainer}>

            <div
              style={{
                ...styles.statusDot,
                background: displayStatus.color,
                boxShadow:
                  `0 0 14px ${displayStatus.color}`
              }}
            />

            <span
              style={{
                color: displayStatus.color,
                fontWeight: "600"
              }}
            >
              {displayStatus.label}
            </span>

          </div>

          <p style={styles.statusDescription}>

            {displayStatus.description}

          </p>


          {/* AUDIO VISUALIZER */}

          <div style={styles.visualizer}>

            {Array.from({ length: 25 }).map(
              (_, index) => {

                const height =
                  status === "speaking"
                    ? 5 +
                      audioLevel *
                      42 *
                      (
                        0.4 +
                        Math.abs(
                          Math.sin(index * 1.7)
                        ) * 0.6
                      )
                    : 5;

                return (

                  <div
                    key={index}
                    style={{
                      width: "5px",
                      height: `${height}px`,
                      borderRadius: "5px",
                      background:
                        status === "speaking"
                          ? "#38BDF8"
                          : "#475569",
                      transition:
                        "height 0.05s linear"
                    }}
                  />
                );
              }
            )}

          </div>


          {/* START AND STOP BUTTONS */}

          <div style={styles.buttonRow}>

            <button

              onClick={startConversation}

              disabled={
                !connected ||
                active ||
                starting
              }

              style={{
                ...styles.startButton,
                opacity:
                  !connected || active || starting
                    ? 0.45
                    : 1
              }}

            >

              {starting
                ? "Starting..."
                : "🎙 Start Conversation"}

            </button>


            <button

              onClick={stopConversation}

              disabled={
                !connected ||
                !active ||
                stopping
              }

              style={{
                ...styles.stopButton,
                opacity:
                  !connected || !active || stopping
                    ? 0.45
                    : 1
              }}

            >

              {stopping
                ? "Stopping..."
                : "■ Stop Conversation"}

            </button>

          </div>

        </section>


        {/* RIGHT PANEL: CONVERSATION */}

        <section style={styles.panel}>

          <div style={styles.panelHeader}>

            <h2 style={styles.panelTitle}>
              Live Conversation
            </h2>

            <button
              style={styles.clearButton}
              onClick={() => setMessages([])}
            >
              Clear
            </button>

          </div>


          {/* CONVERSATION TRANSCRIPT */}

          <div
            ref={transcriptRef}
            style={styles.transcript}
          >

            {messages.length === 0 && (

              <div style={styles.emptyState}>

                <div style={{ fontSize: "42px" }}>
                  💬
                </div>

                <h3>Welcome to ShopMate AI</h3>

                <p>
                  Start a conversation to explore
                  products and place orders.
                </p>

              </div>
            )}


            {messages.map((message, index) => (

              <div

                key={index}

                style={{
                  display: "flex",
                  justifyContent:
                    message.role === "customer"
                      ? "flex-end"
                      : "flex-start",
                  marginBottom: "16px"
                }}

              >

                <div

                  style={{
                    ...styles.messageBubble,

                    background:
                      message.role === "customer"
                        ? "#164E63"
                        : "#334155"
                  }}

                >

                  <div style={styles.messageHeader}>

                    <strong>

                      {message.role === "customer"
                        ? "You"
                        : "ShopMate AI"}

                    </strong>

                    <span style={styles.messageTime}>

                      {message.time}

                    </span>

                  </div>

                  <div style={styles.messageText}>

                    {message.text}

                  </div>

                </div>

              </div>

            ))}

          </div>


          {/* =================================
              MOBILE NUMBER INPUT SECTION
              Appears only when requested
              by the backend
          ================================== */}

          {phoneRequired && (

            <form

              onSubmit={submitMobileNumber}

              style={styles.phoneCard}

            >

              <div style={styles.phoneTitle}>

                📱 Enter Mobile Number

              </div>

              <p style={styles.phoneDescription}>

                Please enter your 10-digit mobile
                number using your keyboard.

              </p>

              <label
                htmlFor="mobileNumber"
                style={styles.inputLabel}
              >
                Mobile number
              </label>


              <div style={styles.phoneInputRow}>

                <span style={styles.countryCode}>
                  +91
                </span>

                <input

                  id="mobileNumber"

                  ref={phoneInputRef}

                  type="tel"

                  inputMode="numeric"

                  autoComplete="tel-national"

                  maxLength={10}

                  placeholder="Enter 10 digits"

                  value={mobileNumber}

                  onChange={handleMobileChange}

                  disabled={
                    phoneSubmitting || stopping
                  }

                  style={styles.phoneInput}

                />

              </div>


              <div style={styles.phoneMeta}>

                <span>

                  {mobileNumber.length}/10 digits

                </span>

                {isValidMobileNumber && (

                  <span style={{ color: "#22C55E" }}>

                    ✓ Valid number

                  </span>

                )}

              </div>


              {phoneError && (

                <p style={styles.phoneError}>

                  {phoneError}

                </p>

              )}


              <button

                type="submit"

                disabled={
                  !isValidMobileNumber ||
                  phoneSubmitting ||
                  !connected ||
                  !active ||
                  stopping
                }

                style={{

                  ...styles.submitPhoneButton,

                  opacity:
                    !isValidMobileNumber ||
                    phoneSubmitting ||
                    !connected ||
                    !active ||
                    stopping
                      ? 0.45
                      : 1

                }}

              >

                {phoneSubmitting
                  ? "Submitting..."
                  : "Submit Mobile Number"}

              </button>


              <p style={styles.privacyNote}>

                Your number is used for order
                processing.

              </p>

            </form>

          )}


          {/* EXAMPLE QUESTIONS */}

          {!phoneRequired && (

            <div style={styles.examples}>

              <h3 style={styles.exampleTitle}>

                Try saying:

              </h3>

              {[
                "What products do you have?",
                "What is the price of an LED bulb?",
                "I want 5 metres of 2.5 mm copper wire.",
                "Confirm order",
                "Cancel order"
              ].map((question, index) => (

                <div
                  key={index}
                  style={styles.exampleItem}
                >

                  <span style={{ color: "#38BDF8" }}>
                    ›
                  </span>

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

          Powered by Ollama · Whisper · Silero VAD
          · Piper TTS · SQLite · Three.js

        </p>

        <p>

          ShopMate AI — Local Multimodal
          Conversational Agent

        </p>

      </footer>

    </div>

  );
}


// ==========================================
// 13. STYLES
// ==========================================

const styles = {

  page: {
    minHeight: "100vh",
    width: "100%",
    boxSizing: "border-box",
    background: "#0F172A",
    color: "#F8FAFC",
    fontFamily: "Arial, sans-serif",
    padding: "24px"
  },

  header: {
    maxWidth: "1450px",
    margin: "0 auto 25px",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    flexWrap: "wrap",
    gap: "20px"
  },

  logo: {
    fontSize: "32px",
    fontWeight: "800",
    letterSpacing: "2px",
    color: "#38BDF8",
    margin: "0 0 8px"
  },

  subtitle: {
    color: "#CBD5E1",
    fontSize: "16px",
    margin: "5px 0"
  },

  company: {
    color: "#94A3B8",
    fontSize: "13px",
    margin: "5px 0"
  },

  connectionBadge: {
    display: "flex",
    alignItems: "center",
    gap: "10px",
    background: "#1E293B",
    padding: "12px 18px",
    borderRadius: "10px",
    fontSize: "13px",
    fontWeight: "600"
  },

  connectionDot: {
    width: "10px",
    height: "10px",
    borderRadius: "50%"
  },

  dashboard: {
    maxWidth: "1450px",
    margin: "auto",
    display: "grid",
    gridTemplateColumns:
      "repeat(auto-fit, minmax(min(100%, 480px), 1fr))",
    gap: "24px",
    alignItems: "start"
  },

  panel: {
    minWidth: 0,
    background: "#1E293B",
    border: "1px solid #334155",
    borderRadius: "18px",
    padding: "20px",
    boxShadow: "0 8px 24px rgba(0,0,0,0.2)"
  },

  panelHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: "10px",
    marginBottom: "20px"
  },

  panelTitle: {
    fontSize: "19px",
    margin: 0,
    color: "#F8FAFC"
  },

  liveLabel: {
    fontSize: "11px",
    color: "#38BDF8",
    background: "#0F172A",
    borderRadius: "6px",
    padding: "6px 10px"
  },

  avatarContainer: {
    width: "100%",
    height: "500px",
    background: "#111827",
    borderRadius: "14px",
    overflow: "hidden"
  },

  statusContainer: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    gap: "10px",
    marginTop: "20px"
  },

  statusDot: {
    width: "12px",
    height: "12px",
    borderRadius: "50%"
  },

  statusDescription: {
    textAlign: "center",
    color: "#94A3B8",
    fontSize: "14px",
    marginTop: "10px"
  },

  visualizer: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    gap: "5px",
    height: "55px",
    margin: "12px 0"
  },

  buttonRow: {
    display: "flex",
    flexWrap: "wrap",
    gap: "12px"
  },

  startButton: {
    flex: "1 1 180px",
    background: "#16A34A",
    color: "white",
    border: "none",
    padding: "15px",
    borderRadius: "10px",
    fontSize: "14px",
    fontWeight: "600",
    cursor: "pointer"
  },

  stopButton: {
    flex: "1 1 180px",
    background: "#DC2626",
    color: "white",
    border: "none",
    padding: "15px",
    borderRadius: "10px",
    fontSize: "14px",
    fontWeight: "600",
    cursor: "pointer"
  },

  clearButton: {
    background: "#334155",
    color: "#CBD5E1",
    border: "none",
    padding: "8px 14px",
    borderRadius: "7px",
    cursor: "pointer"
  },

  transcript: {
    height: "420px",
    overflowY: "auto",
    background: "#0F172A",
    borderRadius: "12px",
    padding: "16px"
  },

  emptyState: {
    textAlign: "center",
    color: "#94A3B8",
    padding: "90px 15px",
    lineHeight: "1.6"
  },

  messageBubble: {
    maxWidth: "85%",
    padding: "12px 15px",
    borderRadius: "12px",
    overflowWrap: "anywhere"
  },

  messageHeader: {
    display: "flex",
    justifyContent: "space-between",
    flexWrap: "wrap",
    alignItems: "center",
    gap: "15px",
    fontSize: "12px",
    marginBottom: "8px",
    color: "#7DD3FC"
  },

  messageTime: {
    color: "#94A3B8",
    fontSize: "10px"
  },

  messageText: {
    color: "#F8FAFC",
    fontSize: "14px",
    lineHeight: "1.6",
    whiteSpace: "pre-wrap"
  },

  phoneCard: {
    marginTop: "20px",
    padding: "20px",
    background: "#172554",
    border: "1px solid #60A5FA",
    borderRadius: "14px"
  },

  phoneTitle: {
    color: "#93C5FD",
    fontSize: "19px",
    fontWeight: "700"
  },

  phoneDescription: {
    color: "#CBD5E1",
    fontSize: "14px",
    lineHeight: "1.5"
  },

  inputLabel: {
    display: "block",
    fontSize: "13px",
    color: "#CBD5E1",
    marginBottom: "8px"
  },

  phoneInputRow: {
    display: "flex",
    alignItems: "center",
    background: "#0F172A",
    border: "1px solid #64748B",
    borderRadius: "10px",
    overflow: "hidden"
  },

  countryCode: {
    padding: "15px",
    color: "#CBD5E1",
    background: "#334155",
    fontWeight: "600"
  },

  phoneInput: {
    flex: 1,
    minWidth: 0,
    width: "100%",
    border: "none",
    outline: "none",
    padding: "15px",
    background: "#0F172A",
    color: "#FFFFFF",
    fontSize: "18px",
    letterSpacing: "2px"
  },

  phoneMeta: {
    display: "flex",
    justifyContent: "space-between",
    gap: "10px",
    marginTop: "8px",
    fontSize: "12px",
    color: "#94A3B8"
  },

  phoneError: {
    color: "#FCA5A5",
    fontSize: "13px"
  },

  submitPhoneButton: {
    width: "100%",
    marginTop: "16px",
    padding: "14px",
    border: "none",
    borderRadius: "9px",
    background: "#2563EB",
    color: "white",
    fontWeight: "700",
    fontSize: "14px",
    cursor: "pointer"
  },

  privacyNote: {
    color: "#94A3B8",
    fontSize: "11px",
    textAlign: "center",
    marginBottom: 0
  },

  examples: {
    marginTop: "20px",
    padding: "16px",
    background: "#0F172A",
    borderRadius: "10px"
  },

  exampleTitle: {
    color: "#CBD5E1",
    fontSize: "14px",
    margin: "0 0 12px"
  },

  exampleItem: {
    display: "flex",
    gap: "10px",
    color: "#94A3B8",
    fontSize: "13px",
    padding: "6px 0",
    lineHeight: "1.5"
  },

  errorBanner: {
    maxWidth: "1450px",
    margin: "0 auto 20px",
    padding: "14px",
    borderRadius: "10px",
    background: "#7F1D1D",
    color: "#FECACA",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between"
  },

  dismissButton: {
    background: "transparent",
    color: "#FFFFFF",
    border: "none",
    fontSize: "22px",
    cursor: "pointer"
  },

  footer: {
    textAlign: "center",
    color: "#64748B",
    fontSize: "12px",
    marginTop: "30px",
    lineHeight: "1.6"
  }

};
