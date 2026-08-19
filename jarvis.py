import os
import time
import math
import asyncio
import threading
import tempfile
import datetime
import subprocess
import webbrowser
from urllib.parse import quote

import tkinter as tk
import speech_recognition as sr
import pyautogui
import edge_tts
import pygame

from groq import Groq


# ============================================================
# CONFIGURARE
# ============================================================

WAKE_WORD = "jarvis"

GROQ_MODEL = "openai/gpt-oss-120b"

# Vocea JARVIS
VOICE = "en-US-ChristopherNeural"

# Recunoasterea vocala
# JARVIS va intelege engleza.
STT_LANGUAGE = "en-US"


# ============================================================
# CULORI HUD
# ============================================================

BACKGROUND = "#02070b"
CYAN = "#00e5ff"
CYAN_DARK = "#07343d"
CYAN_DIM = "#087789"
WHITE = "#e5fbff"
GREEN = "#00ff9d"
RED = "#ff3158"
YELLOW = "#ffe66d"
GRAY = "#52717a"
TEXT = "#9edce8"


# ============================================================
# VARIABILE GLOBALE
# ============================================================

running = True
jarvis_active = True

status = "STARTING"
status_color = YELLOW

logs = []
conversation = []

animation = 0

speech_lock = threading.Lock()


# ============================================================
# GROQ
# ============================================================

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

if not GROQ_API_KEY:
    print()
    print("=" * 60)
    print("EROARE: GROQ_API_KEY NU ESTE SETATA.")
    print("=" * 60)
    print()
    print("In CMD ruleaza:")
    print()
    print("set GROQ_API_KEY=CHEIA_TA")
    print()
    raise SystemExit(1)


try:
    client = Groq(api_key=GROQ_API_KEY)

    print("GROQ MODULE READY")
    print("MODEL:", GROQ_MODEL)

except Exception as e:
    print("GROQ ERROR:")
    print(e)
    raise SystemExit(1)


# ============================================================
# AUDIO
# ============================================================

try:
    pygame.mixer.init()
    AUDIO_READY = True
    print("AUDIO READY")

except Exception as e:
    AUDIO_READY = False

    print("AUDIO ERROR:")
    print(e)


# ============================================================
# LOG
# ============================================================

def add_log(message):
    message = str(message)

    print(message)

    logs.append(message)

    if len(logs) > 14:
        logs.pop(0)


# ============================================================
# STATUS
# ============================================================

def set_status(new_status, color):
    global status
    global status_color

    status = new_status
    status_color = color


# ============================================================
# EDGE TTS
# ============================================================

async def generate_voice(text, filename):
    communicator = edge_tts.Communicate(
        text=text,
        voice=VOICE
    )

    await communicator.save(filename)


def speak(text):
    if not text:
        return

    text = str(text).strip()

    if not text:
        return

    print()
    print("[JARVIS]:", text)

    add_log("JARVIS > " + text)

    filename = os.path.join(
        tempfile.gettempdir(),
        "jarvis_voice.mp3"
    )

    # Evitam doua raspunsuri audio simultan.
    with speech_lock:

        try:
            asyncio.run(
                generate_voice(
                    text,
                    filename
                )
            )

            if not AUDIO_READY:
                add_log("AUDIO PLAYER NOT READY")
                return

            pygame.mixer.music.load(filename)

            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy():
                time.sleep(0.05)

            try:
                pygame.mixer.music.unload()
            except Exception:
                pass

        except Exception as e:
            add_log("TTS ERROR: " + str(e))


# ============================================================
# MICROFON
# ============================================================

recognizer = sr.Recognizer()

recognizer.pause_threshold = 0.7
recognizer.energy_threshold = 300
recognizer.dynamic_energy_threshold = True

try:
    microphone = sr.Microphone()

except Exception as e:
    print("MICROPHONE ERROR:")
    print(e)

    microphone = None


# ============================================================
# ASCULTARE
# ============================================================

