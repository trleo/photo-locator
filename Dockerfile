FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py deep.py checklist_v2.py ./
COPY static/ ./static/
COPY geo-sleuth/skills/geo-sleuth/scripts/ ./geo-sleuth/skills/geo-sleuth/scripts/
ENV HOST=0.0.0.0
EXPOSE 8000
CMD ["python3", "app.py"]
