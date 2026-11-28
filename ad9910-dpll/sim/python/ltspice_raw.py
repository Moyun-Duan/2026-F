"""Read LTspice ASCII .raw files produced with the -ascii option."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


@dataclass
class RawData:
    title: str
    plotname: str
    variables: list[str]
    data: dict[str, np.ndarray]

    @property
    def time(self) -> np.ndarray:
        return self.data["time"]

    def __getitem__(self, name: str) -> np.ndarray:
        return self.data[name]


def read_ascii_raw(path: str | Path) -> RawData:
    lines = Path(path).read_text(encoding="latin-1").splitlines()

    title = ""
    plotname = ""
    n_vars = None
    n_points = None
    var_start = None
    values_start = None

    for i, line in enumerate(lines):
        if line.startswith("Title:"):
            title = line.split(":", 1)[1].strip()
        elif line.startswith("Plotname:"):
            plotname = line.split(":", 1)[1].strip()
        elif line.startswith("No. Variables:"):
            n_vars = int(line.split(":", 1)[1])
        elif line.startswith("No. Points:"):
            n_points = int(line.split(":", 1)[1])
        elif line.strip() == "Variables:":
            var_start = i + 1
        elif line.strip() == "Values:":
            values_start = i + 1
            break

    if n_vars is None or n_points is None or var_start is None or values_start is None:
        raise ValueError(f"not a supported LTspice ASCII raw file: {path}")

    variables: list[str] = []
    for line in lines[var_start : values_start - 1]:
        parts = line.split()
        if len(parts) < 3:
            continue
        variables.append(parts[1])
    if len(variables) != n_vars:
        raise ValueError(f"variable count mismatch: header={n_vars}, parsed={len(variables)}")

    values = np.empty((n_points, n_vars), dtype=float)
    cursor = values_start
    for point in range(n_points):
        head = lines[cursor].split()
        if len(head) < 2:
            raise ValueError(f"bad point header at line {cursor + 1}")
        values[point, 0] = float(head[1])
        cursor += 1
        for var in range(1, n_vars):
            values[point, var] = float(lines[cursor].strip())
            cursor += 1

    data = {name: values[:, idx] for idx, name in enumerate(variables)}
    return RawData(title=title, plotname=plotname, variables=variables, data=data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", help="path to an LTspice ASCII .raw file")
    args = parser.parse_args()

    raw = read_ascii_raw(args.raw)
    try:
        title = raw.title.encode("latin-1").decode("gbk")
    except (UnicodeEncodeError, UnicodeDecodeError):
        title = raw.title
    print(f"title: {title}")
    print(f"plot:  {raw.plotname}")
    print(f"points: {len(raw.time)}")
    print(f"time:   {raw.time[0]:.6g} .. {raw.time[-1]:.6g} s")
    for name in raw.variables:
        arr = raw[name]
        print(f"{name:>10s}: min={arr.min(): .6g}  max={arr.max(): .6g}")


if __name__ == "__main__":
    main()
