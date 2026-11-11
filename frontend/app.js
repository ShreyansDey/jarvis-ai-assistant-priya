/**
 * Priya Autonomous AI Assistant HUD
 * Pure Vanilla JavaScript Client Application with Synchronized Lip-Sync & Mutual Exclusion
 */

// Node.js CLI guard: If executed directly via `node app.js`, exit cleanly with guidance
if (typeof window === "undefined" || typeof document === "undefined") {
    console.log("ℹ️ [Priya UI]: 'app.js' is a client-side browser script for frontend/index.html.");
    console.log("👉 To view the UI, open 'frontend/index.html' in your browser (or run 'python main.py').");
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
    const dockChatForm = document.getElementById("dock-chat-form");
    const dockTextInput = document.getElementById("dock-text-input");
    const dockSendBtn = document.getElementById("dock-send-btn");
    const voiceMuteBtn = document.getElementById("voice-mute-btn");
    const voiceUnmutedSvg = document.getElementById("voice-unmuted-svg");
    const voiceMutedSvg = document.getElementById("voice-muted-svg");
    const dialogueFeed = document.getElementById("dialogue-feed");
    let isVoiceMuted = false;

    const isPriyanshPage = window.location.pathname.includes("priyansh") || document.title.includes("Priyansh");
    let currentPersonaName = isPriyanshPage ? "Priyansh" : "Priya";
    let currentPersonaId = isPriyanshPage ? "priyansh" : "priya";

    let _lastAppendedKey = "";
    function appendDialogueMessage(sender, text) {
        if (!dialogueFeed || !text) return;
        const clean = text.trim();
        const key = `${sender}:${clean.toLowerCase()}`;
        if (key === _lastAppendedKey) return;
        _lastAppendedKey = key;
        setTimeout(() => { if (_lastAppendedKey === key) _lastAppendedKey = ""; }, 1500);

        const bubble = document.createElement("div");
        bubble.className = sender === "user" ? "voice-bubble" : "voice-bubble-ai";
        let speaker = "You";
        if (sender === "priya") {
            speaker = "Priya";
        } else if (sender === "priyansh") {
            speaker = "Priyansh";
        } else if (sender !== "user") {
            speaker = currentPersonaName;
        }
        bubble.textContent = `${speaker}: ${clean}`;
        dialogueFeed.appendChild(bubble);
        dialogueFeed.scrollTop = dialogueFeed.scrollHeight;
    }
    const firefliesContainer = document.getElementById("fireflies-container");
    const embersContainer = document.getElementById("embers-container");
    const modeButtons = document.querySelectorAll(".modebtn");
    const mouthEl = document.querySelector(".mo");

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

    let currentMode = "idle";
    let isPriyaSpeaking = false;
    let ws = null;
    let wsAttempts = 0;
    let wsReconnectTimeout = null;

    // Lip-sync timing controller
    let lipSyncTimer = null;

    const captions = {
        idle: `Say 'Hey ${currentPersonaName}' or type a command...`,
        listening: "Listening to your voice... Speak now",
        thinking: "Processing with AI brain...",
        speaking: `${currentPersonaName} is speaking...`
    };

    const statusLabels = {
        idle: "STANDING BY",
        listening: "LISTENING",
        thinking: "THINKING",
        speaking: "SPEAKING"
    };

    // 1. Generate Ambient Fireflies & Embers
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

    function initEmbers() {
        if (!embersContainer) return;
        for (let i = 0; i < 28; i++) {
            const em = document.createElement("div");
            em.className = "em";
            const x = (Math.random() * 90 + 5).toFixed(1) + "%";
            const y = (Math.random() * 70 + 20).toFixed(1) + "%";
            const s = (Math.random() * 5 + 3).toFixed(1) + "px";
            const d = "-" + (Math.random() * 5).toFixed(1) + "s";
            const t = (Math.random() * 4 + 3).toFixed(1) + "s";
            const sx = ((Math.random() - 0.5) * 80).toFixed(0) + "px";
            em.style.left = x;
            em.style.top = y;
            em.style.width = s;
            em.style.height = s;
            em.style.setProperty("--d", d);
            em.style.setProperty("--t", t);
            em.style.setProperty("--sx", sx);
            embersContainer.appendChild(em);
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

    // 3. Realistic Dynamic Syllable Lip-Sync Engine
    function startLipSync(spokenText) {
        stopLipSync();
        if (!mouthEl) return;

        const cleanText = (spokenText || "").replace(/^Priya:\s*/i, "").trim();
        const words = cleanText.split(/\s+/).filter(Boolean);
        if (!words.length) return;

        let wordIndex = 0;
        let step = 0;

        function animateViseme() {
            if (currentMode !== "speaking") {
                stopLipSync();
                return;
            }

            const currentWord = words[wordIndex % words.length] || "a";
            let scaleY = 0.12;
            let scaleX = 1.0;
            let duration = 90;

            if (step % 2 === 0) {
                // Syllable peak opening
                const hasWideVowel = /[aouAOU]/.test(currentWord);
                const hasTightVowel = /[eiEI]/.test(currentWord);

                if (hasWideVowel) {
                    scaleY = 0.78 + Math.random() * 0.22;
                    scaleX = 1.05 + Math.random() * 0.06;
                } else if (hasTightVowel) {
                    scaleY = 0.52 + Math.random() * 0.18;
                    scaleX = 1.09 + Math.random() * 0.05;
                } else {
                    scaleY = 0.44 + Math.random() * 0.25;
                    scaleX = 1.01;
                }
                duration = 90 + Math.floor(Math.random() * 50);
            } else {
                // Syllable closure / consonant
                scaleY = 0.12 + Math.random() * 0.12;
                scaleX = 0.97 + Math.random() * 0.04;
                duration = 60 + Math.floor(Math.random() * 35);

                // Word boundary pause
                if (step % 4 === 3) {
                    wordIndex++;
                    duration += 60;
                }
            }

            mouthEl.style.transform = `scaleY(${scaleY.toFixed(2)}) scaleX(${scaleX.toFixed(2)})`;
            step++;
            lipSyncTimer = setTimeout(animateViseme, duration);
        }

        animateViseme();
    }

    function stopLipSync() {
        if (lipSyncTimer) {
            clearTimeout(lipSyncTimer);
            lipSyncTimer = null;
        }
        if (mouthEl) {
            mouthEl.style.transform = "scaleY(0.12) scaleX(1)";
        }
    }

    // 4. Set UI Mode (idle, listening, thinking, speaking)
    function setMode(mode, customCaption = "") {
        currentMode = mode;
        if (app) app.setAttribute("data-mode", mode);
        if (headerStatusLabel) headerStatusLabel.textContent = statusLabels[mode] || mode.toUpperCase();
        if (dockModeLabel) dockModeLabel.textContent = statusLabels[mode] || mode.toUpperCase();
        if (dockCaption) dockCaption.textContent = customCaption || captions[mode] || "";
        if (dockTextInput && !dockTextInput.value) {
            dockTextInput.placeholder = customCaption || captions[mode] || "Say 'Hey Priya' or type a command...";
        }

        modeButtons.forEach(btn => {
            if (btn.getAttribute("data-mode-indicator") === mode) {
                btn.classList.add("on");
            } else {
                btn.classList.remove("on");
            }
        });

        // Strict Mutual Exclusion: Lock mic button while Priya is speaking
        if (mode === "speaking") {
            isPriyaSpeaking = true;
            if (recognition && isRecognizing) {
                try { recognition.abort(); } catch (_) {}
                isRecognizing = false;
            }
            if (micBtn) {
                micBtn.style.pointerEvents = "none";
                micBtn.style.opacity = "0.45";
                micBtn.style.cursor = "not-allowed";
            }
            startLipSync(customCaption);
        } else {
            isPriyaSpeaking = false;
            stopLipSync();
            if (micBtn) {
                micBtn.style.pointerEvents = "auto";
                micBtn.style.opacity = "1";
                micBtn.style.cursor = "pointer";
            }
        }
    }

    // 5. Browser Speech Recognition & Mic Toggle (Half-Duplex)
    let recognition = null;
    let isRecognizing = false;

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = true;
        recognition.lang = "en-US";

        recognition.onstart = () => {
            isRecognizing = true;
            setMode("listening", "Listening to you... Speak now");
        };

        recognition.onresult = (event) => {
            // Ignore any results if Priya started speaking
            if (isPriyaSpeaking) return;

            let interim = "";
            let final = "";

            for (let i = event.resultIndex; i < event.results.length; ++i) {
                if (event.results[i].isFinal) {
                    final += event.results[i][0].transcript;
                } else {
                    interim += event.results[i][0].transcript;
                }
            }

            const currentSpoken = (final || interim).trim();
            if (currentSpoken && dockCaption) {
                dockCaption.textContent = `"${currentSpoken}"`;
            }

            if (final.trim()) {
                const cmd = final.trim();
                appendDialogueMessage("user", cmd);
                setMode("thinking", `Thinking: "${cmd}"`);
                isRecognizing = false;

                if (ws && ws.readyState === WebSocket.OPEN) {
                    ws.send(JSON.stringify({ type: "user_command", command: cmd, mute_speech: isVoiceMuted }));
                } else {
                    const apiBase = (window.location.origin && window.location.origin.startsWith("http"))
                        ? window.location.origin
                        : "http://localhost:8000";
                    fetch(`${apiBase}/api/command`, {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ command: cmd })
                    }).catch(() => {});
                }
            }
        };

        recognition.onerror = (event) => {
            console.warn("[Priya Mic]: Speech recognition event:", event.error);
            isRecognizing = false;
            if (event.error !== "no-speech" && event.error !== "aborted") {
                setMode("idle", `Mic: ${event.error}. Click mic to retry.`);
            } else {
                setMode("idle", 'Say "Hey Priya" to speak.');
            }
        };

        recognition.onend = () => {
            isRecognizing = false;
        };
    }

    if (micBtn) {
        micBtn.addEventListener("click", () => {
            // Mutual exclusion: Prevent user speaking over Priya
            if (isPriyaSpeaking) {
                return;
            }

            // Always notify backend to wake up the engine into follow-up mode
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({ type: "wake_up" }));
            }

            if (recognition) {
                if (isRecognizing) {
                    try { recognition.stop(); } catch (_) {}
                    isRecognizing = false;
                    setMode("idle", 'Say "Hey Priya" to speak.');
                } else {
                    setMode("listening", "Listening to you... Speak now");
                    try {
                        recognition.start();
                    } catch (e) {
                        try { recognition.stop(); } catch (_) {}
                        setTimeout(() => {
                            try { recognition.start(); } catch (_) {}
                        }, 180);
                    }
                }
            } else {
                setMode("listening", "Listening to PC microphone...");
            }
        });
    }

    // Chat Form Submit Handler (Text Mode)
    if (dockChatForm && dockTextInput) {
        dockChatForm.addEventListener("submit", (e) => {
            e.preventDefault();
            const text = dockTextInput.value.trim();
            if (!text) return;
            dockTextInput.value = "";
            appendDialogueMessage("user", text);
            setMode("thinking", `Thinking: "${text}"`);

            const payload = {
                type: "user_command",
                command: text,
                mute_speech: isVoiceMuted
            };

            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify(payload));
            } else {
                const apiBase = (window.location.origin && window.location.origin.startsWith("http"))
                    ? window.location.origin
                    : "http://localhost:8000";
                fetch(`${apiBase}/api/command`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                })
                .then(r => r.json())
                .then(data => {
                    if (data && data.reply) {
                        appendDialogueMessage(currentPersonaId, data.reply);
                        setMode("speaking", `${currentPersonaName}: ${data.reply}`);
                        setTimeout(() => {
                            if (currentMode === "speaking") setMode("idle", captions.idle);
                        }, Math.min(Math.max(data.reply.length * 50, 2000), 7000));
                    }
                })
                .catch(() => {});
            }
        });
    }

    // Voice Output Mute Toggle
    if (voiceMuteBtn) {
        voiceMuteBtn.addEventListener("click", () => {
            isVoiceMuted = !isVoiceMuted;
            if (voiceUnmutedSvg && voiceMutedSvg) {
                voiceUnmutedSvg.style.display = isVoiceMuted ? "none" : "block";
                voiceMutedSvg.style.display = isVoiceMuted ? "block" : "none";
            }
            voiceMuteBtn.style.color = isVoiceMuted ? "#FA383E" : "var(--c)";
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({ type: "toggle_mute", mute_speech: isVoiceMuted }));
            }
        });
    }

    // 6. Fetch Initial Status from Backend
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
        } catch (_) {}
    }

    // 7. WebSocket Connection for Real-Time Sync
    function connectWebSocket() {
        if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
            return;
        }

        try {
            const wsProto = window.location.protocol === "https:" ? "wss:" : "ws:";
            const wsHost = window.location.host || "localhost:8000";
            const wsUrl = `${wsProto}//${wsHost}/ws`;
            ws = new WebSocket(wsUrl);

            ws.onopen = () => {
                console.log("[Priya UI]: Connected to live FastAPI backend.");
                wsAttempts = 0; // Reset retry counter on successful handshake
            };

            ws.onmessage = (event) => {
                try {
                    const msg = JSON.parse(event.data);

                    if (msg.type === "persona_changed") {
                        currentPersonaName = msg.name || "Priya";
                        currentPersonaId = msg.persona || "priya";
                        document.title = `${currentPersonaName} AI Assistant HUD`;
                        captions.idle = `Say 'Hey ${currentPersonaName}' or type a command...`;
                        captions.speaking = `${currentPersonaName} is speaking...`;
                        if (dockCaption && currentMode === "idle") {
                            dockCaption.textContent = captions.idle;
                        }
                        if (dockTextInput) {
                            dockTextInput.placeholder = captions.idle;
                        }

                        // Seamless page routing if active persona changes
                        const onPriyansh = window.location.pathname.includes("priyansh");
                        if (currentPersonaId === "priyansh" && !onPriyansh) {
                            window.location.href = "/priyansh";
                        } else if (currentPersonaId === "priya" && onPriyansh) {
                            window.location.href = "/";
                        }
                    } else if (msg.type === "dialogue") {
                        appendDialogueMessage(msg.sender, msg.text);
                    } else if (msg.type === "state_change") {
                        setMode(msg.mode, msg.caption);
                        if (msg.metadata && msg.metadata.text && msg.metadata.speaking) {
                            appendDialogueMessage(currentPersonaId, msg.metadata.text);
                        }
                        if (msg.metadata && msg.metadata.heard && msg.metadata.from_terminal) {
                            appendDialogueMessage("user", msg.metadata.heard);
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
                wsAttempts++;
                const delay = Math.min(1000 * Math.pow(1.5, Math.min(wsAttempts, 6)), 5000);
                clearTimeout(wsReconnectTimeout);
                wsReconnectTimeout = setTimeout(connectWebSocket, delay);
            };

            ws.onerror = () => {
                if (ws) {
                    try { ws.close(); } catch (_) {}
                }
            };
        } catch (_) {
            wsAttempts++;
            clearTimeout(wsReconnectTimeout);
            wsReconnectTimeout = setTimeout(connectWebSocket, 3000);
        }
    }

    // Initialization
    initFireflies();
    initEmbers();
    updateClock();
    setInterval(updateClock, 1000);
    fetchInitialStatus();
    connectWebSocket();
});
