from flask import Flask, request, send_file
import google.generativeai as genai
from openai import OpenAI
import os
from gtts import gTTS

app = Flask(__name__)

# CONFIGURACIÓN DE APIS (Se configuran automáticamente desde Render)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "TU_GEMINI_KEY_AQUÍ")
genai.configure(api_key=GEMINI_API_KEY)
gemini_model = genai.GenerativeModel('gemini-2.5-flash')

# Si tienes API key de OpenAI ponla aquí, si no, usamos el motor por defecto
openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", "TU_OPENAI_KEY_AQUÍ"))

@app.route('/process_audio', methods=['POST'])
def process_audio():
    if 'audio' not in request.files:
        return "No se recibió ningún archivo de audio", 400
    
    # 1. Guardar el audio que mandó el ESP32
    audio_file = request.files['audio']
    audio_path = "input.wav"
    audio_file.save(audio_path)
    
    print("Audio recibido. Transcribiendo con Whisper API...")
    
    # 2. Convertir Voz a Texto de forma ultra ligera
    try:
        with open(audio_path, "rb") as f:
            transcription = openai_client.audio.transcriptions.create(
                model="whisper-1", 
                file=f,
                language="es"
            )
        pregunta_texto = transcription.text
    except Exception as e:
        print(f"Error en Whisper: {e}")
        pregunta_texto = "No pude procesar el audio local."

    print(f"Pregunta del usuario: {pregunta_texto}")
    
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

@app.route('/output.mp3', methods=['GET'])
def get_audio():
    if os.path.exists("output.mp3"):
        return send_file("output.mp3", mimetype="audio/mp3")
    return "No hay audio disponible", 404

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
