"""Command handlers for ClubNet admin system"""

import uuid
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Optional
import logging

from .roles import Role, Permission, AdminUser

logger = logging.getLogger(__name__)


@dataclass
class CommandDefinition:
    command_type: str
    description: str
    required_permissions: list[Permission]
    parameters: dict[str, dict]
    target_allows: list[str]


class BaseCommand(ABC):
    def __init__(self, command_type: str):
        self.command_type = command_type

    @abstractmethod
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict[str, Any]:
        pass

    @abstractmethod
    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        pass


class CommandRegistry:
    _commands: dict[str, CommandDefinition] = {}

    @classmethod
    def register(cls, definition: CommandDefinition) -> Callable:
        def decorator(cmd_class: type):
            cls._commands[definition.command_type] = definition
            return cmd_class
        return decorator

    @classmethod
    def get_command(cls, command_type: str) -> Optional[CommandDefinition]:
        return cls._commands.get(command_type)

    @classmethod
    def get_all_commands(cls) -> dict[str, CommandDefinition]:
        return dict(cls._commands)


def register_command(
    command_type: str,
    description: str,
    required_permissions: list[Permission],
    parameters: dict[str, dict],
    target_allows: list[str] = None,
) -> Callable:
    def decorator(cls: type) -> type:
        definition = CommandDefinition(
            command_type=command_type,
            description=description,
            required_permissions=required_permissions,
            parameters=parameters,
            target_allows=target_allows or ["all", "node_id"],
        )
        CommandRegistry.register(definition)(cls)
        return cls
    return decorator


