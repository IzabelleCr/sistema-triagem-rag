import { MessageSquare, Stethoscope } from "lucide-react";
import type { CasoAmostra } from "../types/triagem";

const MAX_CHARS = 500;
const PLACEHOLDER =
  "'Tô com uma dor no peito faz uns 30 min, tá apertando muito e tô suando frio. Também tô sem ar e me sentindo fraco…'";

interface Props {
  casos: CasoAmostra[];
  casoId: string;
  relato: string;
  comparar: boolean;
  carregando: boolean;
  reindexando: boolean;
  onCasoChange: (id: string) => void;
  onRelatoChange: (v: string) => void;
  onAnalisar: () => void;
  casoSelecionado?: CasoAmostra;
}

export function SymptomForm({
  casos,
  casoId,
  relato,
  carregando,
  reindexando,
  onCasoChange,
  onRelatoChange,
  onAnalisar,
  casoSelecionado,
}: Props) {
  const count = relato.length;

  return (
    <section className="card">
      <div className="card-label">
        <MessageSquare className="icon" size={15} strokeWidth={2} />
        Sintomas do paciente
      </div>

      <textarea
        id="relato"
        className="symptom-input"
        value={relato}
        maxLength={MAX_CHARS}
        onChange={(e) => onRelatoChange(e.target.value)}
        placeholder={PLACEHOLDER}
        rows={4}
      />
      <div className={`char-count${count > MAX_CHARS * 0.9 ? " warn" : ""}`}>
        {count} / {MAX_CHARS}
      </div>

      {casos.length > 0 && (
        <div className="field-inline field-inline--after-symptoms">
          <label htmlFor="caso">Caso de amostra</label>
          <select id="caso" value={casoId} onChange={(e) => onCasoChange(e.target.value)}>
            <option value="">(Digite manualmente)</option>
            {casos.map((c) => (
              <option key={c.id} value={c.id}>
                {c.id} · {c.titulo}
              </option>
            ))}
          </select>
          {casoSelecionado && (
            <p className="field-hint">
              Referência: <strong>{casoSelecionado.cor_esperada}</strong>
            </p>
          )}
        </div>
      )}

      <div className="input-footer">
        <button
          type="button"
          className="btn-analyze"
          disabled={carregando || reindexando || count < 10}
          onClick={onAnalisar}
        >
          <Stethoscope size={15} strokeWidth={2} />
          {carregando ? "Analisando…" : "Analisar"}
        </button>
      </div>
    </section>
  );
}
