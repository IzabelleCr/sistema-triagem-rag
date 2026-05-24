import { AlertTriangle, CheckCircle2, FileWarning, RefreshCw } from "lucide-react";
import type { IndexProgress, IndexStatus } from "../types/triagem";

interface Props {
  status: IndexStatus | null;
  ragHabilitado: boolean;
  reindexando: boolean;
  progresso: IndexProgress | null;
  onReindex: () => void;
}

export function IndexBanner({ status, ragHabilitado, reindexando, progresso, onReindex }: Props) {
  if (!status?.use_rag || !ragHabilitado) return null;

  const precisa = status.precisa_reindexar;
  const semPdfs = status.num_pdfs === 0;
  const emAndamento = reindexando || progresso?.running || progresso?.job_running;
  const pct =
    progresso && progresso.total > 0
      ? Math.min(100, Math.round((progresso.current / progresso.total) * 100))
      : 0;

  if (emAndamento) {
    return (
      <div className="banner banner-indexing">
        <RefreshCw size={18} className="icon-spin banner-icon" strokeWidth={2} />
        <div className="banner-indexing-body">
          <strong>Indexação em andamento</strong>
          <p>{progresso?.message || "Processando PDFs e gerando embeddings…"}</p>
          {progresso && progresso.total > 0 && (
            <div className="index-progress">
              <div className="index-progress-bar">
                <div className="index-progress-fill" style={{ width: `${pct}%` }} />
              </div>
              <span className="index-progress-label">
                {progresso.stage === "embed" ? "Embeddings" : "Extração"} · {pct}%
              </span>
            </div>
          )}
          <p className="index-progress-hint">
            Pode levar de 15 a 40 min com vários PDFs. O terminal da API (uvicorn) também mostra os
            lotes.
          </p>
        </div>
      </div>
    );
  }

  if (progresso?.stage === "done" && !precisa) {
    return (
      <div className="banner info">
        <CheckCircle2 size={18} strokeWidth={2} />
        <span>{progresso.message || status.mensagem}</span>
      </div>
    );
  }

  if (semPdfs) {
    return (
      <div className="banner">
        <FileWarning size={18} strokeWidth={2} />
        <span>
          Nenhum PDF em <code>docs/</code>. Adicione os protocolos para usar o RAG.
        </span>
      </div>
    );
  }

  if (precisa) {
    return (
      <div className="banner">
        <AlertTriangle size={18} strokeWidth={2} />
        <div>
          <strong>Base de protocolos desatualizada</strong>
          <p>
            Há PDF novo ou alterado. Atualize antes de analisar (pode levar de 15 a 40 min).
          </p>
          <div className="banner-actions">
            <button type="button" className="btn-analyze" onClick={onReindex}>
              <RefreshCw size={15} strokeWidth={2} />
              Atualizar base de protocolos
            </button>
          </div>
        </div>
      </div>
    );
  }

  return null;
}
