// Auth hook with API integration
import { useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '@/state/authStore';
import { setAuthToken } from '@/lib/api';
import { authApi } from '@/api/auth';
import { useToast } from '@/hooks/use-toast';

export function useAuth() {
  const navigate = useNavigate();
  const { toast } = useToast();
  const { user, isAuthenticated, isAdmin, setAuth, clearAuth, updateUser } = useAuthStore();

  const login = useCallback(async (email: string, password: string) => {
    try {
      const response = await authApi.login({ email, password });
      
      setAuthToken(response.access_token);
      setAuth(
        { 
          id: response.user?.id || '1', 
          name: response.user?.name || email.split('@')[0], 
          email,
          role: response.user?.role || 'user'
        },
        response.access_token,
        response.refresh_token
      );
      
      toast({
        title: "Login successful",
        description: "Welcome back!",
      });
      
      navigate('/dashboard');
      return { success: true };
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Login failed';
      toast({
        title: "Login failed",
        description: message,
        variant: "destructive",
      });
      return { success: false, error: message };
    }
  }, [navigate, setAuth, toast]);

  const register = useCallback(async (data: { name: string; email: string; password: string; phone?: string }) => {
    try {
      await authApi.register(data);
      
      toast({
        title: "Account created!",
        description: "Check your email to verify (dev uses MailHog).",
      });
      
      navigate('/login');
      return { success: true };
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Registration failed';
      toast({
        title: "Registration failed",
        description: message,
        variant: "destructive",
      });
      return { success: false, error: message };
    }
  }, [navigate, toast]);

  const logout = useCallback(() => {
    setAuthToken(null);
    clearAuth();
    toast({
      title: "Logged out",
      description: "See you next time!",
    });
    navigate('/');
  }, [clearAuth, navigate, toast]);

  return {
    user,
    isAuthenticated,
    isAdmin,
    login,
    register,
    logout,
    updateUser,
  };
}
