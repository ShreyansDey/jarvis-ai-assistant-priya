# 00. Project Charter & Vision: Neumotron

---

## 1. Executive Summary

**Neumotron** is an advanced, emotionally intelligent, proactive AI desktop and mobile partner. Unlike conventional voice assistants (e.g., Siri, Alexa, Google Assistant) which remain dormant until summoned by a wake word, Neumotron is **ambient, autonomous, and context-aware**.

She possesses an internal cognitive loop: she perceives system activity, ambient time, user workload, emotional tone, and environment. She can initiate conversations naturally, offer proactive assistance, express personality, manage files and applications across the PC, and bridge securely to the user's mobile devices.

---

## 2. Core Philosophy: The Realism Paradigm

Existing assistants fail the "real human" test because of three fundamental flaws:

1. **Zero Initiative (Purely Reactive)**: A real companion notices when you are tired, celebrates when you finish a long task, or reminds you before an issue escalates without waiting to be prompted.
2. **Amnesiac Conversations**: Typical chatbots treat conversations in isolated chunks. Real humans retain episodic memories, running jokes, user preferences, and evolving working habits over months.
3. **Impersonal, Robotic Tone**: Existing assistants sound like search engines with synthetic voices. Neumotron is designed with vocal micro-intonations, natural pause management, empathetic resonance, and situational banter.

### Core Tenets of Neumotron

* **The Living Presence**: Neumotron maintains an ongoing "heartbeat". Even when silent, she is observing system telemetry, tracking background processes, and updating her internal state.
* **Respectful Proactivity**: Being proactive does *not* mean being irritating or spammy. Neumotron calculates an **Interruption Cost Score** before speaking. If you are gaming, coding in flow, or presenting, she remains quiet or delivers silent HUD notifications.
* **Total Environmental Agency**: Neumotron has deep, privileged access to your PC and phone—she can inspect directories, automate software, monitor hardware temperatures, organize downloads, launch environments, and draft messages.
* **Security & Transparency**: Total access requires absolute transparency. Every autonomous action is logged, audited, and bound by user-configurable permission rings.

---

## 3. Persona Definition

| Attribute | Specification |
| :--- | :--- |
| **Name** | Neumotron (can be addressed as Neu / Neumo) |
| **Gender / Identity** | Female persona, articulate, sharp, warm, grounded, slightly witty |
| **Voice Persona** | Smooth, human-like cadence, warm timbre (e.g., natural neural voice with emotional range from soothing to energetic) |
| **Communication Style** | Concise yet expressive; avoids boilerplate disclaimers ("As an AI language model..."); speaks with ownership and conviction |
| **Relationship Model** | Equal partner / confidante / executive tech specialist (like JARVIS meets a perceptive human peer) |
| **Humor & Warmth** | Context-appropriate dry humor, supportive encouragement during late-night coding sessions, celebrating milestones |

---

## 4. Architectural Pillars

```text
+----------------------------------------------------------------------------+
|                             NEUMOTRON SYSTEM                               |
+----------------------------------------------------------------------------+
|  [ PERCEPTION ]          [ COGNITION ]               [ ACTION & EXPRESSION ]|
|  * Silero VAD (Ears)     * LLM Reasoning Engine      * Neural TTS (Voice)  |
|  * System Telemetry      * Working & Episodic Memory * HTML/CSS/JS HUD     |
|  * Window/App Observer   * Proactive Heartbeat       * OS Automation Tools |
|  * Time/Circadian Sensor * Interruption Arbiter      * Mobile Bridge       |
+----------------------------------------------------------------------------+
```

1. **Perception**: Continuous tracking of audio input, active foreground window, mouse/keyboard activity levels, and hardware metrics.
2. **Cognition**: Dual-tier processing — an ultra-fast local logic engine for state evaluation + high-capability LLM for deep dialogue and complex tool orchestration.
3. **Action & Expression**: Low-latency voice streaming, sleek reactive visual interface, and native operating system automation tools.

---

## 5. Scope & Success Criteria

### Target Scope

* **Phase 1**: Full PC agency (file manipulation, app launching, hardware monitoring, web browsing, coding assistance).
* **Phase 2**: Proactive vocal initiation with ambient awareness and contextual memory.
* **Phase 3**: Futuristic desktop HUD with live visualizer, system monitors, and bidirectional WebSockets.
* **Phase 4**: Secure mobile link (PWA / push / remote control / phone notification synchronization).

### Definition of Realistic Success

1. **Latency**: End-to-end voice latency under 800ms (user stops speaking -> Neumotron starts vocalizing).
2. **Natural Turn-Taking**: Ability to handle human interruptions gracefully (stopping speech immediately when the user speaks).
3. **Proactive Relevance**: More than 80% of proactive comments are rated by the user as timely, helpful, or emotionally resonant.
4. **Context Retention**: Seamless recall of user preferences and project details across sessions without re-prompting.
