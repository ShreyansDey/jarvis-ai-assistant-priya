/**
 * Priya Autonomous AI Assistant HUD
 * Pure Vanilla JavaScript Client Application
 */

// Node.js CLI guard: If executed directly via `node app.js`, exit cleanly with guidance
if (typeof window === "undefined" || typeof document === "undefined") {
    console.log("ℹ️ [Priya UI]: 'app.js' is a client-side browser script for frontend/index.html.");
    console.log("👉 To view the UI, open 'frontend/index.html' in your browser (or run 'python backend/server.py').");
    if (typeof process !== "undefined" && process.exit) {
        process.exit(0);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const app = document.getElementById("app");
    const clockEl = document.getElementById("live-clock");
    const headerStatusLabel = document.getElementById("header-status-label");
    const dockModeLabel = document.getElementById("dock-mode-label");
    const dockCaption = document.getElementById("dock-caption");
    const micBtn = document.getElementById("mic-toggle-btn");
    const firefliesContainer = document.getElementById("fireflies-container");
    const modeButtons = document.querySelectorAll(".modebtn");

    // Live Metrics Elements
    const cpuVal = document.getElementById("cpu-val");
    const cpuBar = document.getElementById("cpu-bar");
    const ramVal = document.getElementById("ram-val");
    const ramBar = document.getElementById("ram-bar");
    const affVal = document.getElementById("aff-val");
    const affBar = document.getElementById("aff-bar");
    const patVal = document.getElementById("pat-val");
    const patBar = document.getElementById("pat-bar");
    const moodPill = document.getElementById("mood-pill");
    const moodReason = document.getElementById("mood-reason");
    const voiceHeard = document.getElementById("voice-heard");
    const voiceSpoken = document.getElementById("voice-spoken");
    const memoryList = document.getElementById("memory-list");

    let currentMode = "idle";
    let ws = null;
    let wsAttempts = 0;
    const MAX_WS_ATTEMPTS = 5;

    const captions = {
        idle: 'Say "Hey Priya" to speak.',
        listening: "Listening to your voice...",
        thinking: "Processing command with Gemini brain...",
        speaking: "Priya is speaking..."
    };

    const statusLabels = {
        idle: "STANDING BY",
        listening: "LISTENING",
        thinking: "THINKING",
        speaking: "SPEAKING"
    };

    // 1. Generate Ambient Fireflies
    function initFireflies() {
        if (!firefliesContainer) return;
        for (let i = 0; i < 22; i++) {
            const f = document.createElement("div");
            f.className = "ff";
            const x = 4 + ((i * 53) % 92);
            const y = 28 + ((i * 37) % 66);
            const s = (0.7 + (i % 4) * 0.45).toFixed(2);
            const d = "-" + (i * 0.8).toFixed(1) + "s";
            const t = (6 + (i % 5) * 1.5).toFixed(1) + "s";

            f.style.left = `${x}%`;
            f.style.top = `${y}%`;
            f.style.width = `${s}%`;
            f.style.height = `${s}%`;
            f.style.setProperty("--d", d);
            f.style.setProperty("--t", t);

            firefliesContainer.appendChild(f);
        }
    }

    // 2. Live Header Clock
    function updateClock() {
        if (!clockEl) return;
        const now = new Date();
        const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
        const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
        const dayStr = days[now.getDay()];
        const dateNum = now.getDate();
        const monthStr = months[now.getMonth()];
        const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        clockEl.textContent = `${dayStr} ${dateNum} ${monthStr} · ${timeStr}`;
    }

    // 3. Set UI Mode (idle, listening, thinking, speaking)
    function setMode(mode, customCaption = "") {
        currentMode = mode;
        if (app) app.setAttribute("data-mode", mode);
        if (headerStatusLabel) headerStatusLabel.textContent = statusLabels[mode] || mode.toUpperCase();
        if (dockModeLabel) dockModeLabel.textContent = statusLabels[mode] || mode.toUpperCase();
        if (dockCaption) dockCaption.textContent = customCaption || captions[mode] || "";

        modeButtons.forEach(btn => {
            if (btn.getAttribute("data-target-mode") === mode) {
                btn.classList.add("on");
            } else {
                btn.classList.remove("on");
            }
        });
    }

    // 4. Mode Switch Buttons
    modeButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            const target = btn.getAttribute("data-target-mode");
            setMode(target);
        });
    });

    // 5. Mic Toggle Button
    if (micBtn) {
        micBtn.addEventListener("click", () => {
            if (currentMode === "listening") {
                setMode("idle");
            } else {
                setMode("listening");
                if (ws && ws.readyState === WebSocket.OPEN) {
                    ws.send(JSON.stringify({ type: "wake_up" }));
                }
            }
        });
    }

    // 6. Fetch Initial Status & Memory from PostgreSQL
    async function fetchInitialStatus() {
        try {
            const apiBase = (window.location.origin && window.location.origin.startsWith("http"))
                ? window.location.origin
                : "http://localhost:8000";
            const res = await fetch(`${apiBase}/api/status`);
            if (!res.ok) return;
            const data = await res.json();

            if (data.mood) {
                if (moodPill) moodPill.textContent = (data.mood.mood || "caring").toUpperCase();
                if (moodReason && data.mood.reason) moodReason.textContent = data.mood.reason;
                if (affVal && affBar) {
                    const aff = data.mood.affection || 50;
                    affVal.textContent = `${aff} / 100`;
                    affBar.style.width = `${aff}%`;
                }
                if (patVal && patBar) {
                    const pat = data.mood.patience || 85;
                    patVal.textContent = `${pat}%`;
                    patBar.style.width = `${pat}%`;
                }
            }

            if (data.cpu !== undefined && cpuVal && cpuBar) {
                cpuVal.textContent = `${data.cpu}%`;
                cpuBar.style.width = `${data.cpu}%`;
            }
            if (data.ram !== undefined && ramVal && ramBar) {
                ramVal.textContent = `${data.ram}%`;
                ramBar.style.width = `${data.ram}%`;
            }

            if (data.memories && data.memories.length > 0 && memoryList) {
                memoryList.innerHTML = "";
                data.memories.slice(0, 5).forEach(m => {
                    const item = document.createElement("div");
                    item.className = "step-item";
                    item.innerHTML = `<span class="dot dot-active"></span><span class="step-text">${m.predicate.replace(/_/g, ' ')}: <strong>${m.object}</strong></span>`;
                    memoryList.appendChild(item);
                });
            }
        } catch (_) {}
    }

    // 7. WebSocket Connection
    function connectWebSocket() {
        if (wsAttempts >= MAX_WS_ATTEMPTS) return;
        wsAttempts++;

        try {
            const wsProto = window.location.protocol === "https:" ? "wss:" : "ws:";
            const wsHost = window.location.host || "localhost:8000";
            const wsUrl = `${wsProto}//${wsHost}/ws`;
            ws = new WebSocket(wsUrl);

            ws.onopen = () => {
                console.log("[Priya UI]: Connected to live FastAPI backend.");
            };

            ws.onmessage = (event) => {
                try {
                    const msg = JSON.parse(event.data);

                    if (msg.type === "state_change") {
                        setMode(msg.mode, msg.caption);
                        if (msg.metadata && msg.metadata.heard && voiceHeard) {
                            voiceHeard.textContent = msg.metadata.heard;
                        }
                        if (msg.mode === "speaking" && voiceSpoken && msg.caption) {
                            voiceSpoken.textContent = msg.caption.replace(/^Priya:\s*/i, "");
                        }
                    } else if (msg.type === "metrics") {
                        if (msg.cpu !== undefined && cpuVal && cpuBar) {
                            cpuVal.textContent = `${msg.cpu}%`;
                            cpuBar.style.width = `${msg.cpu}%`;
                        }
                        if (msg.ram !== undefined && ramVal && ramBar) {
                            ramVal.textContent = `${msg.ram}%`;
                            ramBar.style.width = `${msg.ram}%`;
                        }
                        if (msg.affection !== undefined && affVal && affBar) {
                            affVal.textContent = `${msg.affection} / 100`;
                            affBar.style.width = `${msg.affection}%`;
                        }
                        if (msg.patience !== undefined && patVal && patBar) {
                            patVal.textContent = `${msg.patience}%`;
                            patBar.style.width = `${msg.patience}%`;
                        }
                        if (msg.mood && moodPill) {
                            moodPill.textContent = msg.mood.toUpperCase();
                        }
                        if (msg.mood_reason && moodReason) {
                            moodReason.textContent = msg.mood_reason;
                        }
                    }
                } catch (_) {}
            };

            ws.onclose = () => {
                ws = null;
                setTimeout(connectWebSocket, 3000);
            };

            ws.onerror = () => {
                if (ws) {
                    try { ws.close(); } catch (_) {}
                }
            };
        } catch (_) {}
    }

    // Initialization
    initFireflies();
    updateClock();
    setInterval(updateClock, 1000);
    fetchInitialStatus();
    connectWebSocket();
});
