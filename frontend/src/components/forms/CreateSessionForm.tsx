import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { 
  Upload, 
  FileText, 
  Mail, 
  Clock, 
  ChevronRight, 
  ChevronLeft,
  Loader2,
  Check,
  X,
  Copy,
  ExternalLink
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";
import { sessionsApi } from "@/api/sessions";
import { useToast } from "@/hooks/use-toast";
import { useNavigate } from "react-router-dom";
import { formatBytes } from "@/lib/formatters";

const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB
const ALLOWED_TYPES = [
  'application/pdf',
  'application/msword',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'text/plain',
  'application/zip',
  'image/png',
  'image/jpeg',
];

const sessionSchema = z.object({
  documentName: z.string().optional(),
  file: z.any().optional(),
  recipientEmail: z.string().email("Please enter a valid email"),
  expiryMinutes: z.number().min(1).max(1440),
  oobPreference: z.enum(["email", "sms"]),
});

type SessionFormData = z.infer<typeof sessionSchema>;

interface CreateSessionResult {
  session_id: string;
  half_inband_hint: string;
  vrh_tag?: string;
  file_id?: string;
}

const steps = [
  { id: 1, title: "Document", icon: FileText },
  { id: 2, title: "Recipient", icon: Mail },
  { id: 3, title: "Review", icon: Check },
];

export function CreateSessionForm() {
  const { toast } = useToast();
  const navigate = useNavigate();
  const [currentStep, setCurrentStep] = useState(1);
  const [file, setFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [result, setResult] = useState<CreateSessionResult | null>(null);
  const [showSuccessModal, setShowSuccessModal] = useState(false);
  
  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<SessionFormData>({
    resolver: zodResolver(sessionSchema),
    defaultValues: {
      expiryMinutes: 10,
      oobPreference: "email",
    },
  });
  
  const formValues = watch();
  
  const handleFileSelect = (selectedFile: File) => {
    if (selectedFile.size > MAX_FILE_SIZE) {
      toast({
        title: "File too large",
        description: `Maximum file size is ${formatBytes(MAX_FILE_SIZE)}`,
        variant: "destructive",
      });
      return;
    }
    
    if (!ALLOWED_TYPES.includes(selectedFile.type)) {
      toast({
        title: "Invalid file type",
        description: "Please upload a PDF, Word document, text file, ZIP, or image",
        variant: "destructive",
      });
      return;
    }
    
    setFile(selectedFile);
    setValue("documentName", selectedFile.name);
  };
  
  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      handleFileSelect(droppedFile);
    }
  };
  
  const onSubmit = async (data: SessionFormData) => {
    setIsSubmitting(true);
    
    try {
      const response = await sessionsApi.create({
        recipient_email: data.recipientEmail,
        document_name: data.documentName,
        expiry_minutes: data.expiryMinutes,
        oob_preference: data.oobPreference,
        file: file || undefined,
      });
      
      setResult(response);
      setShowSuccessModal(true);
      
      toast({
        title: "Session created!",
        description: "Share the in-band key with the recipient.",
      });
    } catch (error) {
      toast({
        title: "Failed to create session",
        description: error instanceof Error ? error.message : "An error occurred",
        variant: "destructive",
      });
    } finally {
      setIsSubmitting(false);
    }
  };
  
  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    toast({
      title: "Copied!",
      description: "Code copied to clipboard",
    });
  };
  
  return (
    <>
      {/* Progress Steps */}
      <div className="flex items-center justify-between mb-8">
        {steps.map((step, index) => (
          <div key={step.id} className="flex items-center">
            <div
              className={cn(
                "flex items-center gap-2 px-4 py-2 rounded-full transition-all",
                currentStep === step.id
                  ? "bg-primary text-primary-foreground"
                  : currentStep > step.id
                  ? "bg-primary/20 text-primary"
                  : "bg-muted text-muted-foreground"
              )}
            >
              <step.icon className="h-4 w-4" />
              <span className="text-sm font-medium hidden sm:inline">{step.title}</span>
            </div>
            {index < steps.length - 1 && (
              <ChevronRight className="h-4 w-4 mx-2 text-muted-foreground" />
            )}
          </div>
        ))}
      </div>
      
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Step 1: Document */}
        {currentStep === 1 && (
          <div className="space-y-4">
            <div>
              <Label>Upload Document (optional)</Label>
              <p className="text-sm text-muted-foreground mb-4">
                Allowed: PDF, Word, TXT, ZIP, PNG, JPG. Max size: 50MB
              </p>
              
              <div
                className={cn(
                  "border-2 border-dashed rounded-xl p-8 text-center transition-all",
                  isDragging
                    ? "border-primary bg-primary/5"
                    : "border-muted-foreground/30 hover:border-primary/50",
                  file && "border-primary bg-primary/5"
                )}
                onDragOver={(e) => {
                  e.preventDefault();
                  setIsDragging(true);
                }}
                onDragLeave={() => setIsDragging(false)}
                onDrop={handleDrop}
              >
                {file ? (
                  <div className="flex items-center justify-center gap-4">
                    <FileText className="h-10 w-10 text-primary" />
                    <div className="text-left">
                      <p className="font-medium">{file.name}</p>
                      <p className="text-sm text-muted-foreground">
                        {formatBytes(file.size)}
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        setFile(null);
                        setValue("documentName", "");
                      }}
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                ) : (
                  <>
                    <Upload className="h-10 w-10 mx-auto mb-4 text-muted-foreground" />
                    <p className="text-muted-foreground mb-2">
                      Drag and drop a file here, or click to browse
                    </p>
                    <Input
                      type="file"
                      className="hidden"
                      id="file-upload"
                      accept={ALLOWED_TYPES.join(",")}
                      onChange={(e) => {
                        const selectedFile = e.target.files?.[0];
                        if (selectedFile) handleFileSelect(selectedFile);
                      }}
                    />
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => document.getElementById("file-upload")?.click()}
                    >
                      Browse Files
                    </Button>
                  </>
                )}
              </div>
            </div>
            
            {!file && (
              <div className="space-y-2">
                <Label htmlFor="documentName">Or enter document name</Label>
                <Input
                  id="documentName"
                  placeholder="Contract Agreement v2"
                  {...register("documentName")}
                />
              </div>
            )}
          </div>
        )}
        
        {/* Step 2: Recipient */}
        {currentStep === 2 && (
          <div className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="recipientEmail">Recipient Email</Label>
              <Input
                id="recipientEmail"
                type="email"
                placeholder="recipient@example.com"
                {...register("recipientEmail")}
                aria-invalid={!!errors.recipientEmail}
              />
              {errors.recipientEmail && (
                <p className="text-sm text-destructive">
                  {errors.recipientEmail.message}
                </p>
              )}
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="expiryMinutes">Expiry Time</Label>
              <Select
                value={String(formValues.expiryMinutes)}
                onValueChange={(value) => setValue("expiryMinutes", Number(value))}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="5">5 minutes</SelectItem>
                  <SelectItem value="10">10 minutes</SelectItem>
                  <SelectItem value="30">30 minutes</SelectItem>
                  <SelectItem value="60">1 hour</SelectItem>
                  <SelectItem value="1440">24 hours</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label htmlFor="oobPreference">OOB Delivery Method</Label>
              <Select
                value={formValues.oobPreference}
                onValueChange={(value: "email" | "sms") => setValue("oobPreference", value)}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="email">Email</SelectItem>
                  <SelectItem value="sms" disabled>SMS (coming soon)</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        )}
        
        {/* Step 3: Review */}
        {currentStep === 3 && (
          <div className="space-y-4">
            <div className="glass rounded-xl p-6 space-y-4">
              <h3 className="font-semibold">Session Summary</h3>
              
              <div className="grid gap-3">
                {(formValues.documentName || file) && (
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Document</span>
                    <span className="font-medium">
                      {file?.name || formValues.documentName}
                    </span>
                  </div>
                )}
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Recipient</span>
                  <span className="font-medium">{formValues.recipientEmail}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Expires</span>
                  <span className="font-medium">
                    {formValues.expiryMinutes < 60
                      ? `${formValues.expiryMinutes} minutes`
                      : `${formValues.expiryMinutes / 60} hour(s)`}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">OOB Method</span>
                  <span className="font-medium capitalize">{formValues.oobPreference}</span>
                </div>
              </div>
            </div>
            
            <div className="glass rounded-xl p-4 border-l-4 border-yellow-500 bg-yellow-500/5">
              <p className="text-sm">
                <strong>Privacy Notice:</strong> The document will be encrypted using 
                split-key cryptography. Only the recipient with both key halves can 
                decrypt the content.
              </p>
            </div>
          </div>
        )}
        
        {/* Navigation */}
        <div className="flex justify-between pt-4">
          <Button
            type="button"
            variant="outline"
            onClick={() => setCurrentStep((prev) => Math.max(1, prev - 1))}
            disabled={currentStep === 1}
          >
            <ChevronLeft className="h-4 w-4 mr-2" />
            Back
          </Button>
          
          {currentStep < 3 ? (
            <Button
              type="button"
              onClick={() => setCurrentStep((prev) => Math.min(3, prev + 1))}
              disabled={currentStep === 2 && !formValues.recipientEmail}
            >
              Next
              <ChevronRight className="h-4 w-4 ml-2" />
            </Button>
          ) : (
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Creating...
                </>
              ) : (
                "Create Session"
              )}
            </Button>
          )}
        </div>
      </form>
      
      {/* Success Modal */}
      <Dialog open={showSuccessModal} onOpenChange={setShowSuccessModal}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Check className="h-5 w-5 text-green-500" />
              Session created — share this in-band key
            </DialogTitle>
            <DialogDescription>
              Give this 8-character code to the recipient on their device. 
              The second half was sent via email to {formValues.recipientEmail}.
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4">
            <div className="glass rounded-xl p-6 text-center">
              <p className="text-sm text-muted-foreground mb-2">In-band Key (share verbally or securely)</p>
              <p className="text-4xl font-mono font-bold tracking-wider text-primary">
                {result?.half_inband_hint}
              </p>
            </div>
            
            <div className="flex gap-2">
              <Button
                variant="outline"
                className="flex-1"
                onClick={() => copyToClipboard(result?.half_inband_hint || "")}
              >
                <Copy className="h-4 w-4 mr-2" />
                Copy code
              </Button>
              <Button variant="outline" className="flex-1">
                <ExternalLink className="h-4 w-4 mr-2" />
                Open Mail (dev)
              </Button>
            </div>
            
            <Button
              className="w-full"
              onClick={() => {
                setShowSuccessModal(false);
                navigate(`/sessions/${result?.session_id}`);
              }}
            >
              Go to Session
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
}
