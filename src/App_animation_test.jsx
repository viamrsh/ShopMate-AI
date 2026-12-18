
import React, { useState } from "react";
import Avatar from "./components/Avatar";

export default function App() {

  const [status, setStatus] = useState("idle");

  const states = [
    {
      name: "Idle",
      value: "idle",
      color: "#64748B",
      description: "Ready to assist you"
    },
    {
      name: "Listening",
      value: "listening",
      color: "#22C55E",
      description: "Listening to your voice"
    },
    {
      name: "Thinking",
      value: "thinking",
      color: "#F59E0B",
      description: "Processing your request"
    },
    {
      name: "Speaking",
      value: "speaking",
      color: "#3B82F6",
      description: "Responding to your request"
    }
  ];

  const current = states.find(
    item => item.value === status
  );

  return (

    <main
      style={{
        minHeight: "100vh",
        background: "#080F1C",
        color: "#FFFFFF",
        fontFamily: "Arial, sans-serif",
        padding: "30px",
        boxSizing: "border-box"
      }}
    >

      <div
        style={{
          maxWidth: "850px",
          margin: "auto"
        }}
      >

        {/* HEADER */}

        <header
          style={{
            marginBottom: "25px"
          }}
        >

          <h1
            style={{
              fontSize: "36px",
              marginBottom: "8px"
            }}
          >
            ShopMate AI
          </h1>

          <p
            style={{
              color: "#94A3B8",
              fontSize: "17px"
            }}
          >
            Sri Lakshmi Agencies |
            Virtual Shopping Assistant
          </p>

        </header>


        {/* 3D AVATAR */}

        <Avatar status={status} />


        {/* CURRENT STATUS */}

        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "10px",
            marginTop: "25px"
          }}
        >

          <span
            style={{
              width: "12px",
              height: "12px",
              borderRadius: "50%",
              background: current.color,
              boxShadow: `0 0 12px ${current.color}`
            }}
          />

          <strong
            style={{
              color: current.color,
              fontSize: "18px"
            }}
          >
            {current.name}
          </strong>

        </div>


        {/* STATUS DESCRIPTION */}

        <p
          style={{
            textAlign: "center",
            color: "#94A3B8",
            marginBottom: "25px"
          }}
        >
          {current.description}
        </p>


        {/* ANIMATION CONTROL BUTTONS */}

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "12px"
          }}
        >

          {states.map(item => (

            <button
              key={item.value}
              onClick={() => setStatus(item.value)}
              style={{
                padding: "14px 25px",
                background:
                  status === item.value
                    ? item.color
                    : "#1E293B",
                color: "#FFFFFF",
                border: "1px solid #334155",
                borderRadius: "12px",
                cursor: "pointer",
                fontSize: "15px",
                fontWeight: "bold",
                transition: "all 0.2s ease"
              }}
            >
              {item.name}
            </button>

          ))}

        </div>


        {/* SYSTEM INFORMATION */}

        <div
          style={{
            marginTop: "30px",
            background: "#111C2E",
            padding: "20px",
            borderRadius: "15px",
            border: "1px solid #26354A"
          }}
        >

          <h3 style={{ marginTop: 0 }}>
            Avatar System
          </h3>

          <p style={{ color: "#94A3B8" }}>
            Rendering Engine: Three.js
          </p>

          <p style={{ color: "#94A3B8" }}>
            Animation: React Three Fiber
          </p>

          <p style={{ color: "#94A3B8" }}>
            Mode: Local Animation Testing
          </p>

          <p style={{ color: "#94A3B8" }}>
            AI Backend: Integration Pending
          </p>

        </div>


        {/* FOOTER */}

        <p
          style={{
            textAlign: "center",
            color: "#64748B",
            marginTop: "24px",
            fontSize: "13px"
          }}
        >
          ShopMate AI | Local Conversational Avatar
        </p>

      </div>

    </main>

  );

}
