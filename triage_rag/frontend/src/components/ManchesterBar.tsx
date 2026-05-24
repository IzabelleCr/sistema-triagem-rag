import { MANCHESTER_ORDEM, normalizarCor, type CorManchester } from "../utils/manchester";

const SEG_CLASS: Record<CorManchester, string> = {
  VERMELHO: "m-red",
  LARANJA: "m-orange",
  AMARELO: "m-yellow",
  VERDE: "m-green",
  AZUL: "m-blue",
};

interface Props {
  corAtiva: string;
}

export function ManchesterBar({ corAtiva }: Props) {
  const ativa = normalizarCor(corAtiva);

  return (
    <div className="manchester-bar" role="img" aria-label={`Classificação Manchester: ${corAtiva}`}>
      {MANCHESTER_ORDEM.map((cor) => {
        const isActive = cor === ativa;
        return (
          <div
            key={cor}
            className={`manchester-seg ${SEG_CLASS[cor]}${isActive ? " active-seg" : ""}`}
            title={cor}
          />
        );
      })}
    </div>
  );
}
