FROM python:3.12-slim

# Install system dependencies for unstructured (PDF parsing)
RUN apt-get update && apt-get install -y \
    poppler-utils \
    libmagic1 \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install uv for fast dependency management
RUN pip install uv

# Copy the entire application first so that hatchling can find README.md and app folder
COPY . .

# Install dependencies and the app
RUN uv pip install --system -e .[dev]

# Run uvicorn server
CMD ["uvicorn", "app.main:create_app", "--host", "0.0.0.0", "--port", "8000", "--factory"]
