from pathlib import Path
import pandas as pd


# Paths

ROOT_DIR = Path(__file__).parent.parent

SOURCES_DIR = ROOT_DIR / "metadata" / "sources"

DATA_DIR = ROOT_DIR / "data"

REGISTRY_DIR = ROOT_DIR / "registry" / "data"

#expected metadata columns:

IMAGE_COLUMNS = [
    "image_id",
    "original_filename",
    "split_index",
    "split_description",
    "scale",
    "image_status",
    "original_folder"
]

ANNOTATION_COLUMNS = [
    "original_image_id",
    "scale",
    "segmenter",
    "particle_masks",
    "cluster_masks"
]


#Read source etadata

def read_source_csv(path, required_columns, id_column):
    """
    Read a source CSV file and validate its columns.
    """

    if not path.exists():
        raise FileNotFoundError(f"Metadata file not found: {path}")

    df = pd.read_csv(
        path, 
        encoding="utf-8-sig", 
        dtype={id_column: "string"}
    )

    #Check for missing columns

    missing_columns = [col for col in required_columns if col not in df.columns]

    if missing_columns:
        raise ValueError(f"Missing columns in {path}: {missing_columns}")

    return df

def build_registry():
    """ 
    Combine source image and annotation metadata into consolidated registry.
    """

    if not SOURCES_DIR.exists():
        raise FileNotFoundError(f"Sources directory not found: {SOURCES_DIR}")

    #find source directories

    source_dirs = sorted(
        folder for folder in SOURCES_DIR.iterdir()
        if folder.is_dir()
    )

    if not source_dirs: 
        raise ValueError(f"No source directories found in {SOURCES_DIR}")


    #initialize lists to hold combined data
    image_data = []
    annotation_data = []

    #iterate through each source directory

    for source_dir in source_dirs:

        source_name = source_dir.name
        print(f"\nReading metadata from source: {source_name}")

        #read image metadata

        images = read_source_csv(
            source_dir / "images.csv", 
            IMAGE_COLUMNS, 
            "image_id"
        )

        images["source"] = source_name # Add source column
        image_data.append(images)

        #read annotation metadata

        annotations = read_source_csv(
            source_dir / "annotations.csv",
            ANNOTATION_COLUMNS,
            "original_image_id"
        )

        annotations["source"] = source_name # Add source column
        annotation_data.append(annotations)

    #combine source metadata into single DataFrames

    image_registry = pd.concat(image_data, ignore_index=True, sort=False)

    annotation_registry = pd.concat(annotation_data, ignore_index=True, sort=False)

    #put source column first 
    image_registry = image_registry[
        ["source"] + [col for col in image_registry.columns if col != "source"]
    ]

    annotation_registry = annotation_registry[
        ["source"] + [col for col in annotation_registry.columns if col != "source"]
    ]

    print("\nRegistry metadata consolidated")
    print(f"Total images: {len(image_registry)}")
    print(f"Total annotations: {len(annotation_registry)}")


    return image_registry, annotation_registry


def validate_images(image_registry):

    """
    Validate image files against consolidated image registry

    Checks:
    1. Available images have corresponding files
    2. image file on disk are registeredin the metadata
    """

    print("\nValidating image files")

    issues = []
    missing_count = 0
    unregistered_count = 0
    expected_omissions = 0

    #Check each source independently

    for source in image_registry["source"].unique():

        #get image metadata records for this source
        source_images = image_registry[
            image_registry["source"] == source
        ]

        image_dir = DATA_DIR / "sources" / source/ "images"

        #create set of all image PNG files for this source
        actual_files = {
            file.name for file in image_dir.glob("*.png")
        }

        #construct exoected file names from image ids recorded in metadata

        registered_files = {
            f"{image_id}.png" for image_id in source_images["image_id"].dropna()
        }

        # -------------------------------------------
        #Check 1: Verify that registered images exist on disk
        # -------------------------------------------
        for _, row in source_images.iterrows():

            image_id = row["image_id"]
            status = str(row["image_status"]).strip().lower()

            #skip records without an image id
            #missing ids will be handled by metadata validation

            if pd.isna(image_id):
                continue

            #construct the expected image filename

            filename = f"{image_id}.png"

            #check if expected image exists

            if filename not in actual_files:

                #images marked by "not processed" are allowed
                #to be absent from downloaded archive

                if status == "not_processed":
                    expected_omissions += 1
                    continue

                #images marked as "available" should have a file
                if status == "available":

                    issues.append({
                        "source": source,
                        "image_id": image_id,
                        "check": "missing_image",
                        "expected": filename,
                        "actual": "File not found",
                    })

                    missing_count += 1

        # -------------------------------------------------------
        #Check 2: identify image files without metadata records
        # ----------------------------------------------------------

        #compare actual filenames against those expected from the metadata

        unregistered_files = actual_files - registered_files

        #record each file that exists but is not registered

        for filename in sorted(unregistered_files):

            issues.append({
                "source": source,
                "image_id": Path(filename).stem,
                "check": "unregistered_image",
                "expected": "Metadata record",
                "actual": filename,
            })

            unregistered_count += 1

    # ---------------------------------------------------------
    # Print validation summary.
    # ---------------------------------------------------------

    print(f"Expected omissions: {expected_omissions}")
    print(f"Missing available images: {missing_count}")
    print(f"Unregistered image files: {unregistered_count}")
    print(f"Total validation issues: {len(issues)}")

    return issues



