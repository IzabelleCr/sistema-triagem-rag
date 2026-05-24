import { ClipboardPlus, HeartPulse, Trash2 } from "lucide-react";
import type { HistoricoItem } from "../utils/history";
import { tempoRelativo } from "../utils/history";
import { MANCHESTER_META, normalizarCor } from "../utils/manchester";

interface Props {
  historico: HistoricoItem[];
  selecionadoId: string | null;
  onNovaTriagem: () => void;
  onSelectHistorico: (item: HistoricoItem) => void;
  onExcluirHistorico: (id: string) => void;
}

export function Sidebar({
  historico,
  selecionadoId,
  onNovaTriagem,
  onSelectHistorico,
  onExcluirHistorico,
}: Props) {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="logo-row">
          <div className="logo-icon">
            <HeartPulse size={18} strokeWidth={2} color="#047857" />
          </div>
          <div>
            <div className="logo-name">TriagemUPA</div>
            <div className="logo-sub">Manchester Protocol</div>
          </div>
        </div>
      </div>

      <div className="sidebar-scroll">
        <button
          type="button"
          className={`sidebar-item${selecionadoId === null ? " active" : ""}`}
          onClick={onNovaTriagem}
        >
          <ClipboardPlus className="icon" size={15} strokeWidth={2} />
          <span className="sidebar-item-text">Nova triagem</span>
        </button>

        <div className="sidebar-label">Últimas análises</div>
        {historico.length === 0 ? (
          <p className="sidebar-empty">
            Após analisar um caso, a comparação COM/SEM RAG ficará salva aqui.
          </p>
        ) : (
          historico.map((item) => {
            const corCom = normalizarCor(String(item.cor));
            const dotColor = corCom ? MANCHESTER_META[corCom].hex : "#94a3b8";
            const diverge = item.corSemRag && item.cor !== item.corSemRag;
            const isActive = item.id === selecionadoId;

            return (
              <div
                key={item.id}
                className={`history-item-wrap${isActive ? " history-item-wrap--active" : ""}`}
              >
                <button
                  type="button"
                  className="history-item"
                  onClick={() => onSelectHistorico(item)}
                >
                  <span className="history-dot" style={{ background: dotColor }} />
                  <span className="history-text">{item.discriminador || item.resumo}</span>
                  <span className="history-resumo">{item.resumo}</span>
                  <div className="history-time">
                    {item.labelUrgencia}
                    {diverge && ` · sem RAG: ${item.labelSemRag}`}
                    {" · "}
                    {tempoRelativo(item.timestamp)}
                  </div>
                </button>
                <button
                  type="button"
                  className="history-delete"
                  aria-label="Excluir análise"
                  title="Excluir análise"
                  onClick={(e) => {
                    e.stopPropagation();
                    onExcluirHistorico(item.id);
                  }}
                >
                  <Trash2 size={13} strokeWidth={2} />
                </button>
              </div>
            );
          })
        )}
      </div>

      <div className="sidebar-footer">
        Ferramenta de apoio à decisão. Não substitui avaliação clínica profissional.
      </div>
    </aside>
  );
}
