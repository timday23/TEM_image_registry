from pathlib import Path
import pandas as pd
from dataclasses import dataclass

#Paths

ROOT_DIR = Path(__file__).resolve().parent.parent

SOURCES_DIR = ROOT_DIR / "metadata" / "sources"

DATA_DIR = ROOT_DIR / "data"

REGISTRY_DIR = ROOT_DIR / "registry" / "data"



#Registry object

@dataclass
class Registry:
    """
    Container for the consolidated registry data

    Attributes
    ----------
    images : pd.DataFrame
        Image metadata for all registered sources
    annotations : pd.DataFrame
        Annotation metadata for all registered sources.
    validation_report : pd.DataFrame
        Results from the most recent registry validaton
    """

    images : pd.DataFrame
    annotations : pd.DataFrame
    validation_report : pd.DataFrame

#registery loader function

def load_image_registry():
    """
    Load consolidated image registry

    returns datafram with image metadata for all registered sources
    """

    registry_path = REGISTRY_DIR / "image_registry.csv"

    if not registry_path.exists():
        raise FileNotFoundError(
            f"Image registry not found: {registry_path}. "
            "Run build_registry.py first"
        )

    return pd.read_csv(
        registry_path,
        encoding="utf-8-sig",
        dtype={"image_id": "string"}
    )

def load_annotation_registry():
    """
    Load consolidated annotation registry
    
    """

    registry_path = REGISTRY_DIR / "annotation_registry.csv"

    if not registry_path.exists():
        raise FileNotFoundError(
            f"Annotation registry not found: {registry_path}. "
            "Run build_registry.py first."
        )

    return pd.read_csv(
        registry_path,
        encoding="utf-8-sig",
        dtype={"original_image_id": "string"}
    )

def load_validation_report():
    """
    Load the most recently generated registry validation report.
    """

    report_path = REGISTRY_DIR / "validation_report.csv"

    if not report_path.exists():
        raise FileNotFoundError(
            f"Validation report not found: {report_path}. "
            "Run build_registry.py first."
        )

    return pd.read_csv(
        report_path,
        encoding="utf-8-sig"
    )


def load_registry():
    """
    Load all consolidated registry files
    
    Returns
    -------
    tuple
        image_registry, annotation_registry,validation_report
    """

    return Registry(
        images=load_image_registry(),
        annotations=load_annotation_registry(),
        validation_report=load_validation_report()
    )