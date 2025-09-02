FROM python:3.11-slim
WORKDIR /app
RUN pip install fastapi==0.115.0 uvicorn==0.30.6 python-multipart
COPY app.py .
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
