import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { useParams } from "react-router-dom";
import { RefreshCw, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Navbar } from "@/components/layout/Navbar";
import { SessionHeader } from "@/components/protocol/SessionHeader";
import { Timeline } from "@/components/protocol/Timeline";
import { ExportButton } from "@/components/protocol/ExportButton";
import { SignatureViewer } from "@/components/protocol/SignatureViewer";
import { toast } from "sonner";
import { api, AuditEvent } from "@/lib/api";

interface SessionData {
  session_id: string;
  initiator_email: string;
  recipient_email: string;
  status: string;
  created_at: string;
  expires_at: string;
  vrh_tag: string;
  params: { p_bits?: number; curve?: string };
  token?: {
    token_id: string;
    signature_kid: string;
    signature_algo: string;
    issued_at: string;
    expiry_at?: string;
  };
  file?: { name: string; size: number; checksum?: string };
}

// Mock session data for demo
const mockSession: SessionData = {
  session_id: "sess_" + crypto.randomUUID(),
  initiator_email: "alice@example.com",
  recipient_email: "bob@example.com",
  status: "verified",
  created_at: new Date(Date.now() - 3600000).toISOString(),
  expires_at: new Date(Date.now() + 7200000).toISOString(),
  vrh_tag: Array.from({ length: 64 }, () => "0123456789abcdef"[Math.floor(Math.random() * 16)]).join(""),
  params: { p_bits: 3072, curve: "FFDHE3072" },
  token: {
    token_id: "tok_" + crypto.randomUUID().slice(0, 8),
    signature_kid: "key-001",
    signature_algo: "ES256",
    issued_at: new Date(Date.now() - 1800000).toISOString(),
    expiry_at: new Date(Date.now() + 5400000).toISOString(),
  },
  file: { name: "confidential-report.pdf", size: 2457600 },
};

export default function SessionDetail() {
  const { sessionId } = useParams();
  const [session, setSession] = useState<SessionData | null>(null);
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const fetchSessionData = async () => {
    try {
      // In real app: const data = await api.getSession(sessionId);
      // Using mock data for demo
      setSession({ ...mockSession, session_id: sessionId || mockSession.session_id });
      
      const auditResponse = await api.getSessionAudit(sessionId || "") as { events: AuditEvent[] };
      setEvents(auditResponse.events);
    } catch (error) {
      toast.error("Failed to load session data");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchSessionData();
    
    // Poll for updates every 10 seconds when session is pending
    const interval = setInterval(() => {
      if (session?.status === "pending" || session?.status === "token_created") {
        fetchSessionData();
      }
    }, 10000);

    return () => clearInterval(interval);
  }, [sessionId]);

  const handleRefresh = () => {
    setRefreshing(true);
    fetchSessionData();
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-background">
        <Navbar />
        <div className="flex items-center justify-center h-[60vh]">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      </div>
    );
  }

  if (!session) {
    return (
      <div className="min-h-screen bg-background">
        <Navbar />
        <div className="container mx-auto px-4 pt-24 text-center">
          <h1 className="text-2xl font-bold mb-2">Session Not Found</h1>
          <p className="text-muted-foreground">The requested session could not be found.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="container mx-auto px-4 pt-24 pb-12">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-4xl mx-auto space-y-6"
        >
          {/* Header with controls */}
          <div className="flex items-center justify-between gap-4 flex-wrap">
            <div>
              <h1 className="text-2xl font-bold">Session Details</h1>
              <p className="text-muted-foreground text-sm">
                Full audit trail and transparency view
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handleRefresh}
                disabled={refreshing}
              >
                <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
                Refresh
              </Button>
              <ExportButton sessionId={session.session_id} events={events} />
            </div>
          </div>

          {/* Session Header */}
          <SessionHeader
            sessionId={session.session_id}
            initiatorEmail={session.initiator_email}
            recipientEmail={session.recipient_email}
            status={session.status}
            createdAt={session.created_at}
            expiresAt={session.expires_at}
            vrhTag={session.vrh_tag}
            params={session.params}
          />

          {/* Tabs for Timeline and Proofs */}
          <Tabs defaultValue="timeline" className="w-full">
            <TabsList className="w-full justify-start glass">
              <TabsTrigger value="timeline">Audit Timeline</TabsTrigger>
              <TabsTrigger value="signature">Signature Proof</TabsTrigger>
              {session.file && <TabsTrigger value="file">File Info</TabsTrigger>}
            </TabsList>

            <TabsContent value="timeline" className="mt-6">
              <div className="glass rounded-xl p-6">
                <h2 className="font-semibold mb-4">Event Timeline</h2>
                <Timeline 
                  events={events} 
                  onViewProof={(event) => {
                    toast.info(`Fetching proof for ${event.event_type}...`);
                  }}
                />
              </div>
            </TabsContent>

            <TabsContent value="signature" className="mt-6">
              {session.token ? (
                <SignatureViewer data={session.token} />
              ) : (
                <div className="glass rounded-xl p-6 text-center text-muted-foreground">
                  No token created yet
                </div>
              )}
            </TabsContent>

            {session.file && (
              <TabsContent value="file" className="mt-6">
                <div className="glass rounded-xl p-6">
                  <h2 className="font-semibold mb-4">Attached File</h2>
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-muted-foreground">Filename</span>
                      <span className="font-medium">{session.file.name}</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-muted-foreground">Size</span>
                      <span>{(session.file.size / 1024 / 1024).toFixed(2)} MB</span>
                    </div>
                    {session.file.checksum && (
                      <div className="pt-3 border-t border-border">
                        <span className="text-xs text-muted-foreground block mb-1">SHA-256 Checksum</span>
                        <code className="text-xs font-mono bg-muted/50 px-2 py-1 rounded break-all">
                          {session.file.checksum}
                        </code>
                      </div>
                    )}
                  </div>
                </div>
              </TabsContent>
            )}
          </Tabs>
        </motion.div>
      </main>
    </div>
  );
}
