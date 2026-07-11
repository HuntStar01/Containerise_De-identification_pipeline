import logging
from pathlib import Path
from typing import Dict
import fitz

logger = logging.getLogger(__name__)


class PDFDeidentifier:
    def __init__(
        self,
        positional_indices,
        ocr_enabled,
        **kwargs
    ):
        self.indices_to_redact = positional_indices
        if not self.indices_to_redact:
            raise ValueError("positional_indices must be set in config")
        self.ocr_enabled = ocr_enabled


    def _redact_page(self, page) -> int:
        words = page.get_text("words")
        word_texts = [w[4] for w in words]

        logger.info(f"Page has {len(words)} words")
        for idx, txt in enumerate(word_texts):
            logger.debug(f"  [{idx}]: '{txt}'")

        redacted_count = 0
        for idx in self.indices_to_redact:
            if idx >= len(words):
                logger.warning(f"Index {idx} out of range (page has {len(words)} words)")
                continue

            w = words[idx]
            rect = fitz.Rect(w[0], w[1], w[2], w[3])
            page.add_redact_annot(rect, fill=(0, 0, 0))
            redacted_count += 1
            logger.info(f"Redacting index {idx}: '{word_texts[idx]}'")

        page.apply_redactions()
        return redacted_count

    def deidentify_file(self, input_path: Path, output_path: Path) -> Dict:
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            doc = fitz.open(str(input_path))
            total_redactions = 0

            for page_num, page in enumerate(doc):
                count = self._redact_page(page)
                total_redactions += count
                logger.info(f"Page {page_num}: {count} redactions")

            doc.save(str(output_path), garbage=4, deflate=True, clean=True)
            doc.close()

            logger.info(
                "PDF deidentified",
                extra={
                    "file": input_path.name,
                    "redactions": total_redactions,
                    "indices": self.indices_to_redact
                }
            )

            return {
                "status": "success",
                "input_file": str(input_path),
                "output_file": str(output_path),
                "metadata": {
                    "file_name": input_path.name,
                    "phi_count": total_redactions,
                    "phi_entity_types": [f"Index_{i}" for i in self.indices_to_redact],
                    "redacted_preview": f"Redacted indices {self.indices_to_redact}"
                }
            }

        except Exception as e:
            logger.error(f"PDF deidentification failed: {e}")
            return {
                "status": "failed",
                "input_file": str(input_path),
                "error": str(e)
            }