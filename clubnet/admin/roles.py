"""Role definitions for ClubNet admin system"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Set, Optional


class Role(Enum):
    ROOT = "root"
    ADMINISTRATOR = "administrator"
    OBSERVER = "observer"


class Permission(Enum):
    MANAGE_ROLES = "manage_roles"
    MANAGE_NODES = "manage_nodes"
    EXECUTE_COMMANDS = "execute_commands"
    VIEW_LOGS = "view_logs"
    VIEW_STATE = "view_state"
    CONFIGURE_SENSORS = "configure_sensors"
    MANAGE_MEMBERSHIP = "manage_membership"
    REQUEST_AGENT_LOGS = "request_agent_logs"
    MANAGE_AGENT_SUSPENSION = "manage_agent_suspension"
    MANAGE_FEES = "manage_fees"
    VIEW_EXPERT_INSIGHTS = "view_expert_insights"
    MANAGE_INTERVENTIONS = "manage_interventions"
    EXPERT_COORDINATION = "expert_coordination"
    VIEW_RAW_DATA = "view_raw_data"


ROLE_PERMISSIONS = {
    Role.ROOT: {
        Permission.MANAGE_ROLES,
        Permission.MANAGE_NODES,
        Permission.EXECUTE_COMMANDS,
        Permission.VIEW_LOGS,
        Permission.VIEW_STATE,
        Permission.CONFIGURE_SENSORS,
        Permission.MANAGE_MEMBERSHIP,
        Permission.REQUEST_AGENT_LOGS,
        Permission.MANAGE_AGENT_SUSPENSION,
        Permission.MANAGE_FEES,
        Permission.VIEW_EXPERT_INSIGHTS,
        Permission.MANAGE_INTERVENTIONS,
        Permission.EXPERT_COORDINATION,
        Permission.VIEW_RAW_DATA,
    },
    Role.ADMINISTRATOR: {
        Permission.MANAGE_NODES,
        Permission.EXECUTE_COMMANDS,
        Permission.VIEW_LOGS,
        Permission.VIEW_STATE,
        Permission.CONFIGURE_SENSORS,
        Permission.MANAGE_MEMBERSHIP,
        Permission.REQUEST_AGENT_LOGS,
        Permission.MANAGE_AGENT_SUSPENSION,
        Permission.VIEW_EXPERT_INSIGHTS,
        Permission.EXPERT_COORDINATION,
    },
    Role.OBSERVER: {
        Permission.VIEW_LOGS,
        Permission.VIEW_STATE,
        Permission.VIEW_EXPERT_INSIGHTS,
    },
}


@dataclass
class AdminUser:
    user_id: str
    username: str
    role: Role
    coldkey: str = ""
    permissions: Set[Permission] = field(default_factory=set)
    created_at: int = 0
    is_active: bool = True

    def __post_init__(self):
        if not self.permissions:
            self.permissions = ROLE_PERMISSIONS.get(self.role, set())

    def has_permission(self, permission: Permission) -> bool:
        return permission in self.permissions or Role.ROOT in {self.role}

    def can_manage_role(self, target_role: Role) -> bool:
        if self.role == Role.ROOT:
            return True
        if target_role == Role.ROOT:
            return False
        return self.role.value > target_role.value


class RoleManager:
    def __init__(self):
        self._users: dict[str, AdminUser] = {}
        self._users_by_role: dict[Role, set[str]] = {
            Role.ROOT: set(),
            Role.ADMINISTRATOR: set(),
            Role.OBSERVER: set(),
        }

    def add_user(self, user: AdminUser) -> bool:
        if user.user_id in self._users:
            return False
        
        self._users[user.user_id] = user
        self._users_by_role[user.role].add(user.user_id)
        return True

    def remove_user(self, user_id: str) -> bool:
        if user_id not in self._users:
            return False
        
        user = self._users[user_id]
        self._users_by_role[user.role].discard(user_id)
        del self._users[user_id]
        return True

    def get_user(self, user_id: str) -> Optional[AdminUser]:
        return self._users.get(user_id)

    def get_user_by_username(self, username: str) -> Optional[AdminUser]:
        for user in self._users.values():
            if user.username == username:
                return user
        return None

    def get_users_by_role(self, role: Role) -> list[AdminUser]:
        return [self._users[uid] for uid in self._users_by_role[role] if uid in self._users]

    def update_user_role(self, user_id: str, new_role: Role, updated_by: str) -> bool:
        updater = self.get_user(updated_by)
        if not updater or not updater.can_manage_role(new_role):
            return False
        
        user = self.get_user(user_id)
        if not user:
            return False
        
        if not updater.can_manage_role(user.role):
            return False
        
        self._users_by_role[user.role].discard(user_id)
        user.role = new_role
        user.permissions = ROLE_PERMISSIONS[new_role]
        self._users_by_role[new_role].add(user_id)
        return True

    def get_all_users(self) -> list[AdminUser]:
        return list(self._users.values())

    def get_stats(self) -> dict:
        return {
            "total_users": len(self._users),
            "by_role": {
                role.value: len(users) for role, users in self._users_by_role.items()
            },
        }

    def create_root_user(self, user_id: str, username: str, coldkey: str = "") -> AdminUser:
        user = AdminUser(
            user_id=user_id,
            username=username,
            role=Role.ROOT,
            coldkey=coldkey,
            created_at=0,
        )
        self.add_user(user)
        return user
