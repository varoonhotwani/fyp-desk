import { createContext, type ReactNode, useContext, useEffect, useState } from "react";
import { api, refreshSession, setAccessToken, setSessionEndHandler } from "./api";
import type { Session, User } from "./types";

interface Auth {
  user: User | null;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  // undefined means that we do not know yet whether there is a session
  const [user, setUser] = useState<User | null | undefined>(undefined);

  useEffect(() => {
    setSessionEndHandler(() => setUser(null));
    refreshSession().then((session) => setUser(session?.user ?? null));
  }, []);

  async function signIn(email: string, password: string) {
    const session = await api.post<Session>("/auth/login", { email, password });
    setAccessToken(session.access_token);
    setUser(session.user);
  }

  async function signOut() {
    await api.post("/auth/logout").catch(() => {});
    setAccessToken(null);
    setUser(null);
  }

  if (user === undefined) return <p className="starting">Opening FYP Desk. The first visit can take a minute.</p>;
  return <AuthContext value={{ user, signIn, signOut }}>{children}</AuthContext>;
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("useAuth must be used inside AuthProvider");
  return auth;
}

/** The signed-in user. Only for pages behind the route guard. */
export function useUser(): User {
  const { user } = useAuth();
  if (!user) throw new Error("This page needs a signed-in user");
  return user;
}
