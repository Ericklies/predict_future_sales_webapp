# Web app Streamlit.
FROM python:3.11.9-slim

RUN useradd --create-home --uid 1000 usuario
WORKDIR /home/usuario/app

COPY --chown=usuario:usuario requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=usuario:usuario . .
USER usuario

ENV PYTHONUNBUFFERED=1 SALES_API_URL=http://api:8000
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", \
     "--server.address=0.0.0.0"]
