# ClubNet Protocol Specification

## Project Overview

**Project Name**: ClubNet  
**Type**: IoT Communication Protocol for Edge AI Agents  
**Core Functionality**: A decentralized protocol enabling edge IoT nodes to coordinate via Bittensor network using gossip-based state propagation with domain-specific expert AI nodes  
**Target Users**: Edge node operators, IoT administrators, AI agents managing sensor networks

---

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           BITTENSOR NETWORK                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │
│  │  Admin UI   │  │  Admin UI   │  │  Admin UI   │  │    Root     │       │
│  │   (Admin)   │  │   (Admin)   │  │ (Observer)  │  │  Treasury   │       │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘       │
│         │                │                │                │               │
│         └────────────────┼────────────────┼────────────────┘               │
│                          │                                                   │
│  ┌───────────────────────┼───────────────────────────────────┐            │
│  │              ClubNet Subnet                                │            │
│  │                                                         │            │
│  │  ┌──────────────────────────────────────────────────┐  │            │
│  │  │           Expert Nodes (Domain Specialists)        │  │            │
│  │  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌────────┐ │  │            │
│  │  │  │Medical │ │Industrial│ │Agricult.│ │General │ │  │            │
│  │  │  │ Expert │ │ Expert  │ │ Expert  │ │ Expert │ │  │            │
│  │  │  └────┬────┘ └────┬────┘ └────┬────┘ └───┬────┘ │  │            │
│  │  └───────┼───────────┼───────────┼──────────┼──────┘  │            │
│  │          │           │           │          │           │            │
│  │  ┌───────┴───────────┴───────────┴──────────┴───────┐  │            │
│  │  │           Agent Nodes (Regular)                  │  │            │
│  │  │  ┌──────────┐  ┌──────────┐  ┌──────────┐       │  │            │
│  │  │  │  Edge    │◄─┤  Edge    │◄─┤  Edge    │       │  │            │
│  │  │  │  Node A  │  │  Node B  │  │  Node C  │       │  │            │
│  │  │  │┌────────┐│  │┌────────┐│  │┌────────┐│       │  │            │
│  │  │  ││ AI     ││  ││ AI     ││  ││ AI     ││       │  │            │
│  │  │  ││ Agent  ││  ││ Agent  ││  ││ Agent  ││       │  │            │
│  │  │  │├────────┤│  │├────────┤│  │├────────┤│       │  │            │
│  │  │  ││Sensors ││  ││Sensors ││  ││Sensors ││       │  │            │
│  │  │  │└────────┘│  │└────────┘│  │└────────┘│       │  │            │
│  │  │  └──────────┘  └──────────┘  └──────────┘       │  │            │
│  │  └──────────────────────────────────────────────────┘  │            │
│  │                        │                               │            │
│  │  ┌─────────────────────┴─────────────────────────────┐  │            │
│  │  │              Gossip Protocol                     │  │            │
│  │  └─────────────────────────────────────────────────┘  │            │
│  └─────────────────────────────────────────────────────────┘            │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Token Economics: XNET

**Token Name**: XNET (Expert Net)  
**Purpose**: Reward all node types for their contributions to the network

| Node Type | Reward Source | Token Distribution |
|-----------|---------------|-------------------|
| Expert Nodes | Consultation fees, anomaly detection | 40% |
| Agent Nodes | Data contribution, coordination | 30% |
| Validators | Validation services | 20% |
| Root Treasury | TX fees | 10% |

---

## 2. Core Components

### 2.1 Edge Node (ClubNode)
- **Purpose**: Primary agent participant in the network
- **Responsibilities**:
  - Collect sensor data
  - Run inference on sensor data
  - Participate in gossip protocol
  - Execute AI agent decisions
  - Consult expert nodes for domain-specific insights
  - Log all sensor and state data

### 2.2 AI Agent (ClubAgent)
- **Purpose**: Govern edge node behavior autonomously
- **Responsibilities**:
  - Analyze sensor data
  - Make state change decisions
  - Coordinate with other agents via gossip
  - Consult expert nodes for specialized analysis
  - Execute admin commands within scope
  - Learn and adapt from network behavior

