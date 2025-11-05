#!/bin/bash
# Build and push davyfin Docker image to a container registry

set -e

# Configuration
IMAGE_NAME="davyfin"
VERSION="latest"
REGISTRY=""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Print usage
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Build and push davyfin Docker image to a container registry"
    echo ""
    echo "Options:"
    echo "  -r, --registry REGISTRY    Container registry (dockerhub, ghcr, or custom URL)"
    echo "  -u, --username USERNAME    Registry username"
    echo "  -v, --version VERSION      Image version tag (default: latest)"
    echo "  -h, --help                 Show this help message"
    echo ""
    echo "Examples:"
    echo "  # Docker Hub"
    echo "  $0 -r dockerhub -u myusername"
    echo ""
    echo "  # GitHub Container Registry"
    echo "  $0 -r ghcr -u myusername"
    echo ""
    echo "  # Custom registry"
    echo "  $0 -r registry.example.com -u myusername"
    echo ""
    exit 1
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -r|--registry)
            REGISTRY="$2"
            shift 2
            ;;
        -u|--username)
            USERNAME="$2"
            shift 2
            ;;
        -v|--version)
            VERSION="$2"
            shift 2
            ;;
        -h|--help)
            usage
            ;;
        *)
            echo -e "${RED}Error: Unknown option $1${NC}"
            usage
            ;;
    esac
done

# Validate inputs
if [ -z "$REGISTRY" ]; then
    echo -e "${RED}Error: Registry is required${NC}"
    usage
fi

if [ -z "$USERNAME" ]; then
    echo -e "${RED}Error: Username is required${NC}"
    usage
fi

# Determine full image name based on registry
case $REGISTRY in
    dockerhub)
        FULL_IMAGE_NAME="${USERNAME}/${IMAGE_NAME}:${VERSION}"
        REGISTRY_URL="docker.io"
        ;;
    ghcr)
        FULL_IMAGE_NAME="ghcr.io/${USERNAME}/${IMAGE_NAME}:${VERSION}"
        REGISTRY_URL="ghcr.io"
        ;;
    *)
        FULL_IMAGE_NAME="${REGISTRY}/${USERNAME}/${IMAGE_NAME}:${VERSION}"
        REGISTRY_URL="${REGISTRY}"
        ;;
esac

echo -e "${GREEN}=== Davyfin Docker Build and Push ===${NC}"
echo "Image name: ${FULL_IMAGE_NAME}"
echo "Registry: ${REGISTRY_URL}"
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}Error: Docker is not installed${NC}"
    exit 1
fi

# Build the image
echo -e "${YELLOW}Building Docker image...${NC}"
docker build -t ${FULL_IMAGE_NAME} .

if [ $? -ne 0 ]; then
    echo -e "${RED}Error: Docker build failed${NC}"
    exit 1
fi

echo -e "${GREEN}Build successful!${NC}"
echo ""

# Login to registry
echo -e "${YELLOW}Logging in to ${REGISTRY_URL}...${NC}"
echo "Please enter your password/token:"

docker login ${REGISTRY_URL} -u ${USERNAME}

if [ $? -ne 0 ]; then
    echo -e "${RED}Error: Login failed${NC}"
    exit 1
fi

echo -e "${GREEN}Login successful!${NC}"
echo ""

# Push the image
echo -e "${YELLOW}Pushing image to registry...${NC}"
docker push ${FULL_IMAGE_NAME}

if [ $? -ne 0 ]; then
    echo -e "${RED}Error: Push failed${NC}"
    exit 1
fi

echo ""
echo -e "${GREEN}=== Success! ===${NC}"
echo ""
echo "Image pushed successfully: ${FULL_IMAGE_NAME}"
echo ""
echo "Next steps:"
echo "1. Go to Portainer web UI"
echo "2. Navigate to Stacks → Add Stack"
echo "3. Paste the contents of portainer-stack.yml"
echo "4. Update the image line to: ${FULL_IMAGE_NAME}"
echo "5. Update volume paths for your media"
echo "6. Deploy the stack"
echo ""
