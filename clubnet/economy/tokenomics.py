"""
ClubNet Token Economics Module

Token Name: XNET (Expert Net)

XNET is the native token of the ClubNet subnet, used to:
- Reward expert nodes for providing analysis
- Reward agent nodes for data contribution
- Pay transaction fees to the Root treasury
- Incentivize network participation
"""

import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict

logger = logging.getLogger(__name__)


TOKEN_NAME = "XNET"
TOKEN_SYMBOL = "XNET"
TOKEN_DECIMALS = 9


class NodeType(str, Enum):
    EXPERT = "expert"
    AGENT = "agent"
    MINER = "miner"
    VALIDATOR = "validator"


class RewardType(str, Enum):
    CONSULTATION_FEE = "consultation_fee"
    DATA_CONTRIBUTION = "data_contribution"
    ANOMALY_DETECTION = "anomaly_detection"
    INTERVENTION_TRIGGER = "intervention_trigger"
    COORDINATION = "coordination"
    VALIDATION = "validation"


@dataclass
class TokenAmount:
    raw: int
    decimals: int = TOKEN_DECIMALS
    
    @property
    def as_float(self) -> float:
        return self.raw / (10 ** self.decimals)
    
    @property
    def as_str(self) -> str:
        return f"{self.as_float:.4f} {TOKEN_SYMBOL}"
    
    def __add__(self, other):
        return TokenAmount(raw=self.raw + other.raw, decimals=self.decimals)
    
    def __sub__(self, other):
        return TokenAmount(raw=self.raw - other.raw, decimals=self.decimals)
    
    def __mul__(self, factor: float):
        return TokenAmount(raw=int(self.raw * factor), decimals=self.decimals)
    
    @classmethod
    def from_float(cls, amount: float) -> "TokenAmount":
        return cls(raw=int(amount * 10 ** cls.decimals))


@dataclass
class RewardRecord:
    node_id: str
    node_type: NodeType
    reward_type: RewardType
    amount: TokenAmount
    timestamp: int
    consultation_id: Optional[str] = None
    domain: Optional[str] = None


@dataclass
class FeeConfig:
    tx_fee_percentage: float = 0.01
    consultation_fee: TokenAmount = field(default_factory=lambda: TokenAmount.from_float(0.001))
    subscription_fee: TokenAmount = field(default_factory=lambda: TokenAmount.from_float(0.0))
    unsubscription_fee: TokenAmount = field(default_factory=lambda: TokenAmount.from_float(0.0))
    data_contribution_fee: TokenAmount = field(default_factory=lambda: TokenAmount.from_float(0.0001))
    expert_fee_percentage: float = 0.15
    agent_reward_percentage: float = 0.40
    validator_reward_percentage: float = 0.30
    treasury_percentage: float = 0.15


@dataclass 
class TokenReward:
    total_emission: TokenAmount
    expert_share: TokenAmount
    agent_share: TokenAmount
    validator_share: TokenAmount
    treasury_share: TokenAmount


@dataclass
class AgentContribution:
    agent_id: str
    data_quality_score: float
    consultation_count: int
    anomaly_reports: int
    coordination_score: float
    total_rewards: TokenAmount


