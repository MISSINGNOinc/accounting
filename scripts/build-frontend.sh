#!/bin/bash
# Build the frontend using the project's bundled Node (accounting/.node/bin).
# Run from accounting/: ./scripts/build-frontend.sh
# No system Node/npm required; the project ships with Node in .node/
set -e
cd "$(dirname "$0")/.."
NODE_DIR="$PWD/.node/bin"
if [ ! -x "$NODE_DIR/node" ]; then
  echo "Error: Project Node not found at $NODE_DIR. Install it or add .node/bin with node and npm."
  exit 1
fi
export PATH="$NODE_DIR:$PATH"
echo "Building frontend (using $NODE_DIR)..."
cd frontend
npm run build
cd ..
BUILD_DEST="../accounting-frontend-build"
mkdir -p "$BUILD_DEST"
echo "Copying dist to $BUILD_DEST ..."
cp -r frontend/dist/. "$BUILD_DEST"/
echo "Done. Restart the backend (or refresh) to serve the new build."
