FROM python:3.12-slim

# 1. Install C toolchain, pkg-config and MySQL client headers
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      gcc \
      pkg-config \
      default-libmysqlclient-dev \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 2. Copy & install your Python deps
COPY requirements.txt .

RUN pip install --upgrade pip \
 && pip install -r requirements.txt

# 3. Copy your app code
COPY . .
EXPOSE 8050
# 4. Run with gunicorn
CMD ["gunicorn", "index:app", "-b", "0.0.0.0:8050", "--workers", "4", "--timeout", "300"]