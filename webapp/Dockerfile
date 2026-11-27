FROM python:3.12-slim

WORKDIR /app
COPY webapp/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY core /app/core
COPY webapp /app/webapp
ENV PYTHONPATH=/app
EXPOSE 8501
CMD ["streamlit", "run", "webapp/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501"]
