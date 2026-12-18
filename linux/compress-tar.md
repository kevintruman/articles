# Linux `tar` Directory Archiving Guide

To archive a directory into a `.tar` file in Linux, use:

```bash
tar -cvf archive_name.tar /path/to/directory
```

## Common Commands

| Goal | Command |
| :--- | :--- |
| **Standard archive** (uncompressed) | `tar -cvf archive.tar directory/` |
| **Gzip compressed** (`.tar.gz`, fastest/most common) | `tar -czvf archive.tar.gz directory/` |
| **XZ compressed** (`.tar.xz`, smallest file size) | `tar -cJvf archive.tar.xz directory/` |
| **Exclude full parent path** (archives only the folder itself) | `tar -czvf archive.tar.gz -C /path/to/parent directory` |
| **Exclude specific files/folders** | `tar -czvf archive.tar.gz --exclude='*.log' directory/` |

## Flag Breakdown

* **`-c`**: Create a new archive.
* **`-z` / `-J`**: Compress using gzip (`-z`) or xz (`-J`).
* **`-v`**: Verbose mode (prints progress in the terminal; omit for faster execution on large directories).
* **`-f`**: File name of the archive (must always come immediately before the output filename).

## Quick Verification & Extraction

* **List contents without extracting:**
  ```bash
  tar -tvf archive.tar
  ```
* **Extract to current folder:**
  ```bash
  tar -xvf archive.tar
  ```
