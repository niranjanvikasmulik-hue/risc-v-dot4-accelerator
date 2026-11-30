"""Assemble a PicoRV32 program and emit a little-endian word image for readmemh."""

import argparse
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory


ROM_WORDS = 1024


def write_hex(binary, image):
    blob = binary.read_bytes()
    if not blob or len(blob) % 4 or len(blob) > ROM_WORDS * 4:
        raise ValueError("ROM binary must contain 1 to 1024 complete 32-bit words")
    words = [f"{word:08x}\n" for (word,) in struct.iter_unpack("<I", blob)]
    length = len(words)
    words.extend(["00000013\n"] * (ROM_WORDS - length))
    image.write_text("".join(words), encoding="ascii")
    return length


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool-prefix", default="riscv64-unknown-elf-")
    parser.add_argument("--source", type=Path, default=Path(__file__).with_name("fw.S"))
    parser.add_argument("--matrix-k", type=int, help="Define MATRIX_K for a matrix kernel")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.matrix_k is not None and not 1 <= args.matrix_k <= 64:
        parser.error("--matrix-k must be between 1 and 64 for the 256-byte input regions")
    source = args.source.resolve()
    defines = ("--defsym", f"MATRIX_K={args.matrix_k}") if args.matrix_k is not None else ()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    suffix = ".exe" if sys.platform == "win32" else ""

    with TemporaryDirectory(dir=output) as temp:
        staging = Path(temp)

        def run(tool, *arguments, **options):
            executable = args.tool_prefix + tool + suffix
            subprocess.run([executable, *arguments], cwd=staging, check=True, **options)

        run("as", "-march=rv32im", "-mabi=ilp32", *defines, "-o", "fw.o", source)
        run("ld", "-m", "elf32lriscv", "-Ttext=0", "-e", "_start", "-o", "fw.elf", "fw.o")
        run("objcopy", "-O", "binary", "-j", ".text", "fw.elf", "fw.bin")
        with (staging / "fw.lst").open("w", encoding="utf-8") as listing:
            run("objdump", "-d", "fw.elf", stdout=listing)
        length = write_hex(staging / "fw.bin", staging / "fw.hex")
        for name in ("fw.o", "fw.elf", "fw.bin", "fw.lst", "fw.hex"):
            (staging / name).replace(output / name)

    print(f"Built {length} instruction words and padded to {ROM_WORDS} ROM words")
    print(f"ROM image: {output / 'fw.hex'}")


if __name__ == "__main__":
    main()