def listen(timeout=5, phrase_time_limit=8):

    if microphone is None:
        return ""

    try:
        with microphone as source:

            audio = recognizer.listen(
                source,
                timeout=timeout,
                phrase_time_limit=phrase_time_limit
            )

    except sr.WaitTimeoutError:
        return ""

    except Exception as e:
        add_log("MIC ERROR: " + str(e))
        return ""

    try:

        text = recognizer.recognize_google(
            audio,
            language=STT_LANGUAGE
        )

        text = text.lower().strip()

        print("[YOU]:", text)

        add_log("YOU > " + text)

        return text

    except sr.UnknownValueError:
        return ""

    except sr.RequestError as e:
        add_log("SPEECH API ERROR: " + str(e))
        return ""


# ============================================================
# GOOGLE
# ============================================================

def google_search(query):

    query = query.strip()

    if not query:
        speak("What do you want me to search for?")
        return

    speak("Searching Google for " + query)

    url = (
        "https://www.google.com/search?q="
        + quote(query)
    )

    webbrowser.open(url)


# ============================================================
# SITE-URI
# ============================================================

SITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "discord": "https://discord.com/app",
    "chatgpt": "https://chatgpt.com",
}


def open_site(command):

    for name, url in SITES.items():

        if name in command:

            speak("Opening " + name)

            webbrowser.open(url)

            return True

    return False


# ============================================================
# APLICATII WINDOWS
# ============================================================

APPS = {
    "calculator": "calc.exe",
    "notepad": "notepad.exe",
    "paint": "mspaint.exe",
    "cmd": "cmd.exe",
    "powershell": "powershell.exe",
    "explorer": "explorer.exe",
    "task manager": "taskmgr.exe",
    "control panel": "control.exe",
}


def open_app(command):

    for name, executable in APPS.items():

        if name in command:

            speak("Opening " + name)

            try:

                subprocess.Popen(
                    executable,
                    shell=True
                )

            except Exception as e:

                add_log(
                    "APP ERROR: " + str(e)
                )

            return True

    return False


# ============================================================
# PORNIRE PROGRAM INSTALAT
# ============================================================

def launch_program(command):

    prefixes = (
        "open ",
        "start ",
        "launch ",
        "run ",
    )

    name = command.strip()

    for prefix in prefixes:

        if name.startswith(prefix):

            name = name[len(prefix):].strip()

            break

    if not name:
        return False

    try:

        result = subprocess.run(
            ["where", name],
            capture_output=True,
            text=True,
            timeout=3
        )

        if result.returncode == 0:

            paths = (
                result.stdout
                .strip()
                .splitlines()
            )

            if paths:

                speak("Starting " + name)

                subprocess.Popen(
                    paths[0]
                )

                return True

    except Exception as e:

        add_log(
            "PROGRAM ERROR: " + str(e)
        )

    return False


# ============================================================
# MOUSE
# ============================================================

def mouse_control(command):

    if (
        "left click" in command
        or "click left" in command
    ):

        pyautogui.click()

        speak("Done.")

        return True


    if (
        "right click" in command
        or "click right" in command
    ):

        pyautogui.rightClick()

        speak("Done.")

        return True


    if (
        "double click" in command
    ):

        pyautogui.doubleClick()

        speak("Done.")

        return True


    if (
        "mouse left" in command
        or "move mouse left" in command
    ):

        pyautogui.moveRel(
            -150,
            0,
            duration=0.25
        )

        return True


    if (
        "mouse right" in command
        or "move mouse right" in command
    ):

        pyautogui.moveRel(
            150,
            0,
            duration=0.25
        )

        return True


    if (
        "mouse up" in command
        or "move mouse up" in command
    ):

        pyautogui.moveRel(
            0,
            -150,
            duration=0.25
        )

        return True


    if (
        "mouse down" in command
        or "move mouse down" in command
    ):

        pyautogui.moveRel(
            0,
            150,
            duration=0.25
        )

        return True


    if "scroll up" in command:

        pyautogui.scroll(5)

        return True


    if "scroll down" in command:

        pyautogui.scroll(-5)

        return True


    return False


