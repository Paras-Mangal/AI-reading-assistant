import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import pyttsx3
import speech_recognition as sr
from PyPDF2 import PdfReader
from transformers import BlipProcessor, BlipForConditionalGeneration, BertTokenizerFast, AutoTokenizer, pipeline
from PIL import Image, ImageOps
import fitz  # PyMuPDF for extracting images
import torch
from tkinter import scrolledtext                    
import inflect

torch_device = "cuda" if torch.cuda.is_available() else "cpu"

# Initialize text-to-speech
engine = pyttsx3.init()
default_rate = engine.getProperty('rate')

def set_speed(speed):
    rate = engine.getProperty('rate')
    if speed == "fast":
        engine.setProperty('rate', rate + 50)
    elif speed == "slow":
        engine.setProperty('rate', rate - 50)
    else:
        engine.setProperty('rate', rate)

def read_text(text):
    engine.say(text)
    engine.runAndWait()
    engine.setProperty('rate', default_rate)  # Reset to default rate


# Initialize summarization and image description models
try:
    summariser = pipeline("summarization", model="facebook/bart-large-cnn", device=0 if torch.cuda.is_available() else -1)
    print("Summarization model loaded successfully.")
except Exception as e:
    summariser = None
    print(f"Error initializing summariser: {e}")


# Load BLIP-1 Model
try:
    print("Loading tokenizer...")
    tokenizer = BertTokenizerFast.from_pretrained('bert-base-uncased')
    print("Tokenizer loaded successfully.")
    
    print("Loading processor...")
    processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
    print("Processor loaded successfully.")
    
    print("Loading model...")
    model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base")
    print(f"BLIP-1 model loaded on {torch_device}")

except Exception as e:
    print(f"Error initializing image describer: {e}")
    processor = None
    model = None

# Global variables
listening = False
# pdf_file = None
log_file = "session_log.txt"
image_folder = "extracted_images"
os.makedirs(image_folder, exist_ok=True)

p = inflect.engine()  # Initialising number-to-words converter

def words_to_numbers(text):
    words = text.split()
    for i, word in enumerate(words):
        try:
            num = p.singular_noun(word)  # Checking if word is a number
            if num is not False:
                words[i] = str(num)
        except Exception:
            pass
    return " ".join(words)

def process_command(command):
    """Processes the recognized command and performs the appropriate action."""
    if any(word in command.lower() for word in ["stop", "exit", "quit", "close"]):
        force_exit()  # Instantly stops everything

    elif any(word in command.lower() for word in ["read", "reading"]):
        handle_read(command)

    elif any(word in command.lower() for word in ["summarise", "summarize", "summary"]):
        handle_summarise(command)

    elif any(word in command.lower() for word in ["image", "picture", "photo"]):
        handle_image(command)

    else:
        read_text("I didn't understand. Please try again.")


# Function to handle speech recognition
def listen_and_process():
    global listening, pdf_file

    recognizer = sr.Recognizer()
    mic = sr.Microphone()

    # Changing button text to indicate calibration
    start_button.config(text="Calibrating...", bg="#FFD700")  # Yellow color for calibration
    app.update_idletasks()  # Force UI update

    with mic as source:
        print("Adjusting for background noise...")
        recognizer.adjust_for_ambient_noise(source, duration=1)  # 🔹 Background noise adjustment

    # Changing button text back to "Stop" after calibration
    start_button.config(text="Stop Listening", bg="#FFA500")  # Orange color for active listening
    app.update_idletasks()

    while listening:
        try:
            with mic as source:
                print("Listening...")
                audio = recognizer.listen(source)

                command = recognizer.recognize_google(audio)
                command = words_to_numbers(command)  # Convert words to numbers

                print(f"Command: {command}")
                heard_text.delete("1.0", tk.END)
                heard_text.insert(tk.END, command)

                process_command(command)

        except Exception as e:
            print(f"Error: {e}")
            read_text("I didn't catch that. Please say again.")


# Helper functions for handling commands
def handle_read(command):
    page_number = extract_page_number(command)
    speed = extract_speed(command)
    set_speed(speed)

    if page_number is not None:
        text = extract_page_text(page_number)
        if text:
            display_text(text)
            read_text(text)
            log_action("Read", page_number, text)

