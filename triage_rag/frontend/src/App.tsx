import { useCallback, useEffect, useState } from "react";
import {
  analisarTriagem,
  fetchCasos,
  fetchIndexProgress,
  fetchIndexStatus,
  rebuildIndex,
} from "./api/client";
import { ComparisonPanel } from "./components/ComparisonPanel";
import { IndexBanner } from "./components/IndexBanner";
import { PageHeader } from "./components/PageHeader";
import { Sidebar } from "./components/Sidebar";
import { SymptomForm } from "./components/SymptomForm";
import type { CasoAmostra, IndexProgress, IndexStatus, ResultadoTriagem } from "./types/triagem";
import {
  carregarHistorico,
  criarEntradaHistorico,
  excluirDoHistorico,
  salvarNoHistorico,
  type HistoricoItem,
} from "./utils/history";
import { carregarPreferenciaRag, salvarPreferenciaRag } from "./utils/ragPreference";

export default function App() {
  const [casos, setCasos] = useState<CasoAmostra[]>([]);
  const [casoId, setCasoId] = useState("");
  const [relato, setRelato] = useState("");
  const [comparar] = useState(true);
  const [indexStatus, setIndexStatus] = useState<IndexStatus | null>(null);
  const [reindexando, setReindexando] = useState(false);
  const [indexProgresso, setIndexProgresso] = useState<IndexProgress | null>(null);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [resultado, setResultado] = useState<ResultadoTriagem | null>(null);
  const [historico, setHistorico] = useState<HistoricoItem[]>(() => carregarHistorico());
  const [historicoAtivoId, setHistoricoAtivoId] = useState<string | null>(null);
  const [ragHabilitado, setRagHabilitado] = useState(() => carregarPreferenciaRag());

  const refreshIndex = useCallback(async () => {
    try {
      setIndexStatus(await fetchIndexStatus());
    } catch {
      /* API offline */
    }
  }, []);

  useEffect(() => {
    fetchCasos().then(setCasos).catch(() => {});
    refreshIndex();
  }, [refreshIndex]);

  const casoSelecionado = casos.find((c) => c.id === casoId);
  const ragDisponivel = indexStatus?.use_rag ?? true;
  const ragAtivo = ragDisponivel && ragHabilitado;

  function onToggleRag() {
    if (!ragDisponivel) return;
    const next = !ragHabilitado;
    setRagHabilitado(next);
    salvarPreferenciaRag(next);
  }

  function onExcluirHistorico(id: string) {
    const lista = excluirDoHistorico(id);
    setHistorico(lista);
    if (historicoAtivoId === id) {
      setRelato("");
      setCasoId("");
      setResultado(null);
      setErro(null);
      setHistoricoAtivoId(null);
    }
  }

  function onCasoChange(id: string) {
    setCasoId(id);
    const caso = casos.find((c) => c.id === id);
    if (caso) setRelato(caso.relato);
  }

  function onNovaTriagem() {
    setRelato("");
    setCasoId("");
    setResultado(null);
    setErro(null);
    setHistoricoAtivoId(null);
  }

  function onSelectHistorico(item: HistoricoItem) {
    setRelato(item.relato);
    setCasoId("");
    setResultado(item.resultado);
    setErro(null);
    setHistoricoAtivoId(item.id);
  }

  async function onReindex() {
    setReindexando(true);
    setErro(null);
    try {
      const res = await rebuildIndex();
      if (!res.ok) throw new Error(res.erro ?? "Falha ao iniciar indexação");

      const poll = async () => {
        try {
          const p = await fetchIndexProgress();
          setIndexProgresso(p);
          if (p.stage === "error") {
            throw new Error(p.message || "Erro na indexação");
          }
          if (!p.running && !p.job_running) {
            setReindexando(false);
            await refreshIndex();
            return;
          }
          window.setTimeout(poll, 2000);
        } catch (e) {
          setErro(e instanceof Error ? e.message : "Erro ao acompanhar indexação");
          setReindexando(false);
        }
      };
      await poll();
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Erro ao reindexar");
      setReindexando(false);
    }
  }

  async function onAnalisar() {
    const texto = relato.trim();
    if (texto.length < 10) {
      setErro("Descreva os sintomas com mais detalhes (mínimo 10 caracteres).");
      return;
    }
    setErro(null);
    setResultado(null);
    setCarregando(true);
    try {
      const res = await analisarTriagem(texto, comparar, ragAtivo);
      setResultado(res);

      const entrada = criarEntradaHistorico(res);
      const lista = salvarNoHistorico(entrada);
      setHistorico(lista);
      setHistoricoAtivoId(lista[0]?.id ?? null);
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Erro na triagem");
    } finally {
      setCarregando(false);
    }
  }

  return (
    <div className="shell">
      <Sidebar
        historico={historico}
        selecionadoId={historicoAtivoId}
        onNovaTriagem={onNovaTriagem}
        onSelectHistorico={onSelectHistorico}
        onExcluirHistorico={onExcluirHistorico}
      />

      <div className="main">
        <PageHeader
          ragAtivo={ragAtivo}
          ragDisponivel={ragDisponivel}
          indexStatus={indexStatus}
          onToggleRag={onToggleRag}
        />

        <div className="content">
          <IndexBanner
            status={indexStatus}
            ragHabilitado={ragAtivo}
            reindexando={reindexando}
            progresso={indexProgresso}
            onReindex={onReindex}
          />

          {erro && <div className="error-box">{erro}</div>}

          <SymptomForm
            casos={casos}
            casoId={casoId}
            relato={relato}
            comparar={comparar}
            carregando={carregando}
            reindexando={reindexando}
            onCasoChange={onCasoChange}
            onRelatoChange={setRelato}
            onAnalisar={onAnalisar}
            casoSelecionado={casoSelecionado}
          />

          {carregando && (
            <div className="loading-overlay">
              <div className="spinner" />
              Processando triagem… aguarde alguns segundos.
            </div>
          )}

          {!resultado && !carregando && (
            <div className="empty-state">
              Descreva os sintomas acima e clique em <strong>Analisar</strong> para iniciar a
              triagem.
              O resultado mostrará a comparação lado a lado entre com RAG e sem RAG.
            </div>
          )}

          {resultado && !carregando && resultado.sem_rag && (
            <ComparisonPanel comRag={resultado.com_rag} semRag={resultado.sem_rag} />
          )}
        </div>
      </div>
    </div>
  );
}
