import { motion } from "framer-motion";
import { Navbar } from "@/components/layout/Navbar";
import { 
  KeyRound, 
  Shield, 
  Lock, 
  Mail, 
  FileKey, 
  CheckCircle2,
  ArrowRight
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Link } from "react-router-dom";

const steps = [
  {
    icon: KeyRound,
    title: "1. Initiate Key Exchange",
    description: "Alice initiates a Diffie-Hellman session by generating her key pair and providing Bob's email address.",
  },
  {
    icon: Mail,
    title: "2. OOB Token Delivery",
    description: "KeyBridge sends a signed verification token to Bob via email, establishing an out-of-band channel.",
  },
  {
    icon: Shield,
    title: "3. Complete Session",
    description: "Bob completes the session by providing his public key. Both parties now share a secret key.",
  },
  {
    icon: CheckCircle2,
    title: "4. Verify Token",
    description: "Bob verifies the OOB token, confirming Alice's identity and preventing MITM attacks.",
  },
  {
    icon: FileKey,
    title: "5. Secure Communication",
    description: "Files are encrypted with AES-256-GCM using the shared secret, ensuring confidentiality and integrity.",
  },
];

const techStack = [
  { name: "ECDH", description: "Elliptic Curve Diffie-Hellman for key agreement" },
  { name: "Ed25519", description: "Digital signatures for authentication" },
  { name: "AES-256-GCM", description: "Authenticated encryption for files" },
  { name: "HKDF", description: "Key derivation function" },
  { name: "VRH Tags", description: "Verification hash for integrity" },
];

const About = () => {
  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-24 pb-12">
        <div className="container mx-auto px-4">
          {/* Hero Section */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="text-center max-w-3xl mx-auto mb-16"
          >
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass mb-6">
              <Lock className="h-4 w-4 text-primary" />
              <span className="text-sm font-medium">Production-Grade Security</span>
            </div>
            <h1 className="text-4xl md:text-5xl font-bold mb-6">
              Enhanced Diffie-Hellman with{" "}
              <span className="gradient-text">OOB Verification</span>
            </h1>
            <p className="text-lg text-muted-foreground">
              KeyBridge implements a novel approach to secure key exchange by combining 
              the mathematical security of Diffie-Hellman with automated signed out-of-band 
              key delivery, effectively mitigating man-in-the-middle attacks.
            </p>
          </motion.div>

          {/* How It Works */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="mb-16"
          >
            <h2 className="text-2xl md:text-3xl font-bold text-center mb-12">
              How It Works
            </h2>
            <div className="relative">
              {/* Connection Line */}
              <div className="absolute left-1/2 top-0 bottom-0 w-px bg-border hidden lg:block" />
              
              <div className="space-y-8 lg:space-y-0">
                {steps.map((step, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, x: index % 2 === 0 ? -20 : 20 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ duration: 0.4, delay: index * 0.1 }}
                    className={`flex items-center gap-6 lg:gap-12 ${
                      index % 2 === 0 ? "lg:flex-row" : "lg:flex-row-reverse"
                    }`}
                  >
                    <div className={`flex-1 ${index % 2 === 0 ? "lg:text-right" : "lg:text-left"}`}>
                      <div className={`glass rounded-2xl p-6 glass-hover ${
                        index % 2 === 0 ? "lg:mr-6" : "lg:ml-6"
                      }`}>
                        <div className={`flex items-center gap-3 mb-3 ${
                          index % 2 === 0 ? "lg:flex-row-reverse" : ""
                        }`}>
                          <div className="p-2 rounded-lg gradient-primary shrink-0">
                            <step.icon className="h-5 w-5 text-primary-foreground" />
                          </div>
                          <h3 className="text-lg font-semibold">{step.title}</h3>
                        </div>
                        <p className="text-muted-foreground">{step.description}</p>
                      </div>
                    </div>
                    <div className="hidden lg:flex items-center justify-center w-12 h-12 rounded-full gradient-primary glow-primary shrink-0 relative z-10">
                      <span className="text-lg font-bold text-primary-foreground">
                        {index + 1}
                      </span>
                    </div>
                    <div className="flex-1 hidden lg:block" />
                  </motion.div>
                ))}
              </div>
            </div>
          </motion.div>

          {/* Tech Stack */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5 }}
            className="mb-16"
          >
            <h2 className="text-2xl md:text-3xl font-bold text-center mb-8">
              Cryptographic Primitives
            </h2>
            <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
              {techStack.map((tech, index) => (
                <motion.div
                  key={index}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.3, delay: index * 0.1 }}
                  className="glass rounded-xl p-4 text-center glass-hover"
                >
                  <div className="text-lg font-bold gradient-text mb-1">{tech.name}</div>
                  <p className="text-xs text-muted-foreground">{tech.description}</p>
                </motion.div>
              ))}
            </div>
          </motion.div>

          {/* CTA */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5 }}
            className="text-center"
          >
            <div className="glass rounded-3xl p-8 md:p-12 max-w-2xl mx-auto glow-subtle">
              <h2 className="text-2xl md:text-3xl font-bold mb-4">
                Ready to Get Started?
              </h2>
              <p className="text-muted-foreground mb-8">
                Create your account and start using KeyBridge to secure your communications.
              </p>
              <Link to="/register">
                <Button size="lg" className="gap-2 gradient-primary border-0 glow-primary">
                  Create Free Account
                  <ArrowRight className="h-5 w-5" />
                </Button>
              </Link>
            </div>
          </motion.div>
        </div>
      </main>
    </div>
  );
};

export default About;
