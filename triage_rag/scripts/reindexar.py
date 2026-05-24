
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from modules import retriever  # noqa: E402

if __name__ == "__main__":
    print("Reindexando PDFs em docs/ …")
    resultado = retriever.build_index(force=True)
    print(
        f"Concluído: {resultado['num_chunks']} trechos, "
        f"{resultado['num_docs']} documento(s)."
    )
