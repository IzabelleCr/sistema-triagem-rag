import { GitCompare } from "lucide-react";
import type { BlocoResultado } from "../types/triagem";
import { TriageColumn } from "./TriageColumn";

interface Props {
  comRag: BlocoResultado;
  semRag: BlocoResultado;
}

export function ComparisonPanel({ comRag, semRag }: Props) {
  const corCom = comRag.resposta.classificacao_manchester?.cor ?? "";
  const corSem = semRag.resposta.classificacao_manchester?.cor ?? "";
  const diverge = corCom && corSem && corCom !== corSem;

  return (
    <article className="card compare-main">
      <header className="compare-main-header">
        <GitCompare size={18} strokeWidth={2} />
        <div>
          <h2 className="compare-main-title">Comparação: COM RAG vs SEM RAG</h2>
          <p className="compare-main-sub">
            O projeto avalia o impacto dos protocolos indexados na classificação de risco
          </p>
        </div>
        {diverge && (
          <span className="compare-diverge-badge">Classificações diferentes</span>
        )}
      </header>

      <div className="compare-main-grid">
        <TriageColumn bloco={comRag} variant="com" />
        <TriageColumn bloco={semRag} variant="sem" />
      </div>
    </article>
  );
}
