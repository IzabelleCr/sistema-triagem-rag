export interface CasoAmostra {
  id: string;
  titulo: string;
  categoria: string;
  cor_esperada: string;
  relato: string;
}

export interface ClassificacaoManchester {
  cor: string;
  prioridade: number;
  discriminador_principal: string;
  justificativa: string;
  nivel_confianca: string;
}

export interface SinalAlerta {
  sinal: string;
  gravidade: string;
}

export interface Encaminhamento {
  destino: string;
  urgencia: string;
}

export interface Citacao {
  afirmacao: string;
  fonte: string;
  pagina: number | string;
  trecho_recuperado: string;
  score_similaridade: number;
  score_verificacao: number;
  citacao_verificada: boolean;
  fonte_nao_encontrada?: boolean;
  citacao_sintetizada?: boolean;
}

export interface RespostaTriagem {
  erro?: boolean;
  mensagem?: string;
  classificacao_manchester: ClassificacaoManchester;
  sinais_de_alerta: SinalAlerta[];
  acoes_imediatas: string[];
  encaminhamento: Encaminhamento;
  citacoes_utilizadas: Citacao[];
  disclaimers: string[];
}

export interface DadosNormalizados {
  texto_normalizado: string;
  sintomas?: string[];
  duracao?: string;
}

export interface ChunkRecuperado {
  text: string;
  source: string;
  page: number;
  score: number;
  chunk_id?: string;
}

export interface BlocoResultado {
  modo: string;
  dados_normalizados: DadosNormalizados;
  chunks?: ChunkRecuperado[];
  ratio_citacoes_verificadas: number;
  alertas_inconsistencia: string[];
  passou_validacao: boolean;
  resposta: RespostaTriagem;
}

export interface ResultadoTriagem {
  relato_original: string;
  com_rag: BlocoResultado;
  sem_rag?: BlocoResultado;
}

export interface IndexStatus {
  use_rag: boolean;
  precisa_reindexar: boolean;
  num_pdfs: number;
  status: Record<string, unknown>;
  mensagem: string | null;
}

export interface IndexProgress {
  running: boolean;
  job_running?: boolean;
  stage: string;
  message: string;
  current: number;
  total: number;
}

export const MANCHESTER_COLORS: Record<string, string> = {
  VERMELHO: "#D32F2F",
  LARANJA: "#F57C00",
  AMARELO: "#F9A825",
  VERDE: "#388E3C",
  AZUL: "#1565C0",
};
