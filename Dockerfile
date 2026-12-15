FROM python:3.10-slim

# Docker logs turant dikhein, .pyc files na banein
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# requirements PEHLE copy — code badle to bhi ye layer cache se reuse hoga
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ab poora code
COPY . .

EXPOSE 8000

# container start hote hi: naye DB me tables, phir server
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:8000"]
