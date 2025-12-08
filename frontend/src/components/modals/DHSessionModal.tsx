import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Mail, Loader2, KeyRound, Copy, CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";

interface DHSessionModalProps {
  isOpen: boolean;
  onClose: () => void;
  mode: "initiate" | "complete";
}

export function DHSessionModal({ isOpen, onClose, mode }: DHSessionModalProps) {
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [result, setResult] = useState<{
    sessionId?: string;
    publicKey?: string;
  } | null>(null);

  const [formData, setFormData] = useState({
    recipientEmail: "",
    sessionId: "",
    publicKey: "",
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    // Simulate API call
    await new Promise((resolve) => setTimeout(resolve, 1500));

    if (mode === "initiate") {
      setResult({
        sessionId: "sess_" + Math.random().toString(36).substring(2, 15),
        publicKey: "pk_" + Math.random().toString(36).substring(2, 30),
      });
      toast.success("DH Session Initiated", {
        description: "Session created successfully. Share the public key with the recipient.",
      });
    } else {
      toast.success("DH Session Completed", {
        description: "Shared secret has been established successfully.",
      });
      onClose();
    }

    setLoading(false);
  };

  const handleCopy = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    toast.success(`${label} copied to clipboard`);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleClose = () => {
    setResult(null);
    setFormData({ recipientEmail: "", sessionId: "", publicKey: "" });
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
            className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-full max-w-lg z-50"
          >
            <div className="glass rounded-2xl p-6 mx-4 glow-subtle">
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg gradient-primary">
                    <KeyRound className="h-5 w-5 text-primary-foreground" />
                  </div>
                  <h2 className="text-xl font-semibold">
                    {mode === "initiate" ? "Initiate DH Session" : "Complete DH Session"}
                  </h2>
                </div>
                <Button variant="ghost" size="icon" onClick={handleClose}>
                  <X className="h-5 w-5" />
                </Button>
              </div>

              {result ? (
                <div className="space-y-4">
                  <div className="p-4 rounded-lg bg-green-500/10 border border-green-500/20">
                    <p className="text-sm text-green-500 font-medium mb-4">
                      Session initiated successfully!
                    </p>
                    <div className="space-y-3">
                      <div>
                        <Label className="text-xs text-muted-foreground">Session ID</Label>
                        <div className="flex items-center gap-2 mt-1">
                          <code className="flex-1 text-sm bg-muted/50 px-3 py-2 rounded font-mono truncate">
                            {result.sessionId}
                          </code>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleCopy(result.sessionId!, "Session ID")}
                          >
                            {copied ? (
                              <CheckCircle2 className="h-4 w-4 text-green-500" />
                            ) : (
                              <Copy className="h-4 w-4" />
                            )}
                          </Button>
                        </div>
                      </div>
                      <div>
                        <Label className="text-xs text-muted-foreground">Public Key</Label>
                        <div className="flex items-center gap-2 mt-1">
                          <code className="flex-1 text-sm bg-muted/50 px-3 py-2 rounded font-mono truncate">
                            {result.publicKey}
                          </code>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleCopy(result.publicKey!, "Public Key")}
                          >
                            <Copy className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>
                    </div>
                  </div>
                  <Button onClick={handleClose} className="w-full gradient-primary border-0">
                    Done
                  </Button>
                </div>
              ) : (
                <form onSubmit={handleSubmit} className="space-y-4">
                  {mode === "initiate" ? (
                    <div className="space-y-2">
                      <Label htmlFor="recipientEmail">Recipient Email</Label>
                      <div className="relative">
                        <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                        <Input
                          id="recipientEmail"
                          type="email"
                          placeholder="recipient@example.com"
                          className="pl-10 glass"
                          value={formData.recipientEmail}
                          onChange={(e) =>
                            setFormData({ ...formData, recipientEmail: e.target.value })
                          }
                          required
                        />
                      </div>
                      <p className="text-xs text-muted-foreground">
                        An OOB verification token will be sent to this email.
                      </p>
                    </div>
                  ) : (
                    <>
                      <div className="space-y-2">
                        <Label htmlFor="sessionId">Session ID</Label>
                        <Input
                          id="sessionId"
                          type="text"
                          placeholder="sess_..."
                          className="glass font-mono"
                          value={formData.sessionId}
                          onChange={(e) =>
                            setFormData({ ...formData, sessionId: e.target.value })
                          }
                          required
                        />
                      </div>
                      <div className="space-y-2">
                        <Label htmlFor="publicKey">Your Public Key</Label>
                        <Input
                          id="publicKey"
                          type="text"
                          placeholder="pk_..."
                          className="glass font-mono"
                          value={formData.publicKey}
                          onChange={(e) =>
                            setFormData({ ...formData, publicKey: e.target.value })
                          }
                          required
                        />
                      </div>
                    </>
                  )}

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
                      ) : mode === "initiate" ? (
                        "Initiate Session"
                      ) : (
                        "Complete Session"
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
