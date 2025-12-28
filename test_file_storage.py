"""Test script to check encrypted_files table"""
import sys
import os
sys.path.insert(0, '.')

from app.database import db_manager

# Get database URL from environment
db_url = 'postgresql://postgres:Surya2006pgs@localhost:5432/keybridge'

# Initialize database connection pool
db_manager.init_pool(db_url)

with db_manager.get_cursor() as cursor:
    # Count total files
    cursor.execute('SELECT COUNT(*) FROM encrypted_files')
    total = cursor.fetchone()['count']
    print(f'Total encrypted files in database: {total}')
    
    # Get recent files
    cursor.execute('''
        SELECT 
            session_id, 
            original_filename, 
            file_size_bytes, 
            encrypted_size_bytes,
            content_type,
            uploaded_at,
            is_deleted
        FROM encrypted_files 
        ORDER BY uploaded_at DESC 
        LIMIT 10
    ''')
    
    files = cursor.fetchall()
    
    if files:
        print('\nRecent files:')
        for f in files:
            status = '❌ DELETED' if f['is_deleted'] else '✅ ACTIVE'
            print(f"  {status} | Session: {f['session_id']}")
            print(f"    File: {f['original_filename']}")
            print(f"    Size: {f['file_size_bytes']} bytes → {f['encrypted_size_bytes']} bytes (encrypted)")
            print(f"    Type: {f['content_type']}")
            print(f"    Uploaded: {f['uploaded_at']}")
            print()
    else:
        print('\n⚠️  No files found in encrypted_files table!')
        print('This means files are NOT being stored during session creation.')

# Check if sessions have metadata with temp_encryption_key
print('\n' + '='*70)
print('Checking session metadata for encryption keys...')
print('='*70)

with db_manager.get_cursor() as cursor:
    cursor.execute('''
        SELECT 
            session_id,
            sender_id,
            receiver_email,
            metadata,
            created_at
        FROM sessions
        ORDER BY created_at DESC
        LIMIT 5
    ''')
    
    sessions = cursor.fetchall()
    
    for s in sessions:
        print(f"\nSession: {s['session_id']}")
        print(f"  Sender: {s['sender_id']}")
        print(f"  Receiver: {s['receiver_email']}")
        print(f"  Created: {s['created_at']}")
        
        metadata = s.get('metadata', {})
        if isinstance(metadata, dict):
            has_temp_key = 'temp_encryption_key' in metadata
            has_files_uploaded = 'files_uploaded' in metadata
            print(f"  Has temp_encryption_key: {has_temp_key}")
            print(f"  Has files_uploaded: {has_files_uploaded}")
            
            if has_files_uploaded:
                files_list = metadata.get('files_uploaded', [])
                print(f"  Files in metadata: {len(files_list)}")
                for file_info in files_list:
                    print(f"    - {file_info.get('filename')} ({file_info.get('size')} bytes)")

db_manager.close_pool()
print('\n✅ Database check complete!')
