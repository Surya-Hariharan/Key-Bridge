import { useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Upload, FileKey, Loader2, Download, CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";

interface EncryptModalProps {
  isOpen: boolean;
  onClose: () => void;
  mode: "encrypt" | "decrypt";
}

export function EncryptModal({ isOpen, onClose, mode }: EncryptModalProps) {
  const [loading, setLoading] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [result, setResult] = useState<{ fileName: string } | null>(null);
  const [formData, setFormData] = useState({
    sessionId: "",
    aad: "",
    token: "",
  });

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFile(e.dataTransfer.files[0]);
    }
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      toast.error("Please select a file");
      return;
    }

    setLoading(true);

    // Simulate API call with progress
    await new Promise((resolve) => setTimeout(resolve, 2000));

    const resultFileName = mode === "encrypt" 
      ? `${file.name}.enc` 
      : file.name.replace(".enc", "");

    setResult({ fileName: resultFileName });
    toast.success(
      mode === "encrypt" ? "File Encrypted" : "File Decrypted",
      { description: `${resultFileName} is ready for download.` }
    );

    setLoading(false);
  };

  const handleClose = () => {
    setResult(null);
    setFile(null);
    setFormData({ sessionId: "", aad: "", token: "" });
    onClose();
  };

  const handleDownload = () => {
    toast.success("Download started", { description: result?.fileName });
    handleClose();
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
                    <FileKey className="h-5 w-5 text-primary-foreground" />
                  </div>
                  <h2 className="text-xl font-semibold">
                    {mode === "encrypt" ? "Encrypt File" : "Decrypt File"}
                  </h2>
                </div>
                <Button variant="ghost" size="icon" onClick={handleClose}>
                  <X className="h-5 w-5" />
                </Button>
              </div>

              {result ? (
                <div className="space-y-4">
                  <div className="p-6 rounded-lg bg-green-500/10 border border-green-500/20 text-center">
                    <CheckCircle2 className="h-12 w-12 text-green-500 mx-auto mb-3" />
                    <p className="text-lg font-medium mb-1">
                      {mode === "encrypt" ? "Encryption Complete!" : "Decryption Complete!"}
                    </p>
                    <p className="text-sm text-muted-foreground">
                      {result.fileName}
                    </p>
                  </div>
                  <Button onClick={handleDownload} className="w-full gradient-primary border-0 gap-2">
                    <Download className="h-4 w-4" />
                    Download File
                  </Button>
                </div>
              ) : (
                <form onSubmit={handleSubmit} className="space-y-4">
                  {/* File Upload */}
                  <div
                    className={`relative border-2 border-dashed rounded-xl p-8 text-center transition-colors ${
                      dragActive
                        ? "border-primary bg-primary/5"
                        : "border-border hover:border-primary/50"
                    }`}
                    onDragEnter={handleDrag}
                    onDragLeave={handleDrag}
                    onDragOver={handleDrag}
                    onDrop={handleDrop}
                  >
                    <input
                      type="file"
                      id="file-upload"
                      className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                      onChange={handleFileChange}
                    />
                    <Upload className="h-8 w-8 mx-auto mb-3 text-muted-foreground" />
                    {file ? (
                      <p className="text-sm font-medium">{file.name}</p>
                    ) : (
                      <>
                        <p className="text-sm font-medium mb-1">
                          Drop your file here or click to browse
                        </p>
                        <p className="text-xs text-muted-foreground">
                          Max file size: 50MB
                        </p>
                      </>
                    )}
                  </div>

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

                  {mode === "encrypt" ? (
                    <div className="space-y-2">
                      <Label htmlFor="aad">Additional Authenticated Data (Optional)</Label>
                      <Input
                        id="aad"
                        type="text"
                        placeholder="Optional context data..."
                        className="glass"
                        value={formData.aad}
                        onChange={(e) =>
                          setFormData({ ...formData, aad: e.target.value })
                        }
                      />
                      <p className="text-xs text-muted-foreground">
                        AAD is authenticated but not encrypted
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <Label htmlFor="token">OOB Verification Token</Label>
                      <Input
                        id="token"
                        type="text"
                        placeholder="tok_..."
                        className="glass font-mono"
                        value={formData.token}
                        onChange={(e) =>
                          setFormData({ ...formData, token: e.target.value })
                        }
                        required
                      />
                    </div>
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
                      ) : mode === "encrypt" ? (
                        "Encrypt"
                      ) : (
                        "Decrypt"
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
