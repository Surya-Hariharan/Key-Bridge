import { useState } from "react";
import { Link } from "react-router-dom";
import { formatDistanceToNow } from "date-fns";
import { 
  ChevronDown, 
  ChevronUp, 
  Search, 
  Filter, 
  ExternalLink,
  MoreHorizontal,
  RefreshCw,
  Ban,
  Eye
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Badge } from "@/components/ui/badge";
import { RiskBadge } from "@/components/common/RiskBadge";
import { cn } from "@/lib/utils";
import type { Session, SessionStatus } from "@/api/sessions";

interface SessionTableProps {
  sessions: Session[];
  onRekey?: (sessionId: string) => void;
  onRevoke?: (sessionId: string) => void;
  isLoading?: boolean;
}

const statusConfig: Record<SessionStatus, { label: string; variant: "default" | "secondary" | "destructive" | "outline" }> = {
  pending: { label: "Pending", variant: "secondary" },
  token_created: { label: "Token Created", variant: "secondary" },
  delivered: { label: "Delivered", variant: "default" },
  verified: { label: "Verified", variant: "default" },
  used: { label: "Used", variant: "outline" },
  expired: { label: "Expired", variant: "destructive" },
  revoked: { label: "Revoked", variant: "destructive" },
  suspended: { label: "Suspended", variant: "destructive" },
};

type SortField = "created_at" | "expires_at" | "status" | "recipient_email";
type SortDirection = "asc" | "desc";

