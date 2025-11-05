# Davyfin GitHub Actions Workflows

This directory contains automated workflows for building and publishing davyfin Docker images.

## Workflows

### `docker-build-push.yml` - Build and Push Docker Image

Automatically builds and publishes davyfin Docker images to GitHub Container Registry (ghcr.io).

#### When It Runs

The workflow runs automatically on:

- **Push to main/master/develop branches** - Builds and pushes with `latest` tag
- **Git tags matching `v*.*.*`** - Builds and pushes with version tags (e.g., `v1.0.0`, `v1.0`, `v1`)
- **Pull requests** - Builds only (doesn't push) to verify the build works
- **Manual trigger** - You can run it manually from GitHub Actions tab

#### What It Does

1. **Multi-platform builds** - Builds for both `linux/amd64` and `linux/arm64` (compatible with most NAS devices)
2. **Multiple tags** - Creates several tags for flexibility:
   - `latest` (for main/master branch)
   - Branch name (e.g., `develop`)
   - Git SHA (e.g., `main-sha-abc123`)
   - Date tag (e.g., `20250105`)
   - Version tags (for git tags, e.g., `1.0.0`, `1.0`, `1`)
3. **Layer caching** - Uses GitHub Actions cache for faster builds
4. **Automatic authentication** - Uses GitHub's built-in `GITHUB_TOKEN` (no manual secrets needed)

#### Image Location

Published images are available at:
```
ghcr.io/darth-cactus/davyfin:latest
```

## Setup

### One-Time Setup

To use the published images, make the package public:

1. Push this workflow to your repository (this will trigger the first build)
2. Wait for the workflow to complete (~10-15 minutes for first build)
3. Go to your GitHub profile → Packages
4. Find the `davyfin` package
5. Click "Package settings"
6. Scroll to "Danger Zone"
7. Click "Change visibility" → "Public"

This allows anyone (including your NAS) to pull the image without authentication.

### No Configuration Required!

The workflow uses GitHub's built-in `GITHUB_TOKEN` which is automatically provided. You don't need to create any secrets or configure anything!

## Using the Published Images

### In Portainer

Update your `portainer-stack.yml`:

```yaml
services:
  davyfin:
    image: ghcr.io/darth-cactus/davyfin:latest
```

### Docker Command Line

```bash
docker pull ghcr.io/darth-cactus/davyfin:latest
```

### Docker Compose

```yaml
services:
  davyfin:
    image: ghcr.io/darth-cactus/davyfin:latest
```

## Manual Triggering

You can manually trigger a build from the GitHub web interface:

1. Go to your repository on GitHub
2. Click "Actions" tab
3. Select "Build and Push Docker Image" workflow
4. Click "Run workflow" button
5. (Optional) Customize platforms to build for
6. Click "Run workflow"

## Updating Your Deployment

When new code is pushed and a new image is built:

### In Portainer

1. Go to Stacks → davyfin
2. Click "Update"
3. Enable "Re-pull image and redeploy"
4. Click "Update"

### Docker Command Line

```bash
docker pull ghcr.io/darth-cactus/davyfin:latest
docker restart davyfin
```

### Docker Compose

```bash
docker-compose pull
docker-compose up -d
```

## Image Tags

Different tags serve different purposes:

| Tag | Description | Use Case |
|-----|-------------|----------|
| `latest` | Latest build from main/master | Production deployments |
| `develop` | Latest build from develop branch | Testing new features |
| `YYYYMMDD` | Date-based tag | Pin to specific date |
| `main-sha-abc123` | Git SHA tag | Pin to specific commit |
| `v1.0.0` | Semantic version | Pin to specific release |

**Example:**
```yaml
# Always use latest
image: ghcr.io/darth-cactus/davyfin:latest

# Pin to specific date
image: ghcr.io/darth-cactus/davyfin:20250105

# Pin to specific version
image: ghcr.io/darth-cactus/davyfin:v1.0.0
```

## Build Times

- **First build**: ~10-15 minutes (no cache)
- **Subsequent builds**: ~5-8 minutes (with cache)
- **Multi-platform builds**: Longer due to emulation for ARM64

## Troubleshooting

### Build Failed

Check the workflow logs:
1. Go to Actions tab
2. Click on the failed workflow run
3. Expand the failed step to see error details

Common issues:
- Build errors in Dockerfile
- Missing dependencies
- Insufficient runner resources (rare)

### Can't Pull Image

If you get "unauthorized" or "not found":
1. Ensure the package is public (see Setup above)
2. Verify the image name is correct: `ghcr.io/darth-cactus/davyfin:latest`
3. Check that the workflow completed successfully

### Wrong Architecture

The workflow builds for both amd64 and arm64. Docker will automatically pull the correct architecture for your system.

To verify architecture:
```bash
docker image inspect ghcr.io/darth-cactus/davyfin:latest | grep Architecture
```

## Advanced Usage

### Building for Specific Platforms

Manually trigger the workflow and specify platforms:

```
Platforms: linux/amd64
```

Or for both:
```
Platforms: linux/amd64,linux/arm64
```

### Creating a Release

To create a versioned release:

1. Tag your commit:
   ```bash
   git tag -a v1.0.0 -m "Release version 1.0.0"
   git push origin v1.0.0
   ```

2. The workflow will automatically build and tag the image as:
   - `ghcr.io/darth-cactus/davyfin:v1.0.0`
   - `ghcr.io/darth-cactus/davyfin:v1.0`
   - `ghcr.io/darth-cactus/davyfin:v1`

### Monitoring Builds

View build status in multiple ways:

1. **GitHub Actions tab** - See all workflow runs
2. **Commit status checks** - Green checkmark on commits
3. **Package page** - See all published versions

## Cost

GitHub Actions provides:
- 2,000 minutes/month for free (public repositories)
- Unlimited minutes for public repositories (as of 2024)

Building davyfin uses ~10-15 minutes per build, so you're well within limits.

## Security

- Workflow uses GitHub's built-in `GITHUB_TOKEN`
- No manual secrets required
- Images are scanned by GitHub's security features
- Consider making package public for easy access, or keep private and use GitHub CLI to authenticate

## Next Steps

After the first build completes:

1. ✅ Make the package public (see Setup above)
2. ✅ Update `portainer-stack.yml` with the GHCR image URL
3. ✅ Deploy to Portainer
4. ✅ Enjoy automatic updates when you push new code!

---

**Happy building! 🚀**
