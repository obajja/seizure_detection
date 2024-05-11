import argparse
import glob
import os.path
import sys

import mne
import pandas as pd
import pyarrow as pa

from pathlib import Path
from pyarrow import parquet as pq


def load_data(input_files):
    """
    Load raw data from EDF files in the specified directory.

    This function reads all EDF files in the given directory, loads them into memory,
    and returns a list of MNE Raw objects.

    Parameters:
    input_files (str or Path): The directory where the EDF files are located.
                                   This can be a string or a pathlib.Path object.

    Returns:
    list: A list of MNE Raw objects, each representing the data from one EDF file.
    """
    raw_data = []
    print(f"Loading data from {input_files}")
    files = sorted(glob.glob(str(input_files)))
    for file in files:
        raw_data.append(mne.io.read_raw_edf(file, preload=True))

    return raw_data


def preprocess_one_patient(options):
    input_files = f"{options.patient_directory}/*.edf"
    convert_patient_from_edf_to_parquet(
        input_files, options.output_directory, options.resampling
    )


def convert_patient_from_edf_to_parquet(input_files, output_directory, resampling=None):
    raw_data = load_data(input_files)
    if resampling:
        print(f"Resampling data to {resampling} Hz")
        for raw in raw_data:
            raw.resample(resampling)

    for raw in raw_data:
        filename = Path(raw.filenames[0]).stem
        df = raw.to_data_frame()

        output_dir = (
            f"{output_directory}/{os.path.basename(os.path.dirname(input_files))}"
        )
        os.makedirs(output_dir, exist_ok=True)
        output_file = f"{output_dir}/{filename}.parquet"

        pq.write_table(
            pa.Table.from_pandas(df),
            output_file,
        )


def preprocess_multiple_patients(options):
    sorted_directories = sorted(options.patients_directory.glob("*"))
    for patient_directory in sorted_directories:
        input_files = f"{patient_directory}/*.edf"
        convert_patient_from_edf_to_parquet(input_files, options.output_directory)


def main():
    try:
        parser = argparse.ArgumentParser(description="Preprocess data")
        subparsers = parser.add_subparsers(title="subcommands", required=True)

        preprocess_parser = subparsers.add_parser("one_patient", help="Preprocess data")
        preprocess_parser.set_defaults(func=preprocess_one_patient)
        preprocess_parser.add_argument(
            "--patient_directory", required=True, type=Path, help="Input file"
        )
        preprocess_parser.add_argument(
            "--output_directory", required=True, type=Path, help="Output directory"
        )
        preprocess_parser.add_argument(
            "--resampling",
            required=False,
            type=int,
            help="Resample data to the specified frequency",
        )
        preprocess_parser = subparsers.add_parser(
            "multiple_patients", help="Preprocess data"
        )
        preprocess_parser.set_defaults(func=preprocess_multiple_patients)
        preprocess_parser.add_argument(
            "--patients_directory", required=True, type=Path, help="Input file"
        )
        preprocess_parser.add_argument(
            "--output_directory", required=True, type=Path, help="Output directory"
        )
        preprocess_parser.add_argument(
            "--resampling",
            required=False,
            type=int,
            help="Resample data to the specified frequency",
        )

        args = parser.parse_args()
        args.func(args)

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(2)


if __name__ == "__main__":
    main()
