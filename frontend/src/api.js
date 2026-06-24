const BACKEND = import.meta.env.VITE_BACKEND_URL;
const API = `${BACKEND}/api`;

async function req(path, opts = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(opts.headers || {}) },
    ...opts,
  });
  if (!res.ok) {
    const t = await res.text();
    throw new Error(`${res.status}: ${t}`);
  }
  return res.json();
}

export const api = {
  listTransactions: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([_, v]) => v),
    ).toString();
    return req(`/transactions${qs ? '?' + qs : ''}`);
  },
  createTransaction: (data) =>
    req('/transactions', { method: 'POST', body: JSON.stringify(data) }),
  updateTransaction: (id, data) =>
    req(`/transactions/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteTransaction: (id) => req(`/transactions/${id}`, { method: 'DELETE' }),
  dashboard: () => req('/dashboard'),
  predict: () => req('/predict/next-month'),
  categories: () => req('/meta/categories'),
};

export function chatStream(message, sessionId, { onDelta, onDone, onError }) {
  const ctrl = new AbortController();
  fetch(`${API}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
    signal: ctrl.signal,
  })
    .then(async (res) => {
      if (!res.ok || !res.body) {
        let detail = '';
        try {
          const err = await res.json();
          detail = err?.detail || '';
        } catch {
          try {
            detail = await res.text();
          } catch {}
        }
        const msg = detail
          ? `HTTP ${res.status}: ${detail}`
          : `HTTP ${res.status}`;
        onError?.(new Error(msg));
        return;
      }
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = '';
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const events = buf.split('\n\n');
        buf = events.pop();
        for (const ev of events) {
          const line = ev.split('\n').find((l) => l.startsWith('data:'));
          if (!line) continue;
          try {
            const data = JSON.parse(line.slice(5).trim());
            if (data.delta) onDelta?.(data.delta);
            if (data.done) onDone?.(data.session_id);
            if (data.error) onError?.(new Error(data.error));
          } catch {}
        }
      }
    })
    .catch((e) => onError?.(e));
  return () => ctrl.abort();
}

export const fmtINR = (n) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(n || 0);
