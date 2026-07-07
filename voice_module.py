# voice_module.py
# Módulo que utiliza la librería SpeechRecognition para capturar audio desde
# Iriun Webcam o el micrófono por defecto y realizar la transcripción a texto.

import speech_recognition as sr
import config

def inicializar_microfono():
    """
    Inicializa y retorna el micrófono. Busca Iriun Webcam Audio en el sistema de manera robusta.
    """
    # 1. Buscar coincidencia exacta del nombre configurado en config.py (caso insensitivo y seguro contra None, excluyendo MIDI)
    mic_name_conf = config.IRIUN_AUDIO_NAME.lower()
    for index, name in enumerate(sr.Microphone.list_microphone_names()):
        if name and mic_name_conf in name.lower() and "midi" not in name.lower():
            print(f"Voz: Micrófono configurado encontrado: {name}")
            return sr.Microphone(device_index=index)
            
    # 2. Respaldo: Buscar cualquier micrófono con la palabra clave "iriun" (caso insensitivo, excluyendo MIDI)
    for index, name in enumerate(sr.Microphone.list_microphone_names()):
        if name and "iriun" in name.lower() and "midi" not in name.lower():
            print(f"Voz: Micrófono Iriun de respaldo encontrado: {name}")
            return sr.Microphone(device_index=index)
    
    print("Voz: No se encontró Iriun Webcam, usando micrófono predeterminado.")
    return sr.Microphone() 

def calibrar_ruido(recognizer, source):
    """
    Calibra el ruido ambiental de manera eficiente.
    Si el stream del micrófono ya está abierto, lo calibra directamente sin volver a abrirlo.
    """
    if source is None:
        return
    
    # Comprobar de forma robusta si el objeto source ya tiene un stream abierto/activo
    stream_ya_abierto = hasattr(source, 'stream') and source.stream is not None
    
    try:
        if stream_ya_abierto:
            print("\nVoz: Ajustando ruido ambiental... (Por favor, guarda silencio 1 seg)")
            recognizer.adjust_for_ambient_noise(source, duration=1.0)
            print("Voz: Calibración de ruido completada.")
        else:
            with source as opened_source:
                print("\nVoz: Ajustando ruido ambiental... (Por favor, guarda silencio 1 seg)")
                recognizer.adjust_for_ambient_noise(opened_source, duration=1.0)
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
        # Se elimina "detener" de comandos_cierre, ya que es un comando de movimiento del brazo ('S')
        comandos_cierre = ["finalizar proceso", "apagar sistema", "finalizar", "cerrar programa"]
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