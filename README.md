# TEM Image Registry

A repository for organizing, managing, and distributing transmission electron microscopy (TEM) images and annotations for soot morphology analysis via SAGE.

## Overview

The TEM Image Repository provides a structured framework for storing and managing TEM images, segmetation annotations, and associated metadata. It is intended to support the tracking and organization of images and annotations used in curated datasets for machine learning training and analysis, particularly the segmentation of primary particles and aggregate structures via SAGE.

## Repository Structure
- `docs/` - Documentation describing repository organization, annotation conventions, and data management workflows.
- `metadata/` - source-level metadata and consolidated registry manifests
- `registry/` - python modules for managing registry metadata, file paths, and validation.
- `scripts/` - Scripts for donwloading data, building and valdating the registry, adding images, and generating datasets
- `notebooks/` - Notebooks for data exploration and investigation
- `data/` - Local image and annotation data downloaded from repository releases. This directory is note tracked by Git

## Data Distribution

Large image and annotation archives are distributed through GitHub Releases rather than stored directly in the Git repository.

## Planned Functionality
- Download source image and annotation archives.
- Maintain image and annotation metadata.
- Build and validated consolidated registry manifests.
- Incorpoarte additional images and annotations.
- Generate curated datasets based on existing manifest or new parameters.