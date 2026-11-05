import re

import os

from dotenv import load_dotenv

load_dotenv()

USER_NAME = os.getenv("USER_NAME", "Boss")

import datetime

import ctypes

import subprocess





def get_battery_status() -> str:

    """Checks laptop battery level and charging status using psutil."""

    try:

        import psutil

        battery = psutil.sensors_battery()

        if battery is None:

            return "I couldn't detect a battery. Your system appears to be connected to direct power."



        percent = int(battery.percent)

        plugged = battery.power_plugged

        status = "plugged in and charging" if plugged else "running on battery"



        if percent <= 20 and not plugged:

            return f"Warning Boss, your battery is at {percent} percent and running low. Please plug in your charger."

        return f"Your battery is at {percent} percent, and currently {status}."

    except Exception:

        return "Sorry Boss, I couldn't read the battery status right now."





def get_system_performance() -> str:

    """Checks current CPU usage and RAM consumption using psutil."""

    try:

        import psutil

        cpu = int(psutil.cpu_percent(interval=0.5))

        ram = int(psutil.virtual_memory().percent)

        return f"CPU usage is at {cpu} percent, and {ram} percent of your memory is currently in use."

    except Exception:

        return "Sorry, I couldn't retrieve the system performance statistics."





def take_screenshot() -> str:

    """Captures the current desktop screen and saves it to a screenshots/ folder."""

    try:

        from PIL import ImageGrab

        shots_dir = os.path.join(os.path.dirname(__file__), "..", "screenshots")

        os.makedirs(shots_dir, exist_ok=True)



        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

        filename = f"screenshot_{timestamp}.png"

        filepath = os.path.join(shots_dir, filename)



        try:

            img = ImageGrab.grab(all_screens=True)

        except Exception:

            img = ImageGrab.grab()



        img.save(filepath)

        return "Screenshot captured and saved to your screenshots folder, Boss."

    except Exception as e:

        return f"Sorry Boss, I was unable to capture the screenshot right now."







def lock_workstation() -> str:

    """Instantly locks the Windows workstation (equivalent to Win + L)."""

    try:

        ctypes.windll.user32.LockWorkStation()

        return "Locking your computer now."

    except Exception:

        return "Could not lock the computer."





def set_volume_percentage(percent: int) -> str:

    """Sets master system volume to an exact percentage (0 to 100) using pycaw."""

    try:

        from pycaw.pycaw import AudioUtilities

        percent = max(0, min(100, int(percent)))

        speakers = AudioUtilities.GetSpeakers()

        speakers.EndpointVolume.SetMasterVolumeLevelScalar(percent / 100.0, None)

        return f"Volume set to {percent} percent."

    except Exception as e:

        return f"Sorry Boss, I couldn't set the volume: {e}"





def volume_up(steps=5) -> str:

    """Increases master volume using Windows multimedia key events."""

    for _ in range(steps):

        ctypes.windll.user32.keybd_event(0xAF, 0, 0, 0)

        ctypes.windll.user32.keybd_event(0xAF, 0, 2, 0)

    return "Turned the volume up."





def volume_down(steps=5) -> str:

    """Decreases master volume using Windows multimedia key events."""

    for _ in range(steps):

        ctypes.windll.user32.keybd_event(0xAE, 0, 0, 0)

        ctypes.windll.user32.keybd_event(0xAE, 0, 2, 0)

    return "Turned the volume down."





def toggle_mute() -> str:

    """Mutes or unmutes the audio output."""

    ctypes.windll.user32.keybd_event(0xAD, 0, 0, 0)

    ctypes.windll.user32.keybd_event(0xAD, 0, 2, 0)

    return "Toggled mute."





from libraries.applibrary import APPS, APP_FALLBACKS, APP_PROCESSES





