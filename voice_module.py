# voice_module.py
# Módulo que utiliza la librería SpeechRecognition para capturar audio desde
# Iriun Webcam o el micrófono por defecto y realizar la transcripción a texto.

import speech_recognition as sr

def inicializar_microfono():
    """
    Inicializa y retorna el micrófono. Busca Iriun Webcam Audio en el sistema.
    """
    mic_name = "Iriun Webcam"
    for index, name in enumerate(sr.Microphone.list_microphone_names()):
        if mic_name in name:
            print(f"Voz: Micrófono Iriun encontrado: {name}")
            return sr.Microphone(device_index=index)
    
    print("Voz: No se encontró Iriun, usando micrófono predeterminado.")
    return sr.Microphone() 

def calibrar_ruido(recognizer, mic):
    """
    Calibra el ruido ambiental una sola vez para mejorar la precisión y evitar cuelgues.
    """
    if mic is None:
        return
    try:
        with mic as source:
            print("\nVoz: Ajustando ruido ambiental... (Por favor, guarda silencio 1 seg)")
            recognizer.adjust_for_ambient_noise(source, duration=1.0)
            print("Voz: Calibración de ruido completada.")
    except Exception as e:
        print(f"Advertencia [Voz] al calibrar ruido: {e}")

def escuchar_y_transcribir_con_source(recognizer, source):
    """
    Escucha una frase utilizando un stream de audio (source) ya abierto.
    Si detecta comandos de cierre, retorna el string 'FINALIZAR_PROCESO'.
    """
    try:
        print("Voz: Escuchando orden... (Habla ahora)")
        audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
        
        print("Voz: Audio capturado, procesando...")
        texto = recognizer.recognize_google(audio, language="es-ES").lower()
        print(f"Voz: Transcripción: \"{texto}\"")
        
        # --- NUEVA LÓGICA DE CIERRE ---
        comandos_cierre = ["finalizar", "apagar", "detener", "cerrar programa"]
        if any(comando in texto for comando in comandos_cierre):
            print("Voz: Comando de cierre detectado.")
            return "FINALIZAR_PROCESO"
            
        return texto
        
    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except sr.RequestError as e:
        print(f"Error [Voz]: Servicio de transcripción inaccesible: {e}")
        return None
    except Exception as e:
        print(f"Error [Voz] inesperado: {e}")
        return None

def escuchar_y_transcribir(recognizer, mic):
    """
    Función de compatibilidad que abre y cierra el micrófono en cada llamada.
    """
    if mic is None:
        return None
    try:
        with mic as source:
            return escuchar_y_transcribir_con_source(recognizer, source)
    except Exception as e:
        print(f"Error [Voz] en escuchar_y_transcribir: {e}")
        return None