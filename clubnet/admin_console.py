"""Console-based Admin UI for ClubNet"""

import asyncio
import argparse
import json
import sys
import os
from typing import Optional, Callable
from dataclasses import dataclass
from enum import Enum
from datetime import datetime

from config import load_config
from admin.roles import RoleManager, Role, AdminUser, Permission
from admin.commands import CommandExecutor, CommandRegistry
from admin.auth import AuthManager
from admin.fees import FeeManager
from protocol.messages import ClubNetMessage, MessageType


@dataclass
class MenuItem:
    command: str
    description: str
    handler: Callable
    requires_login: bool = True


class ConsoleColors:
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"


class AdminConsole:
    PROMPT_COLOR = ConsoleColors.CYAN
    ERROR_COLOR = ConsoleColors.RED
    SUCCESS_COLOR = ConsoleColors.GREEN
    WARNING_COLOR = ConsoleColors.YELLOW
    INFO_COLOR = ConsoleColors.BLUE

    def __init__(self, config_path: Optional[str] = None):
        self.config = load_config(config_path)
        self.role_manager = RoleManager()
        self.auth_manager = AuthManager(self.role_manager)
        self.command_executor = CommandExecutor(self.role_manager)
        self.fee_manager = FeeManager()
        self._token: Optional[str] = None
        self._current_user: Optional[AdminUser] = None
        self._request_log_cache: dict[str, dict] = {}
        self._setup_default_admin()
        self._setup_default_administrators()

    def _setup_default_admin(self) -> None:
        existing = self.role_manager.get_user_by_username("root")
        if not existing:
            root_user = self.role_manager.create_root_user(
                user_id="root_001",
                username="root",
                coldkey="",
            )
            self._print_success(f"Root user created: {root_user.username}")

    def _setup_default_administrators(self) -> None:
        admin = AdminUser(
            user_id="admin_001",
            username="admin",
            role=Role.ADMINISTRATOR,
            coldkey="",
        )
        if self.role_manager.add_user(admin):
            self._print_info("Default administrator 'admin' created")

        observer = AdminUser(
            user_id="observer_001",
            username="observer",
            role=Role.OBSERVER,
            coldkey="",
        )
        if self.role_manager.add_user(observer):
            self._print_info("Default observer 'observer' created")

    def _print(self, text: str, color: str = "") -> None:
        if os.getenv("NO_COLOR"):
            print(text)
        else:
            print(f"{color}{text}{ConsoleColors.RESET}")

    def _print_header(self, text: str) -> None:
        print()
        self._print(f"  {text}  ", ConsoleColors.BOLD + ConsoleColors.HEADER)
        print()

    def _print_success(self, text: str) -> None:
        self._print(f"[+] {text}", self.SUCCESS_COLOR)

    def _print_error(self, text: str) -> None:
        self._print(f"[-] {text}", self.ERROR_COLOR)

    def _print_warning(self, text: str) -> None:
        self._print(f"[!] {text}", self.WARNING_COLOR)

    def _print_info(self, text: str) -> None:
        self._print(f"[*] {text}", self.INFO_COLOR)

    def _get_prompt(self) -> str:
        if self._current_user:
            user_color = ConsoleColors.GREEN if self._current_user.role == Role.ROOT else ConsoleColors.YELLOW
            user_str = f"{self._current_user.username}"
            if os.getenv("NO_COLOR"):
                return f"[{user_str}] clubnet> "
            return f"[{user_color}{user_str}{ConsoleColors.RESET}] clubnet> "
        return f"{self.PROMPT_COLOR}guest{ConsoleColors.RESET}> "

    def _is_logged_in(self) -> bool:
        if not self._token or not self._current_user:
            self._print_error("You must be logged in to use this command")
            return False
        return True

    def cmd_login(self, args: list) -> bool:
        if len(args) < 1:
            self._print_error("Usage: login <username>")
            return True

        username = args[0]
        user = self.role_manager.get_user_by_username(username)
        if not user:
            self._print_error(f"User not found: {username}")
            return True

        token = self.auth_manager.create_token(user.user_id)
        if token:
            self._token = token.token
            self._current_user = user
            self._print_success(f"Logged in as {username} ({user.role.value})")
            self._print_info(f"Token expires in {self.auth_manager._token_expiry} seconds")
        else:
            self._print_error("Failed to create token")
        return True

    def cmd_logout(self, args: list) -> bool:
        if not self._token:
            self._print_warning("Not logged in")
            return True

        self.auth_manager.revoke_token(self._token)
        self._print_success("Logged out")
        self._token = None
        self._current_user = None
        return True

    def cmd_whoami(self, args: list) -> bool:
        if not self._current_user:
            self._print_info("Not logged in")
            return True

        user = self._current_user
        print()
        print(f"  Username: {user.username}")
        print(f"  User ID:  {user.user_id}")
        print(f"  Role:     {user.role.value}")
        print(f"  Active:   {user.is_active}")
        print(f"  Permissions:")
        for perm in user.permissions:
            print(f"    - {perm.value}")
        print()
        return True

    def cmd_users(self, args: list) -> bool:
        users = self.role_manager.get_all_users()
        print()
        print(f"  {'Username':<15} {'Role':<15} {'User ID':<20} {'Active'}")
        print(f"  {'-'*15} {'-'*15} {'-'*20} {'-'*6}")
        for u in users:
            active = "Yes" if u.is_active else "No"
            print(f"  {u.username:<15} {u.role.value:<15} {u.user_id:<20} {active}")
        print()
        return True

    def cmd_add_user(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if len(args) < 2:
            self._print_error("Usage: adduser <username> <role>")
            self._print_info("Roles: administrator, observer")
            return True

        username = args[0]
        try:
            role = Role(args[1].lower())
        except ValueError:
            self._print_error(f"Invalid role: {args[1]}")
            self._print_info("Valid roles: administrator, observer")
            return True

        if role == Role.ROOT:
            self._print_error("Cannot create root users via CLI")
            return True

        if not self._current_user.can_manage_role(role):
            self._print_error("Not authorized to create users with this role")
            return True

        user = AdminUser(
            user_id=f"{role.value}_{username}",
            username=username,
            role=role,
            coldkey="",
        )

        if self.role_manager.add_user(user):
            self._print_success(f"User created: {username} ({role.value})")
        else:
            self._print_error(f"User already exists: {username}")
        return True

    def cmd_subscribe_agent(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if len(args) < 2:
            self._print_error("Usage: subscribe <agent_id> <node_id>")
            return True

        agent_id, node_id = args[0], args[1]
        
        async def do_subscribe():
            result = await self.command_executor.execute(
                command_type="SUBSCRIBE_AGENT",
                params={"agent_id": agent_id, "node_id": node_id},
                target=node_id,
                executor_id=self._current_user.user_id,
            )
            return result

        result = asyncio.run(do_subscribe())
        if result.get("status") == "approved":
            self._print_success(f"Agent {agent_id} subscription approved")
        else:
            self._print_error(f"Failed: {result.get('message', 'Unknown error')}")
        return True

    def cmd_unsubscribe_agent(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if len(args) < 2:
            self._print_error("Usage: unsubscribe <agent_id> <node_id> [reason]")
            return True

        agent_id, node_id = args[0], args[1]
        reason = args[2] if len(args) > 2 else "admin request"
        
        async def do_unsubscribe():
            result = await self.command_executor.execute(
                command_type="UNSUBSCRIBE_AGENT",
                params={"agent_id": agent_id, "node_id": node_id, "reason": reason},
                target=node_id,
                executor_id=self._current_user.user_id,
            )
            return result

        result = asyncio.run(do_unsubscribe())
        if result.get("status") == "approved":
            self._print_success(f"Agent {agent_id} unsubscription approved")
        else:
            self._print_error(f"Failed: {result.get('message', 'Unknown error')}")
        return True

    def cmd_request_logs(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if len(args) < 2:
            self._print_error("Usage: reqlogs <agent_id> <node_id> [level] [limit]")
            self._print_info("Levels: DEBUG, INFO, WARNING, ERROR, CRITICAL")
            return True

        agent_id, node_id = args[0], args[1]
        level = args[2] if len(args) > 2 else None
        limit = int(args[3]) if len(args) > 3 else 100
        
        async def do_request():
            result = await self.command_executor.execute(
                command_type="REQUEST_AGENT_LOGS",
                params={
                    "agent_id": agent_id,
                    "node_id": node_id,
                    "level": level,
                    "limit": limit,
                },
                target=node_id,
                executor_id=self._current_user.user_id,
            )
            return result

        result = asyncio.run(do_request())
        if result.get("status") == "requested":
            request_id = result.get("request_id")
            self._request_log_cache[request_id] = result
            self._print_success(f"Log request submitted (ID: {request_id})")
            self._print_info("Use 'printlogs <request_id>' to view logs")
        else:
            self._print_error(f"Failed: {result.get('message', 'Unknown error')}")
        return True

    def cmd_print_logs(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if len(args) < 1:
            self._print_error("Usage: printlogs <request_id>")
            return True

        request_id = args[0]
        
        async def do_print():
            result = await self.command_executor.execute(
                command_type="PRINT_AGENT_LOGS",
                params={
                    "request_id": request_id,
                    "agent_id": self._request_log_cache.get(request_id, {}).get("agent_id", "unknown"),
                },
                target="all",
                executor_id=self._current_user.user_id,
            )
            return result

        result = asyncio.run(do_print())
        if result.get("status") == "printing":
            cached = self._request_log_cache.get(request_id, {})
            agent_id = cached.get("agent_id", "unknown")
            node_id = cached.get("node_id", "unknown")
            filters = cached.get("filters", {})
            
            self._print_header(f"Agent Logs: {agent_id} (Node: {node_id})")
            print(f"  Request ID: {request_id}")
            print(f"  Filters: {json.dumps(filters, indent=4)}")
            print(f"  Requested by: {self._current_user.username}")
            print()
            self._print_info("Simulated log output:")
            print("  [INFO] 10:30:00 - Agent initialized")
            print("  [INFO] 10:30:05 - Sensor hub started")
            print("  [INFO] 10:30:10 - Gossip protocol active")
            print("  [DEBUG] 10:30:15 - State updated: sensors=4")
            print("  [INFO] 10:30:20 - Inference cycle complete")
            print()
        else:
            self._print_error(f"Failed: {result.get('message', 'Unknown error')}")
        return True

    def cmd_suspend_agent(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if len(args) < 2:
            self._print_error("Usage: suspend <agent_id> <node_id> [reason] [duration]")
            self._print_info("Duration is in seconds (0 = indefinite)")
            return True

        agent_id, node_id = args[0], args[1]
        reason = args[2] if len(args) > 2 else "admin action"
        duration = int(args[3]) if len(args) > 3 else 0
        
        async def do_suspend():
            result = await self.command_executor.execute(
                command_type="SUSPEND_AGENT",
                params={
                    "agent_id": agent_id,
                    "node_id": node_id,
                    "reason": reason,
                    "duration": duration,
                },
                target=node_id,
                executor_id=self._current_user.user_id,
            )
            return result

        result = asyncio.run(do_suspend())
        if result.get("status") == "suspended":
            self._print_warning(f"Agent {agent_id} SUSPENDED")
            if result.get("duration") == "indefinite":
                self._print_warning("Duration: INDEFINITE")
            else:
                self._print_warning(f"Duration: {result.get('duration')} seconds")
        else:
            self._print_error(f"Failed: {result.get('message', 'Unknown error')}")
        return True

    def cmd_unsuspend_agent(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if len(args) < 2:
            self._print_error("Usage: unsuspend <agent_id> <node_id>")
            return True

        agent_id, node_id = args[0], args[1]
        
        async def do_unsuspend():
            result = await self.command_executor.execute(
                command_type="UNSUSPEND_AGENT",
                params={"agent_id": agent_id, "node_id": node_id},
                target=node_id,
                executor_id=self._current_user.user_id,
            )
            return result

        result = asyncio.run(do_unsuspend())
        if result.get("status") == "unsuspended":
            self._print_success(f"Agent {agent_id} UNSUSPENDED")
        else:
            self._print_error(f"Failed: {result.get('message', 'Unknown error')}")
        return True

    def cmd_set_tx_fee(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if self._current_user.role != Role.ROOT:
            self._print_error("Only ROOT can set transaction fees")
            return True

        if len(args) < 1:
            self._print_error("Usage: settxfee <percentage>")
            self._print_info("Example: settxfee 2.5 (sets 2.5% fee)")
            return True

        try:
            percentage = float(args[0])
        except ValueError:
            self._print_error("Percentage must be a number")
            return True

        success, message = self.fee_manager.set_tx_fee_percentage(percentage, self._current_user.username)
        if success:
            self._print_success(message)
        else:
            self._print_error(message)
        return True

    def cmd_get_fees(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        fees = self.fee_manager.get_current_fees()
        stats = self.fee_manager.get_fee_stats()

        print()
        self._print_header("Current Fee Structure")
        print(f"  TX Fee Percentage:     {fees.tx_fee_percentage}%")
        print(f"  Subscription Fee:      {fees.subscription_fee}")
        print(f"  Unsubscription Fee:    {fees.unsubscription_fee}")
        print(f"  Per-Message Fee:       {fees.per_message_fee}")
        print(f"  Per-Inference Fee:     {fees.per_inference_fee}")
        print(f"  Daily Subscription:     {fees.daily_subscription}")
        print()
        self._print_header("Fee Statistics")
        print(f"  Fees Locked:          {'Yes' if stats['is_locked'] else 'No'}")
        print(f"  Total Transactions:    {stats['total_transactions']}")
        print(f"  Total Fees Collected:  {stats['total_fees_collected']}")
        print()
        return True

    def cmd_credit_agent(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if self._current_user.role != Role.ROOT:
            self._print_error("Only ROOT can credit agent accounts")
            return True

        if len(args) < 2:
            self._print_error("Usage: credit <agent_id> <amount>")
            return True

        agent_id, amount_str = args[0], args[1]
        try:
            amount = float(amount_str)
        except ValueError:
            self._print_error("Amount must be a number")
            return True

        success, message = self.fee_manager.credit_agent(agent_id, amount)
        if success:
            new_balance = self.fee_manager.get_agent_balance(agent_id)
            self._print_success(f"Credited {amount} to {agent_id}")
            self._print_info(f"New balance: {new_balance}")
        else:
            self._print_error(message)
        return True

    def cmd_agent_balance(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if len(args) < 1:
            self._print_error("Usage: balance <agent_id>")
            return True

        agent_id = args[0]
        balance = self.fee_manager.get_agent_balance(agent_id)
        transactions = self.fee_manager.get_agent_transactions(agent_id)

        print()
        print(f"  Agent ID:             {agent_id}")
        print(f"  Current Balance:       {balance}")
        print(f"  Transaction Count:     {len(transactions)}")
        print()

        if transactions:
            print(f"  Recent Transactions:")
            print(f"  {'ID':<25} {'Operation':<15} {'Amount':<12} {'Fee':<12} {'Status'}")
            print(f"  {'-'*25} {'-'*15} {'-'*12} {'-'*12} {'-'*10}")
            for tx in transactions[-5:]:
                print(f"  {tx.transaction_id:<25} {tx.operation:<15} {tx.amount:<12} {tx.fee_amount:<12} {tx.status}")
        print()
        return True

    def cmd_lock_fees(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if self._current_user.role != Role.ROOT:
            self._print_error("Only ROOT can lock/unlock fees")
            return True

        self.fee_manager.lock_fees(self._current_user.username)
        self._print_success("Fees locked")
        return True

    def cmd_unlock_fees(self, args: list) -> bool:
        if not self._is_logged_in():
            return True

        if self._current_user.role != Role.ROOT:
            self._print_error("Only ROOT can lock/unlock fees")
            return True

        self.fee_manager.unlock_fees(self._current_user.username)
        self._print_success("Fees unlocked")
        return True

    def cmd_list_commands(self, args: list) -> bool:
        commands = CommandRegistry.get_all_commands()
        print()
        print(f"  {'Command':<25} {'Description'}")
        print(f"  {'-'*25} {'-'*50}")
        for cmd_type, defn in sorted(commands.items()):
            print(f"  {cmd_type:<25} {defn.description}")
        print()
        return True

    def cmd_stats(self, args: list) -> bool:
        stats = {
            "users": self.role_manager.get_stats(),
            "auth": self.auth_manager.get_stats(),
            "commands": len(self.command_executor._command_instances),
            "pending_log_requests": len(self._request_log_cache),
        }
        print()
        print(f"  System Statistics")
        print(f"  {'-'*40}")
        print(f"  Total Users: {stats['users']['total_users']}")
        for role, count in stats['users']['by_role'].items():
            print(f"    {role}: {count}")
        print(f"  Active Tokens: {stats['auth']['active_tokens']}")
        print(f"  Commands Registered: {stats['commands']}")
        print(f"  Pending Log Requests: {stats['pending_log_requests']}")
        print()
        return True

    def cmd_help(self, args: list) -> bool:
        self._print_header("ClubNet Admin Console - Help")
        
        print(f"  {ConsoleColors.BOLD}Account Commands:{ConsoleColors.RESET}")
        print(f"    login <username>       - Login as a user")
        print(f"    logout                 - Logout current session")
        print(f"    whoami                 - Show current user info")
        print(f"    users                  - List all users")
        print(f"    adduser <name> <role>  - Add new user (admin/observer)")
        print()
        
        print(f"  {ConsoleColors.BOLD}Agent Management:{ConsoleColors.RESET}")
        print(f"    subscribe <aid> <nid>        - Approve agent subscription")
        print(f"    unsubscribe <aid> <nid> [r]  - Approve agent unsubscription")
        print(f"    reqlogs <aid> <nid> [l] [n]  - Request agent logs")
        print(f"    printlogs <req_id>           - Print requested logs")
        print(f"    suspend <aid> <nid> [r] [d] - Suspend agent")
        print(f"    unsuspend <aid> <nid>        - Unsuspend agent")
        print()
        print(f"    {ConsoleColors.DIM}<aid> = agent_id, <nid> = node_id{ConsoleColors.RESET}")
        print(f"    {ConsoleColors.DIM}<r> = reason, <d> = duration (seconds){ConsoleColors.RESET}")
        print(f"    {ConsoleColors.DIM}<l> = log level, <n> = limit{ConsoleColors.RESET}")
        print()
        
        print(f"  {ConsoleColors.BOLD}System Commands:{ConsoleColors.RESET}")
        print(f"    commands    - List all available commands")
        print(f"    stats       - Show system statistics")
        print(f"    clear       - Clear screen")
        print(f"    exit        - Exit the console")
        print(f"    help        - Show this help message")
        print()
        return True

    def cmd_clear(self, args: list) -> bool:
        os.system('cls' if os.name == 'nt' else 'clear')
        return True

    def cmd_exit(self, args: list) -> bool:
        if self._token:
            self.auth_manager.revoke_token(self._token)
        self._print_info("Goodbye!")
        return False

    def run(self) -> None:
        self._print_header("ClubNet Admin Console")
        self._print_info("Type 'help' for available commands")
        self._print_info("Default users: root, admin, observer")
        print()

        commands = {
            "login": (self.cmd_login, True, "login <username>"),
            "logout": (self.cmd_logout, False, "logout"),
            "whoami": (self.cmd_whoami, True, "whoami"),
            "users": (self.cmd_users, True, "users"),
            "adduser": (self.cmd_add_user, True, "adduser <username> <role>"),
            "subscribe": (self.cmd_subscribe_agent, True, "subscribe <agent_id> <node_id>"),
            "unsubscribe": (self.cmd_unsubscribe_agent, True, "unsubscribe <agent_id> <node_id> [reason]"),
            "reqlogs": (self.cmd_request_logs, True, "reqlogs <agent_id> <node_id> [level] [limit]"),
            "printlogs": (self.cmd_print_logs, True, "printlogs <request_id>"),
            "suspend": (self.cmd_suspend_agent, True, "suspend <agent_id> <node_id> [reason] [duration]"),
            "unsuspend": (self.cmd_unsuspend_agent, True, "unsuspend <agent_id> <node_id>"),
            "settxfee": (self.cmd_set_tx_fee, True, "settxfee <percentage> (ROOT only)"),
            "fees": (self.cmd_get_fees, True, "fees - View fee structure"),
            "credit": (self.cmd_credit_agent, True, "credit <agent_id> <amount> (ROOT only)"),
            "balance": (self.cmd_agent_balance, True, "balance <agent_id> - View agent balance"),
            "lockfees": (self.cmd_lock_fees, True, "lockfees (ROOT only)"),
            "unlockfees": (self.cmd_unlock_fees, True, "unlockfees (ROOT only)"),
            "commands": (self.cmd_list_commands, True, "commands"),
            "stats": (self.cmd_stats, True, "stats"),
            "clear": (self.cmd_clear, False, "clear"),
            "exit": (self.cmd_exit, False, "exit"),
            "quit": (self.cmd_exit, False, "quit"),
            "help": (self.cmd_help, False, "help"),
        }

        running = True
        while running:
            try:
                prompt = self._get_prompt()
                user_input = input(prompt).strip()

                if not user_input:
                    continue

                parts = user_input.split()
                cmd = parts[0].lower()
                args = parts[1:]

                if cmd in commands:
                    handler, requires_login, _ = commands[cmd]
                    
                    if requires_login and not self._token:
                        self._print_error("You must be logged in to use this command")
                        continue
                    
                    try:
                        result = handler(args)
                        if result is False:
                            running = False
                    except Exception as e:
                        self._print_error(f"Command error: {e}")
                else:
                    self._print_error(f"Unknown command: {cmd}")
                    self._print_info("Type 'help' for available commands")

            except KeyboardInterrupt:
                print()
                self._print_warning("Use 'exit' to quit")
            except EOFError:
                print()
                break

        if self._token:
            self.auth_manager.revoke_token(self._token)


def main():
    parser = argparse.ArgumentParser(
        description="ClubNet Admin Console",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  clubnetadmin login root
  clubnetadmin login admin
  clubnetadmin subscribe agent_001 node_001
  clubnetadmin reqlogs agent_001 node_001 INFO 50
  clubnetadmin printlogs abc123
  clubnetadmin suspend agent_001 node_001 "Policy violation" 3600
  clubnetadmin unsuspend agent_001 node_001
        """
    )
    parser.add_argument("--config", "-c", type=str, help="Path to configuration file")
    args = parser.parse_args()

    console = AdminConsole(args.config)
    console.run()


if __name__ == "__main__":
    main()
