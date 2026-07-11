import hashlib
import logging
from pathlib import Path
from typing import Dict, Set

import pydicom
from pydicom.uid import generate_uid

logger = logging.getLogger(__name__)


PHI_TAGS = {
    (0x0010, 0x0010): "PatientName",
    (0x0010, 0x0020): "PatientID",
    (0x0010, 0x0030): "PatientBirthDate",
    (0x0010, 0x1000): "OtherPatientIDs",
    (0x0010, 0x1040): "PatientAddress",
    (0x0010, 0x2154): "PatientTelephoneNumbers",
    (0x0020, 0x000D): "StudyInstanceUID",
    (0x0020, 0x000E): "SeriesInstanceUID",
    (0x0008, 0x0018): "SOPInstanceUID",
    (0x0008, 0x0090): "ReferringPhysicianName",
    (0x0008, 0x1070): "OperatorsName",
    (0x0008, 0x0021): "SeriesDate",
    (0x0008, 0x0031): "SeriesTime",
}

class DICOMDeidentifier:
    def __init__(self, profile="PS3.15", keep_private_tags=False,
                 replace_with_dummy=True, hash_uids=True, preserve_tags=None):
        self.profile = profile
        self.keep_private_tags = keep_private_tags
        self.replace_with_dummy = replace_with_dummy
        self.hash_uids = hash_uids
        self.preserve_tags = set(preserve_tags or [])
        self._uid_map = {}

    def _generate_dummy_value(self, tag, original_value):
        tag_name = PHI_TAGS.get(tag, str(tag))
        return f"_{tag_name.replace(' ', '_')}"

    def _hash_uid(self, uid):
        if uid in self._uid_map:
            return self._uid_map[uid]
        hash_obj = hashlib.sha256(uid.encode())
        new_uid = f"1.2.840.113619.{hash_obj.hexdigest()[:32]}"
        self._uid_map[uid] = new_uid
        return new_uid

    def deidentify_dataset(self, dataset):
        for tag, tag_name in PHI_TAGS.items():
            if tag in dataset and tag not in self.preserve_tags:
                if tag in [(0x0020, 0x000D), (0x0020, 0x000E), (0x0008, 0x0018)]:
                    
                    original = dataset[tag].value
                    dataset[tag].value = self._hash_uid(str(original)) if self.hash_uids else generate_uid()
                else:

                    if self.replace_with_dummy:
                        dataset[tag].value = self._generate_dummy_value(tag, dataset[tag].value)
                    else:
                        del dataset[tag]

        if not self.keep_private_tags:
            for elem in list(dataset):
                if elem.tag.is_private:
                    del dataset[elem.tag]
        return dataset

    def deidentify_file(self, input_path: Path, output_path: Path) -> Dict:
        try:
            ds = pydicom.dcmread(input_path, force=True)
            
            metadata = {
                "file_name": input_path.name,
                "modality": getattr(ds, "Modality", None),
                "manufacturer": getattr(ds, "Manufacturer", None),
                "study_date": getattr(ds, "StudyDate", None),
                "patient_sex": getattr(ds, "PatientSex", None),
                "patient_age": getattr(ds, "PatientAge", None),
                "rows": getattr(ds, "Rows", None),
                "columns": getattr(ds, "Columns", None),
                "slice_thickness": getattr(ds, "SliceThickness", None),
                "study_description": getattr(ds, "StudyDescription", None),
                "series_description": getattr(ds, "SeriesDescription", None),
            }
            
            self.deidentify_dataset(ds)
            ds.save_as(output_path, write_like_original=False)
            
            return {
                "status": "success",
                "input_file": str(input_path),
                "output_file": str(output_path),
                "metadata": metadata
            }
        except Exception as e:
            logger.error("DICOM deidentification failed", extra={"file": str(input_path), "error": str(e)})
            return {"status": "failed", "input_file": str(input_path), "error": str(e)}