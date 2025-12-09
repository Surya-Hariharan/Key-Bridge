import { useState } from "react";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { Send, Loader2, Shield, Clock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Navbar } from "@/components/layout/Navbar";
import { FileUploader } from "@/components/protocol/FileUploader";
import { HashView } from "@/components/protocol/HashView";
import { toast } from "sonner";
import { api, ApiError } from "@/lib/api";

const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB

export default function InitiateSession() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [recipientEmail, setRecipientEmail] = useState("");
  const [ttlHours, setTtlHours] = useState("24");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [fileInfo, setFileInfo] = useState<{ name: string; size: number; checksum: string } | null>(null);
  const [result, setResult] = useState<{
    session_id: string;
    file_id?: string;
    vrh_tag: string;
    params: { p_bits?: number; curve?: string };
  } | null>(null);

  const handleFileSelect = (file: File, checksum: string) => {
    if (file.size > MAX_FILE_SIZE) {
      toast.error("File too large. Maximum size is 50MB");
      return;
    }
    setSelectedFile(file);
    setFileInfo({
      name: file.name,
      size: file.size,
      checksum,
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!recipientEmail) {
      toast.error("Please enter recipient email");
      return;
    }

    setLoading(true);
    try {
      const response = await api.initiateSession(
        recipientEmail,
        parseInt(ttlHours) * 3600,
        selectedFile || undefined
      ) as { session_id: string; file_id?: string; vrh_tag: string; params: { p_bits?: number; curve?: string } };
      
      setResult(response);
      toast.success(selectedFile ? "File uploaded and session initiated" : "DH session initiated successfully");
    } catch (error) {
      if (error instanceof ApiError) {
        if (error.status === 413) {
          toast.error("File too large. Maximum size is 50MB");
        } else {
          toast.error(error.message);
        }
      } else {
        toast.error("Failed to initiate session");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleViewSession = () => {
    if (result) {
      navigate(`/session/${result.session_id}`);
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
            <h1 className="text-3xl font-bold mb-2">Start Secure Transfer</h1>
            <p className="text-muted-foreground">
              Initiate a Diffie-Hellman key exchange session with out-of-band verification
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
                  <Label htmlFor="recipient">Recipient Email</Label>
                  <Input
                    id="recipient"
                    type="email"
                    placeholder="recipient@example.com"
                    value={recipientEmail}
                    onChange={(e) => setRecipientEmail(e.target.value)}
                    required
                  />
                  <p className="text-xs text-muted-foreground">
                    The recipient will receive an OOB verification token via email
                  </p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="ttl">Session Expiry (hours)</Label>
                  <div className="flex items-center gap-2">
                    <Clock className="h-4 w-4 text-muted-foreground" />
                    <Input
                      id="ttl"
                      type="number"
                      min="1"
                      max="168"
                      value={ttlHours}
                      onChange={(e) => setTtlHours(e.target.value)}
                      className="w-24"
                    />
                    <span className="text-sm text-muted-foreground">hours</span>
                  </div>
                </div>
              </div>

              <div className="glass rounded-xl p-6 space-y-4">
                <div className="flex items-center gap-2 mb-2">
                  <Shield className="h-5 w-5 text-primary" />
                  <h2 className="font-medium">File to Encrypt (Optional)</h2>
                </div>
                <FileUploader
                  onFileSelect={handleFileSelect}
                  onClear={() => {
                    setSelectedFile(null);
                    setFileInfo(null);
                  }}
                  maxSize={MAX_FILE_SIZE}
                />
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
                    Initiating Session...
                  </>
                ) : (
                  <>
                    <Send className="h-4 w-4 mr-2" />
                    Start Secure Transfer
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
                    <Shield className="h-6 w-6 text-green-500" />
                  </div>
                  <div>
                    <h2 className="font-semibold text-lg">Session Created</h2>
                    <p className="text-sm text-muted-foreground">
                      Waiting for recipient to submit public key...
                    </p>
                  </div>
                </div>

                <div className="space-y-4">
                  <div>
                    <Label className="text-xs text-muted-foreground">Session ID</Label>
                    <code className="block mt-1 text-sm font-mono bg-muted/50 px-3 py-2 rounded break-all">
                      {result.session_id}
                    </code>
                  </div>

                  <HashView
                    hash={result.vrh_tag}
                    label="VRH Integrity Tag"
                    tooltip="Variable-Round-Hash tag — integrity proof for public key exchange. Both parties must see the same value to detect MITM attacks."
                    truncateLength={32}
                  />

                  <div className="flex items-center gap-2 text-sm">
                    <span className="text-muted-foreground">Parameters:</span>
                    <code className="font-mono bg-muted/50 px-2 py-0.5 rounded text-xs">
                      {result.params.curve || `FFDHE-${result.params.p_bits}`}
                    </code>
                  </div>

                  {fileInfo && (
                    <div className="pt-4 border-t border-border">
                      <Label className="text-xs text-muted-foreground">Attached File</Label>
                      <p className="text-sm font-medium mt-1">{fileInfo.name}</p>
                      <HashView
                        hash={fileInfo.checksum}
                        label="File Checksum"
                        truncateLength={24}
                        className="mt-2"
                      />
                    </div>
                  )}
                </div>
              </div>

              <div className="flex gap-3">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => setResult(null)}
                >
                  Start New Session
                </Button>
                <Button
                  className="flex-1"
                  onClick={handleViewSession}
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
