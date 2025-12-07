#!/usr/bin/env bash
set -euo pipefail
rm -rf data/encrypted_messages/* data/tokens/* || true
echo "Cleared encrypted messages and tokens."
