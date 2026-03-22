#!/bin/bash
set -e

echo "============================================"
echo " ClubNet Validator Setup"
echo "============================================"

NETUID=${NETUID:-1}
WALLET_NAME=${WALLET_NAME:-default}
HOTKEY_NAME=${HOTKEY_NAME:-default}
CHAIN_ENDPOINT=${CHAIN_ENDPOINT:-""}

echo "Configuration:"
echo "  NetUID: $NETUID"
echo "  Wallet: $WALLET_NAME"
echo "  Hotkey: $HOTKEY_NAME"

echo ""
echo "Step 1: Creating wallet if needed..."
python -m bittensor.wallet --wallet.name "$WALLET_NAME" --wallet.hotkey "$HOTKEY_NAME" --create

echo ""
echo "Step 2: Registering as validator on subnet $NETUID..."
python -m bittensor.wallet --wallet.name "$WALLET_NAME" --wallet.hotkey "$HOTKEY_NAME" --subtensor.chain_endpoint "$CHAIN_ENDPOINT" --register --netuid "$NETUID" --validator"

echo ""
echo "Setup complete! Run the following to start validating:"
echo "  python -m neurons.validator --netuid $NETUID --wallet.name $WALLET_NAME --wallet.hotkey $HOTKEY_NAME"
