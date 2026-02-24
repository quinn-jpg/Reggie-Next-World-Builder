# Reggie Next World Builder

A comprehensive modding toolkit for **New Super Mario Bros. Wii** and **Newer Super Mario Bros. Wii**, built on top of the original [Reggie Next](https://github.com/Reggie-Next/Reggie-Next) level editor.

This fork adds a full **World Map Editor**, **Koopatlas integration**, and various quality-of-life improvements for modders.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![PyQt5](https://img.shields.io/badge/PyQt5-5.15+-green)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)

---

## ✨ Features

### 🗺 World Map Editor
- Visual canvas editor for editing world map nodes and paths
- Color-coded node types: levels, castles, towers, ghost houses, and route points
- Drag-and-drop node repositioning with real-time edge updates
- Double-click any world in the world list to open the canvas editor
- Add, edit, and delete nodes with a full property editor
- Connect nodes with normal or secret exit paths
- Mouse wheel zoom and grid auto-layout for new nodes

### 🌍 Koopatlas Integration
- Open and edit `.kpbin` world map files used by Newer SMBW
- Context menu support for adding/editing nodes and paths
- **Open Recent** menu tracking your last 5 opened maps
- Auto-compression of `.kpbin` files on save (LZ11)

### 🛠 Other Improvements
- LZ11 compression/decompression for Wii archive files
- RouteInfo.arc parsing for world map path data
- Various bug fixes and stability improvements

---

## 📋 Requirements

- Python 3.10+
- PyQt5

Install Python dependencies:
```bash
pip install PyQt5
```

---

## 🚀 Getting Started

### Running Reggie Next World Builder
```bash
python reggie.py
```

### Opening a World Map
1. Go to **File → Open**
2. Open a `.arc` or `.kpbin` world map file from your Newer SMBW or NSMBW installation
3. Double-click any world entry to open the visual canvas editor

---

## 🗂 Project Structure

```
Reggie Next World Builder/
├── reggie.py                  # Main application
├── worldmap.py                # World map data model
├── worldmap_dialogs.py        # World map canvas editor UI
├── lz11.py                    # LZ11 compressor/decompressor
├── patch_koopatlas.py         # Koopatlas patching utilities
├── patch_recent_files.py      # Koopatlas recent files patch
├── reggiedata/                # Sprite definitions, object data
├── sprites/                   # Sprite images
└── icons/                     # UI icons
```

---

## 📦 Building a Standalone Executable

```powershell
pip install pyinstaller
pyinstaller --onefile --windowed reggie.py

# Zip the exe with data folders
$folders = Get-ChildItem -Directory | Where-Object { $_.Name -notin @("dist","build","__pycache__") } | ForEach-Object { $_.FullName }
Compress-Archive -Path (@("dist\reggie.exe") + $folders) -DestinationPath "ReggieNextWorldBuilder.zip" -Force
```

---

## 🙏 Credits

- **Original Reggie Next** — [Reggie Next Team](https://github.com/Reggie-Next/Reggie-Next)
- **Koopatlas** — [Newer Team](https://github.com/Newer-Team)
- **Newer Super Mario Bros. Wii** — [Newer Team](https://newerteam.com)

---

## ⚠️ Legal

This project is a modding tool for New Super Mario Bros. Wii. It does not include any copyrighted game assets. You must own a legitimate copy of New Super Mario Bros. Wii to use this tool.

New Super Mario Bros. Wii is © Nintendo. This project is not affiliated with or endorsed by Nintendo.
