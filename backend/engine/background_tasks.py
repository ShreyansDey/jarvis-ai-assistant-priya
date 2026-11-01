"""
Priya Autonomous Background Task Dispatcher.
Executes long-running, research, or audit tasks asynchronously without blocking
the main voice listening loop or web HUD chat. Delivers a contextual proactive callback
when the task completes.
"""

import time
import threading
from typing import Callable, Any
from engine.audio import speak
from engine.memory import log_message

# Active task registry for status monitoring
_active_tasks = {}
_task_lock = threading.Lock()


def is_task_running(task_name: str) -> bool:
    with _task_lock:
        return task_name in _active_tasks


def dispatch_background_task(
    task_name: str,
    task_fn: Callable[..., Any],
    args: tuple = (),
    user_prompt: str = "",
    estimated_seconds: int = 15,
    custom_intro: str = ""
):
    """
    Spins up an asynchronous background task.
    1. Acknowledges immediately with estimated completion time.
    2. Keeps foreground chat/mic completely unblocked.
    3. Proactively speaks and streams findings once complete with full original context.
    """
    intro = custom_intro or (
        f"I'm on it, Boss! Starting {task_name.replace('_', ' ')} in the background. "
        f"It will take around {estimated_seconds} seconds. "
        f"Feel free to keep chatting or working with me while I run this!"
    )

    # 1. Immediate spoken & HUD acknowledgement
    speak(intro)
    try:
        from server import broadcast_dialogue
        broadcast_dialogue("priya", intro)
    except Exception:
        pass

    # 2. Worker Execution Function
    def _worker():
        with _task_lock:
            _active_tasks[task_name] = {"start_time": time.time(), "prompt": user_prompt}

        try:
            result = task_fn(*args)
        except Exception as e:
            result = f"Encountered an unexpected error while running {task_name}: {e}"

        with _task_lock:
            _active_tasks.pop(task_name, None)

        # 3. Proactive Callback Delivery
        callback_text = (
            f"Hey Boss! Remember when you asked: '{user_prompt}'? "
            f"I just finished the background scan: {result}"
        )

        # Speak proactively and broadcast to Web HUD
        speak(callback_text)

        try:
            # Log turn to PostgreSQL memory table with 'proactive' sender
            log_message("proactive", callback_text)
        except Exception:
            pass

        try:
            from server import broadcast_dialogue
            broadcast_dialogue("priya", callback_text)
        except Exception:
            pass

    # Spin up background daemon thread
    thread = threading.Thread(target=_worker, name=f"PriyaBackgroundTask-{task_name}", daemon=True)
    thread.start()

