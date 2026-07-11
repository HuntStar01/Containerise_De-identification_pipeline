from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()

class DICOMMetadata(Base):
    __tablename__ = "dicom_metadata"
    id = Column(Integer, primary_key=True)
    run_id = Column(String(64), nullable=False)
    file_name = Column(String(255))
    modality = Column(String(16))
    manufacturer = Column(String(128))
    study_date = Column(String(16))
    patient_sex = Column(String(16))
    patient_age = Column(String(16))
    rows = Column(Integer)
    columns = Column(Integer)
    slice_thickness = Column(Float)
    study_description = Column(String(255))
    series_description = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)

class PDFMetadata(Base):
    __tablename__ = "pdf_metadata"
    id = Column(Integer, primary_key=True)
    run_id = Column(String(64), nullable=False)
    file_name = Column(String(255))
    phi_count = Column(Integer)
    phi_entity_types = Column(JSON)
    redacted_preview = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class PipelineRun(Base):
    __tablename__ = "pipeline_runs"
    id = Column(Integer, primary_key=True)
    run_id = Column(String(64), unique=True, nullable=False)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    duration_seconds = Column(Float)
    total_files = Column(Integer)
    processed_files = Column(Integer)
    failed_files = Column(Integer)
    skipped_files = Column(Integer)
    status = Column(String(32))
    error_summary = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)