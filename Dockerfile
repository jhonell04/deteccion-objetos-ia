# 1. Imagen base ligera de Python
FROM python:3.10-slim

# 2. Instalar librerías del sistema necesarias para OpenCV
# CORRECCIÓN: Cambiamos 'libgl1-mesa-glx' por 'libgl1' para compatibilidad con Debian 12
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    libsm6 \
    libxext6 \
    libxrender1 \
    curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# 3. Crear usuario no-root para seguridad
RUN useradd -m -u 1000 appuser && \
    mkdir -p /app && \
    chown -R appuser:appuser /app

# 4. Definir carpeta de trabajo
WORKDIR /app

# 5. Variables de entorno optimizadas
ENV PYTHONUNBUFFERED=1 \
    PORT=8080 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    GUNICORN_TIMEOUT=120

# 6. Labels de metadata
LABEL maintainer="jhonellquispevargas@gmail.com" \
      version="1.0.0" \
      description="API de Detección de Amenazas con IA"

# 7. Copiar e instalar requerimientos (Capa caché para rapidez)
COPY --chown=appuser:appuser requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 8. Copiar código y modelo (en una sola operación)
COPY --chown=appuser:appuser DeteccionObjetos.py best.pt ./

# 9. Verificar que el modelo existe
RUN test -f best.pt || (echo "ERROR: best.pt no encontrado" && exit 1)

# 10. Cambiar a usuario no-root
USER appuser

# 11. Exponer el puerto
EXPOSE 8080

# 12. Comando de arranque
CMD exec gunicorn --bind :$PORT --workers 1 --threads 4 --timeout $GUNICORN_TIMEOUT DeteccionObjetos:app