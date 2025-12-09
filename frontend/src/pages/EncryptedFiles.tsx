import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { File, Download, CheckCircle, Clock, Lock, Unlock, Eye } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Navbar } from "@/components/layout/Navbar";
import { StatusBadge } from "@/components/protocol/StatusBadge";
import { HashView } from "@/components/protocol/HashView";
import { formatBytes, formatTimestamp } from "@/lib/formatters";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { Link } from "react-router-dom";

interface EncryptedFile {
  id: string;
  name: string;
  size: number;
  session_id: string;
  status: "encrypted" | "pending_decrypt" | "decrypted" | "expired";
  encrypted_at: string;
  decrypted_at?: string;
  original_checksum?: string;
  decrypted_checksum?: string;
}

// Mock data
const mockFiles: EncryptedFile[] = [
  {
    id: "file_001",
    name: "confidential-report-q4.pdf",
    size: 2457600,
    session_id: "sess_abc123",
    status: "decrypted",
    encrypted_at: new Date(Date.now() - 7200000).toISOString(),
    decrypted_at: new Date(Date.now() - 3600000).toISOString(),
    original_checksum: "a1b2c3d4e5f6789012345678901234567890abcdef1234567890abcdef123456",
    decrypted_checksum: "a1b2c3d4e5f6789012345678901234567890abcdef1234567890abcdef123456",
  },
  {
    id: "file_002",
    name: "financial-data-2024.xlsx",
    size: 5242880,
    session_id: "sess_def456",
    status: "pending_decrypt",
    encrypted_at: new Date(Date.now() - 1800000).toISOString(),
    original_checksum: "b2c3d4e5f67890123456789012345678901abcdef01234567890abcdef012345",
  },
  {
    id: "file_003",
    name: "secret-keys.zip",
    size: 1048576,
    session_id: "sess_ghi789",
    status: "encrypted",
    encrypted_at: new Date(Date.now() - 86400000).toISOString(),
    original_checksum: "c3d4e5f678901234567890123456789012abcdef012345678901abcdef0123456",
  },
  {
    id: "file_004",
    name: "expired-document.docx",
    size: 524288,
    session_id: "sess_jkl012",
    status: "expired",
    encrypted_at: new Date(Date.now() - 604800000).toISOString(),
  },
];

const statusConfig = {
  encrypted: { icon: Lock, color: "text-primary" },
  pending_decrypt: { icon: Clock, color: "text-yellow-500" },
  decrypted: { icon: Unlock, color: "text-green-500" },
  expired: { icon: Clock, color: "text-destructive" },
};

export default function EncryptedFiles() {
  const [files, setFiles] = useState<EncryptedFile[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Simulate API call
    setTimeout(() => {
      setFiles(mockFiles);
      setLoading(false);
    }, 500);
  }, []);

  const handleDownload = async (file: EncryptedFile) => {
    if (file.status === "expired") {
      toast.error("This file has expired and cannot be downloaded");
      return;
    }
    if (file.status === "encrypted") {
      toast.error("Complete token verification to decrypt this file");
      return;
    }
    toast.success(`Downloading ${file.name}...`);
  };

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="container mx-auto px-4 pt-24 pb-12">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-4xl mx-auto"
        >
          <div className="mb-8">
            <h1 className="text-3xl font-bold mb-2">Encrypted Files</h1>
            <p className="text-muted-foreground">
              Manage your encrypted files and download decrypted versions
            </p>
          </div>

          {loading ? (
            <div className="glass rounded-xl p-8 text-center">
              <div className="animate-pulse space-y-4">
                {[1, 2, 3].map(i => (
                  <div key={i} className="h-24 bg-muted/50 rounded-lg" />
                ))}
              </div>
            </div>
          ) : files.length === 0 ? (
            <div className="glass rounded-xl p-8 text-center">
              <File className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
              <h2 className="font-semibold mb-2">No Files Yet</h2>
              <p className="text-muted-foreground mb-4">
                Start a secure transfer to encrypt your first file
              </p>
              <Button asChild>
                <Link to="/initiate">Start Secure Transfer</Link>
              </Button>
            </div>
          ) : (
            <div className="space-y-4">
              {files.map((file, index) => {
                const StatusIcon = statusConfig[file.status].icon;
                const checksumMatch = file.decrypted_checksum && file.original_checksum 
                  && file.decrypted_checksum === file.original_checksum;

                return (
                  <motion.div
                    key={file.id}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className="glass rounded-xl p-5 glass-hover"
                  >
                    <div className="flex items-start gap-4">
                      <div className={cn(
                        "flex h-12 w-12 shrink-0 items-center justify-center rounded-lg",
                        file.status === "decrypted" ? "bg-green-500/10" : "bg-primary/10"
                      )}>
                        <StatusIcon className={cn("h-6 w-6", statusConfig[file.status].color)} />
                      </div>

                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap mb-2">
                          <span className="font-medium truncate">{file.name}</span>
                          <StatusBadge 
                            status={file.status === "pending_decrypt" ? "pending" : file.status}
                            size="sm"
                          />
                          {checksumMatch && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-green-500/10 text-green-600 dark:text-green-400 rounded-full text-xs">
                              <CheckCircle className="h-3 w-3" />
                              Verified
                            </span>
                          )}
                        </div>

                        <div className="flex items-center gap-4 text-xs text-muted-foreground mb-3">
                          <span>{formatBytes(file.size)}</span>
                          <span>Encrypted: {formatTimestamp(file.encrypted_at, "short")}</span>
                          {file.decrypted_at && (
                            <span>Decrypted: {formatTimestamp(file.decrypted_at, "short")}</span>
                          )}
                        </div>

                        {file.original_checksum && (
                          <HashView
                            hash={file.original_checksum}
                            label="Original Checksum"
                            truncateLength={16}
                          />
                        )}
                      </div>

                      <div className="flex items-center gap-2 shrink-0">
                        <Button
                          variant="ghost"
                          size="icon"
                          asChild
                        >
                          <Link to={`/session/${file.session_id}`}>
                            <Eye className="h-4 w-4" />
                          </Link>
                        </Button>
                        <Button
                          variant={file.status === "decrypted" ? "default" : "outline"}
                          size="sm"
                          onClick={() => handleDownload(file)}
                          disabled={file.status === "expired" || file.status === "encrypted"}
                        >
                          <Download className="h-4 w-4 mr-2" />
                          {file.status === "decrypted" ? "Download" : "Pending"}
                        </Button>
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          )}
        </motion.div>
      </main>
    </div>
  );
}