class XNETEconomics:
    """
    XNET Token Economics Manager
    
    Manages the token economy for ClubNet including:
    - Fee collection and distribution
    - Reward calculations for all node types
    - Treasury management
    - Emission schedule
    """
    
    def __init__(self, config: Optional[FeeConfig] = None):
        self.config = config or FeeConfig()
        self._balances: Dict[str, TokenAmount] = defaultdict(lambda: TokenAmount(raw=0))
        self._rewards: Dict[str, List[RewardRecord]] = defaultdict(list)
        self._treasury_balance = TokenAmount.from_float(0)
        self._total_emissions = TokenAmount.from_float(0)
        self._epoch_rewards: Dict[str, float] = defaultdict(float)
        logger.info(f"XNETEconomics initialized with token: {TOKEN_NAME} ({TOKEN_SYMBOL})")

    def get_balance(self, node_id: str) -> TokenAmount:
        return self._balances[node_id]

    def credit(self, node_id: str, amount: TokenAmount, reason: str = "") -> bool:
        try:
            self._balances[node_id] = self._balances[node_id] + amount
            logger.debug(f"Credited {node_id}: {amount.as_str} ({reason})")
            return True
        except Exception as e:
            logger.error(f"Credit failed: {e}")
            return False

    def debit(self, node_id: str, amount: TokenAmount, reason: str = "") -> bool:
        if self._balances[node_id].raw < amount.raw:
            logger.warning(f"Insufficient balance for {node_id}")
            return False
        try:
            self._balances[node_id] = self._balances[node_id] - amount
            logger.debug(f"Debited {node_id}: {amount.as_str} ({reason})")
            return True
        except Exception as e:
            logger.error(f"Debit failed: {e}")
            return False

    def calculate_consultation_fee(self, data_value: TokenAmount) -> TokenAmount:
        base_fee = self.config.consultation_fee
        return base_fee + (data_value * self.config.tx_fee_percentage)

    def distribute_consultation_reward(
        self,
        consultation_id: str,
        expert_id: str,
        agent_id: str,
        data_quality: float,
        anomaly_detected: bool,
        intervention_triggered: bool,
        domain: Optional[str] = None
    ) -> Dict[str, TokenAmount]:
        base_reward = TokenAmount.from_float(1.0)
        
        expert_share = base_reward * self.config.expert_reward_percentage
        if anomaly_detected:
            expert_share = expert_share * 1.5
        if intervention_triggered:
            expert_share = expert_share * 1.3
        
        agent_share = base_reward * self.config.agent_reward_percentage
        agent_share = agent_share * (0.5 + data_quality * 0.5)
        
        treasury_share = base_reward * self.config.treasury_percentage
        
        self.credit(expert_id, expert_share, f"Consultation reward ({domain or 'general'})")
        self.credit(agent_id, agent_share, "Data contribution reward")
        self._treasury_balance = self._treasury_balance + treasury_share
        
        self._rewards[expert_id].append(RewardRecord(
            node_id=expert_id,
            node_type=NodeType.EXPERT,
            reward_type=RewardType.CONSULTATION_FEE,
            amount=expert_share,
            timestamp=int(time.time()),
            consultation_id=consultation_id,
            domain=domain
        ))
        
        self._rewards[agent_id].append(RewardRecord(
            node_id=agent_id,
            node_type=NodeType.AGENT,
            reward_type=RewardType.DATA_CONTRIBUTION,
            amount=agent_share,
            timestamp=int(time.time()),
            consultation_id=consultation_id
        ))
        
        self._total_emissions = self._total_emissions + base_reward
        
        return {
            "expert": expert_share,
            "agent": agent_share,
            "treasury": treasury_share,
            "total": base_reward
        }

    def distribute_validation_reward(
        self,
        validator_id: str,
        validation_quality: float,
        uptime_score: float
    ) -> TokenAmount:
        base_reward = TokenAmount.from_float(0.5)
        
        validator_share = base_reward * self.config.validator_reward_percentage
        validator_share = validator_share * ((validation_quality + uptime_score) / 2)
        
        self.credit(validator_id, validator_share, "Validation reward")
        
        self._rewards[validator_id].append(RewardRecord(
            node_id=validator_id,
            node_type=NodeType.VALIDATOR,
            reward_type=RewardType.VALIDATION,
            amount=validator_share,
            timestamp=int(time.time())
        ))
        
        self._total_emissions = self._total_emissions + validator_share
        
        return validator_share

    def get_agent_reward(
        self,
        agent_id: str,
        data_quality: float,
        anomaly_count: int,
        coordination_impact: float
    ) -> TokenAmount:
        base = TokenAmount.from_float(0.1)
        
        quality_multiplier = 0.5 + data_quality * 0.5
        anomaly_bonus = 1.0 + (min(anomaly_count, 10) * 0.1)
        coordination_bonus = 1.0 + (coordination_impact * 0.5)
        
        reward = base * quality_multiplier * anomaly_bonus * coordination_bonus
        
        self.credit(agent_id, reward, "Agent contribution reward")
        
        self._rewards[agent_id].append(RewardRecord(
            node_id=agent_id,
            node_type=NodeType.AGENT,
            reward_type=RewardType.COORDINATION,
            amount=reward,
            timestamp=int(time.time())
        ))
        
        return reward

    def process_transaction_fee(self, sender_id: str, amount: TokenAmount) -> TokenAmount:
        fee = amount * self.config.tx_fee_percentage
        self.debit(sender_id, fee, "Transaction fee")
        self._treasury_balance = self._treasury_balance + fee
        return fee

    def get_treasury_balance(self) -> TokenAmount:
        return self._treasury_balance

    def get_node_rewards(self, node_id: str, limit: int = 100) -> List[RewardRecord]:
        return self._rewards.get(node_id, [])[-limit:]

    def get_total_rewards(self, node_id: str) -> TokenAmount:
        records = self._rewards.get(node_id, [])
        total = TokenAmount.from_float(0)
        for record in records:
            total = total + record.amount
        return total

    def get_economy_stats(self) -> Dict[str, Any]:
        return {
            "token_name": TOKEN_NAME,
            "token_symbol": TOKEN_SYMBOL,
            "total_emissions": self._total_emissions.as_str,
            "treasury_balance": self._treasury_balance.as_str,
            "total_nodes": len(self._balances),
            "active_rewards": len(self._rewards),
            "fee_config": {
                "tx_fee_percentage": f"{self.config.tx_fee_percentage * 100}%",
                "consultation_fee": self.config.consultation_fee.as_str,
                "expert_share": f"{self.config.expert_reward_percentage * 100}%",
                "agent_share": f"{self.config.agent_reward_percentage * 100}%",
                "validator_share": f"{self.config.validator_reward_percentage * 100}%",
                "treasury_share": f"{self.config.treasury_percentage * 100}%",
            }
        }

    def set_tx_fee(self, percentage: float):
        if 0 <= percentage <= 1.0:
            self.config.tx_fee_percentage = percentage
            logger.info(f"TX fee updated to {percentage * 100}%")

    def set_expert_share(self, percentage: float):
        if 0 <= percentage <= 1.0:
            self.config.expert_reward_percentage = percentage

    def set_agent_share(self, percentage: float):
        if 0 <= percentage <= 1.0:
            self.config.agent_reward_percentage = percentage


