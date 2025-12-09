import { motion } from "framer-motion";
import { Copy, Check, User, Mail, Clock, Shield } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import { formatTimestamp, maskEmail } from "@/lib/formatters";
import { StatusBadge } from "./StatusBadge";
import { HashView } from "./HashView";
import { toast } from "sonner";

interface SessionHeaderProps {
  sessionId: string;
  initiatorEmail: string;
  recipientEmail: string;
  status: string;
  createdAt: string;
  expiresAt: string;
  vrhTag: string;
  params?: { p_bits?: number; curve?: string };
  className?: string;
}

export function SessionHeader({
  sessionId,
  initiatorEmail,
  recipientEmail,
  status,
  createdAt,
  expiresAt,
  vrhTag,
  params,
  className,
}: SessionHeaderProps) {
  const [copiedId, setCopiedId] = useState(false);

  const handleCopyId = async () => {
    await navigator.clipboard.writeText(sessionId);
    setCopiedId(true);
    toast.success("Session ID copied");
    setTimeout(() => setCopiedId(false), 2000);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn("glass rounded-xl p-6", className)}
    >
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-6">
        {/* Left: Session info */}
        <div className="space-y-4">
          <div className="flex items-center gap-3 flex-wrap">
            <StatusBadge status={status} size="lg" />
            <div className="flex items-center gap-2">
              <Tooltip>
                <TooltipTrigger asChild>
                  <code className="text-sm font-mono bg-muted/50 px-2 py-1 rounded cursor-default">
                    {sessionId.slice(0, 8)}...
                  </code>
                </TooltipTrigger>
                <TooltipContent>
                  <code className="text-xs">{sessionId}</code>
                </TooltipContent>
              </Tooltip>
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7"
                onClick={handleCopyId}
              >
                {copiedId ? (
                  <Check className="h-3.5 w-3.5 text-green-500" />
                ) : (
                  <Copy className="h-3.5 w-3.5" />
                )}
              </Button>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="flex items-center gap-2 text-sm">
              <User className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Initiator:</span>
              <span className="font-medium">{maskEmail(initiatorEmail)}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Mail className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Recipient:</span>
              <span className="font-medium">{maskEmail(recipientEmail)}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Clock className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Created:</span>
              <span>{formatTimestamp(createdAt, 'short')}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Clock className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">Expires:</span>
              <span>{formatTimestamp(expiresAt, 'short')}</span>
            </div>
          </div>
        </div>

        {/* Right: Crypto params & VRH */}
        <div className="lg:text-right space-y-4">
          {params && (
            <div className="flex items-center gap-2 text-sm lg:justify-end">
              <Shield className="h-4 w-4 text-primary" />
              <span className="text-muted-foreground">Parameters:</span>
              <code className="font-mono bg-muted/50 px-2 py-0.5 rounded text-xs">
                {params.curve || `FFDHE-${params.p_bits}`}
              </code>
            </div>
          )}
          
          <HashView
            hash={vrhTag}
            label="VRH Integrity Tag"
            tooltip="Variable-Round-Hash tag — integrity proof for public key exchange. Use this to detect tampering."
            truncateLength={20}
            className="lg:items-end"
          />
        </div>
      </div>
    </motion.div>
  );
}
