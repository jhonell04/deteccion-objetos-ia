# 🛡️ API de Detección de Amenazas con Inteligencia Artificial

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0.0-green.svg)
![YOLO](https://img.shields.io/badge/YOLO-8.0-orange.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

**Sistema de seguridad ciudadana que utiliza inteligencia artificial para detectar armas y objetos peligrosos en tiempo real**

[Características](#-características) • [Instalación](#-instalación) • [Uso](#-uso) • [API](#-endpoints-de-la-api) • [Despliegue](#-despliegue-en-google-cloud-run)

</div>

---

## 📋 Descripción

Este proyecto es un **servidor en la nube** que funciona como el "cerebro" de una aplicación móvil de seguridad ciudadana. Utiliza un modelo de **YOLOv8** entrenado específicamente para reconocer armas de fuego y cuchillos con alta precisión.

El sistema analiza imágenes enviadas desde dispositivos móviles y determina si existe una amenaza potencial, activando alertas de seguridad cuando detecta objetos peligrosos.

### 🎯 Caso de Uso

- **App Móvil (Ojo)**: El usuario toma una foto con su celular
- **Servidor en la Nube (Cerebro)**: Este servidor recibe la imagen, la analiza con IA y decide si hay peligro
- **Respuesta**: Retorna una alerta (🔴 ROJA si hay amenaza, 🟢 VERDE si está todo bien)

---

## ✨ Características

### 🔐 Seguridad
- ✅ Autenticación mediante API Key
- ✅ Rate limiting (límite de requests por IP)
- ✅ Validación de formato de imágenes (magic bytes)
- ✅ Validación de tamaño de archivos
- ✅ Manejo seguro de errores sin exponer información sensible

### 🧠 Inteligencia Artificial
- ✅ Modelo YOLOv8 personalizado entrenado para detectar armas
- ✅ Umbral de confianza configurable
- ✅ Detección de múltiples objetos en una sola imagen
- ✅ Anotación automática de imágenes con bounding boxes

### 🚀 Rendimiento
- ✅ Optimización de imágenes grandes (redimensionado automático)
- ✅ Logging estructurado para Cloud Run
- ✅ Respuesta rápida y eficiente
- ✅ Soporte para imágenes JPG y PNG

### 🔧 Configuración
- ✅ Variables de entorno para personalización
- ✅ Configuración flexible de amenazas
- ✅ Endpoint de salud para monitoreo
- ✅ Opción para incluir/excluir imagen procesada en respuesta

---

## 🛠️ Tecnologías Utilizadas

| Tecnología | Versión | Propósito |
|------------|---------|-----------|
| **Python** | 3.10+ | Lenguaje de programación |
| **Flask** | 3.0.0 | Framework web |
| **Gunicorn** | 21.2.0 | Servidor WSGI para producción |
| **Ultralytics YOLO** | 8.0+ | Modelo de detección de objetos |
| **OpenCV** | 4.8.0+ | Procesamiento de imágenes |
| **NumPy** | 1.22.2+ | Computación numérica |
| **Docker** | - | Contenedorización |

---

## 📁 Estructura del Proyecto

```
DeteccionObjetos/
├── DeteccionObjetos.py      # Servidor Flask principal
├── best.pt                  # Modelo YOLO entrenado
├── requirements.txt         # Dependencias Python
├── Dockerfile              # Configuración del contenedor
├── .dockerignore           # Archivos a ignorar en Docker
├── .gcloudignore           # Archivos a ignorar en Cloud Build
└── README.md               # Este archivo
```

---

## 🚀 Instalación

### Prerrequisitos

- Python 3.10 o superior
- pip (gestor de paquetes de Python)
- Docker (opcional, para contenedorización)

### Instalación Local

1. **Clonar el repositorio**
```bash
git clone https://github.com/tu-usuario/deteccion-objetos.git
cd deteccion-objetos
```

2. **Crear entorno virtual**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

3. **Instalar dependencias**
```bash
pip install -r requirements.txt
```

4. **Asegurar que el modelo existe**
   - Coloca tu archivo `best.pt` en la raíz del proyecto

5. **Ejecutar el servidor**
```bash
python DeteccionObjetos.py
```

El servidor estará disponible en: `http://localhost:8080`

---

## 🔌 Endpoints de la API

### 1. Health Check

Verifica el estado del servicio y si el modelo está cargado.

**Request:**
```http
GET /health
```

**Response (200 OK):**
```json
{
  "status": "healthy",
  "service": "DeteccionAmenazas",
  "model_ready": true,
  "version": "1.0.0"
}
```

---

### 2. Detectar Amenazas

Analiza una imagen para detectar objetos peligrosos.

**Request:**
```http
POST /detectar
Headers:
  X-API-Key: tu-api-key-aqui
Content-Type: multipart/form-data
Body:
  file: [archivo de imagen]
```

**Parámetros opcionales:**
- `?include_image=true/false` - Incluir imagen procesada en respuesta (default: true)
- `?api_key=tu-key` - API Key como parámetro (alternativa al header)

**Response (200 OK):**
```json
{
  "estado": "exito",
  "prioridad": "ALTA",
  "mensaje": "¡PELIGRO DETECTADO!",
  "cantidad_objetos": 2,
  "cantidad_amenazas": 1,
  "detalles": [
    {
      "objeto": "knife",
      "confianza": 0.88,
      "es_amenaza": true,
      "box": {
        "x1": 150,
        "y1": 200,
        "x2": 300,
        "y2": 400
      }
    }
  ],
  "imagen_procesada": "base64_encoded_image...",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "version": "1.0.0"
}
```

**Prioridades:**
- `"ALTA"` - Se detectó al menos una amenaza
- `"BAJA"` - No se detectaron amenazas

**Códigos de Error:**
- `400` - Solicitud inválida (imagen corrupta, formato no soportado, etc.)
- `401` - No autorizado (API Key inválida o faltante)
- `413` - Archivo demasiado grande (>10MB)
- `429` - Límite de requests excedido
- `500` - Error interno del servidor
- `503` - Modelo no disponible

---

## ⚙️ Configuración

### Variables de Entorno

El servidor se puede configurar mediante variables de entorno:

| Variable | Descripción | Valor por Defecto |
|----------|-------------|-------------------|
| `API_KEY` | Clave de autenticación para la API | `mi-clave-secreta-temporal` |
| `ENABLE_API_KEY` | Habilitar/deshabilitar validación de API Key | `true` |
| `CONFIDENCE_THRESHOLD` | Umbral mínimo de confianza para detecciones (0.0-1.0) | `0.40` |
| `RATE_LIMIT_REQUESTS` | Número máximo de requests por ventana de tiempo | `60` |
| `PORT` | Puerto en el que escucha el servidor | `8080` |

### Clases de Amenazas

Las clases peligrosas están definidas en el código y deben coincidir con las clases de tu modelo entrenado:

```python
CLASES_PELIGROSAS = ['pistol', 'knife', 'handgun', 'rifle', 'weapon', 'gun', 'cuchillo', 'arma']
```

---

## 🐳 Despliegue en Google Cloud Run

### Método 1: Despliegue Directo con gcloud

```bash
gcloud run deploy api-seguridad-ciudadana \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --project tu-proyecto \
  --set-env-vars "API_KEY=tu-clave-secreta,CONFIDENCE_THRESHOLD=0.50"
```

### Método 2: Construir y Desplegar Manualmente

1. **Construir la imagen Docker**
```bash
docker build -t gcr.io/tu-proyecto/api-seguridad:latest .
```

2. **Subir a Google Container Registry**
```bash
docker push gcr.io/tu-proyecto/api-seguridad:latest
```

3. **Desplegar en Cloud Run**
```bash
gcloud run deploy api-seguridad-ciudadana \
  --image gcr.io/tu-proyecto/api-seguridad:latest \
  --platform managed \
  --region us-central1
```

---

## 📱 Integración con App Móvil

### Ejemplo de Request (Android/Kotlin)

```kotlin
val retrofit = Retrofit.Builder()
    .baseUrl("https://tu-servidor.run.app")
    .build()

val api = retrofit.create(SeguridadApi::class.java)

val requestFile = RequestBody.create(
    MediaType.parse("image/jpeg"),
    imagenBytes
)
val filePart = MultipartBody.Part.createFormData("file", "foto.jpg", requestFile)

val response = api.detectar("X-API-Key: tu-api-key", filePart)

if (response.isSuccessful) {
    when (response.body()?.prioridad) {
        "ALTA" -> mostrarAlertaRoja()
        "BAJA" -> mostrarEstadoNormal()
    }
}
```

### Ejemplo con cURL

```bash
curl -X POST https://tu-servidor.run.app/detectar \
  -H "X-API-Key: tu-api-key" \
  -F "file=@imagen.jpg"
```

---

## 🔒 Seguridad

### Mejores Prácticas

1. **API Key**
   - ⚠️ **NUNCA** subas tu API Key al repositorio
   - Úsala solo en variables de entorno de producción
   - Cámbiala periódicamente

2. **Rate Limiting**
   - El sistema limita automáticamente los requests por IP
   - En producción, considera usar Redis para rate limiting distribuido

3. **Validaciones**
   - Todas las imágenes se validan antes de procesar
   - Se verifica el tamaño, formato y dimensiones
   - Los magic bytes se verifican para prevenir ataques

4. **Logging**
   - No se exponen detalles sensibles en logs públicos
   - El logging estructurado ayuda al monitoreo

---

## 📊 Ejemplo de Respuesta

### Caso: Amenaza Detectada

```json
{
  "estado": "exito",
  "prioridad": "ALTA",
  "mensaje": "¡PELIGRO DETECTADO!",
  "cantidad_objetos": 1,
  "cantidad_amenazas": 1,
  "detalles": [
    {
      "objeto": "knife",
      "confianza": 0.88,
      "es_amenaza": true,
      "box": {
        "x1": 150,
        "y1": 200,
        "x2": 300,
        "y2": 400
      }
    }
  ],
  "imagen_procesada": "iVBORw0KGgoAAAANS...",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "version": "1.0.0"
}
```

### Caso: Sin Amenazas

```json
{
  "estado": "exito",
  "prioridad": "BAJA",
  "mensaje": "Sin amenazas visibles.",
  "cantidad_objetos": 0,
  "cantidad_amenazas": 0,
  "detalles": [],
  "imagen_procesada": "iVBORw0KGgoAAAANS...",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "version": "1.0.0"
}
```

---

## 🧪 Pruebas

### Probar el Endpoint de Salud

```bash
curl https://tu-servidor.run.app/health
```

### Probar Detección (con Insomnia/Postman)

1. Método: `POST`
2. URL: `TU URL`
3. Headers:
   - `X-API-Key: tu-api-key`
4. Body (form-data):
   - `file`: [seleccionar imagen]

---

## 📝 Notas Importantes

- ⚠️ El archivo `best.pt` debe estar en la raíz del proyecto
- ⚠️ El modelo debe estar entrenado con las clases definidas en `CLASES_PELIGROSAS`
- ⚠️ Para producción, cambia la API Key por defecto
- ⚠️ Ajusta `CONFIDENCE_THRESHOLD` según la precisión de tu modelo

---

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Para cambios importantes:

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

---

## 📄 Licencia

Este proyecto está bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para más detalles.

---

## 👤 Autor

**Jhonell Quispe Vargas**

- Email: jhonellquispevargas@gmail.com
- GitHub: [jhonell04](https://github.com/jhonell04)

---

## 🙏 Agradecimientos

- [Ultralytics](https://github.com/ultralytics/ultralytics) por el framework YOLO
- [Flask](https://flask.palletsprojects.com/) por el framework web
- Google Cloud Run por la infraestructura de despliegue

---

<div align="center">

**⭐ Si este proyecto te fue útil, considera darle una estrella ⭐**



</div>

