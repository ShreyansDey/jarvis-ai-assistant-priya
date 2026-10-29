# 07. Mobile & Remote Cross-Device Integration Specification

---

## 1. Vision & Cross-Device Scope

Connecting Neumotron to your phone creates a unified, ambient intelligence that bridges your desktop workstation and your pocket device:

1. **Desktop $\rightarrow$ Mobile (Outbound)**: Neumotron can send proactive alerts, summaries, and notifications to your phone when you are away from your desk.
2. **Mobile $\rightarrow$ Desktop (Inbound)**: You can speak or text Neumotron from your phone to check PC tasks, trigger downloads, launch games/servers, or lock your workstation remotely.
3. **Deep Mobile Agency**: Neumotron can read your phone's battery level, query notifications, and synchronize reminders across devices.

---

## 2. Multi-Tier Mobile Architecture

To build this without needing to write complex native Swift/Java code from scratch on day one, Neumotron supports a **progressive 3-tier mobile bridge**:

```text
+-----------------------------------------------------------------------------+
|                          TIER 1: TELEGRAM BOT GATEWAY                       |
|  * Fastest to launch (Zero mobile code required)                            |
|  * Send voice notes & text to Neumotron; receive proactive voice/audio notes|
|  * Runs completely securely over Telegram Bot API                           |
+-----------------------------------------------------------------------------+
                                      │
                                      ▼
+-----------------------------------------------------------------------------+
|                          TIER 2: HTML5/CSS3 MOBILE PWA                      |
|  * Responsive mobile HUD installed directly to Android / iOS home screen    |
|  * Real-time WebSocket connection to Desktop FastAPI backend                |
|  * Full animated holographic visualizer, telemetry gauges, and voice input  |
+-----------------------------------------------------------------------------+
                                      │
                                      ▼
+-----------------------------------------------------------------------------+
|                  TIER 3: NATIVE ANDROID BRIDGE (Termux / Kotlin)            |
|  * Deep phone hardware integration                                          |
|  * Read phone battery, mirror Android notifications, send SMS, read clipboard|
|  * Communicates with desktop backend over private Tailscale mesh network    |
+-----------------------------------------------------------------------------+
```

---

## 3. Secure Networking: The Tailscale Mesh Protocol

Traditional remote access requires complex router port forwarding, DDNS, and exposes your home PC to malicious internet bots. Neumotron uses **Tailscale (WireGuard-based peer-to-peer VPN)**:

```text
  [ Shreyans's PC (Host) ]                     [ Shreyans's Phone ]
   IP: 100.85.120.40                            IP: 100.85.120.41
          │                                              │
          └─────────── Encrypted WireGuard Tunnel ───────┘
                       (No open ports, 100% private)
```

* **Zero NAT Configuration**: Works seamlessly whether your phone is on cellular 5G, public Wi-Fi, or home network.
* **Encrypted Transmission**: All audio streams, telemetry, and commands are encrypted point-to-point via Curve25519 and ChaCha20-Poly1305.

---

## 4. Mobile API Contract (FastAPI Endpoints)

### 4.1 Remote PC Control

* **`POST /api/v1/mobile/command`**

Payload:

```json
{
  "auth_token": "bearer_jwt_token_here",
  "command": "lock_pc",
  "parameters": {}
}
```

Response:

```json
{
  "status": "SUCCESS",
  "message": "Workstation locked at 14:32:05"
}
```

### 4.2 Voice Query Over Mobile

* **`POST /api/v1/mobile/voice-query`**

Accepts `multipart/form-data` containing `.wav` or `.ogg` recorded from the phone microphone. Backend runs Whisper STT $\rightarrow$ LLM Reasoning $\rightarrow$ returns text transcript + synthesized Edge-TTS audio stream.

### 4.3 Phone Telemetry Sync (from Termux / Android Agent)

* **`POST /api/v1/mobile/telemetry`**

Payload:

```json
{
  "device_id": "phone-s24",
  "battery_percent": 84,
  "is_charging": false,
  "current_wifi_ssid": "Home-Network-5G",
  "unread_notifications_count": 3
}
```

Injected directly into Neumotron's sensory vector so she can remark:

> *"Shreyans, your phone is down to 15% battery in the other room. You might want to plug it in."*

---

## 5. Implementation Roadmap for Mobile Integration

| Step | Objective | Implementation Detail |
| :--- | :--- | :--- |
| **Step 1: Tailscale Setup** | Connect PC and Phone to the same secure mesh network | Install Tailscale on PC and Phone; verify bidirectional `ping 100.x.y.z`. |
| **Step 2: Mobile Web View** | Build responsive viewport in HTML/CSS frontend | Add mobile CSS breakpoints; enable microphone recording via Web Audio API. |
| **Step 3: Background Push** | Enable remote notifications | Use Web Push API or Telegram Bot webhook for real-time proactive alerts. |
| **Step 4: Phone Telemetry Hook** | Integrate phone hardware status | Run lightweight Python script inside Android Termux or Termux:API to feed battery and status to desktop. |
