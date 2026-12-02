/**
 * Sessão do usuário: token JWT guardado no armazenamento seguro do aparelho.
 * Também acompanha a Política de Privacidade: se a versão mudar, o app pede novo aceite (LGPD).
 */
import * as SecureStore from 'expo-secure-store';
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

import { api, setAuthToken, setUnauthorizedHandler } from './api';
import type { PrivacyPolicy, User } from './types';

const TOKEN_KEY = 'parkfinder.token';

interface AuthState {
  user: User | null;
  loading: boolean;
  policy: PrivacyPolicy | null;
  /** O usuário ainda não aceitou a versão atual da política. */
  needsConsent: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (name: string, email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  acceptPolicy: () => Promise<void>;
  deleteAccount: (password: string) => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [policy, setPolicy] = useState<PrivacyPolicy | null>(null);
  const [loading, setLoading] = useState(true);

  const signOut = useCallback(async () => {
    setAuthToken(null);
    setUser(null);
    await SecureStore.deleteItemAsync(TOKEN_KEY);
  }, []);

  // Restaura a sessão salva ao abrir o app.
  useEffect(() => {
    setUnauthorizedHandler(() => void signOut());
    (async () => {
      try {
        const token = await SecureStore.getItemAsync(TOKEN_KEY);
        if (token) {
          setAuthToken(token);
          setUser(await api.me());
        }
      } catch {
        setAuthToken(null);
      } finally {
        setLoading(false);
      }
    })();
    api.privacyPolicy().then(setPolicy).catch(() => {});
    return () => setUnauthorizedHandler(null);
  }, [signOut]);

  const signIn = useCallback(async (email: string, password: string) => {
    const { access_token } = await api.login(email.trim(), password);
    setAuthToken(access_token);
    await SecureStore.setItemAsync(TOKEN_KEY, access_token);
    setUser(await api.me());
    api.privacyPolicy().then(setPolicy).catch(() => {});
  }, []);

  const signUp = useCallback(
    async (name: string, email: string, password: string) => {
      await api.register(name.trim(), email.trim(), password);
      await signIn(email, password);
    },
    [signIn],
  );

  const acceptPolicy = useCallback(async () => {
    const current = policy ?? (await api.privacyPolicy());
    setPolicy(current);
    setUser(await api.consent(current.version));
  }, [policy]);

  const deleteAccount = useCallback(
    async (password: string) => {
      await api.deleteAccount(password);
      await signOut();
    },
    [signOut],
  );

  const needsConsent = !!user && !!policy && user.privacy_policy_version !== policy.version;

  const value = useMemo(
    () => ({ user, loading, policy, needsConsent, signIn, signUp, signOut, acceptPolicy, deleteAccount }),
    [user, loading, policy, needsConsent, signIn, signUp, signOut, acceptPolicy, deleteAccount],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth precisa estar dentro de <AuthProvider>');
  return ctx;
}