# ============================================================
# TASTATURA
# ============================================================

def keyboard_control(command):

    combinations = {

        "alt tab": ("alt", "tab"),

        "alt f4": ("alt", "f4"),

        "control c": ("ctrl", "c"),

        "ctrl c": ("ctrl", "c"),

        "control v": ("ctrl", "v"),

        "ctrl v": ("ctrl", "v"),

        "control x": ("ctrl", "x"),

        "ctrl x": ("ctrl", "x"),

        "control z": ("ctrl", "z"),

        "ctrl z": ("ctrl", "z"),

        "control a": ("ctrl", "a"),

        "ctrl a": ("ctrl", "a"),

        "control s": ("ctrl", "s"),

        "ctrl s": ("ctrl", "s"),

    }


    for phrase, keys in combinations.items():

        if phrase in command:

            pyautogui.hotkey(*keys)

            return True


    if command.startswith("type "):

        text = command[5:].strip()

        if text:

            pyautogui.write(
                text,
                interval=0.02
            )

        return True


    keys = {

        "enter": "enter",
        "space": "space",
        "escape": "esc",
        "esc": "esc",
        "tab": "tab",
        "backspace": "backspace",
        "delete": "delete",

        "arrow up": "up",
        "up arrow": "up",

        "arrow down": "down",
        "down arrow": "down",

        "arrow left": "left",
        "left arrow": "left",

        "arrow right": "right",
        "right arrow": "right",
    }


    for phrase, key in keys.items():

        if command == phrase:

            pyautogui.press(key)

            return True


    return False


# ============================================================
# WINDOWS CONTROL
# ============================================================

def windows_control(command):

    if (
        "show desktop" in command
        or command == "desktop"
    ):

        pyautogui.hotkey(
            "win",
            "d"
        )

        return True


    if (
        "open start" in command
        or command == "start"
    ):

        pyautogui.press("win")

        return True


    if (
        "close window" in command
    ):

        pyautogui.hotkey(
            "alt",
            "f4"
        )

        return True


    if (
        "switch window" in command
        or "change window" in command
    ):

        pyautogui.hotkey(
            "alt",
            "tab"
        )

        return True


    return False


# ============================================================
# ORA
# ============================================================

def tell_time():

    now = datetime.datetime.now()

    speak(
        "The time is "
        + now.strftime("%H:%M")
    )


# ============================================================
# DATA
# ============================================================

def tell_date():

    now = datetime.datetime.now()

    speak(
        "Today's date is "
        + now.strftime("%B %d, %Y")
    )


# ============================================================
# AI GROQ
# ============================================================

def ask_ai(text):

    global conversation

    try:

        conversation.append({
            "role": "user",
            "content": text
        })

        conversation = conversation[-12:]

        messages = [

            {
                "role": "system",

                "content": (
                    "You are JARVIS, a personal "
                    "voice assistant. "
                    "Speak naturally and concisely. "
                    "The user is speaking English. "
                    "Answer in English unless the user "
                    "clearly asks for another language. "
                    "Be intelligent, calm, helpful and "
                    "slightly witty. "
                    "Never claim that you performed a "
                    "computer action unless the program "
                    "actually performed it."
                )
            }

        ]

        messages.extend(conversation)

        response = (
            client
            .chat
            .completions
            .create(
                model=GROQ_MODEL,
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )
        )

        answer = (
            response
            .choices[0]
            .message
            .content
            .strip()
        )

        conversation.append({
            "role": "assistant",
            "content": answer
        })

        return answer

    except Exception as e:

        add_log(
            "GROQ ERROR: " + str(e)
        )

        return (
            "I cannot contact my AI module "
            "right now."
        )


# ============================================================
# PROCESARE COMANDA
# ============================================================

