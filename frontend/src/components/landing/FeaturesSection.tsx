import { motion } from "framer-motion";
import { 
  KeyRound, 
  ShieldCheck, 
  FileKey, 
  Fingerprint,
  Zap,
  Lock
} from "lucide-react";

const features = [
  {
    icon: KeyRound,
    title: "Diffie-Hellman Exchange",
    description: "Secure key agreement protocol allowing two parties to establish a shared secret over an insecure channel.",
  },
  {
    icon: ShieldCheck,
    title: "Out-of-Band Verification",
    description: "Automated signed token delivery for verifying key authenticity through a separate channel.",
  },
  {
    icon: FileKey,
    title: "File Encryption",
    description: "AES-256-GCM encryption with authenticated additional data for complete file protection.",
  },
  {
    icon: Fingerprint,
    title: "Digital Signatures",
    description: "Ed25519 signatures ensure message integrity and non-repudiation.",
  },
  {
    icon: Zap,
    title: "High Performance",
    description: "Optimized cryptographic operations with sub-50ms latency for real-time applications.",
  },
  {
    icon: Lock,
    title: "Zero Trust",
    description: "End-to-end encryption ensures only intended recipients can access your data.",
  },
];

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.5 },
  },
};

export function FeaturesSection() {
  return (
    <section className="py-24 relative">
      <div className="container mx-auto px-4">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl md:text-5xl font-bold mb-4">
            Enterprise-Grade <span className="gradient-text">Security</span>
          </h2>
          <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
            Built with modern cryptographic primitives and best practices 
            for maximum security without compromising usability.
          </p>
        </motion.div>

        <motion.div
          variants={containerVariants}
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true }}
          className="grid md:grid-cols-2 lg:grid-cols-3 gap-6"
        >
          {features.map((feature, index) => (
            <motion.div
              key={index}
              variants={itemVariants}
              className="group glass rounded-2xl p-6 glass-hover cursor-default"
            >
              <div className="inline-flex p-3 rounded-xl gradient-primary mb-4 group-hover:glow-primary transition-all duration-300">
                <feature.icon className="h-6 w-6 text-primary-foreground" />
              </div>
              <h3 className="text-xl font-semibold mb-2">{feature.title}</h3>
              <p className="text-muted-foreground">{feature.description}</p>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  );
}
