import { motion } from "framer-motion";
import { Copy, CheckCircle2, Clock, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useState } from "react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

interface SessionCardProps {
  sessionId: string;
  recipient: string;
  status: "pending" | "active" | "expired";
  createdAt: string;
  expiresAt?: string;
}

export function SessionCard({
  sessionId,
  recipient,
  status,
  createdAt,
  expiresAt,
}: SessionCardProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(sessionId);
    setCopied(true);
    toast.success("Session ID copied to clipboard");
    setTimeout(() => setCopied(false), 2000);
  };

  const statusConfig = {
    pending: { 
      icon: Clock, 
      color: "text-yellow-500 bg-yellow-500/10",
      label: "Pending"
    },
    active: { 
      icon: CheckCircle2, 
      color: "text-green-500 bg-green-500/10",
      label: "Active"
    },
    expired: { 
      icon: AlertCircle, 
      color: "text-destructive bg-destructive/10",
      label: "Expired"
    },
  };

  const StatusIcon = statusConfig[status].icon;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass rounded-xl p-4 glass-hover"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-2">
            <span className={cn(
              "inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium",
              statusConfig[status].color
            )}>
              <StatusIcon className="h-3 w-3" />
              {statusConfig[status].label}
            </span>
          </div>
          <p className="text-sm text-muted-foreground mb-1">
            Recipient: <span className="text-foreground">{recipient}</span>
          </p>
          <div className="flex items-center gap-2">
            <code className="text-xs bg-muted/50 px-2 py-1 rounded font-mono truncate max-w-[200px]">
              {sessionId}
            </code>
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6 shrink-0"
              onClick={handleCopy}
            >
              {copied ? (
                <CheckCircle2 className="h-3 w-3 text-green-500" />
              ) : (
                <Copy className="h-3 w-3" />
              )}
            </Button>
          </div>
        </div>
        <div className="text-right text-xs text-muted-foreground shrink-0">
          <p>Created: {createdAt}</p>
          {expiresAt && <p>Expires: {expiresAt}</p>}
        </div>
      </div>
    </motion.div>
  );
}
