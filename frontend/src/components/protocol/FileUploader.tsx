import { useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Upload, File, X, CheckCircle, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { formatBytes } from "@/lib/formatters";
import { calculateFileHash } from "@/lib/crypto-helpers";
import { HashView } from "./HashView";
import { toast } from "sonner";

interface FileUploaderProps {
  onFileSelect: (file: File, checksum: string) => void;
  onClear?: () => void;
  maxSize?: number; // in bytes
  accept?: string;
  className?: string;
}

export function FileUploader({ 
  onFileSelect, 
  onClear,
  maxSize = 50 * 1024 * 1024, // 50MB default
  accept = "*",
  className 
}: FileUploaderProps) {
  const [file, setFile] = useState<File | null>(null);
  const [checksum, setChecksum] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isCalculating, setIsCalculating] = useState(false);

  const handleFile = useCallback(async (selectedFile: File) => {
    if (selectedFile.size > maxSize) {
      toast.error(`File too large. Maximum size is ${formatBytes(maxSize)}`);
      return;
    }

    setFile(selectedFile);
    setIsCalculating(true);
    
    try {
      const hash = await calculateFileHash(selectedFile);
      setChecksum(hash);
      onFileSelect(selectedFile, hash);
      toast.success("File checksum calculated");
    } catch (error) {
      toast.error("Failed to calculate file checksum");
      console.error(error);
    } finally {
      setIsCalculating(false);
    }
  }, [maxSize, onFileSelect]);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      handleFile(droppedFile);
    }
  }, [handleFile]);

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      handleFile(selectedFile);
    }
  };

  const clearFile = () => {
    setFile(null);
    setChecksum(null);
    onClear?.();
  };

  return (
    <div className={cn("w-full", className)}>
      <AnimatePresence mode="wait">
        {!file ? (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className={cn(
              "relative border-2 border-dashed rounded-xl p-8 text-center transition-all duration-200",
              isDragging 
                ? "border-primary bg-primary/5" 
                : "border-border hover:border-primary/50 hover:bg-muted/30"
            )}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
          >
            <input
              type="file"
              accept={accept}
              onChange={handleInputChange}
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            />
            <Upload className={cn(
              "h-10 w-10 mx-auto mb-4 transition-colors",
              isDragging ? "text-primary" : "text-muted-foreground"
            )} />
            <p className="text-sm font-medium mb-1">
              Drop your file here or click to browse
            </p>
            <p className="text-xs text-muted-foreground">
              Maximum file size: {formatBytes(maxSize)}
            </p>
          </motion.div>
        ) : (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="glass rounded-xl p-4"
          >
            <div className="flex items-start gap-4">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                <File className="h-6 w-6 text-primary" />
              </div>
              
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-medium text-sm truncate">{file.name}</span>
                  {isCalculating ? (
                    <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
                  ) : (
                    <CheckCircle className="h-4 w-4 text-green-500" />
                  )}
                </div>
                <p className="text-xs text-muted-foreground mb-3">
                  {formatBytes(file.size)}
                </p>
                
                {checksum && (
                  <HashView
                    hash={checksum}
                    label="SHA-256 Checksum"
                    tooltip="Client-side checksum of your file. Compare with the decrypted file checksum to verify integrity."
                    truncateLength={24}
                  />
                )}
              </div>
              
              <Button
                variant="ghost"
                size="icon"
                className="shrink-0"
                onClick={clearFile}
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
