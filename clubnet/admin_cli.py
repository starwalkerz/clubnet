"""Admin CLI tool for ClubNet"""

import asyncio
import argparse
import json
import sys
from typing import Optional

from config import load_config
from admin.roles import RoleManager, Role, AdminUser, Permission
from admin.commands import CommandExecutor
from admin.auth import AuthManager
from protocol.messages import ClubNetMessage, MessageType, CommandPayload


class AdminCLI:
    def __init__(self, config_path: Optional[str] = None):
        self.config = load_config(config_path)
        self.role_manager = RoleManager()
        self.auth_manager = AuthManager(self.role_manager)
        self.command_executor = CommandExecutor(self.role_manager)
        self._setup_default_admin()

    def _setup_default_admin(self) -> None:
        root_user = self.role_manager.create_root_user(
            user_id="root_001",
            username="root",
            coldkey="",
        )
        print(f"Root user created: {root_user.username} (ID: {root_user.user_id})")

    def login(self, username: str) -> Optional[str]:
        user = self.role_manager.get_user_by_username(username)
        if not user:
            print(f"User not found: {username}")
            return None
        
        token = self.auth_manager.create_token(user.user_id)
        if token:
            print(f"Logged in as {username}")
            return token.token
        return None

    def logout(self, token: str) -> bool:
        return self.auth_manager.revoke_token(token)

    def whoami(self, token: str) -> Optional[AdminUser]:
        auth_token = self.auth_manager.validate_token(token)
        if auth_token:
            return self.role_manager.get_user(auth_token.user_id)
        return None

    async def execute_command(
        self,
        token: str,
        command_type: str,
        params: dict,
        target: str = "all",
    ) -> dict:
        auth_token = self.auth_manager.validate_token(token)
        if not auth_token:
            return {"status": "error", "message": "Invalid token"}

        result = await self.command_executor.execute(
            command_type=command_type,
            params=params,
            target=target,
            executor_id=auth_token.user_id,
        )
        return result

    def add_user(
        self,
        admin_id: str,
        username: str,
        role: Role,
        coldkey: str = "",
    ) -> Optional[AdminUser]:
        admin = self.role_manager.get_user(admin_id)
        if not admin or not admin.can_manage_role(role):
            print(f"Not authorized to create users with role: {role.value}")
            return None

        user = AdminUser(
            user_id=f"{role.value}_{username}",
            username=username,
            role=role,
            coldkey=coldkey,
        )
        
        if self.role_manager.add_user(user):
            print(f"User created: {username} ({role.value})")
            return user
        else:
            print(f"User already exists: {username}")
            return None

    def list_users(self) -> list[dict]:
        return [
            {
                "user_id": u.user_id,
                "username": u.username,
                "role": u.role.value,
                "is_active": u.is_active,
            }
            for u in self.role_manager.get_all_users()
        ]

    def get_stats(self) -> dict:
        return {
            "users": self.role_manager.get_stats(),
            "auth": self.auth_manager.get_stats(),
            "commands": len(self.command_executor._command_instances),
        }


async def interactive_mode(cli: AdminCLI):
    print("\n=== ClubNet Admin CLI ===")
    print("Commands: login, logout, whoami, users, add, execute, stats, help, exit\n")
    
    token = None
    running = True

    while running:
        try:
            cmd = input("admin> ").strip().split()
            if not cmd:
                continue

            command = cmd[0].lower()

            if command == "exit":
                running = False
                print("Goodbye!")

            elif command == "help":
                print("""
Available commands:
  login <username>           - Login as a user
  logout                      - Logout current session
  whoami                      - Show current user
  users                       - List all users
  add <username> <role>       - Add new user (role: administrator, observer)
  execute <type> <params>     - Execute a command
  stats                       - Show system statistics
  help                        - Show this help
                """)

            elif command == "login":
                if len(cmd) < 2:
                    print("Usage: login <username>")
                    continue
                token = cli.login(cmd[1])

            elif command == "logout":
                if token:
                    cli.logout(token)
                    token = None
                    print("Logged out")
                else:
                    print("Not logged in")

            elif command == "whoami":
                if not token:
                    print("Not logged in")
                else:
                    user = cli.whoami(token)
                    if user:
                        print(f"Logged in as: {user.username} ({user.role.value})")
                    else:
                        print("Session expired")

            elif command == "users":
                users = cli.list_users()
                print("\nUsers:")
                for u in users:
                    print(f"  {u['username']} - {u['role']} ({u['user_id']})")

            elif command == "add":
                if len(cmd) < 3:
                    print("Usage: add <username> <role>")
                    continue
                try:
                    role = Role(cmd[2].lower())
                    if not token:
                        print("Please login first")
                        continue
                    user = cli.whoami(token)
                    if not user:
                        print("Please login first")
                        continue
                    cli.add_user(user.user_id, cmd[1], role)
                except ValueError:
                    print(f"Invalid role: {cmd[2]}. Use: administrator, observer")

            elif command == "execute":
                if not token:
                    print("Please login first")
                    continue
                if len(cmd) < 2:
                    print("Usage: execute <command_type> [params_json]")
                    continue
                
                params = {}
                if len(cmd) > 2:
                    try:
                        params = json.loads(" ".join(cmd[2:]))
                    except json.JSONDecodeError:
                        print("Invalid JSON parameters")
                        continue
                
                result = await cli.execute_command(token, cmd[1], params)
                print(json.dumps(result, indent=2))

            elif command == "stats":
                stats = cli.get_stats()
                print(json.dumps(stats, indent=2))

            else:
                print(f"Unknown command: {command}")

        except KeyboardInterrupt:
            print("\nUse 'exit' to quit")
        except EOFError:
            break

    if token:
        cli.logout(token)


def main():
    parser = argparse.ArgumentParser(description="ClubNet Admin CLI")
    parser.add_argument("--config", "-c", type=str, help="Config file path")
    parser.add_argument("--interactive", "-i", action="store_true", help="Interactive mode")
    parser.add_argument("--login", type=str, help="Login as user")
    parser.add_argument("--users", action="store_true", help="List users")
    parser.add_argument("--stats", action="store_true", help="Show statistics")
    args = parser.parse_args()

    cli = AdminCLI(args.config)

    if args.login:
        token = cli.login(args.login)
        if token:
            print(f"Token: {token}")
        sys.exit(0)

    if args.users:
        users = cli.list_users()
        print(json.dumps(users, indent=2))
        sys.exit(0)

    if args.stats:
        stats = cli.get_stats()
        print(json.dumps(stats, indent=2))
        sys.exit(0)

    if args.interactive or not any([args.login, args.users, args.stats]):
        asyncio.run(interactive_mode(cli))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