@register_command(
    command_type="SET_THRESHOLD",
    description="Configure sensor threshold values",
    required_permissions=[Permission.CONFIGURE_SENSORS],
    parameters={
        "sensor_id": {"type": "string", "required": True},
        "threshold_type": {"type": "string", "required": True, "values": ["min", "max", "warning", "critical"]},
        "value": {"type": "float", "required": True},
    },
)
class SetThresholdCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        logger.info(f"Threshold set by {executor.username}: {params}")
        return {
            "status": "success",
            "command_type": self.command_type,
            "params": params,
            "target": target,
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        required = ["sensor_id", "threshold_type", "value"]
        for field in required:
            if field not in params:
                return False, f"Missing required field: {field}"
        return True, None


@register_command(
    command_type="GET_STATUS",
    description="Request node status information",
    required_permissions=[Permission.VIEW_STATE],
    parameters={},
)
class GetStatusCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        return {
            "status": "requested",
            "command_type": self.command_type,
            "target": target,
            "request_id": str(uuid.uuid4()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        return True, None


@register_command(
    command_type="EMERGENCY_STOP",
    description="Emergency stop all node operations",
    required_permissions=[Permission.EXECUTE_COMMANDS],
    parameters={
        "reason": {"type": "string", "required": False},
    },
    target_allows=["all"],
)
class EmergencyStopCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        logger.critical(f"EMERGENCY STOP triggered by {executor.username}: {params.get('reason', 'No reason provided')}")
        return {
            "status": "executed",
            "command_type": self.command_type,
            "reason": params.get("reason", "No reason provided"),
            "initiated_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        return True, None


@register_command(
    command_type="UPDATE_CONFIG",
    description="Update node configuration",
    required_permissions=[Permission.MANAGE_NODES],
    parameters={
        "config_key": {"type": "string", "required": True},
        "config_value": {"type": "any", "required": True},
    },
)
class UpdateConfigCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        return {
            "status": "updated",
            "command_type": self.command_type,
            "config_key": params["config_key"],
            "target": target,
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "config_key" not in params or "config_value" not in params:
            return False, "Missing required fields"
        return True, None


@register_command(
    command_type="SYNC_SENSORS",
    description="Force sensor synchronization",
    required_permissions=[Permission.CONFIGURE_SENSORS],
    parameters={
        "sensor_ids": {"type": "array", "required": False},
    },
)
class SyncSensorsCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        return {
            "status": "syncing",
            "command_type": self.command_type,
            "sensor_ids": params.get("sensor_ids", []),
            "target": target,
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        return True, None


@register_command(
    command_type="QUERY_LOGS",
    description="Retrieve node logs",
    required_permissions=[Permission.VIEW_LOGS],
    parameters={
        "level": {"type": "string", "required": False, "values": ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]},
        "limit": {"type": "int", "required": False},
        "since": {"type": "int", "required": False},
    },
)
class QueryLogsCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        return {
            "status": "retrieved",
            "command_type": self.command_type,
            "filters": params,
            "target": target,
            "logs": [],
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "level" in params:
            valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
            if params["level"] not in valid_levels:
                return False, f"Invalid log level: {params['level']}"
        return True, None


@register_command(
    command_type="SET_INFERENCE_MODE",
    description="Change inference behavior mode",
    required_permissions=[Permission.MANAGE_NODES],
    parameters={
        "mode": {"type": "string", "required": True, "values": ["realtime", "batch", "adaptive"]},
    },
)
class SetInferenceModeCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        return {
            "status": "mode_set",
            "command_type": self.command_type,
            "mode": params["mode"],
            "target": target,
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "mode" not in params:
            return False, "Missing required field: mode"
        if params["mode"] not in ["realtime", "batch", "adaptive"]:
            return False, "Invalid mode value"
        return True, None


@register_command(
    command_type="SUBSCRIBE_AGENT",
    description="Approve agent subscription request to join the club",
    required_permissions=[Permission.MANAGE_MEMBERSHIP],
    parameters={
        "agent_id": {"type": "string", "required": True},
        "node_id": {"type": "string", "required": True},
    },
)
class SubscribeAgentCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        logger.info(f"Agent subscription approved by {executor.username}: {params['agent_id']}")
        return {
            "status": "approved",
            "command_type": self.command_type,
            "agent_id": params["agent_id"],
            "node_id": params["node_id"],
            "approved_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "agent_id" not in params:
            return False, "Missing required field: agent_id"
        if "node_id" not in params:
            return False, "Missing required field: node_id"
        return True, None


@register_command(
    command_type="UNSUBSCRIBE_AGENT",
    description="Approve agent unsubscription request to leave the club",
    required_permissions=[Permission.MANAGE_MEMBERSHIP],
    parameters={
        "agent_id": {"type": "string", "required": True},
        "node_id": {"type": "string", "required": True},
        "reason": {"type": "string", "required": False},
    },
)
class UnsubscribeAgentCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        logger.info(f"Agent unsubscription approved by {executor.username}: {params['agent_id']}")
        return {
            "status": "approved",
            "command_type": self.command_type,
            "agent_id": params["agent_id"],
            "node_id": params["node_id"],
            "reason": params.get("reason", "admin request"),
            "approved_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "agent_id" not in params:
            return False, "Missing required field: agent_id"
        if "node_id" not in params:
            return False, "Missing required field: node_id"
        return True, None


@register_command(
    command_type="REQUEST_AGENT_LOGS",
    description="Request data logs from a specific agent",
    required_permissions=[Permission.REQUEST_AGENT_LOGS],
    parameters={
        "agent_id": {"type": "string", "required": True},
        "node_id": {"type": "string", "required": True},
        "level": {"type": "string", "required": False, "values": ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]},
        "limit": {"type": "int", "required": False},
        "since": {"type": "int", "required": False},
        "format": {"type": "string", "required": False, "values": ["json", "text"]},
    },
)
class RequestAgentLogsCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        request_id = str(uuid.uuid4())
        logger.info(f"Agent logs requested by {executor.username}: {params['agent_id']} (request_id: {request_id})")
        return {
            "status": "requested",
            "command_type": self.command_type,
            "request_id": request_id,
            "agent_id": params["agent_id"],
            "node_id": params["node_id"],
            "filters": {
                "level": params.get("level"),
                "limit": params.get("limit", 100),
                "since": params.get("since"),
            },
            "format": params.get("format", "json"),
            "requested_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "agent_id" not in params:
            return False, "Missing required field: agent_id"
        if "node_id" not in params:
            return False, "Missing required field: node_id"
        if "level" in params and params["level"] not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            return False, f"Invalid log level: {params['level']}"
        return True, None


@register_command(
    command_type="PRINT_AGENT_LOGS",
    description="Print requested data logs from an agent to console",
    required_permissions=[Permission.REQUEST_AGENT_LOGS],
    parameters={
        "request_id": {"type": "string", "required": True},
        "agent_id": {"type": "string", "required": True},
    },
)
class PrintAgentLogsCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        logger.info(f"Agent logs print requested by {executor.username}: request_id={params['request_id']}")
        return {
            "status": "printing",
            "command_type": self.command_type,
            "request_id": params["request_id"],
            "agent_id": params["agent_id"],
            "requested_by": executor.username,
            "timestamp": int(time.time()),
            "logs_available": True,
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "request_id" not in params:
            return False, "Missing required field: request_id"
        if "agent_id" not in params:
            return False, "Missing required field: agent_id"
        return True, None


@register_command(
    command_type="SUSPEND_AGENT",
    description="Suspend an agent from operating",
    required_permissions=[Permission.MANAGE_AGENT_SUSPENSION],
    parameters={
        "agent_id": {"type": "string", "required": True},
        "node_id": {"type": "string", "required": True},
        "reason": {"type": "string", "required": False},
        "duration": {"type": "int", "required": False, "description": "Duration in seconds (0 = indefinite)"},
    },
)
class SuspendAgentCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        duration = params.get("duration", 0)
        logger.warning(f"Agent suspended by {executor.username}: {params['agent_id']} (reason: {params.get('reason', 'N/A')})")
        return {
            "status": "suspended",
            "command_type": self.command_type,
            "agent_id": params["agent_id"],
            "node_id": params["node_id"],
            "reason": params.get("reason", "admin action"),
            "duration": duration if duration > 0 else "indefinite",
            "suspended_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "agent_id" not in params:
            return False, "Missing required field: agent_id"
        if "node_id" not in params:
            return False, "Missing required field: node_id"
        return True, None


@register_command(
    command_type="UNSUSPEND_AGENT",
    description="Unsuspend a previously suspended agent",
    required_permissions=[Permission.MANAGE_AGENT_SUSPENSION],
    parameters={
        "agent_id": {"type": "string", "required": True},
        "node_id": {"type": "string", "required": True},
    },
)
class UnsuspendAgentCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        logger.info(f"Agent unsuspended by {executor.username}: {params['agent_id']}")
        return {
            "status": "unsuspended",
            "command_type": self.command_type,
            "agent_id": params["agent_id"],
            "node_id": params["node_id"],
            "unsuspended_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "agent_id" not in params:
            return False, "Missing required field: agent_id"
        if "node_id" not in params:
            return False, "Missing required field: node_id"
        return True, None


@register_command(
    command_type="SET_TX_FEE",
    description="Set the transaction fee percentage (ROOT only)",
    required_permissions=[Permission.MANAGE_FEES],
    parameters={
        "percentage": {"type": "float", "required": True, "min": 0.0, "max": 100.0},
    },
)
class SetTxFeeCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        from .fees import FeeManager
        fee_manager = FeeManager()
        success, message = fee_manager.set_tx_fee_percentage(
            params["percentage"],
            executor.username,
        )
        logger.info(f"TX fee set by {executor.username}: {params['percentage']}%")
        return {
            "status": "success" if success else "error",
            "command_type": self.command_type,
            "percentage": params["percentage"],
            "message": message,
            "executed_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "percentage" not in params:
            return False, "Missing required field: percentage"
        percentage = params["percentage"]
        if not isinstance(percentage, (int, float)):
            return False, "Percentage must be a number"
        if percentage < 0 or percentage > 100:
            return False, "Percentage must be between 0 and 100"
        return True, None


@register_command(
    command_type="SET_SUBSCRIPTION_FEE",
    description="Set the subscription fee amount (ROOT only)",
    required_permissions=[Permission.MANAGE_FEES],
    parameters={
        "amount": {"type": "float", "required": True, "min": 0.0},
    },
)
class SetSubscriptionFeeCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        from .fees import FeeManager
        fee_manager = FeeManager()
        success, message = fee_manager.set_subscription_fee(
            params["amount"],
            executor.username,
        )
        return {
            "status": "success" if success else "error",
            "command_type": self.command_type,
            "amount": params["amount"],
            "message": message,
            "executed_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "amount" not in params:
            return False, "Missing required field: amount"
        return True, None


@register_command(
    command_type="SET_UNSUBSCRIPTION_FEE",
    description="Set the unsubscription fee amount (ROOT only)",
    required_permissions=[Permission.MANAGE_FEES],
    parameters={
        "amount": {"type": "float", "required": True, "min": 0.0},
    },
)
class SetUnsubscriptionFeeCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        from .fees import FeeManager
        fee_manager = FeeManager()
        success, message = fee_manager.set_unsubscription_fee(
            params["amount"],
            executor.username,
        )
        return {
            "status": "success" if success else "error",
            "command_type": self.command_type,
            "amount": params["amount"],
            "message": message,
            "executed_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "amount" not in params:
            return False, "Missing required field: amount"
        return True, None


@register_command(
    command_type="GET_FEE_STRUCTURE",
    description="View current fee structure",
    required_permissions=[Permission.VIEW_STATE],
    parameters={},
)
class GetFeeStructureCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        from .fees import FeeManager
        fee_manager = FeeManager()
        fees = fee_manager.get_current_fees()
        stats = fee_manager.get_fee_stats()
        return {
            "status": "retrieved",
            "command_type": self.command_type,
            "fees": {
                "tx_fee_percentage": fees.tx_fee_percentage,
                "subscription_fee": fees.subscription_fee,
                "unsubscription_fee": fees.unsubscription_fee,
                "per_message_fee": fees.per_message_fee,
                "per_inference_fee": fees.per_inference_fee,
                "daily_subscription": fees.daily_subscription,
            },
            "stats": {
                "is_locked": stats["is_locked"],
                "total_transactions": stats["total_transactions"],
                "total_fees_collected": stats["total_fees_collected"],
            },
            "executed_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        return True, None


@register_command(
    command_type="CREDIT_AGENT",
    description="Credit agent account (ROOT only)",
    required_permissions=[Permission.MANAGE_FEES],
    parameters={
        "agent_id": {"type": "string", "required": True},
        "amount": {"type": "float", "required": True, "min": 0.0},
    },
)
class CreditAgentCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        from .fees import FeeManager
        fee_manager = FeeManager()
        success, message = fee_manager.credit_agent(
            params["agent_id"],
            params["amount"],
        )
        balance = fee_manager.get_agent_balance(params["agent_id"])
        return {
            "status": "success" if success else "error",
            "command_type": self.command_type,
            "agent_id": params["agent_id"],
            "amount": params["amount"],
            "new_balance": balance,
            "message": message,
            "executed_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "agent_id" not in params:
            return False, "Missing required field: agent_id"
        if "amount" not in params:
            return False, "Missing required field: amount"
        if params["amount"] <= 0:
            return False, "Amount must be positive"
        return True, None


@register_command(
    command_type="GET_AGENT_BALANCE",
    description="Get agent account balance",
    required_permissions=[Permission.VIEW_STATE],
    parameters={
        "agent_id": {"type": "string", "required": True},
    },
)
class GetAgentBalanceCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        from .fees import FeeManager
        fee_manager = FeeManager()
        balance = fee_manager.get_agent_balance(params["agent_id"])
        transactions = fee_manager.get_agent_transactions(params["agent_id"])
        return {
            "status": "retrieved",
            "command_type": self.command_type,
            "agent_id": params["agent_id"],
            "balance": balance,
            "transaction_count": len(transactions),
            "executed_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        if "agent_id" not in params:
            return False, "Missing required field: agent_id"
        return True, None


@register_command(
    command_type="LOCK_FEES",
    description="Lock fees to prevent changes (ROOT only)",
    required_permissions=[Permission.MANAGE_FEES],
    parameters={},
)
class LockFeesCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        from .fees import FeeManager
        fee_manager = FeeManager()
        fee_manager.lock_fees(executor.username)
        return {
            "status": "success",
            "command_type": self.command_type,
            "message": "Fees locked",
            "executed_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        return True, None


@register_command(
    command_type="UNLOCK_FEES",
    description="Unlock fees to allow changes (ROOT only)",
    required_permissions=[Permission.MANAGE_FEES],
    parameters={},
)
class UnlockFeesCommand(BaseCommand):
    async def execute(self, params: dict, target: str, executor: AdminUser) -> dict:
        from .fees import FeeManager
        fee_manager = FeeManager()
        fee_manager.unlock_fees(executor.username)
        return {
            "status": "success",
            "command_type": self.command_type,
            "message": "Fees unlocked",
            "executed_by": executor.username,
            "timestamp": int(time.time()),
        }

    def validate(self, params: dict) -> tuple[bool, Optional[str]]:
        return True, None


class CommandExecutor:
    def __init__(self, role_manager):
        self.role_manager = role_manager
        self._command_classes: dict[str, type] = {}
        self._command_instances: dict[str, BaseCommand] = {}
        self._initialize_commands()

    def _initialize_commands(self) -> None:
        from .commands import (
            SetThresholdCommand,
            GetStatusCommand,
            EmergencyStopCommand,
            UpdateConfigCommand,
            SyncSensorsCommand,
            QueryLogsCommand,
            SetInferenceModeCommand,
            SubscribeAgentCommand,
            UnsubscribeAgentCommand,
            RequestAgentLogsCommand,
            PrintAgentLogsCommand,
            SuspendAgentCommand,
            UnsuspendAgentCommand,
            SetTxFeeCommand,
            SetSubscriptionFeeCommand,
            SetUnsubscriptionFeeCommand,
            GetFeeStructureCommand,
            CreditAgentCommand,
            GetAgentBalanceCommand,
            LockFeesCommand,
            UnlockFeesCommand,
        )
        
        command_classes = [
            SetThresholdCommand,
            GetStatusCommand,
            EmergencyStopCommand,
            UpdateConfigCommand,
            SyncSensorsCommand,
            QueryLogsCommand,
            SetInferenceModeCommand,
            SubscribeAgentCommand,
            UnsubscribeAgentCommand,
            RequestAgentLogsCommand,
            PrintAgentLogsCommand,
            SuspendAgentCommand,
            UnsuspendAgentCommand,
            SetTxFeeCommand,
            SetSubscriptionFeeCommand,
            SetUnsubscriptionFeeCommand,
            GetFeeStructureCommand,
            CreditAgentCommand,
            GetAgentBalanceCommand,
            LockFeesCommand,
            UnlockFeesCommand,
        ]
        
        for cmd_class in command_classes:
            self._command_classes[cmd_class.command_type] = cmd_class
            self._command_instances[cmd_class.command_type] = cmd_class(cmd_class.command_type)

    async def execute(
        self,
        command_type: str,
        params: dict,
        target: str,
        executor_id: str,
    ) -> dict[str, Any]:
        executor = self.role_manager.get_user(executor_id)
        if not executor:
            return {"status": "error", "message": "Executor not found"}

        command_def = CommandRegistry.get_command(command_type)
        if not command_def:
            return {"status": "error", "message": f"Unknown command: {command_type}"}

        for permission in command_def.required_permissions:
            if not executor.has_permission(permission):
                return {"status": "error", "message": f"Permission denied: {permission.value}"}

        command = self._command_instances.get(command_type)
        if not command:
            return {"status": "error", "message": "Command not implemented"}

        is_valid, error = command.validate(params)
        if not is_valid:
            return {"status": "error", "message": error}

        try:
            result = await command.execute(params, target, executor)
            result["executed_by"] = executor.username
            result["timestamp"] = int(time.time())
            return result
        except Exception as e:
            logger.error(f"Command execution error: {e}")
            return {"status": "error", "message": str(e)}