def validate_annotations(annotation_registry):

    #for each source

        #for each segmenter

            #for each annotation class (particle, cluster)

                #Read the corresponding annotation folder
                #extract image id from filenames
                #count masks for each image
                
                #compare counts against annotations.csv

                    #expected count == actual count -> pass
                    #expected count != actual count -> fail
                    # 
                # check for annotation files without metadata records 



    print("\nValidating annotation files")

    issues = []

    #keep track of number of each issue
    missing_count = 0
    extra_count = 0
    unregistered_count = 0
    missing_directory_count = 0

    #define annotation classes and metadata columns
    annotation_classes = {
        "particle": "particle_masks",
        "cluster": "cluster_masks"
    }

    #Check each source independently
    for src in annotation_registry["source"].unique():

        src_annots = annotation_registry[annotation_registry["source"] == src]

        #check each segmenter 

        for segmenter in src_annots["segmenter"].dropna().unique():

            segmenter_annotations = src_annots[src_annots["segmenter"] == segmenter]

            #check particle and cluster annotations separately 

            for annotation_class, count_col in annotation_classes.items():

                annotation_dir = (
                    DATA_DIR / "sources"/ src / 
                    "annotations" / annotation_class / segmenter
                )

                #check that expected dir exists
                if not annotation_dir.exists():

                    issues.append({
                        "source": src,
                        "image_id": None,
                        "segmenter": segmenter,
                        "annotation_class": annotation_class,
                        "check": "missing_directory",
                        "expected" : "Directory exists",
                        "actual": "Directory not found"
                    })

                    missing_directory_count +=1
                    continue

                #find all mask files in annotation dir
                mask_files = list(annotation_dir.glob("mask_*.png"))

                #count masks by image ID
                actual_counts = {} 

                for mask_file in mask_files:
                    #expected filename
                    parts = mask_file.stem.split("_") #remove .png extension and splits filename at underscores

                    if len(parts) != 3 or parts[0] != "mask": #skip files that dont follow name convention
                        continue

                    image_id = f"image_{parts[1]}" #xtract image id

                    actual_counts[image_id] = (actual_counts.get(image_id, 0) + 1) #adds count to image id for mask, starting at 0 

                #get expected count from metadata
                expected_counts = {}

                for _, row in segmenter_annotations.iterrows():

                    image_id = row["original_image_id"]
                    expected_count = row[count_col]

                    if pd.isna(image_id) or pd.isna(expected_count):
                        continue

                    expected_counts[image_id] = int(expected_count)

                # compare expected and actual mask counts
                for image_id, expected in expected_counts.items():

                    actual = actual_counts.get(image_id, 0)

                    if actual < expected:

                        issues.append({
                            "source": src,
                            "image_id": image_id,
                            "segmenter": segmenter,
                            "annotation_class": annotation_class,
                            "check": "missing_masks",
                            "expected" : expected,
                            "actual": actual
                        })

                        missing_count += 1

                    elif actual > expected:

                        issues.append({
                            "source": src,
                            "image_id": image_id,
                            "segmenter": segmenter,
                            "annotation_class": annotation_class,
                            "check": "extra_masks",
                            "expected" : expected,
                            "actual": actual
                        })

                        extra_count += 1

                # identify mask files without corresponding metadata records
                for image_id in actual_counts:
                    if image_id not in expected_counts:

                        issues.append({
                            "source": src,
                            "image_id": image_id,
                            "segmenter": segmenter,
                            "annotation_class": annotation_class,
                            "check": "unregistered_annotation",
                            "expected" : "Metadata_record",
                            "actual": actual_counts[image_id]
                        })

                        unregistered_count += 1


    #print summary

    print(f"Missing annotation directories: {missing_directory_count}")
    print(f"Missing mask counts: {missing_count}")
    print(f"Extra mask counts: {extra_count}")
    print(f"Unregistered annotations: {unregistered_count}")
    print(f"Total validation issues: {len(issues)}")

    return issues



def save_registry(image_registry, annotation_registry, validation_issues):
    """
    Save the consolidated registries and validation report as CSV files.
    """

    #Create the output directory if it does not already exist
    REGISTRY_DIR.mkdir(parents=True, exist_ok=True)

    #Convert validation issues into DataFrame
    #Define columns explicittly so report has consistent structure even if no issues found
    report_columns = [
        "source",
        "image_id",
        "segmenter",
        "annotation_class",
        "check",
        "expected",
        "actual"
    ]

    validation_report = pd.DataFrame(
        validation_issues,
        columns=report_columns
    )

    #save consolidated image and annotation registries

    image_registry.to_csv(
        REGISTRY_DIR / "image_registry.csv",
        index=False,
        encoding = "utf-8-sig"
    )

    annotation_registry.to_csv(
        REGISTRY_DIR / "annotation_registry.csv",
        index=False,
        encoding = "utf-8-sig"
    )

    # Save the validation report.
    validation_report.to_csv(
        REGISTRY_DIR / "validation_report.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nRegistry files saved successfully.")
    print(f"Output directory: {REGISTRY_DIR}")
    print(f"Validation issues: {len(validation_report)}")

    return validation_report
