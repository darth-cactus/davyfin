# Davyfin Docker Deployment Guide

This guide will help you deploy davyfin (your Jellyfin fork) on your NAS using Docker.

## Prerequisites

- Docker installed on your NAS
- Docker Compose (optional, but recommended)
- At least 4GB RAM available
- Storage space for media and transcoding cache

## Quick Start

### Option 1: Using Docker Compose (Recommended)

1. **Clone the repository to your NAS:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/davyfin.git
   cd davyfin
   ```

2. **Edit `docker-compose.yml` to configure your media paths:**
   ```bash
   nano docker-compose.yml
   ```

   Update these lines with your actual media locations:
   ```yaml
   volumes:
     - /path/to/your/movies:/media/movies
     - /path/to/your/tv:/media/tv
     - /path/to/your/music:/media/music
   ```

3. **Build and start davyfin:**
   ```bash
   docker-compose up -d
   ```

4. **Access davyfin:**
   Open your browser and navigate to `http://YOUR_NAS_IP:8096`

### Option 2: Using Docker CLI

1. **Build the Docker image:**
   ```bash
   docker build -t davyfin:latest .
   ```

2. **Run the container:**
   ```bash
   docker run -d \
     --name davyfin \
     --network host \
     -v $(pwd)/config:/config \
     -v $(pwd)/cache:/cache \
     -v /path/to/movies:/media/movies \
     -v /path/to/tv:/media/tv \
     -v /path/to/music:/media/music \
     --restart unless-stopped \
     davyfin:latest
   ```

## Configuration

### Volume Mappings

| Container Path | Description | Required |
|---------------|-------------|----------|
| `/config` | Configuration files, database, metadata | Yes |
| `/cache` | Transcoding cache, image cache | Yes |
| `/media/*` | Your media libraries | Yes |

### Ports

| Port | Protocol | Description |
|------|----------|-------------|
| 8096 | TCP | HTTP Web UI (main access port) |
| 8920 | TCP | HTTPS Web UI (optional) |
| 7359 | UDP | Service discovery |
| 1900 | UDP | DLNA discovery |

### Environment Variables

Edit `docker-compose.yml` to set these:

```yaml
environment:
  - TZ=America/New_York              # Your timezone
  - JELLYFIN_PublishedServerUrl=http://your-nas-ip:8096  # Your server URL
```

## Hardware Acceleration

Davyfin supports hardware-accelerated transcoding. Uncomment the appropriate section in `docker-compose.yml`:

### Intel Quick Sync (iGPU)
```yaml
devices:
  - /dev/dri:/dev/dri
```

### NVIDIA GPU
```yaml
runtime: nvidia
environment:
  - NVIDIA_VISIBLE_DEVICES=all
  - NVIDIA_DRIVER_CAPABILITIES=compute,video,utility
```

### AMD GPU
```yaml
devices:
  - /dev/dri:/dev/dri
  - /dev/kfd:/dev/kfd
group_add:
  - video
  - render
```

## Management Commands

### View logs
```bash
docker-compose logs -f
# or
docker logs -f davyfin
```

### Stop davyfin
```bash
docker-compose down
# or
docker stop davyfin
```

### Restart davyfin
```bash
docker-compose restart
# or
docker restart davyfin
```

### Update davyfin
```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose up -d --build
```

### Backup configuration
```bash
# Create a backup of your config directory
tar -czf davyfin-backup-$(date +%Y%m%d).tar.gz config/
```

## Troubleshooting

### Container won't start
```bash
# Check logs
docker-compose logs

# Check if ports are already in use
sudo netstat -tulpn | grep 8096
```

### Permission issues
```bash
# Ensure config and cache directories have correct permissions
sudo chown -R 1000:1000 config/ cache/
```

### Can't access from other devices
- Make sure your firewall allows port 8096
- Verify network_mode is set to "host" or ports are mapped correctly
- Check that your NAS IP is accessible from other devices

### Transcoding issues
- Verify FFmpeg is working: `docker exec davyfin /usr/bin/ffmpeg -version`
- Check hardware acceleration is properly configured
- Monitor CPU/RAM usage during playback

## NAS-Specific Notes

### Synology
- Enable Docker package from Package Center
- Use File Station to create folders for config, cache, and media
- Consider using Synology's Docker UI instead of CLI

### QNAP
- Install Container Station
- Import docker-compose.yml through Container Station UI
- Map network folders to container volumes

### Unraid
- Use Community Applications to install Docker Compose plugin
- Place davyfin folder in /mnt/user/appdata/
- Consider using Unraid template (see `deployment/unraid/` directory)

### TrueNAS
- Create a Docker jail or use TrueNAS Scale's native Docker support
- Configure datasets for config, cache, and media
- Map datasets as volumes in docker-compose.yml

## Performance Tuning

### Resource Limits
Edit `docker-compose.yml` to adjust memory limits:
```yaml
deploy:
  resources:
    limits:
      memory: 4G  # Adjust based on your NAS RAM
    reservations:
      memory: 1G
```

### Transcoding Cache
For better performance, use SSD storage for cache:
```yaml
volumes:
  - /mnt/ssd/davyfin-cache:/cache
```

## Security Recommendations

1. **Use HTTPS**: Configure reverse proxy (nginx, Caddy) for HTTPS
2. **Network Security**: Use firewall rules to restrict access
3. **Regular Updates**: Keep davyfin and Docker up to date
4. **Backups**: Regularly backup your `/config` directory
5. **User Management**: Create separate user accounts in davyfin

## Getting Help

- Check logs: `docker-compose logs -f`
- Verify container status: `docker-compose ps`
- Test connectivity: `curl http://localhost:8096/health`

## First-Time Setup

After starting davyfin for the first time:

1. Navigate to `http://YOUR_NAS_IP:8096`
2. Follow the setup wizard:
   - Create admin account
   - Add media libraries (use `/media/*` paths)
   - Configure metadata providers
   - Set up transcoding preferences

Your media libraries should be accessible at:
- Movies: `/media/movies`
- TV Shows: `/media/tv`
- Music: `/media/music`
- Photos: `/media/photos`

Enjoy your davyfin media server! 🎬🎵📺