def process_command(command):

    command = (
        command
        .lower()
        .strip()
    )

    if not command:
        return True


    # ========================================================
    # STANDBY
    # ========================================================

    if command in (
        "goodbye",
        "good bye",
        "standby",
        "go to standby",
        "stop listening",
        "that's all",
        "thats all",
    ):

        speak(
            "Understood. Returning to standby."
        )

        return "standby"


    # ========================================================
    # ORA
    # ========================================================

    if (
        command == "time"
        or "what time is it" in command
        or "tell me the time" in command
    ):

        tell_time()

        return True


    # ========================================================
    # DATA
    # ========================================================

    if (
        command == "date"
        or "what is today's date" in command
        or "what's today's date" in command
    ):

        tell_date()

        return True


    # ========================================================
    # GOOGLE
    # ========================================================

    search_prefixes = (
        "search google for ",
        "search for ",
        "google ",
    )


    for prefix in search_prefixes:

        if command.startswith(prefix):

            query = command[
                len(prefix):
            ].strip()

            google_search(query)

            return True


    # ========================================================
    # MOUSE
    # ========================================================

    try:

        if mouse_control(command):
            return True

    except Exception as e:

        add_log(
            "MOUSE ERROR: " + str(e)
        )


    # ========================================================
    # KEYBOARD
    # ========================================================

    try:

        if keyboard_control(command):
            return True

    except Exception as e:

        add_log(
            "KEYBOARD ERROR: " + str(e)
        )


    # ========================================================
    # WINDOWS
    # ========================================================

    try:

        if windows_control(command):
            return True

    except Exception as e:

        add_log(
            "WINDOW ERROR: " + str(e)
        )


    # ========================================================
    # SITE
    # ========================================================

    if (
        "open " in command
        or command.startswith("go to ")
    ):

        if open_site(command):
            return True


    # ========================================================
    # APLICATIE
    # ========================================================

    if (
        command.startswith("open ")
        or command.startswith("start ")
        or command.startswith("launch ")
        or command.startswith("run ")
    ):

        if open_app(command):
            return True

        if launch_program(command):
            return True


    # ========================================================
    # AI
    # ========================================================

    set_status(
        "THINKING",
        CYAN
    )

    answer = ask_ai(command)

    speak(answer)

    set_status(
        "LISTENING",
        GREEN
    )

    return True


# ============================================================
# ASISTENT VOCAL
# ============================================================

def assistant_loop():

    global jarvis_active

    if microphone is None:

        set_status(
            "NO MICROPHONE",
            RED
        )

        return


    # ========================================================
    # CALIBRARE MICROFON
    # ========================================================

    try:

        set_status(
            "CALIBRATING",
            YELLOW
        )

        add_log(
            "CALIBRATING MICROPHONE"
        )

        with microphone as source:

            recognizer.adjust_for_ambient_noise(
                source,
                duration=1
            )

    except Exception as e:

        add_log(
            "CALIBRATION ERROR: " + str(e)
        )


    speak(
        "Systems are online. "
        "Say Jarvis to activate me."
    )


    # ========================================================
    # LOOP PRINCIPAL
    # ========================================================

    while running and jarvis_active:

        set_status(
            "WAITING FOR JARVIS",
            CYAN
        )

        text = listen(
            timeout=2,
            phrase_time_limit=5
        )


        if not running:
            break


        if not jarvis_active:
            break


        # ====================================================
        # WAKE WORD
        # ====================================================

        if WAKE_WORD in text:

            set_status(
                "ACTIVE",
                GREEN
            )

            speak(
                "Yes? I'm listening."
            )


            # =================================================
            # CONVERSATIE CONTINUA
            # =================================================

            while running and jarvis_active:

                set_status(
                    "LISTENING",
                    GREEN
                )

                command = listen(
                    timeout=8,
                    phrase_time_limit=12
                )


                if not running:
                    break


                if not command:

                    speak(
                        "I didn't hear anything. "
                        "Returning to standby."
                    )

                    break


                # =================================================
                # DACA SPUNE JARVIS DIN NOU
                # =================================================

                if WAKE_WORD in command:

                    command = command.replace(
                        WAKE_WORD,
                        ""
                    ).strip()


                    if not command:

                        speak(
                            "Yes?"
                        )

                        continue


                # =================================================
                # EXECUTA COMANDA
                # =================================================

                result = process_command(
                    command
                )


                if result == "standby":

                    break


        else:

            continue


    set_status(
        "SYSTEM OFFLINE",
        RED
    )


