# 04. Proactive Intelligence & Autonomous Behavior Engine

---

## 1. The Realism Problem: Overcoming "Clippy Syndrome"

Traditional proactive assistants fail because they follow simplistic, annoying heuristics (e.g., Microsoft Clippy popping up whenever you type a sentence). A human companion does not interrupt mindlessly. A real companion:

1. **Reads the Room**: Observes whether you are hyper-focused, frustrated, relaxed, or away from your desk.
2. **Has an Internal Life**: Observes things quietly without always needing to blurt them out.
3. **Uses Scaled Escalation**: Starts with subtle non-verbal cues before speaking aloud.
4. **Maintains Conversational Memory**: Does not repeat the same observation twice in one day.

In **Priya**, the Proactive Intelligence Engine is governed by a **Heartbeat Cognitive Loop**, a **Real-Time Syntax Sentinel**, and an **Interruption Arbiter**.

---

## 2. Real-Time AST + Gemini Semantic Code Sentinel

Priya includes an autonomous, real-time background watcher for developer workspaces (`backend/engine/proactive_companion.py`).

```text
       File Saved (.py) / Active Editor Query
                         │
                         ▼
             [Python AST Parser (ast.parse)]
                         │
           ┌─────────────┴─────────────┐
           ▼                           ▼
    [Clean AST Tree]             [SyntaxError Caught]
           │                           │
     (Silent / Clean)            [Gemini Semantic Diagnosis]
                                 • Dissects exact syntax error
                                 • Natural human speech (no "underscore" robotic speech)
                                 • Generates precise solution
                                       │
                                       ▼
                         [Autonomous Vocal Alert]
                         "Heads up, in media control on line 54, ef is a typo
                          for def. Say 'Priya fix it' to solve it."
                                       │
                                       ▼
                         [Autonomous Code Auto-Fix]
                         • "Priya fix it" triggers validated repair
                         • Compiles candidate with ast.parse() before disk write
                         • Writes back to file & confirms aloud
```

### Key Capabilities of the Syntax Sentinel:
1. **Zero-Latency File Detection**: Scans workspace `.py` files in under 30ms using `os.path.getmtime` and immediate AST compilation.
2. **Gemini Semantic Diagnosis**: Eliminates brittle hardcoded regex rules. Recognizes ANY Python mistake (misspelled keywords like `ef` $\rightarrow$ `def`, unclosed brackets, bad indentation, invalid decorators, broken f-strings) and generates human conversational speech.
3. **Speech Sanitizer for Code**: Strips raw programming symbols (`_`, `()`, `{}`) so the text-to-speech engine never pronounces *"underscore underscore"* or *"open paren close paren"*.
4. **Universal Auto-Repair**: Saying *"Priya fix it"* or *"solve the error"* synthesizes the corrected line, verifies that the full file compiles cleanly via `ast.parse()`, writes the fix to disk, and confirms aloud.
5. **Real-Time Screen Query**: Asking *"What is the issue on my screen right now?"* dynamically inspects the active window title to identify the exact file currently in focus and runs a live scan with zero stale cache.

---

## 3. Sensory Perception Vectors

Every 45 seconds, the background heartbeat evaluates a multidimensional telemetry snapshot:

```text
+--------------------------------------------------------------------------------+
|                         SENSORY VECTOR (S)                                     |
+--------------------------------------------------------------------------------+
|  Temporal Dimension       | Time of Day, Day of Week, Circadian Stage (Dawn,   |
|                           | Work, Evening, Deep Night)                         |
+---------------------------+----------------------------------------------------+
|  User Activity Dimension  | Idle Seconds (GetLastInputInfo), WPM typing speed,  |
|                           | Mouse velocity, AFK Return Event                   |
+---------------------------+----------------------------------------------------+
|  Context / Window State   | Active Window Title, Process Name, Is Fullscreen?  |
|                           | (e.g., code.exe vs vlc.exe vs steam.exe)           |
+---------------------------+----------------------------------------------------+
|  System Health Dimension  | Battery %, CPU Temp, RAM %, Disk Space, Network    |
+---------------------------+----------------------------------------------------+
|  Episodic Goal Dimension  | Open user reminders, active tasks, project deadline|
+--------------------------------------------------------------------------------+
```

---

## 3. The Mathematical Decision Matrix

Neumotron calculates two opposing forces before deciding whether to speak:

1. **Initiative Urgency ($U$)**: How important or helpful it is to say something right now ($0.0 \le U \le 1.0$).
2. **Interruption Cost ($C$)**: How disruptive or annoying speaking would be right now ($0.0 \le C \le 1.0$).

### 3.1 Interruption Cost Calculation ($C$)

The interruption cost is evaluated as:

$$C = \min\left(1.0, \sum w_i \cdot P_i\right)$$

