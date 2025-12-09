import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { Navbar } from "@/components/layout/Navbar";
import { SessionTable } from "@/components/widgets/SessionTable";
import { AgentAlertCard } from "@/components/common/AgentAlertCard";
import { RiskBadge } from "@/components/common/RiskBadge";
import { 
  Plus, 
  Shield, 
  Clock, 
  AlertTriangle,
  Activity,
  Bell
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Link } from "react-router-dom";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { sessionsApi, type Session } from "@/api/sessions";
import { agentApi, type AgentAlert } from "@/api/agent";

const Dashboard = () => {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [alerts, setAlerts] = useState<AgentAlert[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const loadData = async () => {
      const [sessionsData, alertsData] = await Promise.all([
        sessionsApi.list(),
        agentApi.getAlerts(false),
      ]);
      setSessions(sessionsData);
      setAlerts(alertsData);
      setIsLoading(false);
    };
    loadData();
  }, []);

  const activeSessions = sessions.filter(s => !['expired', 'revoked', 'used'].includes(s.status));
  const pendingOobs = sessions.filter(s => ['pending', 'token_created', 'delivered'].includes(s.status));
  const unacknowledgedAlerts = alerts.filter(a => !a.acknowledged);

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="pt-24 pb-12">
        <div className="container mx-auto px-4">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8"
          >
            <div>
              <h1 className="text-3xl font-bold mb-2">Dashboard</h1>
              <p className="text-muted-foreground">Manage sessions and monitor security</p>
            </div>
            <Link to="/sessions/new">
              <Button className="gap-2">
                <Plus className="h-4 w-4" />
                Create New Session
              </Button>
            </Link>
          </motion.div>

          {/* Summary Cards */}
          <div className="grid sm:grid-cols-3 gap-4 mb-8">
            <div className="glass rounded-xl p-6">
              <div className="flex items-center gap-3">
                <div className="p-3 rounded-lg bg-primary/10">
                  <Activity className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{activeSessions.length}</p>
                  <p className="text-sm text-muted-foreground">Active Sessions</p>
                </div>
              </div>
            </div>
            <div className="glass rounded-xl p-6">
              <div className="flex items-center gap-3">
                <div className="p-3 rounded-lg bg-yellow-500/10">
                  <Clock className="h-5 w-5 text-yellow-500" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{pendingOobs.length}</p>
                  <p className="text-sm text-muted-foreground">Pending OOBs</p>
                </div>
              </div>
            </div>
            <div className="glass rounded-xl p-6">
              <div className="flex items-center gap-3">
                <div className="p-3 rounded-lg bg-destructive/10">
                  <AlertTriangle className="h-5 w-5 text-destructive" />
                </div>
                <div>
                  <p className="text-2xl font-bold">{unacknowledgedAlerts.length}</p>
                  <p className="text-sm text-muted-foreground">Risk Alerts</p>
                </div>
              </div>
            </div>
          </div>

          {/* High Risk Alert Banner */}
          {unacknowledgedAlerts.some(a => a.type === 'high_risk' || a.type === 'mitm_suspected') && (
            <div className="glass rounded-xl p-4 mb-6 border-l-4 border-destructive bg-destructive/5">
              <div className="flex items-center gap-3">
                <Shield className="h-5 w-5 text-destructive" />
                <p className="font-medium">
                  High risk detected. Recommended action: Review alerts and rekey affected sessions.
                </p>
                <Link to="/alerts" className="ml-auto">
                  <Button variant="destructive" size="sm">View Alerts</Button>
                </Link>
              </div>
            </div>
          )}

          <Tabs defaultValue="sessions" className="space-y-6">
            <TabsList className="glass">
              <TabsTrigger value="sessions" className="gap-2">
                <Activity className="h-4 w-4" />
                Sessions
              </TabsTrigger>
              <TabsTrigger value="alerts" className="gap-2">
                <Bell className="h-4 w-4" />
                Alerts
                {unacknowledgedAlerts.length > 0 && (
                  <span className="ml-1 px-1.5 py-0.5 text-xs rounded-full bg-destructive text-destructive-foreground">
                    {unacknowledgedAlerts.length}
                  </span>
                )}
              </TabsTrigger>
            </TabsList>

            <TabsContent value="sessions">
              <SessionTable sessions={sessions} isLoading={isLoading} />
            </TabsContent>

            <TabsContent value="alerts">
              <div className="space-y-3">
                {alerts.length === 0 ? (
                  <div className="glass rounded-xl p-8 text-center text-muted-foreground">
                    No alerts to display
                  </div>
                ) : (
                  alerts.map((alert) => (
                    <AgentAlertCard
                      key={alert.id}
                      {...alert}
                      onAcknowledge={(id) => {
                        setAlerts(prev => prev.map(a => 
                          a.id === id ? { ...a, acknowledged: true } : a
                        ));
                      }}
                    />
                  ))
                )}
              </div>
            </TabsContent>
          </Tabs>
        </div>
      </main>
    </div>
  );
};

export default Dashboard;
