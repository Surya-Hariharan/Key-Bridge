import { motion } from "framer-motion";
import { Navbar } from "@/components/layout/Navbar";
import { CreateSessionForm } from "@/components/forms/CreateSessionForm";

const SessionsNew = () => {
  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-24 pb-12">
        <div className="container mx-auto px-4 max-w-2xl">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8"
          >
            <h1 className="text-3xl font-bold mb-2">Create New Session</h1>
            <p className="text-muted-foreground">
              Start a secure key exchange with a recipient
            </p>
          </motion.div>
          
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="glass rounded-2xl p-6 md:p-8"
          >
            <CreateSessionForm />
          </motion.div>
        </div>
      </main>
    </div>
  );
};

export default SessionsNew;
