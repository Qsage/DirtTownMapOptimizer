# Dirt Town Map Optimizer [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A standalone Windows utility for reducing the size of Dirt Town TOML map files by combining compatible brush strokes into batches.

The optimizer preserves individual brush points and their order instead of simplifying or rebuilding the terrain. It is intended for both maps created in the in-game editor and procedurally generated maps.

## Features

- Paint stroke batching.
- Optional sculpt stroke batching.
- Configurable maximum number of points per batch.
- Preservation of mission operations and other non-optimized map data.
- Validation of the optimized TOML and brush point order.
- Progress indicator and optimization statistics.
- Separate output file; the source map is not overwritten.
- English graphical interface.

## Download

Download `DirtTownMapOptimizer.exe` from the [Releases](../../releases) page and run it on Windows. Python is not required for the standalone executable.

## Verifying the Download

To verify the integrity of the downloaded executable, open PowerShell in the download directory and run:

```powershell
Get-FileHash .\DirtTownMapOptimizer.exe -Algorithm SHA256
```

Compare the resulting hash with the SHA-256 checksum displayed next to the executable in the **Assets** section of the [GitHub release](../../releases/latest). Both values should match.

If the checksums do not match, do not run the executable and download it again from the official repository.
## How to use

1. Launch **Dirt Town Map Optimizer**.
2. Click **Browse...** next to **Source map** and select your original `.toml` map.
3. Select an **Output TOML** path. By default, the application suggests a filename ending in `_optimized.toml`.
4. Configure the optimization settings. For a first run, use a batch size of **1024**, enable standard sculpt optimization, and leave experimental sculpt batching disabled.
5. Click **Optimize map** and wait for the progress bar to reach 100% and the completion message to appear.
6. Review the results, then open the optimized map in Dirt Town and verify that it behaves as expected.

Keep the optimized TOML next to the original if the map references external heightmaps or other assets. The optimizer does not copy those files. Keep a backup of the complete map before replacing any files.

## Optimization settings

| Setting | Description |
| --- | --- |
| Points / batch | Maximum number of points in a newly merged batch. 1024 is the recommended starting value. Existing larger strokes may remain unchanged. |
| Match map name to output filename | Updates the internal map name to match the output filename. |
| Optimize sculpt strokes | Enables standard batching of compatible sculpt operations. |
| Experimental: merge different per-point strengths | Allows sculpt strokes with different operation-level strengths to be combined using their individual point values. Disabled by default. |

Larger batches may reduce the number of operation headers further. The game's maximum supported batch size has not been established; large values should be tested before distribution.

## How it works

The optimizer combines compatible consecutive operations without intentionally changing their order or removing individual points.

For example, these operations:

```toml
{ tool = "paint", material = "sand", x = 10, z = 20, radius = 3, thickness = 1, points = [[10, 20, 0]] },
{ tool = "paint", material = "sand", x = 50, z = 30, radius = 3, thickness = 1, points = [[50, 30, 0]] },
```

can be combined into a single operation:

```toml
{ tool = "paint", material = "sand", x = 10, z = 20, radius = 3, thickness = 1, points = [[10, 20, 0], [50, 30, 0]] },
```

Both examples are fragments of a map's `recipe` array, not complete TOML documents. Fewer repeated operation headers mean a smaller file, while the number of physical brush points remains unchanged.

## Example results

A development map exported with the same brush batching approach was reduced from 11.30 MB to 3.22 MB, approximately **71.5%** smaller. Actual savings depend on the number and compatibility of the original operations. Maps already containing large point arrays may show little improvement.

## Limitations

- The optimizer does not remove redundant brush points, reconstruct terrain, or simplify geometry.
- Only compatible consecutive operations are merged. Unknown or unsupported operations are left unchanged.
- Experimental sculpt batching has not been verified to produce identical terrain in-game. Use it only on copies and compare the results.
- Structural validation is not a substitute for testing the optimized map in Dirt Town.
- Reduced file size does not guarantee faster in-game loading.
- External map assets are not copied or relocated.

## Running from source

Requirements: Windows, Python 3.11 or newer, with Tkinter available. No third-party runtime packages are required.

From the project directory:

```powershell
python main.py
```

## Building the executable

Install PyInstaller into your project environment:

```powershell
python -m pip install pyinstaller
```

Build from the project root with `icon.ico` and `version_info.txt` present:

```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --noupx --icon="icon.ico" --add-data="icon.ico;." --version-file="version_info.txt" --name="DirtTownMapOptimizer" main.py
```

The executable is generated at `dist/DirtTownMapOptimizer.exe`.

## Tests

Run the included automated tests from the project root:

```powershell
python -m unittest discover -v
```

## Reporting issues

Use the [Issues](../../issues) page to report problems. Include the optimizer version, optimization settings, error message, and a small example TOML file if possible. Remove private information before sharing map files.

## Disclaimer

This is an unofficial community tool for Dirt Town and is not affiliated with the game's developers. Always retain your original map and verify optimized files in-game.

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.

Copyright (c) 2026 Qsage.