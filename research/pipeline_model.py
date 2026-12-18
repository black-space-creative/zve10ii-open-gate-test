"""Read-only dimensional model of the pinned ZV-E10 II research designs.

No camera I/O, firmware loading, hardware patch generation or external dependencies.
Raster calculations bound geometry; they do NOT predict optical resolution,
hardware capacity, thermals, color accuracy or recording success.
"""
from dataclasses import dataclass, asdict
from fractions import Fraction
import argparse
import json
from pathlib import Path

DESIGNS = Path("windows/tools/modding/designs")
SOURCE_REVISION = "5f9688170ec1ae5cfc412c5983e50143de686806"
FPS = Fraction(24000, 1001)
STOCK_60 = Fraction(60000, 1001)


@dataclass(frozen=True)
class Size:
    width: int
    height: int

    def __post_init__(self):
        if any(type(v) is not int or v <= 0 for v in (self.width, self.height)):
            raise ValueError("raster dimensions must be positive integer values")

    @property
    def pixels(self):
        return self.width * self.height

    @property
    def ratio(self):
        return Fraction(self.width, self.height)

    @classmethod
    def from_pair(cls, pair):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("invalid source dimension pair")
        return cls(*pair)


@dataclass(frozen=True)
class Mode:
    name: str
    status: str
    crop: Size
    front_end: Size
    file: Size
    stage_rows: int
    allocated_rows: int
    fps: Fraction = FPS

    def __post_init__(self):
        if self.stage_rows <= 0 or self.allocated_rows <= 0 or self.fps <= 0:
            raise ValueError("non-positive stage, allocation or frame rate")

    def metrics(self):
        # An upper bound on each sampling dimension, not measured optical detail.
        bound = Size(min(self.crop.width, self.front_end.width, self.file.width),
                     min(self.crop.height, self.front_end.height, self.file.height))
        return {
            "name": self.name,
            "status": self.status,
            "crop": asdict(self.crop),
            "front_end": asdict(self.front_end),
            "file": asdict(self.file),
            "geometric_sampling_ceiling": asdict(bound),
            "front_to_file_scale_x": float(Fraction(self.file.width, self.front_end.width)),
            "front_to_file_scale_y": float(Fraction(self.file.height, self.front_end.height)),
            "sensor_to_front_scale_x": float(Fraction(self.front_end.width, self.crop.width)),
            "sensor_to_front_scale_y": float(Fraction(self.front_end.height, self.crop.height)),
            "relative_vertical_stretch_if_full_window_fills_file": float(self.crop.ratio / self.file.ratio - 1),
            "fps": float(self.fps),
            "encoded_megapixels_per_second": float(self.file.pixels * self.fps / 1_000_000),
            "raw_stage_rows": self.stage_rows,
            "raw_allocated_rows": self.allocated_rows,
            "row_margin_only": self.allocated_rows - self.stage_rows,
            "no_output_axis_upscale": self.file.width <= self.front_end.width and self.file.height <= self.front_end.height,
            "at_least_5120_wide_sampling_path": bound.width >= 5120,
        }


def summary(root, name):
    path = root / DESIGNS / (name + "_zve10m2_v1.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("design") != name + "_zve10m2_v1":
        raise ValueError(f"unexpected design identifier in {path.name}")
    return data["summary"]


def build_report(root):
    default = summary(root, "ogsq")
    alternate = summary(root, "ogsqa")
    raw = summary(root, "dmmwb")
    og4 = summary(root, "outsz2560")
    og57 = summary(root, "og57cp")
    stock_crop = Size.from_pair(default["stock_window"])
    front = Size.from_pair(default["front_end"])
    stock_file = Size(3840, 2160)  # Sony specifications; not inferred from photo dimensions.
    crop = Size.from_pair(default["window"])
    alt_crop = Size.from_pair(alternate["window"])
    file4 = Size.from_pair(og4["output_size"])
    file57 = Size.from_pair(og57["output_size"])
    rows = raw["new_rows"]
    stage = default["first_stage"][1]
    alt_stage = alternate["first_stage"][1]
    pitch = raw["pitch"]
    if raw["unit_size"] != rows * pitch or raw["stock_unit_size"] != raw["stock_rows"] * pitch:
        raise ValueError("inconsistent raw buffer dimensions")
    if front != Size.from_pair(alternate["front_end"]):
        raise ValueError("source front ends disagree; review changed designs")
    if default["expected_working_state"]["file"] != og4["output_size"]:
        raise ValueError("source output designs disagree")
    if stage > rows or alt_stage > rows:
        raise ValueError("source describes stage beyond its raw row allocation")
    # Each hypothetical mode uses the default geometry solely for arithmetic.
    # None is a generated design, a working sensor mode, or a firmware patch.
    modes = [
        Mode("Stock UHD 23.98p", "source/official stock", stock_crop, front, stock_file,
             raw["stock_rows"], raw["stock_rows"]),
        Mode("Stock UHD 59.94p output-rate reference", "official output raster/rate only; stock front end assumed for comparison", stock_crop, front,
             stock_file, raw["stock_rows"], raw["stock_rows"], STOCK_60),
        Mode("4K OG default", "source design; rejected on at least one body", crop, front, file4, stage, rows),
        Mode("4K OG alternate", "source design; larger FOV reported on one body", alt_crop, front, file4, alt_stage, rows),
        Mode("5.76K file with existing front end", "source design; upscale, not native", crop, front, file57, stage, rows),
        Mode("4.6K 3:2", "hypothesis only; default sensor window conditional", crop, Size(4608, 3072), Size(4608, 3072), stage, rows),
        Mode("5.184K 3:2", "hypothesis only; default sensor window conditional", crop, Size(5184, 3456), Size(5184, 3456), stage, rows),
        Mode("5.76K 3:2", "FX30 source precedent only; ZV-E10 II hypothesis", crop, file57, file57, stage, rows),
    ]
    return {
        "source_revision": SOURCE_REVISION,
        "scope": "Geometry and arithmetic only; not optical measurement, firmware emulation, memory allocation proof or a safety verdict.",
        "raw_buffer_source": {
            "pitch_bytes": pitch,
            "stock_unit_bytes": raw["stock_unit_size"],
            "research_unit_bytes": raw["unit_size"],
            "default_stage_row_margin_bytes": (rows-stage)*pitch,
            "alternate_stage_row_margin_bytes": (rows-alt_stage)*pitch,
            "reported_allocator_group_a_free_bytes": raw["group_0x88"]["left_free"],
            "reported_allocator_group_b_free_bytes": raw["group_0x8c"]["left_free"],
            "warning": "Raw row fit is not front-end, encoder, or playback memory headroom.",
        },
        "output_buffer_source": {
            "4k_format_code_2_picture_bytes": og4["picture_bytes_at_format_code_2"],
            "4k_stock_output_unit_bytes": og4["stock_output_unit_bytes"],
            "5_76k_format_code_2_picture_bytes": og57["picture_bytes_at_format_code_2"],
            "5_76k_output_unit_bytes": og57["output_unit_bytes"],
            "warning": "These are source-reported allocations for existing designs, not capacity available to native candidates.",
        },
        "modes": [m.metrics() for m in modes],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="local checkout containing source design JSON files")
    args = parser.parse_args()
    print(json.dumps(build_report(args.repo_root), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
