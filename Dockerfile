# Demostración offline de la API: solo inferencia con el artefacto registrado.
FROM python:3.13-slim
WORKDIR /app
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt
COPY src/ src/
COPY models/modelo.joblib models/metadata.json models/
COPY data/ejemplo.csv data/fuentes.json data/fuentes_externas.json data/
EXPOSE 8501
CMD ["python", "src/app.py", "--host", "0.0.0.0", "--port", "8501"]
