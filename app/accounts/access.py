"""
Flask decorators for authentication and authorization
"""

from functools import wraps
from flask import request, jsonify, g
import structlog

from app.accounts.tokens import verify_token
from app.accounts.service import AuthService

logger = structlog.get_logger(__name__)


def require_auth(f):
    """
    Decorator to require authentication.
    Validates JWT token and adds user info to Flask g object.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        
        if not auth_header:
            logger.warning("Missing Authorization header")
            return jsonify({'error': 'Missing authorization header'}), 401
        
        # Extract token from "Bearer <token>"
        parts = auth_header.split()
        
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            logger.warning("Invalid Authorization header format")
            return jsonify({'error': 'Invalid authorization header format'}), 401
        
        token = parts[1]
        
        # Verify token
        payload = verify_token(token, token_type="access")
        
        if not payload:
            logger.warning("Invalid or expired token")
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Get user from database
        user_id = payload.get('sub')
        user = AuthService.get_user_by_id(user_id)
        
        if not user:
            logger.warning("User not found", user_id=user_id)
            return jsonify({'error': 'User not found'}), 401
        
        if not user.get('is_active'):
            logger.warning("Inactive user attempted access", user_id=user_id)
            return jsonify({'error': 'Account is inactive'}), 403
        
        # Add user to Flask g object
        g.current_user = user
        family_id = payload.get('sid')
        if not family_id or not AuthService.is_live_session(user_id, family_id):
            return jsonify(error='Invalid or expired session'), 401
        g.session_family = family_id
        g.user_id = user_id
        
        logger.debug("Request authenticated", user_id=user_id)
        
        return f(*args, **kwargs)
    
    return decorated_function


def require_role(*allowed_roles):
    """
    Decorator to require specific role(s).
    Must be used after @require_auth decorator.
    
    Usage:
        @require_role('ADMIN')
        @require_role('ADMIN', 'NORMAL_USER')
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Check if user is authenticated
            if not hasattr(g, 'current_user'):
                logger.error("require_role used without require_auth")
                return jsonify({'error': 'Authentication required'}), 401
            
            user_role = g.current_user.get('role')
            
            if user_role not in allowed_roles:
                logger.warning(
                    "Insufficient permissions",
                    user_id=g.user_id,
                    user_role=user_role,
                    required_roles=allowed_roles
                )
                return jsonify({
                    'error': 'Insufficient permissions',
                    'required_roles': list(allowed_roles),
                    'your_role': user_role
                }), 403
            
            logger.debug("Role check passed", user_id=g.user_id, role=user_role)
            
            return f(*args, **kwargs)
        
        return decorated_function
    
    return decorator


def admin_only(f):
    """
    Convenience decorator for admin-only routes.
    Equivalent to @require_role('ADMIN')
    """
    return require_role('ADMIN')(f)
