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
  const [linkCode, setLinkCode] = useState(searchParams.get("code") || "");
  const [downloading, setDownloading] = useState(false);
  const [countdown, setCountdown] = useState<number | null>(null);
  const [result, setResult] = useState<{
    valid: boolean;
    reconstruction_token?: string;
    session_id?: string;
    file_id?: string;
    expiry_at?: string;
    reason?: string;
  } | null>(null);

  // Auto-verify if code is in URL
  useEffect(() => {
    if (linkCode && !result) {
      handleVerify();
    }
  }, []);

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

  const handleVerify = async () => {
    if (!linkCode) {
      toast.error("Please enter a verification code");
      return;
    }

    setLoading(true);
    try {
      const response = await api.verifyOobToken(linkCode) as {
        valid: boolean;
        reconstruction_token?: string;
        session_id?: string;
        file_id?: string;
        expiry_at?: string;
        reason?: string;
      };
      
      setResult(response);
      
      if (response.valid && response.expiry_at) {
        const expiryTime = new Date(response.expiry_at).getTime();
        const now = Date.now();
        const secondsLeft = Math.floor((expiryTime - now) / 1000);
        setCountdown(Math.max(0, secondsLeft));
        toast.success("Token verified successfully");
      } else if (!response.valid) {
        toast.error(response.reason || "Token verification failed");
      }
    } catch (error) {
      toast.error((error as Error).message || "Token verification failed");
      setResult({
        valid: false,
        reason: (error as Error).message || "Verification failed",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    if (!result?.reconstruction_token) return;

    setDownloading(true);
    try {
      const { blob, filename } = await api.reconstructFile(result.reconstruction_token);
      
      // Create download link
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
      
      toast.success(`File downloaded: ${filename}`);
      
      // Mark as used
      setResult({
        ...result,
        valid: false,
        reason: "Token used - download complete",
      });
    } catch (error) {
      toast.error((error as Error).message || "Download failed");
    } finally {
      setDownloading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await handleVerify();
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
                  <Label htmlFor="linkCode">Verification Code</Label>
                  <Input
                    id="linkCode"
                    placeholder="Paste the code from your email"
                    value={linkCode}
                    onChange={(e) => setLinkCode(e.target.value)}
                    className="font-mono"
                    required
                  />
                  <p className="text-xs text-muted-foreground">
                    Check your email for the verification code or follow the link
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
                      <h2 className="font-semibold text-lg">Verification Successful</h2>
                      <p className="text-sm text-muted-foreground">
                        Ready to download your file
                      </p>
                    </div>
                  </div>
                </div>

                <div className="space-y-3 text-sm">
                  {result.session_id && (
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Session ID:</span>
                      <span className="font-mono">{result.session_id}</span>
                    </div>
                  )}
                  {result.file_id && (
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">File ID:</span>
                      <span className="font-mono">{result.file_id}</span>
                    </div>
                  )}
                  {result.expiry_at && (
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Expires At:</span>
                      <span className="font-mono">{new Date(result.expiry_at).toLocaleString()}</span>
                    </div>
                  )}
                </div>
              </div>

              <Button
                size="lg"
                className="w-full"
                onClick={handleDownload}
                disabled={downloading || !result.reconstruction_token}
              >
                {downloading ? (
                  <>
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    Downloading File...
                  </>
                ) : (
                  <>
                    <Download className="h-4 w-4 mr-2" />
                    Download File
                  </>
                )}
              </Button>
            </motion.div>
          )}
        </motion.div>
      </main>
    </div>
  );
}