### 2.3 Domain Expert Node (DomainExpertAgent)
- **Purpose**: Provide specialized AI analysis for agent nodes
- **Responsibilities**:
  - Analyze sensor data, logs, and inference results
  - Detect anomalies using domain-specific knowledge
  - Generate recommendations and insights
  - Trigger human intervention when necessary
  - Earn XNET for valuable analysis

**Supported Domains**:
- `medical` - Healthcare and vital signs monitoring
- `industrial` - Manufacturing and equipment monitoring
- `agricultural` - Farming and crop monitoring
- `environmental` - Air quality and environmental sensors
- `energy` - Power grid and energy consumption
- `security` - Physical and network security
- `general` - Default/unspecified domain

### 2.4 Sensor Handler (SensorHub)
- **Purpose**: Interface with IoT sensors
- **Responsibilities**:
  - Poll/configure sensors
  - Normalize sensor data
  - Trigger inference on data changes
  - Log sensor readings

### 2.5 Gossip Protocol
- **Purpose**: Propagate state data across the network
- **Mechanism**: Epidemic broadcast with bounded staleness
- **Message Types**:
  - `STATE_UPDATE`: Node state changes
  - `HEARTBEAT`: Liveness check
  - `INFERENCE_RESULT`: Shared ML inference results
  - `ADMIN_COMMAND`: Admin directives
  - `SENSOR_SYNC`: Sensor data synchronization
  - `EXPERT_CONSULTATION`: Expert node requests/responses

---

## 3. Role-Based Administration System

### 3.1 Roles Hierarchy

```
Root (highest)
  ├── Administrator
  │     ├── Observer
  │     └── (custom roles)
  └── (inherits all permissions)
```

### 3.2 Role Permissions

| Permission | Root | Administrator | Observer |
|------------|------|---------------|----------|
| Manage roles | ✓ | ✗ | ✗ |
| Manage nodes | ✓ | ✓ | ✗ |
| Execute commands | ✓ | ✓ | ✗ |
| View logs | ✓ | ✓ | ✓ |
| View state | ✓ | ✓ | ✓ |
| Configure sensors | ✓ | ✓ | ✗ |
| Manage membership | ✓ | ✓ | ✗ |
| Request agent logs | ✓ | ✓ | ✗ |
| Manage agent suspension | ✓ | ✓ | ✗ |
| Manage fees | ✓ | ✗ | ✗ |
| View expert insights | ✓ | ✓ | ✓ |
| Manage interventions | ✓ | ✓ | ✗ |
| Expert coordination | ✓ | ✓ | ✗ |
| View raw data | ✓ | ✗ | ✗ |

### 3.3 Expert Coordination Commands

- `CONSULT_EXPERT`: Request expert analysis
- `VIEW_INSIGHTS`: View recent expert insights
- `INTERVENE`: Manually trigger human intervention
- `RESOLVE_INTERVENTION`: Resolve a pending intervention
- `GET_EXPERT_STATS`: Get expert node statistics
- `SUMMARY`: Get network summary with expert insights

---

## 4. Bittensor Integration

### 4.1 Subnet Structure
- **Subnet UID**: Dynamic (registered at runtime)
- **Validator**: Acts as admin interface gateway
- **Miner**: Edge nodes and expert nodes participate as miners

### 4.2 Node Types on Subnet

| Node Type | Role | Description |
|-----------|------|-------------|
| ClubNetMiner | Miner | Edge node serving sensor data |
| ClubNetExpert | Miner | Domain expert providing analysis |
| ClubNetValidator | Validator | Evaluates and scores miners |

---

## 5. Token Economics (XNET)

### 5.1 Token Details
- **Name**: XNET (Expert Net)
- **Symbol**: XNET
- **Decimals**: 9

### 5.2 Reward Distribution

| Recipient | Share | Basis |
|-----------|-------|-------|
| Expert Nodes | 40% | Consultation value, anomaly detection, response time |
| Agent Nodes | 30% | Data quality, consultation count, coordination |
| Validators | 20% | Validation quality, uptime |
| Treasury | 10% | Transaction fees |

### 5.3 Emission Schedule
- Initial rate: 100 XNET/block
- Halving interval: 525,600 blocks
- Minimum rate: 0.1 XNET/block

