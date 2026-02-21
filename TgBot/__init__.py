from .middlewares.db_check import DbSessionMiddleware
from .middlewares.throttled import ThrottlingMiddleware

from .handlers.user.user import user_router
from .handlers.user.profile import profile_router
from .handlers.admin.admin import admin_router