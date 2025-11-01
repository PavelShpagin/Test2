#!/usr/bin/env python3
"""
Script to load and check Alto UAV dataset (rounds 1 and 2)
- Downloads if needed
- Extracts dataset
- Checks for IMU data
- Verifies trajectory lengths (150km and 260km)
"""

import os
import sys
import zipfile
import tarfile
import requests
from pathlib import Path
from typing import Optional, Dict, List
import json

def download_file(url: str, output_path: str, chunk_size: int = 8192) -> bool:
    """Download a file from URL to output_path."""
    print(f"Downloading {url} to {output_path}...")
    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=chunk_size):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        percent = (downloaded / total_size) * 100
                        print(f"\rProgress: {percent:.1f}%", end='', flush=True)
        print()  # New line after progress
        return True
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return False

def extract_archive(file_path: str, extract_to: str) -> bool:
    """Extract zip or tar archive."""
    print(f"Extracting {file_path} to {extract_to}...")
    try:
        if file_path.endswith('.zip'):
            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                zip_ref.extractall(extract_to)
        elif file_path.endswith('.tar.gz') or file_path.endswith('.tgz'):
            with tarfile.open(file_path, 'r:gz') as tar_ref:
                tar_ref.extractall(extract_to)
        elif file_path.endswith('.tar'):
            with tarfile.open(file_path, 'r') as tar_ref:
                tar_ref.extractall(extract_to)
        else:
            print(f"Unknown archive format: {file_path}")
            return False
        print("Extraction complete.")
        return True
    except Exception as e:
        print(f"Error extracting {file_path}: {e}")
        return False

def find_files(directory: Path, patterns: List[str]) -> List[Path]:
    """Find files matching patterns."""
    files = []
    for pattern in patterns:
        files.extend(directory.rglob(pattern))
    return files

def check_imu_data(dataset_dir: Path) -> Dict:
    """Check for IMU data in the dataset."""
    print("\n=== Checking for IMU data ===")
    imu_info = {
        'found': False,
        'files': [],
        'types': []
    }
    
    # Common IMU file patterns
    imu_patterns = [
        '*imu*',
        '*IMU*',
        '*accel*',
        '*gyro*',
        '*inertial*',
        '*.imu',
        '*.txt',
        '*.csv'
    ]
    
    for pattern in imu_patterns:
        files = find_files(dataset_dir, [pattern])
        if files:
            for f in files:
                if 'imu' in f.name.lower() or 'inertial' in f.name.lower():
                    imu_info['found'] = True
                    imu_info['files'].append(str(f.relative_to(dataset_dir)))
                    # Check file type
                    if f.suffix == '.csv':
                        imu_info['types'].append('CSV')
                    elif f.suffix == '.txt':
                        imu_info['types'].append('TXT')
                    elif f.suffix == '.bin':
                        imu_info['types'].append('BIN')
                    else:
                        imu_info['types'].append(f.suffix.upper() if f.suffix else 'UNKNOWN')
    
    if not imu_info['found']:
        # Also check directory names
        for item in dataset_dir.rglob('*'):
            if item.is_dir() and ('imu' in item.name.lower() or 'inertial' in item.name.lower()):
                imu_info['found'] = True
                imu_info['files'].append(f"{item.relative_to(dataset_dir)}/ (directory)")
    
    return imu_info

