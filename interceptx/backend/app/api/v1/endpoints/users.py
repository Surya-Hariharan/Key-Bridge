"""
User Management API Endpoints

Admin endpoints for managing users.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.database import User, AuditLog
from app.schemas import User as UserSchema, UserCreate, UserUpdate
from app.dependencies import get_current_admin_user
from app.auth import get_password_hash


router = APIRouter(prefix="/users", tags=["User Management"])


@router.get("", response_model=List[UserSchema])
def get_all_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """
    Get all users (admin only).
    
    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        db: Database session
        current_user: Current admin user
        
    Returns:
        List of users
    """
    users = db.query(User).offset(skip).limit(limit).all()
    return users


@router.get("/{user_id}", response_model=UserSchema)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """
    Get user by ID (admin only).
    
    Args:
        user_id: User ID
        db: Database session
        current_user: Current admin user
        
    Returns:
        User object
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user


@router.put("/{user_id}", response_model=UserSchema)
def update_user(
    user_id: int,
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """
    Update user (admin only).
    
    Args:
        user_id: User ID
        user_update: Updated user data
        db: Database session
        current_user: Current admin user
        
    Returns:
        Updated user
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user_update.email:
        user.email = user_update.email
    if user_update.full_name is not None:
        user.full_name = user_update.full_name
    if user_update.is_active is not None:
        user.is_active = user_update.is_active
    if user_update.role:
        user.role = user_update.role
    
    db.commit()
    db.refresh(user)
    
    # Create audit log
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="update_user",
        resource="users",
        resource_id=str(user_id),
        status="success",
        details=f"Updated user {user.username}"
    )
    db.add(audit)
    db.commit()
    
    return user


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    """
    Delete user (admin only).
    
    Args:
        user_id: User ID
        db: Database session
        current_user: Current admin user
        
    Returns:
        Success message
    """
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    username = user.username
    db.delete(user)
    db.commit()
    
    # Create audit log
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="delete_user",
        resource="users",
        resource_id=str(user_id),
        status="success",
        details=f"Deleted user {username}"
    )
    db.add(audit)
    db.commit()
    
    return {"message": f"User {username} deleted successfully"}
