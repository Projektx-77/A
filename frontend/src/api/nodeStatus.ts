import { useCallback, useEffect, useState } from 'react';
import api from './client';

export interface JournalRow {
  id: number;
  title: string;
  kind: 'api' | 'push';
  status: 'pending' | 'error' | 'rejected' | 'done';
  error: string;
  created_at: string;
  username: string;
}

/** Состояние сервера дилера (/api/node/status/). На центральном сервере role = 'central'. */
export interface NodeStatus {
  role: 'central' | 'local';
  central_url?: string;
  central_user?: string;
  port?: string;
  lan_addresses?: string[];
  snapshot_time?: string | null;
  pending_count?: number;
  pending?: JournalRow[];
  rejected?: JournalRow[];
  phase?: 'idle' | 'checking' | 'sending' | 'receiving';
  reachable?: boolean;
  needs_login?: boolean;
  last_success?: string | null;
  last_attempt?: string | null;
  last_error?: string | null;
}

export function useNodeStatus(intervalMs = 10000) {
  const [status, setStatus] = useState<NodeStatus | null>(null);

  const refresh = useCallback(async () => {
    try {
      const { data } = await api.get<NodeStatus>('/node/status/');
      setStatus(data);
    } catch {
      // сервер недоступен или нет входа — индикатор просто не показываем
    }
  }, []);

  useEffect(() => {
    refresh();
    const t = window.setInterval(refresh, intervalMs);
    return () => window.clearInterval(t);
  }, [refresh, intervalMs]);

  return { status, refresh, setStatus };
}
