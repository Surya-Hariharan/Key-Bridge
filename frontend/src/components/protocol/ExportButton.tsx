import { useState } from "react";
import { Download, FileJson, FileSpreadsheet, FileText, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { toast } from "sonner";
import { AuditEvent } from "@/lib/api";

interface ExportButtonProps {
  sessionId: string;
  events?: AuditEvent[];
  className?: string;
}

export function ExportButton({ sessionId, events = [], className }: ExportButtonProps) {
  const [exporting, setExporting] = useState(false);

  const exportJSON = () => {
    const data = {
      session_id: sessionId,
      exported_at: new Date().toISOString(),
      events: events.map(e => ({
        ...e,
        // Redact any sensitive fields
        metadata: Object.fromEntries(
          Object.entries(e.metadata).filter(([key]) => 
            !key.includes('secret') && !key.includes('key') && !key.includes('ciphertext')
          )
        ),
      })),
    };
    
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    downloadBlob(blob, `session-${sessionId.slice(0, 8)}-audit.json`);
    toast.success("Audit log exported as JSON");
  };

  const exportCSV = () => {
    const headers = ['event_type', 'actor', 'time', 'metadata'];
    const rows = events.map(e => [
      e.event_type,
      e.actor,
      e.time,
      JSON.stringify(e.metadata),
    ]);
    
    const csv = [
      headers.join(','),
      ...rows.map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(',')),
    ].join('\n');
    
    const blob = new Blob([csv], { type: 'text/csv' });
    downloadBlob(blob, `session-${sessionId.slice(0, 8)}-audit.csv`);
    toast.success("Audit log exported as CSV");
  };

  const requestServerExport = async () => {
    setExporting(true);
    try {
      // Simulate server request for signed ZIP
      await new Promise(resolve => setTimeout(resolve, 2000));
      
      // In real implementation, this would call:
      // const response = await api.exportSession(sessionId);
      // and download the returned file
      
      toast.success("Server-signed export ready for download");
    } catch (error) {
      toast.error("Failed to generate export");
    } finally {
      setExporting(false);
    }
  };

  const downloadBlob = (blob: Blob, filename: string) => {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="outline" className={className} disabled={exporting}>
          {exporting ? (
            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
          ) : (
            <Download className="h-4 w-4 mr-2" />
          )}
          Export Session Report
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuItem onClick={exportJSON}>
          <FileJson className="h-4 w-4 mr-2" />
          Export as JSON
        </DropdownMenuItem>
        <DropdownMenuItem onClick={exportCSV}>
          <FileSpreadsheet className="h-4 w-4 mr-2" />
          Export as CSV
        </DropdownMenuItem>
        <DropdownMenuItem onClick={requestServerExport}>
          <FileText className="h-4 w-4 mr-2" />
          Request Signed PDF/ZIP
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
