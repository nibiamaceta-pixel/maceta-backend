from flask import Flask, request, send_file
import google.generativeai as genai
import whisper
import os
from gtts import gTTS

app = Flask(__name__)

# CONFIGURACIÓN DE GEMINI
GEMINI_API_KEY = "TU_GEMINI_API_KEY_AQUÍ"
genai.configure(api_key=GEMINI_API_KEY)
gemini_model = genai.GenerativeModel('gemini-2.5-flash')

# Cargamos el modelo de Whisper para traducir voz a texto
print("Cargando modelo Whisper...")
whisper_model = whisper.load_model("base") 

@app.route('/process_audio', methods=['POST'])
def process_audio():
    if 'audio' not in request.files:
        return "No se recibió ningún archivo de audio", 400
    
    # 1. Guardar el audio que mandó el ESP32
    audio_file = request.files['audio']
    audio_path = "input.wav"
    audio_file.save(audio_path)
    
    print("Audio recibido. Transcribiendo...")
    
    # 2. Convertir Voz a Texto con Whisper
    result = whisper_model.transcribe(audio_path, language="es")
    pregunta_texto = result["text"]
    print(f"Pregunta del usuario: {pregunta_texto}")
    
    if not pregunta_texto.strip():
        pregunta_texto = "No entendí la pregunta."

    # 3. Enviar la pregunta a Gemini
    print("Consultando a Gemini...")
    prompt = f"Responde de forma muy breve y amigable (máximo 2 frases) a lo siguiente: {pregunta_texto}"
    response = gemini_model.generate_content(prompt)
    respuesta_texto = response.text
    print(f"Respuesta de Gemini: {respuesta_texto}")
    
    # 4. Convertir la respuesta de Texto a Voz (Audio MP3)
    print("Generando archivo de voz...")
    output_path = "output.mp3"
    tts = gTTS(text=respuesta_texto, lang='es', slow=False)
    tts.save(output_path)
    
    return "OK", 200

# Ruta especial para que el ESP32 pueda descargar el audio de respuesta
@app.route('/output.mp3', methods=['GET'])
def get_audio():
    if os.path.exists("output.mp3"):
        return send_file("output.mp3", mimetype="audio/mp3")
    return "No hay audio disponible", 404

# Configuración para que funcione en la nube (Render)
if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)