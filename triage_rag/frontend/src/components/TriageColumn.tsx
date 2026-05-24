import {
  AlertTriangle,
  BookOpen,
  Database,
  DatabaseBackup,
  FileText,
  Link2,
  ShieldAlert,
} from "lucide-react";
import type { BlocoResultado } from "../types/triagem";
import { ManchesterBar } from "./ManchesterBar";
import {
  CAMPO_VAZIO,
  confiancaPercentual,
  metaCor,
  priorityClass,
  protocolTint,
} from "../utils/manchester";

interface Props {
  bloco: BlocoResultado;
  variant: "com" | "sem";
}

function sintomasChips(bloco: BlocoResultado): string[] {
  const norm = bloco.dados_normalizados?.sintomas ?? [];
  if (norm.length > 0) return norm;
  return (bloco.resposta.sinais_de_alerta ?? []).map((s) => s.sinal).filter(Boolean);
}

export function TriageColumn({ bloco, variant }: Props) {
  const isRag = variant === "com";
  const resp = bloco.resposta;
  const ratio = bloco.ratio_citacoes_verificadas;

  if (resp.erro) {
    return (
      <div className="compare-col-inner">
        <div className="error-box">{resp.mensagem ?? "Erro na análise."}</div>
      </div>
    );
  }

  const classificacao = resp.classificacao_manchester;
  const cor = classificacao.cor ?? "INDEFINIDO";
  const meta = metaCor(cor);
  const confPct = confiancaPercentual(classificacao.nivel_confianca ?? "");
  const chips = sintomasChips(bloco);
  const citacoes = resp.citacoes_utilizadas ?? [];
  const verificadas = citacoes.filter((c) => c.citacao_verificada).length;
  const chunks = bloco.chunks ?? [];
  const tint = protocolTint(cor);
  const duracao = bloco.dados_normalizados?.duracao;

  return (
    <div className={`compare-col-inner${isRag ? " compare-col-inner--rag" : ""}`}>
      <header className={`col-header${isRag ? " col-header--rag" : " col-header--sem"}`}>
        {isRag ? (
          <Database size={16} strokeWidth={2} />
        ) : (
          <DatabaseBackup size={16} strokeWidth={2} />
        )}
        <div>
          <h3>{isRag ? "Com protocolos (RAG)" : "Sem protocolos"}</h3>
          <p className="col-header-sub">
            {isRag
              ? "Classificação fundamentada nos PDFs indexados"
              : "Apenas conhecimento geral do modelo, sem PDFs"}
          </p>
        </div>
        <span className={`priority-badge ${priorityClass(cor)}`}>{meta.label}</span>
      </header>

      {bloco.alertas_inconsistencia.length > 0 && (
        <div className="alert-list">
          {bloco.alertas_inconsistencia.map((a) => (
            <div key={a} className="alert-row">
              <AlertTriangle size={14} strokeWidth={2} />
              {a}
            </div>
          ))}
        </div>
      )}

      <ManchesterBar corAtiva={cor} />

      <div className="result-grid">
        <div className="result-metric">
          <div className="metric-label">Classificação</div>
          <div className="metric-value" style={{ color: meta.hex }}>
            {meta.label}
          </div>
        </div>
        <div className="result-metric">
          <div className="metric-label">Tempo-alvo</div>
          <div className="metric-value">{meta.tempo}</div>
        </div>
        <div className="result-metric">
          <div className="metric-label">Confiança</div>
          <div className="metric-value">{confPct}%</div>
        </div>
        <div className="result-metric">
          <div className="metric-label">Discriminador</div>
          <div className="metric-value sm">
            {classificacao.discriminador_principal ?? CAMPO_VAZIO}
          </div>
        </div>
      </div>

      {(chips.length > 0 || duracao) && (
        <>
          <div className="symptoms-heading">Sintomas identificados</div>
          <div className="symptoms-list">
            {chips.map((s, i) => (
              <span key={i} className="symptom-chip">
                {s}
              </span>
            ))}
            {duracao && <span className="symptom-chip">Duração: {duracao}</span>}
          </div>
        </>
      )}

      <div
        className="protocol-card"
        style={
          {
            "--protocol-accent": meta.hex,
            "--protocol-bg": tint.bg,
            "--protocol-title": tint.title,
            "--protocol-body": tint.body,
          } as React.CSSProperties
        }
      >
        <div className="protocol-title">Recomendação (Manchester)</div>
        <div className="protocol-text">{classificacao.justificativa}</div>
        <dl className="protocol-meta">
          <div>
            <dt>Destino UPA</dt>
            <dd>{resp.encaminhamento?.destino ?? CAMPO_VAZIO}</dd>
          </div>
          <div>
            <dt>Urgência</dt>
            <dd>{resp.encaminhamento?.urgencia ?? CAMPO_VAZIO}</dd>
          </div>
        </dl>
        {(resp.acoes_imediatas ?? []).length > 0 && (
          <ol className="protocol-actions">
            {resp.acoes_imediatas.map((a, i) => (
              <li key={i}>{a}</li>
            ))}
          </ol>
        )}
      </div>

      {isRag ? (
        <section className="rag-trace-section">
          <div className="rag-trace-header">
            <Link2 size={15} strokeWidth={2} />
            <h4>Rastreabilidade RAG</h4>
            <span className="rag-trace-pill">
              {Math.round(ratio * 100)}% citações verificadas
            </span>
          </div>

          <div className="rag-subsection">
            <div className="rag-subsection-title">
              <FileText size={14} strokeWidth={2} />
              Trechos recuperados dos protocolos ({chunks.length})
            </div>
            {chunks.length === 0 ? (
              <p className="muted-text">Nenhum trecho recuperado nesta consulta.</p>
            ) : (
              <ul className="chunk-list">
                {chunks.map((ch, i) => (
                  <li key={ch.chunk_id ?? i} className="chunk-card">
                    <div className="chunk-card-head">
                      <strong>{ch.source}</strong>
                      <span className="chunk-meta">
                        pág. {ch.page} · sim. {(ch.score ?? 0).toFixed(2)}
                      </span>
                    </div>
                    <blockquote>{ch.text}</blockquote>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rag-subsection">
            <div className="rag-subsection-title">
              <BookOpen size={14} strokeWidth={2} />
              Citações usadas na classificação ({citacoes.length})
            </div>
            {citacoes.length === 0 ? (
              <p className="muted-text">
                Nenhuma citação vinculada. Isso não deveria ocorrer com trechos recuperados;
                execute a análise novamente.
              </p>
            ) : (
              <>
                <div className="citation-stats">
                  <span>{citacoes.length} afirmações</span>
                  <span>{verificadas} verificadas no PDF</span>
                </div>
                {citacoes.map((c, i) => (
                  <div key={i} className="citacao citacao--prominent">
                    <div className="citacao-head">
                      <span className="citacao-num">{i + 1}</span>
                      <strong>{c.afirmacao}</strong>
                    </div>
                    <div className="citacao-badges">
                      {c.citacao_verificada ? (
                        <span className="tag tag-ok">Verificada no protocolo</span>
                      ) : (
                        <span className="tag tag-warn">Não verificada</span>
                      )}
                      {c.citacao_sintetizada && (
                        <span className="tag tag-info">Vinculada ao trecho recuperado</span>
                      )}
                      {c.fonte_nao_encontrada && (
                        <span className="tag tag-warn">Sem fonte</span>
                      )}
                    </div>
                    <p className="citacao-source">
                      <strong>{c.fonte}</strong>, página {c.pagina}
                    </p>
                    <p className="citacao-scores">
                      Similaridade recuperação: {c.score_similaridade?.toFixed(2)} ·
                      Verificação: {c.score_verificacao?.toFixed(2)}
                    </p>
                    {c.trecho_recuperado && (
                      <blockquote className="citacao-quote">{c.trecho_recuperado}</blockquote>
                    )}
                  </div>
                ))}
              </>
            )}
          </div>
        </section>
      ) : (
        <section className="sem-rag-notice">
          <DatabaseBackup size={18} strokeWidth={2} />
          <div>
            <strong>Sem consulta aos protocolos</strong>
            <p>
              Esta coluna não acessa os PDFs indexados. A classificação usa apenas o relato e o
              conhecimento geral do modelo, sem mapeamento para documento, página ou trecho.
            </p>
          </div>
        </section>
      )}

      {(resp.sinais_de_alerta ?? []).length > 0 && (
        <details className="result-details">
          <summary>Sinais de alerta ({resp.sinais_de_alerta.length})</summary>
          <ul className="protocol-actions" style={{ marginTop: 8 }}>
            {resp.sinais_de_alerta.map((s, i) => (
              <li key={i}>
                <strong>{s.gravidade}:</strong> {s.sinal}
              </li>
            ))}
          </ul>
        </details>
      )}

      <details className="result-details">
        <summary>Texto normalizado pela IA</summary>
        <p className="muted-text" style={{ marginTop: 8 }}>
          {bloco.dados_normalizados?.texto_normalizado}
        </p>
      </details>

      {(resp.disclaimers ?? []).length > 0 && (
        <div className="disclaimer">
          <div className="disclaimer-title">
            <ShieldAlert size={14} strokeWidth={2} />
            Aviso
          </div>
          {resp.disclaimers.slice(0, 2).map((d, i) => (
            <p key={i}>{d}</p>
          ))}
        </div>
      )}
    </div>
  );
}
