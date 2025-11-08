import sounddevice as sd
import numpy as np
import tkinter as tk
import whisper
import tempfile
import warnings
import time
import threading
from scipy.io.wavfile import write
import argostranslate.package, argostranslate.translate

# =====================
# Configuration
# =====================
SAMPLE_RATE = 44100
SOURCE_LANG = "en"
TARGET_LANG = "lt"

# =====================
# Setup
# =====================
warnings.filterwarnings("ignore", message="FP16 is not supported on CPU")

# Load Whisper
model = whisper.load_model("base")
if model.device.type == "cpu":
    model = model.float()

# Load Argos Translate model
available_packages = argostranslate.package.get_available_packages()
for pkg in available_packages:
    if pkg.from_code == SOURCE_LANG and pkg.to_code == TARGET_LANG:
        argostranslate.package.install_from_path(pkg.download())
        break

installed_languages = argostranslate.translate.get_installed_languages()
from_lang = next(filter(lambda x: x.code == SOURCE_LANG, installed_languages))
to_lang = next(filter(lambda x: x.code == TARGET_LANG, installed_languages))
translation = from_lang.get_translation(to_lang)

# =====================
# Globals
# =====================
is_recording = False
recording_data = []
recording_stream = None
current_volume = 0.0

# =====================
# Audio Functions
# =====================
def audio_callback(indata, frames, time_info, status):
    global recording_data, current_volume
    if is_recording:
        recording_data.append(indata.copy())
        current_volume = np.sqrt(np.mean(indata ** 2)) * 10

def start_recording_stream():
    global recording_data, recording_stream
    recording_data = []
    recording_stream = sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        callback=audio_callback
    )
    recording_stream.start()
    print("Recording started...")

def stop_recording_stream():
    global recording_stream, recording_data
    if recording_stream:
        recording_stream.stop()
        recording_stream.close()
        print("Recording stopped.")
    audio = np.concatenate(recording_data, axis=0)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    write(tmp.name, SAMPLE_RATE, audio)
    return tmp.name

# =====================
# Processing Functions
# =====================
def transcribe_audio(file_path):
    print("Transcribing...")
    result = model.transcribe(file_path)
    print("Transcription:", result["text"])
    return result["text"]

def translate_text(text):
    print("Translating...")
    translated = translation.translate(text)
    print("Translation:", translated)
    return translated

def process_audio(file_path):
    original_text = transcribe_audio(file_path).lower().strip()
    translated_text = translate_text(original_text)

    print(f"\nRecognized Speech: {original_text}\nTranslated: {translated_text}")

    # Detect "yes" or "no" in speech
    if "yes" in original_text:
        print("Detected YES in speech.")
        on_button1()
    elif "no" in original_text:
        print("Detected NO in speech.")
        on_button2()

    time.sleep(0.5)

# =====================
# GUI Functions
# =====================
def start_recording(event=None):
    global is_recording
    if not is_recording:
        is_recording = True
        threading.Thread(target=start_recording_stream, daemon=True).start()
        animate_circle()

def stop_recording(event=None):
    global is_recording
    if is_recording:
        is_recording = False
        file_path = stop_recording_stream()
        threading.Thread(target=lambda: process_audio(file_path), daemon=True).start()

def animate_circle():
    if not is_recording:
        canvas.coords(
            circle,
            center_x - circle_radius,
            center_y - circle_radius,
            center_x + circle_radius,
            center_y + circle_radius
        )
        canvas.itemconfig(circle, fill="#00A0B0")
        return

    radius = circle_radius + min(current_volume * 60, 40)
    color_intensity = int(255 - min(current_volume * 400, 150))
    color = f"#00{color_intensity:02x}B0"

    canvas.coords(
        circle,
        center_x - radius,
        center_y - radius,
        center_x + radius,
        center_y + radius
    )
    canvas.itemconfig(circle, fill=color)
    canvas.after(50, animate_circle)

# =====================
# GUI Setup
# =====================
root = tk.Tk()
root.title("Prototype")
root.configure(bg="#F3F3F3")
root.geometry("250x455")
root.resizable(False, False)

