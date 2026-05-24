export const CAMPO_VAZIO = "n/d";

export const MANCHESTER_ORDEM = [
  "VERMELHO",
  "LARANJA",
  "AMARELO",
  "VERDE",
  "AZUL",
] as const;

export type CorManchester = (typeof MANCHESTER_ORDEM)[number];

export const MANCHESTER_META: Record<
  CorManchester,
  { hex: string; label: string; tempo: string; prioridade: number }
> = {
  VERMELHO: { hex: "#E53935", label: "Emergência", tempo: "Imediato", prioridade: 1 },
  LARANJA: { hex: "#F57C00", label: "Muito urgente", tempo: "≤ 10 min", prioridade: 2 },
  AMARELO: { hex: "#F9A825", label: "Urgente", tempo: "≤ 60 min", prioridade: 3 },
  VERDE: { hex: "#388E3C", label: "Pouco urgente", tempo: "≤ 120 min", prioridade: 4 },
  AZUL: { hex: "#1565C0", label: "Não urgente", tempo: "≤ 240 min", prioridade: 5 },
};

const PRIORITY_CLASS: Record<CorManchester, string> = {
  VERMELHO: "priority-red",
  LARANJA: "priority-orange",
  AMARELO: "priority-yellow",
  VERDE: "priority-green",
  AZUL: "priority-blue",
};

const PROTOCOL_TINT: Record<CorManchester, { bg: string; title: string; body: string }> = {
  VERMELHO: { bg: "#FFF5F5", title: "#B71C1C", body: "#7F1D1D" },
  LARANJA: { bg: "#FFFBF5", title: "#7C4A00", body: "#5D3800" },
  AMARELO: { bg: "#FFFDE7", title: "#7C6200", body: "#5D4800" },
  VERDE: { bg: "#F1F8F2", title: "#2E6B32", body: "#1B4332" },
  AZUL: { bg: "#F0F4FF", title: "#1E3A8A", body: "#1E293B" },
};

export function normalizarCor(cor: string): CorManchester | null {
  const c = cor?.toUpperCase().trim();
  if (MANCHESTER_ORDEM.includes(c as CorManchester)) return c as CorManchester;
  return null;
}

export function metaCor(cor: string) {
  const n = normalizarCor(cor);
  if (n) return MANCHESTER_META[n];
  return {
    hex: "#64748B",
    label: cor || "Indefinido",
    tempo: CAMPO_VAZIO,
    prioridade: 0,
  };
}

export function priorityClass(cor: string): string {
  const n = normalizarCor(cor);
  return n ? PRIORITY_CLASS[n] : "priority-default";
}

export function protocolTint(cor: string) {
  const n = normalizarCor(cor);
  if (n) return PROTOCOL_TINT[n];
  return { bg: "#f8fafc", title: "#475569", body: "#64748b" };
}

export function confiancaPercentual(nivel: string): number {
  const map: Record<string, number> = { ALTO: 88, MEDIO: 72, BAIXO: 48 };
  return map[nivel?.toUpperCase()] ?? 60;
}

export function resumoRelato(texto: string, max = 42): string {
  const t = texto.replace(/\s+/g, " ").trim();
  if (t.length <= max) return t;
  return `${t.slice(0, max)}…`;
}

export function resumoComparacao(bloco: {
  resposta: {
    classificacao_manchester: {
      cor?: string;
      discriminador_principal?: string;
      nivel_confianca?: string;
    };
  };
}): string {
  const cls = bloco.resposta.classificacao_manchester;
  const meta = metaCor(cls?.cor ?? "");
  const conf = confiancaPercentual(cls?.nivel_confianca ?? "");
  const disc = cls?.discriminador_principal ?? CAMPO_VAZIO;
  return `${meta.label} · ${conf}% confiança\nDiscriminador: ${disc}`;
}
