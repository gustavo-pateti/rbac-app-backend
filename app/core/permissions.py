# app/core/permissions.py
from app.core.roles import RoleName

ROLE_PERMISSIONS: dict[str, list[str]] = {
    RoleName.ADMIN: ["*"],
    RoleName.WRITER: ["book:read", "book:create", "book:write", "book:publish", "chapter:create", "chapter:edit", "comment:create", "club:create"],
    RoleName.READER: ["book:read", "comment:create", "club:join", "annotation:create"],
}

def has_permission(user_roles: list[str], required_permissions: list[str], any_of: bool = False) -> bool:
    """
    Checks if user roles grant the required permissions.
    :param any_of: If True, returns True if at least one permission is met (OR).
                   If False, returns True only if all permissions are met (AND).
    """
    granted_list = []
    
    for req in required_permissions:
        is_granted = False
        for role in user_roles:
            permissions = ROLE_PERMISSIONS.get(role, [])
            if req in permissions or "*" in permissions:
                is_granted = True
                break
        granted_list.append(is_granted)

    return any(granted_list) if any_of else all(granted_list)