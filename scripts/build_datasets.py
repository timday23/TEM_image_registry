from pathlib import Path
import pandas as pd
import shutil
import numpy as np

from registry import load_registry


# Repository directories
ROOT_DIR = Path(__file__).resolve().parent.parent

MANIFEST_DIR = ROOT_DIR / "metadata" / "manifests"
DATASET_DIR = ROOT_DIR / "data" / "datasets"

MANIFEST_COLUMNS = [
    "new_image_id",
    "original_image_id",
    "scale",
    "source",
    "segmenter",
   
]

class DatasetBuilder:

    def __init__(self, registry=None):
        #load registry if not provided
        if registry is not None:
            self.registry  = registry
        else:
            self.registry = load_registry()

        #Ensure output directories exist when needed

        self.manifest_dir = MANIFEST_DIR
        self.dataset_dir = DATASET_DIR

    def load_manifest(self, manifest_path):
        """
        Load and validate a dataset manifest
        """

        manifest_path = Path(manifest_path)

        #Check that manifest exists
        if not manifest_path.is_file():
            raise FileNotFoundError(
                f"Manifest not found: {manifest_path}"
            )

        #Read manifest

        manifest = pd.read_csv(
            manifest_path,
            encoding="utf-8-sig",
            dtype={
                "new_image_id": "string",
                "original_image_id": "string"
            }
        )

        #check required columns
        missing_cols = [
            col for col in MANIFEST_COLUMNS
            if col not in manifest.columns
        ]

        if missing_cols:
            raise ValueError(
                f"Manifest is missing required columns: {missing_cols}"
            )
        return manifest

    def validate_manifest(self, manifest):
        """
        Validate a dataset manifest against registry

        Checks that each manifest entry references an existing images/annotation set, and that the corresponding files exist

        Returns DataFrame containing and mismatches or validationissues.
        An empty DataFrame means validation passed.
        """

        issues = []

        #Req'd columns for every manifest

        missing_columns = [
            col for col in MANIFEST_COLUMNS
            if col not in manifest.columns
        ]

        #Cannot validate indiviudal entries without reqd columns
        if missing_columns:
            return pd.DataFrame([{
                "row": None,
                "new_image_id": None,
                "original_image_id": None,
                "scale": None, 
                "source": None,
                "segmenter": None,
                "issue": f"Missing required columns: {missing_columns}"
            }])

        #Checl each manifest entry:
        for index, row in manifest.iterrows():
            new_id = row["new_image_id"]
            original_id = row["original_image_id"]
            scale = row["scale"]
            source = row["source"]
            segmenter = row["segmenter"]

            #store problems found for this entry
            def add_issue(message):
                issues.append({
                    "row": index + 1,
                    "new_image_id": new_id,
                    "original_image_id": original_id,
                    "scale": scale,
                    "source": source,
                    "segmenter": segmenter,
                    "issue": message
                })

            #check for missing values
            missing_value=False
            for name, value in [
                ("original_image_id", original_id),
                ("source", source),
                ("segmenter", segmenter),
                ("scale", scale) 

            ]:
                if pd.isna(value):
                    add_issue(f"Missing {name}.")
                    missing_value=True

            if missing_value:
                continue 

            #check image_registry
            image_matches = self.registry.images[
                (self.registry.images["source"] == source) &
                (self.registry.images["image_id"] == original_id)
            ]

            if len(image_matches) == 0:
                add_issue("Image not found in image registry")
                continue

            if len(image_matches) > 1:
                add_issue("Multiple matching image records found.")
                continue

            #check scale against registry

            image_scale = image_matches.iloc[0]["scale"]
            if not np.isclose(float(scale), float(image_scale)):
                add_issue(f"Scale mismatch: manifest={scale}, registry={image_scale}")

            #check that image file exists
            try:
                image_path = self.registry.get_image_path(
                    source=source,
                    image_id = original_id
                )

                if not image_path.is_file():
                    add_issue(f"Image file not found: {image_path}")

            except (FileNotFoundError, ValueError) as e:
                add_issue(f"Image lookup error: {e}")

            #Check annotation registry
            annotation_matches = self.registry.annotations[
                (self.registry.annotations["source"] == source) &
                (self.registry.annotations["original_image_id"] == original_id) &
                (self.registry.annotations["segmenter"] == segmenter)
            ]

            if len(annotation_matches) == 0:
                add_issue("Annotation set not found in annotation registry")
                continue

            if len(annotation_matches) > 1:
                add_issue("Multiple matching annotation records found.")
                continue

            #check scale aginst annotation registry

            annotation_scale = annotation_matches.iloc[0]["scale"]
            if pd.notna(annotation_scale):
                if not np.isclose(float(scale), float(annotation_scale)):
                    add_issue(f"Scale mismatch: manifest={scale}, annotation={annotation_scale}")


            #check if annotation mask files exist
            try:
                annotation_paths = self.registry.get_annotation_paths(
                    source=source,
                    original_image_id= original_id,
                    segmenter=segmenter
                )

                for annotation_type, paths in annotation_paths.items():
                    for path in paths:
                        if not path.is_file():
                            add_issue(f"Missig {annotation_type} mask: {path}.")


            except (FileNotFoundError, ValueError) as e:
                add_issue(f"Annotation looup error: {e}")


        return pd.DataFrame(issues)

    def gather_dataset(self, manifest_path, name=None, create_zip=True):

        manifest_path = Path(manifest_path)

        #load manifest
        manifest = self.load_manifest(manifest_path)

        #determine dataset name from manifest filename if not provided
        if name is None:
            name = manifest_path.stem

        #Validate manifest before generating dataset
        report = self.validate_manifest(manifest)

        if not report.empty:
            raise ValueError(
                "Manifest validation failed:\n"
                f"{report.to_string(index=False)}"
            )

        #check for duplicate new image ids
        if manifest["new_image_id"].duplicated().any():
            raise ValueError("Manifest contains duplicate new_image_id values")

        #Define dataset output paths
        dataset_path = self.dataset_dir / name
        zip_path = self.dataset_dir / f"{name}.zip"

        #prevent overwriting existing dataset
        if dataset_path.exists():
            raise FileExistsError(f"Dataset directory already exists: {dataset_path}")

        if create_zip and zip_path.exists():
            raise FileExistsError(f"Dataset ZIP already exists: {zip_path}")

        #create dataset directories
        dataset_path.mkdir(parents=True)

        particle_dir = dataset_path / "particle"
        cluster_dir = dataset_path / "cluster"

        particle_dir.mkdir()
        cluster_dir.mkdir()

        #copy images and annotation masks

        for _, row in manifest.iterrows():

            new_id = str(row["new_image_id"])
            original_id = str(row["original_image_id"])
            source = row["source"]
            segmenter = row["segmenter"]

            #get original filepath
            image_path = self.registry.get_image_path(
                source=source,
                image_id=original_id
            )

            #copy to new image id
            shutil.copy2(
                image_path, 
                dataset_path / f"{new_id}.png"
            )

            #get original annotation paths
            annotation_paths = self.registry.get_annotation_paths(
                source=source,
                original_image_id=original_id,
                segmenter=segmenter
            )

            #extract numeric portion of new image ID
            new_number = new_id.split("_")[-1]

            #copy particle and cluster masks
            for annotation_type, paths in annotation_paths.items():
                
                if annotation_type == "particle":
                    output_dir = particle_dir

                elif annotation_type == "cluster":
                    output_dir = cluster_dir

                else:
                    continue

                for mask_index, mask_path in enumerate(paths, start=1):
                    mask_name = f"mask_{new_number}_{mask_index:06d}.png"

                    shutil.copy2(
                        mask_path,
                        output_dir / mask_name
                    )

        shutil.copy2(
            manifest_path,
            dataset_path / "manifest.csv"
        )

        #optionally create zip archive
        if create_zip:

            shutil.make_archive(
                str(dataset_path),
                "zip",
                root_dir = self.dataset_dir,
                base_dir = name
            )

        return dataset_path
            





            