# main.py
# Script principal que orquesta el sistema de control del brazo robótico.
# Utiliza subprocesamiento (threading) para ejecutar en paralelo la captura de visión
# y la escucha de voz, comunicándose con Arduino a través del puerto serial.

import threading
import time
import serial
import cv2
import os
import queue
import numpy as np

# Importamos nuestros módulos locales
import config
import vision_module
import voice_module
import ai_module

# Configuración segura y recursos globales
serial_lock = threading.Lock()
arduino_serial = None
cap = None
tiempo_bloqueo_vision = 0.0

# Eventos de sincronización y cola de tareas
shutdown_event = threading.Event()
task_queue = queue.Queue()

# Lista de comandos seriales válidos que entiende el Arduino
COMANDOS_VALIDOS_ARDUINO = {'C', 'S', 'F', 'B', 'L', 'R', 'X', 'T'}

# Control de reintentos
ultimo_intento_conexion_serial = 0.0

def conectar_serial():
    """
    Intenta abrir el puerto serial configurado con Arduino, controlando reintentos
    cada 5 segundos para evitar bloquear el hilo de ejecución.
    """
    global arduino_serial, ultimo_intento_conexion_serial
    ahora = time.time()
    if ahora - ultimo_intento_conexion_serial < 5.0:
        return False
        
    ultimo_intento_conexion_serial = ahora
    with serial_lock:
        try:
            if arduino_serial and arduino_serial.is_open:
                return True
            print(f"Serial: Intentando conectar a Arduino en {config.SERIAL_PORT}...")
            arduino_serial = serial.Serial(config.SERIAL_PORT, config.BAUDRATE, timeout=1)
            time.sleep(2)  # Tiempo para inicialización DTR
            print("Serial: Conectado a Arduino con éxito.")
            return True
        except Exception as e:
            print(f"Serial: No se pudo conectar a Arduino en {config.SERIAL_PORT} ({e}). Modo Simulación activo.")
            arduino_serial = None
            return False

def enviar_comando_serial_directo(comando, origen="Sistema"):
    """
    Envía físicamente un comando al puerto serial. 
    Si la conexión se ha perdido o falla, cierra el descriptor y pasa a Simulación.
    """
    global arduino_serial
    if not comando or comando not in COMANDOS_VALIDOS_ARDUINO:
        return
        
    if arduino_serial is None or not arduino_serial.is_open:
        conectar_serial()
        
    with serial_lock:
        if arduino_serial and arduino_serial.is_open:
            try:
                if arduino_serial.is_open:
                    arduino_serial.write(comando.encode('utf-8'))
                    print(f"[{origen}] Comando '{comando}' enviado a Arduino.")
                else:
                    print(f"[{origen}] Error [Serial]: El puerto se cerró antes del envío.")
            except Exception as e:
                print(f"Error [Serial] al enviar comando (desconectando puerto): {e}")
                try:
                    arduino_serial.close()
                except:
                    pass
                arduino_serial = None
        else:
            print(f"[{origen}] Modo Simulación: Comando '{comando}' simulado (Arduino no conectado).")

def enviar_comando_serial(comando, origen="Sistema"):
    """
    Coloca un comando de movimiento serial en la cola de tareas.
    Cumple con el requerimiento de no bloquear el hilo que lo llama.
    """
    if not comando or comando not in COMANDOS_VALIDOS_ARDUINO: 
        return
    task_queue.put({"type": "serial", "command": comando, "origin": origen})

def apagar_sistema_seguro():
    """
    Establece el evento de apagado global. La limpieza de recursos
    se ejecuta de forma segura e independiente en el hilo principal.
    """
    print("Sistema: Apagado solicitado.")
    shutdown_event.set()

def worker_thread_func(shutdown_event, task_queue):
    """
    Hilo worker que procesa tareas en la cola secuencialmente.
    Ejecuta llamadas de red (Gemini API) e I/O serial de forma aislada de la GUI y la escucha.
    """
    global tiempo_bloqueo_vision
    print("Worker: Hilo worker iniciado correctamente.")
    
    while not shutdown_event.is_set():
        try:
            try:
                task = task_queue.get(timeout=0.5)
            except queue.Empty:
                continue
                
            task_type = task.get("type")
            
            if task_type == "voice":
                texto = task.get("text")
                if not texto:
                    task_queue.task_done()
                    continue
                    
                texto_lower = texto.lower()
                print(f"Worker: Procesando orden de voz: \"{texto}\"")
                
                # 1. Comprobación local directa de frase para finalizar
                if "finalizar proceso" in texto_lower or "apagar sistema" in texto_lower or "finalizar" in texto_lower or "cerrar programa" in texto_lower:
                    print("Worker: Comando local de apagado reconocido.")
                    shutdown_event.set()
                    task_queue.task_done()
                    continue
                    
                # 2. Clasificación mediante IA o reglas locales
                try:
                    comando = ai_module.interpretar_orden(texto)
                except Exception as e:
                    print(f"Worker: Error llamando a interpretar_orden: {e}")
                    comando = None
                
                # 3. Comprobar si el modelo de IA ordenó apagar
                if comando == "QUIT":
                    print("Worker: La IA interpretó orden de finalización del sistema.")
                    shutdown_event.set()
                # 4. Validar comando antes de enviar
                elif comando in COMANDOS_VALIDOS_ARDUINO:
                    # Activar bloqueo de prioridad de voz por 3 segundos
                    tiempo_bloqueo_vision = time.time() + 3.0
                    enviar_comando_serial_directo(comando, "Voz-IA")
                else:
                    print(f"Worker: Comando interpretado no válido o desconocido ('{comando}'). Ignorando.")
                    
            elif task_type == "serial":
                comando = task.get("command")
                origen = task.get("origin", "Sistema")
                enviar_comando_serial_directo(comando, origen)
                
            task_queue.task_done()
            
        except Exception as e:
            print(f"Error en bucle del hilo worker: {e}")
            time.sleep(0.5)