# ============================================================
# HUD
# ============================================================

root = tk.Tk()

root.title("JARVIS")

root.configure(
    bg=BACKGROUND
)

root.attributes(
    "-fullscreen",
    True
)

screen_w = root.winfo_screenwidth()
screen_h = root.winfo_screenheight()

canvas = tk.Canvas(
    root,
    bg=BACKGROUND,
    highlightthickness=0
)

canvas.pack(
    fill="both",
    expand=True
)


# ============================================================
# GRID
# ============================================================

def draw_grid():

    spacing = 70

    for x in range(
        0,
        screen_w,
        spacing
    ):

        canvas.create_line(
            x,
            0,
            x,
            screen_h,
            fill="#04151b"
        )


    for y in range(
        0,
        screen_h,
        spacing
    ):

        canvas.create_line(
            0,
            y,
            screen_w,
            y,
            fill="#04151b"
        )


# ============================================================
# HEADER
# ============================================================

def draw_header():

    canvas.create_text(
        40,
        35,
        text="J.A.R.V.I.S",
        fill=CYAN,
        font=(
            "Consolas",
            28,
            "bold"
        ),
        anchor="w"
    )


    canvas.create_text(
        43,
        68,
        text="PERSONAL ARTIFICIAL INTELLIGENCE",
        fill=GRAY,
        font=(
            "Consolas",
            9
        ),
        anchor="w"
    )


    canvas.create_text(
        screen_w - 40,
        35,
        text="MARK VII",
        fill=CYAN,
        font=(
            "Consolas",
            13,
            "bold"
        ),
        anchor="e"
    )


# ============================================================
# PANEL STANGA
# ============================================================

def draw_left_panel():

    x1 = 35
    y1 = 115

    x2 = 285
    y2 = screen_h - 100


    canvas.create_rectangle(
        x1,
        y1,
        x2,
        y2,
        outline=CYAN_DARK
    )


    canvas.create_text(
        x1 + 18,
        y1 + 25,
        text="SYSTEM STATUS",
        fill=CYAN,
        font=(
            "Consolas",
            11,
            "bold"
        ),
        anchor="w"
    )


    items = (
        "VOICE",
        "GROQ AI",
        "MICROPHONE",
        "MOUSE",
        "KEYBOARD",
        "WINDOWS",
        "BROWSER",
        "APPLICATIONS",
    )


    y = y1 + 65


    for item in items:

        canvas.create_text(
            x1 + 18,
            y,
            text=item,
            fill=GRAY,
            font=(
                "Consolas",
                9
            ),
            anchor="w"
        )


        canvas.create_text(
            x2 - 18,
            y,
            text="READY",
            fill=GREEN,
            font=(
                "Consolas",
                9,
                "bold"
            ),
            anchor="e"
        )


        y += 30


    canvas.create_text(
        x1 + 18,
        y2 - 50,
        text="WAKE WORD",
        fill=GRAY,
        font=(
            "Consolas",
            9
        ),
        anchor="w"
    )


    canvas.create_text(
        x1 + 18,
        y2 - 25,
        text='"JARVIS"',
        fill=CYAN,
        font=(
            "Consolas",
            12,
            "bold"
        ),
        anchor="w"
    )


# ============================================================
# ARC REACTOR
# ============================================================

