import os
import json
import logging
import time
from datetime import datetime
from collections import defaultdict
from flask import Flask, request, jsonify
from ultralytics import YOLO
import cv2
import numpy as np
import base64

# 1. Configuración de Logging Estructurado (Para Cloud Run)
class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module
        }
        return json.dumps(log_entry)

# Configurar logging solo si no tiene handlers (evitar duplicados)
logger = logging.getLogger(__name__)
if not logger.handlers:
    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)

app = Flask(__name__)

# ========== CONFIGURACIÓN ==========
CONFIDENCE_THRESHOLD = float(os.environ.get('CONFIDENCE_THRESHOLD', '0.50'))
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB
MIN_IMAGE_WIDTH = 32  # Ancho mínimo de imagen
MIN_IMAGE_HEIGHT = 32  # Alto mínimo de imagen
MAX_IMAGE_WIDTH = 1920  # Ancho máximo antes de redimensionar
MAX_IMAGE_HEIGHT = 1080  # Alto máximo antes de redimensionar

# API Key básica para seguridad 
API_KEY = os.environ.get('API_KEY', 'Jhonell042799*')
ENABLE_API_KEY = os.environ.get('ENABLE_API_KEY', 'true').lower() == 'true'

# Rate limiting básico (requests por minuto por IP)
RATE_LIMIT_REQUESTS = int(os.environ.get('RATE_LIMIT_REQUESTS', '60'))  # 60 requests/minuto
RATE_LIMIT_WINDOW = 60  # ventana de 60 segundos

# Lista de amenazas (deben coincidir con las clases de tu modelo best.pt)
CLASES_PELIGROSAS = ['pistol', 'knife', 'handgun', 'rifle', 'weapon', 'gun', 'cuchillo', 'arma']

# Almacén simple para rate limiting (en producción usar Redis o similar)
rate_limit_store = defaultdict(list)

# ========== CARGA DEL MODELO ==========
logger.info("--- INICIALIZANDO API ---")
model = None

try:
    # Carga el modelo de armas
    model = YOLO("best.pt")
    logger.info("✅ Modelo cargado correctamente")
except Exception as e:
    logger.error(f"❌ Error crítico cargando modelo: {e}")

# ========== FUNCIONES AUXILIARES ==========

def is_valid_image_format(img_bytes):
    """Valida los magic bytes de la imagen para asegurar que es realmente JPG o PNG"""
    if len(img_bytes) < 8:
        return False
    
    # Magic bytes para JPEG: FF D8 FF
    jpg_signature = img_bytes[:3] == b'\xff\xd8\xff'
    # Magic bytes para PNG: 89 50 4E 47 0D 0A 1A 0A
    png_signature = img_bytes[:8] == b'\x89PNG\r\n\x1a\n'
    
    return jpg_signature or png_signature

def verificar_api_key():
    """Verifica que la API key sea válida"""
    if not ENABLE_API_KEY:
        return None  # API key deshabilitada
    
    api_key_header = request.headers.get('X-API-Key') or request.headers.get('Authorization', '').replace('Bearer ', '')
    api_key_param = request.args.get('api_key')
    
    provided_key = api_key_header or api_key_param
    
    if not provided_key or provided_key != API_KEY:
        return jsonify({"error": "No autorizado. Proporcione una API key válida en el header 'X-API-Key' o parámetro 'api_key'"}), 401
    
    return None  # API key válida

def check_rate_limit(ip_address):
    """Verifica si la IP ha excedido el límite de requests"""
    current_time = time.time()
    
    # Limpiar requests antiguos (fuera de la ventana de tiempo)
    rate_limit_store[ip_address] = [
        req_time for req_time in rate_limit_store[ip_address]
        if current_time - req_time < RATE_LIMIT_WINDOW
    ]
    
    # Verificar si excede el límite
    if len(rate_limit_store[ip_address]) >= RATE_LIMIT_REQUESTS:
        return jsonify({
            "error": "Límite de requests excedido",
            "mensaje": f"Máximo {RATE_LIMIT_REQUESTS} requests por {RATE_LIMIT_WINDOW} segundos"
        }), 429
    
    # Registrar este request
    rate_limit_store[ip_address].append(current_time)
    return None  # OK

