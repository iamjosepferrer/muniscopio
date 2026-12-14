"""Fail the build before a deploy that Cloudflare would reject or that looks wrong."""
import numpy as np

from config import DIST, MAX_FILE_BYTES, MAX_FILES


def run(M) -> None:
    files = [p for p in DIST.rglob("*") if p.is_file()]
    big = max(files, key=lambda p: p.stat().st_size)
    total = sum(p.stat().st_size for p in files)
    print(f"  [check] {len(files):,} files, {total / 1e6:.0f} MB, largest {big.name} {big.stat().st_size / 1048576:.1f} MiB")
    assert len(files) <= MAX_FILES, f"{len(files)} files, above the limit of {MAX_FILES}"
    assert big.stat().st_size <= MAX_FILE_BYTES, f"{big} is above 25 MiB"
    m = M.m
    assert m.path.is_unique, "duplicate page paths"
    assert 8000 < len(m) < 8300, f"unexpected number of municipalities: {len(m)}"
    assert 45e6 < np.nansum(M.pop[-1]) < 55e6, "national population out of range"
    assert M.pop[-1].min() >= 0 and np.isfinite(M.pop[-1]).all(), "missing population in the latest year"
    for col, floor in (("net_pc", 0.9), ("paro", 0.75)):
        share = m[col].notna().mean()
        assert share >= floor, f"{col}: only {share:.0%} of municipalities have a value"
    jump = np.abs(M.spain["paro"][-1] / M.spain["paro"][-2] - 1)
    assert jump < 0.15, f"national unemployment moved {jump:.0%} in one month, check the SEPE file"
    print("  [check] ok")
