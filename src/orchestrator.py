import hashlib
import json
import os
import logging
from datetime import datetime, timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List

import yaml
from tenacity import retry, stop_after_attempt, wait_exponential

from src.deidentification.dicom_deid import DICOMDeidentifier
from src.deidentification.pdf_deid import PDFDeidentifier
from src.metadata.models import DICOMMetadata, PDFMetadata, PipelineRun, Base
from src.utils.json_logger import setup_logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

class PipelineOrchestrator:
    def __init__(self, config_path: Path):

        with open(config_path) as f:
            self.config = yaml.safe_load(f)
        
        self.logger = setup_logging(self.config["logging"]["output"])
        
        self.dicom_deid = DICOMDeidentifier(**self.config["deidentification"]["dicom"])
        
        self.pdf_deid = PDFDeidentifier(**self.config["deidentification"]["pdf"])
        

        self.processed_hashes = set()
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.failed_files = []
        self.results_summary = {
            "total": 0, "processed": 0, "failed": 0, "skipped": 0
        }
        
        db_url = self._get_db_url()
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def _get_db_url(self):
        db = self.config["metadata"]["database"]
        driver = db["driver"]
        password = os.getenv("MYSQL_PASSWORD", db.get("password", ""))
        
        if driver == "mysql":
            return f"mysql+pymysql://{db['username']}:{password}@{db['host']}:{db['port']}/{db['database']}"
        elif driver == "postgresql":
            return f"postgresql://{db['username']}:{password}@{db['host']}:{db['port']}/{db['database']}"
        else:
            raise ValueError(f"Unsupported database driver: {driver}")

    def _get_hash(self, path: Path) -> str:
        sha = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha.update(chunk)
        return sha.hexdigest()

    def _is_processed(self, path: Path) -> bool:
        return self._get_hash(path) in self.processed_hashes

    def _mark_processed(self, path: Path):
        self.processed_hashes.add(self._get_hash(path))

    def _scan_files(self):
        dicom_path = Path(self.config["input"]["dicom_path"])
        pdf_path = Path(self.config["input"]["pdf_path"])
        files = {"dicom": [], "pdf": []}
        if dicom_path.exists():
            files["dicom"] = list(dicom_path.glob("**/*.dcm")) + list(dicom_path.glob("**/*.DCM"))
        if pdf_path.exists():
            files["pdf"] = list(pdf_path.glob("**/*.pdf")) + list(pdf_path.glob("**/*.PDF"))
        self.logger.info("Scanning input directories", extra={
            "run_id": self.run_id,
            "dicom_count": len(files["dicom"]),
            "pdf_count": len(files["pdf"])
        })
        return files

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
    def _process_one(self, file_path, processor, output_dir):
        out_path = output_dir / file_path.name
        return processor.deidentify_file(file_path, out_path)

    def _save_metadata(self, result, file_type):
        session = self.Session()
        try:
            if file_type == "dicom" and result.get("metadata"):
                meta = result["metadata"]
                record = DICOMMetadata(
                    run_id=self.run_id,
                    file_name=meta.get("file_name"),
                    modality=meta.get("modality"),
                    manufacturer=meta.get("manufacturer"),
                    study_date=meta.get("study_date"),
                    patient_sex=meta.get("patient_sex"),
                    patient_age=meta.get("patient_age"),
                    rows=meta.get("rows"),
                    columns=meta.get("columns"),
                    slice_thickness=meta.get("slice_thickness"),
                    study_description=meta.get("study_description"),
                    series_description=meta.get("series_description"),
                )
                session.add(record)
            
            elif file_type == "pdf" and result.get("metadata"):
                meta = result["metadata"]
                record = PDFMetadata(
                    run_id=self.run_id,
                    file_name=meta.get("file_name"),
                    phi_count=meta.get("phi_count"),
                    phi_entity_types=meta.get("phi_entity_types"),
                    redacted_preview=meta.get("redacted_preview"),
                )
                session.add(record)
            
            session.commit()
        except Exception as e:
            session.rollback()
            self.logger.error("Failed to save metadata", extra={"error": str(e)})
        finally:
            session.close()

    def run(self):
        start_time = datetime.now(timezone.utc)
        self.logger.info("Starting pipeline run", extra={"run_id": self.run_id})
        
        files = self._scan_files()
        
        out_dicom = Path(self.config["output"]["dicom_path"])
        out_pdf = Path(self.config["output"]["pdf_path"])
        out_dicom.mkdir(parents=True, exist_ok=True)
        out_pdf.mkdir(parents=True, exist_ok=True)
        
        all_files = [(f, self.dicom_deid, out_dicom, "dicom") for f in files["dicom"]] + \
                    [(f, self.pdf_deid, out_pdf, "pdf") for f in files["pdf"]]
        
        to_process = []
        for f, proc, out, typ in all_files:
            if self._is_processed(f):
                self.results_summary["skipped"] += 1
            else:
                to_process.append((f, proc, out, typ))
                self.results_summary["total"] += 1
        
        self.logger.info("Processing files", extra={
            "run_id": self.run_id,
            "total_to_process": len(to_process),
            "skipped": self.results_summary["skipped"]
        })
        
        with ThreadPoolExecutor(max_workers=self.config["pipeline"]["max_workers"]) as ex:
            futures = []
            for f, proc, out, typ in to_process:
                futures.append(ex.submit(self._process_one, f, proc, out))
            
            for future in as_completed(futures):
                result = future.result()
                if result["status"] == "success":
                    self.results_summary["processed"] += 1
                    self._mark_processed(Path(result["input_file"]))
                    file_type = "dicom" if ".dcm" in result["input_file"].lower() else "pdf"
                    self._save_metadata(result, file_type)
                else:
                    self.results_summary["failed"] += 1
                    self.failed_files.append(result)
                    self.logger.error("File processing failed", extra={
                        "run_id": self.run_id,
                        "file": result.get("input_file"),
                        "error": result.get("error")
                    })
        
        end_time = datetime.now(timezone.utc)
        duration = (end_time - start_time).total_seconds()
        
        session = self.Session()
        try:
            run_record = PipelineRun(
                run_id=self.run_id,
                start_time=start_time,
                end_time=end_time,
                duration_seconds=duration,
                total_files=self.results_summary["total"],
                processed_files=self.results_summary["processed"],
                failed_files=self.results_summary["failed"],
                skipped_files=self.results_summary["skipped"],
                status="success" if self.results_summary["failed"] == 0 else "partial_failure",
                error_summary=json.dumps(self.failed_files[:5]) if self.failed_files else None
            )
            session.add(run_record)
            session.commit()
        except Exception as e:
            session.rollback()
            self.logger.error("Failed to save pipeline run", extra={"error": str(e)})
        finally:
            session.close()
        
        self.logger.info("Pipeline completed", extra={
            "run_id": self.run_id,
            "duration_seconds": duration,
            "processed": self.results_summary["processed"],
            "failed": self.results_summary["failed"],
            "skipped": self.results_summary["skipped"],
            "status": "success" if self.results_summary["failed"] == 0 else "partial_failure"
        })
        
        return {
            "run_id": self.run_id,
            "results": self.results_summary,
            "failed_files": self.failed_files[:10],
            "duration_seconds": duration
        }