def launch_application(command: str) -> str:

    """

    Launches recognized Windows desktop programs, UWP/AppsFolder packages,

    URI schemes, or web applications with multi-tier fallback sequences.

    """

    import webbrowser

    command_lower = command.lower().strip()



    # Sort apps by key length descending to prevent substring collisions (e.g., 'vs code' before 'code')

    sorted_apps = sorted(APPS.items(), key=lambda x: len(x[0]), reverse=True)



    for name, primary_target in sorted_apps:

        # Check boundary match or containment

        if re.search(rf"\b{re.escape(name)}\b", command_lower) or name in command_lower:

            candidates = APP_FALLBACKS.get(name, [primary_target])

            if primary_target not in candidates:

                candidates = [primary_target] + candidates



            for target in candidates:

                try:

                    if target.startswith("http://") or target.startswith("https://"):

                        webbrowser.open(target)

                        return f"Opening {name.title()}."

                    else:

                        subprocess.Popen(target, shell=True)

                        return f"Opening {name.title()}."

                except Exception:

                    continue



            # If all candidates threw exceptions and it's WhatsApp, fallback to web

            if "whatsapp" in name:

                try:

                    webbrowser.open("https://web.whatsapp.com")

                    return "Opening WhatsApp Web in your browser."

                except Exception:

                    pass



            return f"Sorry Boss, I couldn't open {name.title()}."

    return ""





def close_application(command: str) -> str:

    """

    Terminates recognized desktop programs cleanly using mapped process names

    without throwing errors on URL targets.

    """

    command_lower = command.lower().strip()

    sorted_apps = sorted(APPS.items(), key=lambda x: len(x[0]), reverse=True)



    for name, binary in sorted_apps:

        if re.search(rf"\b{re.escape(name)}\b", command_lower) or name in command_lower:

            # 1. Check mapped process names

            procs = APP_PROCESSES.get(name, [])

            if procs:

                killed_any = False

                for proc in procs:

                    try:

                        res = subprocess.run(f"taskkill /f /im {proc}", shell=True, capture_output=True, text=True, timeout=2)

                        if res.returncode == 0 or "SUCCESS" in (res.stdout or ""):

                            killed_any = True

                    except Exception:

                        pass

                if killed_any:

                    return f"Closed {name.title()}."

                return f"Closed {name.title()} (or it wasn't running)."



            # 2. If it's a web-only target

            if binary.startswith("http://") or binary.startswith("https://"):

                return f"To close {name.title()}, please close its browser tab."



            # 3. Fallback to extracting executable name

            clean_bin = binary.replace("start ", "").replace(":", "").strip()

            if not clean_bin.endswith(".exe"):

                clean_bin = f"{clean_bin}.exe"

            try:

                subprocess.run(f"taskkill /f /im {clean_bin}", shell=True, capture_output=True, timeout=2)

                return f"Closed {name.title()}."

            except Exception:

                return f"Could not close {name.title()}."



    return ""





# ==============================================================================

# WINDOW & DESKTOP MANAGEMENT

# ==============================================================================



def minimize_all_windows() -> str:

    """Minimizes all open windows to show the desktop (Win + D)."""

    try:

        # Press Win (0x5B) + D (0x44)

        ctypes.windll.user32.keybd_event(0x5B, 0, 0, 0)

        ctypes.windll.user32.keybd_event(0x44, 0, 0, 0)

        ctypes.windll.user32.keybd_event(0x44, 0, 2, 0)

        ctypes.windll.user32.keybd_event(0x5B, 0, 2, 0)

        return "Minimizing all windows."

    except Exception:

        return "Sorry Boss, I couldn't minimize the windows."





def get_active_window_title() -> str:

    """Returns the title of the currently focused foreground window."""

    try:

        hwnd = ctypes.windll.user32.GetForegroundWindow()

        if not hwnd:

            return "No active window detected."

        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)

        buff = ctypes.create_unicode_buffer(length + 1)

        ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)

        title = buff.value.strip()

        if not title:

            return "Your desktop or an unnamed window is currently active."

        return f"You are currently viewing {title}."

    except Exception:

        return "I couldn't retrieve the active window."





# ==============================================================================

# PROCESS & RESOURCE SUPERVISION

# ==============================================================================



def get_top_processes(limit: int = 3) -> str:

    """Finds the top memory-consuming processes currently running."""

    try:

        import psutil

        procs = []

        for p in psutil.process_iter(['name', 'memory_info']):

            try:

                mem_mb = p.info['memory_info'].rss / (1024 * 1024)

                name = p.info['name']

                if name and mem_mb > 50:

                    procs.append((name, mem_mb))

            except (psutil.NoSuchProcess, psutil.AccessDenied):

                continue



        # Sort descending by memory consumption

        procs.sort(key=lambda x: x[1], reverse=True)

        top = procs[:limit]



        if not top:

            return "Your system memory is running clear, Boss."



        summaries = []

        for name, mb in top:

            clean_name = name.replace(".exe", "").title()

            if mb >= 1024:

                gb = round(mb / 1024, 1)

                summaries.append(f"{clean_name} using {gb} gigabytes")

            else:

                summaries.append(f"{clean_name} using {int(mb)} megabytes")



        result = ", and ".join(summaries)

        return f"The top memory consumers right now are {result}."

    except Exception as e:

        return f"Couldn't check process list: {e}"





