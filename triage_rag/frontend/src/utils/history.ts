import type { ResultadoTriagem } from "../types/triagem";
import { metaCor, resumoRelato } from "./manchester";

const STORAGE_KEY = "triage_rag_historico_v2";
const MAX_ITEMS = 12;

export interface HistoricoItem {
  id: string;
  resumo: string;
  cor: string;
  corSemRag: string;
  labelUrgencia: string;
  labelSemRag: string;
  discriminador: string;
  relato: string;
  timestamp: number;
  resultado: ResultadoTriagem;
}

export function carregarHistorico(): HistoricoItem[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as HistoricoItem[];
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((h) => h.resultado?.com_rag?.resposta);
  } catch {
    return [];
  }
}

export function salvarNoHistorico(item: Omit<HistoricoItem, "id" | "timestamp">): HistoricoItem[] {
  const novo: HistoricoItem = {
    ...item,
    id: crypto.randomUUID(),
    timestamp: Date.now(),
  };
  const lista = [novo, ...carregarHistorico()].slice(0, MAX_ITEMS);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(lista));
  return lista;
}

export function criarEntradaHistorico(resultado: ResultadoTriagem): Omit<HistoricoItem, "id" | "timestamp"> {
  const clsCom = resultado.com_rag.resposta.classificacao_manchester;
  const clsSem = resultado.sem_rag?.resposta.classificacao_manchester;
  const metaCom = metaCor(clsCom?.cor ?? "");
  const metaSem = metaCor(clsSem?.cor ?? "");

  return {
    resumo: resumoRelato(resultado.relato_original),
    cor: (clsCom?.cor ?? "").toUpperCase(),
    corSemRag: (clsSem?.cor ?? "").toUpperCase(),
    labelUrgencia: metaCom.label,
    labelSemRag: metaSem.label,
    discriminador: clsCom?.discriminador_principal ?? metaCom.label,
    relato: resultado.relato_original,
    resultado,
  };
}

export function excluirDoHistorico(id: string): HistoricoItem[] {
  const lista = carregarHistorico().filter((h) => h.id !== id);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(lista));
  return lista;
}

export function tempoRelativo(ts: number): string {
  const diff = Date.now() - ts;
  const min = Math.floor(diff / 60000);
  if (min < 1) return "agora";
  if (min < 60) return `há ${min} min`;
  const h = Math.floor(min / 60);
  if (h < 24) return `há ${h}h`;
  return `há ${Math.floor(h / 24)}d`;
}
