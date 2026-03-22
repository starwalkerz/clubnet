#!/bin/bash

NETUID=${NETUID:-1}
WALLET_NAME=${WALLET_NAME:-default}
HOTKEY_NAME=${HOTKEY_NAME:-default}
PORT=${PORT:-8091}

cd "$(dirname "$0")/.."

python -m neurons.miner \
    --netuid $NETUID \
    --wallet.name "$WALLET_NAME" \
    --wallet.hotkey "$HOTKEY_NAME" \
    --port $PORT
