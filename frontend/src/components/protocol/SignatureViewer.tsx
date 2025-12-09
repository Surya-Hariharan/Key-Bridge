import { useState } from "react";
import { motion } from "framer-motion";
import { Shield, CheckCircle, XCircle, Loader2, Key, Clock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { formatTimestamp } from "@/lib/formatters";
import { toast } from "sonner";

interface SignatureData {
  token_id: string;
  signature_kid: string;
  signature_algo: string;
  issued_at: string;
  expiry_at?: string;
}

interface SignatureViewerProps {
  data: SignatureData;
  onVerify?: () => Promise<boolean>;
  className?: string;
}

export function SignatureViewer({ data, onVerify, className }: SignatureViewerProps) {
  const [verifying, setVerifying] = useState(false);
  const [verified, setVerified] = useState<boolean | null>(null);

  const handleVerify = async () => {
    if (!onVerify) {
      // Mock verification for demo
      setVerifying(true);
      await new Promise(resolve => setTimeout(resolve, 1500));
      setVerified(true);
      setVerifying(false);
      toast.success("Signature verified by server");
      return;
    }

    setVerifying(true);
    try {
      const result = await onVerify();
      setVerified(result);
      if (result) {
        toast.success("Signature verified by server");
      } else {
        toast.error("Signature verification failed");
      }
    } catch (error) {
      setVerified(false);
      toast.error("Verification error");
    } finally {
      setVerifying(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn("glass rounded-xl p-4", className)}
    >
      <div className="flex items-center gap-2 mb-4">
        <Shield className="h-5 w-5 text-primary" />
        <h3 className="font-medium">Token Signature</h3>
        {verified !== null && (
          <span className={cn(
            "ml-auto flex items-center gap-1 text-xs font-medium px-2 py-1 rounded-full",
            verified 
              ? "bg-green-500/10 text-green-600 dark:text-green-400" 
              : "bg-destructive/10 text-destructive"
          )}>
            {verified ? (
              <>
                <CheckCircle className="h-3 w-3" />
                Verified
              </>
            ) : (
              <>
                <XCircle className="h-3 w-3" />
                Failed
              </>
            )}
          </span>
        )}
      </div>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div className="space-y-1">
          <span className="text-xs text-muted-foreground flex items-center gap-1">
            <Key className="h-3 w-3" />
            Key ID
          </span>
          <code className="text-sm font-mono">{data.signature_kid}</code>
        </div>
        <div className="space-y-1">
          <span className="text-xs text-muted-foreground">Algorithm</span>
          <code className="text-sm font-mono">{data.signature_algo}</code>
        </div>
        <div className="space-y-1">
          <span className="text-xs text-muted-foreground flex items-center gap-1">
            <Clock className="h-3 w-3" />
            Issued At
          </span>
          <span className="text-sm">{formatTimestamp(data.issued_at, 'short')}</span>
        </div>
        {data.expiry_at && (
          <div className="space-y-1">
            <span className="text-xs text-muted-foreground">Expires At</span>
            <span className="text-sm">{formatTimestamp(data.expiry_at, 'short')}</span>
          </div>
        )}
      </div>

      <p className="text-xs text-muted-foreground mb-4">
        This token is signed by the server. Viewing proof shows verification status without exposing secrets.
      </p>

      <Button
        onClick={handleVerify}
        disabled={verifying}
        variant={verified ? "outline" : "default"}
        className="w-full"
      >
        {verifying ? (
          <>
            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            Verifying...
          </>
        ) : verified ? (
          <>
            <CheckCircle className="h-4 w-4 mr-2" />
            Verified with Server
          </>
        ) : (
          <>
            <Shield className="h-4 w-4 mr-2" />
            Verify Signature with Server
          </>
        )}
      </Button>
    </motion.div>
  );
}
