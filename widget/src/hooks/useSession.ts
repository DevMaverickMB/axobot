/**
 * Session Management Hook
 */

import { useCallback, useEffect } from 'react';
import { useStore } from './useStore';
import type { SessionData, WidgetConfig } from '@/types';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const SESSION_STORAGE_KEY = 'axobot_session';

export function useSession() {
  const { config, session, setSession, setError } = useStore();

  // Generate fingerprint (simple version)
  const getFingerprint = useCallback((): string => {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    if (ctx) {
      ctx.textBaseline = 'top';
      ctx.font = '14px Arial';
      ctx.fillText('AxoBot', 0, 0);
    }
    const data = [
      navigator.userAgent,
      navigator.language,
      screen.width,
      screen.height,
      new Date().getTimezoneOffset(),
      canvas.toDataURL(),
    ].join('|');

    // Simple hash
    let hash = 0;
    for (let i = 0; i < data.length; i++) {
      const char = data.charCodeAt(i);
      hash = (hash << 5) - hash + char;
      hash = hash & hash;
    }
    return `fp_${Math.abs(hash).toString(16)}`;
  }, []);

  // Load session from storage
  const loadStoredSession = useCallback((): SessionData | null => {
    try {
      const stored = localStorage.getItem(SESSION_STORAGE_KEY);
      if (stored) {
        const session = JSON.parse(stored) as SessionData;
        // Check if expired
        if (new Date(session.expiresAt) > new Date()) {
          return session;
        }
        localStorage.removeItem(SESSION_STORAGE_KEY);
      }
    } catch (e) {
      console.error('[AxoBot] Failed to load session:', e);
    }
    return null;
  }, []);

  // Save session to storage
  const saveSession = useCallback((session: SessionData) => {
    try {
      localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(session));
    } catch (e) {
      console.error('[AxoBot] Failed to save session:', e);
    }
  }, []);

  // Create new session
  const createSession = useCallback(async (tenantId: string): Promise<SessionData | null> => {
    try {
      const response = await fetch(`${API_URL}/v1/auth/session`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          tenant_id: tenantId,
          fingerprint: getFingerprint(),
          page_url: window.location.href,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      const session: SessionData = {
        sessionId: data.session_id,
        token: data.token,
        expiresAt: new Date(data.expires_at),
      };

      saveSession(session);
      return session;
    } catch (error) {
      console.error('[AxoBot] Failed to create session:', error);
      setError('Failed to initialize. Please refresh and try again.');
      return null;
    }
  }, [getFingerprint, saveSession, setError]);

  // Initialize session
  const initSession = useCallback(async () => {
    if (!config?.tenantId) {
      return;
    }

    // Try to load existing session
    let sessionData = loadStoredSession();

    // Create new session if needed
    if (!sessionData) {
      sessionData = await createSession(config.tenantId);
    }

    if (sessionData) {
      setSession(sessionData);
    }
  }, [config?.tenantId, loadStoredSession, createSession, setSession]);

  // Identify user (upgrade anonymous session)
  const identifyUser = useCallback(
    async (userHash: string, userId: string, email?: string, name?: string) => {
      if (!session?.token) {
        return;
      }

      try {
        const response = await fetch(`${API_URL}/v1/auth/identify`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${session.token}`,
          },
          body: JSON.stringify({
            user_hash: userHash,
            user_id: userId,
            email,
            name,
          }),
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }

        console.log('[AxoBot] User identified');
      } catch (error) {
        console.error('[AxoBot] Failed to identify user:', error);
      }
    },
    [session?.token]
  );

  // Initialize on mount
  useEffect(() => {
    initSession();
  }, [initSession]);

  // Identify user if userHash provided in config
  useEffect(() => {
    if (config?.userHash && session) {
      identifyUser(config.userHash, 'anonymous', undefined, undefined);
    }
  }, [config?.userHash, session, identifyUser]);

  return {
    session,
    initSession,
    identifyUser,
  };
}
