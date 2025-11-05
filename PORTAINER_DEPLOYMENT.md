# Davyfin Portainer Deployment Guide (Pre-built Image)

This guide walks you through deploying davyfin on your NAS using Portainer with a pre-built Docker image.

## Overview

This deployment method involves:
1. Building the Docker image on your development machine
2. Pushing the image to a container registry
3. Deploying via Portainer stack using the pre-built image

**Benefits:**
- No need to clone source code to your NAS
- Faster deployments (no building on NAS)
- Easier updates (just pull new image)
- Cleaner NAS storage

## Prerequisites

- Portainer installed on your NAS
- Docker installed on a development machine (for building)
- Container registry account (choose one):
  - Docker Hub (free): https://hub.docker.com
  - GitHub Container Registry (free): https://github.com
  - Your own private registry

## Step 1: Build and Push the Docker Image

### Option A: Using the Build Script (Recommended)

On your development machine:

```bash
# Clone the repository
git clone https://github.com/darth-cactus/davyfin.git
cd davyfin

# Build and push to Docker Hub
./build-and-push.sh -r dockerhub -u YOUR_DOCKERHUB_USERNAME

# OR build and push to GitHub Container Registry
./build-and-push.sh -r ghcr -u YOUR_GITHUB_USERNAME

# OR build and push to custom registry
./build-and-push.sh -r registry.example.com -u YOUR_USERNAME
```

The script will:
1. Build the Docker image
2. Prompt for your registry password/token
3. Push the image to the registry

### Option B: Manual Build and Push

**For Docker Hub:**
```bash
# Build the image
docker build -t YOUR_USERNAME/davyfin:latest .

# Login to Docker Hub
docker login

# Push the image
docker push YOUR_USERNAME/davyfin:latest
```

**For GitHub Container Registry (ghcr.io):**
```bash
# Build the image
docker build -t ghcr.io/YOUR_USERNAME/davyfin:latest .

# Login to GitHub Container Registry
# (Create a Personal Access Token with write:packages permission)
echo YOUR_GITHUB_TOKEN | docker login ghcr.io -u YOUR_USERNAME --password-stdin

# Push the image
docker push ghcr.io/YOUR_USERNAME/davyfin:latest
```

### Creating GitHub Personal Access Token

If using GitHub Container Registry:

1. Go to GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Click "Generate new token (classic)"
3. Select scopes:
   - `write:packages` (to upload)
   - `read:packages` (to download)
   - `delete:packages` (to manage)
4. Generate and save the token securely

## Step 2: Configure Registry Visibility (GitHub only)

If using GitHub Container Registry, make your package public:

1. Go to your GitHub profile → Packages
2. Find `davyfin` package
3. Click Package settings
4. Scroll to "Danger Zone"
5. Click "Change visibility" → "Public"

(This allows your NAS to pull without authentication)

## Step 3: Deploy in Portainer

### 3.1 Access Portainer

Open Portainer web UI: `http://YOUR_NAS_IP:9000`

### 3.2 Create the Stack

1. Navigate to **Stacks** → **Add Stack**

2. Enter stack details:
   - **Name**: `davyfin`
   - **Build method**: Choose **"Web editor"**

3. **Paste the stack configuration:**

   Copy the contents of `portainer-stack.yml` or use this template:

   ```yaml
   version: '3.8'

   services:
     davyfin:
       # Update this to your registry location
       image: ghcr.io/YOUR_USERNAME/davyfin:latest

       container_name: davyfin
       restart: unless-stopped

       ports:
         - "8096:8096"     # HTTP web UI
         - "8920:8920"     # HTTPS web UI (optional)
         - "7359:7359/udp" # Service discovery
         - "1900:1900/udp" # DLNA discovery

       volumes:
         - davyfin-config:/config
         - davyfin-cache:/cache
         # UPDATE THESE PATHS TO YOUR MEDIA LOCATIONS
         - /mnt/user/movies:/media/movies
         - /mnt/user/tv:/media/tv
         - /mnt/user/music:/media/music
         - /mnt/user/photos:/media/photos

       environment:
         - TZ=America/New_York
         - JELLYFIN_PublishedServerUrl=http://YOUR_NAS_IP:8096

   volumes:
     davyfin-config:
     davyfin-cache:
   ```

4. **Customize the stack:**

   **Required changes:**
   - Update `image:` line with your registry URL
   - Update volume paths to match your NAS media locations
   - Update `TZ=` to your timezone
   - Update `JELLYFIN_PublishedServerUrl` with your NAS IP

   **Optional changes:**
   - Add hardware acceleration (see below)
   - Adjust port mappings if needed

5. Click **"Deploy the stack"**

### 3.3 Enable Hardware Acceleration (Optional)

If your NAS has hardware acceleration capabilities, add the appropriate section:

**Intel Quick Sync:**
```yaml
devices:
  - /dev/dri:/dev/dri
```

**NVIDIA GPU:**
```yaml
runtime: nvidia
environment:
  - NVIDIA_VISIBLE_DEVICES=all
  - NVIDIA_DRIVER_CAPABILITIES=compute,video,utility
```

**AMD GPU:**
```yaml
devices:
  - /dev/dri:/dev/dri
  - /dev/kfd:/dev/kfd
group_add:
  - video
  - render
```

## Step 4: Access Davyfin

