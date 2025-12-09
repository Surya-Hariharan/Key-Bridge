import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ShieldCheck, Loader2, CheckCircle, Download, Clock, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Navbar } from "@/components/layout/Navbar";
import { SignatureViewer } from "@/components/protocol/SignatureViewer";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export default function OobVerify() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [loading, setLoading] = useState(false);
  const [tokenBlob, setTokenBlob] = useState(searchParams.get("token") || "");
  const [recipientEmail, setRecipientEmail] = useState("");
  const [countdown, setCountdown] = useState<number | null>(null);
  const [result, setResult] = useState<{
    reconstruction_token: string;
    expires_in: number;
    signature_kid: string;
    signature_algo: string;
    token_id: string;
    issued_at: string;
    expiry_at: string;
  } | null>(null);

  // Countdown timer
  useEffect(() => {
    if (countdown === null || countdown <= 0) return;
    
    const timer = setInterval(() => {
      setCountdown(prev => {
        if (prev === null || prev <= 1) {
          clearInterval(timer);
          toast.error("Reconstruction token expired");
          return null;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [countdown]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!tokenBlob || !recipientEmail) {
      toast.error("Please fill in all fields");
      return;
    }

    setLoading(true);
    try {
      const response = await api.verifyToken(tokenBlob, recipientEmail) as {
        reconstruction_token: string;
        expires_in: number;
      };
      
      // Mock additional signature data
      setResult({
        ...response,
        signature_kid: "key-001",
        signature_algo: "ES256",
        token_id: tokenBlob.slice(0, 16),
        issued_at: new Date(Date.now() - 300000).toISOString(),
        expiry_at: new Date(Date.now() + 3600000).toISOString(),
      });
      setCountdown(response.expires_in);
      toast.success("Token verified successfully");
    } catch (error) {
      toast.error("Token verification failed");
    } finally {
      setLoading(false);
    }
  };

  const handlePerformDecrypt = async () => {
    if (!result) return;
    
    // Navigate to download page or trigger decrypt
    toast.success("Initiating file reconstruction...");
    navigate("/files");
  };

  const formatCountdown = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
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
            <h1 className="text-3xl font-bold mb-2">Verify Token</h1>
            <p className="text-muted-foreground">
              Verify your out-of-band token to complete the key reconstruction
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
                  <Label htmlFor="token">Verification Token</Label>
                  <Input
                    id="token"
                    placeholder="Paste the token from your email"
                    value={tokenBlob}
                    onChange={(e) => setTokenBlob(e.target.value)}
                    className="font-mono"
                    required
                  />
                  <p className="text-xs text-muted-foreground">
                    Check your email for the verification token or follow the link
                  </p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="email">Your Email</Label>
                  <Input
                    id="email"
                    type="email"
                    placeholder="recipient@example.com"
                    value={recipientEmail}
                    onChange={(e) => setRecipientEmail(e.target.value)}
                    required
                  />
                  <p className="text-xs text-muted-foreground">
                    This must match the recipient email from the session
                  </p>
                </div>
              </div>

              <div className="glass rounded-xl p-4 flex items-start gap-3">
                <ShieldCheck className="h-5 w-5 text-primary mt-0.5" />
                <div className="text-sm">
                  <p className="font-medium mb-1">What happens next?</p>
                  <p className="text-muted-foreground">
                    After verification, you'll have a limited time window to perform the key 
                    reconstruction and download the decrypted file.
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
                    Verifying Token...
                  </>
                ) : (
                  <>
                    <ShieldCheck className="h-4 w-4 mr-2" />
                    Verify Token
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
                <div className="flex items-center justify-between mb-6">
                  <div className="flex items-center gap-3">
                    <div className="h-12 w-12 rounded-full bg-green-500/10 flex items-center justify-center">
                      <CheckCircle className="h-6 w-6 text-green-500" />
                    </div>
                    <div>
                      <h2 className="font-semibold text-lg">Token Verified</h2>
                      <p className="text-sm text-muted-foreground">
                        Ready for key reconstruction
                      </p>
                    </div>
                  </div>
                  
                  {countdown !== null && (
                    <div className={cn(
                      "flex items-center gap-2 px-4 py-2 rounded-lg",
                      countdown > 30 
                        ? "bg-primary/10 text-primary" 
                        : countdown > 10 
                          ? "bg-yellow-500/10 text-yellow-600 dark:text-yellow-400"
                          : "bg-destructive/10 text-destructive animate-pulse"
                    )}>
                      <Clock className="h-4 w-4" />
                      <span className="font-mono font-semibold">
                        {formatCountdown(countdown)}
                      </span>
                    </div>
                  )}
                </div>

                {countdown !== null && countdown <= 10 && (
                  <div className="flex items-center gap-2 p-3 bg-destructive/10 rounded-lg mb-4">
                    <AlertCircle className="h-4 w-4 text-destructive" />
                    <span className="text-sm text-destructive">
                      Time running out! Complete reconstruction now.
                    </span>
                  </div>
                )}
              </div>

              <SignatureViewer
                data={{
                  token_id: result.token_id,
                  signature_kid: result.signature_kid,
                  signature_algo: result.signature_algo,
                  issued_at: result.issued_at,
                  expiry_at: result.expiry_at,
                }}
              />

              <Button
                size="lg"
                className="w-full"
                onClick={handlePerformDecrypt}
                disabled={countdown === null}
              >
                <Download className="h-4 w-4 mr-2" />
                Perform Reconstruction
              </Button>
            </motion.div>
          )}
        </motion.div>
      </main>
    </div>
  );
}
