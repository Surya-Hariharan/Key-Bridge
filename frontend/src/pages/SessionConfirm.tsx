import { useParams } from "react-router-dom";
import { motion } from "framer-motion";
import { Navbar } from "@/components/layout/Navbar";
import { ConfirmOobForm } from "@/components/forms/ConfirmOobForm";

const SessionConfirm = () => {
  const { id } = useParams<{ id: string }>();
  
  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-24 pb-12">
        <div className="container mx-auto px-4 max-w-xl">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8 text-center"
          >
            <h1 className="text-3xl font-bold mb-2">Verify Session</h1>
            <p className="text-muted-foreground">
              Enter both key halves to verify and reconstruct
            </p>
          </motion.div>
          
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            <ConfirmOobForm sessionId={id || ""} />
          </motion.div>
        </div>
      </main>
    </div>
  );
};

export default SessionConfirm;
