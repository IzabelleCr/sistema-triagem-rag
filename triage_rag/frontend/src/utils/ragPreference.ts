const STORAGE_KEY = "triage_rag_preferencia";

export function carregarPreferenciaRag(): boolean {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw === "false") return false;
    return true;
  } catch {
    return true;
  }
}

export function salvarPreferenciaRag(ativo: boolean): void {
  localStorage.setItem(STORAGE_KEY, ativo ? "true" : "false");
}
