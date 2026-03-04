#!/bin/bash
# AgentDesk Setup Script
# Sets up the development environment from scratch

set -e

echo "================================="
echo "  AgentDesk Setup"
echo "================================="
echo

# Check prerequisites
echo "Checking prerequisites..."

if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is required. Install from https://python.org"
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "  Python: $PYTHON_VERSION"

if ! command -v docker &> /dev/null; then
    echo "  Docker: not found (optional, needed for docker compose)"
else
    echo "  Docker: $(docker --version | head -1)"
fi

if ! command -v node &> /dev/null; then
    echo "  Node.js: not found (needed for frontend)"
else
    echo "  Node.js: $(node --version)"
fi

echo

# Install uv if not present
if ! command -v uv &> /dev/null; then
    echo "Installing uv (Python package manager)..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
fi
echo "  uv: $(uv --version)"

# Create virtual environment and install dependencies
echo
echo "Setting up Python environment..."
uv venv
uv pip install -e ".[dev]"

# Copy .env if not exists
if [ ! -f .env ]; then
    cp .env.example .env
    echo
    echo "Created .env from template."
    echo "  → Edit .env to add your API keys"
    echo "  → Or keep MOCK_MODE=true for demo mode"
fi

# Install frontend dependencies
if command -v node &> /dev/null; then
    echo
    echo "Setting up frontend..."
    cd frontend && npm install && cd ..
fi

echo
echo "================================="
echo "  Setup Complete!"
echo "================================="
echo
echo "Quick start:"
echo "  make run          # Start all services locally"
echo "  make run-docker   # Start with Docker Compose"
echo "  make test         # Run tests"
echo "  make demo         # Run demo workflows"
echo "  make eval         # Run evaluation benchmark"
echo
echo "Open http://localhost:3000 after starting services."
