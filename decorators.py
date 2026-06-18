from functools import wraps

from flask import abort
from flask_login import current_user


def roles_required(*roles):
    """Restringe una vista a ciertos roles. Uso: @roles_required('admin')"""

    def decorador(f):
        @wraps(f)
        def envoltura(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.rol not in roles:
                abort(403)
            return f(*args, **kwargs)

        return envoltura

    return decorador


def admin_required(f):
    return roles_required("admin")(f)