def calculate_trajectory_length(trajectory_file: Path) -> Optional[float]:
    """Calculate trajectory length in kilometers."""
    try:
        import numpy as np
        
        # Try to read as CSV
        if trajectory_file.suffix == '.csv':
            data = np.loadtxt(trajectory_file, delimiter=',', skiprows=1 if 'time' in open(trajectory_file).readline().lower() else 0)
            if data.shape[1] >= 3:  # x, y, z or lat, lon, alt
                positions = data[:, :3]
            else:
                positions = data
        elif trajectory_file.suffix == '.txt':
            data = np.loadtxt(trajectory_file)
            if len(data.shape) == 1:
                return None
            if data.shape[1] >= 3:
                positions = data[:, :3]
            else:
                positions = data
        else:
            print(f"Cannot read trajectory file format: {trajectory_file.suffix}")
            return None
        
        # Calculate cumulative distance
        if len(positions) < 2:
            return 0.0
        
        distances = np.sqrt(np.sum(np.diff(positions, axis=0)**2, axis=1))
        total_distance = np.sum(distances)
        
        # Convert to kilometers (assuming meters if > 1000, otherwise already km)
        if total_distance > 1000:
            return total_distance / 1000.0
        return total_distance
        
    except Exception as e:
        print(f"Error calculating trajectory from {trajectory_file}: {e}")
        return None

def check_trajectories(dataset_dir: Path) -> Dict:
    """Check for trajectories and their lengths."""
    print("\n=== Checking trajectories ===")
    trajectory_info = {
        'files': [],
        'lengths_km': [],
        'expected_150km': False,
        'expected_260km': False
    }
    
    # Look for trajectory files
    traj_patterns = [
        '*trajectory*',
        '*traj*',
        '*gt*',
        '*groundtruth*',
        '*pose*',
        '*position*',
        '*gps*',
        '*waypoint*'
    ]
    
    trajectory_files = []
    for pattern in traj_patterns:
        files = find_files(dataset_dir, [pattern])
        trajectory_files.extend(files)
    
    # Remove duplicates
    trajectory_files = list(set(trajectory_files))
    
    print(f"Found {len(trajectory_files)} potential trajectory files")
    
    for traj_file in trajectory_files:
        # Skip very large files (likely not text-based trajectories)
        if traj_file.stat().st_size > 100 * 1024 * 1024:  # 100MB
            continue
            
        rel_path = str(traj_file.relative_to(dataset_dir))
        trajectory_info['files'].append(rel_path)
        
        length = calculate_trajectory_length(traj_file)
        if length is not None:
            trajectory_info['lengths_km'].append(length)
            print(f"  {rel_path}: {length:.2f} km")
            
            # Check if matches expected lengths (with some tolerance)
            if abs(length - 150) < 10:
                trajectory_info['expected_150km'] = True
                print(f"    -> Matches expected 150km trajectory!")
            if abs(length - 260) < 10:
                trajectory_info['expected_260km'] = True
                print(f"    -> Matches expected 260km trajectory!")
    
    return trajectory_info

def explore_dataset_structure(dataset_dir: Path):
    """Explore the dataset structure."""
    print("\n=== Dataset Structure ===")
    
    def print_tree(directory: Path, prefix: str = "", max_depth: int = 3, current_depth: int = 0):
        if current_depth >= max_depth:
            return
        
        items = sorted([item for item in directory.iterdir()], key=lambda x: (x.is_file(), x.name))
        for i, item in enumerate(items):
            is_last = i == len(items) - 1
            current_prefix = "??? " if is_last else "??? "
            print(f"{prefix}{current_prefix}{item.name}")
            
            if item.is_dir() and current_depth < max_depth - 1:
                extension = "    " if is_last else "?   "
                print_tree(item, prefix + extension, max_depth, current_depth + 1)
    
    print_tree(dataset_dir, max_depth=3)