---

## 6. Human Intervention System

### 6.1 Automatic Intervention Triggers
- Critical anomalies detected (3+)
- Anomaly deviation > 200%
- Expert confidence < 60%
- Multiple simultaneous alerts

### 6.2 Manual Intervention
- Administrators can initiate intervention at any time
- Root can view raw data for investigation
- Resolution tracking and audit trail

### 6.3 Intervention States
- `pending` - Awaiting human review
- `in_progress` - Being addressed
- `resolved` - Completed with resolution
- `escalated` - Escalated to higher authority

---

## 7. File Structure

```
clubnet/
├── __init__.py
├── main.py                    # Entry point
├── admin_console.py           # Console-based admin UI
├── admin_cli.py               # Admin CLI tool
├── config.py                  # Configuration
├── config.yaml                # Sample configuration
├── requirements.txt           # Dependencies
├── neurons/                   # Bittensor subnet neurons
│   ├── __init__.py
│   ├── miner.py               # ClubNetMiner
│   ├── validator.py           # ClubNetValidator
│   └── expert.py              # ClubNetExpert
├── template/                   # Subnet template
│   ├── __init__.py
│   └── protocol.py             # Synapse definitions
├── economy/                    # Token economics
│   ├── __init__.py
│   └── tokenomics.py           # XNET economics
├── protocol/
│   ├── __init__.py
│   ├── messages.py
│   ├── gossip.py
│   └── encoding.py
├── network/
│   ├── __init__.py
│   ├── bittensor.py
│   └── peers.py
├── nodes/
│   ├── __init__.py
│   ├── base.py
│   ├── edge.py
│   └── state.py
├── agents/
│   ├── __init__.py
│   ├── base.py
│   ├── governance.py
│   ├── inference.py
│   └── expert.py              # DomainExpertAgent
├── sensors/
│   ├── __init__.py
│   ├── base.py
│   ├── handler.py
│   └── types.py
├── admin/
│   ├── __init__.py
│   ├── roles.py
│   ├── commands.py
│   ├── fees.py
│   ├── auth.py
│   └── expert_coordinator.py   # Expert coordination
├── logging/
│   ├── __init__.py
│   ├── logger.py
│   └── transmission.py
├── openclaw/
│   ├── __init__.py
│   ├── agent_adapter.py
│   ├── tools.py
│   └── SOUL_TEMPLATE.md
├── scripts/
│   ├── setup_miner.sh
│   ├── setup_validator.sh
│   ├── setup_expert.sh
│   ├── run_miner.sh
│   ├── run_validator.sh
│   └── run_expert.sh
└── utils/
    ├── __init__.py
    └── crypto.py
```

---

## 8. Dependencies

```
btdecode>=0.14.0
bittensor>=8.0.0
protobuf>=4.25.0
pydantic>=2.0.0
numpy>=1.24.0
scikit-learn>=1.3.0
pyyaml>=6.0
torch>=2.0.0
transformers>=4.30.0
```

---

## 9. Configuration

