"""
Avatar utility for generating initials-based avatars
"""
import hashlib
from typing import Optional, Tuple


class AvatarGenerator:
    """Generate avatar initials and colors based on user data"""
    
    # Theme-consistent gradient color combinations
    GRADIENT_COLORS = [
        ("from-purple-500", "to-pink-500"),      # Primary gradient
        ("from-blue-500", "to-cyan-500"),        # Cool gradient
        ("from-pink-500", "to-rose-500"),        # Warm gradient
        ("from-indigo-500", "to-purple-500"),    # Deep gradient
        ("from-cyan-500", "to-blue-500"),        # Ocean gradient
        ("from-violet-500", "to-fuchsia-500"),   # Vibrant gradient
        ("from-emerald-500", "to-teal-500"),     # Green gradient
        ("from-orange-500", "to-amber-500"),     # Warm gradient
    ]
    
    @staticmethod
    def get_initials(first_name: Optional[str], last_name: Optional[str], email: str) -> str:
        """
        Generate initials from name or email.
        
        Args:
            first_name: User's first name
            last_name: User's last name
            email: User's email address
            
        Returns:
            Two-character initials string (uppercase)
        """
        if first_name and last_name:
            # Use first letter of first name and first letter of last name
            return f"{first_name[0]}{last_name[0]}".upper()
        elif first_name:
            # Use first two letters of first name
            return (first_name[:2]).upper() if len(first_name) >= 2 else f"{first_name[0]}{first_name[0]}".upper()
        else:
            # Fallback to email: first two letters before @
            email_name = email.split('@')[0]
            if len(email_name) >= 2:
                return email_name[:2].upper()
            return f"{email_name[0]}{email_name[0]}".upper()
    
    @staticmethod
    def get_gradient_for_user(email: str) -> Tuple[str, str]:
        """
        Get consistent gradient colors for a user based on their email.
        
        Args:
            email: User's email address
            
        Returns:
            Tuple of (from_color, to_color) gradient classes
        """
        # Use email hash to deterministically select gradient
        hash_value = int(hashlib.md5(email.encode()).hexdigest(), 16)
        index = hash_value % len(AvatarGenerator.GRADIENT_COLORS)
        return AvatarGenerator.GRADIENT_COLORS[index]
    
    @staticmethod
    def get_avatar_data(
        first_name: Optional[str],
        last_name: Optional[str],
        email: str,
        profile_picture_url: Optional[str] = None
    ) -> dict:
        """
        Get complete avatar data for a user.
        
        Args:
            first_name: User's first name
            last_name: User's last name
            email: User's email address
            profile_picture_url: Optional profile picture URL
            
        Returns:
            Dictionary with avatar data including initials, gradient, and picture URL
        """
        initials = AvatarGenerator.get_initials(first_name, last_name, email)
        from_color, to_color = AvatarGenerator.get_gradient_for_user(email)
        
        return {
            'initials': initials,
            'gradient_from': from_color,
            'gradient_to': to_color,
            'profile_picture_url': profile_picture_url,
            'has_picture': bool(profile_picture_url)
        }
