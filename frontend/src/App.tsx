import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { ThemeProvider } from "@/hooks/use-theme";
import Index from "./pages/Index";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";
import About from "./pages/About";
import NotFound from "./pages/NotFound";
import InitiateSession from "./pages/InitiateSession";
import CompleteSession from "./pages/CompleteSession";
import OobVerify from "./pages/OobVerify";
import SessionDetail from "./pages/SessionDetail";
import SessionsNew from "./pages/SessionsNew";
import SessionConfirm from "./pages/SessionConfirm";
import EncryptedFiles from "./pages/EncryptedFiles";
import Settings from "./pages/Settings";
import ReceiveFile from "./pages/ReceiveFile";

const queryClient = new QueryClient();

const App = () => (
  <QueryClientProvider client={queryClient}>
    <ThemeProvider>
      <TooltipProvider>
        <Toaster />
        <Sonner />
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Index />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/about" element={<About />} />
            <Route path="/initiate" element={<InitiateSession />} />
            <Route path="/complete" element={<CompleteSession />} />
            <Route path="/verify" element={<OobVerify />} />
            <Route path="/sessions/new" element={<SessionsNew />} />
            <Route path="/sessions/:id" element={<SessionDetail />} />
            <Route path="/sessions/:id/confirm" element={<SessionConfirm />} />
            <Route path="/session/:sessionId" element={<SessionDetail />} />
            <Route path="/files" element={<EncryptedFiles />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="/receive" element={<ReceiveFile />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </BrowserRouter>
      </TooltipProvider>
    </ThemeProvider>
  </QueryClientProvider>
);

export default App;
