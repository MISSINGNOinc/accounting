import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useLayoutEffect,
  useRef,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { setAuthTokenGetter } from "../api/authHeader";
import { apiGet, apiPost } from "../api/client";

const TOKEN_KEY = "accounting_token";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: "member" | "administrator";
  active: boolean;
}

interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

interface AuthContextValue {
  token: string | null;
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setTokenState] = useState<string | null>(() =>
    typeof window === "undefined" ? null : localStorage.getItem(TOKEN_KEY)
  );
  const tokenRef = useRef<string | null>(token);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  // Keep ref in sync so the API client getter always sees the latest token
  // (useLayoutEffect runs before useEffects that may trigger API calls)
  useLayoutEffect(() => {
    tokenRef.current = token;
  }, [token]);

  // Set getter once to read from ref; then any API call sees current token
  useLayoutEffect(() => {
    setAuthTokenGetter(() => tokenRef.current);
  }, []);

  const refreshUser = useCallback(async () => {
    if (!token) {
      setUser(null);
      return;
    }
    try {
      const u = await apiGet<User>("/auth/me");
      setUser(u);
    } catch {
      setUser(null);
    }
  }, [token]);

  useEffect(() => {
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    refreshUser().finally(() => setLoading(false));
  }, [token, refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const data = await apiPost<LoginResponse>("/auth/login", { email, password });
    const t = data.access_token;
    tokenRef.current = t;
    setTokenState(t);
    if (typeof window !== "undefined") {
      localStorage.setItem(TOKEN_KEY, t);
    }
    setUser(data.user);
  }, []);

  const logout = useCallback(() => {
    tokenRef.current = null;
    setTokenState(null);
    setUser(null);
    if (typeof window !== "undefined") {
      localStorage.removeItem(TOKEN_KEY);
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ token, user, loading, login, logout, refreshUser }),
    [token, user, loading, login, logout, refreshUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}
