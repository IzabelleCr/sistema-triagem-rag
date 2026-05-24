import { BookOpen, Database } from "lucide-react";
import type { IndexStatus } from "../types/triagem";

interface Props {
  ragAtivo: boolean;
  ragDisponivel: boolean;
  indexStatus: IndexStatus | null;
  onToggleRag: () => void;
}

export function PageHeader({ ragAtivo, ragDisponivel, indexStatus, onToggleRag }: Props) {
  const st = indexStatus?.status as { num_chunks?: number; num_docs?: number; existe?: boolean } | undefined;
  const baseOk =
    ragAtivo &&
    st?.existe &&
    !indexStatus?.precisa_reindexar &&
    typeof st.num_chunks === "number";

  return (
    <header className="topbar">
      <div>
        <div className="topbar-title">Sistema de apoio à triagem</div>
        <div className="topbar-sub">Classificação de risco · UPA</div>
      </div>
      <div className="topbar-badges">
        <button
          type="button"
          className={`badge badge-rag badge-rag-toggle${ragAtivo ? "" : " badge-rag--off"}`}
          onClick={onToggleRag}
          disabled={!ragDisponivel}
          title={
            !ragDisponivel
              ? "RAG desativado na configuração do servidor"
              : ragAtivo
                ? "Clique para desativar o RAG nesta sessão"
                : "Clique para ativar o RAG nesta sessão"
          }
        >
          <Database className="icon" size={12} strokeWidth={2} />
          RAG {ragAtivo ? "ativo" : "inativo"}
          {ragAtivo && baseOk && (
            <span className="badge-detail">
              {st.num_chunks} trechos · {st.num_docs} PDF(s)
            </span>
          )}
        </button>
        <span className="badge badge-protocol">
          <BookOpen className="icon" size={12} strokeWidth={2} />
          Manchester
        </span>
      </div>
    </header>
  );
}
