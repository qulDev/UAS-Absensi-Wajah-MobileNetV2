FROM python:3.12-slim
ARG INSTALL_ML=0
WORKDIR /app
COPY requirements.txt requirements-inference.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && if [ "$INSTALL_ML" = "1" ]; then \
         apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgomp1 \
         && rm -rf /var/lib/apt/lists/* \
         && pip install --no-cache-dir -r requirements-inference.txt; \
       fi
COPY app app
USER 10001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
