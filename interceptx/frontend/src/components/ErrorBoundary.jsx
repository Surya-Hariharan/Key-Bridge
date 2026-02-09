import { Component } from 'react';

class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true };
  }

  componentDidCatch(error, errorInfo) {
    console.error('ErrorBoundary caught an error:', error, errorInfo);
    this.setState({
      error,
      errorInfo
    });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-black flex items-center justify-center p-6">
          <div className="max-w-2xl w-full backdrop-blur-xl bg-red-500/10 border border-red-500/30 rounded-3xl p-12">
            <div className="text-center space-y-6">
              <div className="text-6xl mb-4">⚠️</div>
              <h1 className="text-3xl font-bold text-red-400 font-mono tracking-wider">
                SYSTEM ERROR
              </h1>
              <p className="text-gray-400 text-sm font-mono">
                An unexpected error occurred. The application needs to be restarted.
              </p>
              
              {this.state.error && (
                <details className="mt-6 text-left">
                  <summary className="text-gray-500 font-mono text-xs cursor-pointer hover:text-gray-400">
                    Technical Details
                  </summary>
                  <pre className="mt-4 text-xs text-red-400 bg-black/50 p-4 rounded-xl overflow-auto max-h-64 font-mono">
                    {this.state.error.toString()}
                    {this.state.errorInfo && this.state.errorInfo.componentStack}
                  </pre>
                </details>
              )}

              <button
                onClick={() => window.location.href = '/login'}
                className="mt-8 px-8 py-3 bg-red-500/20 border border-red-500/50 rounded-xl text-red-400 font-mono font-bold tracking-wider hover:bg-red-500/30 transition-all duration-300"
              >
                RESTART APPLICATION
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
