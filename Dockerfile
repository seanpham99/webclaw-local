FROM python:3.13-slim
COPY adapter.py /app/adapter.py
CMD ["python3", "/app/adapter.py", "9000"]