def hilo_reconocimiento_voz(shutdown_event, task_queue):
    """
    Hilo daemon que captura audio de forma persistente.
    Coloca transcripciones en la cola de tareas y gestiona el cierre del sistema.
    """
    import speech_recognition as sr
    import time
    import voice_module

    print("Voz: Hilo de reconocimiento de voz iniciado.")
    
    while not shutdown_event.is_set():
        try:
            reconocedor = sr.Recognizer()
            mic = voice_module.inicializar_microfono()
            
            if mic is None:
                print("Error [Voz]: Micrófono no disponible. Reintentando en 5 segundos...")
                for _ in range(50):
                    if shutdown_event.is_set():
                        return
                    time.sleep(0.1)
                continue
                
            with mic as source:
                # Calibrar ruido de forma eficiente con el stream ya abierto
                voice_module.calibrar_ruido(reconocedor, source)
                
                while not shutdown_event.is_set():
                    try:
                        # Escuchar y transcribir
                        texto = voice_module.escuchar_y_transcribir_con_source(reconocedor, source)
                        
                        if texto:
                            # --- LÓGICA DE CIERRE ---
                            if texto == "FINALIZAR_PROCESO":
                                print("Voz: ¡Orden de apagado recibida! Notificando al sistema...")
                                shutdown_event.set() # Activa el apagado global
                                break # Sale del while interno
                            
                            # Poner en la cola de tareas para que el worker la procese
                            task_queue.put({"type": "voice", "text": texto})
                            
                    except Exception as e:
                        print(f"Error en el ciclo de escucha de voz (reiniciando micrófono): {e}")
                        time.sleep(1.0)
                        break # Rompe el ciclo interno para volver a inicializar y calibrar el micrófono
                        
        except Exception as e:
            print(f"Error crítico en el dispositivo de micrófono: {e}. Reintentando en 2 segundos...")
            for _ in range(20):
                if shutdown_event.is_set():
                    return
                time.sleep(0.1)

