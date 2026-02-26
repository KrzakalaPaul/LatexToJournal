import re
import shutil
import hashlib
import argparse
from pathlib import Path


# =============================
# Regex patterns
# =============================

INPUT_PATTERN = re.compile(r'\\input\s*\{([^}]+)\}')
INCLUDE_PATTERN = re.compile(r'\\include\s*\{([^}]+)\}')
GRAPHICS_PATTERN = re.compile(
    r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}'
)
BIB_PATTERN = re.compile(r'\\bibliography\s*\{([^}]+)\}')
ADD_BIB_PATTERN = re.compile(r'\\addbibresource\s*\{([^}]+)\}')

IMAGE_EXTENSIONS = [".pdf", ".png", ".jpg", ".jpeg", ".eps"]


# =============================
# Utilities
# =============================

def flat_name(path: Path, safe_mode: bool) -> str:
    """
    Generate flattened filename.
    If safe_mode=True → append hash.
    Otherwise → just use original filename.
    """
    if safe_mode:
        hash_part = hashlib.md5(str(path).encode()).hexdigest()[:8]
        return f"{path.stem}_{hash_part}{path.suffix}"
    else:
        return path.name


def resolve_tex_path(path_str: str, source_dir: Path) -> Path:
    path = Path(path_str)
    if path.suffix == "":
        path = path.with_suffix(".tex")
    return source_dir / path


def resolve_graphics_path(path_str: str, source_dir: Path) -> Path:
    path = source_dir / Path(path_str)

    if path.suffix:
        return path

    for ext in IMAGE_EXTENSIONS:
        candidate = path.with_suffix(ext)
        if candidate.exists():
            return candidate

    raise FileNotFoundError(f"Image not found for base name: {path_str}")


def resolve_bib_path(path_str: str, source_dir: Path) -> Path:
    path = Path(path_str.strip())
    if path.suffix == "":
        path = path.with_suffix(".bib")
    return source_dir / path


# =============================
# Core flatten logic
# =============================

def flatten_tex_file(tex_path: Path,
                     source_dir: Path,
                     output_dir: Path,
                     processed_tex: set,
                     copied_assets: dict,
                     safe_mode: bool):

    tex_path = tex_path.resolve()

    if tex_path in processed_tex:
        return

    if not tex_path.exists():
        raise FileNotFoundError(f"Missing file: {tex_path}")

    processed_tex.add(tex_path)

    new_name = flat_name(tex_path, safe_mode)
    output_tex_path = output_dir / new_name

    shutil.copy2(tex_path, output_tex_path)

    with open(output_tex_path, "r", encoding="utf-8") as f:
        content = f.read()

    content_no_comments = re.sub(r'(?<!\\)%.*', '', content)

    # ---- Handle \input and \include
    for pattern in [INPUT_PATTERN, INCLUDE_PATTERN]:
        for match in pattern.findall(content_no_comments):
            child_path = resolve_tex_path(match, source_dir)

            flatten_tex_file(child_path,
                             source_dir,
                             output_dir,
                             processed_tex,
                             copied_assets,
                             safe_mode)

            child_new_name = flat_name(child_path.resolve(), safe_mode)
            content = content.replace(match, Path(child_new_name).stem)

    # ---- Handle includegraphics
    for match in GRAPHICS_PATTERN.findall(content_no_comments):
        image_path = resolve_graphics_path(match, source_dir)

        if image_path not in copied_assets:
            new_image_name = flat_name(image_path, safe_mode)
            shutil.copy2(image_path, output_dir / new_image_name)
            copied_assets[image_path] = new_image_name

        content = content.replace(
            match,
            Path(copied_assets[image_path]).stem
        )

    # ---- Handle \bibliography
    for match in BIB_PATTERN.findall(content_no_comments):
        bib_entries = [b.strip() for b in match.split(",")]
        new_entries = []

        for entry in bib_entries:
            bib_path = resolve_bib_path(entry, source_dir)

            if not bib_path.exists():
                raise FileNotFoundError(f"Missing bibliography file: {bib_path}")

            if bib_path not in copied_assets:
                new_bib_name = flat_name(bib_path, safe_mode)
                shutil.copy2(bib_path, output_dir / new_bib_name)
                copied_assets[bib_path] = new_bib_name

            new_entries.append(Path(copied_assets[bib_path]).stem)

        content = content.replace(match, ",".join(new_entries))

    # ---- Handle \addbibresource
    for match in ADD_BIB_PATTERN.findall(content_no_comments):
        bib_path = resolve_bib_path(match, source_dir)

        if not bib_path.exists():
            raise FileNotFoundError(f"Missing bibliography file: {bib_path}")

        if bib_path not in copied_assets:
            new_bib_name = flat_name(bib_path, safe_mode)
            shutil.copy2(bib_path, output_dir / new_bib_name)
            copied_assets[bib_path] = new_bib_name

        content = content.replace(match, copied_assets[bib_path])

    with open(output_tex_path, "w", encoding="utf-8") as f:
        f.write(content)


# =============================
# Execution
# =============================

def main():
    parser = argparse.ArgumentParser(
        description="Flatten a LaTeX project into a single folder."
    )

    parser.add_argument(
        "source",
        type=str,
        help="Path to LaTeX project folder containing main.tex"
    )

    parser.add_argument(
        "--safe-names",
        action="store_true",
        help="Add hash suffix to filenames to prevent collisions"
    )

    args = parser.parse_args()

    source_dir = Path(args.source).resolve()

    if not source_dir.exists() or not source_dir.is_dir():
        raise ValueError("Provided source folder does not exist.")

    main_file = source_dir / "main.tex"

    if not main_file.exists():
        raise ValueError("main.tex not found in the provided folder.")

    output_dir = source_dir.parent / f"{source_dir.name}_flat"

    if output_dir.exists():
        shutil.rmtree(output_dir)

    output_dir.mkdir(parents=True)

    processed_tex = set()
    copied_assets = {}

    flatten_tex_file(
        main_file,
        source_dir,
        output_dir,
        processed_tex,
        copied_assets,
        args.safe_names
    )

    print(f"Flattening complete. Output folder: {output_dir}")


if __name__ == "__main__":
    main()