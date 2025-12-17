"""
Flask application entry point
Run this to start the Flask server
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app

if __name__ == "__main__":
    # Run Flask development server
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    
    print(f"Starting Flask server on http://0.0.0.0:{port}")
    print(f"Debug mode: {debug}")
    print(f"Health check: http://localhost:{port}/health")
    print(f"API info: http://localhost:{port}/api/info")
    
    app.run(
        host="0.0.0.0",
        port=port,
        debug=debug
    )
