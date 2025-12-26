"""
File type validation and content-type detection for secure file handling.
Ensures all supported file types are properly identified and encrypted.
"""

import mimetypes
from pathlib import Path
from typing import Optional, Tuple

# Optional: python-magic for accurate file type detection via magic numbers
try:
    import magic
    HAS_MAGIC = True
except ImportError:
    HAS_MAGIC = False

# Supported file types with their MIME types
SUPPORTED_FILE_TYPES = {
    # Documents
    'pdf': 'application/pdf',
    'doc': 'application/msword',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'odt': 'application/vnd.oasis.opendocument.text',
    
    # Spreadsheets
    'xls': 'application/vnd.ms-excel',
    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'ods': 'application/vnd.oasis.opendocument.spreadsheet',
    'csv': 'text/csv',
    
    # Notebooks
    'ipynb': 'application/x-ipynb+json',
    
    # Text files
    'txt': 'text/plain',
    'md': 'text/markdown',
    'json': 'application/json',
    'xml': 'application/xml',
    
    # Archives
    'zip': 'application/zip',
    'tar': 'application/x-tar',
    'gz': 'application/gzip',
    '7z': 'application/x-7z-compressed',
    
    # Images (for completeness)
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'png': 'image/png',
    'gif': 'image/gif',
    'svg': 'image/svg+xml',
    
    # Code files
    'py': 'text/x-python',
    'js': 'text/javascript',
    'html': 'text/html',
    'css': 'text/css',
    'java': 'text/x-java-source',
}

class FileTypeValidator:
    """
    Validates and identifies file types for encryption.
    All file types are encrypted with AES-256-GCM regardless of type.
    """
    
    @staticmethod
    def detect_content_type(filename: str, file_data: Optional[bytes] = None) -> str:
        """
        Detect content type from filename and optionally file content.
        
        Args:
            filename: Original filename
            file_data: Optional file content for magic number detection
            
        Returns:
            MIME type string
        """
        # Try extension-based detection first
        ext = Path(filename).suffix.lower().lstrip('.')
        
        if ext in SUPPORTED_FILE_TYPES:
            content_type = SUPPORTED_FILE_TYPES[ext]
        else:
            # Fallback to mimetypes library
            content_type, _ = mimetypes.guess_type(filename)
            if not content_type:
                content_type = 'application/octet-stream'
        
        # If file data provided, verify with magic numbers (if available)
        if file_data and HAS_MAGIC:
            try:
                detected_type = magic.from_buffer(file_data, mime=True)
                # Use magic detection if it's more specific
                if detected_type and detected_type != 'application/octet-stream':
                    content_type = detected_type
            except:
                # If magic detection fails, use extension-based
                pass
        
        return content_type
    
    @staticmethod
    def is_supported_type(filename: str) -> Tuple[bool, str]:
        """
        Check if file type is supported for encryption.
        
        Args:
            filename: Original filename
            
        Returns:
            Tuple of (is_supported, message)
        """
        ext = Path(filename).suffix.lower().lstrip('.')
        
        if not ext:
            return False, "File has no extension"
        
        # All file types are supported since we encrypt everything
        # This check is just for documentation purposes
        if ext in SUPPORTED_FILE_TYPES:
            return True, f"Supported file type: {SUPPORTED_FILE_TYPES[ext]}"
        
        # Even unsupported extensions can be encrypted
        return True, "File will be encrypted as binary data"
    
    @staticmethod
    def validate_file_content(filename: str, file_data: bytes) -> Tuple[bool, str]:
        """
        Validate file content matches expected type.
        
        Args:
            filename: Original filename
            file_data: File content bytes
            
        Returns:
            Tuple of (is_valid, message)
        """
        if not file_data or len(file_data) == 0:
            return False, "File is empty"
        
        ext = Path(filename).suffix.lower().lstrip('.')
        
        # Specific validations for critical file types
        if ext == 'pdf':
            # PDF files should start with %PDF
            if not file_data.startswith(b'%PDF'):
                return False, "Invalid PDF file format"
        
        elif ext == 'zip' or ext in ['docx', 'xlsx', 'pptx']:
            # ZIP-based formats should start with PK
            if not file_data.startswith(b'PK'):
                return False, f"Invalid {ext.upper()} file format"
        
        elif ext == 'ipynb':
            # Jupyter notebooks should be valid JSON
            try:
                import json
                json.loads(file_data.decode('utf-8'))
            except:
                return False, "Invalid Jupyter notebook format"
        
        elif ext == 'csv':
            # CSV should be valid text
            try:
                file_data.decode('utf-8')
            except:
                return False, "Invalid CSV file encoding"
        
        return True, "File content validated"
    
    @staticmethod
    def get_file_category(content_type: str) -> str:
        """
        Categorize file type for logging and metadata.
        
        Args:
            content_type: MIME type
            
        Returns:
            Category string
        """
        if content_type.startswith('text/'):
            return 'text'
        elif 'pdf' in content_type:
            return 'document'
        elif 'word' in content_type or 'document' in content_type:
            return 'document'
        elif 'spreadsheet' in content_type or 'excel' in content_type or 'csv' in content_type:
            return 'spreadsheet'
        elif 'ipynb' in content_type:
            return 'notebook'
        elif 'image' in content_type:
            return 'image'
        elif 'zip' in content_type or 'compressed' in content_type:
            return 'archive'
        else:
            return 'other'
