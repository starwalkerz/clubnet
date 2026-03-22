# ClubNet Introduction

**Decentralized IoT Intelligence for the Bittensor Network**

---

## What is ClubNet?

ClubNet is a decentralized communication protocol for edge IoT nodes that combines:

1. **Gossip-based state propagation** for peer-to-peer coordination
2. **AI agents** that autonomously manage edge nodes
3. **Domain expert nodes** that provide specialized analysis
4. **Human oversight** with role-based administration
5. **Token economics** rewarding network participation

---

## Why ClubNet?

Traditional IoT networks suffer from:
- Centralized control points
- Limited AI capabilities at the edge
- Lack of specialized domain knowledge
- No incentive for network participation
- Manual monitoring requirements

ClubNet solves these by:
- Decentralized architecture on Bittensor
- Local AI inference on edge nodes
- Expert nodes for specialized domains
- XNET token rewards for contributors
- Automated anomaly detection

---

## How It Works

### Agent Nodes
Agent nodes run on edge devices (Raspberry Pi, industrial controllers, etc.) and:
- Collect sensor data locally
- Run AI inference on raw data
- Coordinate with peers via gossip
- Consult expert nodes when needed
- Earn XNET for valuable contributions

### Expert Nodes
Expert nodes are specialized AI services that:
- Focus on specific domains (medical, industrial, agricultural)
- Receive data from agent nodes
- Provide deep analysis and recommendations
- Detect anomalies with domain knowledge
- Trigger human intervention when necessary
- Earn XNET for valuable insights

### Human Administrators
Administrators maintain oversight through:
- Role-based access (Root, Administrator, Observer)
- Real-time dashboards and summaries
- Intervention capabilities when needed
- Raw data access (Root only)
- Audit trails of all actions

---

## The XNET Token

XNET (Expert Net) powers the ClubNet economy:

| Recipient | Share | Purpose |
|-----------|-------|---------|
| Experts | 40% | Consultation, anomaly detection |
| Agents | 30% | Data contribution, coordination |
| Validators | 20% | Network validation |
| Treasury | 10% | Transaction fees |

### Earning XNET

**Agent Nodes Earn By:**
- Supplying high-quality sensor data
- Participating in network consensus
- Successfully coordinating with peers
- Detecting and reporting anomalies

**Expert Nodes Earn By:**
- Providing valuable consultations
- Detecting anomalies accurately
- Responding quickly to requests
- Triggering necessary interventions

---

## Expert Domains

| Domain | Applications | Example Alerts |
|--------|--------------|----------------|
| Medical | Health monitoring | Critical heart rate |
| Industrial | Equipment monitoring | Bearing failure predicted |
| Agricultural | Crop management | Soil moisture critical |
| Environmental | Air/water quality | Toxic gas detected |
| Energy | Grid management | Voltage anomaly |
| Security | Physical monitoring | Unauthorized access |

---

## Human-in-the-Loop

ClubNet includes automated and manual intervention:

### Automatic Triggers
- 3+ critical anomalies
- >200% deviation from thresholds
- Expert confidence < 60%
- Simultaneous multi-sensor alerts

### Manual Override
- Admins can intervene anytime
- Root can access raw data
- All actions are logged
- Complete audit trail

---

## Getting Started

### Quick Start
```bash
# Install
pip install -r requirements.txt

# Create wallet
btcli wallet create --wallet.name clubnet

# Run agent node
python -m neurons.miner --netuid 1

# Run expert node
python -m neurons.expert --netuid 1 --domain medical
```

### Configuration
Edit `config.yaml` or use environment variables:
```yaml
network:
  subnet_uid: 1
agents:
  expert_consultation_enabled: true
  decision_threshold: 0.75
expert:
  domain: "medical"
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    BITTENSOR NETWORK                     │
│                                                         │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐               │
│  │  Root   │  │  Admin  │  │Observer │               │
│  │ Treasury│  │         │  │         │               │
│  └────┬────┘  └────┬────┘  └────┬────┘               │
│       │             │             │                     │
│       └─────────────┼─────────────┘                     │
│                     ▼                                   │
│  ┌─────────────────────────────────────────────────┐  │
│  │              ClubNet Subnet                       │  │
│  │                                                   │  │
│  │  ┌─────────────────────────────────────────┐   │  │
│  │  │         Expert Nodes (40%)              │   │  │
│  │  │  [Medical] [Industrial] [Agricultural]  │   │  │
│  │  └─────────────────────────────────────────┘   │  │
│  │                      │                          │  │
│  │  ┌─────────────────────────────────────────┐   │  │
│  │  │         Agent Nodes (30%)               │   │  │
│  │  │     [Edge A] [Edge B] [Edge C]         │   │  │
│  │  │     [Sensors] [AI] [Gossip]            │   │  │
│  │  └─────────────────────────────────────────┘   │  │
│  │                                                   │  │
│  └─────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

## Key Features

- **Decentralized**: No single point of control
- **Autonomous**: AI agents make decisions locally
- **Specialized**: Expert nodes for domain knowledge
- **Incentivized**: XNET rewards for participation
- **Oversight**: Human administrators maintain control
- **Compatible**: Works with OpenClaw AI agents

---

## Resources

- [README.md](README.md) - Overview and quick start
- [SPEC.md](SPEC.md) - Technical specification
- [INSTALL.md](INSTALL.md) - Detailed installation
- [Bittensor SDK](https://github.com/opentensor/bittensor) - Network SDK

---

## License

MIT License

---

## Contributing

Contributions welcome! Please read the SPEC.md for technical details.