def kill_process_by_name(process_name: str) -> str:

    """Safely terminates all instances of a target process by name."""

    try:

        import psutil

        clean_target = process_name.lower().replace(".exe", "").strip()

        killed_count = 0



        for p in psutil.process_iter(['name']):

            try:

                p_name = p.info['name'].lower()

                if clean_target in p_name:

                    p.terminate()

                    killed_count += 1

            except (psutil.NoSuchProcess, psutil.AccessDenied):

                continue



        if killed_count > 0:

            return f"Closed {killed_count} instance of {clean_target.title()} for you."

        return f"I couldn't find any active process named {clean_target}."

    except Exception as e:

        return f"Failed to close process: {e}"





# ==============================================================================

# FILE SYSTEM EXPLORATION & AUTO-ORGANIZER

# ==============================================================================



DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")



FILE_CATEGORIES = {

    "Images": [".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".ico"],

    "Documents": [".pdf", ".docx", ".doc", ".xlsx", ".pptx", ".txt", ".csv", ".rtf"],

    "Installers": [".exe", ".msi", ".iso", ".bat"],

    "Code": [".py", ".c", ".cpp", ".java", ".js", ".html", ".css", ".json", ".sql", ".ts"],

    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],

    "Media": [".mp3", ".wav", ".mp4", ".mkv", ".avi", ".mov", ".flac"],

}





def organize_downloads() -> str:

    """Automatically categorizes and organizes files in the user's Downloads folder."""

    if not os.path.exists(DOWNLOADS_DIR):

        return "I couldn't locate your Downloads folder, Boss."



    moved_count = 0

    categories_used = set()



    try:

        for item in os.listdir(DOWNLOADS_DIR):

            item_path = os.path.join(DOWNLOADS_DIR, item)



            # Skip directories

            if os.path.isdir(item_path):

                continue



            _, ext = os.path.splitext(item)

            ext = ext.lower()



            target_folder = "Others"

            for category, extensions in FILE_CATEGORIES.items():

                if ext in extensions:

                    target_folder = category

                    break



            category_path = os.path.join(DOWNLOADS_DIR, target_folder)

            os.makedirs(category_path, exist_ok=True)



            dest_path = os.path.join(category_path, item)

            # Avoid overwriting existing files

            if not os.path.exists(dest_path):

                os.rename(item_path, dest_path)

                moved_count += 1

                categories_used.add(target_folder)



        if moved_count == 0:

            return "Your Downloads folder is already clean and organized, Boss!"



        cats_str = ", ".join(sorted(categories_used))

        return f"Done! I organized {moved_count} files in your Downloads folder into {cats_str}."



    except Exception as e:

        return f"Sorry Boss, encountered an issue organizing downloads: {e}"





def search_files(query: str, search_root: str = None, max_results: int = 5) -> str:

    """Searches for files matching a query across specified directories."""

    clean_query = query.lower().strip()

    default_root = os.getenv("WORKSPACE_DIR", os.path.expanduser("~"))

    search_root = search_root or default_root

    if not os.path.exists(search_root):

        search_root = os.path.expanduser("~")



    matches = []

    try:

        for root, dirs, files in os.walk(search_root):

            # Skip hidden and cache folders

            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ["node_modules", "__pycache__", ".git", "venv", ".venv"]]



            for file in files:

                if clean_query in file.lower():

                    matches.append(os.path.join(root, file))

                    if len(matches) >= max_results:

                        break

            if len(matches) >= max_results:

                break



        if not matches:

            return f"I searched in your directory, but couldn't find any files matching '{query}', Boss."



        file_names = [os.path.basename(m) for m in matches]

        result_speech = ", ".join(file_names)

        return f"I found {len(matches)} matching files: {result_speech}."



    except Exception as e:

        return f"Error while searching for files: {e}"

