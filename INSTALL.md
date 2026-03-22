# ClubNet Installation Guide

## System Requirements

- **Python**: 3.10 or higher
- **OS**: Linux, macOS, Windows
- **RAM**: 4GB minimum (8GB recommended)
- **Disk**: 10GB free space
- **Network**: Internet connection for Bittensor

## Prerequisites

### 1. Install Python

Download Python 3.10+ from [python.org](https://www.python.org/downloads/)

Verify installation:
```bash
python --version
```

### 2. Install Git

```bash
# Linux/macOS
sudo apt install git  # Debian/Ubuntu
brew install git      # macOS

# Windows: Download from https://git-scm.com/download/win
```

## Installation Steps

### 1. Clone the Repository

```bash
git clone <repository-url>
cd clubnet
```

### 2. Create Virtual Environment

```bash
# Create environment
python -m venv venv

# Activate (Linux/macOS)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate
```

### 3. Install Bittensor SDK

```bash
pip install bittensor
```

For detailed Bittensor installation, see: https://github.com/opentensor/bittensor

### 4. Install ClubNet Dependencies

```bash
pip install -r requirements.txt
```

### 5. Create Bittensor Wallet

```bash
# Create coldkey (master key)
btcli wallet new_coldkey --wallet.name clubnet

# Create hotkey (operational key)
btcli wallet new_hotkey --wallet.name clubnet --wallet.hotkey default

# List wallets
btcli wallet list
```

### 6. Register on Subnet

```bash
# Register on existing subnet (e.g., subnet 1)
btcli subnet register --wallet.name clubnet --wallet.hotkey default --netuid 1

# Create new subnet (requires TAO)
btcli subnet create --wallet.name clubnet
```

## Running Nodes

### Agent Node (Edge/Miner)

```bash
python -m neurons.miner --netuid 1 --wallet.name clubnet --wallet.hotkey default
```

Or use the setup script:
```bash
export NETUID=1
export WALLET_NAME=clubnet
export HOTKEY_NAME=default
bash scripts/setup_miner.sh
bash scripts/run_miner.sh
```

### Expert Node

```bash
# Medical expert
python -m neurons.expert --netuid 1 --wallet.name clubnet --wallet.hotkey default --domain medical

# Industrial expert
python -m neurons.expert --netuid 1 --wallet.name clubnet --wallet.hotkey default --domain industrial

# Agricultural expert
python -m neurons.expert --netuid 1 --wallet.name clubnet --wallet.hotkey default --domain agricultural
```

Or use the setup script:
```bash
export NETUID=1
export WALLET_NAME=clubnet
export DOMAIN=medical
bash scripts/setup_expert.sh
bash scripts/run_expert.sh
```

### Validator Node

```bash
python -m neurons.validator --netuid 1 --wallet.name clubnet --wallet.hotkey default
```

Or use the setup script:
```bash
export NETUID=1
export WALLET_NAME=clubnet
bash scripts/setup_validator.sh
bash scripts/run_validator.sh
```

## Configuration

Edit `config.yaml` for custom settings:

```yaml
network:
  subnet_uid: 1
  chain_endpoint: "wss://entrypoint-finney.opentensor.ai:443"

gossip:
  fanout: 3
  interval: 2.0
  staleness: 30

sensors:
  poll_interval: 1.0
  buffer_size: 100

agents:
  decision_threshold: 0.75
  expert_consultation_enabled: true

expert:
  domain: "general"

tokenomics:
  token_name: "XNET"
```

## Admin Console

Run the admin console for network management:

```bash
python admin_console.py
```

Default credentials:
- Username: `root`, Password: `root`
- Username: `admin`, Password: `admin`
- Username: `observer`, Password: `observer`

## GPU Support (Optional)

For ML inference acceleration:

```bash
# Install PyTorch with CUDA
pip install torch --index-url https://download.pytorch.org/whl/cu118

# Verify GPU
python -c "import torch; print(torch.cuda.is_available())"
```

## Troubleshooting

### Wallet Not Found
```bash
btcli wallet list
```

### Registration Failed
- Ensure you have enough TAO for registration
- Check network connectivity
- Verify subnet UID exists

### Import Errors
```bash
pip install -r requirements.txt --force-reinstall
```

### Bittensor Connection Issues
```bash
# Check network
btcli subnets list

# Use different endpoint
export SUBTENSOR_NETWORK=finney
```

## Uninstall

```bash
# Deactivate virtual environment
deactivate

# Remove directory
cd ..
rm -rf clubnet
```

## Next Steps

1. Read [INTRODUCTION.md](INTRODUCTION.md) for project overview
2. Review [SPEC.md](SPEC.md) for technical specification
3. Join the ClubNet community
