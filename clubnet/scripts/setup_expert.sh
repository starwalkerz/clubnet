#!/bin/bash
set -e

echo "============================================"
echo " ClubNet Expert Node Setup"
echo "============================================"

NETUID=${NETUID:-1}
WALLET_NAME=${WALLET_NAME:-default}
HOTKEY_NAME=${HOTKEY_NAME:-default}
DOMAIN=${DOMAIN:-general}
CHAIN_ENDPOINT=${CHAIN_ENDPOINT:-""}
MODEL_PATH=${MODEL_PATH:-""}

echo "Configuration:"
echo "  NetUID: $NETUID"
echo "  Wallet: $WALLET_NAME"
echo "  Hotkey: $HOTKEY_NAME"
echo "  Domain: $DOMAIN"

echo ""
echo "Step 1: Creating wallet if needed..."
python -m bittensor.wallet --wallet.name "$WALLET_NAME" --wallet.hotkey "$HOTKEY_NAME" --create

echo ""
echo "Step 2: Registering as expert node on subnet $NETUID..."
python -m bittensor.wallet --wallet.name "$WALLET_NAME" --wallet.hotkey "$HOTKEY_NAME" --subtensor.chain_endpoint "$CHAIN_ENDPOINT" --register --netuid "$NETUID"

echo ""
echo "Setup complete! Run the following to start expert node:"
CMD="python -m neurons.expert --netuid $NETUID --wallet.name $WALLET_NAME --wallet.hotkey $HOTKEY_NAME --domain $DOMAIN"
if [ -n "$MODEL_PATH" ]; then
    CMD="$CMD --model-path $MODEL_PATH"
fi
echo "  $CMD"
