# eye2sky

The Eye2Sky dataset contains the primary station OLUOL and the companion station OLWIN. Both publisher ZIPs are preserved byte-for-byte. The original OLUOL archive parts were not changed; OLWIN has a separate compressed TAR stream.

- Original source files: 2
- Original size: 75,752,294 bytes
- Compressed size: 73,266,591 bytes
- Archive parts: 10 (OLUOL: 5, OLWIN: 5)

From the root of this raw-datasets checkout (Python 3.14+):

    python restore.py --dataset eye2sky --destination "PATH_TO_FYP_REPO"

## Original file structure

```text
phase1_datasets/
    eye2sky/
        data/
            OLUOL.zip
            OLWIN.zip
```

OLWIN.zip was verified against the publisher's MD5 (cd50b2066d7b6ca7dc6a84e089493517) and ZIP CRC checks. Source: https://zenodo.org/records/12804613. SHA-256 checksums and archive stream ordering are in [manifest.json](../../manifest.json).