export function SessionTable({ 
  sessions, 
  onRekey, 
  onRevoke, 
  isLoading 
}: SessionTableProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [sortField, setSortField] = useState<SortField>("created_at");
  const [sortDirection, setSortDirection] = useState<SortDirection>("desc");
  
  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDirection(sortDirection === "asc" ? "desc" : "asc");
    } else {
      setSortField(field);
      setSortDirection("desc");
    }
  };
  
  const SortIcon = ({ field }: { field: SortField }) => {
    if (sortField !== field) return null;
    return sortDirection === "asc" ? (
      <ChevronUp className="h-4 w-4" />
    ) : (
      <ChevronDown className="h-4 w-4" />
    );
  };
  
  const filteredSessions = sessions
    .filter((session) => {
      const matchesSearch = 
        session.session_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
        session.recipient_email.toLowerCase().includes(searchQuery.toLowerCase()) ||
        session.document_name?.toLowerCase().includes(searchQuery.toLowerCase());
      
      const matchesStatus = statusFilter === "all" || session.status === statusFilter;
      
      return matchesSearch && matchesStatus;
    })
    .sort((a, b) => {
      let comparison = 0;
      
      switch (sortField) {
        case "created_at":
        case "expires_at":
          comparison = new Date(a[sortField]).getTime() - new Date(b[sortField]).getTime();
          break;
        case "status":
          comparison = a.status.localeCompare(b.status);
          break;
        case "recipient_email":
          comparison = a.recipient_email.localeCompare(b.recipient_email);
          break;
      }
      
      return sortDirection === "asc" ? comparison : -comparison;
    });
  
  return (
    <div className="space-y-4">
      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search sessions..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-9"
          />
        </div>
        
        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger className="w-full sm:w-[180px]">
            <Filter className="h-4 w-4 mr-2" />
            <SelectValue placeholder="Filter by status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            <SelectItem value="pending">Pending</SelectItem>
            <SelectItem value="token_created">Token Created</SelectItem>
            <SelectItem value="delivered">Delivered</SelectItem>
            <SelectItem value="verified">Verified</SelectItem>
            <SelectItem value="used">Used</SelectItem>
            <SelectItem value="expired">Expired</SelectItem>
            <SelectItem value="revoked">Revoked</SelectItem>
          </SelectContent>
        </Select>
      </div>
      
      {/* Table */}
      <div className="glass rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-muted/30">
              <tr>
                <th className="text-left p-4 font-medium">
                  <button
                    className="flex items-center gap-1 hover:text-primary transition-colors"
                    onClick={() => handleSort("created_at")}
                  >
                    Session
                    <SortIcon field="created_at" />
                  </button>
                </th>
                <th className="text-left p-4 font-medium hidden md:table-cell">
                  <button
                    className="flex items-center gap-1 hover:text-primary transition-colors"
                    onClick={() => handleSort("recipient_email")}
                  >
                    Recipient
                    <SortIcon field="recipient_email" />
                  </button>
                </th>
                <th className="text-left p-4 font-medium">
                  <button
                    className="flex items-center gap-1 hover:text-primary transition-colors"
                    onClick={() => handleSort("status")}
                  >
                    Status
                    <SortIcon field="status" />
                  </button>
                </th>
                <th className="text-left p-4 font-medium hidden lg:table-cell">Risk</th>
                <th className="text-left p-4 font-medium hidden sm:table-cell">
                  <button
                    className="flex items-center gap-1 hover:text-primary transition-colors"
                    onClick={() => handleSort("expires_at")}
                  >
                    Expires
                    <SortIcon field="expires_at" />
                  </button>
                </th>
                <th className="text-right p-4 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-muted-foreground">
                    Loading sessions...
                  </td>
                </tr>
              ) : filteredSessions.length === 0 ? (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-muted-foreground">
                    No sessions found
                  </td>
                </tr>
              ) : (
                filteredSessions.map((session) => {
                  const status = statusConfig[session.status];
                  const isExpired = new Date(session.expires_at) < new Date();
                  
                  return (
                    <tr
                      key={session.session_id}
                      className="border-t border-border/50 hover:bg-muted/20 transition-colors"
                    >
                      <td className="p-4">
                        <div>
                          <p className="font-mono text-sm">
                            {session.session_id.slice(0, 12)}...
                          </p>
                          {session.document_name && (
                            <p className="text-sm text-muted-foreground truncate max-w-[200px]">
                              {session.document_name}
                            </p>
                          )}
                          <p className="text-xs text-muted-foreground md:hidden">
                            {session.recipient_email}
                          </p>
                        </div>
                      </td>
                      <td className="p-4 hidden md:table-cell">
                        <span className="text-sm">{session.recipient_email}</span>
                      </td>
                      <td className="p-4">
                        <Badge variant={status.variant}>{status.label}</Badge>
                      </td>
                      <td className="p-4 hidden lg:table-cell">
                        {session.risk_score !== undefined && (
                          <RiskBadge score={session.risk_score} size="sm" showLabel={false} />
                        )}
                      </td>
                      <td className="p-4 hidden sm:table-cell">
                        <span className={cn("text-sm", isExpired && "text-destructive")}>
                          {isExpired
                            ? "Expired"
                            : formatDistanceToNow(new Date(session.expires_at), { addSuffix: true })}
                        </span>
                      </td>
                      <td className="p-4 text-right">
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="sm">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem asChild>
                              <Link to={`/sessions/${session.session_id}`}>
                                <Eye className="h-4 w-4 mr-2" />
                                View Details
                              </Link>
                            </DropdownMenuItem>
                            {onRekey && !isExpired && session.status !== "revoked" && (
                              <DropdownMenuItem onClick={() => onRekey(session.session_id)}>
                                <RefreshCw className="h-4 w-4 mr-2" />
                                Rekey
                              </DropdownMenuItem>
                            )}
                            {onRevoke && !isExpired && session.status !== "revoked" && (
                              <DropdownMenuItem 
                                onClick={() => onRevoke(session.session_id)}
                                className="text-destructive"
                              >
                                <Ban className="h-4 w-4 mr-2" />
                                Revoke
                              </DropdownMenuItem>
                            )}
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
      
      {/* Pagination placeholder */}
      {filteredSessions.length > 0 && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>Showing {filteredSessions.length} of {sessions.length} sessions</span>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" disabled>Previous</Button>
            <Button variant="outline" size="sm" disabled>Next</Button>
          </div>
        </div>
      )}
    </div>
  );
}
