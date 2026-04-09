FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY forex_analyzer/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY forex_analyzer/ .

# Create non-root user
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app
USER app

EXPOSE 5000

CMD ["python", "web_dashboard.py", "EURUSD", "H1", "--host", "0.0.0.0", "--port", "5000"]
