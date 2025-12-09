import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { KeyRound, Lock, Zap, Shield } from "lucide-react";
import { AuthForm } from "@/components/forms/AuthForm";

const benefits = [
  { icon: Lock, text: "End-to-end encryption" },
  { icon: Zap, text: "Sub-50ms latency" },
  { icon: Shield, text: "Zero-knowledge architecture" },
];

const Register = () => {
  return (
    <div className="min-h-screen bg-background flex">
      {/* Left Panel - Decorative */}
      <div className="hidden lg:flex lg:w-1/2 relative overflow-hidden">
        <div className="absolute inset-0 gradient-primary" />
        <div className="absolute inset-0 bg-gradient-to-br from-background/10 to-transparent" />
        
        {/* Decorative elements */}
        <div className="absolute top-1/3 left-1/3 w-72 h-72 bg-primary-foreground/10 rounded-full blur-3xl animate-pulse-slow" />
        <div className="absolute bottom-1/3 right-1/3 w-56 h-56 bg-primary-foreground/10 rounded-full blur-3xl animate-pulse-slow" style={{ animationDelay: "2s" }} />
        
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
              Join KeyBridge
            </h1>
            <p className="text-xl text-primary-foreground/80 max-w-md mb-8">
              Create your account and start securing your communications with 
              enterprise-grade cryptography.
            </p>
            
            <div className="space-y-4">
              {benefits.map((benefit, index) => (
                <motion.div
                  key={index}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.4, delay: 0.2 + index * 0.1 }}
                  className="flex items-center gap-3"
                >
                  <div className="p-2 rounded-lg bg-primary-foreground/20">
                    <benefit.icon className="h-4 w-4 text-primary-foreground" />
                  </div>
                  <span className="text-primary-foreground/90">{benefit.text}</span>
                </motion.div>
              ))}
            </div>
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
            <h2 className="text-2xl font-bold mb-2">Create your account</h2>
            <p className="text-muted-foreground">
              Get started with secure key exchange in minutes
            </p>
          </motion.div>

          <AuthForm mode="register" />

          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.4 }}
            className="text-center mt-6 text-sm text-muted-foreground"
          >
            Already have an account?{" "}
            <Link to="/login" className="text-primary hover:underline font-medium">
              Sign in
            </Link>
          </motion.p>
        </div>
      </div>
    </div>
  );
};

export default Register;