# Function to draw rounded rectangle
def round_rect(canvas, x1, y1, x2, y2, radius=25, **kwargs):
    points = [
        x1 + radius, y1,
        x2 - radius, y1,
        x2, y1,
        x2, y1 + radius,
        x2, y2 - radius,
        x2, y2,
        x2 - radius, y2,
        x1 + radius, y2,
        x1, y2,
        x1, y2 - radius,
        x1, y1 + radius,
        x1, y1
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)

main_canvas = tk.Canvas(root, bg="#F3F3F3", highlightthickness=0)
main_canvas.pack(fill="both", expand=True)

# Button click animations
def animate_button(canvas, button, text_item, color):
    def darker(color_hex, factor=0.85):
        r = int(color_hex[1:3], 16)
        g = int(color_hex[3:5], 16)
        b = int(color_hex[5:7], 16)
        r, g, b = int(r * factor), int(g * factor), int(b * factor)
        return f"#{r:02x}{g:02x}{b:02x}"

    original_color = canvas.itemcget(button, "fill")
    canvas.itemconfig(button, fill=darker(original_color))
    canvas.scale(text_item, 0, 0, 0.97, 0.97)
    canvas.update()
    root.after(100, lambda: (canvas.itemconfig(button, fill=original_color), canvas.scale(text_item, 0, 0, 1.03, 1.03)))

# Button actions
def on_button1():
    print("Button 1 (YES) clicked")
    animate_button(main_canvas, btn1, btn1_text, "#FFB347")

def on_button2():
    print("Button 2 (NO) clicked")
    animate_button(main_canvas, btn2, btn2_text, "#77DD77")

# Layout values
window_width = 250
window_height = 455
button_area_height = int(window_height * 0.75)
record_area_height = window_height - button_area_height

button_width = (window_width - 60) / 2
button_height = button_area_height - 40
radius = 25

# Button 1 (orange, left)
btn1 = round_rect(
    main_canvas,
    20,
    20,
    20 + button_width,
    20 + button_height,
    radius=radius,
    fill="#F4320B",
    outline=""
)
btn1_text = main_canvas.create_text(
    20 + button_width / 2,
    20 + button_height / 2,
    text="Yes",
    font=("Horizon", 16, "bold"),
    fill="white"
)

# Button 2 (green, right)
btn2 = round_rect(
    main_canvas,
    40 + button_width,
    20,
    40 + 2 * button_width,
    20 + button_height,
    radius=radius,
    fill="#0EF007",
    outline=""
)
btn2_text = main_canvas.create_text(
    40 + button_width + button_width / 2,
    20 + button_height / 2,
    text="No",
    font=("Horizon", 16, "bold"),
    fill="white"
)

# Bind clicks
main_canvas.tag_bind(btn1, "<Button-1>", lambda e: on_button1())
main_canvas.tag_bind(btn1_text, "<Button-1>", lambda e: on_button1())
main_canvas.tag_bind(btn2, "<Button-1>", lambda e: on_button2())
main_canvas.tag_bind(btn2_text, "<Button-1>", lambda e: on_button2())

# Recording Circle
canvas = tk.Canvas(main_canvas, width=250, height=record_area_height, bg="#F3F3F3", highlightthickness=0)
canvas.place(x=0, y=button_area_height - 10)

circle_radius = 40
center_x = window_width / 2
center_y = record_area_height / 2

circle = canvas.create_oval(
    center_x - circle_radius,
    center_y - circle_radius,
    center_x + circle_radius,
    center_y + circle_radius,
    fill="#00A0B0",
    outline=""
)

canvas.tag_bind(circle, "<ButtonPress-1>", start_recording)
canvas.tag_bind(circle, "<ButtonRelease-1>", stop_recording)

# Instruction label
label = tk.Label(
    root,
    text="Hold the circle to record",
    fg="#333",
    bg="#F3F3F3",
    font=("Horizon", 10)
)
label.place(x=window_width / 2, y=window_height - 15, anchor="center")

root.mainloop()
