"""Fee structure management for ClubNet protocol"""

import time
from dataclasses import dataclass, field
from typing import Optional, Dict
from decimal import Decimal, ROUND_DOWN
import logging

from .roles import Role, Permission

logger = logging.getLogger(__name__)


@dataclass
class FeeTier:
    name: str
    fee_percentage: float
    description: str
    min_stake: float = 0.0
    max_transactions_per_day: int = 0


@dataclass
class FeeTransaction:
    transaction_id: str
    agent_id: str
    node_id: str
    operation: str
    amount: float
    fee_amount: float
    fee_percentage: float
    timestamp: int
    status: str = "pending"


@dataclass
class ProtocolFees:
    subscription_fee: float = 0.0
    unsubscription_fee: float = 0.0
    per_message_fee: float = 0.0
    per_inference_fee: float = 0.0
    daily_subscription: float = 0.0
    tx_fee_percentage: float = 1.0


class FeeManager:
    DEFAULT_TX_FEE_PERCENTAGE = 1.0
    MIN_FEE_PERCENTAGE = 0.0
    MAX_FEE_PERCENTAGE = 100.0

    def __init__(self):
        self._fees = ProtocolFees(tx_fee_percentage=self.DEFAULT_TX_FEE_PERCENTAGE)
        self._agent_balances: Dict[str, float] = {}
        self._transactions: list[FeeTransaction] = []
        self._fee_history: list[dict] = []
        self._is_fee_locked: bool = False
        self._last_fee_change: int = 0
        self._fee_change_cooldown: int = 86400

    def get_current_fees(self) -> ProtocolFees:
        return ProtocolFees(
            subscription_fee=self._fees.subscription_fee,
            unsubscription_fee=self._fees.unsubscription_fee,
            per_message_fee=self._fees.per_message_fee,
            per_inference_fee=self._fees.per_inference_fee,
            daily_subscription=self._fees.daily_subscription,
            tx_fee_percentage=self._fees.tx_fee_percentage,
        )

    def set_tx_fee_percentage(self, percentage: float, changed_by: str) -> tuple[bool, str]:
        if percentage < self.MIN_FEE_PERCENTAGE or percentage > self.MAX_FEE_PERCENTAGE:
            return False, f"Fee must be between {self.MIN_FEE_PERCENTAGE}% and {self.MAX_FEE_PERCENTAGE}%"

        if self._is_fee_locked:
            time_since_change = int(time.time()) - self._last_fee_change
            if time_since_change < self._fee_change_cooldown:
                remaining = self._fee_change_cooldown - time_since_change
                return False, f"Fee locked. Changes allowed in {remaining} seconds"

        old_fee = self._fees.tx_fee_percentage
        self._fees.tx_fee_percentage = round(percentage, 2)
        self._last_fee_change = int(time.time())

        self._fee_history.append({
            "action": "tx_fee_change",
            "old_value": old_fee,
            "new_value": self._fees.tx_fee_percentage,
            "changed_by": changed_by,
            "timestamp": self._last_fee_change,
        })

        logger.info(f"TX fee changed from {old_fee}% to {percentage}% by {changed_by}")
        return True, f"TX fee updated to {percentage}%"

    def set_subscription_fee(self, amount: float, changed_by: str) -> tuple[bool, str]:
        if amount < 0:
            return False, "Fee cannot be negative"

        self._fees.subscription_fee = amount
        self._record_fee_change("subscription_fee", amount, changed_by)
        return True, f"Subscription fee set to {amount}"

    def set_unsubscription_fee(self, amount: float, changed_by: str) -> tuple[bool, str]:
        if amount < 0:
            return False, "Fee cannot be negative"

        self._fees.unsubscription_fee = amount
        self._record_fee_change("unsubscription_fee", amount, changed_by)
        return True, f"Unsubscription fee set to {amount}"

    def set_per_message_fee(self, amount: float, changed_by: str) -> tuple[bool, str]:
        if amount < 0:
            return False, "Fee cannot be negative"

        self._fees.per_message_fee = amount
        self._record_fee_change("per_message_fee", amount, changed_by)
        return True, f"Per-message fee set to {amount}"

    def set_per_inference_fee(self, amount: float, changed_by: str) -> tuple[bool, str]:
        if amount < 0:
            return False, "Fee cannot be negative"

        self._fees.per_inference_fee = amount
        self._record_fee_change("per_inference_fee", amount, changed_by)
        return True, f"Per-inference fee set to {amount}"

    def set_daily_subscription(self, amount: float, changed_by: str) -> tuple[bool, str]:
        if amount < 0:
            return False, "Fee cannot be negative"

        self._fees.daily_subscription = amount
        self._record_fee_change("daily_subscription", amount, changed_by)
        return True, f"Daily subscription fee set to {amount}"

    def _record_fee_change(self, fee_type: str, new_value: float, changed_by: str) -> None:
        self._fee_history.append({
            "action": f"{fee_type}_change",
            "new_value": new_value,
            "changed_by": changed_by,
            "timestamp": int(time.time()),
        })

    def lock_fees(self, locked_by: str) -> None:
        self._is_fee_locked = True
        self._fee_history.append({
            "action": "fees_locked",
            "by": locked_by,
            "timestamp": int(time.time()),
        })
        logger.info(f"Fees locked by {locked_by}")

    def unlock_fees(self, unlocked_by: str) -> None:
        self._is_fee_locked = False
        self._fee_history.append({
            "action": "fees_unlocked",
            "by": unlocked_by,
            "timestamp": int(time.time()),
        })
        logger.info(f"Fees unlocked by {unlocked_by}")

    def is_fees_locked(self) -> bool:
        return self._is_fee_locked

    def calculate_fee(self, amount: float) -> float:
        if amount <= 0:
            return 0.0
        
        fee = amount * (self._fees.tx_fee_percentage / 100.0)
        return round(fee, 8)

    def get_agent_balance(self, agent_id: str) -> float:
        return self._agent_balances.get(agent_id, 0.0)

    def set_agent_balance(self, agent_id: str, balance: float) -> None:
        if balance < 0:
            raise ValueError("Balance cannot be negative")
        self._agent_balances[agent_id] = balance

    def credit_agent(self, agent_id: str, amount: float) -> tuple[bool, str]:
        if amount <= 0:
            return False, "Amount must be positive"

        current = self._agent_balances.get(agent_id, 0.0)
        self._agent_balances[agent_id] = current + amount
        return True, f"Credited {amount} to agent {agent_id}"

    def debit_agent(self, agent_id: str, amount: float) -> tuple[bool, str]:
        if amount <= 0:
            return False, "Amount must be positive"

        current = self._agent_balances.get(agent_id, 0.0)
        if current < amount:
            return False, f"Insufficient balance. Current: {current}, Required: {amount}"

        self._agent_balances[agent_id] = current - amount
        return True, f"Debited {amount} from agent {agent_id}"

    def process_transaction(
        self,
        agent_id: str,
        node_id: str,
        operation: str,
        amount: float,
    ) -> FeeTransaction:
        fee_amount = self.calculate_fee(amount)
        total_amount = amount + fee_amount

        current_balance = self._agent_balances.get(agent_id, 0.0)
        if current_balance < total_amount:
            status = "failed_insufficient_funds"
            fee_amount = 0
        else:
            self._agent_balances[agent_id] = current_balance - total_amount
            status = "completed"

        transaction = FeeTransaction(
            transaction_id=f"tx_{agent_id}_{int(time.time())}",
            agent_id=agent_id,
            node_id=node_id,
            operation=operation,
            amount=amount,
            fee_amount=fee_amount,
            fee_percentage=self._fees.tx_fee_percentage,
            timestamp=int(time.time()),
            status=status,
        )

        self._transactions.append(transaction)
        return transaction

    def get_agent_transactions(
        self,
        agent_id: str,
        limit: int = 100,
    ) -> list[FeeTransaction]:
        return [
            tx for tx in self._transactions
            if tx.agent_id == agent_id
        ][-limit:]

    def get_all_transactions(self, limit: int = 100) -> list[FeeTransaction]:
        return self._transactions[-limit:]

    def get_total_fees_collected(self) -> float:
        return sum(tx.fee_amount for tx in self._transactions if tx.status == "completed")

    def get_fee_stats(self) -> dict:
        completed_tx = [tx for tx in self._transactions if tx.status == "completed"]
        failed_tx = [tx for tx in self._transactions if "failed" in tx.status]

        return {
            "current_fees": {
                "tx_fee_percentage": self._fees.tx_fee_percentage,
                "subscription_fee": self._fees.subscription_fee,
                "unsubscription_fee": self._fees.unsubscription_fee,
                "per_message_fee": self._fees.per_message_fee,
                "per_inference_fee": self._fees.per_inference_fee,
                "daily_subscription": self._fees.daily_subscription,
            },
            "is_locked": self._is_fee_locked,
            "total_transactions": len(self._transactions),
            "completed_transactions": len(completed_tx),
            "failed_transactions": len(failed_tx),
            "total_fees_collected": self.get_total_fees_collected(),
            "fee_history_count": len(self._fee_history),
            "registered_agents": len(self._agent_balances),
        }

    def export_fee_structure(self) -> dict:
        return {
            "fees": self.get_current_fees().__dict__,
            "is_locked": self._is_fee_locked,
            "last_change": self._last_fee_change,
            "fee_history": self._fee_history[-50:],
        }
