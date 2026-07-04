import threading
import time
import serial
import cv2
import config
import vision_module
import voice_module
import ai_module

# Configuración segura
serial_lock = threading.Lock()
arduino_serial = None
ejecutando = True
tiempo_bloqueo_vision = 0.0

def enviar_comando_serial(comando, origen="Sistema"):
    global arduino_serial
    if not comando or comando == 'ERROR': return
    with serial_lock:
        try:
            if arduino_serial and arduino_serial.is_open:
                arduino_serial.write(comando.encode('utf-8'))
                print(f"[{origen}] Comando '{comando}' enviado.")
        except Exception as e:
            print(f"Error Serial: {e}")

def hilo_reconocimiento_voz():
    global ejecutando, tiempo_bloqueo_vision
    import speech_recognition as sr
    reconocedor = sr.Recognizer()
    mic = voice_module.inicializar_microfono()
    
    print("Voz: Hilo de reconocimiento iniciado correctamente.")
    
    while ejecutando:
        try:
            texto = voice_module.escuchar_y_transcribir(reconocedor, mic)
            
            if texto:
                print(f"IA procesando: {texto}")
                comando = ai_module.interpretar_orden(texto)
                
                # 1. Comprobar si es orden de cierre
                if comando == "QUIT":
                    print("Voz: Recibida orden de cierre. Apagando sistema...")
                    ejecutando = False
                    break
                
                # 2. Comprobar comando válido y enviar
                elif comando and comando != 'ERROR':
                    tiempo_bloqueo_vision = time.time() + 3.0
                    enviar_comando_serial(comando, "Voz-IA")
                else:
                    print("Voz: Instrucción no reconocida o comando inválido.")
                    
        except Exception as e:
            print(f"Error en el hilo de voz (continuando): {e}")
            time.sleep(1) # Pausa de seguridad para evitar saturar el procesador
def main():
    global arduino_serial, ejecutando
    try:
        arduino_serial = serial.Serial(config.SERIAL_PORT, config.BAUDRATE, timeout=1)
    except:
        print("Modo simulación activado.")

    cap = vision_module.inicializar_camara(config.IRIUN_CAMERA_INDEX)
    threading.Thread(target=hilo_reconocimiento_voz, daemon=True).start()

    try:
        while ejecutando:
            ret, frame = cap.read()
            if not ret: continue
            
            # Solo visión si no hay orden de voz reciente
            if time.time() > tiempo_bloqueo_vision:
                frame_proc, cmd = vision_module.procesar_frame_para_control(frame)
                enviar_comando_serial(cmd, "Visión")
            else:
                frame_proc = frame # Mostrar video sin procesar durante bloqueo
            
            cv2.imshow("Brazo Robótico", frame_proc)
            if cv2.waitKey(1) & 0xFF == ord('q'): break
    finally:
        print("\nSistema: Cerrando recursos...")
        ejecutando = False
        cap.release()
        cv2.destroyAllWindows()
        if arduino_serial and arduino_serial.is_open:
            arduino_serial.close()
            
        print("Sistema: Apagado completado.")
        import os
        os._exit(0)
if __name__ == "__main__":
    main()