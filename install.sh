#!/bin/bash
# Installation de RodeCaster Rename

set -e

echo ""
echo "=== RodeCaster Rename - Installation ==="
echo ""

# Dossier d'installation
INSTALL_DIR="$HOME/rodecaster-rename"

# Cloner ou mettre a jour
if [ -d "$INSTALL_DIR" ]; then
    echo "Mise a jour..."
    cd "$INSTALL_DIR"
    git pull origin main
else
    echo "Installation..."
    git clone https://github.com/Lenouw/rodecaster-rename.git "$INSTALL_DIR"
    cd "$INSTALL_DIR"
fi

# Installer pywebview
echo "Installation des dependances..."
pip3 install pywebview -q

echo ""
echo "=== Installation terminee ==="
echo ""
echo "Pour lancer l'application :"
echo "  cd $INSTALL_DIR && python3 app.py"
echo ""