def handle_summarise(command):
    page_number = extract_page_number(command)
    speed = extract_speed(command)
    set_speed(speed)

    if page_number is not None:
        text = extract_page_text(page_number)
        if text:
            if summariser:
                try:
                    summary = summariser(text, max_length=100, min_length=30, do_sample=False)[0]["summary_text"]
                    display_text(summary)
                    read_text(summary)
                    log_action("summarise", page_number, summary)
                except Exception as e:
                    print(f"Error summarizing text: {e}")
                    read_text("Could not summarise text due to an error.")
            else:
                read_text("summariser not available.")

def handle_image(command):
    page_number = extract_page_number(command)
    speed = extract_speed(command)
    set_speed(speed)

    if page_number is not None:
        images = extract_images_from_page(page_number)
        if images:
            for img_path in images:
                description = describe_image(img_path)
                display_text(description)
                read_text(description)
                log_action("Image", page_number, description, img_path)
        else:
            read_text("No images found on the page.")

# Utility functions
def extract_page_number(command):
    for word in command.split():
        if word.isdigit():
            return int(word)
    return None

def extract_speed(command):
    if "fast" in command or "faster" in command:
        return "fast"
    elif "slow" in command or "slower" in command:
        return "slow"
    return "normal"

def extract_page_text(page_number):
    try:
        if pdf_file:
            reader = PdfReader(pdf_file)
            if 0 <= page_number - 1 < len(reader.pages):
                return reader.pages[page_number - 1].extract_text()
        else:
            read_text("No PDF file selected.")
    except Exception as e:
        print(f"Error extracting page text: {e}")
        read_text("Could not extract text from the page.")
    return None

def extract_images_from_page(page_number):
    images = []
    try:
        if pdf_file:
            doc = fitz.open(pdf_file)
            page = doc[page_number - 1]
            for img_index, img in enumerate(page.get_images(full=True)):
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]
                img_path = os.path.join(image_folder, f"page_{page_number}_image_{img_index}.{image_ext}")
                with open(img_path, "wb") as img_file:
                    img_file.write(image_bytes)

                # Ensuring images have a white background if transparent
                with Image.open(img_path) as img:
                    img = ImageOps.expand(img.convert("RGBA"), border=0, fill=(255, 255, 255))
                    img.convert("RGB").save(img_path)

                images.append(img_path)
        else:
            read_text("No PDF file selected.")
    except Exception as e:
        print(f"Error extracting images: {e}")
        read_text("Could not extract images from the page.")
    return images

def describe_image(img_path):
    try:
        if processor is None or model is None:
            return "Image description model not available."

        image = Image.open(img_path).convert("RGB")  # Ensuring RGB format
        inputs = processor(images=image, return_tensors="pt").to(torch_device)
        
        # Ensuring the model is on the same device as the inputs
        model.to(torch_device)
        output = model.generate(**inputs)

        caption = processor.decode(output[0], skip_special_tokens=True)
        return caption

    except Exception as e:
        print(f"Error describing image: {e}")
        return "Could not describe image due to an error."


def log_action(action, page_number, content, image_path=None):
    with open(log_file, "a") as log:
        log.write(f"{action} | Page: {page_number} | Content: {content}\n")
        if image_path:
            log.write(f"Image Path: {image_path}\n")

def display_text(text):
    output_textbox.delete("1.0", tk.END)
    output_textbox.insert(tk.END, text)

pdf_file = None  # Ensuring pdf_file is defined globally

def save_last_pdf(pdf_path):
    log_file = "last_pdf.txt"
    max_entries = 5
    
    pdf_list = []
    if os.path.exists(log_file):
        with open(log_file, "r") as f:
            pdf_list = f.read().splitlines()
    
    if pdf_path in pdf_list:
        pdf_list.remove(pdf_path)  # Removing if already exists to update position
    
    pdf_list.insert(0, pdf_path)  # Adding new file at the start
    pdf_list = pdf_list[:max_entries]  # Keeping only the last 5 entries
    
    with open(log_file, "w") as f:
        f.write("\n".join(pdf_list))

def load_last_pdf():
    log_file = "last_pdf.txt"
    if os.path.exists(log_file):
        with open(log_file, "r") as f:
            pdf_list = f.read().splitlines()
            return pdf_list if pdf_list else []
    return []