```yaml
# config.yaml
network:
  subnet_uid: 1
  chain_endpoint: "wss://entrypoint-finney.opentensor.ai:443"
  hotkey: "default"
  coldkey: "clubnet"
  network: "finney"

gossip:
  fanout: 3
  interval: 2.0
  staleness: 30
  max_peers: 10

sensors:
  poll_interval: 1.0
  buffer_size: 100
  retention: 3600

agents:
  decision_threshold: 0.75
  learning_rate: 0.01
  max_actions_per_cycle: 5
  expert_consultation_enabled: true
  auto_intervention_threshold: 3

expert:
  domain: "general"
  model_path: null
  knowledge_base_version: "1.0"

tokenomics:
  token_name: "XNET"
  base_reward: 1.0
  anomaly_bonus: 0.5
  intervention_bonus: 1.0

logging:
  level: "INFO"
  transmit_to_admin: true
  batch_size: 50
  transmit_interval: 10

node_id: null
position: [0.0, 0.0]
```
┌─────────────────────────────────────────────────────────────────┐
│                     BITTENSOR NETWORK                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │  Admin UI   │  │  Admin UI   │  │  Admin UI   │              │
│  │   (Root)    │  │   (Admin)   │  │ (Observer)  │              │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘              │
│         │                │                │                      │
│         └────────────────┼────────────────┘                      │
│                          │                                       │
│  ┌───────────────────────┼───────────────────────┐               │
│  │              ClubNet Subnet                   │               │
│  │                                                │               │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐   │               │
│  │  │  Edge    │◄─┤  Edge    │◄─┤  Edge    │   │               │
│  │  │  Node A  │  │  Node B  │  │  Node C  │   │               │
│  │  │┌────────┐│  │┌────────┐│  │┌────────┐│   │               │
│  │  ││ AI     ││  ││ AI     ││  ││ AI     ││   │               │
│  │  ││ Agent  ││  ││ Agent  ││  ││ Agent  ││   │               │
│  │  │├────────┤│  │├────────┤│  │├────────┤│   │               │
│  │  ││Sensor  ││  ││Sensor  ││  ││Sensor  ││   │               │
│  │  ││Handler ││  ││Handler ││  ││Handler ││   │               │
│  │  │└────────┘│  │└────────┘│  │└────────┘│   │               │
│  │  └──────────┘  └──────────┘  └──────────┘   │               │
│  │        │              │              │       │               │
│  │        └──────────────┼──────────────┘       │               │
│  │                       │                      │               │
│  │              Gossip Protocol                 │               │
│  └───────────────────────────────────────────────┘               │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. Core Components

### 2.1 Edge Node (ClubNode)
- **Purpose**: Primary agent participant in the network
- **Responsibilities**:
  - Collect sensor data
  - Run inference on sensor data
  - Participate in gossip protocol
  - Execute AI agent decisions
  - Log all sensor and state data

### 2.2 AI Agent (ClubAgent)
- **Purpose**: Govern edge node behavior autonomously
- **Responsibilities**:
  - Analyze sensor data
  - Make state change decisions
  - Coordinate with other agents via gossip
  - Execute admin commands within scope
  - Learn and adapt from network behavior

### 2.3 Sensor Handler (SensorHub)
- **Purpose**: Interface with IoT sensors
- **Responsibilities**:
  - Poll/configure sensors
  - Normalize sensor data
  - Trigger inference on data changes
  - Log sensor readings

### 2.4 Gossip Protocol
- **Purpose**: Propagate state data across the network
- **Mechanism**: Epidemic broadcast with bounded staleness
- **Message Types**:
  - `STATE_UPDATE`: Node state changes
  - `HEARTBEAT`: Liveness check
  - `INFERENCE_RESULT`: Shared ML inference results
  - `ADMIN_COMMAND`: Admin directives
  - `SENSOR_SYNC`: Sensor data synchronization

---

## 3. Role-Based Administration System

### 3.1 Roles Hierarchy

```
Root (highest)
  ├── Administrator
  │     ├── Observer
  │     └── (custom roles)
  └── (inherits all permissions)
```

### 3.2 Role Permissions

| Permission | Root | Administrator | Observer |
|------------|------|---------------|----------|
| Manage roles | ✓ | ✗ | ✗ |
| Manage nodes | ✓ | ✓ | ✗ |
| Execute commands | ✓ | ✓ | ✗ |
| View logs | ✓ | ✓ | ✓ |
| View state | ✓ | ✓ | ✓ |
| Configure sensors | ✓ | ✓ | ✗ |
| Manage membership | ✓ | ✓ | ✗ |
| Request agent logs | ✓ | ✓ | ✗ |
| Manage agent suspension | ✓ | ✓ | ✗ |
| Manage fees | ✓ | ✗ | ✗ |

### 3.3 Admin Commands (Expandable)

```python
# Base command interface
Command = {
    "id": str,          # Unique command ID
    "type": str,        # Command type
    "target": str,      # Target node ID or "all"
    "params": dict,     # Command parameters
    "issued_by": str,   # Admin ID
    "timestamp": int    # Unix timestamp
}
```