Where penalty factors $P_i$ include:

* $P_{\text{fullscreen}}$: **1.0** if a game, movie, or presentation is in full-screen mode.
* $P_{\text{recent\_speech}}$: **1.0** if Neumotron spoke within the last 15 minutes (Cooldown Decay).
* $P_{\text{active\_typing}}$: **0.8** if the user is actively typing fast (in high flow state).
* $P_{\text{dnd\_mode}}$: **1.0** if Do-Not-Disturb is explicitly toggled.
* $P_{\text{late\_night}}$: **0.6** between 1:00 AM and 7:00 AM (prefers silence or whispered alerts).

### 3.2 Initiation Urgency Calculation ($U$)

Urgency is derived from active triggers:

* **Critical Hardware Hazard** (Battery < 10% on battery, CPU > 95°C): $U = 0.95$
* **AFK Return Event** (User returns to keyboard after > 30 minutes away): $U = 0.70$
* **Prolonged Strain** (Continuous work > 2.5 hours without idle time): $U = 0.65$
* **Morning Greeting & Daily Briefing** (First activity detected after 8:00 AM): $U = 0.80$
* **Spontaneous Casual Check-in** (System normal, idle 2 minutes, mood relaxed): $U = 0.40$

### 3.3 The Speaking Gate

$$\text{Net Score} = U - C$$

| Net Score Range | Escalation Tier | Action Taken |
| :--- | :--- | :--- |
| **$< 0.20$** | **Tier 0: Silent Contemplation** | Log to internal thought journal; do not notify user. |
| **$0.20 - 0.45$** | **Tier 1: Ambient HUD Glow** | Core pulses gently; message appears as silent HUD toast. |
| **$0.45 - 0.65$** | **Tier 2: Subtle Audio Chime** | Gentle non-intrusive sound + HUD transcript. |
| **$> 0.65$** | **Tier 3: Vocal Initiation** | Neumotron synthesizes speech and addresses the user naturally. |

---

## 4. Realistic Behavioral Scenarios

### Scenario A: The "Welcome Back" Contextual Hand-off

* **Context**: Shreyans stepped away from the PC for 45 minutes while a long compile or dataset download was running.
* **Perception**: Idle time drops from 2,700s to 0s (mouse moves). Active foreground window: `code.exe`.
* **Urgency**: $U = 0.72$ | **Cost**: $C = 0.10$ $\rightarrow$ **Net Score**: $0.62$
* **Neumotron's Vocal Initiation**:

> *"Welcome back, Shreyans. While you were away, that build finished cleanly with zero errors. Let me know when you want to run the tests."*

### Scenario B: The Flow-State Guardian (Late Night)

* **Context**: It is 1:15 AM. Shreyans has been typing code continuously for 3 hours.
* **Perception**: Time is late night. Continuous keystrokes logged. CPU normal.
* **Urgency**: $U = 0.65$ | **Cost**: $C = 0.25$ $\rightarrow$ **Net Score**: $0.40$ (Tier 1 / Tier 2)
* **Action**: Does *not* shout or play loud audio. Instead, turns HUD core to a deep soothing amber, plays a very soft chime, and whispers:

> *"Hey... it's past 1:00 AM. You’ve been going hard on this module. Don't forget to push your branch and rest your eyes soon."*

### Scenario C: The Fullscreen Shield (Zero Distraction)

* **Context**: Shreyans is playing an online game or watching a technical talk in fullscreen mode.
* **Perception**: `P_fullscreen = 1.0`. Interruption Cost $C = 1.0$.
* **Action**: Even if a non-critical reminder fires, Net Score $\le 0$. Neumotron remains completely silent until fullscreen exits.

---

## 5. Conversational Spontaneity & Dynamic Persona Engine

To prevent Neumotron from sounding repetitive, her prompts are dynamically flavored with randomized psychological traits:

```python
# Internal Persona Tone Selector
class PersonaState:
    MOODS = ["focused_partner", "warm_confidante", "witty_specialist", "protective_guardian"]
    
    def get_prompt_modifier(self, context):
        if context.is_late_night:
            return "Speak softly, affectionately, and concisely. Keep advice gentle."
        elif context.is_heavy_debugging:
            return "Be sharp, direct, and supportive. Emphasize clarity and calm reassurance."
        elif context.is_morning:
            return "Be energetic, crisp, and ready for action. Provide a sharp, inspiring overview."
        return "Be naturally warm, witty, and intelligent."
```

### Dynamic Openers

Instead of standard robotic formulas (*"Notification: You have an alert"*), Neumotron chooses from organic conversational openers:

* *"Quick heads-up when you have a moment..."*
* *"Hey, I just noticed something in the background..."*
* *"Whenever you reach a stopping point, take a look at..."*
* *"Not to pull you out of the zone, but..."*