def on_startup():
    global pdf_file
    last_pdfs = load_last_pdf()
    print(f"Debug: Loaded last PDFs: {last_pdfs}")  # Debugging log
    if last_pdfs:
        last_pdf = last_pdfs[0]  # Get the most recent PDF
        if os.path.exists(last_pdf):
            pdf_file = last_pdf  # Ensure pdf_file is globally assigned
            pdf_name = os.path.basename(pdf_file)
            print(f"Debug: Setting last PDF to {pdf_name}")  # Debugging log
            app.after(1000, lambda: pdf_label.config(text=f"Current PDF: {pdf_name}"))
            app.after(1500, lambda: read_text(f"Last PDF selected was {pdf_name}"))
        else:
            print("Debug: Last PDF not found.")  # Debugging log
            app.after(1000, lambda: pdf_label.config(text="No PDF selected"))
            app.after(1500, lambda: read_text("Last opened file not found, please select a new file."))
    else:
        print("Debug: No previous PDFs found.")  # Debugging log
        app.after(1000, lambda: pdf_label.config(text="No PDF selected"))
        app.after(1500, lambda: read_text("No previous files found, please select a PDF."))

def toggle_listening():
    global listening, pdf_file
    if pdf_file is None:  # Ensure it checks for a proper assignment
        read_text("No file selected. Please select a PDF before starting.")
        return
    
    if listening:
        listening = False
        start_button.config(text="Start")
        read_text("Listening stopped.")
    else:
        listening = True
        start_button.config(text="Stop")
        threading.Thread(target=listen_and_process).start()

# Ensuring on_startup runs automatically after UI initialization

def select_pdf():
    global pdf_file
    new_pdf = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
    
    if new_pdf:  
        # User selecteing a new file
        pdf_file = new_pdf
        save_last_pdf(pdf_file)  # Saving to history
        pdf_name = os.path.basename(pdf_file).replace(".pdf", "")
        pdf_label.config(text=f"Current PDF: {pdf_name}")
        read_text(f"PDF selected {pdf_name}")
    else:
        # No file selected, go back to last PDF
        last_pdfs = load_last_pdf()
        if last_pdfs:
            pdf_file = last_pdfs[0]  # Using most recent PDF
            pdf_name = os.path.basename(pdf_file)
            pdf_label.config(text=f"Current PDF: {pdf_name}")
            read_text(f"Last PDF selected was {pdf_name}")
        else:
            read_text("No previous files found, please select a PDF.")



def force_exit():
    app.destroy # Waiting for 2 seconds before quitting
    os._exit(0)  # Forcefully stoping the Python script 


# UI Setup
app = tk.Tk()
app.title("AI PDF Assistant")
app.attributes("-fullscreen", True)
app.configure(bg="#2E2E2E")

frame = tk.Frame(app, bg="#2E2E2E")
frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

pdf_label = tk.Label(frame, text="No PDF selected", font=("Helvetica", 18), fg="white", bg="#2E2E2E")
pdf_label.pack(pady=10)

output_textbox = scrolledtext.ScrolledText(frame, font=("Helvetica", 14), wrap=tk.WORD, height=18, width=100, bg="#3E3E3E", fg="white")
output_textbox.pack(pady=10, fill=tk.BOTH, expand=True)

heard_label = tk.Label(frame, text="Heard Commands", font=("Helvetica", 14), fg="white", bg="#2E2E2E")
heard_label.pack()
heard_text = scrolledtext.ScrolledText(frame, font=("Helvetica", 12), wrap=tk.WORD, height=3, width=100, bg="#3E3E3E", fg="white")
heard_text.pack(pady=5, fill=tk.X)

file_button = tk.Button(frame, text="Select File", command=select_pdf, font=("Helvetica", 16), bg="#4CAF50", fg="white", width=20, height=2)
file_button.pack(pady=10)

start_button = tk.Button(frame, text="Start Listening", command=toggle_listening, font=("Helvetica", 16), bg="#FFA500", fg="white", width=20, height=2)
start_button.pack(pady=10)

exit_button = tk.Button(frame, text="Exit", command=force_exit , font=("Helvetica", 16), bg="#D32F2F", fg="white", width=20, height=2)
exit_button.pack(pady=10)

# Ensure on_startup runs automatically after UI initialization
app.after(500, on_startup)  # Run 500ms after UI starts

app.mainloop()


