# Alto UAV Dataset Loading

## Status
Script created to load and analyze the Alto UAV dataset, but **dataset URLs/location are needed**.

## What the script does:
1. Downloads Alto UAV dataset (rounds 1 and 2) - **needs URLs**
2. Extracts archive files (zip, tar.gz, tar)
3. Checks for IMU data (looks for files/directories with "imu" or "inertial" in name)
4. Verifies trajectory lengths:
   - 150km trajectory
   - 260km trajectory

## Current Status:
- ? Script ready (`load_alto_dataset.py`)
- ? Can extract zip/tar files
- ? Can detect IMU data
- ? Can calculate trajectory lengths
- ? **Need dataset download URLs or location**

## Expected Dataset Structure:
The script expects datasets in:
```
/workspace/alto_uav_dataset/
  round_1/
  round_2/
```

Or provide download URLs for automatic download.

## To run:
```bash
python3 load_alto_dataset.py
```

## Required Information:
Please provide:
1. Download URLs for round 1 and round 2, OR
2. Path where dataset is already located, OR  
3. Any credentials/access information needed