def resize_image_proportional(frame, max_width, max_height):
    """Redimensiona imagen manteniendo proporción y usando mejor algoritmo"""
    height, width = frame.shape[:2]
    
    if width <= max_width and height <= max_height:
        return frame
    
    # Calcular ratio de escala manteniendo proporción
    ratio = min(max_width / width, max_height / height)
    new_width = int(width * ratio)
    new_height = int(height * ratio)
    
    # Usar INTER_AREA para mejor calidad en downscaling
    return cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)

def image_to_base64(image):
    """Convierte imagen OpenCV a Base64"""
    try:
        # Comprimir la imagen resultante para que viaje rápido
        _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 70])
        return base64.b64encode(buffer).decode('utf-8')
    except (cv2.error, Exception) as e:
        logger.error(f"Error convirtiendo imagen: {e}")
        return ""

# ========== ENDPOINTS ==========

@app.route('/health', methods=['GET'])
def health():
    """Endpoint de salud para Google Cloud (no requiere autenticación)"""
    status_code = 200 if model is not None else 503
    return jsonify({
        "status": "healthy" if model else "unhealthy",
        "service": "DeteccionAmenazas",
        "model_ready": model is not None,
        "version": "1.0.0"
    }), status_code

@app.route('/detectar', methods=['POST'])
def predict():
    try:
        # 0. SEGURIDAD: Verificar API Key
        auth_error = verificar_api_key()
        if auth_error:
            return auth_error
        
        # 0.1. RATE LIMITING: Verificar límite de requests
        client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
        if client_ip:
            client_ip = client_ip.split(',')[0].strip()  # Tomar primera IP si hay varias
        
        rate_limit_error = check_rate_limit(client_ip)
        if rate_limit_error:
            return rate_limit_error
        
        # 1. VALIDACIONES DE ENTRADA
        if 'file' not in request.files:
            return jsonify({"error": "No se envió el archivo 'file'"}), 400
        
        file = request.files['file']
        
        if not file or file.filename == '':
            return jsonify({"error": "Nombre de archivo vacío o archivo inválido"}), 400

        # Validar tamaño aproximado antes de leer (si está disponible)
        content_length = request.content_length
        if content_length and content_length > MAX_IMAGE_SIZE:
            return jsonify({"error": f"Archivo demasiado grande. Máximo permitido: {MAX_IMAGE_SIZE / (1024*1024):.1f}MB"}), 413

        # Validar tipo MIME (validación básica)
        if file.mimetype and file.mimetype not in ['image/jpeg', 'image/png', 'image/jpg']:
            return jsonify({"error": "Formato no soportado (use JPG/PNG)"}), 400

        # 2. LECTURA SEGURA
        file.seek(0, os.SEEK_END)
        size = file.tell()
        file.seek(0)
        
        if size > MAX_IMAGE_SIZE:
            return jsonify({"error": f"Archivo demasiado grande ({size / (1024*1024):.2f}MB). Máximo: {MAX_IMAGE_SIZE / (1024*1024):.1f}MB"}), 413
        
        if size < 100:  # Imagen muy pequeña probablemente no es válida
            return jsonify({"error": "Archivo demasiado pequeño para ser una imagen válida"}), 400

        img_bytes = file.read()
        
        # 2.1. VALIDAR MAGIC BYTES (validación real del formato)
        if not is_valid_image_format(img_bytes):
            return jsonify({"error": "El archivo no es una imagen JPG/PNG válida"}), 400
        
        # 3. CONVERTIR BYTES A IMAGEN OPENCV
        try:
            img_array = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        except (ValueError, TypeError) as e:
            logger.error(f"Error decodificando bytes de imagen: {e}")
            return jsonify({"error": "Error al procesar la imagen"}), 400

        if frame is None:
            return jsonify({"error": "No se pudo decodificar la imagen"}), 400

        # 3.1. VALIDAR DIMENSIONES MÍNIMAS Y MÁXIMAS
        height, width = frame.shape[:2]
        
        if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
            return jsonify({
                "error": f"Imagen demasiado pequeña. Mínimo: {MIN_IMAGE_WIDTH}x{MIN_IMAGE_HEIGHT}px",
                "dimensiones_actuales": f"{width}x{height}px"
            }), 400

        # 4. VERIFICAR MODELO
        if model is None:
            logger.error("Intento de usar modelo pero no está disponible")
            return jsonify({"error": "El modelo no está disponible"}), 503

        # 5. PROCESAMIENTO (IA)
        # Redimensionar si es muy grande para ahorrar memoria (mejorado)
        frame = resize_image_proportional(frame, MAX_IMAGE_WIDTH, MAX_IMAGE_HEIGHT)

        results = model(frame)
        
        detecciones = []
        annotated_frame = frame.copy()
        
        nivel_prioridad = "BAJA"
        mensaje_alerta = "Sin amenazas visibles."
        amenazas_count = 0

        for result in results:
            for box in result.boxes:
                conf = float(box.conf[0])
                
                # Filtrar detecciones débiles
                if conf > CONFIDENCE_THRESHOLD:
                    cls_id = int(box.cls[0])
                    nombre_clase = result.names[cls_id]
                    
                    # Semáforo de peligro
                    es_peligroso = nombre_clase.lower() in CLASES_PELIGROSAS
                    
                    color_box = (0, 255, 0) # Verde
                    if es_peligroso:
                        amenazas_count += 1
                        nivel_prioridad = "ALTA"
                        mensaje_alerta = "¡PELIGRO DETECTADO!"
                        color_box = (0, 0, 255) # Rojo

                    # Coordenadas
                    x1, y1, x2, y2 = map(int, box.xyxy[0])

                    detecciones.append({
                        "objeto": nombre_clase,
                        "confianza": round(conf, 2),
                        "es_amenaza": es_peligroso,
                        "box": {"x1": x1, "y1": y1, "x2": x2, "y2": y2}
                    })

                    # Dibujar caja
                    cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color_box, 3)
                    
                    # Etiqueta
                    label = f"{nombre_clase.upper()} {conf:.0%}"
                    t_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
                    cv2.rectangle(annotated_frame, (x1, y1 - 25), (x1 + t_size[0], y1), color_box, -1)
                    cv2.putText(annotated_frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        # 6. RESPUESTA FINAL
        # Opción para no devolver la imagen si no se quiere (?include_image=false)
        include_image = request.args.get('include_image', 'true').lower() == 'true'
        
        response = {
            "estado": "exito",
            "prioridad": nivel_prioridad,
            "mensaje": mensaje_alerta,
            "cantidad_objetos": len(detecciones),
            "cantidad_amenazas": amenazas_count,
            "detalles": detecciones,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0"
        }

        # Solo generar imagen anotada si se necesita o hay amenazas
        if include_image or amenazas_count > 0:
            response["imagen_procesada"] = image_to_base64(annotated_frame)

        logger.info(json.dumps({
            "event": "deteccion_completa",
            "amenazas": amenazas_count,
            "objetos": len(detecciones),
            "prioridad": nivel_prioridad,
            "ip": client_ip
        }))
        return jsonify(response), 200

    except (cv2.error, ValueError, TypeError) as e:
        # Errores específicos de procesamiento de imagen
        logger.error(json.dumps({
            "event": "error_procesamiento_imagen",
            "error": str(e),
            "tipo": type(e).__name__
        }))
        return jsonify({
            "error": "Error procesando la imagen",
            "detalle": "La imagen puede estar corrupta o en formato no soportado"
        }), 400
    except Exception as e:
        # Otros errores inesperados
        logger.error(json.dumps({
            "event": "error_interno",
            "error": str(e),
            "tipo": type(e).__name__
        }))
        # No exponer detalles del error interno al cliente por seguridad
        return jsonify({
            "error": "Error interno del servidor",
            "detalle": "Contacte al administrador del sistema"
        }), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)