def main():
    global arduino_serial, cap, tiempo_bloqueo_vision, shutdown_event, task_queue
    
    print("==================================================")
    print("   SISTEMA DE CONTROL OPTIMIZADO - BRAZO ROBÓTICO ")
    print("==================================================")

    # Selección de modo por teclado al iniciar el programa
    print("\nSeleccione el modo de operación:")
    print("1) Visión")
    print("2) Voz")
    
    modo = ""
    while modo not in ["1", "2"]:
        try:
            modo = input("Ingrese opción (1 o 2): ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nApagando antes de iniciar...")
            return

    # 1. Configuración Serial Inicial (Modo Simulación/Real)
    conectar_serial()

    # 2. Inicialización de la cámara
    cap = vision_module.inicializar_camara(config.IRIUN_CAMERA_INDEX)
    if cap is None:
        if modo == "1":
            print("Visión: Cámara no disponible inicialmente. Se intentará conectar en el bucle principal.")
        else:
            print("Voz: Cámara no disponible (opcional en modo voz).")

    # 3. Inicialización de hilos
    hilo_voz = None
    hilo_worker = None

    ultimo_chequeo_hilos = 0.0
    ultimo_intento_camara = 0.0

    print(f"\nSistema listo en Modo {'Visión' if modo == '1' else 'Voz'}. Presiona 'q' en la ventana para salir.")

    try:
        while not shutdown_event.is_set():
            ahora = time.time()
            
            # --- HEARTBEAT MONITORING (Cada 5 segundos) ---
            if ahora - ultimo_chequeo_hilos > 5.0:
                ultimo_chequeo_hilos = ahora
                
                if hilo_worker is None or not hilo_worker.is_alive():
                    if hilo_worker is not None:
                        print("Heartbeat: ¡Worker thread detectado muerto! Reiniciando...")
                    else:
                        print("Heartbeat: Iniciando worker thread...")
                    hilo_worker = threading.Thread(
                        target=worker_thread_func, 
                        args=(shutdown_event, task_queue), 
                        daemon=True
                    )
                    hilo_worker.start()
                    
                # Solo iniciamos e identificamos el hilo de voz en modo 2 (Voz)
                if modo == "2":
                    if hilo_voz is None or not hilo_voz.is_alive():
                        if hilo_voz is not None:
                            print("Heartbeat: ¡Hilo de voz detectado muerto! Reiniciando...")
                        else:
                            print("Heartbeat: Iniciando hilo de voz...")
                        hilo_voz = threading.Thread(
                            target=hilo_reconocimiento_voz, 
                            args=(shutdown_event, task_queue), 
                            daemon=True
                        )
                        hilo_voz.start()

            # --- CAPTURA DE CÁMARA & RECONEXIÓN ---
            frame_proc = None
            if cap is None or not cap.isOpened():
                # Intentar reconectar la cámara cada 5 segundos
                if ahora - ultimo_intento_camara > 5.0:
                    ultimo_intento_camara = ahora
                    print("Visión: Intentando reconectar cámara...")
                    cap = vision_module.inicializar_camara(config.IRIUN_CAMERA_INDEX)
                
                # Imagen de reemplazo si no hay cámara
                frame_proc = np.zeros((480, 640, 3), dtype=np.uint8)
                msg_pantalla = "CAMARA DESCONECTADA - REINTENTANDO..." if modo == "1" else "MODO VOZ ACTIVO (Sin camara)"
                color_msg = (0, 0, 255) if modo == "1" else (0, 255, 0)
                cv2.putText(frame_proc, msg_pantalla, (50, 240),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_msg, 2)
            else:
                try:
                    ret, frame = cap.read()
                    if not ret:
                        print("Visión: Error al leer frame de la cámara. Liberando para reconexión...")
                        cap.release()
                        cap = None
                        continue
                    
                    # Lógica de Prioridad y Visión según el modo seleccionado
                    if modo == "1":
                        if ahora > tiempo_bloqueo_vision:
                            frame_proc, cmd = vision_module.procesar_frame_para_control(frame)
                            if cmd and cmd in COMANDOS_VALIDOS_ARDUINO:
                                enviar_comando_serial(cmd, "Visión")
                        else:
                            frame_proc = frame.copy()
                            cv2.putText(frame_proc, "CONTROL DE VOZ ACTIVO", (20, 50),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                    else:
                        # En modo voz, no procesamos la visión para control
                        frame_proc = frame.copy()
                        cv2.putText(frame_proc, "CONTROL DE VOZ ACTIVO", (20, 50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                except Exception as e:
                    print(f"Error en procesamiento de frame: {e}")
                    if cap is not None:
                        try:
                            cap.release()
                        except:
                            pass
                    cap = None
                    continue

            # --- RESPONSIVENESS DE GUI ---
            if frame_proc is not None:
                try:
                    cv2.imshow("Control de Brazo Robotico", frame_proc)
                except Exception as e:
                    print(f"Error al mostrar ventana OpenCV: {e}")
            
            # cv2.waitKey(1) DEBE llamarse siempre sin excepciones
            try:
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    print("Sistema: Cierre solicitado por tecla 'q'.")
                    shutdown_event.set()
            except Exception as e:
                print(f"Error en cv2.waitKey: {e}")
                
            # Pequeña pausa para no saturar la CPU si la cámara no está activa
            if cap is None:
                time.sleep(0.03)

    except Exception as e:
        print(f"Error crítico en el bucle principal: {e}")
        
    finally:
        print("\nApagando sistema de manera segura...")
        shutdown_event.set()
        
        # Esperar que terminen los hilos con un timeout razonable
        if hilo_worker and hilo_worker.is_alive():
            hilo_worker.join(timeout=2.0)
        if hilo_voz and hilo_voz.is_alive():
            hilo_voz.join(timeout=2.0)

        # Liberar cámara (garantizado en hilo principal)
        if cap is not None:
            try:
                cap.release()
                print("Visión: Cámara liberada correctamente.")
            except Exception as e:
                print(f"Error al liberar cámara: {e}")
                
        # Cerrar ventanas de OpenCV (garantizado en hilo principal)
        try:
            cv2.destroyAllWindows()
            print("Visión: Ventanas cerradas correctamente.")
        except Exception as e:
            print(f"Error al cerrar ventanas de OpenCV: {e}")
            
        # Cerrar conexión serial (garantizado en hilo principal)
        with serial_lock:
            if arduino_serial and arduino_serial.is_open:
                try:
                    if arduino_serial.is_open:
                        arduino_serial.write(b'S') # Comando de parada antes de desconectar
                    arduino_serial.close()
                    print("Serial: Puerto serial cerrado correctamente.")
                except Exception as e:
                    print(f"Error al cerrar la conexión serial: {e}")
                    
        print("Sistema: Cierre seguro completado con éxito. ¡Hasta pronto!")

if __name__ == "__main__":
    main()