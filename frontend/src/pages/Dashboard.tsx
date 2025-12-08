import { useState } from "react";
import { motion } from "framer-motion";
import { Navbar } from "@/components/layout/Navbar";
import { DashboardCard } from "@/components/dashboard/DashboardCard";
import { SessionCard } from "@/components/dashboard/SessionCard";
import { NetworkHealthWidget } from "@/components/dashboard/NetworkHealthWidget";
import { SecurityInsightsPanel } from "@/components/dashboard/SecurityInsightsPanel";
import { AttackVisualization } from "@/components/dashboard/AttackVisualization";
import { SafetyScoreWidget } from "@/components/dashboard/SafetyScoreWidget";
import { DHSessionModal } from "@/components/modals/DHSessionModal";
import { EncryptModal } from "@/components/modals/EncryptModal";
import { OOBVerifyModal } from "@/components/modals/OOBVerifyModal";
import { 
  KeyRound, 
  KeySquare, 
  Fingerprint, 
  FileKey, 
  FileOutput,
  BarChart3,
  Settings,
  Plus,
  Shield
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Link } from "react-router-dom";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

// Mock data for recent sessions
const recentSessions = [
  {
    sessionId: "sess_abc123xyz789",
    recipient: "alice@example.com",
    status: "active" as const,
    createdAt: "2 hours ago",
    expiresAt: "in 22 hours",
  },
  {
    sessionId: "sess_def456uvw321",
    recipient: "bob@example.com",
    status: "pending" as const,
    createdAt: "5 hours ago",
    expiresAt: "in 19 hours",
  },
  {
    sessionId: "sess_ghi789rst654",
    recipient: "carol@example.com",
    status: "expired" as const,
    createdAt: "2 days ago",
  },
];

const Dashboard = () => {
  const [dhModalOpen, setDhModalOpen] = useState(false);
  const [dhModalMode, setDhModalMode] = useState<"initiate" | "complete">("initiate");
  const [encryptModalOpen, setEncryptModalOpen] = useState(false);
  const [encryptModalMode, setEncryptModalMode] = useState<"encrypt" | "decrypt">("encrypt");
  const [oobModalOpen, setOobModalOpen] = useState(false);

  const openDHModal = (mode: "initiate" | "complete") => {
    setDhModalMode(mode);
    setDhModalOpen(true);
  };

  const openEncryptModal = (mode: "encrypt" | "decrypt") => {
    setEncryptModalMode(mode);
    setEncryptModalOpen(true);
  };

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-24 pb-12">
        <div className="container mx-auto px-4">
          {/* Welcome Section */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="mb-8"
          >
            <h1 className="text-3xl font-bold mb-2">Welcome back!</h1>
            <p className="text-muted-foreground">
              Manage your DH sessions, verify tokens, and encrypt files.
            </p>
          </motion.div>

          {/* Dashboard Tabs */}
          <Tabs defaultValue="overview" className="mb-8">
            <TabsList className="glass mb-6">
              <TabsTrigger value="overview" className="gap-2">
                <BarChart3 className="h-4 w-4" />
                Overview
              </TabsTrigger>
              <TabsTrigger value="security" className="gap-2">
                <Shield className="h-4 w-4" />
                Security
              </TabsTrigger>
            </TabsList>

            <TabsContent value="overview">
              {/* Quick Actions Grid */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: 0.1 }}
                className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-12"
              >
                <DashboardCard
                  title="Initiate DH Session"
                  description="Start a new Diffie-Hellman key exchange session with a recipient."
                  icon={KeyRound}
                  onClick={() => openDHModal("initiate")}
                  badge="New"
                />
                <DashboardCard
                  title="Complete DH Session"
                  description="Finish a pending session by providing your public key."
                  icon={KeySquare}
                  onClick={() => openDHModal("complete")}
                />
                <DashboardCard
                  title="Verify OOB Token"
                  description="Verify an out-of-band token received via email."
                  icon={Fingerprint}
                  onClick={() => setOobModalOpen(true)}
                />
                <DashboardCard
                  title="Encrypt File"
                  description="Encrypt a file using an established session key."
                  icon={FileKey}
                  onClick={() => openEncryptModal("encrypt")}
                />
                <DashboardCard
                  title="Decrypt File"
                  description="Decrypt a file using your session key and OOB token."
                  icon={FileOutput}
                  onClick={() => openEncryptModal("decrypt")}
                />
                <DashboardCard
                  title="View Metrics"
                  description="See detailed analytics and performance metrics."
                  icon={BarChart3}
                  onClick={() => {}}
                  disabled
                  badge="Soon"
                />
              </motion.div>

              {/* Recent Sessions */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: 0.2 }}
              >
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-xl font-semibold">Recent Sessions</h2>
                  <Button 
                    variant="outline" 
                    size="sm" 
                    className="gap-2 glass"
                    onClick={() => openDHModal("initiate")}
                  >
                    <Plus className="h-4 w-4" />
                    New Session
                  </Button>
                </div>
                <div className="space-y-3">
                  {recentSessions.map((session, index) => (
                    <motion.div
                      key={session.sessionId}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.3, delay: 0.3 + index * 0.1 }}
                    >
                      <SessionCard {...session} />
                    </motion.div>
                  ))}
                </div>
              </motion.div>
            </TabsContent>

            <TabsContent value="security">
              {/* Security Dashboard Grid */}
              <div className="grid lg:grid-cols-2 gap-6 mb-8">
                <NetworkHealthWidget />
                <SafetyScoreWidget />
              </div>
              
              <div className="grid lg:grid-cols-2 gap-6">
                <AttackVisualization />
                <SecurityInsightsPanel />
              </div>
            </TabsContent>
          </Tabs>

          {/* Quick Links */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: 0.4 }}
            className="mt-12 glass rounded-2xl p-6"
          >
            <h3 className="text-lg font-semibold mb-4">Quick Links</h3>
            <div className="flex flex-wrap gap-3">
              <Link to="/about">
                <Button variant="outline" size="sm" className="gap-2 glass glass-hover">
                  <Settings className="h-4 w-4" />
                  About KeyBridge
                </Button>
              </Link>
              <Button variant="outline" size="sm" className="gap-2 glass glass-hover">
                <BarChart3 className="h-4 w-4" />
                API Documentation
              </Button>
            </div>
          </motion.div>
        </div>
      </main>

      {/* Modals */}
      <DHSessionModal
        isOpen={dhModalOpen}
        onClose={() => setDhModalOpen(false)}
        mode={dhModalMode}
      />
      <EncryptModal
        isOpen={encryptModalOpen}
        onClose={() => setEncryptModalOpen(false)}
        mode={encryptModalMode}
      />
      <OOBVerifyModal
        isOpen={oobModalOpen}
        onClose={() => setOobModalOpen(false)}
      />
    </div>
  );
};

export default Dashboard;
