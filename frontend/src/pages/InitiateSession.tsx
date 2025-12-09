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
import { api } from "@/lib/api";

export default function InitiateSession() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [recipientEmail, setRecipientEmail] = useState("");
  const [ttlHours, setTtlHours] = useState("24");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [file, setFile] = useState<{ name: string; size: number; checksum: string } | null>(null);
  const [result, setResult] = useState<{
    session_id: string;
    vrh_tag: string;
    params: { p_bits?: number; curve?: string };
    file_id?: string;
  } | null>(null);

  const handleFileSelect = (uploadedFile: File, checksum: string) => {
    setSelectedFile(uploadedFile);
    setFile({
      name: uploadedFile.name,
      size: uploadedFile.size,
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
      ) as { 
        session_id: string; 
        server_pub: string;
        vrh_tag: string | null; 
        params: { p_bits?: number; curve?: string };
        status: string;
        created_at: string;
        expires_at: string;
        file_id?: string;
      };
      
      // Complete the session with a placeholder client_pub
      const completeResponse = await api.completeSession(
        response.session_id,
        "0000" // Placeholder as crypto is handled server-side
      ) as {
        token_id: string;
        status: string;
        vrh_tag: string;
        session_id: string;
      };
      
      setResult({
        session_id: completeResponse.session_id,
        vrh_tag: completeResponse.vrh_tag,
        params: response.params,
        file_id: response.file_id,
      });
      toast.success("DH session initiated successfully");
    } catch (error) {
      toast.error((error as Error).message || "Failed to initiate session");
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
                  onClear={() => setFile(null)}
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

                  {file && (
                    <div className="pt-4 border-t border-border">
                      <Label className="text-xs text-muted-foreground">Attached File</Label>
                      <p className="text-sm font-medium mt-1">{file.name}</p>
                      <HashView
                        hash={file.checksum}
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