class EmissionSchedule:
    """
    Manages XNET emission schedule over time.
    
    Implements a decreasing emission rate to create scarcity
    while rewarding early participants.
    """
    
    INITIAL_EMISSION_RATE = 100.0
    HALVING_INTERVAL = 525600
    MIN_EMISSION_RATE = 0.1
    
    def __init__(self, start_time: Optional[int] = None):
        self.start_time = start_time or int(time.time())
        self.current_block = 0
    
    def get_current_emission(self) -> float:
        blocks_elapsed = self.current_block - self.start_time
        halvings = blocks_elapsed // self.HALVING_INTERVAL
        
        emission = self.INITIAL_EMISSION_RATE / (2 ** halvings)
        return max(emission, self.MIN_EMISSION_RATE)
    
    def advance_block(self):
        self.current_block += 1
    
    def get_emission_info(self) -> Dict[str, Any]:
        return {
            "current_emission_rate": f"{self.get_current_emission():.4f} {TOKEN_SYMBOL}/block",
            "initial_rate": f"{self.INITIAL_EMISSION_RATE:.4f} {TOKEN_SYMBOL}/block",
            "blocks_elapsed": self.current_block - self.start_time,
            "halvings": (self.current_block - self.start_time) // self.HALVING_INTERVAL,
            "next_halving_blocks": self.HALVING_INTERVAL - ((self.current_block - self.start_time) % self.HALVING_INTERVAL),
            "min_rate": f"{self.MIN_EMISSION_RATE:.4f} {TOKEN_SYMBOL}/block"
        }
