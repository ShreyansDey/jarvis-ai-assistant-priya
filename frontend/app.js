/**
 * Priya Autonomous AI Assistant HUD
 * Pure Vanilla JavaScript Client Application
 */

// Node.js CLI guard: If executed directly via `node app.js`, exit cleanly with guidance
if (typeof window === "undefined" || typeof document === "undefined") {
    console.log("ℹ️ [Priya UI]: 'app.js' is a client-side browser script for frontend/index.html.");
    console.log("👉 To view the UI, open 'frontend/index.html' in your browser (or run 'python -m http.server 3000').");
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
    const chatForm = document.getElementById("chat-form");
    const chatInput = document.getElementById("chat-input");
    const chatThread = document.getElementById("chat-thread");
    const firefliesContainer = document.getElementById("fireflies-container");
    const modeButtons = document.querySelectorAll(".modebtn");
    const chips = document.querySelectorAll(".chip");

    // Live Metrics Elements
    const cpuVal = document.getElementById("cpu-val");
    const cpuBar = document.getElementById("cpu-bar");
    const ramVal = document.getElementById("ram-val");
    const ramBar = document.getElementById("ram-bar");
    const affVal = document.getElementById("aff-val");
    const affBar = document.getElementById("aff-bar");

    let currentMode = "idle";
    let ws = null;
    let wsAttempts = 0;
    const MAX_WS_ATTEMPTS = 2;

    const captions = {
        idle: 'Say "Hey Priya", or type a command below.',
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

    // 4. Append Chat Message
    function appendMessage(role, text) {
        if (!chatThread) return;
        const wrapper = document.createElement("div");
        wrapper.className = role === "user" ? "msg-user" : "msg-ai";

        const label = document.createElement("span");
        label.className = "lbl";
        if (role === "ai") label.style.color = "var(--c)";
        label.textContent = role === "user" ? "You" : "Priya";

        const bubble = document.createElement("div");
        bubble.className = "bubble";
        bubble.textContent = text;

        wrapper.appendChild(label);
        wrapper.appendChild(bubble);
        chatThread.prepend(wrapper);
    }

    // 5. Initial Seed Greeting
    appendMessage("ai", "Hello! I am initialized and standing by. What would you like to work on?");

    // 6. Mode Switch Buttons
    modeButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            const target = btn.getAttribute("data-target-mode");
            setMode(target);
        });
    });

    // 7. Mic Toggle Button
    if (micBtn) {
        micBtn.addEventListener("click", () => {
            if (currentMode === "listening") {
                setMode("idle");
            } else {
                setMode("listening");
                if (ws && ws.readyState === WebSocket.OPEN) {
                    ws.send(JSON.stringify({ type: "mic_toggle", action: "start" }));
                }
            }
        });
    }

    // 8. Handle Form Submission
    async function handleCommandSubmit(cmd) {
        const text = (cmd || "").trim();
        if (!text) return;

        appendMessage("user", text);
        if (chatInput) chatInput.value = "";
        setMode("thinking");

        // 1. Try WebSocket if connected
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: "user_command", command: text }));
            return;
        }

        // 2. Try REST API if backend is running
        try {
            const res = await fetch("http://localhost:8000/api/command", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ command: text })
            });

            if (res.ok) {
                const data = await res.json();
                const reply = data.reply || "Done!";
                setMode("speaking", reply);
                appendMessage("ai", reply);
                setTimeout(() => setMode("idle"), 4000);
                return;
            }
        } catch (_) {
            // Backend offline - use local interactive preview response
        }

        // 3. Fallback: Local preview mode
        setTimeout(() => {
            const simulatedReplies = [
                "Command received in preview mode! Once we link FastAPI, this executes live on your system.",
                "Standing by! All systems and memory are ready.",
                "Noted. Ready for the next command."
            ];
            const reply = simulatedReplies[Math.floor(Math.random() * simulatedReplies.length)];
            setMode("speaking", reply);
            appendMessage("ai", reply);
            setTimeout(() => setMode("idle"), 4000);
        }, 1000);
    }

    if (chatForm) {
        chatForm.addEventListener("submit", (e) => {
            e.preventDefault();
            handleCommandSubmit(chatInput ? chatInput.value : "");
        });
    }

    // 9. Quick Action Chips
    chips.forEach(chip => {
        chip.addEventListener("click", () => {
            const cmd = chip.getAttribute("data-cmd");
            handleCommandSubmit(cmd);
        });
    });

    // 10. WebSocket Connection (Silent & Non-intrusive)
    function connectWebSocket() {
        if (wsAttempts >= MAX_WS_ATTEMPTS) return;
        wsAttempts++;

        try {
            ws = new WebSocket("ws://localhost:8000/ws");

            ws.onopen = () => {
                console.log("[Priya UI]: Connected to live FastAPI backend.");
            };

            ws.onmessage = (event) => {
                try {
                    const msg = JSON.parse(event.data);
                    if (msg.type === "state_change") {
                        setMode(msg.mode, msg.caption);
                    } else if (msg.type === "ai_message") {
                        appendMessage("ai", msg.text);
                        setMode("speaking", msg.text);
                    } else if (msg.type === "user_message") {
                        appendMessage("user", msg.text);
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
                    }
                } catch (_) {}
            };

            ws.onclose = () => {
                ws = null;
            };

            ws.onerror = () => {
                // Silently swallow when backend isn't up yet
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
    connectWebSocket();
});
