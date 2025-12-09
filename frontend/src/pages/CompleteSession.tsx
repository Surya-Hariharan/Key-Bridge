import { useState } from "react";
import { motion } from "framer-motion";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Key, Loader2, Shield, CheckCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Navbar } from "@/components/layout/Navbar";
import { HashView } from "@/components/protocol/HashView";
import { toast } from "sonner";
import { api } from "@/lib/api";

export default function CompleteSession() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(searchParams.get("session") || "");
  const [clientPublicKey, setClientPublicKey] = useState("");
  const [result, setResult] = useState<{
    token_id: string;
    vrh_tag: string;
    status: string;
  } | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!sessionId || !clientPublicKey) {
      toast.error("Please fill in all fields");
      return;
    }

    setLoading(true);
    try {
      const response = await api.completeSession(sessionId, clientPublicKey) as {
        token_id: string;
        vrh_tag: string;
        status: string;
      };
      
      setResult(response);
      toast.success("Session completed successfully");
    } catch (error) {
      toast.error("Failed to complete session");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="container mx-auto px-4 pt-24 pb-12">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-2xl mx-auto"
        >
          <div className="mb-8">
            <h1 className="text-3xl font-bold mb-2">Complete Key Exchange</h1>
            <p className="text-muted-foreground">
              Submit your public key to complete the Diffie-Hellman exchange
            </p>
          </div>

          {!result ? (
            <motion.form
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              onSubmit={handleSubmit}
              className="space-y-6"
            >
              <div className="glass rounded-xl p-6 space-y-6">
                <div className="space-y-2">
                  <Label htmlFor="sessionId">Session ID</Label>
                  <Input
                    id="sessionId"
                    placeholder="Enter session ID or paste from invitation link"
                    value={sessionId}
                    onChange={(e) => setSessionId(e.target.value)}
                    required
                  />
                  <p className="text-xs text-muted-foreground">
                    This was provided by the session initiator
                  </p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="publicKey">Your Public Key</Label>
                  <Textarea
                    id="publicKey"
                    placeholder="Paste your public key (base64 encoded)"
                    value={clientPublicKey}
                    onChange={(e) => setClientPublicKey(e.target.value)}
                    rows={4}
                    className="font-mono text-sm"
                    required
                  />
                  <p className="text-xs text-muted-foreground">
                    Your public key will be combined with the server's to derive the shared secret
                  </p>
                </div>
              </div>

              <div className="glass rounded-xl p-4 flex items-start gap-3">
                <Shield className="h-5 w-5 text-primary mt-0.5" />
                <div className="text-sm">
                  <p className="font-medium mb-1">Security Note</p>
                  <p className="text-muted-foreground">
                    After completing the exchange, an OOB verification token will be sent to you.
                    Compare the VRH tag with the initiator to detect any man-in-the-middle attacks.
                  </p>
                </div>
              </div>

              <Button
                type="submit"
                size="lg"
                className="w-full"
                disabled={loading}
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Completing Exchange...
                  </>
                ) : (
                  <>
                    <Key className="h-4 w-4 mr-2" />
                    Submit My Public Key
                  </>
                )}
              </Button>
            </motion.form>
          ) : (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="space-y-6"
            >
              <div className="glass rounded-xl p-6">
                <div className="flex items-center gap-3 mb-6">
                  <div className="h-12 w-12 rounded-full bg-green-500/10 flex items-center justify-center">
                    <CheckCircle className="h-6 w-6 text-green-500" />
                  </div>
                  <div>
                    <h2 className="font-semibold text-lg">Key Exchange Complete</h2>
                    <p className="text-sm text-muted-foreground">
                      Check your email for the verification token
                    </p>
                  </div>
                </div>

                <div className="space-y-4">
                  <div>
                    <Label className="text-xs text-muted-foreground">Token ID</Label>
                    <code className="block mt-1 text-sm font-mono bg-muted/50 px-3 py-2 rounded">
                      {result.token_id.slice(0, 16)}...
                    </code>
                  </div>

                  <HashView
                    hash={result.vrh_tag}
                    label="VRH Integrity Tag"
                    tooltip="Compare this tag with the initiator. If they don't match, the exchange may have been tampered with."
                    truncateLength={32}
                  />

                  <div className="p-4 bg-primary/5 rounded-lg border border-primary/10">
                    <p className="text-sm font-medium flex items-center gap-2">
                      <Shield className="h-4 w-4 text-primary" />
                      Important Security Step
                    </p>
                    <p className="text-sm text-muted-foreground mt-1">
                      Verify the VRH tag matches what the initiator sees. This confirms no MITM attack occurred.
                    </p>
                  </div>
                </div>
              </div>

              <div className="flex gap-3">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => navigate("/verify")}
                >
                  Verify Token
                </Button>
                <Button
                  className="flex-1"
                  onClick={() => navigate(`/session/${sessionId}`)}
                >
                  View Session Details
                </Button>
              </div>
            </motion.div>
          )}
        </motion.div>
      </main>
    </div>
  );
}
