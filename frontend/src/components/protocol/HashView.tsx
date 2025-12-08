import { useState } from "react";
import { Copy, Check, Info } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

interface HashViewProps {
  hash: string;
  label?: string;
  tooltip?: string;
  truncateLength?: number;
  className?: string;
  showCopy?: boolean;
}

export function HashView({ 
  hash, 
  label, 
  tooltip,
  truncateLength = 16, 
  className,
  showCopy = true 
}: HashViewProps) {
  const [copied, setCopied] = useState(false);
  
  const shortHash = hash.length > truncateLength 
    ? `${hash.slice(0, truncateLength)}...` 
    : hash;

  const handleCopy = async () => {
    await navigator.clipboard.writeText(hash);
    setCopied(true);
    toast.success("Hash copied to clipboard");
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className={cn("flex flex-col gap-1", className)}>
      {label && (
        <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <span>{label}</span>
          {tooltip && (
            <Tooltip>
              <TooltipTrigger asChild>
                <Info className="h-3 w-3 cursor-help" />
              </TooltipTrigger>
              <TooltipContent className="max-w-xs">
                <p className="text-xs">{tooltip}</p>
              </TooltipContent>
            </Tooltip>
          )}
        </div>
      )}
      <div className="flex items-center gap-2">
        <Tooltip>
          <TooltipTrigger asChild>
            <code className="text-xs bg-muted/50 px-2 py-1 rounded font-mono cursor-default">
              {shortHash}
            </code>
          </TooltipTrigger>
          <TooltipContent className="max-w-md">
            <code className="text-xs font-mono break-all">{hash}</code>
          </TooltipContent>
        </Tooltip>
        {showCopy && (
          <Button
            variant="ghost"
            size="icon"
            className="h-6 w-6 shrink-0"
            onClick={handleCopy}
          >
            {copied ? (
              <Check className="h-3 w-3 text-green-500" />
            ) : (
              <Copy className="h-3 w-3" />
            )}
          </Button>
        )}
      </div>
    </div>
  );
}
