# ClubNet

**IoT Communication Protocol for Edge AI Agents on the Bittensor Network**

A decentralized protocol enabling edge IoT nodes to coordinate via Bittensor network using gossip-based state propagation. AI agents govern edge nodes autonomously while domain-specific expert nodes provide specialized analysis. Human administrators maintain oversight through a role-based system with human-in-the-loop intervention.

---

## Key Features

- **Gossip Protocol**: Epidemic state propagation between edge nodes
- **AI Agents**: Autonomous decision-making based on sensor data
- **Domain Expert Nodes**: Specialized AI for medical, industrial, agricultural domains
- **Expert Consultation**: Agent nodes can consult experts for specialized analysis
- **Human-in-the-Loop**: Automatic and manual intervention triggers
- **Bittensor Integration**: Connect to the Bittensor subnet
- **XNET Token**: Built-in token economics rewarding all node types
- **Role-Based Admin**: Root, Administrator, and Observer roles
- **Sensor Hub**: Support for multiple IoT sensor types
- **Console UI**: Interactive admin console for managing agents
- **OpenClaw Compatible**: Run OpenClaw AI agents on ClubNet nodes

---

## Node Types

### Agent Nodes
Edge nodes with AI agents that:
- Collect sensor data
- Run inference on sensor data
- Consult expert nodes for domain-specific insights
- Participate in gossip protocol
- Earn XNET for data contribution

### Expert Nodes
Domain-specific AI specialists in:
- **Medical** - Healthcare monitoring, vital signs
- **Industrial** - Manufacturing, equipment health
- **Agricultural** - Farming, crop monitoring
- **Environmental** - Air quality, pollution
- **Energy** - Power grid, consumption
- **Security** - Physical and network security
- **General** - Default domain

Experts provide:
- Sensor data analysis
- Anomaly detection
- Recommendations
- Human intervention triggers
- Earn XNET for valuable insights

### Validator Nodes
Evaluate miner/expert performance and set weights based on:
- Data quality
- Response time
- Analysis accuracy
- Network contribution

---

## Token Economics: XNET

**XNET (Expert Net)** is the native token powering the ClubNet economy.

| Node Type | Share | Rewards |
|-----------|-------|---------|
| Expert Nodes | 40% | Consultation fees, anomaly detection |
| Agent Nodes | 30% | Data contribution, coordination |
| Validators | 20% | Validation services |
| Treasury | 10% | Transaction fees (Root wallet) |

### Reward Factors
- Consultation value
- Anomaly detection accuracy
- Response time
- Data quality score
- Human intervention triggered

---

## Quick Start

### 1. Install Dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Install Bittensor SDK
pip install bittensor

# Install ClubNet
pip install -r requirements.txt
```

### 2. Create Wallet

```bash
btcli wallet new_coldkey --wallet.name clubnet
btcli wallet new_hotkey --wallet.name clubnet --wallet.hotkey default
```

### 3. Run a Node

**Agent Node (Miner):**
```bash
python -m neurons.miner --netuid 1 --wallet.name clubnet
```

**Expert Node:**
```bash
python -m neurons.expert --netuid 1 --wallet.name clubnet --domain medical
```

**Validator:**
```bash
python -m neurons.validator --netuid 1 --wallet.name clubnet
```

### 4. Admin Console

```bash
python admin_console.py
```

---

## Expert Consultation Flow

```
┌─────────────┐     Data/Logs      ┌─────────────┐
│  Agent      │ ──────────────────▶│   Expert    │
│  Node       │◀────────────────── │   Node      │
│             │     Insights        │   (Medical, │
└─────────────┘                     │  Industrial)│
                                   └─────────────┘
                                         │
                                         ▼
                                   ┌─────────────┐
                                   │  Anomaly?   │
                                   └─────────────┘
                                         │
                    ┌────────────────────┼────────────────────┐
                    ▼                    ▼                    ▼
            ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
            │   Return     │    │   Trigger    │    │   Admin      │
            │   Insights   │    │  Intervention│    │   Summary    │
            └──────────────┘    └──────────────┘    └──────────────┘
```

---

## Human Intervention

### Automatic Triggers
- 3+ critical anomalies detected
- Anomaly deviation > 200%
- Expert confidence < 60%
- Multiple simultaneous alerts

### Manual Override
Administrators can:
- Initiate intervention at any time
- View raw data (Root only)
- Resolve pending interventions
- Track intervention history

---

## Configuration

```yaml
network:
  subnet_uid: 1
  chain_endpoint: "wss://entrypoint-finney.opentensor.ai:443"
  hotkey: "default"
  coldkey: "clubnet"

gossip:
  fanout: 3
  interval: 2.0
  staleness: 30
  max_peers: 10

sensors:
  poll_interval: 1.0
  buffer_size: 100

agents:
  decision_threshold: 0.75
  expert_consultation_enabled: true
  auto_intervention_threshold: 3

expert:
  domain: "general"
  model_path: null

tokenomics:
  token_name: "XNET"
  base_reward: 1.0
  anomaly_bonus: 0.5
  intervention_bonus: 1.0

logging:
  level: "INFO"
  transmit_to_admin: true
```

---

## Project Structure

```
clubnet/
├── main.py                    # Edge node entry
├── admin_console.py           # Admin UI
├── neurons/                   # Bittensor subnet
│   ├── miner.py              # Agent nodes
│   ├── expert.py             # Expert nodes
│   └── validator.py          # Validators
├── agents/
│   ├── base.py
│   ├── expert.py             # DomainExpertAgent
│   └── inference.py
├── economy/
│   └── tokenomics.py         # XNET economics
├── admin/
│   ├── roles.py
│   ├── commands.py
│   └── expert_coordinator.py # Intervention system
├── sensors/                   # IoT handlers
├── protocol/                  # Gossip messaging
├── openclaw/                  # OpenClaw bridge
├── scripts/                   # Setup/run scripts
└── utils/
```

---

## Supported Domains

| Domain | Use Case | Example Sensors |
|--------|----------|----------------|
| medical | Health monitoring | Heart rate, SpO2, BP |
| industrial | Manufacturing | Temperature, vibration |
| agricultural | Farming | Soil moisture, temperature |
| environmental | Air quality | PM2.5, UV, noise |
| energy | Power grid | Voltage, current |
| security | Monitoring | Motion, access |
| general | Default | Any standard sensor |

---

## Admin Permissions

| Permission | Root | Admin | Observer |
|------------|:----:|:-----:|:--------:|
| Manage roles | ✓ | | |
| Manage fees | ✓ | | |
| View raw data | ✓ | | |
| Manage interventions | ✓ | ✓ | |
| Expert coordination | ✓ | ✓ | |
| Execute commands | ✓ | ✓ | |
| View expert insights | ✓ | ✓ | ✓ |
| View logs/state | ✓ | ✓ | ✓ |

---

## License

MIT License

---

## Documentation

- [SPEC.md](SPEC.md) - Full protocol specification
- [INSTALL.md](INSTALL.md) - Detailed installation guide
- [INTRODUCTION.md](INTRODUCTION.md) - Project summary
