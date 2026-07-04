import google.generativeai as genai
import config

# Configuración básica
genai.configure(api_key=config.GEMINI_API_KEY)

# Cambiamos a la forma correcta de llamar al modelo
# gemini-1.5-flash es el modelo más ligero y rápido actualmente
model = genai.GenerativeModel('gemini-1.5-flash-latest')

def interpretar_orden(texto):
    if not texto: return None
    
    # Detección local para evitar llamadas innecesarias a la API
    if "finalizar" in texto.lower() or "cerrar programa" in texto.lower():
        return "QUIT"
        
    try:
        # Prompt simplificado
        prompt = f"Eres un traductor de comandos para un brazo robótico. Responde SOLO con una letra: C (cerrar), S (abrir), F (adelante), B (atrás), L (izquierda), R (derecha), X (subir), T (bajar). Si no es un comando claro, responde ERROR. Orden: {texto}"
        
        response = model.generate_content(prompt)
        comando = response.text.strip()
        
        # Filtramos caracteres inesperados
        if comando in ['C', 'S', 'F', 'B', 'L', 'R', 'X', 'T']:
            return comando
        return None
    except Exception as e:
        print(f"Error [AI]: {e}")
        return None