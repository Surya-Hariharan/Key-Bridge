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
    'rtf': 'application/rtf',
    
    # Presentations
    'ppt': 'application/vnd.ms-powerpoint',
    'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'odp': 'application/vnd.oasis.opendocument.presentation',
    
    # Spreadsheets
    'xls': 'application/vnd.ms-excel',
    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'ods': 'application/vnd.oasis.opendocument.spreadsheet',
    'csv': 'text/csv',
    'tsv': 'text/tab-separated-values',
    
    # Notebooks
    'ipynb': 'application/x-ipynb+json',
    
    # Text files
    'txt': 'text/plain',
    'md': 'text/markdown',
    'json': 'application/json',
    'xml': 'application/xml',
    'yaml': 'text/yaml',
    'yml': 'text/yaml',
    
    # Archives
    'zip': 'application/zip',
    'tar': 'application/x-tar',
    'gz': 'application/gzip',
    '7z': 'application/x-7z-compressed',
    'rar': 'application/x-rar-compressed',
    
    # Images
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'png': 'image/png',
    'gif': 'image/gif',
    'bmp': 'image/bmp',
    'svg': 'image/svg+xml',
    'webp': 'image/webp',
    'ico': 'image/x-icon',
    'tiff': 'image/tiff',
    'tif': 'image/tiff',
    
    # Programming Languages - Python
    'py': 'text/x-python',
    'pyw': 'text/x-python',
    'pyx': 'text/x-python',
    'pyi': 'text/x-python',
    
    # Programming Languages - Web
    'js': 'text/javascript',
    'jsx': 'text/javascript',
    'ts': 'text/typescript',
    'tsx': 'text/typescript',
    'html': 'text/html',
    'htm': 'text/html',
    'css': 'text/css',
    'scss': 'text/x-scss',
    'sass': 'text/x-sass',
    'less': 'text/x-less',
    'vue': 'text/x-vue',
    
    # Programming Languages - C/C++
    'c': 'text/x-c',
    'h': 'text/x-c',
    'cpp': 'text/x-c++',
    'cc': 'text/x-c++',
    'cxx': 'text/x-c++',
    'hpp': 'text/x-c++',
    'hxx': 'text/x-c++',
    'hh': 'text/x-c++',
    
    # Programming Languages - Java/Kotlin
    'java': 'text/x-java-source',
    'class': 'application/java-vm',
    'jar': 'application/java-archive',
    'kt': 'text/x-kotlin',
    'kts': 'text/x-kotlin',
    
    # Programming Languages - C#/.NET
    'cs': 'text/x-csharp',
    'vb': 'text/x-vb',
    
    # Programming Languages - Scripting
    'sh': 'text/x-shellscript',
    'bash': 'text/x-shellscript',
    'zsh': 'text/x-shellscript',
    'ps1': 'text/x-powershell',
    'bat': 'text/x-bat',
    'cmd': 'text/x-bat',
    
    # Programming Languages - Other
    'go': 'text/x-go',
    'rs': 'text/x-rust',
    'rb': 'text/x-ruby',
    'php': 'text/x-php',
    'swift': 'text/x-swift',
    'r': 'text/x-r',
    'sql': 'text/x-sql',
    'pl': 'text/x-perl',
    'lua': 'text/x-lua',
    'm': 'text/x-matlab',
    'scala': 'text/x-scala',
    
    # Configuration files
    'ini': 'text/plain',
    'conf': 'text/plain',
    'cfg': 'text/plain',
    'toml': 'text/x-toml',
    'env': 'text/plain',
    
    # Data files
    'db': 'application/x-sqlite3',
    'sqlite': 'application/x-sqlite3',
    'sqlite3': 'application/x-sqlite3',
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
        
        elif ext == 'csv' or ext == 'tsv':
            # CSV/TSV should be valid text
            try:
                file_data.decode('utf-8')
            except:
                return False, f"Invalid {ext.upper()} file encoding"
        
        elif ext in ['jpg', 'jpeg']:
            # JPEG files should start with FFD8FF
            if not file_data.startswith(b'\xff\xd8\xff'):
                return False, "Invalid JPEG file format"
        
        elif ext == 'png':
            # PNG files should start with PNG signature
            if not file_data.startswith(b'\x89PNG\r\n\x1a\n'):
                return False, "Invalid PNG file format"
        
        elif ext == 'gif':
            # GIF files should start with GIF87a or GIF89a
            if not (file_data.startswith(b'GIF87a') or file_data.startswith(b'GIF89a')):
                return False, "Invalid GIF file format"
        
        elif ext in ['py', 'pyw', 'pyi']:
            # Python files should be valid UTF-8 text
            try:
                file_data.decode('utf-8')
            except:
                return False, "Invalid Python file encoding"
        
        elif ext in ['c', 'cpp', 'h', 'hpp', 'java', 'js', 'ts', 'html', 'css']:
            # Code files should be valid UTF-8 text
            try:
                file_data.decode('utf-8')
            except:
                return False, f"Invalid {ext.upper()} file encoding"
        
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
            # Check if it's a programming language
            if any(lang in content_type for lang in ['python', 'java', 'javascript', 'typescript', 'c++', 'c-', 'csharp', 'go', 'rust', 'ruby', 'php', 'swift', 'shellscript']):
                return 'code'
            elif 'csv' in content_type:
                return 'spreadsheet'
            else:
                return 'text'
        elif 'pdf' in content_type:
            return 'document'
        elif 'word' in content_type or 'document' in content_type:
            return 'document'
        elif 'powerpoint' in content_type or 'presentation' in content_type:
            return 'presentation'
        elif 'spreadsheet' in content_type or 'excel' in content_type or 'csv' in content_type:
            return 'spreadsheet'
        elif 'ipynb' in content_type:
            return 'notebook'
        elif content_type.startswith('image/'):
            return 'image'
        elif 'zip' in content_type or 'compressed' in content_type or 'archive' in content_type:
            return 'archive'
        elif 'sql' in content_type or 'database' in content_type:
            return 'database'
        else:
            return 'other'
