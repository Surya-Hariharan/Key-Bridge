import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Fingerprint, Loader2, CheckCircle2, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";

interface OOBVerifyModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function OOBVerifyModal({ isOpen, onClose }: OOBVerifyModalProps) {
  const [loading, setLoading] = useState(false);
  const [token, setToken] = useState("");
  const [result, setResult] = useState<"success" | "error" | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    // Simulate API call
    await new Promise((resolve) => setTimeout(resolve, 1500));

    // Simulate success/failure
    const success = Math.random() > 0.3;
    setResult(success ? "success" : "error");

    if (success) {
      toast.success("Token Verified", {
        description: "The OOB token has been verified successfully.",
      });
    } else {
      toast.error("Verification Failed", {
        description: "The token is invalid or has expired.",
      });
    }

    setLoading(false);
  };

  const handleClose = () => {
    setResult(null);
    setToken("");
    onClose();
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={handleClose}
            className="fixed inset-0 bg-background/80 backdrop-blur-sm z-50"
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-full max-w-md z-50"
          >
            <div className="glass rounded-2xl p-6 mx-4 glow-subtle">
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg gradient-primary">
                    <Fingerprint className="h-5 w-5 text-primary-foreground" />
                  </div>
                  <h2 className="text-xl font-semibold">Verify OOB Token</h2>
                </div>
                <Button variant="ghost" size="icon" onClick={handleClose}>
                  <X className="h-5 w-5" />
                </Button>
              </div>

              {result ? (
                <div className="space-y-4">
                  <div
                    className={`p-6 rounded-lg text-center ${
                      result === "success"
                        ? "bg-green-500/10 border border-green-500/20"
                        : "bg-destructive/10 border border-destructive/20"
                    }`}
                  >
                    {result === "success" ? (
                      <>
                        <CheckCircle2 className="h-12 w-12 text-green-500 mx-auto mb-3" />
                        <p className="text-lg font-medium mb-1">Verification Successful!</p>
                        <p className="text-sm text-muted-foreground">
                          The session has been verified. You can now securely exchange messages.
                        </p>
                      </>
                    ) : (
                      <>
                        <AlertCircle className="h-12 w-12 text-destructive mx-auto mb-3" />
                        <p className="text-lg font-medium mb-1">Verification Failed</p>
                        <p className="text-sm text-muted-foreground">
                          The token is invalid, expired, or has already been used.
                        </p>
                      </>
                    )}
                  </div>
                  <Button
                    onClick={result === "success" ? handleClose : () => setResult(null)}
                    className="w-full gradient-primary border-0"
                  >
                    {result === "success" ? "Continue" : "Try Again"}
                  </Button>
                </div>
              ) : (
                <form onSubmit={handleSubmit} className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="token">Verification Token</Label>
                    <Input
                      id="token"
                      type="text"
                      placeholder="tok_..."
                      className="glass font-mono"
                      value={token}
                      onChange={(e) => setToken(e.target.value)}
                      required
                    />
                    <p className="text-xs text-muted-foreground">
                      Enter the token received via email or from the verification link.
                    </p>
                  </div>

                  <div className="flex gap-3 pt-2">
                    <Button
                      type="button"
                      variant="outline"
                      className="flex-1 glass"
                      onClick={handleClose}
                    >
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      className="flex-1 gradient-primary border-0"
                      disabled={loading}
                    >
                      {loading ? (
                        <Loader2 className="h-5 w-5 animate-spin" />
                      ) : (
                        "Verify Token"
                      )}
                    </Button>
                  </div>
                </form>
              )}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
