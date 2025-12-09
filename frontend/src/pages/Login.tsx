import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { KeyRound, Shield } from "lucide-react";
import { AuthForm } from "@/components/forms/AuthForm";

const Login = () => {
  return (
    <div className="min-h-screen bg-background flex">
      {/* Left Panel - Decorative */}
      <div className="hidden lg:flex lg:w-1/2 relative overflow-hidden">
        <div className="absolute inset-0 gradient-primary" />
        <div className="absolute inset-0 bg-gradient-to-br from-background/10 to-transparent" />
        
        {/* Decorative elements */}
        <div className="absolute top-1/4 left-1/4 w-64 h-64 bg-primary-foreground/10 rounded-full blur-3xl" />
        <div className="absolute bottom-1/4 right-1/4 w-48 h-48 bg-primary-foreground/10 rounded-full blur-3xl" />
        
        <div className="relative z-10 flex flex-col justify-center p-12">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <Link to="/" className="flex items-center gap-3 mb-12">
              <div className="p-3 rounded-xl bg-primary-foreground/20 backdrop-blur-sm">
                <KeyRound className="h-6 w-6 text-primary-foreground" />
              </div>
              <span className="text-2xl font-bold text-primary-foreground">KeyBridge</span>
            </Link>
            
            <h1 className="text-4xl font-bold text-primary-foreground mb-4">
              Welcome back
            </h1>
            <p className="text-xl text-primary-foreground/80 max-w-md">
              Access your secure dashboard and continue protecting your communications.
            </p>
          </motion.div>
          
          <motion.div
            initial={{ opacity: 0, y: 40 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
            className="mt-12 flex items-center gap-3 text-primary-foreground/80"
          >
            <Shield className="h-5 w-5" />
            <span>Enterprise-grade security</span>
          </motion.div>
        </div>
      </div>

      {/* Right Panel - Form */}
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="w-full max-w-md">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="text-center mb-8"
          >
            <Link to="/" className="inline-flex lg:hidden items-center gap-2 mb-8">
              <div className="p-2 rounded-lg gradient-primary">
                <KeyRound className="h-5 w-5 text-primary-foreground" />
              </div>
              <span className="text-xl font-bold gradient-text">KeyBridge</span>
            </Link>
            <h2 className="text-2xl font-bold mb-2">Sign in to your account</h2>
            <p className="text-muted-foreground">
              Enter your credentials to access your dashboard
            </p>
          </motion.div>

          <AuthForm mode="login" />

          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.4 }}
            className="text-center mt-6 text-sm text-muted-foreground"
          >
            Don't have an account?{" "}
            <Link to="/register" className="text-primary hover:underline font-medium">
              Create one
            </Link>
          </motion.p>
        </div>
      </div>
    </div>
  );
};

export default Login;
