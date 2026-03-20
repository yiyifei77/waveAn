# Deployment Guide

## Production Deployment

### Environment Setup

1. **Set Environment Variables**

   Copy `.env.example` to `.env` and configure:

   ```bash
   cp .env.example .env
   ```

   Required changes for production:
   - Set a strong `SECRET_KEY`
   - Set `FLASK_ENV=production`
   - Set `FLASK_DEBUG=False`
   - Configure `MAX_CONTENT_LENGTH` as needed
   - Set appropriate `LOG_LEVEL`

2. **Install Dependencies**

   ```bash
   pip install -r requirements.txt
   pip install gunicorn  # Production WSGI server
   ```

3. **Create Upload Directory**

   ```bash
   mkdir -p uploads
   chmod 755 uploads
   ```

### Running with Gunicorn

**Basic setup:**
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

**Recommended production setup:**
```bash
gunicorn \
  --workers 4 \
  --threads 2 \
  --worker-class gthread \
  --bind 0.0.0.0:5000 \
  --access-logfile logs/access.log \
  --error-logfile logs/error.log \
  --log-level info \
  app:app
```

### Nginx Configuration

Create an Nginx configuration file:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # Increase upload size
    client_max_body_size 50M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeout for long-running operations
        proxy_read_timeout 300s;
        proxy_connect_timeout 300s;
    }

    location /static {
        alias /path/to/app/static;
    }
}
```

### Systemd Service

Create a systemd service file at `/etc/systemd/system/wav-analyzer.service`:

```ini
[Unit]
Description=WAV Audio Analyzer
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/001openspec
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start the service:
```bash
sudo systemctl enable wav-analyzer
sudo systemctl start wav-analyzer
sudo systemctl status wav-analyzer
```

## File Cleanup

### Automatic Cleanup Script

Create a cron job to clean up old uploaded files:

```bash
# Edit crontab
crontab -e
```

Add this line to clean files older than 1 hour:
```
0 * * * * find /path/to/001openspec/uploads -type f -name "*.wav" -mtime +1 -delete
```

Or create a cleanup script:

```bash
#!/bin/bash
# cleanup_uploads.sh

UPLOAD_DIR="/path/to/001openspec/uploads"
HOURS_OLD=1

find "$UPLOAD_DIR" -type f -name "*.wav" -mmin +$((HOURS_OLD * 60)) -delete

echo "Cleanup completed at $(date)" >> /var/log/wav-analyzer-cleanup.log
```

Add to crontab:
```
*/30 * * * * /path/to/cleanup_uploads.sh
```

## Docker Deployment

### Dockerfile

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p uploads

EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

### docker-compose.yml

```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "5000:5000"
    environment:
      - FLASK_ENV=production
      - SECRET_KEY=${SECRET_KEY}
    volumes:
      - ./uploads:/app/uploads
    restart: always
```

Build and run:
```bash
docker-compose up -d
```

## Security Considerations

1. **Always set a strong SECRET_KEY** in production
2. **Use HTTPS** - Configure SSL certificate with Let's Encrypt
3. **Limit file uploads** - Set appropriate MAX_CONTENT_LENGTH
4. **Regular cleanup** - Automate deletion of old uploaded files
5. **Monitor logs** - Set up log rotation and monitoring
6. **Firewall rules** - Only expose necessary ports

## Monitoring

### Health Checks

The application provides a health endpoint at `/health`:

```bash
curl http://localhost:5000/health
```

Response:
```json
{"status": "healthy", "service": "wav-audio-analyzer"}
```

### Log Monitoring

- Access logs: `logs/access.log`
- Error logs: `logs/error.log`
- Application logs: Check stdout/stderr when using systemd

## Troubleshooting

### Issue: File upload fails
- Check MAX_CONTENT_LENGTH in both app config and Nginx
- Verify upload directory permissions

### Issue: Out of memory errors
- Reduce Gunicorn workers/threads
- Implement file size limits
- Add swap space on server

### Issue: Slow performance
- Use Redis for caching analysis results
- Implement request queuing
- Add more Gunicorn workers (within memory limits)