def draw_reactor():

    global animation

    canvas.delete("reactor")

    cx = screen_w // 2
    cy = screen_h // 2

    animation += 2


    # Inele reactorului

    for i in range(6):

        wave = math.sin(
            math.radians(
                animation + i * 30
            )
        )

        radius = (
            75
            + i * 27
            + int(4 * wave)
        )


        ring_color = (
            CYAN
            if i % 2 == 0
            else CYAN_DARK
        )


        canvas.create_oval(
            cx - radius,
            cy - radius,
            cx + radius,
            cy + radius,
            outline=ring_color,
            width=1,
            tags="reactor"
        )


    radius = 135


    canvas.create_arc(
        cx - radius,
        cy - radius,
        cx + radius,
        cy + radius,
        start=animation * 2,
        extent=100,
        style=tk.ARC,
        outline=CYAN,
        width=3,
        tags="reactor"
    )


    canvas.create_arc(
        cx - radius,
        cy - radius,
        cx + radius,
        cy + radius,
        start=animation * 2 + 180,
        extent=80,
        style=tk.ARC,
        outline=CYAN_DIM,
        width=3,
        tags="reactor"
    )


    # Segmente

    for angle in range(
        0,
        360,
        45
    ):

        r1 = 155
        r2 = 175

        radians = math.radians(
            angle + animation
        )


        x1 = (
            cx
            + math.cos(radians) * r1
        )

        y1 = (
            cy
            + math.sin(radians) * r1
        )


        x2 = (
            cx
            + math.cos(radians) * r2
        )

        y2 = (
            cy
            + math.sin(radians) * r2
        )


        canvas.create_line(
            x1,
            y1,
            x2,
            y2,
            fill=CYAN,
            width=2,
            tags="reactor"
        )


    # Puls

    pulse = int(
        7 * math.sin(
            math.radians(
                animation * 2
            )
        )
    )

    size = 43 + pulse


    canvas.create_oval(
        cx - size,
        cy - size,
        cx + size,
        cy + size,
        fill=CYAN_DARK,
        outline=CYAN,
        width=3,
        tags="reactor"
    )


    canvas.create_oval(
        cx - 23,
        cy - 23,
        cx + 23,
        cy + 23,
        fill="#009fbc",
        outline=WHITE,
        width=2,
        tags="reactor"
    )


    canvas.create_oval(
        cx - 10,
        cy - 10,
        cx + 10,
        cy + 10,
        fill=WHITE,
        outline="",
        tags="reactor"
    )


    canvas.create_text(
        cx,
        cy + 205,
        text="ARC REACTOR",
        fill=CYAN,
        font=(
            "Consolas",
            11,
            "bold"
        ),
        tags="reactor"
    )


    canvas.create_text(
        cx,
        cy + 228,
        text=status,
        fill=status_color,
        font=(
            "Consolas",
            11,
            "bold"
        ),
        tags="reactor"
    )


    root.after(
        30,
        draw_reactor
    )


# ============================================================
# ACTIVITY LOG
# ============================================================

def draw_dynamic():

    canvas.delete("dynamic")

    x1 = screen_w - 330
    y1 = 115

    x2 = screen_w - 35
    y2 = screen_h - 100


    canvas.create_rectangle(
        x1,
        y1,
        x2,
        y2,
        outline=CYAN_DARK,
        tags="dynamic"
    )


    canvas.create_text(
        x1 + 18,
        y1 + 25,
        text="ACTIVITY LOG",
        fill=CYAN,
        font=(
            "Consolas",
            11,
            "bold"
        ),
        anchor="w",
        tags="dynamic"
    )


    y = y1 + 60


    for item in logs[-10:]:

        display = str(item)

        if len(display) > 34:

            display = (
                display[:31]
                + "..."
            )


        canvas.create_text(
            x1 + 18,
            y,
            text=display,
            fill=TEXT,
            font=(
                "Consolas",
                8
            ),
            anchor="w",
            tags="dynamic"
        )


        y += 27


    now = datetime.datetime.now()


    canvas.create_text(
        x2 - 15,
        y2 - 20,
        text=now.strftime("%H:%M:%S"),
        fill=CYAN,
        font=(
            "Consolas",
            9
        ),
        anchor="e",
        tags="dynamic"
    )


    root.after(
        250,
        draw_dynamic
    )


