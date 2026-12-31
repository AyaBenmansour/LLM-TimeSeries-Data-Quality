"""Rebuild the Phase 1 archive and its leakage-controlled region index."""
from pathlib import Path
import argparse
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'dataset_checking'),str(ROOT/'defect_injection/src'),str(ROOT)]
from dataset_preparation.pipeline.common import OUTPUT, write_source_hashes
from dataset_preparation.pipeline.raw_adapters import build_small
from dataset_preparation.pipeline.utrecht import build_utrecht
from dataset_preparation.pipeline.regions import build_regions

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=OUTPUT)
    p.add_argument('--regions-only',action='store_true',help='regenerate indexes from an existing rebuilt archive')
    args=p.parse_args()
    if not args.regions_only:
        if args.out.exists() and any(args.out.iterdir()):
            raise FileExistsError('Rebuild requires a new output directory; use --regions-only to regenerate indexes.')
        args.out.mkdir(parents=True,exist_ok=True)
        build_small(args.out)
        build_utrecht(args.out)
        print("Fingerprinted",len(write_source_hashes(args.out)),"source files",flush=True)
    build_regions(args.out)

if __name__=='__main__':main()
