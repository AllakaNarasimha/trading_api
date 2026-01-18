#!/bin/bash
# Bash script to build distribution packages for trading_api
# Usage: bash pack.sh or ./pack.sh (after chmod +x pack.sh)
# Creates: wheel (.whl) and source distributions (.tar.gz) in dist/ directory

echo "====================================="
echo "Building trading_api distribution"
echo "====================================="

# Check if build module is installed
if ! python3 -c "import build" 2>/dev/null; then
    echo "Installing build module..."
    pip install build
fi

# Check if twine is installed (for verification)
if ! python3 -c "import twine" 2>/dev/null; then
    echo "Installing twine module..."
    pip install twine
fi

# Clean previous builds
echo ""
echo "Cleaning previous builds..."
if [ -d "dist" ]; then
    rm -rf "dist"
    echo "  Removed: dist/"
fi
if [ -d "build" ]; then
    rm -rf "build"
    echo "  Removed: build/"
fi
if [ -d "trading_api.egg-info" ]; then
    rm -rf "trading_api.egg-info"
    echo "  Removed: trading_api.egg-info/"
fi

# Build distributions
echo ""
echo "Building distributions..."
python3 -m build

# Check if build was successful
if [ $? -eq 0 ]; then
    echo ""
    echo "====================================="
    echo "Build successful!"
    echo "====================================="
    echo ""
    echo "Created distributions:"
    ls -lh dist/ | awk 'NR>1 {printf "  - %s (%s)\n", $NF, $5}'
    
    echo ""
    echo "Installation options:"
    echo "  Local install:  pip install dist/trading_api-1.0.0-py3-none-any.whl"
    echo "  PyPI upload:    twine upload dist/*"
    echo "  From source:    pip install dist/trading-api-1.0.0.tar.gz"
else
    echo ""
    echo "====================================="
    echo "Build failed!"
    echo "====================================="
    exit 1
fi
