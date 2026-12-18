import React, { useEffect, useRef, useState } from "react";
import { Room, RoomEvent, Track } from "livekit-client";
import { Mic, MicOff, Phone, PhoneOff, Package, ClipboardList, ShoppingBag, Volume2, CircleHelp, RefreshCw } from "lucide-react";

const API = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export default function App() {
  const [room, setRoom] = useState(null);
  const [connected, setConnected] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [muted, setMuted] = useState(false);
  const [status, setStatus] = useState("Ready to talk");
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [tab, setTab] = useState("products");
  const [error, setError] = useState("");
  const videoRef = useRef(null);
  const audioRef = useRef(null);

  async function loadData() {
    try {
      const [p, o] = await Promise.all([
        fetch(`${API}/api/products`).then(r => r.json()),
        fetch(`${API}/api/orders`).then(r => r.json())
      ]);
      setProducts(Array.isArray(p) ? p : []);
      setOrders(Array.isArray(o) ? o : []);
    } catch {
      setError("Could not reach the API. Start the backend at localhost:8000.");
    }
  }

  useEffect(() => { loadData(); }, []);

  function attachTrack(track) {
    if (track.kind === Track.Kind.Video && videoRef.current) {
      track.attach(videoRef.current);
    }
    if (track.kind === Track.Kind.Audio && audioRef.current) {
      track.attach(audioRef.current);
    }
  }

  async function startConversation() {
    setConnecting(true);
    setError("");
    setStatus("Connecting to ShopMate…");
    let newRoom;
    try {
      const tokenRes = await fetch(`${API}/api/token`, { method: "POST" });
      if (!tokenRes.ok) throw new Error((await tokenRes.json()).detail || "Could not create LiveKit token.");
      const data = await tokenRes.json();

      newRoom = new Room({ adaptiveStream: true, dynacast: true });
      newRoom.on(RoomEvent.TrackSubscribed, (track) => attachTrack(track));
      newRoom.on(RoomEvent.TrackUnsubscribed, (track) => track.detach());
      newRoom.on(RoomEvent.Connected, () => {
        setConnected(true);
        setStatus("Connected — speak naturally");
      });
      newRoom.on(RoomEvent.Disconnected, () => {
        setConnected(false);
        setStatus("Conversation ended");
      });
      newRoom.on(RoomEvent.ParticipantConnected, () => setStatus("ShopMate is joining…"));
      newRoom.on(RoomEvent.TrackPublished, () => {});
      newRoom.on(RoomEvent.DataReceived, (payload) => {
        try {
          const msg = new TextDecoder().decode(payload);
          if (msg) setStatus("ShopMate is listening and responding");
        } catch {}
      });

      await newRoom.connect(data.serverUrl, data.participantToken);
      await newRoom.localParticipant.setMicrophoneEnabled(true);
      setRoom(newRoom);
      setConnected(true);
      setStatus("Connected — speak naturally");
    } catch (e) {
      if (newRoom) await newRoom.disconnect();
      setError(e.message || "Connection failed.");
      setStatus("Not connected");
    } finally {
      setConnecting(false);
    }
  }

  async function endConversation() {
    if (room) await room.disconnect();
    setRoom(null);
    setConnected(false);
    setStatus("Conversation ended");
    await loadData();
  }

  async function toggleMic() {
    if (!room) return;
    const next = !muted;
    await room.localParticipant.setMicrophoneEnabled(!next);
    setMuted(next);
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand"><div className="brand-mark">S</div><div><strong>ShopMate <span>AI</span></strong><small>VIRTUAL SHOP ASSISTANT</small></div></div>
        <div className="top-actions"><span className={`live-dot ${connected ? "on" : ""}`}></span><span>{connected ? "LIVE SESSION" : "OFFLINE"}</span><button className="refresh" onClick={loadData} title="Refresh data"><RefreshCw size={16}/></button></div>
      </header>

      <main className="layout">
        <section className="main-column">
          <div className="intro"><div className="eyebrow">YOUR DIGITAL SHOP REPRESENTATIVE</div><h1>How can I help<br/><em>you today?</em></h1><p>Talk naturally. Ask about products, availability, pricing or create an order request.</p></div>

          <div className="avatar-card">
            <div className="avatar-top"><div><span className="status-pill"><i></i>{status}</span><h2>Meet ShopMate</h2><p>Your friendly virtual shop assistant</p></div><div className="ai-tag">AI AVATAR</div></div>
            <div className="avatar-stage">
              <video ref={videoRef} autoPlay playsInline className="avatar-video" />
              {!connected && <div className="avatar-placeholder"><div className="avatar-orb"><div className="face"><span></span><span></span><b></b></div></div><strong>Your virtual shop assistant</strong><small>Start a conversation to bring the avatar to life</small></div>}
              <audio ref={audioRef} autoPlay />
              {connected && <div className="speaking-indicator"><span></span><span></span><span></span><label>LIVE</label></div>}
            </div>
            <div className="controls">
              {!connected ? <button className="start-btn" disabled={connecting} onClick={startConversation}><Phone size={18}/>{connecting ? "Connecting…" : "Start conversation"}</button> : <>
                <button className={`mic-btn ${muted ? "muted" : ""}`} onClick={toggleMic}>{muted ? <MicOff size={19}/> : <Mic size={19}/>}<span>{muted ? "Unmute" : "Mute"}</span></button>
                <button className="end-btn" onClick={endConversation}><PhoneOff size={18}/>End conversation</button>
              </>}
            </div>
            {error && <div className="error">{error}</div>}
            <div className="privacy-note"><Volume2 size={14}/> Your microphone is used only during the live conversation.</div>
          </div>

          <div className="suggestions"><div className="section-label">TRY ASKING</div><div className="chips"><span>Do you have copper wire?</span><span>What is in stock?</span><span>I want to place an order</span></div></div>
        </section>

        <aside className="side-column">
          <div className="side-heading"><div><div className="eyebrow">SHOP OVERVIEW</div><h2>Store workspace</h2></div><div className="store-icon"><ShoppingBag size={20}/></div></div>
          <div className="stat-grid"><div className="stat-card"><Package size={17}/><strong>{products.length}</strong><small>Active products</small></div><div className="stat-card"><ClipboardList size={17}/><strong>{orders.length}</strong><small>Order requests</small></div></div>
          <div className="data-card">
            <div className="tabs"><button className={tab === "products" ? "active" : ""} onClick={() => setTab("products")}>Inventory</button><button className={tab === "orders" ? "active" : ""} onClick={() => setTab("orders")}>Orders</button></div>
            {tab === "products" ? <div className="data-list">{products.map(p => <div className="data-row" key={p.id}><div className="item-icon"><Package size={16}/></div><div className="item-info"><strong>{p.name}</strong><small>₹{Number(p.price).toFixed(2)} / {p.unit}</small></div><span className="stock">{p.stock} {p.unit}</span></div>)}{!products.length && <p className="empty">No products found.</p>}</div> : <div className="data-list">{orders.map(o => <div className="order-row" key={o.id}><div><strong>#{o.id} · {o.product_name}</strong><small>{o.customer_name} · {o.quantity} {o.unit}</small></div><span className="order-status">{o.status}</span></div>)}{!orders.length && <p className="empty">No order requests yet.</p>}</div>}
          </div>
          <div className="help-card"><CircleHelp size={18}/><div><strong>Need help?</strong><p>Ask ShopMate about products or stock. It will prepare an order request after your confirmation.</p></div></div>
          <p className="demo-note">Demo inventory only · Verify all prices and stock with shop staff before fulfilment.</p>
        </aside>
      </main>
      <footer>SHOPMATE AI <span>·</span> REAL-TIME CONVERSATIONAL AVATAR</footer>
    </div>
  );
}
