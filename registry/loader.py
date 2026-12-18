from pathlib import Path
import pandas as pd
from dataclasses import dataclass

#Paths

ROOT_DIR = Path(__file__).resolve().parent.parent

SOURCES_DIR = ROOT_DIR / "metadata" / "sources"

DATA_DIR = ROOT_DIR / "data" / "sources"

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
    data_dir: Path = DATA_DIR

    def get_image_path(self, source, image_id):
        """
        Get the filepath for a registered TEM image

        Params
        -------------
        source: str
            Image source
        image_id: str
            Unique image identifier

        Returns
        ------------
        Path
            Path to corresponding image file
        """

        #Filter image registry using source and image ID
        
        matches = self.images[
            (self.images["source"] == source) &
            (self.images["image_id"] == image_id)
        ]

        #confirm that the requested image is present in registry
        if matches.empty:
            raise KeyError(
                f"image '{image_id}' from source '{source}' "
                "was not found in the image registry"
            )

        #each source/image ID combo should identify ONE image
        #multiple matches indicate issue with registry
        if len(matches) >1 :
            raise ValueError(
                f"Multiple registry records found for "
                f"'{image_id}' from source '{source}'."
            )

        #construct expected path using established directory structure
        image_path = (
            self.data_dir / source / "images" / f"{image_id}.png"
        )

        #check that the registered image is actually available locally
        #registration and local file availability are separate things
        if not image_path.is_file():
            raise FileNotFoundError(
                f"Image file not found: {image_path}"
            )

        return image_path 

    def get_annotation_paths(self, source, original_image_id, segmenter, annotation_class=None):
        """
        Retrieve annotation file paths for an image and segmenter

        params
        --------
        source : str
            Source identifier (e.g., "source1").
        original_image_id : str
            Identifier of the original image (e.g., "image_000027").
        segmenter : str
            Identifier of the annotator or annotation process.
        annotation_class : str, optional
            Annotation category to retrieve: "particle" or "cluster".
            If None, retrieves both categories.

        Returns
        -------
        dict
            Dictionary containing lists of Path objects for each requested
            annotation category.
        """
        
        #define available annotation categories and their metadata columns
        annotation_classes = {
            "particle" : "particle_masks",
            "cluster" : "cluster_masks"
        }

        #determine which classes to retrieve
        if annotation_class is None:
            requested_classes = list(annotation_classes.keys())
        elif annotation_class in annotation_classes:
            requested_classes = [annotation_class]
        else:
            raise ValueError(
                f"Invalid annotation class: '{annotation_class}'. "
                f"Choose from {list(annotation_classes.keys())} or None."
            )

        #Find annotation record matching requested source, image_id, and segmenter
        matches = self.annotations[
            (self.annotations["source"] == source) &
            (self.annotations["original_image_id"] == original_image_id) &
            (self.annotations["segmenter"] == segmenter)
        ]

        #check if matching record exists
        if matches.empty: 
            raise KeyError(
                f"No annotation record found for source:`{source}`, "
                f"original_image_id :'{original_image_id}', and segmenter: '{segmenter}'. "
            )

        #There should only be one record for each source, image_id, and segmenter combo
        # as in only one set of annotations for each in annotations.csv
        if len(matches) > 1:
            raise ValueError(
                f"Multiple annotation records found for source:`{source}`, "
                f"original_image_id :'{original_image_id}', and segmenter: '{segmenter}'. "
            )

        #extract matching record
        annotation = matches.iloc[0]

        #extract the numeric portion of image ID 
        image_number = original_image_id.rsplit("_",1)[-1] #"image_000026" -> "000026"

        #store the paths for each requested annotation category
        annotation_paths = {}

        for annot_class in requested_classes:

            #get metadata column containing expected mask count
            count_col = annotation_classes[annot_class]
            mask_count = annotation[count_col]

            if pd.isna(mask_count):
                raise ValueError(
                    f"Missing mask count for {annot_class} annotation of {original_image_id}."
                )

            mask_count = int(mask_count)

            #construct the directory containing this annotation category

            annotation_dir = (
                self.data_dir
                / source / "annotations" 
                / annot_class
                / segmenter
            )

            #construct expected file_paths
            paths = []

            for i in range(1, mask_count + 1):
                filename = f"mask_{image_number}_{i:06d}.png"
                path = annotation_dir / filename
                paths.append(path)

            # verify that expected files exist
            for path in paths:
                if not path.is_file():
                    raise FileNotFoundError(
                        f"Expected annotation file not found: {path}"
                    )

            annotation_paths[annot_class] = paths
        return annotation_paths


            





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