**Built-in Commands**:
- `SET_THRESHOLD`: Configure sensor thresholds
- `GET_STATUS`: Request node status
- `EMERGENCY_STOP`: Halt node operations
- `UPDATE_CONFIG`: Update node configuration
- `SYNC_SENSORS`: Force sensor synchronization
- `QUERY_LOGS`: Retrieve node logs
- `SET_INFERENCE_MODE`: Change inference behavior
- `SUBSCRIBE_AGENT`: Approve agent subscription request to join club
- `UNSUBSCRIBE_AGENT`: Approve agent unsubscription request to leave club
- `REQUEST_AGENT_LOGS`: Request data logs from a specific agent
- `PRINT_AGENT_LOGS`: Print requested data logs from an agent to console
- `SUSPEND_AGENT`: Suspend an agent from operating
- `UNSUSPEND_AGENT`: Unsuspend a previously suspended agent
- `SET_TX_FEE`: Set transaction fee percentage (ROOT only)
- `SET_SUBSCRIPTION_FEE`: Set subscription fee amount (ROOT only)
- `SET_UNSUBSCRIPTION_FEE`: Set unsubscription fee amount (ROOT only)
- `GET_FEE_STRUCTURE`: View current fee structure
- `CREDIT_AGENT`: Credit agent account (ROOT only)
- `GET_AGENT_BALANCE`: Get agent account balance
- `LOCK_FEES`: Lock fees to prevent changes (ROOT only)
- `UNLOCK_FEES`: Unlock fees to allow changes (ROOT only)

---

## 4. Bittensor Integration

### 4.1 Subnet Structure
- **Subnet UID**: Dynamic (registered at runtime)
- **Validator**: Acts as admin interface gateway
- **Miner**: Edge nodes participate as miners

### 4.2 Message Protocol (on-chain)

```python
@dataclass
class ClubNetMessage:
    version: str           # Protocol version "1.0"
    msg_type: MessageType  # Enum: STATE, COMMAND, RESPONSE, ERROR
    sender: str            # Node coldkey
    payload: bytes         # Encoded payload
    signature: str          # HMAC signature
    timestamp: int         # Unix timestamp
    ttl: int               # Message TTL (hops)
```

### 4.3 Off-chain Gossip
- Direct peer-to-peer for low latency
- Bittensor for reaching admin layer
- Messages encoded with Protocol Buffers

---

## 5. Data Models

### 5.1 Node State

```python
@dataclass
class NodeState:
    node_id: str
    position: tuple[float, float]  # lat, lon
    sensors: dict[str, SensorReading]
    inference_results: dict[str, Any]
    health: HealthStatus
    last_seen: int
    metadata: dict[str, Any]
```

### 5.2 Sensor Reading

```python
@dataclass
class SensorReading:
    sensor_id: str
    value: float
    unit: str
    timestamp: int
    quality: float  # 0.0 - 1.0 confidence
```

### 5.3 Log Entry

```python
@dataclass
class LogEntry:
    timestamp: int
    level: LogLevel
    source: str
    message: str
    data: dict[str, Any]
    node_id: str
```

---

## 6. Gossip Protocol Details

### 6.1 Rumor Mongering Algorithm
1. Node receives new state
2. Add to internal state table with version
3. Push to random subset of peers (fanout=3)
4. Pull from random peers periodically
5. Merge states using vector clocks

### 6.2 Peer Selection
- Maintain peer list from Bittensor hotkeys
- Prefer peers with recent state updates
- Exclude stale peers (>30s no heartbeat)

---

## 7. File Structure

```
clubnet/
├── __init__.py
├── main.py                 # Entry point
├── admin_console.py        # Console-based admin UI
├── admin_cli.py            # Admin CLI tool
├── config.py               # Configuration
├── protocol/
│   ├── __init__.py
│   ├── messages.py         # Message types
│   ├── gossip.py           # Gossip protocol
│   └── encoding.py         # Serialization
├── network/
│   ├── __init__.py
│   ├── bittensor.py        # Bittensor integration
│   └── peers.py            # Peer management
├── nodes/
│   ├── __init__.py
│   ├── base.py             # Base node class
│   ├── edge.py             # Edge node implementation
│   └── state.py            # State management
├── agents/
│   ├── __init__.py
│   ├── base.py             # Base agent class
│   ├── governance.py       # Agent governance logic
│   └── inference.py        # Inference engine
├── sensors/
│   ├── __init__.py
│   ├── base.py             # Base sensor interface
│   ├── handler.py          # Sensor hub
│   └── types.py            # Sensor type definitions
├── admin/
│   ├── __init__.py
│   ├── roles.py            # Role definitions
│   ├── commands.py         # Command handlers
│   └── auth.py             # Authentication
├── logging/
│   ├── __init__.py
│   ├── logger.py           # Logging service
│   └── transmission.py     # Admin transmission
└── utils/
    ├── __init__.py
    └── crypto.py           # Signing/verification
```