def main():
    """Main function to load and check Alto UAV dataset."""
    print("Alto UAV Dataset Loader and Checker")
    print("=" * 50)
    
    # Dataset directory
    dataset_root = Path("/workspace/alto_uav_dataset")
    dataset_root.mkdir(exist_ok=True)
    
    # Check if dataset already exists
    existing_rounds = []
    for round_num in [1, 2]:
        round_dir = dataset_root / f"round_{round_num}"
        if round_dir.exists() and any(round_dir.iterdir()):
            existing_rounds.append(round_num)
            print(f"Found existing dataset for round {round_num}")
    
    # TODO: Add dataset download URLs here when available
    # For now, we'll check if the dataset exists locally or needs to be downloaded
    download_urls = {
        1: None,  # Need to find the actual URL
        2: None   # Need to find the actual URL
    }
    
    # If dataset doesn't exist, we need URLs
    if len(existing_rounds) < 2:
        print("\nWarning: Dataset URLs not configured.")
        print("Please provide download URLs for rounds 1 and 2, or")
        print("place the dataset files in the expected location.")
        print(f"\nExpected location: {dataset_root}")
        print("\nIf dataset files are already downloaded, place them in:")
        print(f"  - {dataset_root}/round_1/")
        print(f"  - {dataset_root}/round_2/")
    
    # Process each round
    for round_num in [1, 2]:
        print(f"\n{'='*50}")
        print(f"Processing Round {round_num}")
        print(f"{'='*50}")
        
        round_dir = dataset_root / f"round_{round_num}"
        
        if not round_dir.exists():
            round_dir.mkdir(parents=True, exist_ok=True)
        
        # Check if we have archive files to extract
        archive_files = list(round_dir.glob("*.zip")) + list(round_dir.glob("*.tar*"))
        
        if archive_files:
            print(f"\nFound {len(archive_files)} archive file(s)")
            extract_dir = round_dir / "extracted"
            extract_dir.mkdir(exist_ok=True)
            
            for archive in archive_files:
                extract_archive(str(archive), str(extract_dir))
        
        # Check dataset content
        if any(round_dir.rglob("*")):
            explore_dataset_structure(round_dir)
            
            # Check IMU data
            imu_info = check_imu_data(round_dir)
            print(f"\nIMU Data Found: {imu_info['found']}")
            if imu_info['found']:
                print(f"IMU Files ({len(imu_info['files'])}):")
                for f in imu_info['files'][:10]:  # Show first 10
                    print(f"  - {f}")
                if len(imu_info['files']) > 10:
                    print(f"  ... and {len(imu_info['files']) - 10} more")
            
            # Check trajectories
            traj_info = check_trajectories(round_dir)
            print(f"\nTrajectory Summary:")
            print(f"  Files found: {len(traj_info['files'])}")
            print(f"  Lengths: {traj_info['lengths_km']}")
            print(f"  150km trajectory found: {traj_info['expected_150km']}")
            print(f"  260km trajectory found: {traj_info['expected_260km']}")
        else:
            print(f"Round {round_num} directory is empty")
    
    # Final summary
    print(f"\n{'='*50}")
    print("FINAL SUMMARY")
    print(f"{'='*50}")
    
    all_imu_found = False
    all_trajectories_found = False
    
    for round_num in [1, 2]:
        round_dir = dataset_root / f"round_{round_num}"
        imu_info = check_imu_data(round_dir)
        traj_info = check_trajectories(round_dir)
        
        print(f"\nRound {round_num}:")
        print(f"  IMU data: {'YES' if imu_info['found'] else 'NO'}")
        print(f"  150km traj: {'YES' if traj_info['expected_150km'] else 'NO'}")
        print(f"  260km traj: {'YES' if traj_info['expected_260km'] else 'NO'}")
        
        if imu_info['found']:
            all_imu_found = True
    
    if all_imu_found:
        print("\n? IMU data is available in at least one round")
    else:
        print("\n? IMU data not found")
    
    # Check trajectory status
    round1_dir = dataset_root / "round_1"
    round2_dir = dataset_root / "round_2"
    traj1 = check_trajectories(round1_dir)
    traj2 = check_trajectories(round2_dir)
    
    has_150km = traj1['expected_150km'] or traj2['expected_150km']
    has_260km = traj1['expected_260km'] or traj2['expected_260km']
    
    if has_150km and has_260km:
        print("? Both trajectories (150km and 260km) are present")
        print("  -> Full dataset appears to be available")
    elif has_150km or has_260km:
        print("? Only one trajectory found (150km or 260km)")
        print("  -> Dataset may be incomplete")
    else:
        print("? Expected trajectories (150km and 260km) not found")
        print("  -> Dataset may not be fully loaded")

if __name__ == "__main__":
    main()
