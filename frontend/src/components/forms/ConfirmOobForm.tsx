import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2, Eye, EyeOff, HelpCircle, Download, Check } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import { sessionsApi } from "@/api/sessions";
import { useToast } from "@/hooks/use-toast";

const confirmSchema = z.object({
  halfInband: z.string().length(8, "In-band key must be exactly 8 characters").toUpperCase(),
  halfOob: z.string().length(8, "OOB key must be exactly 8 characters").toUpperCase(),
});

type ConfirmFormData = z.infer<typeof confirmSchema>;

interface ConfirmOobFormProps {
  sessionId: string;
  onSuccess?: (decryptToken: string, downloadUrl?: string) => void;
}

export function ConfirmOobForm({ sessionId, onSuccess }: ConfirmOobFormProps) {
  const { toast } = useToast();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showKeys, setShowKeys] = useState(false);
  const [result, setResult] = useState<{ decrypt_token: string; download_url?: string } | null>(null);
  
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ConfirmFormData>({
    resolver: zodResolver(confirmSchema),
  });
  
  const onSubmit = async (data: ConfirmFormData) => {
    setIsSubmitting(true);
    
    try {
      const response = await sessionsApi.confirmOob(sessionId, {
        half_inband_user_input: data.halfInband.toUpperCase(),
        half_oob_user_input: data.halfOob.toUpperCase(),
      });
      
      setResult(response);
      
      toast({
        title: "Keys matched — your file is ready",
        description: "Download or view now.",
      });
      
      onSuccess?.(response.decrypt_token, response.download_url);
    } catch (error) {
      toast({
        title: "Verification failed",
        description: error instanceof Error ? error.message : "Invalid key halves. Please check your input.",
        variant: "destructive",
      });
    } finally {
      setIsSubmitting(false);
    }
  };
  
  if (result) {
    return (
      <div className="space-y-6">
        <div className="glass rounded-xl p-6 text-center border-l-4 border-green-500">
          <Check className="h-12 w-12 mx-auto mb-4 text-green-500" />
          <h3 className="text-xl font-semibold mb-2">Session Verified!</h3>
          <p className="text-muted-foreground">
            The key halves matched successfully. You can now decrypt and download the file.
          </p>
        </div>
        
        {result.download_url && (
          <Button className="w-full" asChild>
            <a href={result.download_url} download>
              <Download className="h-4 w-4 mr-2" />
              Download Decrypted File
            </a>
          </Button>
        )}
        
        <div className="glass rounded-xl p-4">
          <p className="text-sm text-muted-foreground mb-2">Decrypt Token (for API use)</p>
          <code className="text-xs font-mono break-all bg-muted/50 p-2 rounded block">
            {result.decrypt_token.slice(0, 20)}...
          </code>
        </div>
      </div>
    );
  }
  
  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      <div className="glass rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold">Enter Key Halves</h3>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => setShowKeys(!showKeys)}
          >
            {showKeys ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            <span className="ml-2">{showKeys ? "Hide" : "Show"}</span>
          </Button>
        </div>
        
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <Label htmlFor="halfInband">In-band Key</Label>
              <Tooltip>
                <TooltipTrigger asChild>
                  <HelpCircle className="h-4 w-4 text-muted-foreground cursor-help" />
                </TooltipTrigger>
                <TooltipContent>
                  <p>The 8-character code shared by the sender</p>
                </TooltipContent>
              </Tooltip>
            </div>
            <Input
              id="halfInband"
              type={showKeys ? "text" : "password"}
              placeholder="XXXXXXXX"
              className="font-mono text-center text-lg tracking-wider uppercase"
              maxLength={8}
              {...register("halfInband")}
              aria-invalid={!!errors.halfInband}
            />
            {errors.halfInband && (
              <p className="text-sm text-destructive">{errors.halfInband.message}</p>
            )}
          </div>
          
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <Label htmlFor="halfOob">OOB Key (from email)</Label>
              <Tooltip>
                <TooltipTrigger asChild>
                  <HelpCircle className="h-4 w-4 text-muted-foreground cursor-help" />
                </TooltipTrigger>
                <TooltipContent>
                  <p>The 8-character code from the email you received</p>
                </TooltipContent>
              </Tooltip>
            </div>
            <Input
              id="halfOob"
              type={showKeys ? "text" : "password"}
              placeholder="XXXXXXXX"
              className="font-mono text-center text-lg tracking-wider uppercase"
              maxLength={8}
              {...register("halfOob")}
              aria-invalid={!!errors.halfOob}
            />
            {errors.halfOob && (
              <p className="text-sm text-destructive">{errors.halfOob.message}</p>
            )}
          </div>
        </div>
      </div>
      
      <div className="glass rounded-xl p-4 border-l-4 border-primary bg-primary/5">
        <p className="text-sm">
          <strong>Security Note:</strong> Both key halves must match exactly. 
          The server will verify the combined key against the session's VRH tag 
          to detect any tampering.
        </p>
      </div>
      
      <Button type="submit" className="w-full" disabled={isSubmitting}>
        {isSubmitting ? (
          <>
            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            Verifying...
          </>
        ) : (
          "Verify & Reconstruct"
        )}
      </Button>
    </form>
  );
}
