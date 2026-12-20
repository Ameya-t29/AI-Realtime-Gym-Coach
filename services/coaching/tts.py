from io import BytesIO
from gtts import gTTS

class TextToSpeech:
    def speak(self, text, lang="en"):  #takes the text and language as inputs
        cleaned = (text or "").strip()  # cleanes the text

        if not cleaned:
            return

        buffer = BytesIO()  # Creates temporary memory storage for the generated audio
        gTTS(text=cleaned, lang=lang).write_to_fp(buffer)  # Converts the cleaned text into speech and writes the audio into the buffer
        buffer.seek(0)  # returns the reading from start of audio data

        return buffer.read()