# ============================================================
# BUTOANE
# ============================================================

def draw_buttons():

    y = screen_h - 65


    canvas.create_rectangle(
        40,
        y,
        220,
        y + 38,
        outline=CYAN
    )


    canvas.create_text(
        130,
        y + 19,
        text="START JARVIS",
        fill=CYAN,
        font=(
            "Consolas",
            10,
            "bold"
        )
    )


    canvas.create_rectangle(
        240,
        y,
        420,
        y + 38,
        outline=RED
    )


    canvas.create_text(
        330,
        y + 19,
        text="STOP JARVIS",
        fill=RED,
        font=(
            "Consolas",
            10,
            "bold"
        )
    )


    canvas.create_rectangle(
        screen_w - 220,
        y,
        screen_w - 40,
        y + 38,
        outline=GRAY
    )


    canvas.create_text(
        screen_w - 130,
        y + 19,
        text="ESC / EXIT",
        fill=GRAY,
        font=(
            "Consolas",
            10,
            "bold"
        )
    )


# ============================================================
# START
# ============================================================

def start_jarvis():

    global jarvis_active

    if jarvis_active:
        return

    jarvis_active = True

    threading.Thread(
        target=assistant_loop,
        daemon=True
    ).start()


# ============================================================
# STOP
# ============================================================

def stop_jarvis():

    global jarvis_active

    jarvis_active = False

    set_status(
        "SYSTEM OFFLINE",
        RED
    )

    add_log(
        "JARVIS OFFLINE"
    )


# ============================================================
# INCHIDERE
# ============================================================

def close_program():

    global running
    global jarvis_active

    running = False
    jarvis_active = False

    set_status(
        "SYSTEM OFFLINE",
        RED
    )


    try:
        pygame.mixer.stop()
    except Exception:
        pass


    try:
        pygame.mixer.quit()
    except Exception:
        pass


    try:
        root.destroy()
    except Exception:
        pass


# ============================================================
# CLICK HUD
# ============================================================

def hud_click(event):

    y = screen_h - 65


    # START

    if (
        40 <= event.x <= 220
        and y <= event.y <= y + 38
    ):

        start_jarvis()

        return


    # STOP

    if (
        240 <= event.x <= 420
        and y <= event.y <= y + 38
    ):

        stop_jarvis()

        return


    # EXIT

    if (
        screen_w - 220
        <= event.x
        <= screen_w - 40
        and y
        <= event.y
        <= y + 38
    ):

        close_program()


# ============================================================
# INITIALIZARE HUD
# ============================================================

canvas.bind(
    "<Button-1>",
    hud_click
)

root.bind(
    "<Escape>",
    lambda event: close_program()
)


add_log(
    "JARVIS HUD INITIALIZED"
)

add_log(
    "GROQ AI READY"
)

add_log(
    "MODEL: " + GROQ_MODEL
)

add_log(
    "VOICE: " + VOICE
)

add_log(
    "LANGUAGE: EN-US"
)

add_log(
    "DESKTOP CONTROL READY"
)

add_log(
    "MOUSE CONTROL READY"
)

add_log(
    "KEYBOARD CONTROL READY"
)

add_log(
    "CONTINUOUS CONVERSATION READY"
)

add_log(
    'SAY "JARVIS" TO ACTIVATE'
)


# ============================================================
# DESENEAZA HUD
# ============================================================

draw_grid()

draw_header()

draw_left_panel()

draw_buttons()

draw_reactor()

draw_dynamic()


# ============================================================
# PORNESTE JARVIS
# ============================================================

threading.Thread(
    target=assistant_loop,
    daemon=True
).start()


# ============================================================
# MAIN LOOP
# ============================================================

try:

    root.mainloop()

except KeyboardInterrupt:

    close_program()

except Exception as e:

    print()
    print("=" * 60)
    print("JARVIS ERROR")
    print("=" * 60)
    print(e)
    print()

    close_program()