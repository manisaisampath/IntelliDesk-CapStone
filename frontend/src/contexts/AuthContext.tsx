import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { authApi, clearSessionTokens, getRefreshToken, setSessionTokens } from "../services/api";
import type { Tokens, User } from "../types/api";

interface AuthState {
  user: User | null;
  loading: boolean;
  login(email: string, password: string): Promise<void>;
  register(email: string, password: string, name: string): Promise<User>;
  logout(): Promise<void>;
}
const Context = createContext<AuthState | null>(null);
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const expired = () => setUser(null);
    window.addEventListener("intellidesk:session-expired", expired);
    setLoading(false);
    return () => window.removeEventListener("intellidesk:session-expired", expired);
  }, []);
  const value = useMemo<AuthState>(
    () => ({
      user,
      loading,
      async login(email, password) {
        const tokens: Tokens = await authApi.login(email, password);
        setSessionTokens(tokens);
        try {
          setUser(await authApi.me());
        } catch (error) {
          clearSessionTokens();
          throw error;
        }
      },
      async register(email, password, name) {
        return authApi.register(email, password, name);
      },
      async logout() {
        const token = getRefreshToken();
        try {
          await authApi.logout(token);
        } finally {
          clearSessionTokens();
          setUser(null);
        }
      },
    }),
    [user, loading],
  );
  return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function useAuth() {
  const context = useContext(Context);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
