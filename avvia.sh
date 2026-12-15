#!/usr/bin/env bash
# Avvia Abyssal Tide (Mac e Linux).
# Al primo avvio crea l'ambiente .venv e installa le librerie; poi lancia subito il gioco.
# Uso: doppio clic su "Avvia Abyssal Tide.command" (Mac) oppure, dal terminale:  ./avvia.sh  [--dev] [--fullscreen] ...
set -e
cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
    PY=""
    for candidate in python3 python; do
        if command -v "$candidate" >/dev/null 2>&1 && \
           "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
            PY="$candidate"
            break
        fi
    done
    if [ -z "$PY" ]; then
        echo "Python 3.10 o superiore non trovato. Installalo da https://www.python.org/downloads/ e riprova."
        read -r -p "Premi Invio per chiudere..." _ || true
        exit 1
    fi
    echo "Primo avvio: preparo l'ambiente (serve internet, ci vuole circa un minuto)..."
    "$PY" -m venv .venv
fi

# (Re)installa le librerie solo se requirements.txt è cambiato dall'ultima volta.
if ! cmp -s requirements.txt .venv/.requirements-installate 2>/dev/null; then
    .venv/bin/python -m pip install --upgrade pip >/dev/null
    .venv/bin/python -m pip install -r requirements.txt
    cp requirements.txt .venv/.requirements-installate
fi

exec .venv/bin/python main.py "$@"
