from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import shutil
from pathlib import PurePosixPath






REPOSITORY = "timday23/TEM_image_registry"
RELEASE_TAG = "v0.1.0"
ARCHIVE_NAME = "TEM_Image_Registry_Sources_v1.zip"

#repository root
ROOT_DIR = Path(__file__).parent.parent


#local destination for downloaded data
DATA_DIR = ROOT_DIR / "data" / "sources"

def download_archive():
    """
    Download the data archive from the GitHub Release.
    """
    url = ( 
        f"https://github.com/{REPOSITORY}/releases/download/"
        f"{RELEASE_TAG}/{ARCHIVE_NAME}"
    )

    print(f"Downloading data from {ARCHIVE_NAME}")

    with TemporaryDirectory() as temp_dir:

        zip_path = Path(temp_dir) / ARCHIVE_NAME

        
        with urlopen(url) as resp, open(zip_path, "wb") as out:
            shutil.copyfileobj(resp, out)

        print("Download complete. Extracting files...")

        extract_source_data(zip_path)

def extract_source_data(zip_path):
    """
    Extract the downloaded zip file to the data directory.
    """

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    extracted_count = 0
    skipped_count = 0

    with ZipFile(zip_path, "r") as archive:
        for member in archive.infolist():

            if member.is_dir():  # Skip directories
                continue

            #expected archive structure:
            #     Source_Name/
            #         images/
            #         annotations/
            #             particle/
            #                   segmenter/
            #             cluster/
            #                   segmenter/


            # #skip files that don't match the expected structure
            # if len(parts) < 4 or parts[0] != "TEM_image_registry_archive":
            #     continue

            parts = PurePosixPath(member.filename).parts  # Use PurePosixPath for consistent path handling

            
            if len(parts) < 4 or parts[0] != "TEM_Image_Registry_Sources_v1":
                continue    

            source_name = parts[1]
            data_type = parts[2]


            #only extract images and annotations
            if data_type not in ["images", "annotations"]:
                continue #skip csvs, only in zip for redundancy

            # Preserve the source and remaining directory structure, but skip top level directory
            relative_path = Path(*parts[1:])
            destination = DATA_DIR / relative_path

            #protect against unsafe archive paths
            if not destination.resolve().is_relative_to(DATA_DIR.resolve()):
                raise ValueError(f"Unsafe archive path: {member.filename}")

            #Do not overwrite files that already exist
            if destination.exists():
                skipped_count += 1
                continue

            destination.parent.mkdir(parents=True, exist_ok=True)

            with archive.open(member) as source_file:
                with open(destination, "wb") as destination_file:
                    shutil.copyfileobj(source_file, destination_file)

            extracted_count += 1


    print("\nExtraction complete")
    print(f"Files extracted: {extracted_count}")
    print(f"Files skipped (already exist): {skipped_count}")
    print(f"Data location: {DATA_DIR}")


def main():

    print("TEM Image Registry - Data Download")
    print("-----------------------------------")

    download_archive()

    print("\nData download and extraction complete.")

if __name__ == "__main__":
    main()