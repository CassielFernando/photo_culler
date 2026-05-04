"""
Core culling logic — used by both CLI (main.py) and GUI (gui.py).
"""

import json
import shutil
from pathlib import Path
from typing import Callable

from tqdm import tqdm

from quality import FaceAnalyzer, analyze_image
from similarity import group_similar_images

SUPPORTED = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp",
             ".arw", ".nef", ".cr2", ".cr3", ".dng", ".orf", ".rw2", ".pef", ".srw", ".raf"}


def find_images(folder: Path) -> list[str]:
    return [
        str(f)
        for f in sorted(folder.iterdir())
        if f.is_file() and f.suffix.lower() in SUPPORTED
    ]


def run_culling(
    input_folder: str,
    output_folder: str | None = None,
    threshold: int = 8,
    min_score: float = 0.25,
    copy_files: bool = False,
    keep_rejected: bool = False,
    progress_callback: Callable[[int, int, str], None] | None = None,
    log_callback: Callable[[str], None] | None = None,
) -> dict:
    """
    Runs the full culling pipeline.

    progress_callback(current, total, message) — called during analysis
    log_callback(message)                       — called for status messages
    Returns the full report dict.
    """

    def log(msg: str) -> None:
        if log_callback:
            log_callback(msg)
        else:
            print(msg)

    def progress(cur: int, total: int, msg: str) -> None:
        if progress_callback:
            progress_callback(cur, total, msg)

    input_path = Path(input_folder)
    output_path = Path(output_folder) if output_folder else input_path / "selecionadas"

    # ── 1. Find images ────────────────────────────────────────────────────────
    log("Localizando imagens...")
    images = find_images(input_path)
    if not images:
        log("Nenhuma imagem encontrada na pasta.")
        return {}
    log(f"{len(images)} imagens encontradas.")

    # ── 2. Group similar ──────────────────────────────────────────────────────
    log("Agrupando fotos similares...")
    groups = group_similar_images(images, threshold=threshold)
    n_bursts = sum(1 for g in groups if len(g) > 1)
    log(f"{len(groups)} grupos ({n_bursts} grupos de similares/burst).")

    # ── 3. Analyze quality ────────────────────────────────────────────────────
    log("Analisando qualidade — isso pode levar alguns minutos...")
    face_analyzer = FaceAnalyzer()
    results: dict[str, dict] = {}

    try:
        for idx, path in enumerate(images):
            progress(idx + 1, len(images), f"Analisando {Path(path).name}")
            result = analyze_image(path, face_analyzer)
            if result:
                results[path] = result
    finally:
        face_analyzer.close()

    # ── 4. Select best from each group ────────────────────────────────────────
    log("Selecionando melhores fotos...")
    selected: list[dict] = []
    rejected: list[dict] = []
    reject_reasons: dict[str, str] = {}

    for group in groups:
        valid = [(p, results[p]) for p in group if p in results]
        if not valid:
            continue

        valid.sort(key=lambda x: x[1]["score"], reverse=True)
        best_path, best_result = valid[0]

        if best_result["score"] >= min_score:
            selected.append(best_result)
            tag = "(rosto)" if best_result["has_faces"] else "(produto)"
            log(f"  ✓ {Path(best_path).name}  score={best_result['score']:.3f}  {tag}")
        else:
            rejected.append(best_result)
            reject_reasons[best_path] = f"score baixo ({best_result['score']:.3f})"

        for path, result in valid[1:]:
            rejected.append(result)
            reject_reasons[path] = "duplicata/similar"

    # ── 5. Summary ────────────────────────────────────────────────────────────
    faces_sel = sum(1 for r in selected if r["has_faces"])
    log("─" * 48)
    log(f"Total analisado : {len(images)}")
    log(f"Selecionadas    : {len(selected)}  (pessoas: {faces_sel} · produtos: {len(selected)-faces_sel})")
    log(f"Rejeitadas      : {len(rejected)}")
    log(f"Taxa de seleção : {len(selected)/len(images)*100:.1f}%")
    if selected:
        avg = sum(r["score"] for r in selected) / len(selected)
        log(f"Score médio     : {avg:.3f}")

    # ── 6. Report ─────────────────────────────────────────────────────────────
    report = {
        "summary": {
            "total": len(images),
            "selected": len(selected),
            "rejected": len(rejected),
            "groups": len(groups),
            "threshold": threshold,
            "min_score": min_score,
        },
        "selected": selected,
        "rejected": [
            {**r, "reject_reason": reject_reasons.get(r["path"], "duplicata")}
            for r in rejected
        ],
    }
    report_path = input_path / "cull_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=str)
    log(f"Relatório salvo em: {report_path}")

    # ── 7. Copy files ─────────────────────────────────────────────────────────
    if copy_files and selected:
        output_path.mkdir(parents=True, exist_ok=True)
        log(f"Copiando {len(selected)} fotos para: {output_path}")
        for idx, result in enumerate(selected):
            src = Path(result["path"])
            shutil.copy2(src, output_path / src.name)
            progress(idx + 1, len(selected), f"Copiando {src.name}")

        if keep_rejected and rejected:
            rej_path = output_path.parent / "rejeitadas"
            rej_path.mkdir(parents=True, exist_ok=True)
            for result in rejected:
                src = Path(result["path"])
                shutil.copy2(src, rej_path / src.name)
            log(f"Rejeitadas copiadas para: {rej_path}")

    log("Concluído!")
    return report
