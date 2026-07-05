import google.generativeai as genai
import config

# Configuración básica del SDK de Gemini
genai.configure(api_key=config.GEMINI_API_KEY)

# Configuración del modelo recomendado gemini-1.5-flash
model = genai.GenerativeModel('gemini-1.5-flash')

def interpretar_orden(texto):
    """
    Procesa un texto en lenguaje natural utilizando Gemini para clasificarlo
    estrictamente en uno de los comandos admitidos por el robot.
    
    Incluye un analizador de reglas locales en español para comandos básicos
    que responde al instante y sirve de respaldo si la conexión a internet falla.
    """
    if not texto: 
        return 'S'
    
    texto_lower = texto.lower()
    
    # 1. Comprobación de apagado directo local
    if "finalizar proceso" in texto_lower or "apagar sistema" in texto_lower or "finalizar" in texto_lower or "cerrar programa" in texto_lower:
        return "QUIT"
        
    # 2. Analizador de reglas local (Respaldo directo en español)
    if "abrir pinza" in texto_lower or "abre la pinza" in texto_lower or "abre pinza" in texto_lower or "abrir mano" in texto_lower or "soltar" in texto_lower:
        return 'S'  # Comando para abrir pinza / detener
    elif "cerrar pinza" in texto_lower or "cierra la pinza" in texto_lower or "cierra pinza" in texto_lower or "cerrar mano" in texto_lower or "agarrar" in texto_lower or "sujetar" in texto_lower:
        return 'C'  # Comando para cerrar pinza
    elif "adelante" in texto_lower or "avanzar" in texto_lower or "avanza" in texto_lower or "extender" in texto_lower or "estirar" in texto_lower:
        return 'F'
    elif "atrás" in texto_lower or "atras" in texto_lower or "retroceder" in texto_lower or "retrocede" in texto_lower or "retraer" in texto_lower:
        return 'B'
    elif "izquierda" in texto_lower or "gira izquierda" in texto_lower or "rotar izquierda" in texto_lower:
        return 'L'
    elif "derecha" in texto_lower or "gira derecha" in texto_lower or "rotar derecha" in texto_lower:
        return 'R'
    elif "subir" in texto_lower or "levantar" in texto_lower or "sube" in texto_lower or "elevar" in texto_lower:
        return 'X'
    elif "bajar" in texto_lower or "descender" in texto_lower or "baja" in texto_lower:
        return 'T'
    elif "detener" in texto_lower or "parar" in texto_lower or "detén" in texto_lower or "deten" in texto_lower or "pausa" in texto_lower or "alto" in texto_lower:
        return 'S'

    # 3. Si no es un comando básico directo, procesamos con la Inteligencia Artificial de Gemini
    try:
        # Prompt estructurado y estricto para forzar la salida deseada
        prompt = (
            "Eres un traductor de lenguaje natural para controlar un brazo robótico de 4 servomotores.\n"
            "Analiza la orden dada por el usuario en español y responde ÚNICAMENTE con uno de los siguientes caracteres o palabras permitidas:\n"
            "- C (Cerrar pinza / agarrar)\n"
            "- S (Abrir pinza / detener movimientos)\n"
            "- F (Mover hacia adelante)\n"
            "- B (Mover hacia atrás)\n"
            "- L (Girar base a la izquierda)\n"
            "- R (Girar base a la derecha)\n"
            "- X (Subir codo / brazo)\n"
            "- T (Bajar codo / brazo)\n"
            "- QUIT (Si solicita apagar, cerrar, detener el sistema o finalizar)\n\n"
            "REGLA CRÍTICA: Responde SOLAMENTE con uno de estos caracteres/palabras de salida en mayúscula: C, S, F, B, L, R, X, T, QUIT.\n"
            "Si la orden no se relaciona con ningún movimiento o no está clara, responde S.\n\n"
            f"Orden del usuario: \"{texto}\""
        )
        
        response = model.generate_content(prompt)
        comando = response.text.strip().upper()
        
        # Filtrado estricto
        comandos_validos = {'C', 'S', 'F', 'B', 'L', 'R', 'X', 'T', 'QUIT'}
        if comando in comandos_validos:
            return comando
            
        # Si devuelve algo con texto adicional, buscamos si contiene la palabra clave
        for cmd in comandos_validos:
            if cmd in comando:
                return cmd
                
        return 'S' # Comando por defecto seguro
        
    except Exception as e:
        # Requerimiento: Imprimir exactamente esta frase y continuar
        print("Error de IA, esperando nueva orden...")
        print(f"[IA] Detalle del fallo de red/API: {e}")
        return None # Retorna None para que el orquestador lo ignore de forma segura