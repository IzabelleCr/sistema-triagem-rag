import {
  AlertTriangle,
  BookOpen,
  ClipboardPlus,
  ShieldAlert,
} from "lucide-react";
import { useState } from "react";
import type { BlocoResultado } from "../types/triagem";
import { ManchesterBar } from "./ManchesterBar";
import {
  confiancaPercentual,
  metaCor,
  priorityClass,
  protocolTint,
} from "../utils/manchester";

interface Props {
  bloco: BlocoResultado;
  titulo?: string;
  embed?: boolean;
}

function sintomasChips(bloco: BlocoResultado): string[] {
  const norm = bloco.dados_normalizados?.sintomas ?? [];
  if (norm.length > 0) return norm;
  return (bloco.resposta.sinais_de_alerta ?? []).map((s) => s.sinal).filter(Boolean);
}

export function TriageResult({ bloco, titulo, embed }: Props) {
  const [citacoesAbertas, setCitacoesAbertas] = useState(false);
  const resp = bloco.resposta;
  const modo = bloco.modo;
  const ratio = bloco.ratio_citacoes_verificadas;

  if (resp.erro) {
    return (
      <div className="card">
        <div className="error-box">
          {titulo && <strong>{titulo}: </strong>}
          {resp.mensagem ?? "Erro desconhecido."}
        </div>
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
  const tint = protocolTint(cor);
  const duracao = bloco.dados_normalizados?.duracao;

  const inner = (
    <>
      <header className="result-header">
        <div className="result-title">
          <ClipboardPlus className="icon" size={16} strokeWidth={2} />
          {titulo ?? "Resultado da triagem"}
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
          <div className="metric-label">Classificação Manchester</div>
          <div className="metric-value" style={{ color: meta.hex }}>
            {meta.label}
          </div>
        </div>
        <div className="result-metric">
          <div className="metric-label">Tempo-alvo de atendimento</div>
          <div className="metric-value">{meta.tempo}</div>
        </div>
        <div className="result-metric">
          <div className="metric-label">Confiança do modelo</div>
          <div className="metric-value">{confPct}%</div>
        </div>
        <div className="result-metric">
          <div className="metric-label">Discriminador principal</div>
          <div className="metric-value sm">
            {classificacao.discriminador_principal ?? "n/d"}
          </div>
        </div>
      </div>

      {(chips.length > 0 || duracao) && (
        <>
          <div className="symptoms-heading">Sintomas identificados</div>
          <div className="symptoms-list">
            {chips.map((s, i) => (
              <span key={i} className="symptom-chip">
                <AlertTriangle size={13} strokeWidth={2} />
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
        <div className="protocol-title">Recomendação clínica (Manchester)</div>
        <div className="protocol-text">{classificacao.justificativa}</div>
        <dl className="protocol-meta">
          <div>
            <dt>Destino UPA</dt>
            <dd>{resp.encaminhamento?.destino ?? "n/d"}</dd>
          </div>
          <div>
            <dt>Urgência</dt>
            <dd>{resp.encaminhamento?.urgencia ?? "n/d"}</dd>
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

      {modo === "SEM_RAG" ? (
        <div className="sem-rastreio">
          Classificação sem consulta aos PDFs indexados.
        </div>
      ) : (
        <details
          className="result-details"
          open={citacoesAbertas}
          onToggle={(e) => setCitacoesAbertas((e.target as HTMLDetailsElement).open)}
        >
          <summary>
            <BookOpen size={14} strokeWidth={2} />
            Citações · {Math.round(ratio * 100)}% verificadas
          </summary>
          {citacoes.length === 0 ? (
            <p className="muted-text">Nenhuma citação nesta resposta.</p>
          ) : (
            <>
              <div className="citation-stats">
                <span>{citacoes.length} afirmações</span>
                <span>{verificadas} verificadas</span>
              </div>
              {citacoes.map((c, i) => (
                <div key={i} className="citacao">
                  <strong>{c.afirmacao}</strong>
                  {c.citacao_verificada ? (
                    <span className="tag tag-ok">Verificada</span>
                  ) : (
                    <span className="tag tag-warn">Não verificada</span>
                  )}
                  <p className="muted-text">
                    {c.fonte} · pág. {c.pagina}
                  </p>
                  {c.trecho_recuperado && <blockquote>{c.trecho_recuperado}</blockquote>}
                </div>
              ))}
            </>
          )}
        </details>
      )}

      {(resp.disclaimers ?? []).length > 0 && (
        <div className="disclaimer">
          <div className="disclaimer-title">
            <ShieldAlert size={14} strokeWidth={2} />
            Aviso de segurança
          </div>
          {resp.disclaimers.map((d, i) => (
            <p key={i}>{d}</p>
          ))}
        </div>
      )}
    </>
  );

  if (embed) return inner;
  return <article className="card">{inner}</article>;
}
