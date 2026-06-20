from flask import Flask, request, send_file
import google.generativeai as genai
import os
from gtts import gTTS
import time

app = Flask(__name__)

# CONFIGURACIÓN DE GEMINI (Se configura automáticamente desde Render)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "TU_GEMINI_KEY_AQUÍ")
genai.configure(api_key=GEMINI_API_KEY)

@app.route('/process_audio', methods=['POST'])
def process_audio():
    if 'audio' not in request.files:
        return "No se recibió ningún archivo de audio", 400
    
    # 1. Guardar el audio del ESP32 de forma local temporal
    audio_path = "input.wav"
    request.files['audio'].save(audio_path)
    
    print("Audio recibido. Subiendo audio directamente a Google Gemini...")
    
    try:
        # 2. Subir el archivo de audio a la API de Gemini
        audio_file = genai.upload_file(path=audio_path)
        
        # Esperar un momento breve a que Google procese el audio
        while audio_file.state.name == "PROCESSING":
            time.sleep(0.5)
            audio_file = genai.get_file(audio_file.name)

        # 3. Pedirle a Gemini que escuche el audio y responda
        print("Gemini está escuchando tu pregunta...")
        model = genai.GenerativeModel(model_name="gemini-2.5-flash")
        
        response = model.generate_content([
            audio_file,
            "Escucha el audio adjunto. Es una pregunta de un usuario hacia ti. Responde a lo que te pregunta de forma muy breve, amigable y concisa, en un máximo de dos frases."
        ])
        
        respuesta_texto = response.text
        print(f"Respuesta de Gemini: {respuesta_texto}")
        
        # Limpiar el archivo de los servidores de Google
        genai.delete_file(audio_file.name)

    except Exception as e:
        print(f"Error al procesar con Gemini: {e}")
        respuesta_texto = "Disculpa, tuve un problema al escuchar tu audio."

    # 4. Convertir Respuesta de Texto a Voz (Audio MP3)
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
