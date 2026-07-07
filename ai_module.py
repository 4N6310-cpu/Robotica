import google.generativeai as genai
# pyrefly: ignore [missing-import]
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
    tiene_abrir = any(x in texto_lower for x in ["abrir", "abre", "soltar", "liberar"])
    tiene_cerrar = any(x in texto_lower for x in ["cerrar", "cierra", "agarrar", "sujetar", "apretar"])
    tiene_derecha = any(x in texto_lower for x in ["derecha", "gira derecha", "rotar derecha"])
    tiene_izquierda = any(x in texto_lower for x in ["izquierda", "gira izquierda", "rotar izquierda"])
    tiene_subir = any(x in texto_lower for x in ["subir", "levantar", "sube", "elevar"])
    tiene_bajar = any(x in texto_lower for x in ["bajar", "descender", "baja"])
    tiene_detener = any(x in texto_lower for x in ["detener", "parar", "detén", "deten", "pausa", "alto"])
    tiene_adelante = any(x in texto_lower for x in ["adelante", "avanzar", "avanza", "extender", "estirar"])
    tiene_atras = any(x in texto_lower for x in ["atrás", "atras", "retroceder", "retrocede", "retraer"])
    
    # Comprobar contradicciones locales
    if (tiene_abrir and tiene_cerrar) or (tiene_derecha and tiene_izquierda) or (tiene_subir and tiene_bajar) or (tiene_adelante and tiene_atras):
        return 'S'  # Acción contradictoria prohibida
        
    if tiene_abrir:
        return 'C'  # 'abrir' devuelve el comando 'C'
    elif tiene_cerrar:
        return 'S'  # 'cerrar' devuelve el comando 'S'
    elif tiene_derecha:
        return 'R'  # Girar a la derecha
    elif tiene_izquierda:
        return 'L'  # Girar a la izquierda
    elif tiene_subir:
        return 'X'  # Subir
    elif tiene_bajar:
        return 'T'  # Bajar
    elif tiene_adelante:
        return 'F'  # Adelante
    elif tiene_atras:
        return 'B'  # Atrás
    elif tiene_detener:
        return 'S'  # Detener/Parar

    # 3. Si no es un comando básico directo, procesamos con la Inteligencia Artificial de Gemini
    try:
        # Prompt estructurado y estricto para clasificar todos los comandos de movimiento
        prompt = (
            "Eres un clasificador de comandos para un brazo robótico.\n"
            "Tu tarea es analizar la orden dada por el usuario en español y clasificarla en uno de los caracteres permitidos:\n"
            "- C (Si el usuario solicita 'abrir pinza' o 'abrir' / sinónimos como soltar, liberar)\n"
            "- S (Si el usuario solicita 'cerrar pinza' o 'cerrar' / sinónimos como agarrar, sujetar o también 'detener' / 'parar')\n"
            "- L (Si el usuario solicita 'girar a la izquierda' / rotar izquierda)\n"
            "- R (Si el usuario solicita 'girar a la derecha' / rotar derecha)\n"
            "- X (Si el usuario solicita 'subir' / levantar, elevar)\n"
            "- T (Si el usuario solicita 'bajar' / descender)\n"
            "- F (Si el usuario solicita 'adelante' / avanzar, extender)\n"
            "- B (Si el usuario solicita 'atrás' / retroceder, retraer)\n\n"
            "REGLAS CRÍTICAS:\n"
            "- Está estrictamente prohibido ejecutar o devolver acciones contradictorias (como solicitar subir y bajar a la vez, o girar izquierda y derecha a la vez). Si detectas contradicción, ambigüedad o la orden no se relaciona de forma clara con ninguna acción, debes responder únicamente: S\n"
            "- Tu respuesta debe ser ÚNICAMENTE el carácter correspondiente (C, S, L, R, X, T, F, B). No agregues explicaciones, ni texto adicional, ni puntuación.\n\n"
            f"Orden del usuario: \"{texto}\""
        )
        
        response = model.generate_content(prompt)
        comando = response.text.strip().upper()
        
        # Filtrado estricto
        comandos_validos = {'C', 'S', 'L', 'R', 'X', 'T', 'F', 'B'}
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