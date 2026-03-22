#!/bin/bash

NETUID=${NETUID:-1}
WALLET_NAME=${WALLET_NAME:-default}
HOTKEY_NAME=${HOTKEY_NAME:-default}
DOMAIN=${DOMAIN:-general}
MODEL_PATH=${MODEL_PATH:-""}
PORT=${PORT:-8092}

cd "$(dirname "$0")/.."

CMD="python -m neurons.expert --netuid $NETUID --wallet.name $WALLET_NAME --wallet.hotkey $HOTKEY_NAME --domain $DOMAIN --port $PORT"

if [ -n "$MODEL_PATH" ]; then
    CMD="$CMD --model-path $MODEL_PATH"
fi

eval $CMD