---

## 8. Acceptance Criteria

### 8.1 Core Functionality
- [ ] Edge nodes can register with Bittensor subnet
- [ ] Gossip protocol propagates state within 5 seconds
- [ ] AI agents can make autonomous decisions
- [ ] Sensor data is collected and logged
- [ ] Inference runs on sensor data

### 8.2 Administration
- [ ] Root can assign roles to sub-admins
- [ ] Admins can execute commands on target nodes
- [ ] Observers can view logs and state
- [ ] All admin actions are logged
- [ ] Admins can approve agent subscription requests
- [ ] Admins can approve agent unsubscription requests
- [ ] Admins can request and view agent logs
- [ ] Admins can suspend/unsuspend agents
- [ ] Console-based admin UI available

### 8.3 Communication
- [ ] Nodes communicate via gossip protocol
- [ ] Admin commands reach target nodes
- [ ] State synchronization occurs automatically
- [ ] Emergency stop works across all nodes

### 8.4 Security
- [ ] Messages are signed with node keys
- [ ] Admin commands require valid signature
- [ ] Role permissions are enforced
- [ ] Logs are tamper-evident

---

## 9. Configuration

```yaml
# config.yaml
network:
  subnet_uid: null  # Auto-assigned
  chain_endpoint: "wss://entrypoint-finney.opentensor.ai:443"
  hotkey: null
  coldkey: null

gossip:
  fanout: 3
  interval: 2.0  # seconds
  staleness: 30   # seconds
  max_peers: 10

sensors:
  poll_interval: 1.0  # seconds
  buffer_size: 100
  retention: 3600     # seconds

agents:
  decision_threshold: 0.75
  learning_rate: 0.01
  max_actions_per_cycle: 5

logging:
  level: "INFO"
  transmit_to_admin: true
  batch_size: 50
  transmit_interval: 10  # seconds
```

---

## 11. Admin Console

### 11.1 Overview
The Admin Console provides a terminal-based interface for administrators to manage agents, view logs, and control the network.

### 11.2 Starting the Console

```bash
python admin_console.py
```

### 11.3 Default Users
- `root` - Full administrative access
- `admin` - Administrator role with membership/log/suspension privileges
- `observer` - Read-only access to logs and state

### 11.4 Console Commands

| Command | Description |
|---------|-------------|
| `login <username>` | Login as a user |
| `logout` | Logout current session |
| `whoami` | Show current user info |
| `users` | List all users |
| `adduser <name> <role>` | Add new user |
| `subscribe <agent_id> <node_id>` | Approve agent subscription |
| `unsubscribe <agent_id> <node_id> [reason]` | Approve agent unsubscription |
| `reqlogs <agent_id> <node_id> [level] [limit]` | Request agent logs |
| `printlogs <request_id>` | Print requested logs |
| `suspend <agent_id> <node_id> [reason] [duration]` | Suspend agent |
| `unsuspend <agent_id> <node_id>` | Unsuspend agent |
| `commands` | List all commands |
| `stats` | Show system statistics |
| `clear` | Clear screen |
| `help` | Show help |

### 11.5 Workflow Examples

**Approving agent subscription:**
```
clubnet> login admin
[+] Logged in as admin (administrator)
[admin] clubnet> subscribe agent_001 node_001
[+] Agent agent_001 subscription approved
```

**Requesting and viewing logs:**
```
[admin] clubnet> reqlogs agent_001 node_001 INFO 50
[+] Log request submitted (ID: abc123-def456)
[*] Use 'printlogs <request_id>' to view logs
[admin] clubnet> printlogs abc123-def456
```

