"""
Photo Culler — CLI.
Usage: python main.py ./fotos --copy
"""

import argparse
from culler import run_culling


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Photo Culler — seleciona as melhores fotos")
    parser.add_argument("input", help="Pasta com as fotos")
    parser.add_argument("-o", "--output", default=None, help="Pasta de saída (padrão: input/selecionadas)")
    parser.add_argument("-t", "--threshold", type=int, default=8,
                        help="Similaridade: 0=idênticas, 8=burst, 15=parecidas (padrão: 8)")
    parser.add_argument("-s", "--min-score", type=float, default=0.25, dest="min_score",
                        help="Score mínimo de qualidade 0-1 (padrão: 0.25)")
    parser.add_argument("--copy", action="store_true", help="Copia arquivos selecionados para saída")
    parser.add_argument("--keep-rejected", action="store_true", dest="keep_rejected",
                        help="Também copia rejeitadas para output/rejeitadas/")
    args = parser.parse_args()

    run_culling(
        input_folder=args.input,
        output_folder=args.output,
        threshold=args.threshold,
        min_score=args.min_score,
        copy_files=args.copy,
        keep_rejected=args.keep_rejected,
    )


if __name__ == "__main__":
    main()