1. Wait for the stack to deploy (check container logs in Portainer)
2. Open browser: `http://YOUR_NAS_IP:8096`
3. Complete the initial setup wizard:
   - Create admin account
   - Add media libraries using paths: `/media/movies`, `/media/tv`, etc.
   - Configure transcoding and metadata providers

## Managing Your Deployment

### View Logs

In Portainer:
1. Go to **Containers**
2. Click on `davyfin` container
3. Click **Logs** tab

### Update to New Version

When you have updates:

1. **Build and push new image:**
   ```bash
   cd davyfin
   git pull
   ./build-and-push.sh -r YOUR_REGISTRY -u YOUR_USERNAME -v v2.0
   ```

2. **Update in Portainer:**
   - Go to **Stacks** → `davyfin`
   - Click **Editor**
   - Update image tag: `davyfin:v2.0`
   - Click **Update the stack**
   - Check "Re-pull image and redeploy"

### Restart Container

In Portainer:
1. Go to **Containers**
2. Select `davyfin`
3. Click **Restart**

### Stop/Remove Stack

In Portainer:
1. Go to **Stacks** → `davyfin`
2. Click **Stop this stack** or **Delete this stack**

## Volume Management

Davyfin uses Docker volumes for persistent data:

- `davyfin-config` - Contains databases, configuration, metadata
- `davyfin-cache` - Contains transcoding cache and image cache

### Backup Configuration

In Portainer:
1. Go to **Volumes**
2. Find `davyfin_davyfin-config`
3. Use Docker commands to backup:

```bash
# On your NAS
docker run --rm -v davyfin_davyfin-config:/config -v $(pwd):/backup \
  alpine tar czf /backup/davyfin-backup-$(date +%Y%m%d).tar.gz -C /config .
```

### Restore Configuration

```bash
docker run --rm -v davyfin_davyfin-config:/config -v $(pwd):/backup \
  alpine tar xzf /backup/davyfin-backup-YYYYMMDD.tar.gz -C /config
```

## Troubleshooting

### Container Won't Start

**Check logs in Portainer:**
1. Containers → davyfin → Logs

**Common issues:**
- Port 8096 already in use
- Volume path doesn't exist
- Insufficient permissions on volume paths

### Can't Pull Image

**If using private registry:**
1. Go to **Registries** in Portainer
2. Add your registry credentials
3. Redeploy stack

**For GitHub Container Registry:**
- Ensure package is public OR add registry credentials
- Verify image name is correct: `ghcr.io/username/davyfin:latest`

### Permission Errors

The container runs as user `jellyfin` (UID 1000). Ensure your media paths are readable:

```bash
# On your NAS
sudo chmod -R 755 /mnt/user/movies
sudo chmod -R 755 /mnt/user/tv
```

### Can't Access from Other Devices

- Check firewall allows port 8096
- Verify NAS IP is correct
- Check Portainer network settings

### Transcoding Not Working

- Verify FFmpeg is working: Check container logs
- Enable hardware acceleration if available
- Check file format compatibility

## NAS-Specific Notes

### Synology
- Portainer available via Docker package
- Use `/volume1/...` paths for media
- Enable Home folder if mounting user directories

### QNAP
- Install Portainer via Container Station
- Use `/share/...` paths for media
- Verify Container Station is running

### Unraid
- Portainer available via Community Applications
- Use `/mnt/user/...` paths for media
- Consider using host network mode

### TrueNAS Scale
- Portainer available in TrueNAS Scale apps
- Use dataset mount paths
- Configure dataset permissions for UID 1000

## Advanced Configuration

### Using Custom FFmpeg

Mount custom FFmpeg binary:

```yaml
volumes:
  - /path/to/custom/ffmpeg:/usr/bin/ffmpeg:ro
```

### Using External Database

By default, davyfin uses SQLite. For advanced setups, you can use external databases (requires configuration).

### Reverse Proxy

For HTTPS access, use a reverse proxy:

**Nginx Proxy Manager (via Portainer):**
1. Add nginx-proxy-manager stack
2. Configure proxy host pointing to davyfin:8096
3. Enable SSL with Let's Encrypt

### Resource Limits

Add resource limits in Portainer:

```yaml
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 4G
    reservations:
      memory: 1G
```

## Security Best Practices

1. **Use HTTPS** - Set up reverse proxy with SSL
2. **Strong Passwords** - Use strong admin password in davyfin
3. **Network Security** - Use firewall rules to restrict access
4. **Regular Updates** - Keep davyfin and Docker images updated
5. **Backup Regularly** - Backup config volume weekly
6. **User Permissions** - Create separate user accounts, avoid sharing admin

## Getting Help

**Container Logs:**
```bash
docker logs davyfin
```

**Check Container Status:**
```bash
docker ps -a | grep davyfin
```

**Health Check:**
```bash
curl http://localhost:8096/health
```

**Verify Image:**
```bash
docker images | grep davyfin
```

## Quick Reference

| Item | Value |
|------|-------|
| Web UI | http://YOUR_NAS_IP:8096 |
| HTTPS (optional) | https://YOUR_NAS_IP:8920 |
| Config Volume | davyfin_davyfin-config |
| Cache Volume | davyfin_davyfin-cache |
| Media Paths | /media/* |
| Container User | jellyfin (UID 1000) |

---

Enjoy your davyfin media server! 🎬🎵📺