**Suspending an agent:**
```
[admin] clubnet> suspend agent_001 node_001 "Policy violation" 3600
[!] Agent agent_001 SUSPENDED
[!] Duration: 3600 seconds
```

---

## 12. Fee Structure

### 12.1 Overview
Agents must pay fees to use the ClubNet protocol. The fee structure is set arbitrarily by the ROOT administrator and applies to all agents.

### 12.2 Default Fees
| Fee Type | Default | Description |
|----------|---------|-------------|
| TX Fee | 1% | Percentage applied to all transactions |
| Subscription Fee | 0 | Fee to join the network |
| Unsubscription Fee | 0 | Fee to leave the network |
| Per-Message Fee | 0 | Fee per gossip message |
| Per-Inference Fee | 0 | Fee per inference operation |
| Daily Subscription | 0 | Daily recurring fee |

### 12.3 Fee Management
Only the ROOT administrator can modify the fee structure. The TX fee percentage can be set between 0% and 100%.

**Fee Commands (ROOT only):**
```bash
# View current fees
fees

# Set transaction fee percentage
settxfee 2.5    # Sets 2.5% TX fee

# Set other fees
SET_SUBSCRIPTION_FEE 100      # One-time subscription fee
SET_UNSUBSCRIPTION_FEE 50    # One-time unsubscription fee

# Credit agent account
credit agent_001 1000         # Add balance to agent

# Lock/unlock fees
lockfees    # Prevent fee changes
unlockfees  # Allow fee changes
```

### 12.4 Agent Balance
Agents maintain a balance for fee payments. Administrators can:
- Credit agent accounts
- View agent balances
- View transaction history

### 12.5 Fee Enforcement
When an agent performs an operation:
1. Calculate fee based on current fee percentage
2. Check agent balance
3. Deduct total (amount + fee) from agent balance
4. Record transaction

---

## 13. OpenClaw Integration

### 13.1 Overview
ClubNet provides OpenClaw compatibility, allowing OpenClaw AI agents to run on ClubNet edge nodes. This enables:

- OpenClaw agents to control IoT sensors via ClubNet
- Integration with OpenClaw's multi-channel messaging
- Use of OpenClaw's skill ecosystem for extended capabilities

### 13.2 Architecture

```
┌─────────────────────────────────────────┐
│              OpenClaw Gateway            │
│           (ws://localhost:18789)         │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│       OpenClaw Agent Adapter             │
│         (ClubNet Tools)                 │
│  - sensor_read                          │
│  - node_status                          │
│  - agent_control                        │
│  - gossip_status                        │
│  - execute_command                      │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│         ClubNet Edge Node               │
│  - Sensors (temp, humidity, motion...)   │
│  - AI Agent (inference/governance)     │
│  - Gossip Protocol                      │
└─────────────────────────────────────────┘
```

### 13.3 OpenClaw Agent Files

- `openclaw/agent_adapter.py` - Adapter bridging ClubNet to OpenClaw
- `openclaw/tools.py` - ClubNet tools for OpenClaw
- `openclaw/SOUL_TEMPLATE.md` - SOUL.md template for ClubNet agents

### 13.4 Available Tools

| Tool | Description |
|------|-------------|
| `sensor_read` | Read sensor data (specific or all) |
| `node_status` | Get node status and health |
| `agent_control` | Control agent (status, suspend, resume, calibrate) |
| `gossip_status` | Get network/gossip status |
| `execute_command` | Execute ClubNet admin commands |

### 13.5 Using with OpenClaw

1. Install ClubNet on your edge node
2. Copy `SOUL_TEMPLATE.md` to your agent's SOUL.md
3. Configure the OpenClaw agent to connect to ClubNet
4. Use ClubNet tools in your agent prompts

### 13.6 Example SOUL.md

```markdown
# ClubNet IoT Agent

You are an AI agent controlling IoT sensors via ClubNet.

## Available Tools

[sensor_read] - Read sensor data
[node_status] - Get node status
[agent_control] - Control the agent
[gossip_status] - Get network status
```

---

## 10. Dependencies

```
btdecode>=0.14.0
bittensor>=8.0.0
protobuf>=4.25.0
pydantic>=2.0.0
numpy>=1.24.0
scikit-learn>=1.3.0
pyyaml>=6.0
```
