import { useState, useEffect } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Download, Loader2, Shield, AlertCircle, CheckCircle, Clock, XCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Navbar } from "@/components/layout/Navbar";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";

type VerifyStatus = "idle" | "verifying" | "verified" | "downloading" | "completed" | "error";

interface VerifyResult {
  reconstruction_token: string;
  expires_in: number;
  file_name?: string;
  file_size?: number;
}

export default function ReceiveFile() {
  const [searchParams] = useSearchParams();
  const codeFromUrl = searchParams.get("code") || "";
  
  const [code, setCode] = useState(codeFromUrl);
  const [status, setStatus] = useState<VerifyStatus>(codeFromUrl ? "verifying" : "idle");
  const [result, setResult] = useState<VerifyResult | null>(null);
  const [countdown, setCountdown] = useState(0);
  const [errorMessage, setErrorMessage] = useState("");

  // Auto-verify if code is in URL
  useEffect(() => {
    if (codeFromUrl) {
      handleVerify(codeFromUrl);
    }
  }, [codeFromUrl]);

  // Countdown timer for reconstruction token
  useEffect(() => {
    if (countdown <= 0) return;
    
    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          setStatus("error");
          setErrorMessage("Token expired — request a new transfer.");
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [countdown]);

  const handleVerify = async (verifyCode: string) => {
    if (!verifyCode.trim()) {
      toast.error("Please enter a verification code");
      return;
    }

    setStatus("verifying");
    setErrorMessage("");
    
    try {
      const response = await api.verifyDownloadCode(verifyCode.trim()) as VerifyResult;
      setResult(response);
      setCountdown(response.expires_in || 60);
      setStatus("verified");
      toast.success("Token verified — you can now download the file");
    } catch (error) {
      setStatus("error");
      if (error instanceof ApiError) {
        if (error.status === 410) {
          if (error.message.includes("used")) {
            setErrorMessage("Token already used — the file has already been downloaded.");
          } else {
            setErrorMessage("Token expired — request a new transfer.");
          }
        } else if (error.status === 404) {
          setErrorMessage("Invalid code — please check and try again.");
        } else {
          setErrorMessage(error.message || "Verification failed");
        }
      } else {
        setErrorMessage("Failed to verify code. Please try again.");
      }
    }
  };

  const handleDownload = async () => {
    if (!result?.reconstruction_token) {
      toast.error("No valid reconstruction token");
      return;
    }

    setStatus("downloading");
    
    try {
      const blob = await api.reconstructAndDownload(result.reconstruction_token);
      
      // Create download link
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = result.file_name || "decrypted-file";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
      
      setStatus("completed");
      toast.success("File downloaded successfully");
    } catch (error) {
      setStatus("error");
      if (error instanceof ApiError) {
        setErrorMessage(error.message || "Download failed");
      } else {
        setErrorMessage("Failed to download file. Please try again.");
      }
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    handleVerify(code);
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  const formatBytes = (bytes?: number) => {
    if (!bytes) return "";
    const units = ["B", "KB", "MB", "GB"];
    let unitIndex = 0;
    let size = bytes;
    while (size >= 1024 && unitIndex < units.length - 1) {
      size /= 1024;
      unitIndex++;
    }
    return `${size.toFixed(1)} ${units[unitIndex]}`;
  };

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="container mx-auto px-4 pt-24 pb-12">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-lg mx-auto"
        >
          <div className="mb-8 text-center">
            <div className="h-16 w-16 rounded-2xl gradient-primary mx-auto mb-4 flex items-center justify-center">
              <Download className="h-8 w-8 text-primary-foreground" />
            </div>
            <h1 className="text-3xl font-bold mb-2">Receive Secure File</h1>
            <p className="text-muted-foreground">
              Enter your verification code to download the encrypted file
            </p>
          </div>

          {/* Idle / Input State */}
          {status === "idle" && (
            <motion.form
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              onSubmit={handleSubmit}
              className="space-y-6"
            >
              <div className="glass rounded-xl p-6 space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="code">Verification Code</Label>
                  <Input
                    id="code"
                    type="text"
                    placeholder="Enter the code from your email"
                    value={code}
                    onChange={(e) => setCode(e.target.value)}
                    className="font-mono text-center text-lg tracking-widest"
                    required
                  />
                  <p className="text-xs text-muted-foreground text-center">
                    Check the email sent by the sender for your unique verification code
                  </p>
                </div>
              </div>

              <Button type="submit" size="lg" className="w-full">
                <Shield className="h-4 w-4 mr-2" />
                Verify Code
              </Button>
            </motion.form>
          )}

          {/* Verifying State */}
          {status === "verifying" && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="glass rounded-xl p-8 text-center"
            >
              <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
              <p className="text-lg font-medium">Verifying your code...</p>
              <p className="text-sm text-muted-foreground mt-2">
                Please wait while we validate your access
              </p>
            </motion.div>
          )}

          {/* Verified State */}
          {status === "verified" && result && (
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
                    <h2 className="font-semibold text-lg">Token Verified</h2>
                    <p className="text-sm text-muted-foreground">
                      Ready to download your file
                    </p>
                  </div>
                </div>

                {(result.file_name || result.file_size) && (
                  <div className="space-y-2 mb-4 p-4 bg-muted/30 rounded-lg">
                    {result.file_name && (
                      <p className="text-sm">
                        <span className="text-muted-foreground">File: </span>
                        <span className="font-medium">{result.file_name}</span>
                      </p>
                    )}
                    {result.file_size && (
                      <p className="text-sm">
                        <span className="text-muted-foreground">Size: </span>
                        <span className="font-medium">{formatBytes(result.file_size)}</span>
                      </p>
                    )}
                  </div>
                )}

                <div className="flex items-center gap-2 text-sm p-3 rounded-lg bg-amber-500/10 border border-amber-500/20">
                  <Clock className="h-4 w-4 text-amber-500" />
                  <span className="text-amber-600 dark:text-amber-400">
                    Token expires in: <span className="font-mono font-bold">{formatTime(countdown)}</span>
                  </span>
                </div>
              </div>

              <Button
                size="lg"
                className="w-full"
                onClick={handleDownload}
              >
                <Download className="h-4 w-4 mr-2" />
                Download Decrypted File
              </Button>
            </motion.div>
          )}

          {/* Downloading State */}
          {status === "downloading" && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="glass rounded-xl p-8 text-center"
            >
              <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
              <p className="text-lg font-medium">Downloading and decrypting...</p>
              <p className="text-sm text-muted-foreground mt-2">
                Your file is being securely reconstructed
              </p>
            </motion.div>
          )}

          {/* Completed State */}
          {status === "completed" && (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="space-y-6"
            >
              <div className="glass rounded-xl p-6 text-center">
                <div className="h-16 w-16 rounded-full bg-green-500/10 mx-auto mb-4 flex items-center justify-center">
                  <CheckCircle className="h-8 w-8 text-green-500" />
                </div>
                <h2 className="font-semibold text-xl mb-2">Download Complete!</h2>
                <p className="text-muted-foreground">
                  Your file has been securely downloaded and decrypted
                </p>
              </div>

              <div className="flex gap-3">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => {
                    setStatus("idle");
                    setCode("");
                    setResult(null);
                  }}
                >
                  Receive Another
                </Button>
                <Link to="/" className="flex-1">
                  <Button className="w-full">
                    Go Home
                  </Button>
                </Link>
              </div>
            </motion.div>
          )}

          {/* Error State */}
          {status === "error" && (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="space-y-6"
            >
              <div className="glass rounded-xl p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="h-12 w-12 rounded-full bg-destructive/10 flex items-center justify-center">
                    <XCircle className="h-6 w-6 text-destructive" />
                  </div>
                  <div>
                    <h2 className="font-semibold text-lg">Verification Failed</h2>
                    <p className="text-sm text-muted-foreground">{errorMessage}</p>
                  </div>
                </div>
                
                <div className="flex items-start gap-2 text-sm p-3 rounded-lg bg-muted/30">
                  <AlertCircle className="h-4 w-4 text-muted-foreground mt-0.5" />
                  <span className="text-muted-foreground">
                    If you believe this is an error, contact the sender for a new transfer.
                  </span>
                </div>
              </div>

              <Button
                variant="outline"
                className="w-full"
                onClick={() => {
                  setStatus("idle");
                  setErrorMessage("");
                }}
              >
                Try Again
              </Button>
            </motion.div>
          )}
        </motion.div>
      </main>
    </div>
  );
}
