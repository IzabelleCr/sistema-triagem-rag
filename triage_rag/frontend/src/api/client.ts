import type { CasoAmostra, IndexProgress, IndexStatus, ResultadoTriagem } from "../types/triagem";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? body.erro ?? JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return res.json() as Promise<T>;
}

export function fetchCasos(): Promise<CasoAmostra[]> {
  return request("/api/casos");
}

export function fetchIndexStatus(): Promise<IndexStatus> {
  return request("/api/index/status");
}

export function fetchIndexProgress(): Promise<IndexProgress> {
  return request("/api/index/progress");
}

export function rebuildIndex(): Promise<{ ok: boolean; info?: Record<string, unknown>; erro?: string }> {
  return request("/api/index/rebuild", { method: "POST" });
}

export function analisarTriagem(
  relato: string,
  compararSemRag: boolean,
  usarRag: boolean,
): Promise<ResultadoTriagem> {
  return request("/api/triagem", {
    method: "POST",
    body: JSON.stringify({
      relato,
      comparar_sem_rag: compararSemRag,
      usar_rag: usarRag,
    }),
  });
}
