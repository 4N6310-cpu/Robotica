# voice_module.py
import speech_recognition as sr

import speech_recognition as sr

def inicializar_microfono():
    mic_name = "Iriun Webcam" # Asegúrate de que este nombre coincida con tu panel de control de sonido
    for index, name in enumerate(sr.Microphone.list_microphone_names()):
        if mic_name in name:
            print(f"Voz: Micrófono Iriun encontrado: {name}")
            return sr.Microphone(device_index=index)
    
    print("Voz: No se encontró Iriun, usando micrófono predeterminado.")
    return sr.Microphone() 
def escuchar_y_transcribir(recognizer, mic):
    """
    Escucha una frase desde el micrófono y realiza la transcripción a texto.
    """
    if mic is None:
        return None

    try:
        with mic as source:
            print("\nVoz: Ajustando ruido ambiental... (Por favor, guarda silencio 1 seg)")
            recognizer.adjust_for_ambient_noise(source, duration=1.0)
            
            print("Voz: Escuchando orden... (Habla ahora)")
            # timeout=5 espera a que empieces a hablar, phrase_time_limit limita la frase
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
            
            print("Voz: Audio capturado, procesando...")
            texto = recognizer.recognize_google(audio, language="es-ES")
            print(f"Voz: Transcripción exitosa: \"{texto}\"")
            return texto
            
    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        print("Voz: No se pudo entender el audio.")
        return None
    except sr.RequestError as e:
        print(f"Error [Voz]: Servicio de transcripción inaccesible: {e}")
        return None
    except Exception as e:
        print(f"Error [Voz] inesperado: {e}")
        return None