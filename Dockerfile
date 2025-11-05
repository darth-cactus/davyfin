# Build stage
FROM mcr.microsoft.com/dotnet/sdk:9.0-bookworm-slim AS build
WORKDIR /src

# Copy solution and project files
COPY *.sln ./
COPY Directory.Build.props ./
COPY BannedSymbols.txt ./
COPY stylecop.json ./
COPY SharedVersion.cs ./

# Copy all project files
COPY Jellyfin.Server/*.csproj ./Jellyfin.Server/
COPY Jellyfin.Server.Implementations/*.csproj ./Jellyfin.Server.Implementations/
COPY Emby.Server.Implementations/*.csproj ./Emby.Server.Implementations/
COPY MediaBrowser.Common/*.csproj ./MediaBrowser.Common/
COPY MediaBrowser.Controller/*.csproj ./MediaBrowser.Controller/
COPY MediaBrowser.Model/*.csproj ./MediaBrowser.Model/
COPY MediaBrowser.Providers/*.csproj ./MediaBrowser.Providers/
COPY Jellyfin.Api/*.csproj ./Jellyfin.Api/
COPY Jellyfin.Networking/*.csproj ./Jellyfin.Networking/
COPY src/Jellyfin.Drawing/*.csproj ./src/Jellyfin.Drawing/
COPY src/Jellyfin.Drawing.Skia/*.csproj ./src/Jellyfin.Drawing.Skia/
COPY src/Jellyfin.LiveTv/*.csproj ./src/Jellyfin.LiveTv/
COPY src/Jellyfin.MediaEncoding.Hls/*.csproj ./src/Jellyfin.MediaEncoding.Hls/
COPY src/Jellyfin.Database/Jellyfin.Database.Implementations/*.csproj ./src/Jellyfin.Database/Jellyfin.Database.Implementations/
COPY src/Jellyfin.Extensions/*.csproj ./src/Jellyfin.Extensions/
COPY src/Jellyfin.CodeAnalysis/*.csproj ./src/Jellyfin.CodeAnalysis/

# Restore dependencies
RUN dotnet restore Jellyfin.Server/Jellyfin.Server.csproj

# Copy remaining source code
COPY . .

# Build and publish the application
WORKDIR /src/Jellyfin.Server
RUN dotnet publish -c Release -o /app/jellyfin --no-restore

# Runtime stage
FROM mcr.microsoft.com/dotnet/aspnet:9.0-bookworm-slim AS runtime

# Install FFmpeg and other runtime dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    ffmpeg \
    libfontconfig1 \
    libfreetype6 \
    libssl3 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Create jellyfin user
RUN groupadd -r jellyfin && \
    useradd -r -g jellyfin jellyfin && \
    mkdir -p /config /cache /media && \
    chown -R jellyfin:jellyfin /config /cache

# Copy application from build stage
COPY --from=build /app/jellyfin /jellyfin

# Set environment variables
ENV JELLYFIN_DATA_DIR=/config \
    JELLYFIN_CACHE_DIR=/cache \
    JELLYFIN_LOG_DIR=/config/log \
    JELLYFIN_WEB_DIR=/jellyfin/jellyfin-web \
    HEALTHCHECK_URL=http://localhost:8096/health

# Expose ports
EXPOSE 8096 8920 7359/udp 1900/udp

# Add healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f ${HEALTHCHECK_URL} || exit 1

# Set working directory
WORKDIR /jellyfin

# Switch to non-root user
USER jellyfin

# Run the application
ENTRYPOINT ["./jellyfin", \
    "--datadir", "/config", \
    "--cachedir", "/cache", \
    "--ffmpeg", "/usr/bin/ffmpeg"]
