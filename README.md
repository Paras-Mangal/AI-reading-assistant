# AI Reading Assistant

A voice-controlled PDF reader made as our Class 12 Artificial Intelligence final project (CBSE, 2024-25).

You speak a command, and the app reads a PDF page aloud, gives a short summary of it, or describes the pictures on it.

This project was made as a social service project. Its main aim is to help people who cannot easily read on their own, such as people with low vision, or people with a mental or physical disability who usually need someone else to read books to them. With this app, they can listen to any PDF, get a short summary of it, and know what the pictures show, just by using their voice. This way they do not have to depend on another person and can read by themselves. Even though it was not made for them, it can also be useful for young children who cannot read well yet.

## Features

- **Read a page aloud** - say "read page 3"
- **Summarise a page** - say "summarise page 3" (uses the `facebook/bart-large-cnn` model)
- **Describe images on a page** - say "image page 3" (uses the `Salesforce/blip-image-captioning-base` model)
- **Change reading speed** - add "fast" or "slow", for example "read page 2 fast"
- **Stop the app** - say "stop" or "exit"
- Remembers the last 5 PDFs that were opened and reopens the most recent one at startup
- Shows the text and the command it heard on screen, and saves a log in `session_log.txt`

## Requirements

- Python 3.9 or newer
- A working microphone and speakers
- An internet connection (Google speech recognition is used, and the AI models are downloaded on first run)
- About 3 GB of free space for the AI models

## Installation

1. Clone this repository:

   ```bash
   git clone https://github.com/Paras-Mangal/ai-reading-assistant.git
   cd ai-reading-assistant
   ```

2. (Optional) Create a virtual environment:

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. Install the libraries:

   ```bash
   pip install -r requirements.txt
   ```

   **Note on PyAudio** (needed for the microphone):
   - Windows: the command above usually works.
   - macOS: run `brew install portaudio` first.
   - Linux (Debian/Ubuntu): run `sudo apt install portaudio19-dev python3-tk espeak` first.

## How to run

```bash
python "AI Reading Assister.py"
```

The first run takes some time because the summary and image models are downloaded. After that they load from your computer.

1. Click **Select File** and choose a PDF.
2. Click **Start Listening**.
3. Speak a command, for example "read page 1" or "summarise page 4".
4. Click **Exit** or say "stop" to close the app.

The app opens in full screen. Use the **Exit** button to close it.

## How it works

| Part | Library / Model |
|---|---|
| Voice commands | SpeechRecognition (Google Speech API) |
| Reading aloud | pyttsx3 (offline text to speech) |
| Getting text from PDF | PyPDF2 |
| Getting images from PDF | PyMuPDF |
| Summary | `facebook/bart-large-cnn` via Hugging Face Transformers |
| Image description | `Salesforce/blip-image-captioning-base` via Hugging Face Transformers |
| Interface | Tkinter |

## Team

- Paras Mangal
- Irtiqua Asif
- Dev Siddarth Makin

## Contact

- LinkedIn: https://www.linkedin.com/in/paras-mangal/
- GitHub: https://github.com/Paras-Mangal
